"""Test Lượt 2H (06/12/2026): luật nhắc chăm sóc — mặc định tắt, kiểm biến, chạy thử không ghi, chống trùng, giao người, nhật ký, tự chạy.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2h.py
"""
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2h_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, luat_nhac as LN, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (BoPhan, CongViec, GiaiDoan, KhachHang, LanChayNhac, NhomQuyen, ThanhVien, TraoDoi,  # noqa: E402
                        bay_gio)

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
        for ten, nhom, phong in (("sa", "Sales Admin", "BAN GIÁM ĐỐC"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH")):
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


def lui(kid, ngay):
    with db.phien() as s:
        k = s.get(KhachHang, kid)
        k.lien_he_cuoi = bay_gio() - timedelta(days=ngay)
        k.tao_luc = bay_gio() - timedelta(days=ngay + 1)


def main():
    ids = chuan_bi()
    sa, nv1, nv2 = vao("sa"), vao("nv1"), vao("nv2")
    k1 = nv1.post("/api/khach", json={"ten": "Tiệm Hoà", "sdt": "0918000001"}).json()["id"]
    k2 = nv1.post("/api/khach", json={"ten": "Tiệm Lan", "sdt": "0918000002"}).json()["id"]
    k3 = nv2.post("/api/khach", json={"ten": "Tiệm Mới", "sdt": "0918000003"}).json()["id"]
    k4 = nv2.post("/api/khach", json={"ten": "Tiệm của nv2", "sdt": "0918000004"}).json()["id"]
    lui(k1, 40)
    lui(k2, 10)
    lui(k4, 45)
    with db.phien() as s:
        gd = {g.ten: g.id for g in s.scalars(select(GiaiDoan))}
        gd_k1 = s.get(KhachHang, k1).giai_doan_id
        s.get(KhachHang, k4).giai_doan_id = [g for g in gd.values() if g != gd_k1][0]

    print("Kiểm biến + quyền + mặc định tắt")
    goc = {"ten": "Khách 30 ngày chưa liên hệ", "so_ngay": 30, "han_gio": 24, "ten_viec": "Gọi chăm sóc {{ten_khach}} ({{so_ngay}} ngày)",
           "noi_dung": "MQH: {{mqh}} · SĐT {{ sdt }}"}
    kiem(nv1.post("/api/luat-nhac", json=goc).status_code == 403, "nhân viên không tạo luật")
    for them, ten in (({"ten_viec": "Gọi {{at.e_account_name}}"}, "biến lạ ở tên việc"), ({"noi_dung": "Chào {{ten_khach}"}, "ngoặc chưa đóng"),
                      ({"ten_viec": "Gọi {{ten_khach}} }}"}, "ngoặc đóng thừa"), ({"ten_viec": " "}, "tên việc trống"),
                      ({"so_ngay": 0}, "số ngày 0"), ({"han_gio": 0}, "hạn 0"), ({"giai_doan_ids": [9999]}, "MQH lạ"),
                      ({"giao_cho": "nguoi"}, "giao 1 người mà chưa chọn người"), ({"giao_cho": "ai_do"}, "cách giao lạ")):
        kiem(sa.post("/api/luat-nhac", json=dict(goc, **them)).status_code == 400, f"chặn: {ten}")
    r = sa.post("/api/luat-nhac", json=dict(goc, bat=True))
    kiem(r.status_code == 200 and r.json()["bat"] is False, "luật mới luôn TẮT (dù gửi bat=true)")
    lid = r.json()["id"]
    x = sa.get("/api/luat-nhac").json()
    kiem(len(x["luat"]) == 1 and x["sua_duoc"] and "ten_khach" in x["bien"], "xem danh sách luật + biến dùng được")

    print("Chạy thử (không ghi)")
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()
    kiem(r["chay_thu"] and r["so_tao"] == 2 and {m["khach_id"] for m in r["tao"]} == {k1, k4}, "chạy thử luật đang tắt: 2 khách quá 30 ngày (k1, k4)")
    m1 = [m for m in r["tao"] if m["khach_id"] == k1][0]
    kiem(m1["ten_viec"] == "Gọi chăm sóc Tiệm Hoà (40 ngày)" and m1["nguoi_id"] == ids["nv1"] and "SĐT 0918000001" in m1["noi_dung"],
         "điền biến vào tên / nội dung; giao người phụ trách")
    with db.phien() as s:
        kiem(s.scalar(select(CongViec.id)) is None and s.scalar(select(LanChayNhac.id)) is None, "chạy thử không tạo việc, không ghi lần chạy")
    kiem(sa.post("/api/luat-nhac/chay", json={"luat_id": lid, "chay_thu": False}).status_code == 400, "không chạy thật luật đang tắt")
    kiem(sa.post("/api/luat-nhac/chay", json={"chay_thu": False}).json()["so_tao"] == 0, "không có luật bật -> chạy ngay không tạo gì")
    kiem(LN.tu_chay() == [], "tự chạy: không có luật bật -> không làm gì")

    print("Bật + chạy thật + chống trùng")
    kiem(nv1.put(f"/api/luat-nhac/{lid}", json={"bat": True}).status_code == 403, "nhân viên không bật luật")
    kiem(sa.put(f"/api/luat-nhac/{lid}", json={"bat": True}).json()["bat"], "Sales Admin bật luật")
    r = sa.post("/api/luat-nhac/chay", json={"chay_thu": False}).json()
    kiem(r["so_tao"] == 2, "chạy thật: tạo 2 việc")
    v = nv1.get(f"/api/cong-viec?luat_nhac_id={lid}").json()
    kiem(v["tong"] == 1 and v["viec"][0]["ten"] == "Gọi chăm sóc Tiệm Hoà (40 ngày)", "nv1 thấy việc nhắc của khách mình")
    ct = nv1.get(f"/api/cong-viec/{v['viec'][0]['id']}").json()
    kiem(ct["luat_nhac"]["ten"] == "Khách 30 ngày chưa liên hệ" and ct["nguoi_giao_id"] == ids["sa"] and [x["khach_id"] for x in ct["khach"]] == [k1],
         "trang việc: luật nhắc, người giao = người bấm chạy, gắn khách")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1, TraoDoi.noi_dung.like("Luật nhắc%"))) is not None, "lịch sử khách ghi 1 dòng")
        kiem([x.so_tao for x in s.scalars(select(LanChayNhac).order_by(LanChayNhac.id))] == [0, 2], "nhật ký: bấm tay luôn ghi (lần không có luật bật = 0 việc), lần này 2 việc")
    r = sa.post("/api/luat-nhac/chay", json={"chay_thu": False}).json()
    kiem(r["so_tao"] == 0 and r["so_bo_qua"] == 2 and r["bo_qua"][0]["ly_do"] == "đang có việc nhắc chưa xong", "chạy lại: không tạo trùng (đang có việc nhắc)")
    kiem(LN.tu_chay() == [], "tự chạy cũng không tạo trùng")
    with db.phien() as s:
        kiem(len(s.scalars(select(LanChayNhac)).all()) == 3, "tự chạy không tạo gì -> không ghi lần chạy (chỉ thêm lần bấm tay)")

    print("Hoàn thành việc -> hết nhắc tới khi lại quá hạn")
    vid = v["viec"][0]["id"]
    nv1.post(f"/api/cong-viec/{vid}/trang-thai", json={"trang_thai": "cho_xac_nhan"})
    kiem(sa.post(f"/api/cong-viec/{vid}/trang-thai", json={"trang_thai": "xong", "sao": 5}).status_code == 200, "người giao xác nhận hoàn thành")
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()
    kiem(k1 not in [m["khach_id"] for m in r["tao"] + r["bo_qua"]], "xong việc = đã liên hệ -> khách không còn khớp luật")
    lui(k1, 35)
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": lid}).json()
    kiem(k1 in [m["khach_id"] for m in r["tao"]], "lại quá 30 ngày + việc cũ đã xong -> nhắc lần mới")

    print("Lọc MQH / giao 1 người / bỏ qua")
    with db.phien() as s:
        gd_k4 = s.get(KhachHang, k4).giai_doan_id
    r = sa.post("/api/luat-nhac", json=dict(goc, ten="Chỉ MQH của k4", so_ngay=5, giai_doan_ids=[gd_k4], giao_cho="nguoi", nguoi_id=ids["tp"]))
    l2 = r.json()["id"]
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": l2}).json()
    kiem(r["so_tao"] == 0 and r["so_bo_qua"] == 1 and r["bo_qua"][0]["khach_id"] == k4, "lọc theo MQH (k4 đang có việc nhắc -> bỏ qua)")
    with db.phien() as s:
        s.get(KhachHang, k2).giai_doan_id = gd_k4
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": l2}).json()
    kiem([(m["khach_id"], m["nguoi_id"]) for m in r["tao"]] == [(k2, ids["tp"])], "giao 1 người cố định")
    with db.phien() as s:
        s.get(KhachHang, k2).phu_trach_id = None
    sa.put(f"/api/luat-nhac/{l2}", json=dict(goc, ten="Chỉ MQH của k4", so_ngay=5, giai_doan_ids=[gd_k4], giao_cho="phu_trach"))
    r = sa.post("/api/luat-nhac/chay", json={"luat_id": l2}).json()
    kiem(r["bo_qua"] and any(m["khach_id"] == k2 and m["ly_do"] == "khách chưa có người phụ trách" for m in r["bo_qua"]), "khách chưa có người phụ trách -> bỏ qua có lý do")
    kiem(k3 not in [m["khach_id"] for m in r["tao"] + r["bo_qua"]], "khách mới tạo không khớp")

    print("Nhiều luật cùng khớp 1 khách")
    sa.put(f"/api/luat-nhac/{l2}", json={"bat": True})
    lui(k1, 50)
    with db.phien() as s:
        s.get(KhachHang, k1).giai_doan_id = gd_k4
    r = sa.post("/api/luat-nhac/chay", json={"chay_thu": True}).json()
    kiem([m["luat_id"] for m in r["tao"] if m["khach_id"] == k1] == [lid], "1 khách khớp 2 luật -> chỉ 1 việc (luật đứng trước)")
    tao = LN.tu_chay()
    kiem(tao == [ids["ct"]], "tự chạy có luật bật -> tạo việc")
    with db.phien() as s:
        lan = s.scalars(select(LanChayNhac).order_by(LanChayNhac.id.desc())).first()
        kiem(lan.nguoi_dung_id is None and lan.so_tao >= 1, "nhật ký ghi lần tự động")
        v = s.scalar(select(CongViec).where(CongViec.luat_nhac_id == lid).order_by(CongViec.id.desc()))
        kiem(v.nguoi_giao_id == ids["sa"], "tự động: người giao = người tạo luật")

    print("Xoá luật")
    kiem(sa.delete(f"/api/luat-nhac/{l2}").status_code == 200 and len(sa.get("/api/luat-nhac").json()["luat"]) == 1, "xoá luật")
    kiem(len(sa.get("/api/luat-nhac").json()["lan_chay"]) >= 3, "danh sách nhật ký chạy")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
