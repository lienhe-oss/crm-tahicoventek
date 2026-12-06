"""Test Lượt 2D (06/12/2026): lịch hẹn — công việc theo khoảng ngày (giờ VN), bỏ việc Huỷ, áp bộ lọc, giới hạn khoảng.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2d.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2d_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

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
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ")):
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
    chuan_bi()
    nv1, nv2 = vao("nv1"), vao("nv2")
    tao = lambda c, **d: c.post("/api/cong-viec", json=d).json()  # noqa: E731
    a = tao(nv1, ten="Gặp khách sáng 10/12", bat_dau="2026-12-10T08:00", ket_thuc="2026-12-10T09:00")
    b = tao(nv1, ten="Việc 23:30 ngày 10 (giờ VN)", bat_dau="2026-12-10T23:30", ket_thuc="2026-12-10T23:50")
    c = tao(nv1, ten="Lắp đặt 2 ngày 11-12", bat_dau="2026-12-11T08:00", ket_thuc="2026-12-12T17:00", muc_do="cao")
    d = tao(nv1, ten="Việc huỷ 10/12", bat_dau="2026-12-10T10:00", ket_thuc="2026-12-10T11:00")
    nv1.post(f"/api/cong-viec/{d['id']}/trang-thai", json={"trang_thai": "huy", "ly_do": "khách hoãn"})
    tao(nv2, ten="Việc của nv2 ngày 10", bat_dau="2026-12-10T08:00", ket_thuc="2026-12-10T09:00")

    print("Khoảng ngày")
    ids = lambda r: [x["id"] for x in r.json()["viec"]]  # noqa: E731
    r = nv1.get("/api/cong-viec/lich?tu=2026-12-10&den=2026-12-10")
    kiem(r.status_code == 200 and ids(r) == [a["id"], b["id"]], "ngày 10: 2 việc (23:30 giờ VN vẫn là ngày 10), bỏ việc Huỷ, không thấy việc người khác")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-12&den=2026-12-12")) == [c["id"]], "việc kéo dài 2 ngày hiện ở ngày thứ 2")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-11&den=2026-12-13")) == [c["id"]], "khoảng nhiều ngày")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-09&den=2026-12-09")) == [], "ngày trống")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-10&den=2026-12-10&trang_thai=huy")) == [d["id"]], "lọc Huỷ thì thấy việc Huỷ")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-01&den=2026-12-31&muc_do=cao")) == [c["id"]], "áp bộ lọc mức độ")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-01&den=2026-12-31&tg=hom_nay")) == [a["id"], b["id"], c["id"]], "bỏ qua lọc thời gian khác (lịch dùng khoảng ngày)")
    kiem(nv1.get("/api/cong-viec/lich?tu=2026-12-10&den=2026-12-09").status_code == 400, "đến trước từ -> 400")
    kiem(nv1.get("/api/cong-viec/lich?tu=2026-01-01&den=2026-12-31").status_code == 400, "quá 62 ngày -> 400")
    kiem(nv1.get("/api/cong-viec/lich?tu=abc&den=2026-12-31").status_code == 400, "ngày sai dạng -> 400")
    kiem(nv1.get("/api/cong-viec/lich").status_code == 400, "thiếu khoảng ngày -> 400")
    kiem(ids(nv1.get("/api/cong-viec/lich?tu=2026-12-10&den=2026-12-10&cua_toi=true")) == [a["id"], b["id"]], "Của tôi")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
