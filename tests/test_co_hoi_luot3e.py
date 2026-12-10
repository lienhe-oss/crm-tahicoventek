"""Test Lượt 3E (07/12/2026): thao tác hàng loạt trên cơ hội (chuyển người phụ trách, đổi bước, sao chép, xoá, thêm công việc),
sao chép chiến dịch (kèm / không kèm cơ hội), thành công / thất bại -> tự tạo cơ hội ở chiến dịch đích (bỏ qua khi trùng, ghi lý do),
tab Khách hàng của chiến dịch.

Chạy: .venv\\Scripts\\python tests\\test_co_hoi_luot3e.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3e_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CoHoi, CongViec, CongViecKhach, NhomQuyen, ThanhVien, TraoDoiCoHoi  # noqa: E402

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
    kh = [sa.post("/api/khach", json={"ten": f"Khách {i}", "sdt": f"090400000{i}", "phu_trach_id": ids["nv1"]}).json() for i in range(6)]
    nv = lambda *t: [{"nguoi_dung_id": ids[x]} for x in t]  # noqa: E731
    nuoi = tp.post("/api/chien-dich", json={"ten": "Nuôi dưỡng", "cho_trung": False, "tham_gia_kieu": "nhan_vien", "cach_chia": "luot", "nguoi": nv("nv2")}).json()
    cham = tp.post("/api/chien-dich", json={"ten": "Chăm sóc sau bán", "cho_trung": False, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1")}).json()
    cd = tp.post("/api/chien-dich", json={"ten": "Lead", "cho_trung": False, "tham_gia_kieu": "nhan_vien", "nguoi": nv("nv1", "nv2"),
                                          "thanh_cong_cd_id": cham["id"], "that_bai_cd_id": nuoi["id"]}).json()
    b = [x["id"] for x in cd["buoc"]]
    ch = [tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k["id"], "phu_trach_id": ids["nv1"], "doanh_thu": 1000000}).json() for k in kh[:5]]

    print("Hàng loạt: chuyển người phụ trách / đổi bước")
    hl = lambda c, viec, idl, gt=None: c.post("/api/co-hoi/hang-loat-viec", json={"ids": idl, "hanh_dong": viec, "gia_tri": gt or {}})  # noqa: E731
    r = hl(tp, "phu_trach", [ch[0]["id"], ch[1]["id"]], {"phu_trach_id": ids["nv2"]})
    kiem(r.status_code == 200 and r.json()["thanh_cong"] == 2, "quản lý chuyển 2 cơ hội sang nv2")
    r = hl(nv1, "phu_trach", [ch[2]["id"]], {"phu_trach_id": ids["nv2"]})
    kiem(r.json()["thanh_cong"] == 0 and r.json()["loi"], "nhân viên không giao cơ hội cho người khác (báo lỗi từng cơ hội)")
    r = hl(tp, "phu_trach", [ch[2]["id"]], {"phu_trach_id": ids["sa"]})
    kiem(r.json()["thanh_cong"] == 0 and "tham gia" in r.json()["loi"][0]["loi"], "giao cho người không tham gia -> lỗi")
    r = hl(tp, "buoc", [ch[0]["id"], ch[1]["id"], ch[2]["id"]], {"chien_dich_id": cd["id"], "buoc_id": b[2]})
    with db.phien() as s:
        kiem(r.json()["thanh_cong"] == 3 and all(s.get(CoHoi, x["id"]).buoc_id == b[2] and s.get(CoHoi, x["id"]).xac_suat == 60 for x in ch[:3]),
             "đổi bước 3 cơ hội, xác suất theo bước")
    kiem(hl(tp, "buoc", [ch[0]["id"]], {"chien_dich_id": nuoi["id"], "buoc_id": b[1]}).json()["thanh_cong"] == 0, "đổi bước sai chiến dịch -> lỗi")
    kiem(hl(tp, "khong_co", [ch[0]["id"]]).status_code == 400 and hl(tp, "xoa", []).status_code == 400, "thao tác lạ / không chọn -> 400")

    print("Hàng loạt: thêm công việc / sao chép / xoá")
    r = hl(tp, "cong_viec", [ch[0]["id"], ch[3]["id"]], {"ten": "Gọi lại khách", "ket_thuc": (__import__("datetime").datetime.now() + __import__("datetime").timedelta(days=2)).strftime("%Y-%m-%dT09:00")})  # 10/12/2026: hạn luôn ở tương lai (trước đây cố định 10/12 -> hết hạn là test hỏng)
    kiem(r.status_code == 200 and r.json()["thanh_cong"] == 2, "thêm công việc cho 2 cơ hội")
    with db.phien() as s:
        viec = list(s.scalars(select(CongViec).where(CongViec.ten.like("Gọi lại khách%"))))
        kiem(len(viec) == 2 and {v.nguoi_lam_id for v in viec} == {ids["nv1"], ids["nv2"]}, "mỗi cơ hội 1 việc, người làm = người phụ trách cơ hội")
        kiem(all(s.scalar(select(CongViecKhach.khach_id).where(CongViecKhach.cong_viec_id == v.id)) for v in viec), "việc gắn khách")
    kiem(hl(tp, "cong_viec", [ch[0]["id"]], {"ten": " "}).status_code == 400, "thiếu tên việc -> 400")
    r = hl(tp, "sao_chep", [ch[3]["id"], ch[4]["id"]], {"chien_dich_id": nuoi["id"]})
    kiem(r.json()["thanh_cong"] == 2, "sao chép 2 cơ hội sang chiến dịch Nuôi dưỡng")
    with db.phien() as s:
        moi = list(s.scalars(select(CoHoi).where(CoHoi.chien_dich_id == nuoi["id"])))
        kiem(len(moi) == 2 and all(x.nguon == "chien_dich" and x.phu_trach_id == ids["nv2"] and "Lead" in x.chi_tiet_nguon for x in moi),
             "cơ hội chép: nguồn 'chuyển từ chiến dịch', tự chia theo chiến dịch đích")
    kiem(hl(tp, "sao_chep", [ch[3]["id"]], {"chien_dich_id": nuoi["id"]}).json()["thanh_cong"] == 0, "chép lần 2: đích không cho trùng -> bỏ qua")
    kiem(hl(tp, "sao_chep", [ch[3]["id"]], {"chien_dich_id": 99999}).status_code == 400, "chiến dịch đích lạ -> 400")
    kiem(hl(nv1, "xoa", [ch[4]["id"]]).json()["thanh_cong"] == 0, "nhân viên (không ô Xoá) không xoá được")
    kiem(hl(tp, "xoa", [ch[4]["id"]]).json()["thanh_cong"] == 1, "quản lý xoá được")

    print("Thành công / thất bại -> chiến dịch đích")
    tp.post(f"/api/co-hoi/{ch[0]['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
    with db.phien() as s:
        x = s.scalar(select(CoHoi).where(CoHoi.chien_dich_id == cham["id"], CoHoi.khach_id == kh[0]["id"]))
        kiem(x is not None and x.nguon == "chien_dich" and x.ket_qua == "mo" and x.doanh_thu == 1000000, "thành công -> tạo cơ hội ở 'Chăm sóc sau bán'")
        kiem(s.scalar(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == ch[0]["id"], TraoDoiCoHoi.noi_dung.like("Đã tạo cơ hội ở%"))) is not None,
             "cơ hội gốc ghi 'Đã tạo cơ hội ở …'")
    ld = sa.get("/api/cau-hinh").json()["ly_do_that_bai"][0]["id"]
    r = tp.post(f"/api/co-hoi/{ch[3]['id']}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": ld})
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "that_bai", "thất bại vẫn ghi được dù chiến dịch đích chặn trùng")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == ch[3]["id"], TraoDoiCoHoi.noi_dung.like("Không tạo cơ hội ở%"))) is not None,
             "bị chặn trùng -> ghi lý do 'Không tạo cơ hội ở …'")
    tp.post(f"/api/co-hoi/{ch[1]['id']}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": ld})
    with db.phien() as s:
        x = s.scalar(select(CoHoi).where(CoHoi.chien_dich_id == nuoi["id"], CoHoi.khach_id == kh[1]["id"]))
        kiem(x is not None and x.phu_trach_id == ids["nv2"], "thất bại -> tạo cơ hội ở 'Nuôi dưỡng', tự chia theo chiến dịch đó")

    print("Sao chép chiến dịch")
    r = tp.post(f"/api/chien-dich/{cd['id']}/sao-chep", json={"ten": "Lead tháng 1", "lay_co_hoi": True})
    c2 = r.json()
    kiem(r.status_code == 200 and c2["ten"] == "Lead tháng 1" and [x["ten"] for x in c2["buoc"]] == [x["ten"] for x in cd["buoc"]]
         and c2["thanh_cong_cd_id"] == cham["id"] and c2["ma"] != cd["ma"], "chép cài đặt + các bước, mã mới")
    kiem(c2["so_co_hoi_chep"] == 1, f"chỉ chép cơ hội đang mở (còn 1: ch[2]) ({c2['so_co_hoi_chep']})")
    with db.phien() as s:
        x = s.scalar(select(CoHoi).where(CoHoi.chien_dich_id == c2["id"]))
        kiem(x.khach_id == kh[2]["id"] and x.phu_trach_id == ids["nv1"] and x.buoc_id == c2["buoc"][2]["id"], "cơ hội chép giữ khách, người phụ trách, đúng bước")
    r = tp.post(f"/api/chien-dich/{cd['id']}/sao-chep", json={})
    kiem(r.status_code == 200 and r.json()["ten"] == "Lead (bản sao)" and r.json()["so_co_hoi_chep"] == 0, "không tích Lấy cơ hội -> chỉ chép cài đặt")
    kiem(nv1.post(f"/api/chien-dich/{cd['id']}/sao-chep", json={}).status_code == 403, "nhân viên (không ô Thêm chiến dịch) -> 403")

    print("Tab Khách hàng của chiến dịch")
    d = tp.get(f"/api/chien-dich/{cd['id']}/khach").json()
    kiem(d["tong"] == 4, f"4 khách (1 cơ hội đã xoá không tính) ({d['tong']})")
    k0 = [x for x in d["khach"] if x["khach"]["id"] == kh[0]["id"]][0]
    kiem(k0["so_co_hoi"] == 1 and k0["tien"] == 1000000 and k0["moi_nhat"]["ket_qua"] == "thanh_cong", "số cơ hội, tiền thành công, trạng thái mới nhất")
    kiem(nv1.get(f"/api/chien-dich/{cd['id']}/khach").json()["tong"] == 2, "nhân viên chỉ thấy khách của cơ hội mình được xem (2 của nv1)")
    kiem(tp.get(f"/api/chien-dich/{cd['id']}/khach", params={"q": "Khách 3"}).json()["tong"] == 1, "tìm theo tên khách")

    print("\nXONG — tất cả qua" if not LOI else f"\nCÓ {len(LOI)} LỖI: {LOI}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
