"""Test Lượt 5E (08/12/2026): Trang chủ + Người bán hàng xuất sắc.
- Trang chủ: chào theo buổi, việc hôm nay + quá hạn của mình (không có việc ngày mai / đã xong / của người khác), khách "Đừng quên" của mình,
  khách mới được chia 7 ngày (người khác tạo giao mình / đổi phụ trách sang mình; mình tự tạo không tính), doanh thu của mình 3 mốc + % mục tiêu.
- Xếp hạng: cả công ty, đơn không người thực hiện = "Hệ thống", top 3, tháng cao nhất / kỷ lục, không lộ giá mua.

Chạy: .venv\\Scripts\\python tests\\test_trang_chu_luot5e.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5e_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date, datetime, timedelta, timezone  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongViec, DonHang, GiaiDoan, KhachHang, NhomQuyen, ThanhVien  # noqa: E402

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
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("tn", "Trưởng nhóm kinh doanh", "Team Bán lẻ"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team CSKH"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
            ids["pb_" + ten] = bp.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    sa, nv1, nv2, kt = vao("sa"), vao("nv1"), vao("nv2"), vao("kt")
    ch = sa.get("/api/cau-hinh").json()
    nguon_don, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    hom_nay = date.today()
    bay = datetime.now(timezone.utc)

    print("Trang chủ — việc")
    qua_han = nv1.post("/api/cong-viec", json={"ten": "Việc quá hạn"}).json()
    hom = nv1.post("/api/cong-viec", json={"ten": "Việc hôm nay"}).json()
    mai = nv1.post("/api/cong-viec", json={"ten": "Việc ngày mai"}).json()
    xong = nv1.post("/api/cong-viec", json={"ten": "Việc đã xong"}).json()
    sa.post(f"/api/cong-viec/{xong['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5})
    nv2.post("/api/cong-viec", json={"ten": "Việc của NV2"})
    with db.phien() as s:
        s.get(CongViec, qua_han["id"]).ket_thuc = bay - timedelta(days=2)
        s.get(CongViec, hom["id"]).ket_thuc = bay + timedelta(minutes=1)
        s.get(CongViec, mai["id"]).ket_thuc = bay + timedelta(days=2)
        s.get(CongViec, xong["id"]).ket_thuc = bay - timedelta(hours=1)
    r = nv1.get("/api/trang-chu").json()
    kiem(r["ten"] == "NV1" and r["chao"].startswith("Chào buổi"), "chào theo buổi")
    kiem([x["ten"] for x in r["viec"]["ds"]] == ["Việc quá hạn", "Việc hôm nay"] and r["viec"]["so"] == 2, f"việc hôm nay + quá hạn, quá hạn trước: {[x['ten'] for x in r['viec']['ds']]}")
    kiem(r["viec"]["ds"][0]["qua_han"] and not r["viec"]["ds"][1]["qua_han"], "đánh dấu quá hạn")
    kiem(r["nhanh"] == {"tao_viec": True, "them_khach": True, "tao_don": True, "muc_tieu": True}, f"truy cập nhanh theo quyền: {r['nhanh']}")

    print("Trang chủ — khách")
    k_tu = nv1.post("/api/khach", json={"ten": "Khách NV1 tự tạo", "sdt": "0909000001"}).json()
    k_giao = sa.post("/api/khach", json={"ten": "Khách SA giao NV1", "sdt": "0909000002", "phu_trach_id": ids["nv1"]}).json()
    k_doi = sa.post("/api/khach", json={"ten": "Khách chuyển từ NV2", "sdt": "0909000003", "phu_trach_id": ids["nv2"]}).json()
    rr = sa.post(f"/api/khach/{k_doi['id']}/phu-trach", json={"nguoi_dung_id": ids["nv1"]})
    kiem(rr.status_code == 200, f"đổi phụ trách NV2 -> NV1 ({rr.status_code})")
    sa.post("/api/khach", json={"ten": "Khách của NV2", "sdt": "0909000004", "phu_trach_id": ids["nv2"]})
    r = nv1.get("/api/trang-chu").json()
    ten_chia = {x["ten"] for x in r["khach_chia"]["ds"]}
    kiem(ten_chia == {"Khách SA giao NV1", "Khách chuyển từ NV2"}, f"khách mới được chia: {ten_chia}")
    with db.phien() as s:
        k = s.get(KhachHang, k_tu["id"])
        s.get(GiaiDoan, k.giai_doan_id).so_ngay_dung_quen = 3
        k.lien_he_cuoi = bay - timedelta(days=10)
        s.get(KhachHang, k_giao["id"]).lien_he_cuoi = bay - timedelta(days=1)
    r = nv1.get("/api/trang-chu").json()
    kiem([x["ten"] for x in r["dung_quen"]["ds"]] == ["Khách NV1 tự tạo"] and r["dung_quen"]["ds"][0]["so_ngay"] == 10, "Đừng quên: quá 3 ngày chưa liên hệ (10 ngày)")
    kiem(nv2.get("/api/trang-chu").json()["dung_quen"]["so"] == 0, "NV2 không thấy khách Đừng quên của NV1")

    print("Trang chủ — doanh thu")
    def don(kid, nguoi, gia, ngay=None):
        d = sa.post("/api/don-hang", json={"khach_id": kid, "nguon_don_id": nguon_don, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": nguoi,
                                           "ngay_dat": (ngay or hom_nay).isoformat(), "dong": [{"ten": "Máy", "so_luong": 1, "don_gia": gia, "gia_mua": 777777}]}).json()
        if d["trang_thai"] == "cho_duyet":
            d = sa.post(f"/api/don-hang/{d['id']}/duyet").json()
        return d
    don(k_giao["id"], ids["nv1"], 2000000)
    don(k_giao["id"], ids["nv1"], 9000000, date(hom_nay.year - 1, 6, 15))
    d_ht = don(k_doi["id"], ids["nv1"], 500000)
    don(k_doi["id"], ids["nv2"], 3000000)
    with db.phien() as s:
        s.get(DonHang, d_ht["id"]).nguoi_thuc_hien_id = None  # đơn hệ thống tạo
    thang = [0] * 12
    thang[hom_nay.month - 1] = 4000000
    sa.put("/api/muc-tieu", json={"nam": hom_nay.year, "dong": [{"nguoi_id": ids["nv1"], "thang": thang}]})
    t = nv1.get("/api/trang-chu").json()["doanh_thu"]
    kiem(t["thang_nay"] == 2000000 and t["muc_tieu"] == 4000000 and t["pt"] == 50.0, "doanh thu tháng này 2.000.000 = 50% mục tiêu")
    kiem(t["cao_nhat_nam"] == {"thang": hom_nay.strftime("%Y-%m"), "gt": 2000000}, "tháng cao nhất năm nay")
    kiem(t["ky_luc"] == {"thang": f"{hom_nay.year - 1}-06", "gt": 9000000}, "kỷ lục: tháng 6 năm trước 9.000.000")
    kiem(kt.get("/api/trang-chu").status_code == 200, "Kế toán mở trang chủ được")

    print("Người bán hàng xuất sắc")
    r = nv1.get("/api/ban-hang/xep-hang").json()
    bang = {x["ten"]: x for x in r["bang"]}
    kiem([x["ten"] for x in r["top"]] == ["NV2", "NV1", "Hệ thống"], f"top 3 theo doanh thu: {[x['ten'] for x in r['top']]}")
    kiem(bang["Hệ thống"]["doanh_thu"] == 500000 and bang["Hệ thống"]["id"] is None, "đơn không người thực hiện = Hệ thống (không dòng trống tên)")
    kiem(r["toi"]["hang"] == 2 and r["toi"]["thang_nay"] == 2000000, "hạng của tôi: 2")
    kiem(r["cong_ty"]["thang_nay"] == 5500000 and r["cong_ty"]["ky_luc"]["gt"] == 9000000, "công ty: tháng này 5.500.000, kỷ lục 9.000.000")
    kiem(r["tong"]["doanh_thu"] == 5500000 and sum(r["theo_ngay"]["gt"]) == 5500000, "tổng + doanh thu theo ngày")
    kiem("777777" not in str(r) and "gia_mua" not in str(r), "không lộ giá mua")
    r = nv1.get("/api/ban-hang/xep-hang", params={"tg": "moi_luc"}).json()
    kiem(r["tong"]["doanh_thu"] == 14500000 and r["bang"][0]["ten"] == "NV1", "Mọi lúc: NV1 đứng đầu (có đơn năm trước)")
    kiem(nv1.get("/api/ban-hang/xep-hang", params={"tg": "xyz"}).status_code == 400, "kỳ lạ -> 400")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
