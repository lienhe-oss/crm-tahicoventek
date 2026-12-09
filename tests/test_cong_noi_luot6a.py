"""Test Lượt 6A (09/12/2026): cổng nối sẵn — tổng đài OmiCall + tin nhắn Chatwoot (Duy: "cứ cài vào đến lúc cần nối thì nó dễ").
CRM CHỈ NHẬN (không gọi sang tổng đài / Chatwoot). Ở đây "phần mềm ngoài" là TestClient gửi vào chính CRM.
- Mặc định TẮT; chỉ Nhóm Admin cài; bật phải có mã; mã chỉ hiện 1 lần, tạo mã mới thì mã cũ hết dùng; sai mã / tắt -> 404.
- Địa chỉ nhận không cần đăng nhập / tiêu đề X-CRM; dữ liệu lạ không làm sập (ghi nhật ký cổng, trả 200).
- Tổng đài: khớp SĐT khách / người liên hệ -> trao đổi Cuộc gọi (nghe / nhỡ, thời lượng, ghi âm, máy lẻ -> người) -> báo cáo Telesales;
  sự kiện chưa kết thúc bỏ qua; cùng mã cuộc gọi không ghi 2 lần; số chưa có khách chỉ ghi nhật ký; gọi vào nhỡ -> chuông phụ trách.
- Chatwoot: tin khách -> khách theo mã Chatwoot / SĐT; chưa có -> Hộp chờ (tắt được); 1 trao đổi / hội thoại / ngày; bỏ tin nhân viên.
- Gửi thử: chạy như thật nhưng không ghi gì. Nhật ký cổng giữ GIU_DONG dòng. Lỗi xử lý -> 200 + "lỗi cuối".

Chạy: .venv\\Scripts\\python tests\\test_cong_noi_luot6a.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l6a_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
os.environ["CRM_TU_THEM_TU_DONG"] = "0"
os.environ["CRM_THONG_BAO_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from app import cong_noi, db, mac_dinh  # noqa: E402
from app import quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongNoi, KhachHang, MaKenh, NhanNoi, NhomQuyen, ThanhVien, ThongBao, TraoDoi  # noqa: E402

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
        for ten, nhom, phong in (("ad", Q.NHOM_ADMIN, None), ("sa", "Sales Admin", "P. KINH DOANH"),
                                 ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong)) if phong else None
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id if bp else None, chuc_vu="Nhân viên"))
            ids[ten] = n.id
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def td_cua(kid):
    with db.phien() as s:
        return s.scalars(select(TraoDoi).where(TraoDoi.khach_id == kid, TraoDoi.loai != "he_thong").order_by(TraoDoi.id)).all()


def goi(ma_cuoc, so, huong="outbound", tt="ANSWERED", giay=135, ext="101"):
    return {"event": "hangup", "call_id": ma_cuoc, "direction": huong, "disposition": tt, "billsec": giay, "extension": ext,
            ("destination_number" if huong == "outbound" else "caller_number"): so, "recording_url": "https://ghi-am.vd/1.mp3"}


def tin(lien_he, ten, noi_dung, hoi_thoai=11, loai="incoming", so=None, su_kien="message_created"):
    return {"event": su_kien, "message_type": loai, "content": noi_dung, "private": False, "account": {"id": 1},
            "inbox": {"id": 3, "name": "Fanpage VENTEK"}, "conversation": {"id": hoi_thoai},
            "sender": {"id": lien_he, "name": ten, "phone_number": so, "type": "contact"}}


def main():
    ids = chuan_bi()
    ad, sa, nv1 = vao("ad"), vao("sa"), vao("nv1")
    ngoai = TestClient(app)  # phần mềm ngoài: không đăng nhập, không có X-CRM

    print("Mặc định tắt / quyền")
    r = ad.get("/api/cong-noi").json()
    kiem([c["loai"] for c in r["cong"]] == ["omicall", "chatwoot"] and not any(c["bat"] or c["co_ma"] for c in r["cong"]), "2 cổng, mặc định TẮT, chưa có mã")
    kiem(all(c["huong_dan"] and c["mau"] for c in r["cong"]) and any(n["id"] == ids["nv1"] for n in r["nguoi"]), "có hướng dẫn + dữ liệu mẫu + danh sách người gán máy lẻ")
    kiem(sa.get("/api/cong-noi").status_code == 403 and nv1.put("/api/cong-noi/omicall", json={"bat": True}).status_code == 403
         and sa.post("/api/cong-noi/omicall/ma-moi").status_code == 403, "không phải Nhóm Admin -> 403 (xem, bật, tạo mã)")
    kiem(ad.put("/api/cong-noi/omicall", json={"bat": True}).status_code == 400, "bật khi chưa có mã -> 400")
    kiem(ad.put("/api/cong-noi/khac", json={}).status_code == 404, "cổng lạ -> 404")
    kiem(ngoai.post("/api/noi/omicall/abc", json={}).status_code == 404, "chưa bật: gửi tới -> 404")

    print("Mã + bật")
    dd_goi = ad.post("/api/cong-noi/omicall/ma-moi").json()["duong_dan"]
    kiem(dd_goi.startswith("/api/noi/omicall/") and len(dd_goi) > 40, "tạo mã -> địa chỉ nhận /api/noi/omicall/<mã>")
    kiem(ngoai.post(dd_goi, json=goi("x0", "0909000001")).status_code == 404, "có mã nhưng chưa bật -> 404")
    ad.put("/api/cong-noi/omicall", json={"bat": True, "cau_hinh": {"may_le": {"101": ids["nv1"], " ": ids["nv1"]}}})
    r = ad.get("/api/cong-noi").json()["cong"][0]
    kiem(r["bat"] and r["co_ma"] and r["cau_hinh"]["may_le"] == {"101": ids["nv1"]}, "bật + bảng máy lẻ 101 -> NV1 (bỏ dòng trống)")
    kiem(dd_goi.split("/")[-1] not in str(r) and "ma_bam" not in r, "trang cài đặt KHÔNG trả lại mã (chỉ hiện 1 lần)")
    kiem(ad.put("/api/cong-noi/omicall", json={"cau_hinh": {"may_le": {"102": 999999}}}).status_code == 400, "máy lẻ gán người ngoài công ty -> 400")
    kiem(ngoai.post(dd_goi[:-3] + "xyz", json={}).status_code == 404, "sai mã -> 404")

    print("Tổng đài: cuộc gọi")
    k1 = sa.post("/api/khach", json={"ten": "Tiệm Hoà", "sdt": "0909000001", "phu_trach_id": ids["nv1"],
                                     "lien_he": [{"ten": "Chị Hoà", "sdt": "0912000002"}]}).json()
    r = ngoai.post(dd_goi, json=goi("c1", "+84 909 000 001"))
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "ghi_khach", "gọi ra (số +84) -> khớp khách, không cần đăng nhập / X-CRM")
    t = td_cua(k1["id"])
    kiem(len(t) == 1 and t[0].loai == "cuoc_goi" and t[0].ket_qua_goi == "duoc" and t[0].nguoi_dung_id == ids["nv1"]
         and "2 phút 15 giây" in t[0].noi_dung and "ghi-am.vd" in t[0].noi_dung, "trao đổi Cuộc gọi: nghe máy, 2 phút 15 giây, ghi âm, người = NV1 (máy lẻ 101)")
    kiem(ngoai.post(dd_goi, json=goi("c1", "0909000001")).json()["ket_qua"] == "trung" and len(td_cua(k1["id"])) == 1, "cùng mã cuộc gọi gửi lại -> không ghi 2 lần")
    kiem(ngoai.post(dd_goi, json={**goi("c2", "0909000001"), "event": "ringing"}).json()["ket_qua"] == "bo_qua", "sự kiện đang đổ chuông -> bỏ qua")
    r = ngoai.post(dd_goi, json=goi("c3", "0912000002", huong="inbound", tt="NO ANSWER", giay=0, ext="999")).json()
    t = td_cua(k1["id"])
    kiem(r["ket_qua"] == "ghi_khach" and t[-1].ket_qua_goi == "nho" and t[-1].nguoi_dung_id is None and "Gọi vào" in t[-1].noi_dung,
         "gọi vào số người liên hệ, nhỡ, máy lẻ chưa gán -> ghi 'nhỡ', người = Hệ thống")
    with db.phien() as s:
        tb = s.scalars(select(ThongBao).where(ThongBao.nguoi_nhan_id == ids["nv1"], ThongBao.ma_loai == "goi_nho")).all()
    kiem(len(tb) == 1 and "Tiệm Hoà" in tb[0].tieu_de, "gọi vào nhỡ -> chuông 'Cuộc gọi nhỡ' cho người phụ trách")
    kiem(ngoai.post(dd_goi, json=goi("c4", "0977777777")).json()["ket_qua"] == "khong_khop", "số chưa có khách -> chỉ ghi nhật ký")
    with db.phien() as s:
        kiem(s.scalar(select(func.count()).select_from(KhachHang).where(KhachHang.sdt == "0977777777")) == 0, "  ... không tự tạo khách từ cuộc gọi")
    r = ngoai.post(dd_goi, content=b"khong-phai-json", headers={"content-type": "text/plain"})
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "khong_khop", "dữ liệu lạ (không phải JSON) -> không sập, trả 200")
    r = ngoai.post(dd_goi, json={"data": {"call_id": "c5", "direction": "outbound", "customer_number": "0909000001", "status": "success",
                                          "duration": 42, "sip_user": "101"}}).json()
    kiem(r["ket_qua"] == "ghi_khach" and "42 giây" in td_cua(k1["id"])[-1].noi_dung, "dạng lồng {data: {...}} + tên ô khác (customer_number, sip_user) đọc được")
    ts = sa.get("/api/bao-cao/telesales", params={"tg": "thang_nay"}).json()
    dong = [x for x in ts.get("dong", []) if x.get("ma") == ids["nv1"]]
    kiem(dong and dong[0]["goi"] == 1 and dong[0]["duoc"] == 1, "báo cáo Telesales: khách của NV1 Đã gọi / Gọi được (tự từ tổng đài)")

    print("Chatwoot: tin nhắn")
    dd_tin = ad.post("/api/cong-noi/chatwoot/ma-moi").json()["duong_dan"]
    ad.put("/api/cong-noi/chatwoot", json={"bat": True, "cau_hinh": {"dia_chi": "https://chat.vd/"}})
    kiem(ad.put("/api/cong-noi/chatwoot", json={"cau_hinh": {"dia_chi": "javascript:alert(1)"}}).status_code == 400, "địa chỉ Chatwoot phải https://")
    r = ngoai.post(dd_tin, json=tin(501, "Anh Nam FB", "Máy rửa xe giá sao em?")).json()
    with db.phien() as s:
        mk = s.scalar(select(MaKenh).where(MaKenh.kenh == "chatwoot", MaKenh.ma == "501"))
        kn = s.get(KhachHang, mk.khach_id) if mk else None
    kiem(r["ket_qua"] == "hop_cho" and kn is not None and kn.trang_thai == "cho" and kn.ten == "Anh Nam FB", "người nhắn mới -> khách Hộp chờ + mã kênh Chatwoot")
    t = td_cua(kn.id) if kn else []
    kiem(len(t) == 1 and "Máy rửa xe giá sao em?" in t[0].noi_dung and "https://chat.vd/app/accounts/1/conversations/11" in t[0].noi_dung,
         "trao đổi 'Khách nhắn tin' + link mở hội thoại")
    kiem(ngoai.post(dd_tin, json=tin(501, "Anh Nam FB", "Alo em ơi")).json()["ket_qua"] == "trung" and len(td_cua(kn.id)) == 1,
         "tin tiếp trong cùng hội thoại / ngày -> không ghi thêm")
    kiem(ngoai.post(dd_tin, json=tin(501, "Anh Nam FB", "Dạ anh", loai="outgoing")).json()["ket_qua"] == "bo_qua", "tin nhân viên gửi -> bỏ qua")
    kiem(ngoai.post(dd_tin, json=tin(501, "x", "", su_kien="conversation_status_changed")).json()["ket_qua"] == "bo_qua", "sự kiện khác -> bỏ qua")
    r = ngoai.post(dd_tin, json=tin(502, "Chị Hoà Zalo", "Hỏi bảo hành", hoi_thoai=12, so="0909000001")).json()
    with db.phien() as s:
        mk = s.scalar(select(MaKenh).where(MaKenh.kenh == "chatwoot", MaKenh.ma == "502"))
        tb = s.scalars(select(ThongBao).where(ThongBao.nguoi_nhan_id == ids["nv1"], ThongBao.ma_loai == "tin_nhan")).all()
    kiem(r["ket_qua"] == "ghi_khach" and mk is not None and mk.khach_id == k1["id"], "người nhắn có SĐT trùng khách -> gắn đúng khách + lưu mã Chatwoot")
    kiem(len(tb) == 1 and "Tiệm Hoà" in tb[0].tieu_de, "chuông 'Khách nhắn tin' cho người phụ trách")
    ad.put("/api/cong-noi/chatwoot", json={"cau_hinh": {"tao_hop_cho": False}})
    kiem(ngoai.post(dd_tin, json=tin(503, "Người lạ", "hi", hoi_thoai=13)).json()["ket_qua"] == "khong_khop", "tắt 'tạo Hộp chờ' -> người lạ chỉ ghi nhật ký")

    print("Gửi thử / mã mới / nhật ký")
    with db.phien() as s:
        dem_td = s.scalar(select(func.count()).select_from(TraoDoi))
        dem_nk = s.scalar(select(func.count()).select_from(NhanNoi))
    r = ad.post("/api/cong-noi/omicall/thu", json=goi("thu1", "0909000001")).json()
    with db.phien() as s:
        kiem(r["ket_qua"] == "ghi_khach" and "Tiệm Hoà" in r["tom_tat"] and r["doc_duoc"]["so"] == "0909000001"
             and s.scalar(select(func.count()).select_from(TraoDoi)) == dem_td and s.scalar(select(func.count()).select_from(NhanNoi)) == dem_nk,
             "gửi thử: báo sẽ ghi vào khách nào, đọc được số — KHÔNG ghi gì")
    r = ad.post("/api/cong-noi/chatwoot/thu", json=tin(777, "Khách thử", "hi", hoi_thoai=77)).json()
    with db.phien() as s:
        kiem(r["ket_qua"] == "khong_khop" and s.scalar(select(func.count()).select_from(MaKenh).where(MaKenh.ma == "777")) == 0,
             "gửi thử Chatwoot: không tạo khách / mã kênh")
    kiem(sa.post("/api/cong-noi/omicall/thu", json={}).status_code == 403, "gửi thử: chỉ Admin")
    nk = ad.get("/api/cong-noi").json()["cong"][0]
    kiem(nk["so_lan"] >= 8 and len(nk["nhat_ky"]) >= 8 and nk["nhat_ky"][-1]["du_lieu"].get("call_id") == "x0" or
         any(n["du_lieu"].get("call_id") == "c1" for n in nk["nhat_ky"]), "nhật ký cổng: số lần nhận + dữ liệu nguyên văn")
    d2 = ad.post("/api/cong-noi/omicall/ma-moi").json()["duong_dan"]
    kiem(ngoai.post(dd_goi, json=goi("c9", "0909000001")).status_code == 404 and ngoai.post(d2, json=goi("c9", "0909000001")).status_code == 200,
         "tạo mã mới -> mã cũ hết dùng ngay, mã mới chạy")
    ad.put("/api/cong-noi/omicall", json={"bat": False})
    kiem(ngoai.post(d2, json=goi("c10", "0909000001")).status_code == 404, "tắt cổng -> 404")
    with db.phien() as s:
        c = s.scalar(select(CongNoi).where(CongNoi.loai == "omicall"))
        for i in range(cong_noi.GIU_DONG + 5):
            s.add(NhanNoi(cong_noi_id=c.id, ket_qua="bo_qua", tom_tat=str(i)))
        s.flush()
        cong_noi._don(s, c)
        kiem(s.scalar(select(func.count()).select_from(NhanNoi).where(NhanNoi.cong_noi_id == c.id)) == cong_noi.GIU_DONG, f"nhật ký cổng giữ {cong_noi.GIU_DONG} dòng")

    print("Lỗi không làm hỏng")
    ad.put("/api/cong-noi/omicall", json={"bat": True})
    goc = cong_noi.XU_LY["omicall"]
    cong_noi.XU_LY["omicall"] = lambda *a: 1 / 0
    try:
        r = ngoai.post(d2, json=goi("c11", "0909000001"))
    finally:
        cong_noi.XU_LY["omicall"] = goc
    nk = ad.get("/api/cong-noi").json()["cong"][0]
    kiem(r.status_code == 200 and r.json()["ket_qua"] == "loi" and "ZeroDivisionError" in nk["loi_cuoi"], "xử lý lỗi -> trả 200, ghi 'lỗi cuối' cho Quản trị xem")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("TẤT CẢ QUA")


if __name__ == "__main__":
    main()
