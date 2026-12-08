"""Test Lượt 5D (08/12/2026): Báo cáo Công việc · Sản phẩm · Chiến dịch.
- Công việc: mỗi việc vào đúng 1 cột (hoàn thành / hoàn thành chậm / chậm tiến độ / đang làm / chờ xác nhận / huỷ), sao 1–5, theo phòng ban,
  khối lượng 12 tháng. Phạm vi theo quyền.
- Sản phẩm: doanh số dòng = SL × đơn giá, doanh thu dòng = thành tiền; đơn huỷ không tính; lọc nhóm SP / nguồn đơn; so kỳ trước; không lộ giá mua.
- Chiến dịch: cơ hội × bước, đang mở / thành công / thất bại, theo nhân viên, doanh thu đơn gắn chiến dịch. Tải Excel.

Chạy: .venv\\Scripts\\python tests\\test_bao_cao_khac_luot5d.py
"""
import io
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5d_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date, datetime, timedelta, timezone  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CoHoi, CongViec, DonHang, NhomQuyen, ThanhVien  # noqa: E402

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
    sa, tn, nv1, nv2, kt = vao("sa"), vao("tn"), vao("nv1"), vao("nv2"), vao("kt")
    ch = sa.get("/api/cau-hinh").json()
    nguon_don, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    nhom1, nhom2 = ch["nhom_san_pham"][0], ch["nhom_san_pham"][1]
    hom_nay = date.today()
    bay = datetime.now(timezone.utc)

    # ------------------------------------------------ Công việc
    def viec(ai, ten, **them):
        return ai.post("/api/cong-viec", json={"ten": ten, **them}).json()
    v_xong = viec(nv1, "xong đúng hạn")
    sa.post(f"/api/cong-viec/{v_xong['id']}/trang-thai", json={"trang_thai": "xong", "sao": 4})
    v_tre = viec(nv1, "xong muộn")
    sa.post(f"/api/cong-viec/{v_tre['id']}/trang-thai", json={"trang_thai": "xong", "sao": 2})
    v_cham = viec(nv1, "quá hạn", muc_do="khan_cap")
    viec(nv1, "đang làm")
    v_huy = viec(nv1, "huỷ")
    sa.post(f"/api/cong-viec/{v_huy['id']}/trang-thai", json={"trang_thai": "huy", "ly_do": "thử"})
    v_cxn = viec(nv2, "chờ xác nhận")
    with db.phien() as s:
        # ở giữa kỳ "Tháng này": hạn = hiện tại ± vài phút (test chạy ngày 1 lúc 0h có thể lệch — chấp nhận)
        s.get(CongViec, v_tre["id"]).ket_thuc = bay - timedelta(minutes=30)
        s.get(CongViec, v_tre["id"]).xong_luc = bay
        s.get(CongViec, v_cham["id"]).ket_thuc = bay - timedelta(minutes=10)
        s.get(CongViec, v_cxn["id"]).trang_thai = "cho_xac_nhan"
    print("Công việc — Tổng quan")
    r = sa.get("/api/bao-cao/cong-viec").json()
    kiem(r["tong"] == 6, "6 việc có hạn trong kỳ (cả việc huỷ)")
    kiem(r["loai"] == {"xong": 1, "xong_cham": 1, "cham": 1, "dang_lam": 1, "cho_xac_nhan": 1, "huy": 1}, f"mỗi việc đúng 1 cột: {r['loai']}")
    kiem(r["chua_ai_lam"] == 2, "chưa ai làm (Mới giao): 2 (quá hạn + đang làm)")
    kiem({x["ma"]: x["gt"] for x in r["muc_do"]}["khan_cap"] == 1, "mức độ khẩn cấp: 1")
    pb = {x["ten"]: x for x in r["phong_ban"]}
    kiem(pb["Team Bán lẻ"]["so"] == 5 and pb["Team Bán lẻ"]["xong"] == 2 and pb["Team Bán lẻ"]["sao_tb"] == 3.0, "Team Bán lẻ: 5 việc, xong 2, sao TB 3")
    print("Công việc — Theo trạng thái / Khối lượng / Phạm vi")
    r = sa.get("/api/bao-cao/cong-viec", params={"kieu": "trang_thai"}).json()
    a = {x["ten"]: x for x in r["dong"]}
    kiem(a["NV1"]["tong"] == 5 and a["NV1"]["sao_4"] == 1 and a["NV1"]["sao_2"] == 1 and a["NV1"]["xong_cham"] == 1, "NV1: 5 việc, 1 việc 4 sao, 1 việc 2 sao, 1 xong chậm")
    kiem(a["NV2"]["cho_xac_nhan"] == 1, "NV2: 1 chờ xác nhận")
    r = nv1.get("/api/bao-cao/cong-viec", params={"kieu": "trang_thai"}).json()
    kiem([x["ten"] for x in r["dong"]] == ["NV1"], "nhân viên: chỉ dòng của mình")
    kiem(nv1.get("/api/bao-cao/cong-viec", params={"nguoi_id": ids["nv2"]}).status_code == 403, "nhân viên chọn người khác -> 403")
    r = tn.get("/api/bao-cao/cong-viec", params={"kieu": "trang_thai"}).json()
    kiem({x["ten"] for x in r["dong"]} == {"NV1"}, "Trưởng nhóm: người trong phòng (TN chưa có việc)")
    r = sa.get("/api/bao-cao/cong-viec", params={"kieu": "trang_thai", "phong_ban_id": ids["pb_nv2"]}).json()
    kiem([x["ten"] for x in r["dong"]] == ["NV2"], "lọc phòng ban CSKH: NV2")
    r = sa.get("/api/bao-cao/cong-viec", params={"kieu": "khoi_luong"}).json()
    a = {x["ten"]: x for x in r["dong"]}
    kiem(r["nam"] == hom_nay.year and a["NV1"]["thang"][hom_nay.month - 1] == 4 and a["NV1"]["tong"] == 4, "khối lượng: NV1 4 việc tháng này (việc huỷ không tính)")
    kiem(sa.get("/api/bao-cao/cong-viec", params={"kieu": "khoi_luong", "nam": "abc"}).status_code == 400, "năm lạ -> 400")
    kiem(sa.get("/api/bao-cao/cong-viec", params={"kieu": "xyz"}).status_code == 400, "kiểu lạ -> 400")

    # ------------------------------------------------ Sản phẩm
    sp1 = sa.post("/api/san-pham", json={"ma": "VTK-20L", "ten": "Dung dịch rửa xe 20L", "gia_le": 100000, "gia_mua": 60000, "nhom_id": nhom1["id"]}).json()
    sp2 = sa.post("/api/san-pham", json={"ma": "VTK-MAY", "ten": "Máy rửa xe", "gia_le": 2000000, "gia_mua": 1500000, "nhom_id": nhom2["id"]}).json()
    k1 = sa.post("/api/khach", json={"ten": "Tiệm A", "sdt": "0909000001", "tinh": "Hà Nội", "phu_trach_id": ids["nv1"]}).json()
    k2 = sa.post("/api/khach", json={"ten": "Tiệm B", "sdt": "0909000002", "tinh": "Hải Phòng", "phu_trach_id": ids["nv2"]}).json()

    def don(kid, nguoi, dong, ngay=None, nguon=nguon_don, duyet=True):
        d = sa.post("/api/don-hang", json={"khach_id": kid, "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": nguoi,
                                           "ngay_dat": (ngay or hom_nay).isoformat(), "dong": dong})
        assert d.status_code == 200, d.text
        d = d.json()
        if duyet and d["trang_thai"] == "cho_duyet":
            d = sa.post(f"/api/don-hang/{d['id']}/duyet").json()
        return d
    d1 = don(k1["id"], ids["nv1"], [{"san_pham_id": sp1["id"], "ten": sp1["ten"], "so_luong": 3, "don_gia": 100000, "ck_kieu": "pt", "ck_gia_tri": 10},
                                    {"ten": "Công lắp đặt", "so_luong": 1, "don_gia": 50000}])
    don(k2["id"], ids["nv2"], [{"san_pham_id": sp2["id"], "ten": sp2["ten"], "so_luong": 1, "don_gia": 2000000}], nguon=ch["nguon_don"][1]["id"])
    d_huy = don(k2["id"], ids["nv2"], [{"san_pham_id": sp1["id"], "ten": sp1["ten"], "so_luong": 50, "don_gia": 100000}])
    sa.post(f"/api/don-hang/{d_huy['id']}/huy", json={"ly_do": "thử"})
    dau_thang = hom_nay.replace(day=1)
    don(k1["id"], ids["nv1"], [{"san_pham_id": sp1["id"], "ten": sp1["ten"], "so_luong": 1, "don_gia": 100000}], ngay=dau_thang - timedelta(days=3))
    print("Sản phẩm")
    r = sa.get("/api/bao-cao/san-pham").json()
    b = {x["ten"]: x for x in r["bang"]}
    kiem(b["Dung dịch rửa xe 20L"]["so_luong"] == 3 and b["Dung dịch rửa xe 20L"]["doanh_so"] == 300000 and b["Dung dịch rửa xe 20L"]["doanh_thu"] == 270000
         and b["Dung dịch rửa xe 20L"]["ck"] == 30000, "SP1: SL 3, doanh số 300.000, CK dòng 30.000, doanh thu 270.000 (đơn huỷ + kỳ trước không tính)")
    kiem("Công lắp đặt" in b and b["Công lắp đặt"]["san_pham_id"] is None, "dòng gõ tay (không chọn SP) vẫn có trong bảng")
    kiem(r["tong"]["doanh_thu"] == 2320000 and r["tong"]["doanh_so"] == 2350000 and r["tong"]["so_don"] == 2, "tổng: doanh số 2.350.000, doanh thu 2.320.000, 2 đơn")
    kiem(r["bang"][0]["ten"] == "Máy rửa xe" and r["bang"][0]["ty_trong"] == round(2000000 * 100 / 2320000, 1), "sắp doanh thu cao trước + tỷ trọng")
    kiem(r["top_ban_chay"][0]["ten"] == "Dung dịch rửa xe 20L", "top bán chạy theo số lượng")
    kiem({x["ten"] for x in r["top_nhom"]} >= {nhom1["ten"], nhom2["ten"]}, "top nhóm sản phẩm")
    bd = {x["ten"]: x for x in r["bien_dong"]["san_pham"]}
    kiem(bd["Dung dịch rửa xe 20L"]["ky_truoc"] == 100000 and bd["Dung dịch rửa xe 20L"]["doi"] == 170.0, "so kỳ trước: SP1 100.000 -> 270.000 (+170%)")
    kiem(bd["Máy rửa xe"]["doi"] is None, "kỳ trước 0 -> không tính % (không chia 0)")
    kiem({x["ten"] for x in r["bien_dong"]["tinh"]} == {"Hà Nội", "Hải Phòng"}, "biến động theo tỉnh")
    kiem("gia_mua" not in str(r) and "1500000" not in str(r) and "loi_nhuan" not in str(r), "không lộ giá mua / lợi nhuận")
    r = sa.get("/api/bao-cao/san-pham", params={"nhom_sp_id": nhom2["id"]}).json()
    kiem([x["ten"] for x in r["bang"]] == ["Máy rửa xe"], "lọc nhóm sản phẩm")
    r = sa.get("/api/bao-cao/san-pham", params={"nguon_don_id": nguon_don}).json()
    kiem("Máy rửa xe" not in {x["ten"] for x in r["bang"]}, "lọc nguồn đơn")
    r = sa.get("/api/bao-cao/san-pham", params={"phong_ban_id": ids["pb_nv1"]}).json()
    kiem(r["tong"]["so_don"] == 1, "lọc phòng ban: đơn của người trong phòng")
    kiem(nv1.get("/api/bao-cao/san-pham").status_code == 403, "Nhân viên kinh doanh mặc định không có báo cáo Sản phẩm")
    kiem(kt.get("/api/bao-cao/san-pham").json()["tong"]["so_don"] == 2, "Kế toán (xem tất cả): cả công ty")
    r = tn.get("/api/bao-cao/san-pham").json()
    kiem(r["tong"]["so_don"] == 1, "Trưởng nhóm: chỉ đơn người trong phòng")
    kiem(sa.get("/api/bao-cao/san-pham", params={"nhom_sp_id": 99999}).status_code == 400, "nhóm SP lạ -> 400")

    # ------------------------------------------------ Chiến dịch
    print("Chiến dịch")
    r = sa.get("/api/bao-cao/chien-dich").json()
    kiem(r["chien_dich_id"] is None and r["lua_chon"]["chien_dich"] == [], "chưa có chiến dịch -> trống, không lỗi")
    cd = sa.post("/api/chien-dich", json={"ten": "Chăm khách cũ", "tham_gia_kieu": "nhan_vien",
                                          "nguoi": [{"nguoi_dung_id": ids["nv1"]}, {"nguoi_dung_id": ids["nv2"]}]}).json()
    sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "phu_trach_id": ids["nv1"]}).json()
    c2 = sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k2["id"], "phu_trach_id": ids["nv2"]}).json()
    k3 = sa.post("/api/khach", json={"ten": "Tiệm C", "sdt": "0909000003", "phu_trach_id": ids["nv1"]}).json()
    c3 = sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k3["id"], "phu_trach_id": ids["nv1"]}).json()
    kq = sa.post(f"/api/co-hoi/{c3['id']}/ket-qua", json={"ket_qua": "thanh_cong", "so_tien": 500000})
    kiem(kq.status_code == 200, "cơ hội thành công")
    with db.phien() as s:
        s.get(CoHoi, c2["id"]).ket_qua = "that_bai"
        s.get(DonHang, d1["id"]).chien_dich_id = cd["id"]
    r = sa.get("/api/bao-cao/chien-dich").json()
    kiem(r["chien_dich_id"] == cd["id"] and r["tong_co_hoi"] == 3, "mặc định chiến dịch mới nhất, 3 cơ hội (Mọi lúc)")
    kiem(r["ket_qua"] == {"mo": 1, "thanh_cong": 1, "that_bai": 1}, "đang mở / thành công / thất bại")
    kiem(sum(x["so"] for x in r["buoc"]) == 1 and r["buoc"][0]["so"] == 1 and r["buoc"][0]["pt"] == 100.0, "cơ hội đang mở theo bước")
    nv = {x["ten"]: x for x in r["nhan_vien"]}
    kiem(nv["NV1"]["nhan"] == 2 and nv["NV1"]["thanh_cong"] == 1 and nv["NV1"]["doanh_thu"] == d1["tong_cong"], "NV1: nhận 2, thành công 1, doanh thu đơn gắn chiến dịch")
    kiem(nv["NV2"]["that_bai"] == 1 and nv["NV2"]["doanh_thu"] == 0, "NV2: thất bại 1")
    kiem(r["doanh_thu"] == d1["tong_cong"] and sum(r["theo_ngay"]["gt"]) == d1["tong_cong"], "doanh thu theo ngày")
    r = nv1.get("/api/bao-cao/chien-dich")
    kiem(r.status_code == 403, "Nhân viên kinh doanh mặc định không có báo cáo Chiến dịch")
    r = tn.get("/api/bao-cao/chien-dich").json()
    kiem({x["ten"] for x in r["nhan_vien"]} == {"NV1"}, "Trưởng nhóm: chỉ người trong phòng")
    kiem(sa.get("/api/bao-cao/chien-dich", params={"chien_dich_id": 99999}).status_code == 400, "chiến dịch lạ -> 400")

    print("Tải Excel")
    for loai, p in (("cong-viec", {"kieu": "tong_quan"}), ("cong-viec", {"kieu": "trang_thai"}), ("cong-viec", {"kieu": "khoi_luong"}),
                    ("san-pham", {}), ("chien-dich", {})):
        rr = sa.get(f"/api/bao-cao/{loai}/xuat", params=p)
        kiem(rr.status_code == 200 and load_workbook(io.BytesIO(rr.content)).sheetnames, f"tải Excel {loai} {p}")
    ws = load_workbook(io.BytesIO(sa.get("/api/bao-cao/san-pham/xuat").content)).active
    dau_cot = [c.value for c in ws[1]]
    kiem(not any("mua" in str(c).lower() or "lợi nhuận" in str(c).lower() for c in dau_cot), "tệp sản phẩm không có cột giá mua / lợi nhuận")
    kiem(nv2.get("/api/bao-cao/cong-viec/xuat").status_code == 403, "nhân viên không tải được")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
