"""Test Lượt 3C (07/12/2026): chia cơ hội — chia đều / theo lượt / theo %, cột "Nhận tự động", ưu tiên người phụ trách khách,
đặt luôn người phụ trách khách (mặc định tắt), người nghỉ việc không được chia, tự Nhận ở "Chưa có" (thời gian chờ, 2 người cùng bấm),
Trộn (xem trước không ghi, chia đều, quyền).

Chạy: .venv\\Scripts\\python tests\\test_chia_luot3c.py
"""
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3c_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CoHoi, KhachHang, NhatKy, NhomQuyen, ThanhVien, TraoDoi, TraoDoiCoHoi, bay_gio  # noqa: E402

MK = "matkhau123"
LOI = []
_SO = [0]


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
                                 ("nv3", "Nhân viên kinh doanh", "Team CSKH"), ("kt", "Kế toán", "P. KẾ TOÁN")):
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
    sa, tp, nv1, nv2, nv3, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "nv3", "kt"))

    def khach(npt=None):
        _SO[0] += 1
        return sa.post("/api/khach", json={"ten": f"Khách thử {_SO[0]}", "sdt": f"09020{_SO[0]:05d}", "phu_trach_id": npt or ids["sa"]}).json()

    def them(c, cd, **k):
        r = c.post("/api/co-hoi", json=dict({"chien_dich_id": cd["id"], "khach_id": khach(k.pop("npt", None))["id"]}, **k))
        assert r.status_code == 200, r.text
        return r.json()

    def bang(*ds):
        return [{"nguoi_dung_id": ids[t], "nhan_tu_dong": nhan, "phan_tram": pt} for t, nhan, pt in ds]

    print("Chia đều số lượng")
    cd = tp.post("/api/chien-dich", json={"ten": "Chia đều", "cach_chia": "deu", "nguoi": bang(("nv1", True, 0), ("nv2", True, 0))}).json()
    them(tp, cd, phu_trach_id=ids["nv1"])
    them(tp, cd, phu_trach_id=ids["nv1"])
    ai = [them(tp, cd)["phu_trach_id"] for _ in range(3)]
    kiem(ai == [ids["nv2"], ids["nv2"], ids["nv1"]], f"người đang ít cơ hội mở nhận trước tới khi bằng, bằng nhau theo thứ tự bảng ({ai})")
    c_tu = them(tp, cd)
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == c_tu["id"], TraoDoiCoHoi.noi_dung.like("Chiến dịch tự chia cho%"))) is not None,
             "cơ hội có dòng hệ thống 'Chiến dịch tự chia cho …'")
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "co_hoi", NhatKy.doi_tuong_id == c_tu["id"], NhatKy.hanh_dong == "chia")) is not None,
             "nhật ký cơ hội ghi lần chia")
    c_nv = them(nv1, cd, npt=ids["nv1"])
    kiem(c_nv["phu_trach_id"] is not None, "nhân viên thêm cơ hội để trống người phụ trách -> chiến dịch cũng tự chia")
    tp.put(f"/api/chien-dich/{cd['id']}", json={"nguoi": bang(("nv1", True, 0), ("nv2", False, 0))})
    kiem(all(them(tp, cd)["phu_trach_id"] == ids["nv1"] for _ in range(3)), "bỏ tích 'Nhận tự động' của nv2 -> chỉ nv1 được chia")

    print("Chia theo lượt + người nghỉ việc")
    cd2 = tp.post("/api/chien-dich", json={"ten": "Theo lượt", "cach_chia": "luot", "nguoi": bang(("nv1", True, 0), ("nv2", True, 0), ("tp", True, 0))}).json()
    ai = [them(tp, cd2)["phu_trach_id"] for _ in range(4)]
    kiem(ai == [ids["nv1"], ids["nv2"], ids["tp"], ids["nv1"]], f"lần lượt từ trên xuống rồi quay vòng ({ai})")
    with db.phien() as s:
        s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == ids["nv2"])).dang_dung = False
    ai = [them(tp, cd2)["phu_trach_id"] for _ in range(3)]
    kiem(ids["nv2"] not in ai and len(set(ai)) == 2, f"nv2 nghỉ việc -> không được chia ({ai})")
    with db.phien() as s:
        s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == ids["nv2"])).dang_dung = True

    print("Chia theo %")
    r = tp.post("/api/chien-dich", json={"ten": "Theo %", "cach_chia": "phan_tram", "nguoi": bang(("nv1", True, 70), ("nv2", True, 20))})
    kiem(r.status_code == 400 and "100" in r.json()["detail"], "tổng % khác 100 -> 400")
    cd3 = tp.post("/api/chien-dich", json={"ten": "Theo %", "cach_chia": "phan_tram", "nguoi": bang(("nv1", True, 75), ("nv2", True, 25), ("tp", False, 0))}).json()
    ai = [them(tp, cd3)["phu_trach_id"] for _ in range(8)]
    kiem(ai.count(ids["nv1"]) == 6 and ai.count(ids["nv2"]) == 2 and ids["tp"] not in ai, f"75% / 25% trên 8 cơ hội -> 6 / 2 ({ai})")

    print("Ưu tiên người phụ trách khách + đặt người phụ trách khách")
    cd4 = tp.post("/api/chien-dich", json={"ten": "Ưu tiên", "cach_chia": "luot", "uu_tien_npt": True, "nguoi": bang(("nv1", True, 0), ("nv2", True, 0))}).json()
    kiem(them(tp, cd4, npt=ids["nv2"])["phu_trach_id"] == ids["nv2"], "khách của nv2 -> giao nv2 dù tới lượt nv1")
    kiem(them(tp, cd4, npt=ids["sa"])["phu_trach_id"] == ids["nv1"], "khách của người không nhận tự động -> chia theo lượt")
    c5 = them(tp, cd4, npt=ids["sa"])
    with db.phien() as s:
        kiem(s.get(KhachHang, c5["khach_id"]).phu_trach_id == ids["sa"], "mặc định KHÔNG đổi người phụ trách khách")
    tp.put(f"/api/chien-dich/{cd4['id']}", json={"dat_npt_khach": True})
    c6 = them(tp, cd4, npt=ids["sa"])
    with db.phien() as s:
        k = s.get(KhachHang, c6["khach_id"])
        kiem(k.phu_trach_id == c6["phu_trach_id"], "bật 'đặt luôn người phụ trách khách' -> khách đổi người phụ trách theo cơ hội")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k.id, TraoDoi.noi_dung.like("%theo chiến dịch%"))) is not None,
             "trang khách ghi 'Đổi người phụ trách … (theo chiến dịch …)'")
    c7 = them(tp, cd4, npt=ids["sa"], phu_trach_id=ids["nv2"])
    with db.phien() as s:
        kiem(s.get(KhachHang, c7["khach_id"]).phu_trach_id == ids["nv2"], "quản lý giao tay cũng đặt người phụ trách khách khi bật")

    print("Tự nhận ở 'Chưa có' + thời gian chờ")
    cd5 = tp.post("/api/chien-dich", json={"ten": "Tự nhận", "cach_chia": "tay", "cho_giay": 60, "nguoi": bang(("nv1", True, 0), ("nv2", True, 0))}).json()
    ds = [them(tp, cd5) for _ in range(4)]
    kiem(all(x["phu_trach_id"] is None for x in ds), "không tự chia -> cơ hội vào 'Chưa có'")
    r = nv1.post(f"/api/co-hoi/{ds[0]['id']}/nhan")
    kiem(r.status_code == 200 and r.json()["phu_trach_id"] == ids["nv1"], "nv1 nhận cơ hội Chưa có")
    r = nv2.post(f"/api/co-hoi/{ds[0]['id']}/nhan")
    kiem(r.status_code in (404, 409), "nv2 nhận cơ hội nv1 vừa nhận -> bị chặn")
    r = nv1.post(f"/api/co-hoi/{ds[1]['id']}/nhan")
    kiem(r.status_code == 429 and "giây" in r.json()["detail"], "nv1 nhận tiếp ngay -> 429 'chờ thêm … giây'")
    kiem(nv2.post(f"/api/co-hoi/{ds[1]['id']}/nhan").status_code == 200, "thời gian chờ tính riêng từng người: nv2 vẫn nhận được")
    with db.phien() as s:
        x = s.get(CoHoi, ds[0]["id"])
        x.giao_luc = bay_gio() - timedelta(seconds=61)
    kiem(nv1.post(f"/api/co-hoi/{ds[2]['id']}/nhan").status_code == 200, "hết 60 giây -> nv1 nhận tiếp được")
    kiem(nv3.post(f"/api/co-hoi/{ds[3]['id']}/nhan").status_code in (403, 404), "người không tham gia chiến dịch -> không nhận được")
    kiem(kt.post(f"/api/co-hoi/{ds[3]['id']}/nhan").status_code == 403, "Kế toán (không có ô Sửa cơ hội) -> 403")
    with db.phien() as s:
        kiem(s.get(CoHoi, ds[2]["id"]).tu_lay is True and s.get(CoHoi, ds[1]["id"]).tu_lay is True, "đánh dấu 'tự nhận' trên cơ hội")

    print("Trộn")
    cd6 = tp.post("/api/chien-dich", json={"ten": "Trộn", "tham_gia_kieu": "tat_ca"}).json()
    them(tp, cd6, phu_trach_id=ids["nv1"])
    cho = [them(tp, cd6) for _ in range(7)]
    r = tp.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": [ids["nv1"], ids["nv2"], ids["nv3"]], "chay_thu": True})
    kiem(r.status_code == 200 and r.json()["so"] == 7 and r.json()["chay_thu"], "xem trước: tính 7 cơ hội")
    with db.phien() as s:
        kiem(all(s.get(CoHoi, x["id"]).phu_trach_id is None for x in cho), "xem trước không ghi gì")
    r = tp.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": [ids["nv1"], ids["nv2"], ids["nv3"]], "so": 5})
    chia = {x["nguoi_dung_id"]: x["so"] for x in r.json()["chia"]}
    kiem(r.status_code == 200 and r.json()["so"] == 5 and r.json()["con_chua_co"] == 2, "trộn 5 cơ hội cũ nhất, còn 2 Chưa có")
    kiem(chia == {ids["nv1"]: 1, ids["nv2"]: 2, ids["nv3"]: 2}, f"chia đều tính cả cơ hội đang giữ (nv1 đã có 1) ({chia})")
    with db.phien() as s:
        kiem(s.get(CoHoi, cho[0]["id"]).phu_trach_id is not None and s.get(CoHoi, cho[6]["id"]).phu_trach_id is None, "trộn cơ hội cũ nhất trước")
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "chien_dich", NhatKy.doi_tuong_id == cd6["id"], NhatKy.hanh_dong == "tron")) is not None,
             "nhật ký chiến dịch ghi lần trộn")
    kiem(nv1.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": [ids["nv1"]]}).status_code == 403, "nhân viên không trộn được")
    kiem(kt.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": [ids["nv1"]]}).status_code == 403, "Kế toán (Xem tất cả, không Sửa) không trộn được")
    kiem(tp.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": []}).status_code == 400, "không chọn ai -> 400")
    r = tp.post(f"/api/chien-dich/{cd['id']}/tron", json={"nguoi_ids": [ids["nv3"]]})
    kiem(r.status_code == 400 and "NV3" in r.json()["detail"], "người không tham gia chiến dịch -> 400 + tên")
    kiem(tp.post(f"/api/chien-dich/{cd6['id']}/tron", json={"nguoi_ids": [ids["nv1"]], "so": 0}).status_code == 400, "số 0 -> 400")

    print("\nXONG — tất cả qua" if not LOI else f"\nCÓ {len(LOI)} LỖI: {LOI}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
