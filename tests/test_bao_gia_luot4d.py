"""Test Lượt 4D (08/12/2026): báo giá — tạo (mã BG, lần báo giá tự tăng, tính tiền chung với đơn), hạn, phạm vi xem, duyệt tuỳ chọn
(dùng duyệt báo giá / không sửa báo giá đã duyệt / cấm tự duyệt), xoá mềm + khôi phục, tạo đơn hàng từ báo giá (đã duyệt, cùng khách), tab / tìm / tổng.

Chạy: .venv\\Scripts\\python tests\\test_bao_gia_luot4d.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4d_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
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


def main():
    from datetime import date, timedelta
    ids = chuan_bi()
    sa, tp, nv1, nv2 = (vao(x) for x in ("sa", "tp", "nv1", "nv2"))
    ch = sa.get("/api/cau-hinh").json()
    nguon, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    k1 = sa.post("/api/khach", json={"ten": "Garage Minh Phát", "sdt": "0905111222", "phu_trach_id": ids["nv1"]}).json()
    k2 = sa.post("/api/khach", json={"ten": "Tiệm Hoà", "sdt": "0905333444", "phu_trach_id": ids["nv1"]}).json()
    hom_nay = date.today()

    def bg(**them):
        return dict({"khach_id": k1["id"], "tieu_de": "Báo giá máy rửa xe + hoá chất", "ngay_het_han": (hom_nay + timedelta(days=15)).isoformat(),
                     "dong": [{"ten": "Máy rửa xe áp lực", "so_luong": 1, "don_gia": 12000000, "ck_kieu": "pt", "ck_gia_tri": 5, "vat": 8},
                              {"ten": "Hoá chất rửa xe 20L", "so_luong": 2, "don_gia": "450.000"}],
                     "phi_van_chuyen": 150000}, **them)

    print("Tạo báo giá")
    r = nv1.post("/api/bao-gia", json=bg())
    kiem(r.status_code == 200, "nhân viên tạo báo giá")
    b1 = r.json()
    kiem(b1["ma"].startswith("BG/") and b1["ma"].endswith("/000001") and b1["lan"] == 1, "mã BG/<năm>/000001, lần báo giá 1")
    kiem(b1["tong_cong"] == 12312000 + 900000 + 150000, "tính tiền giống đơn hàng (CK %, VAT, phí vận chuyển)")
    kiem(b1["trang_thai"] == "da_duyet" and b1["quyen"]["tao_don"], "mặc định không dùng duyệt báo giá -> Đã duyệt, tạo đơn được")
    b2 = nv1.post("/api/bao-gia", json=bg(tieu_de="Báo giá lần 2 — giảm giá")).json()
    kiem(b2["lan"] == 2, "báo giá thứ 2 cho cùng khách -> lần 2")
    kiem(nv1.post("/api/bao-gia", json=bg(ngay_het_han=(hom_nay - timedelta(days=1)).isoformat())).status_code == 400, "hết hạn trước ngày tạo -> 400")
    kiem(nv1.post("/api/bao-gia", json=bg(dong=[])).status_code == 400, "không có sản phẩm -> 400")
    kiem(nv1.post("/api/bao-gia", json=bg(nguoi_thuc_hien_id=ids["nv2"])).status_code == 403, "nhân viên không đứng tên người khác")
    kiem(sa.post("/api/bao-gia", json=bg(nguoi_thuc_hien_id=ids["nv2"])).status_code == 200, "Sales Admin đứng tên nhân viên")
    with db.phien() as s:
        kiem(any(b1["ma"] in t.noi_dung for t in s.scalars(select(TraoDoi).where(TraoDoi.khach_id == k1["id"]))), "trao đổi khách có dòng báo giá")

    print("Phạm vi xem")
    kiem(nv2.get(f"/api/bao-gia/{b1['id']}").status_code == 404, "nhân viên khác không xem báo giá của nv1")
    kiem(tp.get(f"/api/bao-gia/{b1['id']}").status_code == 200, "trưởng nhóm xem báo giá người trong phòng con")

    print("Quy trình duyệt báo giá")
    sa.put("/api/quy-trinh-ban", json={"dung_duyet_bao_gia": True, "khoa_sua_bg_duyet": True})
    b3 = nv1.post("/api/bao-gia", json=bg()).json()
    kiem(b3["trang_thai"] == "cho_duyet" and not b3["quyen"]["tao_don"], "bật dùng duyệt -> Chờ duyệt, chưa tạo đơn được")
    kiem(nv1.post(f"/api/bao-gia/{b3['id']}/duyet").status_code == 403, "nhân viên không có ô Duyệt báo giá")
    kiem(nv1.post("/api/don-hang", json={"khach_id": k1["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "bao_gia_id": b3["id"],
                                         "dong": [{"ten": "x", "don_gia": 1}]}).status_code == 400, "báo giá chưa duyệt không tạo đơn")
    kiem(nv1.put(f"/api/bao-gia/{b3['id']}", json={"tieu_de": "sửa khi chờ duyệt"}).status_code == 200, "báo giá chờ duyệt vẫn sửa được")
    kiem(tp.post(f"/api/bao-gia/{b3['id']}/duyet").json()["trang_thai"] == "da_duyet", "trưởng nhóm duyệt báo giá")
    kiem(nv1.put(f"/api/bao-gia/{b3['id']}", json={"tieu_de": "x"}).status_code == 400, "bật \"Không cho sửa báo giá đã duyệt\" -> 400")
    sa.put("/api/quy-trinh-ban", json={"khoa_sua_bg_duyet": False})

    print("Tạo đơn hàng từ báo giá")
    don = {"khach_id": k1["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "bao_gia_id": b1["id"],
           "dong": [dict(x, id=None) for x in nv1.get(f"/api/bao-gia/{b1['id']}").json()["dong"]], "phi_van_chuyen": 150000}
    kiem(nv1.post("/api/don-hang", json=dict(don, khach_id=k2["id"])).status_code == 400, "báo giá của khách khác -> 400")
    r = nv1.post("/api/don-hang", json=don)
    kiem(r.status_code == 200 and r.json()["tong_cong"] == b1["tong_cong"] and r.json()["bao_gia"]["ma"] == b1["ma"], "đơn tạo từ báo giá: cùng tổng, có liên kết báo giá")
    x = nv1.get(f"/api/bao-gia/{b1['id']}").json()
    kiem(x["don"]["id"] == r.json()["id"] and any("Tạo đơn hàng" in t["noi_dung"] for t in x["trao_doi"]), "báo giá ghi \"Đã tạo đơn hàng\" + dòng hệ thống")
    with db.phien() as s:
        from app.models import DonHang
        kiem(s.scalar(select(func.count()).select_from(DonHang)) == 1, "đơn lỗi (khách khác) không bị lưu dở")
    kiem(not x["quyen"]["tao_don"], "đã có đơn -> ẩn nút Tạo đơn hàng từ báo giá")
    kiem(nv1.post("/api/don-hang", json=don).status_code == 409, "tạo đơn thứ 2 từ cùng báo giá -> 409")
    sa.post(f"/api/don-hang/{r.json()['id']}/huy", json={"ly_do": "Khách đổi ý"})
    x = nv1.get(f"/api/bao-gia/{b1['id']}").json()
    kiem(x["quyen"]["tao_don"] and not x.get("don") and any("đã bị hủy" in t["noi_dung"] for t in x["trao_doi"]), "đơn cũ đã hủy -> báo giá về Chưa tạo đơn, tạo lại được")
    r = nv1.post("/api/don-hang", json=don)
    kiem(r.status_code == 200 and nv1.get(f"/api/bao-gia/{b1['id']}").json()["don"]["id"] == r.json()["id"], "đơn mới thay đơn đã hủy")

    print("Xoá / khôi phục / danh sách")
    kiem(nv1.delete(f"/api/bao-gia/{b2['id']}").status_code == 200, "nhân viên xoá báo giá của mình")
    kiem(nv1.put(f"/api/bao-gia/{b2['id']}", json={"tieu_de": "x"}).status_code == 400, "báo giá đã xoá không sửa được")
    ds = sa.get("/api/bao-gia").json()
    kiem(ds["dem"]["tat_ca"] == 3 and ds["dem"]["da_xoa"] == 1 and ds["dem"]["da_tao_don"] == 1 and ds["dem"]["chua_tao_don"] == 2,
         "đếm tab: Tất cả / Đã xoá / Đã tạo đơn / Chưa tạo đơn")
    kiem(ds["tong_tien"] == sum(x["tong_cong"] for x in ds["bao_gia"]), "dòng Tổng")
    kiem(sa.get("/api/bao-gia?q=giảm giá&tab=da_xoa").json()["tong"] == 1, "tìm theo tiêu đề (tab Đã xoá)")
    kiem(nv1.post(f"/api/bao-gia/{b2['id']}/khoi-phuc").json()["da_xoa"] is False, "khôi phục báo giá")
    kiem(nv2.get("/api/bao-gia").json()["tong"] == 1, "nv2 chỉ thấy báo giá đứng tên mình")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
