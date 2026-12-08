"""Test Lượt 5A (08/12/2026): nền báo cáo + Mục tiêu doanh số + Báo cáo Telesales.
- Quyền mới (nhóm "Thống kê KPI (Báo cáo)"), nâng cấp CSDL cũ (mức 6) thêm quyền 1 lần.
- Cuộc gọi ghi kết quả gọi được / không nghe máy.
- Telesales: khách tạo trong kỳ -> đã gọi / gọi được / gọi nhỡ / chưa gọi -> lịch hẹn -> đơn / giá trị / đã thu / công nợ.
  Phạm vi: Xem tất cả / phòng ban trực thuộc / chỉ mình. Bấm số -> danh sách khách. Tải Excel theo quyền.
- Mục tiêu doanh số: đặt theo người × tháng (quyền Sửa), xem theo phạm vi, so với doanh thu thật; mục tiêu theo kỳ.

Chạy: .venv\\Scripts\\python tests\\test_bao_cao_luot5a.py
"""
import io
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l5a_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import bao_cao as BC, db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongTy, NhomQuyen, ThanhVien, TraoDoi  # noqa: E402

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
        for ten, nhom, phong in (("sa", "Sales Admin", "P. KINH DOANH"), ("tn", "Trưởng nhóm kinh doanh", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team CSKH"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        ids["ct"] = ven.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    from datetime import date
    ids = chuan_bi()
    sa, tn, nv1, nv2, kt = vao("sa"), vao("tn"), vao("nv1"), vao("nv2"), vao("kt")
    ch = sa.get("/api/cau-hinh").json()
    nguon, httt = ch["nguon_don"][0]["id"], ch["hinh_thuc_tt"][1]["id"]
    hom_nay = date.today()

    print("Quyền")
    q = set(sa.get("/api/toi").json().get("quyen") or {})
    kiem({"bao_cao_telesales", "download_bao_cao", "muc_tieu"} <= q, "Sales Admin có quyền Telesales / Download báo cáo / Mục tiêu")
    kiem(kt.get("/api/bao-cao/telesales").status_code == 403, "Kế toán (không có dòng Telesales) -> 403")
    kiem(sa.get("/api/bao-cao/khong-co").status_code == 404, "loại báo cáo lạ -> 404")
    with db.phien() as s:  # CSDL cũ ở mức 5 -> khởi động lại thêm quyền báo cáo 1 lần, không đè ô Quản trị đã sửa
        ct = s.get(CongTy, ids["ct"])
        ct.muc_nang_cap = 5
        n = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct.id, NhomQuyen.ten == "Trưởng nhóm kinh doanh"))
        n.quyen = {k: v for k, v in n.quyen.items() if not k.startswith("bao_cao") and k != "muc_tieu"} | {"bao_cao_khach": ["truy_cap", "xem_tat_ca"]}
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        n = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ids["ct"], NhomQuyen.ten == "Trưởng nhóm kinh doanh"))
        kiem("bao_cao_telesales" in n.quyen and "bao_cao_phong_ban" in n.quyen, "nâng cấp mức 6: thêm quyền báo cáo cho nhóm mặc định")
        kiem(n.quyen["bao_cao_khach"] == ["truy_cap", "xem_tat_ca"], "dòng Quản trị đã sửa giữ nguyên")
        kiem(s.get(CongTy, ids["ct"]).muc_nang_cap == 6, "ghi mức 6")

    print("Cuộc gọi có kết quả")
    k = {}
    for ten, pt in (("A", "nv1"), ("B", "nv1"), ("C", "nv1"), ("D", "nv2"), ("E", "nv2")):
        k[ten] = sa.post("/api/khach", json={"ten": f"Tiệm {ten}", "sdt": f"0907000{ord(ten):03d}", "phu_trach_id": ids[pt]}).json()
    r = nv1.post(f"/api/khach/{k['A']['id']}/trao-doi", json={"noi_dung": "Gọi báo giá", "loai": "cuoc_goi", "ket_qua_goi": "nho"})
    kiem(r.status_code == 200, "ghi cuộc gọi không nghe máy")
    nv1.post(f"/api/khach/{k['A']['id']}/trao-doi", json={"noi_dung": "Gọi lại được", "loai": "cuoc_goi", "ket_qua_goi": "duoc"})
    nv1.post(f"/api/khach/{k['B']['id']}/trao-doi", json={"noi_dung": "Không nghe", "loai": "cuoc_goi", "ket_qua_goi": "nho"})
    nv2.post(f"/api/khach/{k['D']['id']}/trao-doi", json={"noi_dung": "Cuộc gọi cũ (chưa ghi kết quả)", "loai": "cuoc_goi"})
    nv1.post(f"/api/khach/{k['C']['id']}/trao-doi", json={"noi_dung": "Ghi chú thường", "loai": "ghi_chu", "ket_qua_goi": "duoc"})
    kiem(nv1.post(f"/api/khach/{k['C']['id']}/trao-doi", json={"noi_dung": "x", "loai": "cuoc_goi", "ket_qua_goi": "bay"}).status_code == 400,
         "kết quả gọi lạ -> 400")
    td = nv1.get(f"/api/khach/{k['A']['id']}/trao-doi").json()
    kiem({t["ket_qua_goi"] for t in td if t["loai"] == "cuoc_goi"} == {"duoc", "nho"}, "trao đổi trả kết quả gọi")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi.ket_qua_goi).where(TraoDoi.noi_dung == "Ghi chú thường")) is None, "ghi chú thường không lưu kết quả gọi")

    print("Lịch hẹn + đơn")
    cv = nv1.post("/api/cong-viec", json={"ten": "Hẹn qua tiệm A", "khach": [k["A"]["id"]]}).json()
    x = nv1.post(f"/api/cong-viec/{cv['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5}).json()
    if x.get("trang_thai") != "xong":
        sa.post(f"/api/cong-viec/{cv['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5})
    nv2.post("/api/cong-viec", json={"ten": "Hẹn tiệm E", "khach": [k["E"]["id"]]})
    huy = nv1.post("/api/cong-viec", json={"ten": "Hẹn tiệm B (huỷ)", "khach": [k["B"]["id"]]}).json()
    sa.post(f"/api/cong-viec/{huy['id']}/trang-thai", json={"trang_thai": "huy", "ly_do": "khách bận"})

    def don(kid, gia, nguoi, thu=0):
        d = sa.post("/api/don-hang", json={"khach_id": kid, "nguon_don_id": nguon, "hinh_thuc_tt_id": httt, "nguoi_thuc_hien_id": nguoi,
                                           "ngay_dat": hom_nay.isoformat(), "dong": [{"ten": "Máy rửa xe", "so_luong": 2, "don_gia": gia}],
                                           "ck_kieu": "d", "ck_gia_tri": 100000}).json()
        if d["trang_thai"] == "cho_duyet":
            d = sa.post(f"/api/don-hang/{d['id']}/duyet").json()
        if thu:
            d = sa.post(f"/api/don-hang/{d['id']}/thu", json={"so_tien": thu}).json()
        return d

    d1 = don(k["A"]["id"], 1000000, ids["nv1"], thu=400000)
    kiem(d1["tong_cong"] == 1900000, "đơn A: 2 × 1.000.000 − CK 100.000 = 1.900.000")
    d2 = don(k["D"]["id"], 500000, ids["nv2"])
    cho = sa.post("/api/don-hang", json={"khach_id": k["E"]["id"], "nguon_don_id": nguon, "hinh_thuc_tt_id": httt,
                                         "dong": [{"ten": "x", "so_luong": 1, "don_gia": 999}]}).json()
    kiem(cho["trang_thai"] == "cho_duyet", "đơn E chờ duyệt (không tính)")

    print("Telesales — Sales Admin (cả công ty)")
    r = sa.get("/api/bao-cao/telesales").json()
    dong = {x["ten"]: x for x in r["dong"]}
    a = dong.get("NV1", {})
    kiem(a.get("khach") == 3 and a.get("goi") == 2 and a.get("duoc") == 1 and a.get("nho") == 1 and a.get("chua_goi") == 1,
         "NV1: 3 khách, đã gọi 2, gọi được 1 (A), gọi nhỡ 1 (B — A có lần nhỡ nhưng sau gọi được), chưa gọi 1")
    kiem(a.get("hen") == 1 and a.get("hen_xong") == 1 and a.get("chua_hen") == 2, "NV1: hẹn 1 (A, xong) — việc huỷ của B không tính")
    kiem(a.get("don") == 1 and a.get("gia_tri") == 1900000 and a.get("da_thu") == 400000 and a.get("cong_no") == 1500000 and a.get("chua_don") == 2,
         "NV1: 1 đơn, giá trị 1.900.000, đã thu 400.000, công nợ 1.500.000, 2 khách chưa có đơn")
    b = dong.get("NV2", {})
    kiem(b.get("khach") == 2 and b.get("goi") == 1 and b.get("duoc") == 0 and b.get("nho") == 0, "NV2: cuộc gọi cũ chưa ghi kết quả chỉ tính Đã gọi")
    kiem(b.get("hen") == 1 and b.get("hen_xong") == 0 and b.get("don") == 1 and b.get("gia_tri") == d2["tong_cong"], "NV2: hẹn chưa xong; đơn chờ duyệt không tính")
    kiem(r["tong"]["khach"] == 5 and r["tong"]["gia_tri"] == 1900000 + d2["tong_cong"], "dòng Tổng")
    r2 = sa.get("/api/bao-cao/telesales", params={"tg": "thang_truoc"}).json()
    kiem(r2["tong"]["khach"] == 0, "tháng trước: không có khách tạo")
    r3 = sa.get("/api/bao-cao/telesales", params={"tg": "thang_nay", "tg_goi": "thang_truoc"}).json()
    kiem(r3["tong"]["goi"] == 0 and r3["tong"]["khach"] == 5, "lọc thời gian gọi riêng (tháng trước -> chưa ai gọi)")
    r4 = sa.get("/api/bao-cao/telesales", params={"tg": "khoang", "tg_tu": hom_nay.isoformat(), "tg_den": hom_nay.isoformat()}).json()
    kiem(r4["tong"]["khach"] == 5, "khoảng ngày (hôm nay → hôm nay)")
    kiem(sa.get("/api/bao-cao/telesales", params={"tg": "khoang", "tg_tu": "2026-13-01"}).status_code == 400, "ngày sai -> 400")
    r5 = sa.get("/api/bao-cao/telesales", params={"phu_trach_id": ids["nv2"]}).json()
    kiem([x["ten"] for x in r5["dong"]] == ["NV2"], "lọc người phụ trách")
    r6 = sa.get("/api/bao-cao/telesales", params={"theo": "phong_ban"}).json()
    kiem({x["ten"] for x in r6["dong"]} == {"Team Bán lẻ", "Team CSKH"}, "báo cáo theo phòng ban")

    print("Bấm số -> danh sách khách")
    c = sa.get("/api/bao-cao/telesales/chi-tiet", params={"o": "nho", "nhom": ids["nv1"]}).json()
    kiem([x["ten"] for x in c["khach"]] == ["Tiệm B"], "ô Gọi nhỡ của NV1 -> Tiệm B")
    c = sa.get("/api/bao-cao/telesales/chi-tiet", params={"o": "chua_don"}).json()
    kiem(c["so"] == 3 and c["tieu_de"] == "Chưa có đơn hàng", "ô Chưa có đơn (cả bảng) -> 3 khách")
    kiem(sa.get("/api/bao-cao/telesales/chi-tiet", params={"o": "xyz"}).status_code == 400, "ô lạ -> 400")

    print("Phạm vi")
    r = nv1.get("/api/bao-cao/telesales").json()
    kiem([x["ten"] for x in r["dong"]] == ["NV1"] and r["tong"]["khach"] == 3, "Nhân viên chỉ thấy số của mình")
    kiem(nv1.get("/api/bao-cao/telesales/chi-tiet", params={"o": "khach", "nhom": ids["nv2"]}).json()["so"] == 0, "nhân viên không xem được khách người khác")
    r = tn.get("/api/bao-cao/telesales").json()
    kiem({x["ten"] for x in r["dong"]} == {"NV1", "NV2"}, "Trưởng nhóm (phòng ban trực thuộc) thấy NV1 + NV2")

    print("Tải Excel")
    rr = sa.get("/api/bao-cao/telesales/xuat")
    kiem(rr.status_code == 200, "Sales Admin tải được")
    ws = load_workbook(io.BytesIO(rr.content)).active
    hang = [[c.value for c in r] for r in ws.iter_rows()]
    kiem(hang[0][0] == "Người phụ trách" and hang[-1][0] == "Tổng" and hang[-1][1] == 5, "tệp: tiêu đề + dòng Tổng")
    kiem(nv1.get("/api/bao-cao/telesales/xuat").status_code == 403, "Nhân viên không có Download báo cáo -> 403")

    print("Mục tiêu doanh số")
    nam = hom_nay.year
    thang = [0] * 12
    thang[hom_nay.month - 1] = 5000000
    kiem(nv1.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": ids["nv1"], "thang": thang}]}).status_code == 403, "nhân viên không đặt mục tiêu")
    r = sa.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": ids["nv1"], "thang": thang}, {"nguoi_id": ids["nv2"], "thang": [1000000] * 12}]})
    kiem(r.status_code == 200 and r.json()["so_o"] == 13, "Sales Admin đặt mục tiêu (13 ô)")
    r = sa.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": ids["nv1"], "thang": thang}]})
    kiem(r.json()["so_o"] == 0, "lưu lại không đổi -> 0 ô")
    kiem(sa.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": ids["nv1"], "thang": [1] * 11}]}).status_code == 400, "thiếu tháng -> 400")
    kiem(sa.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": ids["nv1"], "thang": [-5] + [0] * 11}]}).status_code == 400, "số âm -> 400")
    kiem(sa.put("/api/muc-tieu", json={"nam": nam, "dong": [{"nguoi_id": 99999, "thang": [0] * 12}]}).status_code == 400, "người ngoài công ty -> 400")
    m = sa.get("/api/muc-tieu", params={"nam": nam}).json()
    x = {n["ho_ten"]: n for n in m["nguoi"]}
    kiem(x["NV1"]["thang"][hom_nay.month - 1] == 5000000 and x["NV1"]["thuc_te"][hom_nay.month - 1] == 1900000, "xem mục tiêu + doanh thu thật tháng này")
    kiem(m["sua_duoc"] is True and {"SA", "TN", "NV1", "NV2", "KT"} <= set(x), "Sales Admin thấy cả công ty, sửa được")
    m = nv1.get("/api/muc-tieu", params={"nam": nam}).json()
    kiem([n["ho_ten"] for n in m["nguoi"]] == ["NV1"] and m["sua_duoc"] is False, "nhân viên chỉ thấy mục tiêu của mình")
    m = tn.get("/api/muc-tieu", params={"nam": nam}).json()
    kiem({n["ho_ten"] for n in m["nguoi"]} >= {"NV1", "NV2", "TN"} and "KT" not in {n["ho_ten"] for n in m["nguoi"]}, "Trưởng nhóm thấy người trong phòng")
    with db.phien() as s:
        a, b = BC.ky({"tg": "thang_nay"})
        mt = BC.muc_tieu_ky(s, ids["ct"], a, b, None)
        kiem(mt.get(ids["nv1"]) == 5000000 and mt.get(ids["nv2"]) == 1000000, "mục tiêu theo kỳ (tháng này)")
        a, b = BC.ky({"tg": "nam_nay"})
        kiem(BC.muc_tieu_ky(s, ids["ct"], a, b, [ids["nv2"]]) == {ids["nv2"]: 12000000}, "mục tiêu cả năm = tổng 12 tháng")
        from datetime import date as D
        a = D(nam, hom_nay.month, 1)
        mt = BC.muc_tieu_ky(s, ids["ct"], a, D(nam, hom_nay.month, 8) if hom_nay.month else a, [ids["nv1"]])
        kiem(0 < mt.get(ids["nv1"], 0) < 5000000, "kỳ ngắn hơn 1 tháng -> chia theo số ngày")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
