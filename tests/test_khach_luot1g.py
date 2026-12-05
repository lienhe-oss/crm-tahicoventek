"""Test Lượt 1G (06/12/2026): luật thu hồi khách + nhắc "Sắp thu hồi" — dữ liệu giả.

Mặc định TẮT; chỉ người có quyền sửa Cài đặt CRM lưu luật / chạy thật; kiểm hợp lệ; mốc "chưa chăm sóc" = muộn nhất của
liên hệ cuối / lúc được giao / ngày tạo; thời gian tính bằng phút (như luật TAHICO "15 phút / 60 phút"); thu về trưởng phòng
(lên phòng cha) / 1 người / chờ chia lại; chạy thử không ghi; chạy thật ghi nhật ký + trao đổi; tự chạy mỗi 5 phút (mọi giờ).

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1g.py
"""
import os
import sys
import tempfile
from datetime import timedelta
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


NGAY = 1440


def lui(kid, tao=None, lien_he=None, giao=None, don_vi=NGAY):
    """Đẩy lùi mốc thời gian của khách (mặc định tính bằng ngày; don_vi=1 -> phút)."""
    with db.phien() as s:
        k = s.get(KhachHang, kid)
        bg = bay_gio()
        if tao is not None:
            k.tao_luc = bg - timedelta(minutes=tao * don_vi)
        k.lien_he_cuoi = bg - timedelta(minutes=lien_he * don_vi) if lien_he is not None else None
        k.giao_luc = bg - timedelta(minutes=giao * don_vi) if giao is not None else None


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
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "nhac_phut": 60, "thu_hoi_phut": 60}]}).status_code == 400,
         "nhắc >= thu hồi -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "thu_hoi_phut": 60, "thu_ve": "nguoi"}]}).status_code == 400,
         "thu về 1 người mà chưa chọn người -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": 99999, "bat": False}]}).status_code == 400, "mối quan hệ lạ -> 400")
    kiem(qt.put("/api/thu-hoi", json={"luat": [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "thu_hoi_phut": 0}]}).status_code == 400, "0 phút -> 400")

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
    luat = [{"giai_doan_id": gd["Mới tiếp nhận"], "bat": True, "nhac_phut": 3 * NGAY, "thu_hoi_phut": 5 * NGAY, "thu_ve": "truong_phong"},
            {"giai_doan_id": gd["Đang xác định nhu cầu"], "bat": True, "thu_hoi_phut": 5 * NGAY, "thu_ve": "nguoi", "nguoi_nhan_id": ids["sa"]},
            {"giai_doan_id": gd["Khách hàng"], "bat": False, "thu_hoi_phut": 5 * NGAY}]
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
    kiem(thu[A]["so_phut"] >= 9 * NGAY and thu[A]["chua_cham"].startswith(("9 ngày", "10 ngày")) and thu[A]["luat"] == "5 ngày",
         f"báo thời gian chưa chăm sóc dễ đọc ({thu[A]['chua_cham']}, luật {thu[A]['luat']})")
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

    print("Tự chạy mỗi 5 phút")
    lui(B, tao=20, lien_he=10)
    kiem(thu_hoi.tu_chay() == [ids["ct"]], "tự chạy: có khách quá hạn -> thu hồi")
    kiem(thu_hoi.tu_chay() == [], "lần sau không còn khách quá hạn -> không làm gì")
    with db.phien() as s:
        tu = s.scalars(select(LanChayThuHoi).where(LanChayThuHoi.nguoi_dung_id.is_(None))).all()
        kiem(len(tu) == 1, "chỉ ghi lần tự chạy CÓ thu hồi (không rác nhật ký mỗi 5 phút)")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == B, TraoDoi.noi_dung.like("Thu hồi tự động%"))) is not None, "trao đổi ghi 'Thu hồi tự động'")

    print("Luật kiểu TAHICO: nhắc 15 phút, thu hồi 60 phút")
    luat[0].update(nhac_phut=15, thu_hoi_phut=60)
    kiem(qt.put("/api/thu-hoi", json={"luat": luat}).json()["luat"][0]["thu_hoi_phut"] == 60, "lưu 15 phút / 60 phút")
    G = tao(nv1, "G mới nhắn 30 phút", "0917000007")
    H = tao(nv1, "H mới nhắn 70 phút", "0917000008")
    lui(G, tao=30, don_vi=1)
    lui(H, tao=70, don_vi=1)
    kiem(sorted(k["ten"] for k in nv1.get("/api/khach?nhanh=sap_thu_hoi").json()["khach"]) == ["D vừa được giao", "G mới nhắn 30 phút", "H mới nhắn 70 phút"],
         "30 phút + 70 phút (+ D giao từ hôm qua) đều trong 'Sắp thu hồi'")
    d = qt.post("/api/thu-hoi/chay", json={}).json()
    kiem(sorted(x["khach_id"] for x in d["thu_hoi"]) == sorted([D, H]) and d["thu_hoi"][0]["luat"] == "1 giờ",
         "chạy thử: H (quá 60 phút) + D bị thu, G (30 phút) chưa")
    kiem(thu_hoi.tu_chay() == [ids["ct"]] and phu_trach(H) is None and phu_trach(G) == ids["nv1"], "tự chạy: H về chờ chia, G giữ nguyên")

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
