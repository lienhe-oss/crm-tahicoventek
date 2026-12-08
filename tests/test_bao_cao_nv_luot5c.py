"""Test Lượt 5C (08/12/2026): Báo cáo Phòng ban + Nhân viên.
- Tổng quan: mục tiêu · doanh số (trước CK) · doanh thu · đã thu theo người; so sánh kỳ trước; 12 tháng của 1 người.
- Thống kê tổng hợp: KH phụ trách · tìm mới · ghi chú · cuộc gọi · công việc · báo giá · đơn · doanh thu · đã thu.
- Báo cáo công việc: kế hoạch (tạo trước kỳ, hạn trong kỳ) vs phát sinh (tạo trong kỳ) + % hoàn thành.
- Khách hàng tạo mới. Phạm vi: chọn phòng / người ngoài phạm vi bị chặn. Tải Excel.

Chạy: .venv\\Scripts\\python tests\\test_bao_cao_nv_luot5c.py
"""
import io
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5c_")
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
from app.models import BoPhan, CongViec, NhomQuyen, ThanhVien  # noqa: E402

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
    hom_nay = date.today()
    dau_thang = hom_nay.replace(day=1)

    k1 = nv1.post("/api/khach", json={"ten": "Tiệm nv1 tự tìm", "sdt": "0909000001", "nguon_id": ch["nguon"][0]["id"]}).json()
    k2 = sa.post("/api/khach", json={"ten": "Tiệm giao nv1", "sdt": "0909000002", "phu_trach_id": ids["nv1"]}).json()
    k3 = sa.post("/api/khach", json={"ten": "Tiệm nv2", "sdt": "0909000003", "phu_trach_id": ids["nv2"]}).json()
    nv1.post(f"/api/khach/{k1['id']}/trao-doi", json={"noi_dung": "ghi chú 1", "loai": "ghi_chu"})
    nv1.post(f"/api/khach/{k2['id']}/trao-doi", json={"noi_dung": "ghi chú 2", "loai": "ghi_chu"})
    nv1.post(f"/api/khach/{k2['id']}/trao-doi", json={"noi_dung": "gọi", "loai": "cuoc_goi", "ket_qua_goi": "duoc"})
    sa.post("/api/bao-gia", json={"khach_id": k1["id"], "nguoi_thuc_hien_id": ids["nv1"], "dong": [{"ten": "x", "so_luong": 1, "don_gia": 100000}]})

    def don(kid, nguoi, gia, sl=2, thu=0):
        d = sa.post("/api/don-hang", json={"khach_id": kid, "nguon_don_id": nguon_don, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": nguoi,
                                           "ngay_dat": hom_nay.isoformat(), "ck_kieu": "pt", "ck_gia_tri": 10,
                                           "dong": [{"ten": "Máy", "so_luong": sl, "don_gia": gia}]}).json()
        if d["trang_thai"] == "cho_duyet":
            d = sa.post(f"/api/don-hang/{d['id']}/duyet").json()
        if thu:
            sa.post(f"/api/don-hang/{d['id']}/thu", json={"so_tien": thu})
        return d

    d1 = don(k1["id"], ids["nv1"], 1000000, thu=500000)  # doanh số 2.000.000, doanh thu 1.800.000
    d2 = don(k2["id"], ids["nv1"], 500000, sl=1)          # 500.000 / 450.000
    d3 = don(k3["id"], ids["nv2"], 3000000, sl=1)         # 3.000.000 / 2.700.000
    kiem((d1["tong_cong"], d2["tong_cong"], d3["tong_cong"]) == (1800000, 450000, 2700000), "đơn CK 10%: 1.800.000 / 450.000 / 2.700.000")
    thang = [0] * 12
    thang[hom_nay.month - 1] = 5000000
    sa.put("/api/muc-tieu", json={"nam": hom_nay.year, "dong": [{"nguoi_id": ids["nv1"], "thang": thang}]})

    # Công việc nv1: 1 việc kế hoạch (tạo trước đầu tháng, hạn trong tháng), 1 phát sinh (đã xong), 1 việc huỷ phát sinh
    kh = nv1.post("/api/cong-viec", json={"ten": "Kế hoạch: gọi lại tiệm", "khach": [k2["id"]]}).json()
    ps = nv1.post("/api/cong-viec", json={"ten": "Phát sinh: giao mẫu"}).json()
    x = nv1.post(f"/api/cong-viec/{ps['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5}).json()
    if x.get("trang_thai") != "xong":
        sa.post(f"/api/cong-viec/{ps['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5})
    huy = nv1.post("/api/cong-viec", json={"ten": "Phát sinh: huỷ"}).json()
    sa.post(f"/api/cong-viec/{huy['id']}/trang-thai", json={"trang_thai": "huy", "ly_do": "thử"})
    with db.phien() as s:
        c = s.get(CongViec, kh["id"])
        truoc = datetime(dau_thang.year, dau_thang.month, 1, tzinfo=timezone.utc) - timedelta(days=3)
        c.tao_luc = truoc
        c.bat_dau = truoc
        c.ket_thuc = datetime.now(timezone.utc) + timedelta(hours=1) if hom_nay.day < 28 else datetime.now(timezone.utc) - timedelta(hours=1)

    print("Phòng ban — Tổng quan")
    r = sa.get("/api/bao-cao/phong-ban").json()
    nv = {x["ten"]: x for x in r["nhan_vien"]}
    kiem(r["so_nguoi"] == 5 and set(nv) == {"SA", "TN", "NV1", "NV2", "KT"}, "Tất cả phòng: 5 người")
    kiem(nv["NV1"]["doanh_so"] == 2500000 and nv["NV1"]["doanh_thu"] == 2250000 and nv["NV1"]["da_thu"] == 500000 and nv["NV1"]["muc_tieu"] == 5000000,
         "NV1: doanh số 2.500.000 (trước CK), doanh thu 2.250.000, đã thu 500.000, mục tiêu 5.000.000")
    kiem(r["tong"]["doanh_thu"] == 4950000 and r["tong"]["don"] == 3, "tổng phòng: 4.950.000, 3 đơn")
    kiem(r["nhan_vien"][0]["ten"] == "NV2", "sắp doanh thu cao trước")
    kiem(len(r["so_sanh"]["ky_nay"]) == len(r["so_sanh"]["ky_truoc"]) == len(r["so_sanh"]["nhan"]) and sum(r["so_sanh"]["ky_nay"]) == 4950000,
         "so sánh doanh thu theo ngày với kỳ trước")
    r = sa.get("/api/bao-cao/phong-ban", params={"phong_ban_id": ids["pb_nv1"]}).json()
    kiem({x["ten"] for x in r["nhan_vien"]} == {"TN", "NV1"}, "chọn Team Bán lẻ: TN + NV1")
    r = sa.get("/api/bao-cao/phong-ban", params={"phong_ban_id": ids["pb_sa"]}).json()
    kiem({x["ten"] for x in r["nhan_vien"]} == {"SA", "TN", "NV1", "NV2"}, "chọn P. KINH DOANH: gồm cả phòng con")
    kiem(sa.get("/api/bao-cao/phong-ban", params={"phong_ban_id": 99999}).status_code == 400, "phòng lạ -> 400")

    print("Phạm vi")
    r = tn.get("/api/bao-cao/phong-ban").json()
    kiem({x["ten"] for x in r["nhan_vien"]} == {"TN", "NV1"} and [p["id"] for p in r["lua_chon"]["phong_ban"]] == [ids["pb_tn"]],
         "Trưởng nhóm: chỉ người + phòng của mình")
    r = tn.get("/api/bao-cao/phong-ban", params={"phong_ban_id": ids["pb_nv2"]}).json()
    kiem(r["nhan_vien"] == [], "Trưởng nhóm chọn phòng khác: không thấy ai")
    r = nv1.get("/api/bao-cao/phong-ban").json()
    kiem([x["ten"] for x in r["nhan_vien"]] == ["NV1"], "nhân viên: chỉ mình")
    kiem(nv1.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv2"]}).status_code == 403, "nhân viên xem người khác -> 403")
    kiem(tn.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv1"]}).status_code == 200, "Trưởng nhóm xem NV1 (cùng phòng)")
    kiem(tn.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv2"]}).status_code == 403, "Trưởng nhóm xem NV2 (phòng khác) -> 403")
    kiem(kt.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv2"]}).status_code == 200, "Kế toán (xem tất cả) xem được NV2")

    print("Thống kê tổng hợp")
    r = sa.get("/api/bao-cao/phong-ban", params={"kieu": "tong_hop"}).json()
    a = {x["ten"]: x for x in r["dong"]}["NV1"]
    kiem(a["khach"] == 2 and a["tim_moi"] == 1, "NV1: phụ trách 2 khách, tự tìm 1")
    kiem(a["ghi_chu"] == 2 and a["goi"] == 1 and a["bao_gia"] == 1 and a["don"] == 2, "NV1: 2 ghi chú, 1 cuộc gọi, 1 báo giá, 2 đơn")
    kiem(a["cong_viec"] == 2, "NV1: 2 công việc có hạn trong kỳ (việc huỷ không tính)")
    kiem(a["doanh_thu"] == 2250000 and a["da_thu"] == 500000, "NV1: doanh thu + đã thu")

    print("Nhân viên — Tổng quan / Công việc / Khách mới")
    r = nv1.get("/api/bao-cao/nhan-vien").json()
    kiem(r["nguoi_id"] == ids["nv1"] and r["tong"]["doanh_thu"] == 2250000, "mặc định xem chính mình")
    kiem(r["thang"]["muc_tieu"][hom_nay.month - 1] == 5000000 and r["thang"]["doanh_thu"][hom_nay.month - 1] == 2250000, "12 tháng: mục tiêu + doanh thu")
    r = sa.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv1"], "kieu": "cong_viec"}).json()
    kiem(r["ke_hoach"]["so"] == 1 and r["ke_hoach"]["viec"][0]["ten"].startswith("Kế hoạch") and r["ke_hoach"]["viec"][0]["khach"][0]["ten"] == "Tiệm giao nv1",
         "kế hoạch: 1 việc tạo trước kỳ, có khách")
    kiem(r["phat_sinh"]["so"] == 2 and r["phat_sinh"]["xong"] == 1 and r["phat_sinh"]["pt"] == 100.0, "phát sinh: 2 việc, xong 1 = 100% (việc huỷ không tính %)")
    kiem(r["cham_soc"]["so"] == 2, "khách được chăm sóc trong kỳ: 2")
    kiem(sa.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv2"], "kieu": "cong_viec"}).json()["ke_hoach"]["pt"] is None,
         "không có việc -> % trống (không 'undefined%')")
    kiem(sa.get("/api/bao-cao/nhan-vien", params={"kieu": "cong_viec", "tg": "moi_luc"}).status_code == 400, "công việc + Mọi lúc -> 400")
    r = sa.get("/api/bao-cao/nhan-vien", params={"nguoi_id": ids["nv1"], "kieu": "khach_moi"}).json()
    kiem(r["tong"] == 2 and sum(r["theo_ngay"]["gt"]) == 2, "khách tạo mới của NV1: 2")
    r = sa.get("/api/bao-cao/phong-ban", params={"kieu": "khach_moi"}).json()
    kiem(r["tong"] == 3, "khách tạo mới cả công ty: 3")
    kiem(sa.get("/api/bao-cao/phong-ban", params={"kieu": "xyz"}).status_code == 400, "kiểu lạ -> 400")

    print("Tải Excel")
    for loai, kieu in (("phong-ban", "tong_quan"), ("phong-ban", "tong_hop"), ("phong-ban", "khach_moi"),
                       ("nhan-vien", "tong_quan"), ("nhan-vien", "cong_viec"), ("nhan-vien", "tong_hop")):
        rr = sa.get(f"/api/bao-cao/{loai}/xuat", params={"kieu": kieu, "nguoi_id": ids["nv1"]})
        kiem(rr.status_code == 200 and load_workbook(io.BytesIO(rr.content)).sheetnames, f"tải Excel {loai} / {kieu}")
    ws = load_workbook(io.BytesIO(sa.get("/api/bao-cao/phong-ban/xuat", params={"kieu": "tong_hop"}).content)).active
    hang = {r[0].value: [c.value for c in r] for r in ws.iter_rows(min_row=2)}
    kiem(hang["NV1"][2] == 2 and hang["NV1"][-2] == 2250000, "tệp tổng hợp: cột đúng")
    kiem(nv2.get("/api/bao-cao/phong-ban/xuat").status_code == 403, "nhân viên không tải được")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
