"""Test Lượt 3A (07/12/2026): quyền Chiến dịch / Cơ hội, lý do thất bại chung, chiến dịch (form 4 bước, người tham gia, các bước,
xem theo quyền, sửa / xoá / khôi phục, danh sách + lọc + thống kê, nâng cấp CSDL cũ).

Chạy: .venv\\Scripts\\python tests\\test_chien_dich_luot3a.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3a_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CoHoi, CongTy, LyDoThatBai, NhatKy, NhomQuyen, ThanhVien  # noqa: E402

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
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("sa", "Sales Admin", "P. KINH DOANH"),
                                 ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("mk", "Marketing", "P. MARKETING"),
                                 ("kt", "Kế toán", "P. KẾ TOÁN"), ("kho", "Kho", "KHO - VẬN")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        ids["kd"] = s.scalar(select(BoPhan.id).where(BoPhan.ten == "P. KINH DOANH"))
        ids["ct"] = ven.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def co_hoi_gia(cd_id, khach_id, buoc_id=1, ket_qua="mo", tao_luc=None):
    with db.phien() as s:
        o = CoHoi(cong_ty_id=1, chien_dich_id=cd_id, khach_id=khach_id, ten="x", buoc_id=buoc_id, ket_qua=ket_qua,
                  tao_luc=tao_luc or datetime.now(timezone.utc))
        s.add(o)
        s.flush()
        return o.id


def main():
    ids = chuan_bi()
    sa, tp, nv1, nv2, mk, kt, kho = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "mk", "kt", "kho"))

    print("Quyền mặc định + lý do thất bại")
    with db.phien() as s:
        q = {n.ten: n.quyen for n in s.scalars(select(NhomQuyen))}
        kiem(q["Sales Admin"]["chien_dich"] == [Q.T, Q.TH, Q.S, Q.X, Q.A] and q["Nhân viên kinh doanh"]["chien_dich"] == [Q.T]
             and q["Nhân viên kinh doanh"]["co_hoi"] == [Q.T, Q.TH, Q.S] and "chien_dich" not in q["Kho"], "quyền Chiến dịch / Cơ hội mặc định theo nhóm")
        kiem(s.scalar(select(CongTy)).muc_nang_cap == mac_dinh.MUC_NANG_CAP >= 4, "công ty mới đánh dấu mức nâng cấp mới nhất")
    ch = sa.get("/api/cau-hinh").json()
    kiem(len(ch["ly_do_that_bai"]) == 8 and ch["ly_do_that_bai"][0]["ten"].startswith("Giá"), "8 lý do thất bại mặc định trong cấu hình")
    r = sa.post("/api/cai-dat/ly_do_that_bai", json={"ten": "Hết khuyến mãi", "thu_tu": 9})
    kiem(r.status_code == 200 and nv1.post("/api/cai-dat/ly_do_that_bai", json={"ten": "x"}).status_code == 403,
         "Sales Admin thêm lý do; nhân viên không")
    ld_moi = r.json()["id"]
    kiem(kho.get("/api/chien-dich").status_code == 403, "Kho (không có quyền Chiến dịch) -> 403")

    print("Tạo chiến dịch")
    r = mk.post("/api/chien-dich", json={"ten": "", "nguoi": [{"nguoi_dung_id": ids["nv1"]}]})
    kiem(r.status_code == 200, "Marketing tạo chiến dịch")
    c1 = r.json()
    kiem(c1["ten"].startswith("Chiến dịch bán hàng ngày ") and c1["ma"] == "CD0001", "tên mặc định theo ngày + mã CD0001")
    kiem([b["ten"] for b in c1["buoc"]] == ["Thông tin khách hàng", "Tiếp cận khách hàng", "Gặp mặt và chăm sóc", "Chốt sales - Bán hàng"]
         and [b["id"] for b in c1["buoc"]] == [1, 2, 3, 4] and c1["buoc"][0]["xac_suat"] == 20, "4 bước mặc định, id 1–4, có xác suất")
    kiem(c1["quan_ly_id"] == ids["mk"] and c1["tham_gia_kieu"] == "nhan_vien" and c1["cach_chia"] == "tay" and c1["cho_trung"],
         "mặc định: quản lý = người tạo, tham gia theo nhân viên, không tự chia, cho trùng cơ hội")
    kiem(c1["tham_gia"] == [ids["mk"], ids["nv1"]] and c1["la_tham_gia"] and c1["sua_duoc"], "người tham gia = quản lý + bảng nhân viên")
    kiem(nv1.post("/api/chien-dich", json={"ten": "x"}).status_code == 403, "nhân viên (chỉ Truy cập) không tạo chiến dịch")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "ma": "cd0001"}).status_code == 400, "mã trùng (không phân biệt hoa thường) -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "buoc": []}).status_code == 400, "không có bước -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "buoc": [{"ten": "A"}, {"ten": "a"}]}).status_code == 400, "bước trùng tên -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "buoc": [{"ten": "A", "xac_suat": 120}]}).status_code == 400, "xác suất > 100 -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "tham_gia_kieu": "phong_ban"}).status_code == 400, "theo phòng ban mà không chọn phòng -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "cach_chia": "phan_tram", "nguoi": [
        {"nguoi_dung_id": ids["nv1"], "phan_tram": 60}, {"nguoi_dung_id": ids["nv2"], "phan_tram": 30}]}).status_code == 400, "chia % tổng 90 -> 400")
    r = mk.post("/api/chien-dich", json={"ten": "Chia %", "cach_chia": "phan_tram", "nguoi": [
        {"nguoi_dung_id": ids["nv1"], "phan_tram": 60}, {"nguoi_dung_id": ids["nv2"], "phan_tram": 40},
        {"nguoi_dung_id": ids["sa"], "phan_tram": 0, "nhan_tu_dong": False}]})
    kiem(r.status_code == 200 and r.json()["nguoi"][2]["nhan_tu_dong"] is False, "chia % tổng 100 (người không nhận tự động không tính) -> lưu")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "ly_do_ids": [99999]}).status_code == 400, "lý do lạ -> 400")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "nguoi": [{"nguoi_dung_id": 99999}]}).status_code == 400, "nhân viên lạ -> 400")
    c_tat_ca = sa.post("/api/chien-dich", json={"ten": "Telesales cả công ty", "tham_gia_kieu": "tat_ca", "ly_do_ids": [ld_moi],
                                               "thanh_cong_cd_id": c1["id"]}).json()
    kiem(c_tat_ca["ly_do_ids"] == [ld_moi] and c_tat_ca["thanh_cong_cd_id"] == c1["id"], "chọn lý do dùng + chiến dịch khi thành công")
    c_phong = sa.post("/api/chien-dich", json={"ten": "Pipeline phòng KD", "tham_gia_kieu": "phong_ban", "tham_gia_phong": [ids["kd"]]}).json()
    kiem(ids["nv2"] in c_phong["tham_gia"] and ids["mk"] not in c_phong["tham_gia"], "theo phòng ban: gồm phòng con (Team Bán lẻ), không gồm Marketing")

    print("Xem theo quyền")
    ten_ds = lambda c, **k: [x["id"] for x in c.get("/api/chien-dich", params=k).json()["chien_dich"]]  # noqa: E731
    kiem(c1["id"] in ten_ds(nv1) and c1["id"] not in ten_ds(nv2) and nv2.get(f"/api/chien-dich/{c1['id']}").status_code == 404,
         "theo nhân viên: nv1 (trong bảng) thấy, nv2 không thấy (404)")
    kiem(c_tat_ca["id"] in ten_ds(nv2) and c_tat_ca["id"] in ten_ds(mk), "theo Tất cả: nhân viên nào cũng thấy")
    kiem(c_phong["id"] in ten_ds(nv2) and c_phong["id"] not in ten_ds(mk), "theo phòng ban: nv2 (phòng con) thấy, Marketing không")
    kiem(set(ten_ds(kt)) >= {c1["id"], c_tat_ca["id"], c_phong["id"]}, "Kế toán (Xem tất cả) thấy mọi chiến dịch")
    kiem(len(nv1.get("/api/chien-dich?gon=true").json()) >= 2, "danh sách gọn cho ô chọn")

    print("Sửa + các bước")
    kiem(nv1.put(f"/api/chien-dich/{c1['id']}", json={"ten": "x"}).status_code == 403, "nhân viên không sửa")
    kiem(tp.put(f"/api/chien-dich/{c_tat_ca['id']}", json={"ten": "x"}).status_code == 403, "trưởng nhóm có ô Sửa nhưng không quản lý / tạo -> 403")
    buoc = c1["buoc"]
    r = mk.put(f"/api/chien-dich/{c1['id']}", json={"ten": "Chia lead Fanpage", "buoc": [buoc[1], buoc[0], {"ten": "Chờ hàng", "xac_suat": 50}, buoc[2], buoc[3]]})
    kiem(r.status_code == 200 and [b["id"] for b in r.json()["buoc"]] == [2, 1, 5, 3, 4], "đổi thứ tự giữ id, bước mới id 5")
    kh = sa.post("/api/khach", json={"ten": "Tiệm rửa xe Hoà", "sdt": "0901000001"}).json()
    kh2 = sa.post("/api/khach", json={"ten": "Garage Minh", "sdt": "0901000002"}).json()
    co_hoi_gia(c1["id"], kh["id"], buoc_id=5)
    bs = r.json()["buoc"]
    r = mk.put(f"/api/chien-dich/{c1['id']}", json={"buoc": [b for b in bs if b["id"] != 5]})
    kiem(r.status_code == 409 and "Chờ hàng" in r.json()["detail"], "xoá bước đang có cơ hội -> 409")
    kiem(mk.put(f"/api/chien-dich/{c1['id']}", json={"buoc": [b for b in bs if b["id"] != 4]}).status_code == 200, "xoá bước trống -> được")
    kiem(mk.put(f"/api/chien-dich/{c1['id']}", json={"thanh_cong_cd_id": c1["id"]}).status_code == 400, "chuyển khi thành công sang chính nó -> 400")
    kiem(mk.put(f"/api/chien-dich/{c1['id']}", json={"that_bai_cd_id": 99999}).status_code == 400, "chiến dịch đích lạ -> 400")
    kiem(sa.put(f"/api/chien-dich/{c1['id']}", json={"mo_ta": "Mục tiêu: gọi trong 15 phút"}).status_code == 200, "Sales Admin (Xem tất cả + Sửa) sửa được")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "chien_dich", NhatKy.hanh_dong == "sua")) is not None
             and s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "chien_dich", NhatKy.hanh_dong == "tao")) is not None, "nhật ký tạo / sửa")

    print("Người nghỉ việc trong bảng nhân viên")
    c_n = mk.post("/api/chien-dich", json={"ten": "Có người nghỉ", "nguoi": [{"nguoi_dung_id": ids["nv1"]}, {"nguoi_dung_id": ids["nv2"]}]}).json()
    with db.phien() as s:
        s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == ids["nv2"])).dang_dung = False
    r = mk.put(f"/api/chien-dich/{c_n['id']}", json={"ten": "Có người nghỉ (sửa)", "nguoi": c_n["nguoi"]})
    kiem(r.status_code == 200 and [x["nguoi_dung_id"] for x in r.json()["nguoi"]] == [ids["nv1"]], "sửa chiến dịch: người đã nghỉ tự bỏ ra, không báo lỗi")
    kiem(mk.post("/api/chien-dich", json={"ten": "x", "nguoi": [{"nguoi_dung_id": ids["nv2"]}]}).status_code == 400, "thêm người đã nghỉ vào chiến dịch mới -> 400")
    with db.phien() as s:
        s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == ids["nv2"])).dang_dung = True

    print("Danh sách, lọc, thống kê")
    co_hoi_gia(c1["id"], kh["id"])
    co_hoi_gia(c1["id"], kh2["id"], tao_luc=datetime.now(timezone.utc) - timedelta(days=70))
    x = [c for c in mk.get("/api/chien-dich").json()["chien_dich"] if c["id"] == c1["id"]][0]
    kiem(x["thong_ke"] == {"moi_thang": 2, "so_khach": 2, "so_co_hoi": 3, "dang_mo": 3}, f"thống kê: 2 mới trong tháng, 2 khách, 3 cơ hội ({x['thong_ke']})")
    kiem(ten_ds(sa, q="fanpage") == [c1["id"]] and ten_ds(sa, q="CD0001") == [c1["id"]], "tìm theo tên / mã")
    kiem(set(ten_ds(sa, tao_boi_id=ids["sa"])) == {c_tat_ca["id"], c_phong["id"]}, "lọc người tạo")
    kiem(c1["id"] in ten_ds(sa, tg="thang_nay") and ten_ds(sa, tg="khoang", tu="2020-01-01", den="2020-01-31") == [], "lọc thời gian tạo")
    ten_sx = [x["ten"] for x in sa.get("/api/chien-dich", params={"sap_xep": "ten"}).json()["chien_dich"]]
    kiem(ten_sx == sorted(ten_sx) and len(ten_sx) >= 5, "sắp xếp theo tên")

    print("Xoá + khôi phục")
    kiem(nv1.delete(f"/api/chien-dich/{c1['id']}").status_code == 403, "nhân viên không xoá")
    kiem(mk.delete(f"/api/chien-dich/{c1['id']}").status_code == 200 and c1["id"] not in ten_ds(mk), "người quản lý (có ô Xoá) xoá -> mất khỏi Đang sử dụng")
    kiem(c1["id"] in ten_ds(mk, da_xoa="true") and mk.get(f"/api/chien-dich/{c1['id']}").json()["da_xoa"], "hiện ở Đã xoá, vẫn mở xem được")
    kiem(mk.put(f"/api/chien-dich/{c1['id']}", json={"ten": "x"}).status_code == 404, "chiến dịch đã xoá không sửa được")
    kiem(mk.post(f"/api/chien-dich/{c1['id']}/khoi-phuc").status_code == 200 and c1["id"] in ten_ds(mk), "khôi phục")
    with db.phien() as s:
        kiem(s.scalar(select(LyDoThatBai).where(LyDoThatBai.id == ld_moi)) is not None, "lý do mới còn")
    co_hoi_gia(c1["id"], kh["id"], ket_qua="that_bai")
    with db.phien() as s:
        s.execute(CoHoi.__table__.update().where(CoHoi.ket_qua == "that_bai").values(ly_do_id=ld_moi))
    kiem(sa.delete(f"/api/cai-dat/ly_do_that_bai/{ld_moi}").json().get("an") is True, "xoá lý do đang được dùng -> chỉ ẩn")

    print("Nâng cấp CSDL cũ")
    with db.phien() as s:
        s.execute(CoHoi.__table__.update().values(ly_do_id=None))
        s.execute(delete(LyDoThatBai))
        s.scalar(select(CongTy)).muc_nang_cap = 3
        for n in s.scalars(select(NhomQuyen)):
            q = dict(n.quyen or {})
            q.pop("chien_dich", None)
            q.pop("co_hoi", None)
            n.quyen = q
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        q = {n.ten: n.quyen for n in s.scalars(select(NhomQuyen))}
        kiem(q["Sales Admin"].get("co_hoi") == [Q.T, Q.TH, Q.S, Q.X, Q.A] and len(s.scalars(select(LyDoThatBai)).all()) == 8,
             "CSDL cũ: thêm quyền chiến dịch / cơ hội + 8 lý do")
        n = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Marketing"))
        q2 = dict(n.quyen)
        q2.pop("chien_dich")
        n.quyen = q2
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        kiem("chien_dich" not in s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Marketing")).quyen
             and len(s.scalars(select(LyDoThatBai)).all()) == 8, "khởi động lại: không thêm lại quyền đã bỏ, không thêm trùng lý do")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
