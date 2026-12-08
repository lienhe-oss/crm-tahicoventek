"""Test Lượt 5B (08/12/2026): Báo cáo Khách hàng — Tổng quan · Tỷ lệ chuyển đổi · Chân dung · Chu kỳ · Thời gian mua hàng.
Phạm vi xem (Xem tất cả / phòng ban / chỉ mình), bấm ô ma trận -> danh sách, tải Excel từng kiểu.

Chạy: .venv\\Scripts\\python tests\\test_bao_cao_khach_luot5b.py
"""
import io
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5b_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, NhatKy, NhomQuyen, ThanhVien, bay_gio  # noqa: E402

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
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    sa, tn, nv1, kt = vao("sa"), vao("tn"), vao("nv1"), vao("kt")
    ch = sa.get("/api/cau-hinh").json()
    nguon_don, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    gd = sorted(ch["giai_doan"], key=lambda x: x["thu_tu"])
    ng = ch["nguon"]
    nhom = ch["nhom"]
    hom_nay = date.today()

    k = {}
    mau = [("A", "nv1", 0, 0, "ca_nhan", "TP.HCM", "nam", f"{hom_nay.year - 30}-01-01"),
           ("B", "nv1", 0, 1, "tiem", "TP.HCM", "", ""),
           ("C", "nv1", 1, 1, "ca_nhan", "Hà Nội", "nu", f"{hom_nay.year - 45}-06-01"),
           ("D", "nv2", 1, 0, "doanh_nghiep", "Đà Nẵng", "", ""),
           ("E", "nv2", 2, 2, "ca_nhan", "", "nam", f"{hom_nay.year - 20}-02-02")]
    for ten, pt, i_ng, i_nh, loai, tinh, gt, ns in mau:
        k[ten] = sa.post("/api/khach", json={"ten": f"Khách {ten}", "sdt": f"0908000{ord(ten):03d}", "phu_trach_id": ids[pt],
                                              "nguon_id": ng[i_ng]["id"], "nhom_id": nhom[i_nh]["id"], "loai_khach": loai, "tinh": tinh,
                                              "gioi_tinh": gt, "ngay_sinh": ns}).json()
    cu = sa.post("/api/khach", json={"ten": "Khách cũ", "sdt": "0908999999", "phu_trach_id": ids["nv1"], "nguon_id": ng[0]["id"]}).json()
    with db.phien() as s:  # khách cũ tạo 3 tháng trước
        s.get(KhachHang, cu["id"]).tao_luc = bay_gio() - timedelta(days=95)

    # Tương tác / hoạt động / đơn
    nv1.post(f"/api/khach/{k['A']['id']}/trao-doi", json={"noi_dung": "gọi", "loai": "cuoc_goi", "ket_qua_goi": "duoc"})
    nv1.post(f"/api/khach/{k['B']['id']}/trao-doi", json={"noi_dung": "ghi chú", "loai": "ghi_chu"})
    nv1.post("/api/cong-viec", json={"ten": "Hẹn A", "khach": [k["A"]["id"]]})
    cd = sa.post("/api/chien-dich", json={"ten": "Chăm khách mới", "tham_gia_kieu": "nhan_vien", "nguoi": [{"nguoi_dung_id": ids["sa"]}]}).json()
    sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k["C"]["id"], "phu_trach_id": ids["sa"]})
    sa.post("/api/bao-gia", json={"khach_id": k["B"]["id"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]})

    def don(kid, gia, ngay=None):
        d = sa.post("/api/don-hang", json={"khach_id": kid, "nguon_don_id": nguon_don, "hinh_thuc_tt_id": httt,
                                           "ngay_dat": (ngay or hom_nay).isoformat(), "dong": [{"ten": "Máy", "so_luong": 1, "don_gia": gia}]}).json()
        if d["trang_thai"] == "cho_duyet":
            d = sa.post(f"/api/don-hang/{d['id']}/duyet").json()
        return d

    don(k["A"]["id"], 3000000)
    don(k["A"]["id"], 1000000)
    don(k["D"]["id"], 5000000)
    don(cu["id"], 2000000)  # khách cũ mua trong kỳ
    don(cu["id"], 700000, hom_nay - timedelta(days=80))  # đơn cũ (lần mua đầu)

    # Đổi mối quan hệ: A sang bước 3 sau 0 ngày; C sang bước 3, nhật ký lùi 4 ngày tạo khách -> 4 ngày
    dich = gd[2]["id"]
    sa.post(f"/api/khach/{k['A']['id']}/giai-doan", json={"giai_doan_id": dich, "ly_do": "chốt"})
    sa.post(f"/api/khach/{k['C']['id']}/giai-doan", json={"giai_doan_id": dich, "ly_do": "chốt"})
    with db.phien() as s:
        x = s.get(KhachHang, k["C"]["id"])
        x.tao_luc = x.tao_luc - timedelta(days=4) if hom_nay.day > 4 else x.tao_luc
        lui_c = 4 if hom_nay.day > 4 else 0

    print("Tổng quan")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "tong_quan"}).json()
    kiem(r["tong"] == 5, "5 khách tạo tháng này (khách cũ không tính)")
    kiem(sum(r["tang_truong"]["gt"]) == 5 and len(r["tang_truong"]["nhan"]) >= 28, "tăng trưởng theo ngày cả tháng")
    mqh = {x["ten"]: x["gt"] for x in r["theo_mqh"]}
    kiem(mqh.get(gd[2]["ten"]) == 2 and sum(mqh.values()) == 5, "khách theo MQH (2 ở bước 3)")
    nv = {x["ten"]: x for x in r["nhan_vien"]}
    kiem(nv["NV1"]["tong"] == 3 and nv["NV2"]["tong"] == 2, "ma trận nhân viên × MQH")
    kiem({x["ten"] for x in r["phong_ban"]} == {"Team Bán lẻ", "Team CSKH"}, "ma trận phòng ban × MQH")
    r2 = sa.get("/api/bao-cao/khach-hang", params={"kieu": "tong_quan", "tg": "moi_luc"}).json()
    kiem(r2["tong"] == 6, "Mọi lúc: có cả khách cũ")
    c = sa.get("/api/bao-cao/khach-hang/chi-tiet", params={"nguoi": ids["nv1"], "mqh": dich}).json()
    kiem({x["ten"] for x in c["khach"]} == {"Khách A", "Khách C"}, "bấm ô NV1 × bước 3 -> A, C")
    kiem(sa.get("/api/bao-cao/khach-hang", params={"kieu": "abc"}).status_code == 400, "kiểu lạ -> 400")

    print("Phạm vi")
    kiem(nv1.get("/api/bao-cao/khach-hang").status_code == 403, "nhân viên kinh doanh (không có dòng Khách hàng) -> 403")
    r = tn.get("/api/bao-cao/khach-hang", params={"kieu": "tong_quan"}).json()
    kiem(r["tong"] == 3 and [x["ten"] for x in r["nhan_vien"]] == ["NV1"], "Trưởng nhóm Team Bán lẻ chỉ thấy NV1 (phòng mình)")
    r = kt.get("/api/bao-cao/khach-hang", params={"kieu": "tong_quan"}).json()
    kiem(r["tong"] == 5, "Kế toán (Xem tất cả) thấy cả công ty")

    print("Tỷ lệ chuyển đổi")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "chuyen_doi"}).json()
    b = {x["ten"]: x for x in r["buoc"]}
    kiem(b["Khách hàng mới"]["so"] == 5 and len(b["Khách hàng mới"]["chi_tiet"]) == 3, "bước 1: 5 khách, 3 nguồn")
    kiem(b["Tương tác"]["so"] == 2, "bước 2: 2 khách có ghi chú / cuộc gọi (dòng hệ thống không tính)")
    kiem(b["Hoạt động"]["so"] == 2, "bước 3: A (công việc) + C (cơ hội)")
    cv = {x["ten"]: x["gt"] for x in b["Đơn hàng"]["chi_tiet"]}
    kiem(b["Đơn hàng"]["so"] == 2 and cv["Báo giá"] == 1 and cv["Đơn hàng"] == 3, "bước 4: 1 báo giá, 3 đơn, 2 khách mua")
    kiem(b["Doanh thu"]["so"] == 9000000 and r["ty_le_don_khach"] == 1.5, "bước 5: doanh thu 9.000.000 (khách cũ không tính); 1,5 đơn / khách")

    print("Chân dung")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "chan_dung"}).json()
    so_nguon = {x["ten"]: x["gt"] for x in r["so_nguon"]}
    kiem(so_nguon.get(ng[0]["ten"]) == 2 and so_nguon.get(ng[1]["ten"]) == 2, "số khách theo nguồn")
    tien_nguon = {x["ten"]: x["gt"] for x in r["tien_nguon"]}
    kiem(tien_nguon.get(ng[0]["ten"]) == 6000000 and tien_nguon.get(ng[1]["ten"]) == 5000000,
         "doanh thu theo nguồn = đơn trong kỳ (có khách cũ 2.000.000, không có đơn 80 ngày trước)")
    kiem({x["ten"]: x["gt"] for x in r["so_loai"]} == {"Cá nhân": 3, "Tiệm / cửa hàng": 1, "Doanh nghiệp": 1}, "theo loại khách")
    kiem({x["ten"]: x["gt"] for x in r["so_tinh"]}.get("TP.HCM") == 2, "theo tỉnh")
    kiem({x["ten"]: x["gt"] for x in r["gioi_tinh"]} == {"Nam": 2, "Nữ": 1, "Chưa rõ": 2}, "theo giới tính")
    tuoi = {x["ten"]: x["gt"] for x in r["tuoi"]}
    kiem(tuoi["18–25"] + tuoi["26–30"] + tuoi["41–50"] + tuoi["31–35"] == 3 and tuoi["41–50"] == 1, "theo độ tuổi (chỉ khách cá nhân có ngày sinh)")
    kiem([x["gt"] for x in r["chien_dich"]] == [1], "theo chiến dịch: 1 khách")
    nvd = {x["ten"]: x for x in r["nhan_vien"]}
    kiem(nvd["NV1"]["moi"] == 3 and nvd["NV1"]["da_mua"] == 1 and nvd["NV2"]["da_mua"] == 1, "tạo mới vs đã mua theo nhân viên")

    print("Chu kỳ khách hàng")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "chu_ky"}).json()
    kiem(r["mqh_dich"] is None and r["dong"] == [], "chưa chọn MQH đích -> chưa tính")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "chu_ky", "mqh_dich": dich, "so_ngay": 7}).json()
    kiem(r["da_chuyen"] == 2 and r["tb_ngay"] == lui_c / 2, f"2 khách đã sang bước 3, trung bình {lui_c / 2} ngày")
    kiem(all(len(x["o"]) == 7 for x in r["dong"]) and sum(x["so"] for x in r["dong"]) == 5, "bảng: đủ 7 cột ngày, tổng 5 khách")
    hom = [x for x in r["dong"] if x["nhan"] == hom_nay.strftime("%d/%m/%Y")]
    kiem(hom and hom[0]["o"][0] == round(100 / hom[0]["so"], 1) and hom[0]["o"][1] is None, "dòng hôm nay: ngày 1 = A đã chuyển; ngày 2 chưa tới")
    kiem(sa.get("/api/bao-cao/khach-hang", params={"kieu": "chu_ky", "mqh_dich": dich, "so_ngay": 500}).status_code == 400, "số ngày > 90 -> 400")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy.id).where(NhatKy.hanh_dong == "doi_giai_doan")) is not None, "mốc lấy từ nhật ký đổi MQH")

    print("Thời gian mua hàng")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "mua_hang"}).json()
    kiem([x["ten"] for x in r["khach"]] == ["Khách D", "Khách A", "Khách cũ"], "khách mua trong kỳ, doanh thu giảm dần (cả khách cũ)")
    a = r["khach"][1]
    kiem(a["doanh_thu"] == 4000000 and a["so_don"] == 2, "Khách A: 2 đơn, 4.000.000")
    kiem(r["khach"][2]["dau"] == (hom_nay - timedelta(days=80)).isoformat() and r["khach"][2]["doanh_thu"] == 2000000,
         "khách cũ: lần mua đầu = 80 ngày trước, doanh thu chỉ tính trong kỳ")
    kiem(r["tong_doanh_thu"] == 11000000 and r["tong_don"] == 4, "dòng tổng")
    r = sa.get("/api/bao-cao/khach-hang", params={"kieu": "mua_hang", "trang_thai": "chua_mua"}).json()
    kiem({x["ten"] for x in r["khach"]} == {"Khách B", "Khách C", "Khách E"}, "khách tạo trong kỳ chưa mua")

    print("Tải Excel")
    for kieu in ("tong_quan", "chuyen_doi", "chan_dung", "chu_ky", "mua_hang"):
        rr = sa.get("/api/bao-cao/khach-hang/xuat", params={"kieu": kieu, "mqh_dich": dich})
        ok = rr.status_code == 200 and load_workbook(io.BytesIO(rr.content)).sheetnames
        kiem(bool(ok), f"tải Excel kiểu {kieu}")
    ws = load_workbook(io.BytesIO(sa.get("/api/bao-cao/khach-hang/xuat", params={"kieu": "mua_hang"}).content)).active
    kiem(ws["A1"].value == "Mã KH" and ws["B2"].value == "Khách D" and ws["F2"].value == 5000000, "tệp thời gian mua hàng đúng cột / số")
    kiem(tn.get("/api/bao-cao/khach-hang/xuat").status_code == 403, "Trưởng nhóm không có Download báo cáo -> 403")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
