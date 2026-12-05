"""Test Lượt 1D (05/12/2026): thao tác hàng loạt (người phụ trách, mối quan hệ, nhóm, nguồn, người liên quan) + hoàn tác 24 giờ,
gộp khách chọn từng ô. Luôn kiểm: không vượt quyền, không ghi đè việc người khác làm sau, có nhật ký.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1d.py
"""
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1d_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, LoHangLoat, NhomQuyen, ThanhVien, bay_gio  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        ids = {}
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv3", "Nhân viên kinh doanh", "Team Bán lẻ")):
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
    qt, nv1, nv2 = vao("qt"), vao("nv1"), vao("nv2")
    ch = qt.get("/api/cau-hinh").json()
    gd = {g["ten"]: g for g in ch["giai_doan"]}
    nguon = [n["id"] for n in ch["nguon"]]
    nhom = [n["id"] for n in ch["nhom"]]

    def tao(c, ten, sdt, **d):
        r = c.post("/api/khach", json=dict({"ten": ten, "sdt": sdt}, **d))
        assert r.status_code == 200, r.text
        return r.json()["id"]

    def hl(c, ds, hd, gt):
        return c.post("/api/khach/hang-loat", json={"ids": ds, "hanh_dong": hd, "gia_tri": gt})

    def ct(kid):
        return qt.get(f"/api/khach/{kid}").json()

    a = [tao(nv1, f"Khách A{i}", f"091400000{i}", nguon_ids=[nguon[0]]) for i in range(3)]
    b = tao(nv2, "Khách B của NV2", "0914000009")

    print("Kiểm đầu vào")
    kiem(hl(qt, a, "xoa_het", 1).status_code == 400, "thao tác lạ -> 400")
    kiem(qt.post("/api/khach/hang-loat", json={"ids": ["x"], "hanh_dong": "doi_nhom", "gia_tri": None}).status_code == 400, "id sai kiểu -> 400")
    kiem(hl(qt, list(range(1, 1003)), "doi_nhom", None).status_code == 400, "quá 1000 khách -> 400")

    print("Đổi người phụ trách (giữ người cũ làm người liên quan)")
    r = hl(qt, a, "doi_phu_trach", {"id": ids["nv3"], "giu_nguoi_cu": True}).json()
    kiem(r["thanh_cong"] == 3 and r["lo_id"] and r["so_thay_doi"] == 3, "đổi 3 khách, có lô hoàn tác")
    x = ct(a[0])
    kiem(x["phu_trach_id"] == ids["nv3"] and x["lien_quan"] == [ids["nv1"]], "người mới phụ trách, người cũ thành người liên quan")
    kiem(nv1.get(f"/api/khach/{a[0]}").status_code == 200, "người cũ vẫn xem được")
    lo_pt = r["lo_id"]
    r = hl(nv1, [b], "doi_phu_trach", ids["nv1"]).json()
    kiem(r["thanh_cong"] == 0 and len(r["loi"]) == 1 and r["lo_id"] is None, "nhân viên không chuyển khách người khác (lỗi riêng, không có lô)")

    print("Mối quan hệ (bắt buộc lý do)")
    can = [g for g in ch["giai_doan"] if g["can_ly_do"]][0]
    r = hl(qt, a, "doi_giai_doan", {"id": can["id"]}).json()
    kiem(r["thanh_cong"] == 0 and len(r["loi"]) == 3, "thiếu lý do -> mọi khách lỗi")
    r = hl(qt, a, "doi_giai_doan", {"id": can["id"], "ly_do": "Sai số"}).json()
    kiem(r["thanh_cong"] == 3 and ct(a[1])["giai_doan_id"] == can["id"] and ct(a[1])["lien_he_cuoi"], "có lý do -> đổi được, có liên hệ lần cuối")
    lo_gd = r["lo_id"]

    print("Nhóm / nguồn / người liên quan")
    r = hl(qt, a, "doi_nhom", nhom[1]).json()
    kiem(r["thanh_cong"] == 3 and ct(a[2])["nhom_id"] == nhom[1], "chỉ định nhóm")
    r = hl(qt, a, "doi_nguon", {"ids": [nguon[2]], "cach": "them"}).json()
    kiem(ct(a[0])["nguon_ids"] == [nguon[0], nguon[2]], "thêm nguồn, giữ nguồn cũ")
    r = hl(qt, a, "doi_nguon", {"ids": [nguon[3]], "cach": "thay"}).json()
    x = ct(a[0])
    kiem(x["nguon_ids"] == [nguon[0], nguon[3]] and x["nguon_id"] == nguon[0], "thay nguồn: vẫn giữ nguồn đầu tiên")
    kiem(hl(qt, a, "doi_nguon", {"ids": [], "cach": "them"}).json()["thanh_cong"] == 0, "không chọn nguồn -> lỗi")
    lo_nguon = r["lo_id"]
    r = hl(qt, a, "doi_nguoi_xem", {"ids": [ids["nv2"]], "cach": "them"}).json()
    kiem(sorted(ct(a[0])["lien_quan"]) == sorted([ids["nv1"], ids["nv2"]]), "thêm người liên quan")
    r = hl(qt, a, "doi_nguoi_xem", {"ids": [ids["nv2"]], "cach": "chi"}).json()
    kiem(ct(a[0])["lien_quan"] == [ids["nv2"]], "chỉ những người này")
    lo_chi = r["lo_id"]
    r = hl(qt, a, "doi_nguoi_xem", {"ids": [ids["nv3"]], "cach": "them"}).json()
    kiem(ct(a[0])["lien_quan"] == [ids["nv2"]] and r["so_thay_doi"] == 0 and r["lo_id"] is None,
         "thêm người phụ trách làm người liên quan -> không đổi gì, không tạo lô")
    kiem(hl(qt, a, "doi_nguoi_xem", {"ids": [1], "cach": "lung_tung"}).json()["thanh_cong"] == 0, "cách lạ -> lỗi")
    nk = qt.get(f"/api/khach/{a[0]}/nhat-ky").json()
    kiem(any(n["hanh_dong"] == "bo_lien_quan" for n in nk) and any(n["hanh_dong"] == "them_lien_quan" for n in nk), "người liên quan có nhật ký")

    print("Hoàn tác")
    kiem(nv2.post(f"/api/hang-loat/{lo_chi}/hoan-tac").status_code == 403, "người khác (không Admin) không hoàn tác được")
    ds_nv1 = nv1.get("/api/hang-loat").json()
    kiem(ds_nv1 == [], "nhân viên chỉ thấy lô của mình")
    ds_qt = qt.get("/api/hang-loat").json()
    kiem(len(ds_qt) >= 6 and all(x["hoan_tac_duoc"] for x in ds_qt), "Admin thấy các lô, hoàn tác được")
    r = qt.post(f"/api/hang-loat/{lo_chi}/hoan-tac")
    kiem(r.status_code == 200 and r.json()["thanh_cong"] == 3, "hoàn tác 'chỉ những người này'")
    kiem(sorted(ct(a[0])["lien_quan"]) == sorted([ids["nv1"], ids["nv2"]]), "người liên quan trở lại như trước")
    kiem(qt.post(f"/api/hang-loat/{lo_chi}/hoan-tac").status_code == 400, "hoàn tác lần 2 -> 400")
    # Khách a[0] bị sửa nguồn tiếp sau lô nguồn -> hoàn tác bỏ qua khách đó.
    qt.put(f"/api/khach/{a[0]}", json={"nguon_ids": [nguon[0], nguon[3], nguon[4]]})
    qt.delete(f"/api/khach/{a[2]}")
    r = qt.post(f"/api/hang-loat/{lo_nguon}/hoan-tac").json()
    kiem(r["thanh_cong"] == 1 and len(r["bo_qua"]) == 2, "khách bị sửa tiếp / đã xoá -> bỏ qua, còn lại hoàn tác")
    kiem(ct(a[1])["nguon_ids"] == [nguon[0], nguon[2]], "khách còn lại trở về nguồn trước lô")
    kiem(ct(a[0])["nguon_ids"] == [nguon[0], nguon[3], nguon[4]], "khách bị sửa tiếp giữ nguyên việc người sau làm")
    r = qt.post(f"/api/hang-loat/{lo_gd}/hoan-tac").json()
    kiem(r["thanh_cong"] == 2 and ct(a[1])["giai_doan_id"] != can["id"], "hoàn tác mối quan hệ")
    nk = qt.get(f"/api/khach/{a[1]}/nhat-ky").json()
    kiem(any(n["hanh_dong"] == "hoan_tac_hang_loat" for n in nk), "hoàn tác có nhật ký")
    with db.phien() as s:
        s.get(LoHangLoat, lo_pt).tao_luc = bay_gio() - timedelta(hours=25)
    r = qt.post(f"/api/hang-loat/{lo_pt}/hoan-tac")
    kiem(r.status_code == 400 and "24 giờ" in r.text, "quá 24 giờ -> không hoàn tác")
    kiem(not [x for x in qt.get("/api/hang-loat").json() if x["id"] == lo_pt][0]["hoan_tac_duoc"], "danh sách ghi rõ hết hạn")

    print("Gộp khách chọn từng ô")
    qt.post("/api/cai-dat/truong_rieng", json={"ten": "Số cầu nâng", "kieu": "so"})
    g = tao(qt, "Garage Giữ", "0914100001", email="giu@vidu.vn", tinh="Hà Nội", truong_rieng={"so_cau_nang": 2})
    bo = tao(qt, "Garage Giữ (tên đầy đủ)", "0914100002", email="bo@vidu.vn", dia_chi="5 Láng Hạ", truong_rieng={"so_cau_nang": 4},
             lien_he=[{"ten": "Chị Thu", "sdt": "0914100003"}])
    gt = tao(qt, "Được bo giới thiệu", "0914100004", gioi_thieu_khach_id=bo)
    qt.post(f"/api/khach/{bo}/trao-doi", json={"noi_dung": "ghi ở hồ sơ trùng"})
    kiem(qt.post(f"/api/khach/{g}/gop", json={"bo_id": bo, "chon": {"ten": "ca_hai"}}).status_code == 400, "lựa chọn lạ -> 400")
    kiem(qt.post(f"/api/khach/{g}/gop", json={"bo_id": bo, "chon": {"mat_khau": "bo"}}).status_code == 400, "ô lạ -> 400")
    kiem(ct(bo).get("xoa_luc") is None and qt.get(f"/api/khach/{bo}").status_code == 200, "gộp lỗi không làm mất hồ sơ")
    kiem(nv1.post(f"/api/khach/{g}/gop", json={"bo_id": bo}).status_code in (403, 404), "nhân viên không gộp được")
    r = qt.post(f"/api/khach/{g}/gop", json={"bo_id": bo, "chon": {"ten": "bo", "sdt": "bo", "email": "giu", "dia_chi": "bo",
                                                                    "tr:so_cau_nang": "bo", "tinh": "giu"}})
    kiem(r.status_code == 200, "gộp có chọn ô: " + r.text[:200])
    x = ct(g)
    kiem(x["ten"] == "Garage Giữ (tên đầy đủ)" and x["dia_chi"] == "5 Láng Hạ" and x["email"] == "giu@vidu.vn" and x["tinh"] == "Hà Nội",
         "lấy đúng ô chọn bên bị gộp, giữ ô chọn bên giữ lại")
    kiem(x["sdt"] == "0914100002" and "0914100001" in (x["sdt_phu"] or ""), "lấy SĐT bên bị gộp, SĐT cũ chuyển sang Số ĐT khác")
    kiem(x["truong_rieng"].get("so_cau_nang") == 4, "trường riêng lấy bên bị gộp")
    kiem([l["ten"] for l in x["lien_he"]] == ["Chị Thu"], "người liên hệ chuyển sang")
    kiem(any(t["noi_dung"] == "ghi ở hồ sơ trùng" for t in qt.get(f"/api/khach/{g}/trao-doi").json()), "trao đổi chuyển sang")
    kiem(qt.get(f"/api/khach/{bo}").status_code == 404, "hồ sơ bị gộp vào thùng rác")
    kiem(ct(gt)["gioi_thieu_khach_id"] == g, "khách do hồ sơ bị gộp giới thiệu -> chuyển sang khách giữ lại")
    kiem(qt.get("/api/khach", params={"q": "0914100002"}).json()["tong"] == 1, "tìm SĐT cũ của hồ sơ bị gộp ra khách giữ lại")
    nk = qt.get(f"/api/khach/{g}/nhat-ky").json()
    gop = [n for n in nk if n["hanh_dong"] == "gop"]
    kiem(gop and gop[0]["truoc"].get("ten") == "Garage Giữ" and gop[0]["sau"].get("ten") == "Garage Giữ (tên đầy đủ)", "nhật ký gộp ghi ô đổi (trước / sau)")
    # Gộp không gửi lựa chọn = như cũ (giữ hết bên khách giữ lại).
    c1 = tao(qt, "Giữ 2", "0914200001")
    c2 = tao(qt, "Bỏ 2", "0914200002", email="b2@vidu.vn")
    qt.post(f"/api/khach/{c1}/gop", json={"bo_id": c2})
    kiem(ct(c1)["ten"] == "Giữ 2" and ct(c1)["sdt"] == "0914200001", "không chọn ô -> giữ nguyên khách giữ lại")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
