"""Test Lượt 3B (07/12/2026): cơ hội trong chiến dịch — thêm (chống trùng, quyền giao), xem theo quyền (Tôi / Chưa có / xem toàn bộ),
Kanban (cột theo bước + Thành công / Thất bại, tổng tiền, đếm), đổi bước, kết quả thật (lý do bắt buộc), mở lại, ẩn thông tin,
trao đổi (cập nhật liên hệ cuối khách), xoá, danh sách + lọc.

Chạy: .venv\\Scripts\\python tests\\test_co_hoi_luot3b.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l3b_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, NhatKy, NhomQuyen, ThanhVien, TraoDoi  # noqa: E402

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
                                 ("nv3", "Nhân viên kinh doanh", "Team CSKH"), ("mk", "Marketing", "P. MARKETING"), ("kt", "Kế toán", "P. KẾ TOÁN")):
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
    sa, tp, nv1, nv2, nv3, mk, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "nv3", "mk", "kt"))
    ch_cfg = sa.get("/api/cau-hinh").json()
    ld = [x["id"] for x in ch_cfg["ly_do_that_bai"]]

    k1 = sa.post("/api/khach", json={"ten": "Tiệm rửa xe Hoà", "sdt": "0901000001", "email": "hoa@vidu.vn", "phu_trach_id": ids["nv1"]}).json()
    k2 = sa.post("/api/khach", json={"ten": "Garage Minh", "sdt": "0901000002", "phu_trach_id": ids["nv2"]}).json()
    k3 = sa.post("/api/khach", json={"ten": "Car care Lộc", "sdt": "0901000003", "phu_trach_id": ids["tp"]}).json()
    kcho = sa.post("/api/khach", json={"ten": "Khách nhắn Fanpage", "kenh": [{"kenh": "facebook", "ma": "fb1"}]}).json()

    cd = tp.post("/api/chien-dich", json={"ten": "Lead Fanpage", "cho_trung": False, "ly_do_ids": ld[:2],
                                          "nguoi": [{"nguoi_dung_id": ids["nv1"]}, {"nguoi_dung_id": ids["nv2"]}]}).json()
    b = [x["id"] for x in cd["buoc"]]

    print("Thêm cơ hội")
    r = nv1.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "phu_trach_id": ids["nv1"], "doanh_thu": "15.000.000"})
    kiem(r.status_code == 200, "nhân viên (tham gia) thêm cơ hội cho khách mình")
    c1 = r.json()
    kiem(c1["ten"] == "Tiệm rửa xe Hoà - 0901000001" and c1["buoc_id"] == b[0] and c1["xac_suat"] == 20 and c1["sdt"] == "0901000001"
         and c1["email"] == "hoa@vidu.vn" and c1["doanh_thu"] == 15000000 and c1["ket_qua"] == "mo" and c1["nguon"] == "du_lieu_khach",
         "mặc định: tên = khách - SĐT, bước đầu, xác suất bước, SĐT / email lấy từ khách, doanh thu đọc được dạng 15.000.000")
    r = nv1.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"]})
    kiem(r.status_code == 409 and "NV1" in r.json()["detail"], "chiến dịch không cho trùng: khách đã có cơ hội mở -> 409 + báo ai phụ trách")
    kiem(nv1.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "phu_trach_id": ids["nv2"]}).status_code in (403, 409),
         "nhân viên không giao cho người khác")
    kiem(nv1.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k2["id"]}).status_code == 404, "khách mình không xem được -> 404")
    kiem(nv3.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"]}).status_code == 400, "người không tham gia chiến dịch -> 400")
    cd_mk = mk.post("/api/chien-dich", json={"ten": "Chiến dịch của Marketing"}).json()
    kiem(mk.post("/api/co-hoi", json={"chien_dich_id": cd_mk["id"], "khach_id": k1["id"]}).status_code == 403,
         "Marketing quản lý chiến dịch nhưng không có quyền khách -> 403")
    kiem(tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k2["id"], "phu_trach_id": ids["sa"]}).status_code == 400,
         "giao cho người không tham gia -> 400")
    c2 = tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k2["id"], "phu_trach_id": ids["nv2"], "doanh_thu": 5000000}).json()
    c3 = tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k3["id"], "ten": "Car care Lộc cần máy bọt", "buoc_id": b[1]}).json()
    kiem(c2["phu_trach_id"] == ids["nv2"] and c3["phu_trach_id"] is None and c3["xac_suat"] == 40, "quản lý giao người tham gia; để trống = Chưa có; bước 2 -> 40%")
    kiem(sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": kcho["id"]}).status_code == 400, "khách Hộp chờ -> 400")
    kiem(tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "buoc_id": 999}).status_code in (400, 409), "bước lạ -> lỗi")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1["id"], TraoDoi.noi_dung.like("Thêm vào chiến dịch%"))) is not None,
             "trang khách có dòng hệ thống 'Thêm vào chiến dịch'")

    print("Xem theo quyền")
    ids_ds = lambda c, **k: [x["id"] for x in c.get("/api/co-hoi", params=dict(k, so_dong=200)).json()["co_hoi"]]  # noqa: E731
    kiem(set(ids_ds(nv1)) == {c1["id"], c3["id"]}, "nv1 thấy cơ hội mình + cơ hội Chưa có, không thấy của nv2")
    kiem(nv1.get(f"/api/co-hoi/{c2['id']}").status_code == 404, "nv1 mở cơ hội nv2 -> 404")
    kiem(set(ids_ds(kt)) == {c1["id"], c2["id"], c3["id"]} and set(ids_ds(tp)) == {c1["id"], c2["id"], c3["id"]}, "Kế toán (Xem tất cả) + quản lý chiến dịch thấy hết")
    kiem(ids_ds(nv3) == [], "người ngoài chiến dịch không thấy gì")
    tp.put(f"/api/chien-dich/{cd['id']}", json={"xem_toan_bo": True})
    kiem(c2["id"] in ids_ds(nv1), "bật 'xem toàn bộ' -> nv1 thấy cơ hội của nv2")

    print("Kanban")
    kb = nv1.get(f"/api/chien-dich/{cd['id']}/kanban", params={"che_do": "tat_ca"}).json()
    kiem([c["ten"] for c in kb["cot"]] == ["Thông tin khách hàng", "Tiếp cận khách hàng", "Gặp mặt và chăm sóc", "Chốt sales - Bán hàng", "Thành công", "Thất bại"],
         "6 cột: 4 bước + Thành công + Thất bại")
    kiem(kb["cot"][0]["so"] == 2 and kb["cot"][0]["tien"] == 20000000 and kb["cot"][1]["so"] == 1, "cột bước 1: 2 cơ hội, tổng 20.000.000")
    kiem(kb["dem"] == {"toi": 1, "chua_co": 1, "tat_ca": 3}, f"đếm Tôi / Chưa có / Tất cả ({kb['dem']})")
    kb = nv1.get(f"/api/chien-dich/{cd['id']}/kanban", params={"che_do": "toi"}).json()
    kiem(sum(c["so"] for c in kb["cot"]) == 1 and kb["cot"][0]["the"][0]["khach"]["ten"] == "Tiệm rửa xe Hoà", "chế độ Tôi: chỉ thẻ của mình, thẻ có tên khách")
    kiem(len(nv1.get(f"/api/chien-dich/{cd['id']}/kanban", params={"che_do": "tat_ca", "q": "garage"}).json()["cot"][0]["the"]) == 1, "tìm theo tên khách")

    print("Đổi bước + sửa")
    r = nv1.put(f"/api/co-hoi/{c1['id']}", json={"buoc_id": b[2]})
    kiem(r.status_code == 200 and r.json()["buoc_id"] == b[2] and r.json()["xac_suat"] == 60, "kéo sang bước 3 -> xác suất 60%")
    kiem(nv1.put(f"/api/co-hoi/{c2['id']}", json={"buoc_id": b[2]}).status_code == 403, "nv1 thấy (xem toàn bộ) nhưng không sửa cơ hội nv2 -> 403")
    kiem(tp.put(f"/api/co-hoi/{c2['id']}", json={"buoc_id": b[1], "xac_suat": 35}).json()["xac_suat"] == 35, "gửi kèm xác suất thì giữ số gửi")
    kiem(nv1.put(f"/api/co-hoi/{c1['id']}", json={"ten": " "}).status_code == 400, "tên trống -> 400")
    kiem(nv1.put(f"/api/co-hoi/{c1['id']}", json={"xac_suat": 101}).status_code == 400 and nv1.put(f"/api/co-hoi/{c1['id']}", json={"doanh_thu": -5}).status_code == 400,
         "xác suất > 100 / doanh thu âm -> 400")
    kiem(nv1.put(f"/api/co-hoi/{c1['id']}", json={"sdt": "12ab"}).status_code == 400, "SĐT sai -> 400")
    td = nv1.get(f"/api/co-hoi/{c1['id']}/trao-doi").json()
    kiem(any(t["noi_dung"] == "Chuyển bước: Thông tin khách hàng → Gặp mặt và chăm sóc" for t in td), "trao đổi hệ thống ghi chuyển bước")

    print("Kết quả")
    kiem(nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "that_bai"}).status_code == 400, "thất bại thiếu lý do -> 400")
    kiem(nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": ld[5]}).status_code == 400, "lý do không dùng trong chiến dịch -> 400")
    with db.phien() as s:
        s.get(KhachHang, k1["id"]).lien_he_cuoi = None
    r = nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "that_bai", "ly_do_id": ld[1], "ly_do_ghi": "Khách mua bên khác rẻ hơn"})
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "that_bai" and r.json()["xac_suat"] == 0 and r.json()["ket_thuc_luc"], "thất bại có lý do -> xác suất 0")
    with db.phien() as s:
        kiem(s.get(KhachHang, k1["id"]).lien_he_cuoi is not None, "đóng cơ hội -> cập nhật liên hệ cuối của khách")
    kiem(nv1.put(f"/api/co-hoi/{c1['id']}", json={"buoc_id": b[0]}).status_code == 400, "cơ hội đã kết thúc không đổi bước (phải Mở lại)")
    c1b = tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "phu_trach_id": ids["nv1"]}).json()
    kiem(nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "mo"}).status_code == 409, "mở lại khi khách đã có cơ hội mở khác (không cho trùng) -> 409")
    tp.delete(f"/api/co-hoi/{c1b['id']}")
    r = nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "mo"})
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "mo" and r.json()["buoc_id"] == b[2] and r.json()["xac_suat"] == 60 and r.json()["ly_do_id"] is None,
         "mở lại: về bước cũ, xác suất theo bước, xoá lý do")
    r = nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "thanh_cong"})
    kiem(r.json()["ket_qua"] == "thanh_cong" and r.json()["so_tien"] == 15000000 and r.json()["xac_suat"] == 100 and r.json()["so_ngay"] == 0,
         "thành công: số tiền mặc định = doanh thu dự kiến, xác suất 100, số ngày")
    kiem(nv1.post(f"/api/co-hoi/{c1['id']}/ket-qua", json={"ket_qua": "thanh_cong"}).status_code == 400, "thành công 2 lần -> 400")
    tp.post(f"/api/co-hoi/{c2['id']}/ket-qua", json={"ket_qua": "thanh_cong", "so_tien": 7200000})
    kb = tp.get(f"/api/chien-dich/{cd['id']}/kanban").json()
    tc = [c for c in kb["cot"] if c["khoa"] == "thanh_cong"][0]
    kiem(tc["so"] == 2 and tc["tien"] == 22200000, "cột Thành công: 2 cơ hội, tổng số tiền thật 22.200.000")
    kiem([x["id"] for x in kb["ly_do"]] == ld[:2], "kanban trả lý do dùng của chiến dịch")
    with db.phien() as s:
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1["id"], TraoDoi.noi_dung.like("%Thành công%"))) is not None, "trang khách ghi cơ hội thành công")

    print("Ẩn thông tin")
    tp.put(f"/api/chien-dich/{cd['id']}", json={"an_thong_tin": True})
    x = nv2.get(f"/api/co-hoi/{c1['id']}").json()
    kiem(x["an"] and x["sdt"] == "090****001" and x["email"].startswith("ho***@") and x["lien_he"] == [], "người không phụ trách: SĐT / email bị che")
    kiem(tp.get(f"/api/co-hoi/{c1['id']}").json()["sdt"] == "0901000001" and nv1.get(f"/api/co-hoi/{c1['id']}").json()["sdt"] == "0901000001",
         "quản lý / người phụ trách thấy đủ")

    print("Trao đổi + nhật ký + xoá")
    with db.phien() as s:
        s.get(KhachHang, k3["id"]).lien_he_cuoi = None
    kiem(nv1.post(f"/api/co-hoi/{c3['id']}/trao-doi", json={"noi_dung": "Gọi lần 1, hẹn gửi báo giá"}).status_code == 200, "ghi trao đổi trong cơ hội")
    with db.phien() as s:
        kiem(s.get(KhachHang, k3["id"]).lien_he_cuoi is not None, "trao đổi cơ hội -> cập nhật liên hệ cuối khách")
    kiem(nv1.post(f"/api/co-hoi/{c3['id']}/trao-doi", json={"noi_dung": " "}).status_code == 400, "trao đổi trống -> 400")
    kiem(len(nv1.get(f"/api/co-hoi/{c1['id']}/nhat-ky").json()) >= 4, "nhật ký cơ hội (tạo, sửa, kết quả…)")
    kiem(nv1.delete(f"/api/co-hoi/{c3['id']}").status_code == 403, "nhân viên (không có ô Xoá) không xoá")
    kiem(tp.delete(f"/api/co-hoi/{c3['id']}").status_code == 200 and c3["id"] not in ids_ds(tp), "quản lý xoá cơ hội")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "co_hoi", NhatKy.hanh_dong == "xoa")) is not None, "nhật ký xoá")

    print("Danh sách + lọc")
    kiem(set(ids_ds(sa, ket_qua="thanh_cong")) == {c1["id"], c2["id"]}, "lọc kết quả Thành công")
    kiem(ids_ds(sa, phu_trach_id=ids["nv2"]) == [c2["id"]], "lọc người phụ trách")
    kiem(ids_ds(sa, q="hoà") == [c1["id"]] or ids_ds(sa, q="Hoà") == [c1["id"]], "tìm theo tên khách")
    tp.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k1["id"], "phu_trach_id": ids["nv1"]})
    kiem(len(ids_ds(sa, trung="true")) == 2, "lọc 'cơ hội trùng' = khách có từ 2 cơ hội")
    d = sa.get("/api/co-hoi", params={"so_dong": 1, "trang": 2}).json()
    kiem(d["tong"] == 3 and len(d["co_hoi"]) == 1 and d["co_hoi"][0]["chien_dich"]["ma"] == cd["ma"], "phân trang + kèm tên chiến dịch")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
