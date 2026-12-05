"""Test Lượt 1G (06/12/2026): luật thu hồi khách + nhắc "Sắp thu hồi" — dữ liệu giả.

Mặc định TẮT; chỉ người có quyền sửa Cài đặt CRM lưu luật / chạy thật; kiểm hợp lệ; mốc "chưa chăm sóc" = muộn nhất của
liên hệ cuối / lúc được giao / ngày tạo; thu về trưởng phòng (lên phòng cha) / 1 người / chờ chia lại; chạy thử không ghi;
chạy thật ghi nhật ký + trao đổi; tự chạy 1 lần / ngày từ 7:00.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1g.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1g_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q, thu_hoi  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, LanChayThuHoi, NhatKy, NhomQuyen, ThanhVien, TraoDoi, bay_gio  # noqa: E402

MK = "matkhau123"
LOI = []
VN = timezone(timedelta(hours=7))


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
                                 ("tp", "Trưởng nhóm kinh doanh", "Team Bán lẻ"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        s.flush()
        s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == "Team Bán lẻ")).truong_phong_id = ids["tp"]
        ids["ct"] = ven.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def lui(kid, tao=None, lien_he=None, giao=None):
    """Đẩy lùi mốc thời gian của khách (số ngày trước)."""
    with db.phien() as s:
        k = s.get(KhachHang, kid)
        bg = bay_gio()
        if tao is not None:
            k.tao_luc = bg - timedelta(days=tao)
        k.lien_he_cuoi = bg - timedelta(days=lien_he) if lien_he is not None else None
        k.giao_luc = bg - timedelta(days=giao) if giao is not None else None


def phu_trach(kid):
    with db.phien() as s:
        return s.get(KhachHang, kid).phu_trach_id


def main():
    ids = chuan_bi()
    qt, nv1, tp = vao("qt"), vao("nv1"), vao("tp")
    gd = {g["ten"]: g["id"] for g in qt.get("/api/cau-hinh").json()["giai_doan"]}

    print("Mặc định TẮT")
    d = qt.get("/api/thu-hoi").json()
    kiem(d["luat"] and not any(x["bat"] for x in d["luat"]), "mọi luật tắt")
    kiem(qt.get("/api/cau-hinh").json()["thu_hoi_bat"] is False, "cấu hình báo chưa bật")
    kiem(qt.post("/api/thu-hoi/chay", json={}).json()["so_thu_hoi"] == 0, "chạy thử khi tắt: 0 khách")
    kiem(thu_hoi.tu_chay() == [], "tự chạy khi tắt: không làm gì")

    print("Quyền + hợp lệ")
    kiem(nv1.get("/api/thu-hoi").status_code == 403, "nhân viên không xem cài đặt luật")
    kiem(nv1.put("/api/thu-hoi", json={"luat": []}).status_code == 403, "nhân viên không lưu luật")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True}]}).status_code == 400, "bật mà thiếu số ngày thu hồi -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "nhac_sau": 5, "thu_hoi_sau": 5}]}).status_code == 400,
         "nhắc >= thu hồi -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "thu_hoi_sau": 5, "thu_ve": "nguoi"}]}).status_code == 400,
         "thu về 1 người mà chưa chọn người -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": 99999, "bat": False}]}).status_code == 400, "mối quan hệ lạ -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "thu_hoi_sau": 0}]}).status_code == 400, "0 ngày -> 400")

    print("Khách giả + luật")
    tao = lambda c, ten, so: c.post("/api/khach", json={"ten": ten, "sdt": so}).json()["id"]  # noqa: E731
    A = tao(nv1, "A quá hạn", "0917000001")
    B = tao(nv1, "B mới trao đổi", "0917000002")
    C = tao(nv1, "C xác định nhu cầu", "0917000003")
    D = tao(nv1, "D vừa được giao", "0917000004")
    E = tao(nv1, "E đã mua", "0917000005")
    F = tao(tp, "F của trưởng phòng", "0917000006")
    nv1.post(f"/api/khach/{C}/giai-doan", json={"giai_doan_id": gd["Đang xác định nhu cầu"]})
    nv1.post(f"/api/khach/{E}/giai-doan", json={"giai_doan_id": gd["Khách hàng"]})
    nv1.post(f"/api/khach/{B}/trao-doi", json={"noi_dung": "Đã gọi"})
    lui(A, tao=10)
    lui(B, tao=10, lien_he=1)
    lui(C, tao=10)
    lui(D, tao=10, giao=1)
    lui(E, tao=10)
    lui(F, tao=10)
    luat = [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "nhac_sau": 3, "thu_hoi_sau": 5, "thu_ve": "truong_phong"},
            {"giai_doan_id": gd["Đang xác định nhu cầu"], "bat": True, "thu_hoi_sau": 5, "thu_ve": "nguoi", "nguoi_nhan_id": ids["sa"]},
            {"giai_doan_id": gd["Khách hàng"], "bat": False, "thu_hoi_sau": 5}]
    r = qt.put("/api/thu-hoi", json={"luat": luat})
    kiem(r.status_code == 200, "Admin lưu luật")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "luat_thu_hoi")) is not None, "lưu luật có nhật ký")
    kiem(qt.get("/api/cau-hinh").json()["thu_hoi_bat"] is True, "cấu hình báo đã bật")

    print("Nhắc 'Sắp thu hồi'")
    d = nv1.get("/api/khach?nhanh=sap_thu_hoi").json()
    kiem(sorted(k["ten"] for k in d["khach"]) == ["A quá hạn", "C xác định nhu cầu"], "bộ lọc Sắp thu hồi: đúng A, C (B vừa trao đổi, D vừa giao, E luật tắt)")
    kiem(nv1.get("/api/khach").json()["sap_thu_hoi"] == 2, "danh sách báo nhân viên: 2 khách của bạn sắp bị thu hồi")

    print("Chạy thử (không ghi)")
    d = qt.post("/api/thu-hoi/chay", json={"chay_thu": True}).json()
    thu = {x["khach_id"]: x for x in d["thu_hoi"]}
    kiem(set(thu) == {A, C}, f"chạy thử: thu A, C (được {sorted(thu)})")
    kiem(thu[A]["ve_id"] == ids["tp"] and thu[C]["ve_id"] == ids["sa"], "A -> trưởng phòng, C -> người được chọn")
    kiem(thu[A]["so_ngay"] >= 9, "báo số ngày chưa chăm sóc")
    kiem([x["khach_id"] for x in d["bo_qua"]] == [F], "F (của chính trưởng phòng, phòng cha không có trưởng) -> bỏ qua có lý do")
    kiem(phu_trach(A) == ids["nv1"], "chạy thử không đổi người phụ trách")
    with db.phien() as s:
        kiem(s.scalar(select(LanChayThuHoi)) is None, "chạy thử không ghi lần chạy")
    kiem(nv1.post("/api/thu-hoi/chay", json={"chay_thu": True}).status_code == 403, "nhân viên không chạy thử được")
    kiem(tp.post("/api/thu-hoi/chay", json={"chay_thu": False}).status_code == 403, "trưởng nhóm không chạy thật được")

    print("Chạy thật")
    d = qt.post("/api/thu-hoi/chay", json={"chay_thu": False}).json()
    kiem(not d["chay_thu"] and d["so_thu_hoi"] == 2, "chạy thật: thu hồi 2 khách")
    kiem(phu_trach(A) == ids["tp"] and phu_trach(C) == ids["sa"] and phu_trach(B) == ids["nv1"] and phu_trach(E) == ids["nv1"],
         "A về trưởng phòng, C về người nhận; B, E giữ nguyên")
    with db.phien() as s:
        kiem(s.get(KhachHang, A).giao_luc is not None, "ghi lúc giao mới")
        kiem(len(s.scalars(select(NhatKy).where(NhatKy.hanh_dong == "thu_hoi")).all()) == 2, "nhật ký từng khách bị thu hồi")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == A, TraoDoi.noi_dung.like("Thu hồi theo luật%"))) is not None, "trao đổi hệ thống ghi lý do")
        lan = s.scalar(select(LanChayThuHoi))
        kiem(lan is not None and lan.so_thu_hoi == 2 and lan.nguoi_dung_id == ids["qt"], "ghi lần chạy (ai, bao nhiêu)")
    kiem(nv1.get(f"/api/khach/{A}").status_code == 404, "người cũ không còn thấy khách bị thu hồi")
    kiem(qt.post("/api/thu-hoi/chay", json={}).json()["so_thu_hoi"] == 0, "chạy lại ngay: khách vừa giao không bị thu tiếp")
    kiem(len(qt.get("/api/thu-hoi").json()["lan_chay"]) == 1, "lịch sử chạy hiện ở Cài đặt")

    print("Thu về Chờ chia lại")
    luat[0]["thu_ve"] = "cho_chia"
    qt.put("/api/thu-hoi", json={"luat": luat})
    lui(A, tao=20, giao=10)
    qt.post("/api/thu-hoi/chay", json={"chay_thu": False})
    kiem(phu_trach(A) is None, "A về Chờ chia lại (chưa có người phụ trách)")
    d = qt.get("/api/khach?phu_trach_id=0").json()
    kiem(sorted(k["id"] for k in d["khach"]) == sorted([A, F]), "lọc 'Chờ chia lại' thấy A + F (F giờ thu về chờ chia, không cần trưởng phòng)")
    kiem(tp.get(f"/api/khach/{A}").status_code == 404, "trưởng nhóm không thấy khách chờ chia (chỉ người xem tất cả)")
    r = qt.post(f"/api/khach/{A}/phu-trach", json={"nguoi_dung_id": ids["nv2"]})
    kiem(r.status_code == 200 and phu_trach(A) == ids["nv2"], "Quản trị chia lại cho nhân viên khác")

    print("Tự chạy mỗi ngày")
    hom_nay = datetime.now(VN)
    sang = lambda gio: datetime(hom_nay.year, hom_nay.month, hom_nay.day, gio, 0, tzinfo=VN).astimezone(timezone.utc)  # noqa: E731
    lui(B, tao=20, lien_he=10)
    kiem(thu_hoi.tu_chay(sang(6)) == [], "trước 7:00 không chạy")
    kiem(thu_hoi.tu_chay(sang(8)) == [ids["ct"]], "sau 7:00 chạy")
    kiem(thu_hoi.tu_chay(sang(9)) == [], "mỗi ngày chỉ chạy 1 lần")
    with db.phien() as s:
        tu = s.scalar(select(LanChayThuHoi).where(LanChayThuHoi.nguoi_dung_id.is_(None)))
        kiem(tu is not None, "lần tự chạy ghi lại (người chạy trống = tự động)")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == B, TraoDoi.noi_dung.like("Thu hồi tự động%"))) is not None, "trao đổi ghi 'Thu hồi tự động'")

    print("Tắt lại")
    for x in luat:
        x["bat"] = False
    qt.put("/api/thu-hoi", json={"luat": luat})
    kiem(qt.get("/api/cau-hinh").json()["thu_hoi_bat"] is False and nv1.get("/api/khach").json()["sap_thu_hoi"] is None, "tắt hết: không nhắc nữa")
    kiem(nv1.get("/api/khach?nhanh=sap_thu_hoi").json()["tong"] == 0, "bộ lọc Sắp thu hồi rỗng khi tắt")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
