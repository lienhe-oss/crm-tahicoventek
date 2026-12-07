"""Test Lượt 4C (08/12/2026): phiếu thu trừ vào kỳ (kỳ chọn, thừa dồn kỳ sau), không thu quá / khi chưa duyệt / không quyền,
hủy phiếu (lý do) -> tính lại, không hủy đơn đã thu, sửa đơn giữ số đã thu, Đơn lần đầu / tái mua, số liệu khách, tab Đã thu trong kỳ / Kỳ thanh toán.

Cũ: Test Lượt 4B (08/12/2026): đơn hàng bán — tính tiền ở máy chủ, kỳ thanh toán, bắt buộc, phạm vi xem / sửa theo quyền + phòng ban,
duyệt (cấm tự duyệt tuỳ chọn), không cho sửa đơn đã duyệt (tuỳ chọn), hoàn thành, huỷ (lý do), tắt duyệt đơn, tab / lọc / tìm,
giá mua chụp lúc lên đơn + lợi nhuận chỉ quyền "Lợi nhuận ĐH", trao đổi + nhật ký.

Chạy: .venv\\Scripts\\python tests\\test_thanh_toan_luot4c.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4c_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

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
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))
    ch = sa.get("/api/cau-hinh").json()
    nguon, httt, tien_mat = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"], ch["hinh_thuc_tt"][0]["id"]
    k1 = sa.post("/api/khach", json={"ten": "Garage Minh Phát", "sdt": "0905111222", "phu_trach_id": ids["nv1"]}).json()
    hom_qua, tuan_sau = (date.today() - timedelta(days=1)).isoformat(), (date.today() + timedelta(days=7)).isoformat()

    def don(**them):
        return dict({"khach_id": k1["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": ids["nv1"],
                     "dong": [{"ten": "Máy rửa xe áp lực", "so_luong": 1, "don_gia": 1000000}],
                     "ky": [{"noi_dung": "Đặt cọc", "phan_tram": 30, "han": hom_qua}, {"noi_dung": "Còn lại", "phan_tram": 70, "han": tuan_sau}]}, **them)

    print("Thu tiền")
    d = sa.post("/api/don-hang", json=don()).json()
    u = f"/api/don-hang/{d['id']}"
    kiem(kt.post(u + "/thu", json={"so_tien": 100000}).status_code == 400, "đơn Chờ duyệt chưa thu tiền được")
    d = tp.post(u + "/duyet").json()
    kiem(d["hinh_thuc"] == "lan_dau", "đơn đầu tiên của khách = Đơn lần đầu")
    kiem(d["quyen"]["thanh_toan"] is True, "Trưởng nhóm (có ô Thanh toán) thấy nút Thanh toán")
    kiem(nv1.post(u + "/thu", json={"so_tien": 100000}).status_code == 403, "nhân viên (không có ô Thanh toán) không thu được")
    r = kt.post(u + "/thu", json={"so_tien": "100.000"})
    kiem(r.status_code == 200, "Kế toán thu 100.000")
    d = r.json()
    kiem(d["phieu_thu"][0]["ma"].endswith("/000001") and d["phieu_thu"][0]["hinh_thuc_tt_id"] == httt, "mã phiếu PT/…/000001, hình thức mặc định theo đơn")
    kiem([k["da_thu"] for k in d["ky"]] == [100000, 0] and d["tt_thanh_toan"] == "mot_phan", "không chọn kỳ -> trừ kỳ sớm nhất chưa đủ; Thanh toán một phần")
    d = kt.post(u + "/thu", json={"so_tien": 500000, "ky": 0, "hinh_thuc_tt_id": tien_mat}).json()
    kiem([k["da_thu"] for k in d["ky"]] == [300000, 300000], "thừa so với kỳ chọn -> dồn sang kỳ sau")
    kiem(d["ky_mac_dinh"] == 1, "kỳ mặc định lần sau = kỳ còn thiếu")
    kiem(kt.post(u + "/thu", json={"so_tien": 400001}).status_code == 400, "không thu quá số còn phải thu")
    kiem(kt.post(u + "/thu", json={"so_tien": 1000, "ngay": tuan_sau}).status_code == 400, "ngày thu sau hôm nay -> 400")
    kiem(kt.post(u + "/thu", json={"so_tien": 0}).status_code == 400, "số tiền 0 -> 400")
    d = kt.post(u + "/thu", json={}).json()
    kiem(d["da_thu"] == 1000000 and d["tt_thanh_toan"] == "du" and all(k["da_thu"] == k["so_tien"] for k in d["ky"]),
         "bỏ trống số tiền = thu hết; mọi kỳ đủ -> Đã thanh toán (sửa lỗi kỳ 100% vẫn 'Chưa thanh toán')")
    kiem(kt.post(u + "/thu", json={"so_tien": 1}).status_code == 400, "đã thu đủ -> không thu thêm")
    kiem(sa.post(u + "/huy", json={"ly_do": "thử"}).status_code == 409, "đơn đã có phiếu thu không hủy được")

    print("Hủy phiếu thu")
    p3 = d["phieu_thu"][2]["id"]
    kiem(kt.post(f"{u}/phieu-thu/{p3}/huy", json={"ly_do": ""}).status_code == 400, "hủy phiếu phải có lý do")
    kiem(nv1.post(f"{u}/phieu-thu/{p3}/huy", json={"ly_do": "x"}).status_code == 403, "nhân viên không hủy phiếu")
    d = kt.post(f"{u}/phieu-thu/{p3}/huy", json={"ly_do": "Nhập nhầm"}).json()
    kiem(d["da_thu"] == 600000 and [k["da_thu"] for k in d["ky"]] == [300000, 300000] and d["phieu_thu"][2]["huy"], "hủy phiếu -> tính lại đã thu + kỳ")
    kiem(kt.post(f"{u}/phieu-thu/{p3}/huy", json={"ly_do": "lần 2"}).status_code == 400, "phiếu đã hủy không hủy lần 2")
    d = kt.post(u + "/thu", json={"so_tien": 100000, "ky": 1}).json()
    kiem([k["da_thu"] for k in d["ky"]] == [300000, 400000], "chọn thẳng kỳ 2")

    print("Sửa đơn khi đã thu")
    d = sa.put(u, json={"dong": [{"ten": "Máy rửa xe áp lực", "so_luong": 2, "don_gia": 1000000}]}).json()
    kiem(d["tong_cong"] == 2000000 and d["da_thu"] == 700000 and [k["so_tien"] for k in d["ky"]] == [600000, 1400000], "tăng tổng: kỳ % tính lại, giữ số đã thu")
    kiem([k["da_thu"] for k in d["ky"]] == [600000, 100000], "phân bổ lại phiếu cũ vào kỳ mới")
    kiem(sa.put(u, json={"dong": [{"ten": "Máy", "so_luong": 1, "don_gia": 500000}]}).status_code == 400, "giảm tổng dưới số đã thu -> 400")
    with db.phien() as s:
        kiem(any("Thu tiền đơn " + d["ma"] in t.noi_dung for t in s.scalars(select(TraoDoi).where(TraoDoi.khach_id == k1["id"]))), "trang khách có dòng \"Thu tiền đơn …\"")

    print("Khách: lần đầu / tái mua + số liệu")
    d2 = tp.post("/api/don-hang/" + str(sa.post("/api/don-hang", json=don(ky=[])).json()["id"]) + "/duyet").json()
    kiem(d2["hinh_thuc"] == "tai_mua", "đơn thứ 2 = Đơn tái mua")
    d3 = sa.post("/api/don-hang", json=don(ky=[])).json()
    sa.post(f"/api/don-hang/{d3['id']}/huy", json={"ly_do": "trùng"})
    kh = sa.get(f"/api/khach/{k1['id']}").json()["ban_hang"]
    kiem(kh["so_don"] == 2 and kh["tong_gia_tri"] == 3000000 and kh["da_thu"] == 700000 and kh["con_no"] == 2300000,
         "số liệu khách chỉ tính đơn Đã duyệt / Hoàn thành")
    kiem(kh["mua_gan_nhat"] == date.today().isoformat(), "lần mua gần nhất")

    print("Tab Đã thu trong kỳ / Kỳ thanh toán")
    pt = kt.get("/api/phieu-thu").json()
    kiem(pt["tong"] == 3 and pt["tong_tien"] == 700000, "phiếu còn hiệu lực + tổng tiền (không tính phiếu đã hủy)")
    kiem(kt.get(f"/api/phieu-thu?tu={tuan_sau}").json()["tong"] == 0, "lọc theo ngày thu")
    kiem(kt.get(f"/api/phieu-thu?hinh_thuc_tt_id={tien_mat}").json()["tong_tien"] == 500000, "lọc hình thức thu")
    ky = kt.get("/api/ky-thanh-toan").json()
    kiem(ky["tong"] == 2 and ky["tong_con"] == 1300000 + 1000000, "kỳ còn thiếu (đơn Đã duyệt) + tổng còn phải thu")
    kiem(ky["ky"][0]["con"] == 1300000 and not ky["ky"][0]["qua_han"], "xếp theo hạn; kỳ chưa tới hạn không đỏ")
    ds = kt.get("/api/don-hang").json()
    kiem(ds["dem"]["thu_trong_ky"] == 3 and ds["dem"]["ky_tt"] == 2, "đếm 2 tab mới")
    kiem(nv2.get("/api/phieu-thu").json()["tong"] == 0, "nhân viên khác không thấy phiếu thu đơn người khác")
    d4 = sa.post("/api/don-hang", json=don()).json()
    tp.post(f"/api/don-hang/{d4['id']}/duyet")
    kiem(any(x["qua_han"] and x["noi_dung"] == "Đặt cọc" for x in kt.get("/api/ky-thanh-toan").json()["ky"]), "kỳ quá hạn được đánh dấu")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
