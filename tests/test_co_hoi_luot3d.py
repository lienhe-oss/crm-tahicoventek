"""Test Lượt 3D (07/12/2026): danh sách cơ hội mọi chiến dịch (lọc), tab Cơ hội ở trang khách (lọc khach_id + số đếm),
thêm cơ hội hàng loạt từ danh sách khách (bỏ qua trùng / Hộp chờ / khách không xem được, tự chia), đổi người phụ trách khách hàng loạt
có "chuyển toàn bộ cơ hội đang mở của người cũ".

Chạy: .venv\\Scripts\\python tests\\test_co_hoi_luot3d.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3d_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CoHoi, NhomQuyen, ThanhVien, TraoDoiCoHoi  # noqa: E402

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
    ids = chuan_bi()
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))
    kh = [sa.post("/api/khach", json={"ten": f"Khách {i}", "sdt": f"090300000{i}", "phu_trach_id": ids["nv1"] if i < 4 else ids["nv2"]}).json() for i in range(6)]
    kcho = sa.post("/api/khach", json={"ten": "Khách nhắn Fanpage", "kenh": [{"kenh": "facebook", "ma": "fb9"}]}).json()
    nv = lambda *t: [{"nguoi_dung_id": ids[x]} for x in t]  # noqa: E731
    cdA = tp.post("/api/chien-dich", json={"ten": "Chiến dịch A", "cach_chia": "deu", "cho_trung": False, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1", "nv2")}).json()
    cdB = tp.post("/api/chien-dich", json={"ten": "Chiến dịch B", "cho_trung": False, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1")}).json()

    print("Thêm cơ hội hàng loạt")
    tp.post("/api/co-hoi", json={"chien_dich_id": cdA["id"], "khach_id": kh[0]["id"], "phu_trach_id": ids["nv1"]})
    r = tp.post("/api/co-hoi/hang-loat", json={"khach_ids": [kh[0]["id"], kh[1]["id"], kh[2]["id"], kh[4]["id"], kcho["id"]], "chien_dich_id": cdA["id"],
                                               "buoc_id": cdA["buoc"][1]["id"], "nguon": "du_lieu_cong_ty"})
    d = r.json()
    kiem(r.status_code == 200 and d["tao"] == 3 and len(d["loi"]) == 2, f"3 khách thêm được, 2 bỏ qua (trùng + Hộp chờ) ({d.get('tao')}, {len(d.get('loi', []))})")
    kiem(any("không cho trùng" in x["loi"] for x in d["loi"]) and any("Hộp chờ" in x["loi"] for x in d["loi"]), "lý do bỏ qua ghi rõ từng khách")
    kiem(sum(x["so"] for x in d["giao"]) == 3 and all(x["nguoi_dung_id"] for x in d["giao"]), "chiến dịch chia đều -> cơ hội hàng loạt được tự chia")
    with db.phien() as s:
        ds = list(s.scalars(select(CoHoi).where(CoHoi.chien_dich_id == cdA["id"], CoHoi.nguon == "du_lieu_cong_ty")))
        kiem(len(ds) == 3 and all(x.buoc_id == cdA["buoc"][1]["id"] and x.xac_suat == 40 for x in ds), "đúng bước + xác suất bước + nguồn đã chọn")
    r = nv1.post("/api/co-hoi/hang-loat", json={"khach_ids": [kh[3]["id"], kh[5]["id"]], "chien_dich_id": cdB["id"]})
    kiem(r.status_code == 200 and r.json()["tao"] == 1 and "Không tìm thấy khách" in r.json()["loi"][0]["loi"], "nhân viên: khách người khác (không xem được) bị bỏ qua")
    kiem(nv2.post("/api/co-hoi/hang-loat", json={"khach_ids": [kh[4]["id"]], "chien_dich_id": cdB["id"]}).status_code == 400, "không tham gia chiến dịch -> 400 cả lô")
    kiem(kt.post("/api/co-hoi/hang-loat", json={"khach_ids": [kh[4]["id"]], "chien_dich_id": cdA["id"]}).status_code == 403, "Kế toán (không có ô Thêm cơ hội) -> 403")
    kiem(tp.post("/api/co-hoi/hang-loat", json={"khach_ids": [], "chien_dich_id": cdA["id"]}).status_code == 400, "không chọn khách -> 400")

    print("Danh sách mọi chiến dịch + tab khách")
    tat = sa.get("/api/co-hoi", params={"so_dong": 200}).json()
    kiem(tat["tong"] == 5 and {x["chien_dich"]["id"] for x in tat["co_hoi"]} == {cdA["id"], cdB["id"]}, "Sales Admin thấy cơ hội của mọi chiến dịch, có tên chiến dịch")
    kiem(all(x["chien_dich_id"] == cdB["id"] for x in sa.get("/api/co-hoi", params={"chien_dich_id": cdB["id"]}).json()["co_hoi"]), "lọc theo chiến dịch")
    kiem(sa.get("/api/co-hoi", params={"nguon": "du_lieu_cong_ty"}).json()["tong"] == 3, "lọc theo nguồn")
    kiem(sa.get("/api/co-hoi", params={"ket_qua": "thanh_cong"}).json()["tong"] == 0, "lọc theo trạng thái")
    theo_k = sa.get("/api/co-hoi", params={"khach_id": kh[0]["id"]}).json()
    kiem(theo_k["tong"] == 1 and theo_k["co_hoi"][0]["khach_id"] == kh[0]["id"], "lọc theo khách (tab Cơ hội trang khách)")
    kiem(sa.get(f"/api/khach/{kh[3]['id']}").json().get("so_co_hoi") == 1, "trang khách có số cơ hội")
    with db.phien() as s:
        c_nv2 = s.scalar(select(CoHoi).where(CoHoi.chien_dich_id == cdA["id"], CoHoi.phu_trach_id == ids["nv2"]))
    if c_nv2:
        kiem(sa.get(f"/api/khach/{c_nv2.khach_id}").json()["so_co_hoi"] >= 1, "số cơ hội đếm theo quyền xem")

    print("Đổi người phụ trách khách + chuyển cơ hội")
    k = kh[3]
    c_b = [x for x in sa.get("/api/co-hoi", params={"khach_id": k["id"]}).json()["co_hoi"]][0]  # cdB, nv1 (nv2 không tham gia B)
    tp.put(f"/api/co-hoi/{c_b['id']}", json={"phu_trach_id": ids["nv1"]})  # nhân viên thêm hàng loạt -> "Chưa có"; quản lý giao nv1
    c_a = tp.post("/api/co-hoi", json={"chien_dich_id": cdA["id"], "khach_id": k["id"], "phu_trach_id": ids["nv1"]}).json()
    c_dong = tp.post("/api/co-hoi", json={"chien_dich_id": cdA["id"], "khach_id": kh[1]["id"], "phu_trach_id": ids["nv1"]})
    k2_open = [x for x in sa.get("/api/co-hoi", params={"khach_id": kh[1]["id"]}).json()["co_hoi"]]
    r = sa.post("/api/khach/hang-loat", json={"ids": [kh[2]["id"]], "hanh_dong": "doi_phu_trach", "gia_tri": {"id": ids["nv2"]}})
    kiem(r.status_code == 200 and "co_hoi" not in r.json(), "không tích chuyển cơ hội -> không báo / không chuyển")
    tp.post(f"/api/co-hoi/{c_a['id']}/ket-qua", json={"ket_qua": "mo"})
    r = sa.post("/api/khach/hang-loat", json={"ids": [k["id"]], "hanh_dong": "doi_phu_trach", "gia_tri": {"id": ids["nv2"], "chuyen_co_hoi": True}})
    d = r.json()
    kiem(r.status_code == 200 and d.get("co_hoi") == {"chuyen": 1, "bo_qua": 1}, f"chuyển 1 cơ hội (chiến dịch A), giữ 1 (nv2 không tham gia B) ({d.get('co_hoi')})")
    with db.phien() as s:
        kiem(s.get(CoHoi, c_a["id"]).phu_trach_id == ids["nv2"] and s.get(CoHoi, c_b["id"]).phu_trach_id == ids["nv1"], "đúng cơ hội nào chuyển / giữ")
        kiem(s.scalar(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == c_a["id"], TraoDoiCoHoi.noi_dung.like("Chuyển theo người phụ trách khách%"))) is not None,
             "cơ hội có dòng hệ thống 'Chuyển theo người phụ trách khách'")
    # cơ hội đã kết thúc không chuyển
    ch_tc = [x for x in k2_open if x["chien_dich_id"] == cdA["id"] and x["phu_trach_id"] == ids["nv1"]]
    if ch_tc:
        tp.post(f"/api/co-hoi/{ch_tc[0]['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
        sa.post("/api/khach/hang-loat", json={"ids": [kh[1]["id"]], "hanh_dong": "doi_phu_trach", "gia_tri": {"id": ids["nv2"], "chuyen_co_hoi": True}})
        with db.phien() as s:
            kiem(s.get(CoHoi, ch_tc[0]["id"]).phu_trach_id == ids["nv1"], "cơ hội đã thành công giữ người cũ (chỉ chuyển cơ hội đang mở)")
    kiem(c_dong.status_code in (200, 409), "(chuẩn bị dữ liệu)")

    print("\nXONG — tất cả qua" if not LOI else f"\nCÓ {len(LOI)} LỖI: {LOI}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
