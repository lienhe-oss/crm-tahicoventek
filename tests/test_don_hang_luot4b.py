"""Test Lượt 4B (08/12/2026): đơn hàng bán — tính tiền ở máy chủ, kỳ thanh toán, bắt buộc, phạm vi xem / sửa theo quyền + phòng ban,
duyệt (cấm tự duyệt tuỳ chọn), không cho sửa đơn đã duyệt (tuỳ chọn), hoàn thành, huỷ (lý do), tắt duyệt đơn, tab / lọc / tìm,
giá mua chụp lúc lên đơn + lợi nhuận chỉ quyền "Lợi nhuận ĐH", trao đổi + nhật ký.

Chạy: .venv\\Scripts\\python tests\\test_don_hang_luot4b.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4b_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app import don_hang as DH  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien, TraoDoi  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    ids = {}
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def loi400(f):
    try:
        f()
    except HTTPException as e:
        return e.status_code == 400
    return False


def main():
    ids = chuan_bi()
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))

    print("Tính tiền (máy chủ)")
    kq = DH.tinh([{"so_luong": 2, "don_gia": 450000, "ck_kieu": "pt", "ck_gia_tri": 10, "vat": 8},
                  {"so_luong": 3, "don_gia": 35000, "ck_kieu": "d", "ck_gia_tri": 5000, "vat": None}],
                 "d", 4800, None, 30000, 0)
    kiem([x["thanh_tien"] for x in kq["dong"]] == [874800, 100000], "thành tiền dòng = SL×giá − CK + VAT (874.800 / 100.000)")
    kiem(kq["tien_hang"] == 974800 and kq["tong_cong"] == 1000000, "tổng cộng = tiền hàng − CK đơn + VAT đơn + phí (1.000.000)")
    kq2 = DH.tinh([{"so_luong": 1, "don_gia": 1000000, "ck_kieu": "pt", "ck_gia_tri": 0, "vat": None}], "pt", 10, 10, 0, 50000)
    kiem(kq2["ck_tien"] == 100000 and kq2["vat_tien"] == 90000 and kq2["tong_cong"] == 1040000, "CK đơn % + VAT đơn % trên phần sau CK + phí lắp đặt")
    kiem(loi400(lambda: DH.tinh([{"so_luong": 1, "don_gia": 1000, "ck_kieu": "d", "ck_gia_tri": 2000}])), "CK lớn hơn tiền dòng -> 400")
    ky = DH.chia_ky([{"noi_dung": "Đặt cọc", "phan_tram": 30}, {"noi_dung": "Còn lại", "phan_tram": 70}], 1000001)
    kiem([x["so_tien"] for x in ky] == [300000, 700001], "kỳ theo %: số lẻ dồn vào kỳ cuối")
    kiem(loi400(lambda: DH.chia_ky([{"so_tien": 100}, {"so_tien": 200}], 1000)), "tổng các kỳ ≠ tổng cộng -> 400")
    kiem(DH.chia_ky([], 5000)[0]["so_tien"] == 5000, "không nhập kỳ = 1 kỳ 100%")

    print("Chuẩn bị: khách, sản phẩm, danh mục")
    ch = sa.get("/api/cau-hinh").json()
    nguon = ch["nguon_don"][0]["id"]
    httt = ch["hinh_thuc_tt"][1]["id"]
    sp = kt.post("/api/san-pham", json={"ma": "VTK-20L", "ten": "Dung dịch rửa xe 20L", "gia_le": 450000, "gia_mua": 300000, "vat": 8,
                                        "don_vi_id": ch["don_vi_tinh"][3]["id"]}).json()
    k1 = sa.post("/api/khach", json={"ten": "Garage Minh Phát", "sdt": "0905111222", "phu_trach_id": ids["nv1"]}).json()
    k2 = sa.post("/api/khach", json={"ten": "Tiệm rửa xe Hoà", "sdt": "0905333444", "phu_trach_id": ids["tp"]}).json()

    def don(kid, **them):
        return dict({"khach_id": kid, "nguon_don_id": nguon, "hinh_thuc_tt_id": httt,
                     "dong": [{"san_pham_id": sp["id"], "so_luong": 2}, {"ten": "Công lắp đặt", "so_luong": 1, "don_gia": "200.000"}]}, **them)

    print("Tạo đơn")
    r = nv1.post("/api/don-hang", json=don(k1["id"], ky=[{"noi_dung": "Đặt cọc", "phan_tram": 50}, {"noi_dung": "Khi giao", "phan_tram": 50}]))
    kiem(r.status_code == 200, "nhân viên tạo đơn cho khách mình phụ trách")
    d1 = r.json()
    kiem(d1["ma"].startswith("DH/") and d1["ma"].endswith("/000001"), "mã đơn DH/<năm>/000001")
    kiem(d1["trang_thai"] == "cho_duyet" and d1["nguoi_thuc_hien_id"] == ids["nv1"], "mặc định Chờ duyệt, người thực hiện = mình")
    kiem(d1["dong"][0]["ma"] == "VTK-20L" and d1["dong"][0]["don_gia"] == 450000 and d1["dong"][0]["don_vi"] == "Can" and d1["dong"][0]["vat"] == 8,
         "chọn sản phẩm: tự lấy mã / giá lẻ / đơn vị / VAT")
    kiem(d1["tong_cong"] == 972000 + 200000, "tổng cộng đúng (2×450.000 + 8% + 200.000)")
    kiem([x["so_tien"] for x in d1["ky"]] == [586000, 586000], "2 kỳ 50% chia đúng")
    kiem("gia_mua" not in d1["dong"][0] and "loi_nhuan" not in d1, "nhân viên không thấy giá mua / lợi nhuận")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"], nguon_don_id=None)).status_code == 400, "thiếu nguồn đơn -> 400")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"], hinh_thuc_tt_id=None)).status_code == 400, "thiếu phương thức thanh toán -> 400")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"], dong=[])).status_code == 400, "không có sản phẩm -> 400")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"], ky=[{"so_tien": 1}])).status_code == 400, "kỳ không khớp tổng -> 400")
    kiem(nv1.post("/api/don-hang", json=don(k2["id"])).status_code == 404, "khách mình không xem được -> 404")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"], nguoi_thuc_hien_id=ids["nv2"])).status_code == 403, "nhân viên không đứng tên người khác")
    r = sa.post("/api/don-hang", json=don(k1["id"], nguoi_thuc_hien_id=ids["nv2"]))
    kiem(r.status_code == 200 and r.json()["nguoi_thuc_hien_id"] == ids["nv2"], "Sales Admin lên đơn đứng tên nhân viên")
    d2 = r.json()
    kd = kt.get(f"/api/don-hang/{d1['id']}").json()
    kiem(kd["dong"][0]["gia_mua"] == 300000 and kd["loi_nhuan"]["gia_von"] == 600000 and kd["loi_nhuan"]["loi_nhuan"] == 900000 + 200000 - 600000,
         "Kế toán thấy giá mua chụp lúc lên đơn + lợi nhuận")
    with db.phien() as s:
        kiem(any("Tạo đơn hàng " + d1["ma"] in t.noi_dung for t in s.scalars(select(TraoDoi).where(TraoDoi.khach_id == k1["id"]))),
             "trao đổi của khách có dòng \"Tạo đơn hàng …\"")

    print("Phạm vi xem")
    kiem(nv2.get(f"/api/don-hang/{d1['id']}").status_code == 404, "nhân viên khác không xem đơn của nv1")
    kiem(nv2.get(f"/api/don-hang/{d2['id']}").status_code == 200, "đơn đứng tên nv2 thì nv2 xem được")
    kiem(tp.get(f"/api/don-hang/{d1['id']}").status_code == 200, "trưởng nhóm xem đơn người trong phòng con")
    kiem(nv1.get("/api/don-hang").json()["tong"] == 1, "nv1 chỉ thấy đơn mình thực hiện / mình tạo")

    print("Duyệt / sửa / hoàn thành / huỷ")
    kiem(nv1.post(f"/api/don-hang/{d1['id']}/duyet").status_code == 403, "nhân viên không có ô Duyệt -> 403")
    kiem(nv1.put("/api/quy-trinh-ban", json={"cam_tu_duyet": True}).status_code == 403, "nhân viên không đổi quy trình duyệt")
    kiem(sa.put("/api/quy-trinh-ban", json={"cam_tu_duyet": True}).json()["cam_tu_duyet"] is True, "bật \"Người tạo không được tự duyệt\"")
    d3 = tp.post("/api/don-hang", json=don(k2["id"])).json()
    kiem(not d3["quyen"]["duyet"] and tp.post(f"/api/don-hang/{d3['id']}/duyet").status_code == 403, "trưởng nhóm không tự duyệt đơn mình tạo")
    kiem(sa.post(f"/api/don-hang/{d3['id']}/duyet").json()["trang_thai"] == "da_duyet", "người khác duyệt được")
    r = tp.post(f"/api/don-hang/{d1['id']}/duyet")
    kiem(r.status_code == 200 and r.json()["duyet_boi_id"] == ids["tp"], "trưởng nhóm duyệt đơn nhân viên")
    r = nv1.put(f"/api/don-hang/{d1['id']}", json={"dong": [dict(x, so_luong=4) if i == 0 else x for i, x in enumerate(nv1.get(f"/api/don-hang/{d1['id']}").json()["dong"])]})
    kiem(r.status_code == 200 and r.json()["tong_cong"] == 4 * 486000 + 200000, "sửa số lượng -> tính lại tổng")
    kiem([x["so_tien"] for x in r.json()["ky"]] == [1072000, 1072000], "sửa đơn: kỳ % giữ nguyên, tính lại số tiền")
    sa.put(f"/api/san-pham/{sp['id']}", json={"ten": "Dung dịch rửa xe 20L (mới)"})
    kt.put(f"/api/san-pham/{sp['id']}", json={"gia_mua": 350000})
    kiem(kt.get(f"/api/don-hang/{d1['id']}").json()["dong"][0]["gia_mua"] == 300000, "đổi giá mua sản phẩm không làm đổi giá vốn đơn cũ")
    sa.put("/api/quy-trinh-ban", json={"khoa_sua_don_duyet": True})
    kiem(nv1.put(f"/api/don-hang/{d1['id']}", json={"ghi_chu": "x"}).status_code == 400, "bật \"Không cho sửa đơn đã duyệt\" -> 400")
    kiem(nv1.post(f"/api/don-hang/{d1['id']}/huy", json={"ly_do": "Khách đổi ý"}).status_code == 403, "nhân viên không có ô Xoá -> không hủy")
    kiem(sa.post(f"/api/don-hang/{d2['id']}/huy", json={"ly_do": " "}).status_code == 400, "hủy phải có lý do")
    r = sa.post(f"/api/don-hang/{d2['id']}/huy", json={"ly_do": "Khách đổi ý"})
    kiem(r.status_code == 200 and r.json()["trang_thai"] == "da_huy" and r.json()["con_lai"] == 0, "Sales Admin hủy đơn (có lý do)")
    kiem(sa.put(f"/api/don-hang/{d2['id']}", json={"ghi_chu": "x"}).status_code == 400, "đơn đã hủy không sửa được")
    r = tp.post(f"/api/don-hang/{d1['id']}/hoan-thanh")
    kiem(r.status_code == 200 and r.json()["trang_thai"] == "hoan_thanh", "Đã duyệt -> Hoàn thành")
    kiem(any(x["noi_dung"].startswith("Duyệt đơn") for x in r.json()["trao_doi"]) and any(n["hanh_dong"] == "hoan_thanh" for n in r.json()["nhat_ky"]),
         "trao đổi đơn có dòng hệ thống + nhật ký")
    kiem(nv1.post(f"/api/don-hang/{d1['id']}/trao-doi", json={"noi_dung": "Khách hẹn giao thứ 5"}).status_code == 200, "ghi trao đổi trên đơn")
    sa.put("/api/quy-trinh-ban", json={"dung_duyet_don": False})
    d4 = nv1.post("/api/don-hang", json=don(k1["id"])).json()
    kiem(d4["trang_thai"] == "da_duyet", "tắt \"Dùng duyệt đơn hàng\" -> đơn tạo xong là Đã duyệt")

    print("Danh sách: tab / tìm / lọc")
    ds = sa.get("/api/don-hang").json()
    kiem(ds["dem"]["tat_ca"] == 4 and ds["dem"]["da_huy"] == 1 and ds["dem"]["hoan_thanh"] == 1 and ds["dem"]["da_duyet"] == 2,
         "đếm tab theo trạng thái")
    kiem(ds["dem"]["chua_tt"] == 3 and ds["dem"]["da_tt"] == 0, "Chưa thanh toán không tính đơn đã hủy")
    kiem(sa.get("/api/don-hang?q=0905333444").json()["tong"] == 1, "tìm theo SĐT khách")
    kiem(sa.get(f"/api/don-hang?q={d1['ma']}").json()["tong"] == 1, "tìm theo mã đơn")
    kiem(sa.get(f"/api/don-hang?nguoi_thuc_hien_id={ids['tp']}").json()["tong"] == 1, "lọc người thực hiện")
    kiem(sa.get("/api/don-hang?tab=da_huy").json()["tong_tien"] == d2["tong_cong"], "dòng Tổng theo tab")
    kiem(nv2.get("/api/don-hang").status_code == 200 and vao("kt").get("/api/don-hang").json()["tong"] == 4, "Kế toán (Xem tất cả) thấy mọi đơn")
    r = sa.delete(f"/api/cai-dat/nguon_don/{nguon}")
    kiem(r.status_code == 200 and r.json().get("an") is True, "xoá nguồn đơn đang có đơn dùng -> chỉ ẩn")
    kiem(nv1.post("/api/don-hang", json=don(k1["id"])).status_code == 400, "nguồn đơn đã ẩn không chọn cho đơn mới")
    sa.put("/api/quy-trinh-ban", json={"khoa_sua_don_duyet": False})
    kiem(sa.put(f"/api/don-hang/{d3['id']}", json={"ghi_chu": "giữ nguồn cũ"}).status_code == 200, "đơn cũ vẫn sửa được với nguồn đã ẩn")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
