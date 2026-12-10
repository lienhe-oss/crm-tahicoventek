"""Test Lượt 2G (06/12/2026): lịch đi tuyến — ngày khớp Thứ / Tuần, giới hạn 1 năm, người làm theo phụ trách, xem / huỷ.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2g.py
"""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2g_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, di_tuyen as DT, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongViec, NhomQuyen, ThanhVien, TraoDoi  # noqa: E402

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
        for ten, nhom, phong in (("bgd", "Ban Giám Đốc", "BAN GIÁM ĐỐC"), ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("mk", "Marketing", "P. MARKETING")):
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
    bgd, tp, nv1, nv2, mk = vao("bgd"), vao("tp"), vao("nv1"), vao("nv2"), vao("mk")

    print("Ngày khớp Thứ / Tuần")
    d = DT.ngay_khop([0], [1, 2, 3, 4, 5], date(2026, 12, 1), date(2026, 12, 31))
    kiem([x.day for x in d] == [7, 14, 21, 28], "T2 mọi tuần tháng 12/2026: 7, 14, 21, 28")
    d = DT.ngay_khop([0, 3], [1, 3], date(2026, 12, 1), date(2026, 12, 31))
    kiem([x.day for x in d] == [3, 7, 17, 21], "T2 + T5 tuần 1 và 3: 3, 7, 17, 21 (tuần = lần thứ mấy của thứ đó trong tháng)")
    kiem([x.day for x in DT.ngay_khop([1], [5], date(2026, 12, 1), date(2026, 12, 31))] == [29], "T3 tuần 5: 29/12")

    k1 = nv1.post("/api/khach", json={"ten": "Tiệm Hoà", "sdt": "0918000001"}).json()["id"]
    k2 = nv1.post("/api/khach", json={"ten": "Tiệm Lan", "sdt": "0918000002"}).json()["id"]
    k3 = nv2.post("/api/khach", json={"ten": "Tiệm của nv2", "sdt": "0918000003"}).json()["id"]
    goc = {"thu": [0, 3], "tuan": [1, 2, 3, 4, 5], "tu": "2026-12-07", "den": "2026-12-31", "gio_bd": "08:30", "gio_kt": "10:00"}

    print("Kiểm dữ liệu")
    kiem(nv1.post("/api/di-tuyen", json=dict(goc, khach=[k1, k3])).status_code == 400, "khách không được xem -> 400")
    sai = [({"thu": []}, "chưa chọn thứ"), ({"thu": [7]}, "thứ lạ"), ({"tuan": [6]}, "tuần lạ"), ({"tu": "2026-12-31", "den": "2026-12-01"}, "đến trước từ"),
           ({"tu": "2026-01-01", "den": "2027-01-01"}, "quá 1 năm (01/01 → 01/01 năm sau)"), ({"gio_bd": "10:00", "gio_kt": "09:00"}, "giờ kết thúc trước giờ bắt đầu"),
           ({"gio_bd": "25:00"}, "giờ sai"), ({"tu": "2026-12-08", "den": "2026-12-09"}, "không ngày nào khớp"), ({"tu": "abc"}, "ngày sai dạng")]
    for them, ten in sai:
        kiem(nv1.post("/api/di-tuyen", json=dict(goc, khach=[k1], **them)).status_code == 400, f"chặn: {ten}")
    kiem(mk.post("/api/di-tuyen", json=dict(goc, khach=[k1])).status_code in (400, 403), "Marketing (không có quyền khách) không tạo")

    kiem(nv1.post("/api/di-tuyen", json=dict(goc, khach=[k1], tu="2026-01-01", den="2026-12-31", chay_thu=True)).status_code == 200, "đúng 1 năm (01/01 → 31/12) được")
    print("Chạy thử + tạo")
    r = nv1.post("/api/di-tuyen", json=dict(goc, khach=[k1, k2], chay_thu=True)).json()
    kiem(r["so_viec"] == 16 and r["so_ngay"] == 8 and r["ngay_dau"][:2] == ["2026-12-07", "2026-12-10"] and r["mo_ta"] == "T2, T5", "chạy thử: 8 ngày (T2, T5 từ 07/12 tới 31/12) × 2 khách = 16 việc")
    with db.phien() as s:
        kiem(s.scalar(select(CongViec.id)) is None, "chạy thử không ghi gì")
    r = nv1.post("/api/di-tuyen", json=dict(goc, khach=[k1, k2], noi_dung="Kiểm máy, nhắc thay dầu"))
    kiem(r.status_code == 200 and r.json()["so_viec"] == 16, "tạo lịch: 16 việc")
    lid = r.json()["id"]
    d = nv1.get(f"/api/cong-viec?lich_tuyen_id={lid}&so_dong=100").json()
    kiem(d["tong"] == 16 and all(v["nguoi_lam_id"] == ids["nv1"] for v in d["viec"]), "người làm = người phụ trách khách (nv1)")
    v = nv1.get(f"/api/cong-viec/{d['viec'][0]['id']}").json()
    kiem(v["ten"] in ("Đi tuyến: Tiệm Hoà", "Đi tuyến: Tiệm Lan") and v["noi_dung"] == "Kiểm máy, nhắc thay dầu" and len(v["khach"]) == 1, "tên việc + nội dung + gắn khách")
    kiem(v["lich_tuyen"]["id"] == lid and v["lich_tuyen"]["mo_ta"] == "T2, T5", "trang việc hiện lịch đi tuyến")
    with db.phien() as s:
        vs = s.scalars(select(CongViec).where(CongViec.lich_tuyen_id == lid).order_by(CongViec.bat_dau)).all()
        kiem(vs[0].bat_dau.isoformat().startswith("2026-12-07 01:30") or str(vs[0].bat_dau).startswith("2026-12-07 01:30"), "giờ 08:30 giờ VN")
        td = s.scalars(select(TraoDoi).where(TraoDoi.khach_id == k1, TraoDoi.loai == "he_thong")).all()
        kiem(len([t for t in td if "lịch đi tuyến" in t.noi_dung]) == 1 and not [t for t in td if "Đi tuyến:" in t.noi_dung],
             "lịch sử khách: 1 dòng cho cả lịch (không 8 dòng)")

    r = tp.post("/api/di-tuyen", json=dict(goc, khach=[k3], thu=[2], nguoi_lam_id=ids["nv1"]))
    kiem(r.status_code == 200, "trưởng nhóm tạo lịch cho khách của nv2, giao người làm nv1")
    lid2 = r.json()["id"]
    kiem(all(v["nguoi_lam_id"] == ids["nv1"] for v in tp.get(f"/api/cong-viec?lich_tuyen_id={lid2}").json()["viec"]), "người làm chọn riêng")

    print("Danh sách / quyền")
    kiem({x["id"] for x in nv1.get("/api/di-tuyen").json()} == {lid, lid2}, "nv1 thấy lịch mình tạo + lịch có việc giao cho mình")
    kiem(nv2.get("/api/di-tuyen").json() == [] and nv2.get(f"/api/di-tuyen/{lid}").status_code == 404, "nv2 không thấy lịch không liên quan")
    kiem(len(bgd.get("/api/di-tuyen").json()) == 2, "BGĐ (xem tất cả công việc) thấy hết")
    x = nv1.get(f"/api/di-tuyen/{lid}").json()
    kiem(x["so_viec"] == 16 and [k["ten"] for k in x["khach"]] == ["Tiệm Hoà", "Tiệm Lan"] and x["huy_duoc"], "chi tiết lịch")
    kiem(nv1.get(f"/api/di-tuyen/{lid2}").json()["huy_duoc"] is False and nv1.post(f"/api/di-tuyen/{lid2}/huy").status_code == 403,
         "người làm (không tạo lịch) không huỷ được")

    print("Huỷ")
    with db.phien() as s:  # giả 1 việc đã qua (ngày cũ) + 1 việc đang làm -> không bị huỷ
        vs = s.scalars(select(CongViec).where(CongViec.lich_tuyen_id == lid).order_by(CongViec.bat_dau)).all()
        from datetime import datetime, timezone
        vs[0].bat_dau = datetime(2026, 1, 5, 1, 30, tzinfo=timezone.utc)
        vs[0].ket_thuc = datetime(2026, 1, 5, 3, 0, tzinfo=timezone.utc)
        vs[1].trang_thai = "dang_lam"
    # 10/12/2026: lịch cố định 07/12 -> 31/12 nên "việc chưa tới" đổi theo ngày chạy test; đóng băng đồng hồ ở 06/12 (ngày viết test) cho kết quả luôn như nhau
    import app.di_tuyen as _DT
    from datetime import datetime as _dt, timezone as _tz
    _DT.bay_gio = lambda: _dt(2026, 12, 6, 3, 0, tzinfo=_tz.utc)
    r = nv1.post(f"/api/di-tuyen/{lid}/huy")
    kiem(r.status_code == 200 and r.json()["so_huy"] == 14, "huỷ: 14 việc chưa tới + chưa làm chuyển Huỷ (giữ việc đã qua, việc đang làm)")
    x = nv1.get(f"/api/di-tuyen/{lid}").json()
    kiem(x["huy_luc"] and x["so_huy"] == 14 and not x["huy_duoc"], "lịch ghi đã huỷ, không huỷ lần 2")
    kiem(nv1.post(f"/api/di-tuyen/{lid}/huy").status_code == 403, "huỷ lần 2 -> 403")

    print("Giới hạn số việc")
    many = [nv1.post("/api/khach", json={"ten": f"Tiệm {i}", "sdt": f"09190{i:05d}"}).json()["id"] for i in range(60)]
    r = nv1.post("/api/di-tuyen", json=dict(goc, khach=many, thu=[0, 1, 2, 3, 4, 5, 6], tu="2026-01-01", den="2026-12-31", chay_thu=True))
    kiem(r.status_code == 400 and "3000" in r.json()["detail"], "quá 3.000 việc / lần -> báo rút ngắn")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
