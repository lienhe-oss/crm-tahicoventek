"""Test Lượt 2B (06/12/2026): chi tiết công việc — trạng thái + sao, hoàn thành -> liên hệ cuối của khách, trao đổi, nhật ký,
việc con, việc liên quan, tệp đính kèm.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2b.py
"""
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2b_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, KhachHang, NhomQuyen, TepCV, ThanhVien, TraoDoi, bay_gio  # noqa: E402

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
                                 ("kho", "Kho", "KHO - VẬN"), ("cx", "Chỉ xem", "BAN GIÁM ĐỐC")):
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


def tt(c, cid, trang_thai, **kw):
    return c.post(f"/api/cong-viec/{cid}/trang-thai", json={"trang_thai": trang_thai, **kw})


def main():
    ids = chuan_bi()
    qt, tp, nv1, nv2, kho, cx = vao("qt"), vao("tp"), vao("nv1"), vao("nv2"), vao("kho"), vao("cx")

    print("Trạng thái: giao cho người khác")
    k1 = nv1.post("/api/khach", json={"ten": "Tiệm A", "sdt": "0918000001"}).json()["id"]
    with db.phien() as s:  # khách lâu không chăm sóc
        k = s.get(KhachHang, k1)
        k.lien_he_cuoi = bay_gio() - timedelta(days=30)
        lh_truoc, tt_truoc = k.lien_he_cuoi.replace(tzinfo=None), k.so_tuong_tac or 0
    cv = nv1.post("/api/cong-viec", json={"ten": "Giao mẫu CLEANX cho tiệm A", "khach": [k1], "nguoi_lam_id": ids["kho"]}).json()
    d = kho.get(f"/api/cong-viec/{cv['id']}").json()
    kiem(d["nut_trang_thai"] == ["dang_lam", "cho_xac_nhan"], "người làm: Bắt đầu / Báo xong")
    d = nv1.get(f"/api/cong-viec/{cv['id']}").json()
    kiem(set(d["nut_trang_thai"]) == {"dang_lam", "xong", "huy"} and d["quan_ly"], "người giao: Bắt đầu / Hoàn thành / Huỷ")
    kiem(qt.get(f"/api/cong-viec/{cv['id']}").json()["quan_ly"], "Admin (Xem tất cả) quản lý mọi việc")
    kiem(tt(kho, cv["id"], "xong").status_code == 403, "người làm không tự xác nhận hoàn thành")
    kiem(tt(kho, cv["id"], "huy", ly_do="x").status_code == 403, "người làm không huỷ được")
    kiem(tt(kho, cv["id"], "dang_lam").json()["trang_thai"] == "dang_lam", "người làm bắt đầu -> Đang thực hiện")
    kiem(tt(kho, cv["id"], "cho_xac_nhan").json()["trang_thai"] == "cho_xac_nhan", "người làm báo xong -> Chờ xác nhận")
    kiem(tt(nv1, cv["id"], "dang_lam").status_code == 400, "trả lại không ghi lý do -> 400")
    r = tt(nv1, cv["id"], "dang_lam", ly_do="Thiếu ảnh giao hàng")
    kiem(r.status_code == 200 and r.json()["trang_thai"] == "dang_lam", "người giao trả lại (có lý do)")
    tt(kho, cv["id"], "cho_xac_nhan")
    kiem(tt(nv1, cv["id"], "xong").status_code == 400, "xác nhận việc người khác làm: phải chấm sao")
    kiem(tt(nv1, cv["id"], "xong", sao=6).status_code == 400, "sao ngoài 1–5 -> 400")
    with db.phien() as s:
        kiem(s.get(KhachHang, k1).lien_he_cuoi.replace(tzinfo=None) == lh_truoc, "chưa hoàn thành: liên hệ cuối của khách chưa đổi")
    r = tt(nv1, cv["id"], "xong", sao=4)
    kiem(r.status_code == 200 and r.json()["trang_thai"] == "xong" and r.json()["sao"] == 4 and r.json()["xong_luc"], "người giao xác nhận + 4 sao")
    with db.phien() as s:
        k = s.get(KhachHang, k1)
        kiem((bay_gio().replace(tzinfo=None) - k.lien_he_cuoi.replace(tzinfo=None)).total_seconds() < 60,
             "hoàn thành việc gắn khách -> cập nhật Liên hệ lần cuối")
        kiem(k.so_tuong_tac == tt_truoc + 1, "tổng tương tác của khách + 1")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1, TraoDoi.noi_dung.like("Hoàn thành công việc%"))) is not None,
             "trang khách ghi 'Hoàn thành công việc …'")
    kiem(nv1.get(f"/api/cong-viec/{cv['id']}").json()["nut_trang_thai"] == ["dang_lam"], "việc đã xong: chỉ còn Mở lại")
    kiem(tt(nv1, cv["id"], "dang_lam").status_code == 400, "mở lại phải ghi lý do")
    r = tt(nv1, cv["id"], "dang_lam", ly_do="Khách báo thiếu 1 thùng")
    kiem(r.json()["trang_thai"] == "dang_lam" and r.json()["sao"] is None and r.json()["xong_luc"] is None, "mở lại: xoá sao + lúc xong")
    kiem(tt(nv2, cv["id"], "huy", ly_do="x").status_code == 404, "người ngoài không thấy việc")
    kiem(tt(tp, cv["id"], "huy", ly_do="x").status_code == 404, "trưởng nhóm KD không thấy việc người phòng Kho làm")
    kiem(tt(nv1, cv["id"], "huy").status_code == 400, "huỷ phải ghi lý do")
    kiem(tt(nv1, cv["id"], "huy", ly_do="Khách đổi ý").json()["trang_thai"] == "huy", "người giao huỷ việc")
    kiem(tt(nv1, cv["id"], "moi").json()["trang_thai"] == "moi", "khôi phục việc đã huỷ -> Mới giao")
    kiem(tt(nv1, cv["id"], "bay").status_code == 400, "trạng thái lạ -> 400")

    print("Trạng thái: tự giao cho mình")
    cv2 = nv2.post("/api/cong-viec", json={"ten": "Tự gọi lại khách cũ"}).json()
    kiem(set(nv2.get(f"/api/cong-viec/{cv2['id']}").json()["nut_trang_thai"]) == {"dang_lam", "xong", "huy"}, "tự giao: có nút Hoàn thành luôn")
    r = tt(nv2, cv2["id"], "xong", sao=5)
    kiem(r.json()["trang_thai"] == "xong" and r.json()["sao"] is None, "tự hoàn thành việc của mình: không chấm sao cho mình")
    kiem(tt(cx, cv2["id"], "dang_lam", ly_do="x").status_code == 403, "nhóm Chỉ xem không đổi trạng thái")
    kiem(cx.get(f"/api/cong-viec/{cv2['id']}").json()["nut_trang_thai"] == [], "nhóm Chỉ xem: không có nút trạng thái")

    print("Chậm tiến độ")
    cv3 = nv1.post("/api/cong-viec", json={"ten": "Việc quá hạn", "bat_dau": "2026-01-01T08:00", "ket_thuc": "2026-01-01T09:00"}).json()
    kiem(cv3["cham"] is True, "quá giờ kết thúc mà chưa xong -> Chậm tiến độ")
    kiem(tt(nv1, cv3["id"], "xong").json()["cham"] is False, "đã xong thì hết Chậm tiến độ")

    print("Trao đổi + nhật ký")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/trao-doi", json={"noi_dung": "Đã soạn hàng, chờ xe", "nhac": [ids["nv1"]]}).status_code == 200,
         "người làm trao đổi + @nhắc")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/trao-doi", json={"noi_dung": "  "}).status_code == 400, "trao đổi trống -> 400")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/trao-doi", json={"noi_dung": "x", "nhac": [99999]}).status_code == 400, "nhắc người ngoài công ty -> 400")
    td = nv1.get(f"/api/cong-viec/{cv['id']}/trao-doi").json()
    kiem(td[0]["noi_dung"] == "Đã soạn hàng, chờ xe" and td[0]["nhac"][0]["ten"] == "NV1", "đọc trao đổi (mới nhất trước)")
    kiem(any(t["loai"] == "he_thong" and "Lý do: Thiếu ảnh giao hàng" in t["noi_dung"] for t in td), "đổi trạng thái ghi dòng hệ thống kèm lý do")
    kiem(nv1.get(f"/api/cong-viec/{cv['id']}").json()["so_trao_doi"] == 1, "đếm trao đổi (không tính dòng hệ thống)")
    nk = nv1.get(f"/api/cong-viec/{cv['id']}/nhat-ky").json()
    kiem(any(n["hanh_dong"] == "doi_trang_thai" and n["sau"].get("sao") == 4 for n in nk) and any(n["hanh_dong"] == "tao" for n in nk),
         "nhật ký: tạo + đổi trạng thái (sao)")
    kiem(nv2.get(f"/api/cong-viec/{cv['id']}/trao-doi").status_code == 404, "người ngoài không đọc trao đổi")

    print("Việc con")
    con = nv1.post("/api/cong-viec", json={"ten": "Việc con 1", "cha_id": cv["id"], "nguoi_lam_id": ids["nv2"]}).json()
    kiem(con["cha_id"] == cv["id"], "tạo việc con")
    d = nv1.get(f"/api/cong-viec/{cv['id']}").json()
    kiem(d["so_con"] == 1 and d["con"][0]["ten"] == "Việc con 1" and d["so_con_xong"] == 0, "việc cha thấy việc con")
    kiem(nv2.get(f"/api/cong-viec/{con['id']}").json()["cha"]["id"] is None, "người không xem được việc cha chỉ thấy mã việc cha")
    kiem(nv1.put(f"/api/cong-viec/{cv['id']}", json={"cha_id": con["id"]}).status_code == 400, "không lấy việc con làm việc cha (vòng)")
    kiem(nv1.put(f"/api/cong-viec/{cv['id']}", json={"cha_id": cv["id"]}).status_code == 400, "không lấy chính nó làm việc cha")
    kiem(nv2.post("/api/cong-viec", json={"ten": "x", "cha_id": cv3["id"]}).status_code == 400, "việc cha mình không được xem -> 400")
    kiem(nv1.get(f"/api/cong-viec?cha_id={cv['id']}").json()["tong"] == 1, "lọc danh sách theo việc cha")
    d = tp.get(f"/api/cong-viec/{con['id']}").json()
    kiem(d["quan_ly"] and "huy" in d["nut_trang_thai"], "trưởng nhóm (Sửa phòng ban) quản lý việc người phòng con làm")
    kiem(tt(tp, con["id"], "huy", ly_do="Gộp vào việc khác").json()["trang_thai"] == "huy", "trưởng nhóm huỷ việc người phòng con")
    kiem(nv1.get(f"/api/cong-viec/{cv['id']}").json()["so_con_xong"] == 1, "việc con đã huỷ tính là đã đóng")

    print("Việc liên quan")
    kiem(nv1.post(f"/api/cong-viec/{cv['id']}/lien-ket", json={"cong_viec_id": cv3["id"]}).status_code == 200, "liên kết 2 việc")
    kiem(nv1.post(f"/api/cong-viec/{cv3['id']}/lien-ket", json={"cong_viec_id": cv["id"]}).status_code == 200, "liên kết lại (ngược chiều) không lỗi")
    d = nv1.get(f"/api/cong-viec/{cv['id']}").json()
    kiem([x["id"] for x in d["lien_ket"]] == [cv3["id"]], "thấy việc liên quan ở cả 2 phía (1 dòng)")
    kiem(nv1.get(f"/api/cong-viec/{cv3['id']}").json()["lien_ket"][0]["id"] == cv["id"], "phía bên kia cũng thấy")
    dk = kho.get(f"/api/cong-viec/{cv['id']}").json()
    kiem(dk["lien_ket"] == [] and dk["lien_ket_an"] == 1, "việc liên quan không được xem: chỉ đếm")
    kiem(nv1.post(f"/api/cong-viec/{cv['id']}/lien-ket", json={"cong_viec_id": cv["id"]}).status_code == 400, "không liên kết với chính nó")
    kiem(nv1.post(f"/api/cong-viec/{cv['id']}/lien-ket", json={"cong_viec_id": cv2["id"]}).status_code == 400, "việc mình không xem được -> 400")
    kiem(nv1.post(f"/api/cong-viec/{cv['id']}/lien-ket", json={"cong_viec_id": cv3["id"], "bo": True}).status_code == 200
         and nv1.get(f"/api/cong-viec/{cv['id']}").json()["lien_ket"] == [], "bỏ liên kết")

    print("Tệp đính kèm")
    r = kho.post(f"/api/cong-viec/{cv['id']}/tep", files={"tep": ("phieu giao/../hang.pdf", b"%PDF-1.4 thu", "application/pdf")})
    kiem(r.status_code == 200 and r.json()["ten"] == "hang.pdf", "đính kèm tệp (tên tệp làm sạch, bỏ đường dẫn)")
    tid = r.json()["id"]
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/tep", files={"tep": ("virus.exe", b"MZ", "application/octet-stream")}).status_code == 400, "chặn .exe")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/tep", files={"tep": ("trang.HTML", b"<script>", "text/html")}).status_code == 400, "chặn .html")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/tep", files={"tep": ("to.zip", b"x" * (10 * 1024 * 1024 + 1), "application/zip")}).status_code == 400,
         "tệp > 10 MB -> 400")
    kiem(kho.post(f"/api/cong-viec/{cv['id']}/tep", files={"tep": ("rong.txt", b"", "text/plain")}).status_code == 400, "tệp rỗng -> 400")
    r = nv1.get(f"/api/cong-viec/{cv['id']}/tep/{tid}")
    kiem(r.status_code == 200 and r.content == b"%PDF-1.4 thu" and "attachment" in r.headers.get("content-disposition", "")
         and r.headers.get("content-type") == "application/octet-stream", "tải tệp: luôn tải về (không mở trong trình duyệt)")
    kiem(nv2.get(f"/api/cong-viec/{cv['id']}/tep/{tid}").status_code == 404, "người ngoài không tải được tệp")
    kiem(nv1.get(f"/api/cong-viec/{cv3['id']}/tep/{tid}").status_code == 404, "tệp không thuộc việc đó -> 404")
    kiem(cx.post(f"/api/cong-viec/{cv2['id']}/tep", files={"tep": ("a.txt", b"a", "text/plain")}).status_code == 403, "Chỉ xem không đính kèm")
    kiem(nv1.get(f"/api/cong-viec/{cv['id']}").json()["tep"][0]["ten"] == "hang.pdf", "trang việc liệt kê tệp")
    kiem(nv1.delete(f"/api/cong-viec/{cv['id']}/tep/{tid}").status_code == 200 and nv1.get(f"/api/cong-viec/{cv['id']}").json()["tep"] == [],
         "xoá tệp")
    with db.phien() as s:
        t = s.get(TepCV, tid)
        kiem(t.xoa_luc is not None and Path(TMP, t.duong_dan).is_file(), "xoá mềm: tệp còn trên ổ")
        kiem(Path(TMP, t.duong_dan).resolve().is_relative_to(Path(TMP).resolve()), "tệp lưu trong thư mục dữ liệu")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
