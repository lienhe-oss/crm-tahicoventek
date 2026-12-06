"""Test Lượt 2E (06/12/2026): dự án (thư mục, riêng tư, người tham gia, tệp, gắn công việc) + đánh dấu công việc Quan trọng.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2e.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2e_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongTy, NhatKy, NhomQuyen, ThanhVien  # noqa: E402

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
        for ten, nhom, phong in (("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("bgd", "Ban Giám Đốc", "BAN GIÁM ĐỐC"),
                                 ("tp", "Trưởng nhóm kinh doanh", "P. KINH DOANH"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("mk", "Marketing", "P. MARKETING")):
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

    print("Quyền mặc định")
    with db.phien() as s:
        q = {n.ten: n.quyen for n in s.scalars(select(NhomQuyen))}
        kiem(q["Ban Giám Đốc"]["du_an"] == [Q.T, Q.TH, Q.S, Q.X, Q.A] and q["Nhân viên kinh doanh"]["du_an"] == [Q.T]
             and q["Trưởng nhóm kinh doanh"]["du_an"] == [Q.T, Q.TH, Q.S, Q.X], "quyền Dự án mặc định theo nhóm")
        kiem(s.scalar(select(CongTy)).muc_nang_cap == mac_dinh.MUC_NANG_CAP, "công ty mới đánh dấu đã có quyền mới nhất")

    print("Thư mục + tạo dự án")
    tm = tp.post("/api/thu-muc-du-an", json={"ten": "Lắp đặt 2026"}).json()
    kiem(tm["id"] and nv1.post("/api/thu-muc-du-an", json={"ten": "x"}).status_code == 403, "trưởng nhóm tạo thư mục; nhân viên (chỉ Truy cập) không")
    r = tp.post("/api/du-an", json={"ten": "Lắp tiệm rửa xe Hoà", "thu_muc_id": tm["id"], "bat_dau": "2026-12-08", "ket_thuc": "2026-12-20",
                                    "mo_ta": "2 cầu nâng + máy bọt tuyết", "tham_gia": [ids["nv1"]]})
    kiem(r.status_code == 200, "trưởng nhóm tạo dự án")
    da = r.json()
    kiem(da["ma"].startswith("DA/") and da["phu_trach_id"] == ids["tp"] and da["tham_gia"] == [ids["nv1"]], "mã tự sinh, phụ trách mặc định = người tạo, người tham gia")
    kiem(tp.post("/api/du-an", json={"ten": "x", "ma": da["ma"].lower()}).status_code == 400, "mã trùng (không phân biệt hoa thường) -> 400")
    kiem(tp.post("/api/du-an", json={"ten": "x", "bat_dau": "2026-12-20", "ket_thuc": "2026-12-01"}).status_code == 400, "kết thúc trước bắt đầu -> 400")
    kiem(tp.post("/api/du-an", json={"ten": " "}).status_code == 400 and tp.post("/api/du-an", json={"ten": "x", "thu_muc_id": 999}).status_code == 400,
         "tên trống / thư mục lạ -> 400")
    kiem(nv1.post("/api/du-an", json={"ten": "x"}).status_code == 403, "nhân viên không tạo dự án")
    rt = tp.post("/api/du-an", json={"ten": "Dự án riêng tư BGĐ giao", "rieng_tu": True, "ma": "RIENG-01"}).json()
    kiem(rt["ma"] == "RIENG-01" and rt["rieng_tu"], "dự án riêng tư, tự đặt mã")

    print("Ai thấy dự án")
    kiem(nv2.get(f"/api/du-an/{da['id']}").status_code == 200, "dự án công khai: ai có quyền Truy cập cũng xem")
    kiem(nv2.get(f"/api/du-an/{rt['id']}").status_code == 404, "dự án riêng tư: người ngoài không thấy")
    kiem(rt["id"] not in [x["id"] for x in nv2.get("/api/du-an").json()["du_an"]], "riêng tư không hiện trong danh sách người ngoài")
    kiem(bgd.get(f"/api/du-an/{rt['id']}").status_code == 200, "Xem tất cả (BGĐ) thấy cả dự án riêng tư")
    tp.put(f"/api/du-an/{rt['id']}", json={"tham_gia": [ids["nv2"]]})
    kiem(nv2.get(f"/api/du-an/{rt['id']}").status_code == 200, "được thêm tham gia -> thấy dự án riêng tư")
    kiem(mk.get("/api/du-an").status_code == 200, "Marketing có quyền Dự án Truy cập")
    kiem(len(nv1.get("/api/du-an?thu_muc_id=" + str(tm["id"])).json()["du_an"]) == 1 and len(nv1.get("/api/du-an?thu_muc_id=0").json()["du_an"]) == 0,
         "lọc theo thư mục / chưa xếp thư mục (nv1 không thấy dự án riêng tư)")

    print("Sửa / xoá")
    kiem(nv1.put(f"/api/du-an/{da['id']}", json={"ten": "x"}).status_code == 403, "người tham gia (không có ô Sửa) không sửa được")
    r = tp.put(f"/api/du-an/{da['id']}", json={"ten": "Lắp tiệm rửa xe Hoà (đợt 1)", "phu_trach_id": ids["nv1"]})
    kiem(r.status_code == 200 and r.json()["phu_trach_id"] == ids["nv1"] and r.json()["tham_gia"] == [], "đổi người phụ trách (người phụ trách không đồng thời là người tham gia)")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "du_an", NhatKy.hanh_dong == "sua")) is not None, "nhật ký sửa dự án")

    print("Công việc trong dự án")
    v1 = nv1.post("/api/cong-viec", json={"ten": "Khảo sát mặt bằng", "du_an_id": da["id"], "quan_trong": True}).json()
    kiem(v1["du_an_id"] == da["id"] and v1["quan_trong"], "gắn việc vào dự án + đánh dấu quan trọng")
    kiem(nv1.post("/api/cong-viec", json={"ten": "x", "du_an_id": rt["id"]}).status_code == 400, "không gắn vào dự án mình không thấy")
    kiem(mk.post("/api/cong-viec", json={"ten": "x", "du_an_id": 99999}).status_code == 400, "dự án lạ -> 400")
    v2 = tp.post("/api/cong-viec", json={"ten": "Lắp 2 cầu nâng", "du_an_id": da["id"], "nguoi_lam_id": ids["nv2"]}).json()
    nv2.post(f"/api/cong-viec/{v2['id']}/trang-thai", json={"trang_thai": "cho_xac_nhan"})
    tp.post(f"/api/cong-viec/{v2['id']}/trang-thai", json={"trang_thai": "xong", "sao": 5})
    tk = nv1.get(f"/api/du-an/{da['id']}").json()["thong_ke"]
    kiem(tk["tong"] == 2 and tk["xong"] == 1 and tk["tien_do"] == 50, "thống kê dự án: 2 việc, 1 xong = 50%")
    d = nv1.get(f"/api/cong-viec?du_an_id={da['id']}").json()
    kiem(d["tong"] == 1 and d["viec"][0]["du_an"]["ten"].startswith("Lắp tiệm"), "lọc việc theo dự án (chỉ việc mình được xem) + tên dự án ở dòng")
    kiem(tp.get(f"/api/cong-viec?du_an_id={da['id']}").json()["tong"] == 2, "trưởng nhóm thấy cả 2 việc")
    kiem(nv1.get(f"/api/cong-viec/{v1['id']}").json()["du_an"]["id"] == da["id"], "trang việc hiện dự án")
    r = nv1.put(f"/api/cong-viec/{v1['id']}", json={"quan_trong": False, "du_an_id": da["id"]})
    kiem(r.status_code == 200 and r.json()["quan_trong"] is False, "bỏ đánh dấu quan trọng (giữ dự án)")
    nv1.put(f"/api/cong-viec/{v1['id']}", json={"quan_trong": True})
    kiem(nv1.get("/api/cong-viec?quan_trong=true").json()["tong"] == 1, "lọc Quan trọng")
    tq = nv1.get("/api/cong-viec/tong-quan").json()
    kiem(tq["quan_trong"]["dem"] == 1 and tq["quan_trong"]["viec"][0]["id"] == v1["id"], "Tổng quan: Công việc quan trọng")
    kiem(nv2.get("/api/cong-viec/tong-quan").json()["quan_trong"]["dem"] == 0, "việc quan trọng của người khác không hiện")
    # Việc trong dự án riêng tư: người xem được việc nhưng không thấy dự án -> chỉ thấy mã dự án.
    v3 = tp.post("/api/cong-viec", json={"ten": "Việc trong dự án riêng", "du_an_id": rt["id"], "nguoi_lam_id": ids["nv1"]}).json()
    kiem(nv1.get(f"/api/cong-viec/{v3['id']}").json()["du_an"] == {"id": None, "ma": "RIENG-01", "ten": None}, "dự án riêng tư không xem được: chỉ hiện mã")
    r = nv1.put(f"/api/cong-viec/{v3['id']}", json={"ten": "Việc trong dự án riêng (sửa)", "du_an_id": rt["id"]})
    kiem(r.status_code == 200, "người làm sửa việc vẫn giữ được dự án cũ (không kiểm lại)")
    kiem(len(nv1.get("/api/du-an?gon=true").json()) == 1 and len(bgd.get("/api/du-an?gon=true").json()) == 2, "danh sách gọn cho ô chọn dự án")

    print("Tệp dự án")
    r = nv1.post(f"/api/du-an/{da['id']}/tep", files={"tep": ("ban_ve.pdf", b"%PDF thu", "application/pdf")})
    kiem(r.status_code == 200, "người phụ trách đính kèm tệp")
    tid = r.json()["id"]
    kiem(nv1.post(f"/api/du-an/{da['id']}/tep", files={"tep": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 400, "chặn .exe")
    kiem(mk.post(f"/api/du-an/{da['id']}/tep", files={"tep": ("a.txt", b"a", "text/plain")}).status_code == 403, "người ngoài dự án không đính kèm")
    r = nv2.get(f"/api/du-an/{da['id']}/tep/{tid}")
    kiem(r.status_code == 200 and r.content == b"%PDF thu" and "attachment" in r.headers["content-disposition"], "tải tệp dự án (luôn tải về)")
    kiem(nv2.get(f"/api/du-an/{rt['id']}/tep/{tid}").status_code == 404, "tệp không thuộc dự án đó -> 404")
    kiem(nv1.delete(f"/api/du-an/{da['id']}/tep/{tid}").status_code == 200 and nv1.get(f"/api/du-an/{da['id']}").json()["tep"] == [], "xoá tệp")

    print("Xoá thư mục / dự án")
    kiem(nv1.delete(f"/api/thu-muc-du-an/{tm['id']}").status_code == 403, "nhân viên không xoá thư mục")
    kiem(tp.delete(f"/api/thu-muc-du-an/{tm['id']}").status_code == 200 and tp.get(f"/api/du-an/{da['id']}").json()["thu_muc_id"] is None,
         "xoá thư mục: dự án về 'Chưa xếp thư mục'")
    kiem(nv2.delete(f"/api/du-an/{da['id']}").status_code == 403, "người không phụ trách không xoá dự án")
    kiem(tp.delete(f"/api/du-an/{da['id']}").status_code == 200 and tp.get(f"/api/du-an/{da['id']}").status_code == 404, "người tạo (có ô Xoá) xoá dự án")
    kiem(nv1.get(f"/api/cong-viec/{v1['id']}").json()["du_an"] is None, "việc của dự án đã xoá vẫn còn, không hiện dự án")

    print("Nâng cấp CSDL cũ")
    with db.phien() as s:
        ct = s.scalar(select(CongTy))
        ct.muc_nang_cap = None
        for n in s.scalars(select(NhomQuyen)):
            q = dict(n.quyen or {})
            q.pop("du_an", None)
            n.quyen = q
        kho = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Kho"))
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        q = {n.ten: n.quyen for n in s.scalars(select(NhomQuyen))}
        kiem(q["Ban Giám Đốc"].get("du_an") == [Q.T, Q.TH, Q.S, Q.X, Q.A] and q["Kho"].get("du_an") == [Q.T], "CSDL cũ: thêm quyền Dự án cho nhóm mặc định")
        kho = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Kho"))
        q2 = dict(kho.quyen)
        q2.pop("du_an")
        kho.quyen = q2
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        kiem("du_an" not in s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Kho")).quyen, "Quản trị bỏ quyền rồi thì khởi động lại không thêm lại")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
