"""Test Lượt 2A (06/12/2026): công việc — quyền, loại công việc (mã cố định), tạo / sửa / xoá, khách liên quan, phạm vi xem.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2a.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2a_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongViec, LoaiCongViec, NhatKy, NhomQuyen, ThanhVien, TraoDoi  # noqa: E402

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
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("kho", "Kho", "KHO - VẬN"), ("mk", "Marketing", "P. MARKETING")):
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
    qt, tp, nv1, nv2, kho = vao("qt"), vao("tp"), vao("nv1"), vao("nv2"), vao("kho")

    print("Danh mục + quyền mặc định")
    ch = qt.get("/api/cau-hinh").json()
    loai = {x["ten"]: x for x in ch["loai_cong_viec"]}
    kiem("Gọi điện" in loai and loai["Gọi điện"]["ma"] == "goi_dien" and len(ch["mau_tra_loi_cv"]) == 3, "loại công việc + mẫu trả lời mặc định")
    r = qt.put(f"/api/cai-dat/loai_cong_viec/{loai['Gọi điện']['id']}", json={"ten": "Gọi điện / Zalo"})
    kiem(r.status_code == 200 and r.json()["ma"] == "goi_dien", "đổi tên loại công việc: mã KHÔNG đổi")
    r = qt.post("/api/cai-dat/loai_cong_viec", json={"ten": "Khảo sát tiệm", "mau": "#123456",
                                                     "bo_phan_id": ch["bo_phan"][0]["id"]})
    kiem(r.status_code == 200 and r.json()["ma"] == "khao_sat_tiem" and r.json()["bo_phan_id"], "thêm loại: mã tự sinh + bộ phận sở hữu")
    kiem(qt.post("/api/cai-dat/loai_cong_viec", json={"ten": "X", "bo_phan_id": 99999}).status_code == 400, "bộ phận lạ -> 400")
    kiem(nv1.post("/api/cai-dat/loai_cong_viec", json={"ten": "Y"}).status_code == 403, "nhân viên không sửa danh mục")
    with db.phien() as s:
        nq = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Nhân viên kinh doanh"))
        kiem(nq.quyen.get("cong_viec") == [Q.T, Q.TH, Q.S], "nhóm Nhân viên KD có quyền công việc mặc định")

    print("Tạo")
    k1 = nv1.post("/api/khach", json={"ten": "Tiệm A", "sdt": "0918000001"}).json()["id"]
    k2 = nv2.post("/api/khach", json={"ten": "Tiệm B của nv2", "sdt": "0918000002"}).json()["id"]
    r = nv1.post("/api/cong-viec", json={"ten": "Gọi lại tiệm A báo mẫu", "khach": [k1], "loai_id": loai["Gọi điện"]["id"],
                                         "bat_dau": "2026-12-07T09:00", "muc_do": "cao", "mau": "#2563eb", "lien_quan": [ids["kho"]]})
    kiem(r.status_code == 200, "nhân viên tạo việc")
    cv = r.json()
    kiem(cv["ma"].startswith("CV/") and cv["nguoi_lam_id"] == ids["nv1"] and cv["nguoi_giao_id"] == ids["nv1"], "mã tự sinh, người làm mặc định = người tạo")
    kiem(cv["bat_dau"].startswith("2026-12-07T02:00") and cv["ket_thuc"].startswith("2026-12-07T03:00"), "giờ VN 9:00 lưu UTC 2:00, kết thúc mặc định +1 giờ")
    kiem(cv["khach"][0]["ten"] == "Tiệm A" and cv["trang_thai"] == "moi", "khách liên quan + trạng thái Mới giao")
    kiem(nv1.post("/api/cong-viec", json={"ten": " "}).status_code == 400, "tên trống -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x" * 256}).status_code == 400, "tên > 255 -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "bat_dau": "2026-12-07T09:00", "ket_thuc": "2026-12-07T08:00"}).status_code == 400, "kết thúc trước bắt đầu -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "muc_do": "sieu"}).status_code == 400, "mức độ lạ -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "mau": "#000001"}).status_code == 400, "màu ngoài 7 màu -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "khach": [k2]}).status_code == 400, "gắn khách mình không được xem -> 400")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "nguoi_lam_id": 99999}).status_code == 400, "người làm lạ -> 400")
    r = nv1.post("/api/cong-viec", json={"ten": "Nhờ kho soạn hàng", "nguoi_lam_id": ids["kho"]})
    kiem(r.status_code == 200 and r.json()["nguoi_lam_id"] == ids["kho"], "giao việc cho người phòng khác")
    viec_kho = r.json()["id"]
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1, TraoDoi.noi_dung.like("Tạo công việc%"))) is not None,
             "trang khách ghi 'Tạo công việc …'")
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "cong_viec", NhatKy.hanh_dong == "tao")) is not None, "nhật ký tạo việc")

    print("Phạm vi xem")
    kiem(kho.get(f"/api/cong-viec/{cv['id']}").status_code == 200, "người liên quan xem được")
    kiem(kho.get(f"/api/cong-viec/{viec_kho}").status_code == 200, "người được giao xem được")
    d = kho.get(f"/api/cong-viec/{cv['id']}").json()
    kiem(d["khach"][0]["ten"] is None and d["khach"][0]["ma_kh"], "người không xem được khách chỉ thấy mã khách")
    kiem(nv2.get(f"/api/cong-viec/{cv['id']}").status_code == 404, "nhân viên khác không xem được")
    kiem(tp.get(f"/api/cong-viec/{cv['id']}").status_code == 200, "trưởng nhóm xem việc người phòng con làm")
    kiem(qt.get("/api/cong-viec").json()["tong"] == 2, "Admin thấy tất cả")
    kiem(nv1.get(f"/api/cong-viec?khach_id={k1}").json()["tong"] == 1, "lọc việc theo khách")
    kiem(nv2.get(f"/api/cong-viec?khach_id={k1}").status_code == 404, "không xem được khách -> không xem việc của khách đó")
    kiem(nv1.get(f"/api/khach/{k1}").json()["so_cong_viec"] == 1, "trang khách đếm số công việc")
    kiem(vao("mk").get("/api/cong-viec").json()["tong"] == 0, "Marketing: chỉ việc của mình (0)")

    print("Sửa")
    r = kho.put(f"/api/cong-viec/{viec_kho}", json={"noi_dung": "Đã soạn 3 thùng", "khoi_luong": 3})
    kiem(r.status_code == 200 and r.json()["noi_dung"] == "Đã soạn 3 thùng", "người làm sửa được nội dung")
    kiem(kho.put(f"/api/cong-viec/{viec_kho}", json={"nguoi_lam_id": ids["nv2"]}).status_code == 403, "người làm không tự đổi người thực hiện")
    kiem(kho.put(f"/api/cong-viec/{cv['id']}", json={"ten": "đổi"}).status_code == 403, "người liên quan không sửa được")
    r = nv1.put(f"/api/cong-viec/{viec_kho}", json={"nguoi_lam_id": ids["nv2"]})
    kiem(r.status_code == 200 and r.json()["nguoi_lam_id"] == ids["nv2"], "người giao đổi người thực hiện")
    r = nv1.put(f"/api/cong-viec/{cv['id']}", json={"khach": []})
    kiem(r.status_code == 200 and r.json()["khach"] == [], "bỏ khách liên quan")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "cong_viec", NhatKy.hanh_dong == "sua")) is not None, "nhật ký sửa")

    print("Xoá")
    kiem(nv2.delete(f"/api/cong-viec/{viec_kho}").status_code == 403, "người làm (không phải người giao) không xoá được")
    kiem(nv1.delete(f"/api/cong-viec/{viec_kho}").status_code == 403, "nhân viên KD không có ô Xoá -> không xoá")
    kiem(qt.delete(f"/api/cong-viec/{viec_kho}").status_code == 200, "Admin xoá (vào thùng rác)")
    kiem(qt.get(f"/api/cong-viec/{viec_kho}").status_code == 404, "việc đã xoá không còn hiện")

    print("Nâng cấp CSDL cũ")
    with db.phien() as s:  # giả lập CSDL tạo trước Lượt 2A: chưa có loại công việc, nhóm Kho chưa có quyền công việc
        s.execute(CongViec.__table__.update().values(loai_id=None))
        s.execute(LoaiCongViec.__table__.delete())
        nq = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Kho"))
        nq.quyen = {k: v for k, v in nq.quyen.items() if not k.startswith("cong_viec")}
    with db.phien() as s:
        mac_dinh.bo_sung_luot_2(s)
    with db.phien() as s:
        kiem(len(s.scalars(select(LoaiCongViec)).all()) == 7, "công ty cũ được thêm 7 loại công việc mặc định")
        kiem(s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Kho")).quyen.get("cong_viec") == [Q.T, Q.TH, Q.S], "nhóm mặc định được thêm quyền công việc")
        mac_dinh.bo_sung_luot_2(s)
        kiem(len(s.scalars(select(LoaiCongViec)).all()) == 7, "chạy lại không thêm trùng")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
