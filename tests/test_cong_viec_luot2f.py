"""Test Lượt 2F (06/12/2026): quy trình mẫu — quản lý mẫu (quyền, kiểm bước), gợi ý người làm theo phòng ban, áp mẫu -> việc cha + việc con.

Chạy: .venv\\Scripts\\python tests\\test_cong_viec_luot2f.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l2f_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, CongTy, LoaiCongViec, NhatKy, NhomQuyen, QuyTrinhMau, ThanhVien  # noqa: E402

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
                                 ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("kt", "Kế toán", "P. KẾ TOÁN"),
                                 ("kho", "Kho", "KHO - VẬN"), ("ky1", "Kỹ thuật", "P. KỸ THUẬT"), ("ky2", "Kỹ thuật", "P. KỸ THUẬT")):
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
            ids[ten] = n.id
        s.flush()
        # Trưởng phòng Kỹ thuật = ky2 (gợi ý ưu tiên trưởng phòng hơn người vào phòng trước).
        s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == "P. KỸ THUẬT")).truong_phong_id = ids["ky2"]
        ids["phong"] = {b.ten: b.id for b in s.scalars(select(BoPhan).where(BoPhan.cong_ty_id == ven.id))}
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def main():
    ids = chuan_bi()
    P = ids["phong"]
    sa, nv1, kt, ky1 = vao("sa"), vao("nv1"), vao("kt"), vao("ky1")

    print("Mẫu có sẵn + gợi ý người làm")
    ds = nv1.get("/api/quy-trinh-mau").json()
    kiem(len(ds) == 1 and ds[0]["ten"] == "Bán hàng lắp đặt" and len(ds[0]["buoc"]) == 7 and ds[0]["tong_gio"] == 88,
         "công ty mới có sẵn mẫu 'Bán hàng lắp đặt' 7 bước (88 giờ)")
    mau = nv1.get(f"/api/quy-trinh-mau/{ds[0]['id']}").json()
    gy = [b["nguoi_goi_y"] for b in mau["buoc"]]
    kiem(mau["buoc"][0]["bo_phan_id"] == P["P. KẾ TOÁN"] and gy[0] == ids["kt"], "bước Kế toán -> gợi ý người phòng Kế toán")
    kiem(gy[2] == ids["kho"] and gy[3] == ids["ky2"], "bước Kho -> người phòng Kho; bước Kỹ thuật -> trưởng phòng (ky2) trước ky1")
    kiem(gy[6] == ids["nv1"], "phòng không có ai (P. KINH DOANH chỉ có phòng con) -> gợi ý người áp mẫu")

    print("Quản lý mẫu")
    buoc = [{"ten": "Khảo sát mặt bằng", "bo_phan_id": P["P. KỸ THUẬT"], "han_so": 1, "han_dv": "ngay"},
            {"ten": "Gửi báo giá", "nguoi_id": ids["nv2"], "han_so": 4, "han_dv": "gio", "noi_dung": "Báo giá theo bản khảo sát"}]
    kiem(nv1.post("/api/quy-trinh-mau", json={"ten": "x", "buoc": buoc}).status_code == 403, "nhân viên không tạo mẫu")
    r = sa.post("/api/quy-trinh-mau", json={"ten": "Tư vấn lắp tiệm", "nhom": "Bán hàng", "buoc": buoc})
    kiem(r.status_code == 200 and r.json()["tong_gio"] == 28, "Sales Admin (Cài đặt CRM Sửa) tạo mẫu 2 bước")
    qid = r.json()["id"]
    sai = [({"ten": "Tư vấn lắp tiệm ", "buoc": buoc}, "tên trùng"), ({"ten": "a", "buoc": []}, "không có bước"),
           ({"ten": "a", "buoc": [{"ten": "b", "han_so": 0}]}, "hạn 0"), ({"ten": "a", "buoc": [{"ten": "b", "han_so": 2, "han_dv": "tuan"}]}, "đơn vị lạ"),
           ({"ten": "a", "buoc": [{"ten": "b", "han_so": 2, "bo_phan_id": 9999}]}, "phòng ban lạ"),
           ({"ten": "a", "buoc": [{"ten": "b", "han_so": 2, "nguoi_id": 9999}]}, "người lạ"),
           ({"ten": "a", "buoc": [{"ten": " ", "han_so": 2}]}, "tên bước trống"),
           ({"ten": "a", "buoc": [{"ten": "b", "han_so": 1}] * 31}, "quá 30 bước"),
           ({"ten": "a", "buoc": [{"ten": "b", "han_so": 999, "han_dv": "ngay"}]}, "tổng quá 1 năm")]
    for body, ten in sai:
        kiem(sa.post("/api/quy-trinh-mau", json=body).status_code == 400, f"chặn: {ten}")
    r = sa.put(f"/api/quy-trinh-mau/{qid}", json={"ten": "Tư vấn lắp tiệm", "nhom": "Bán hàng", "buoc": buoc + [{"ten": "Chốt đơn", "han_so": 2}]})
    kiem(r.status_code == 200 and len(r.json()["buoc"]) == 3, "sửa mẫu: thêm bước")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "quy_trinh_mau", NhatKy.hanh_dong == "sua")) is not None, "nhật ký sửa mẫu")

    print("Áp mẫu")
    k1 = nv1.post("/api/khach", json={"ten": "Tiệm rửa xe Hoà", "sdt": "0918000001"}).json()["id"]
    da = sa.post("/api/du-an", json={"ten": "Lắp tiệm Hoà"}).json()
    r = nv1.post(f"/api/quy-trinh-mau/{mau['id']}/ap", json={"bat_dau": "2026-12-10T08:00", "khach": [k1], "nguoi": [ids["nv2"]], "quan_trong": True})
    kiem(r.status_code == 200 and len(r.json()["con"]) == 7, "áp mẫu: 1 việc cha + 7 việc con")
    cha = nv1.get(f"/api/cong-viec/{r.json()['id']}").json()
    kiem(cha["ten"] == "Bán hàng lắp đặt" and cha["nguoi_lam_id"] == ids["nv1"] and cha["quan_trong"], "việc cha: tên mẫu, người áp điều phối, quan trọng")
    kiem(cha["bat_dau"].startswith("2026-12-10T01:00") and cha["ket_thuc"].startswith("2026-12-13T17:00"), "việc cha chạy 08:00 10/12 → 00:00 14/12 (giờ VN, 88 giờ)")
    kiem([x["khach_id"] for x in cha["khach"]] == [k1] and cha["quy_trinh"]["ten"] == "Bán hàng lắp đặt", "khách gắn vào việc cha; trang việc hiện quy trình mẫu")
    kiem(set(cha["lien_quan"]) == {ids["nv2"], ids["kt"], ids["kho"], ids["ky2"]} and cha["so_con"] == 7, "người làm các bước thành người liên quan của việc cha")
    con = cha["con"]
    kiem([v["ten"] for v in con][:2] == ["1. Duyệt phiếu xuất kho", "2. Kế toán xuất hàng"], "việc con đánh số theo bước")
    kiem(con[0]["nguoi_lam_id"] == ids["nv2"] and con[1]["nguoi_lam_id"] == ids["kt"] and con[3]["nguoi_lam_id"] == ids["ky2"],
         "người làm: chọn lúc áp (bước 1) / gợi ý theo phòng (bước 2, 4)")
    kiem(con[0]["bat_dau"] == cha["bat_dau"] and con[0]["ket_thuc"] == con[1]["bat_dau"] and con[6]["ket_thuc"] == cha["ket_thuc"],
         "bước sau bắt đầu khi bước trước hết hạn; bước cuối hết = việc cha hết")
    kiem(con[3]["bat_dau"].startswith("2026-12-10T13:00") and con[3]["ket_thuc"].startswith("2026-12-11T13:00"), "bước 4 (1 ngày) 20:00 10/12 → 20:00 11/12 giờ VN")
    kiem(kt.get(f"/api/cong-viec/{cha['id']}").status_code == 200, "kế toán (làm 1 bước) xem được việc cha")
    kiem(ky1.get(f"/api/cong-viec/{con[3]['id']}").status_code == 404, "người không được giao không xem việc")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.doi_tuong == "quy_trinh_mau", NhatKy.hanh_dong == "ap")) is not None, "nhật ký áp mẫu")

    r = nv1.post(f"/api/quy-trinh-mau/{qid}/ap", json={"ten": "Tư vấn tiệm Hoà", "du_an_id": da["id"], "nguoi_dieu_phoi_id": ids["nv2"], "noi_dung": "Khách cần gấp"})
    kiem(r.status_code == 200, "áp mẫu tự tạo: đặt tên riêng, gắn dự án, người điều phối khác")
    cha2 = nv1.get(f"/api/cong-viec/{r.json()['id']}").json()
    kiem(cha2["nguoi_lam_id"] == ids["nv2"] and cha2["du_an_id"] == da["id"] and all(nv1.get(f"/api/cong-viec/{v['id']}").json()["du_an_id"] == da["id"] for v in cha2["con"]),
         "việc cha + việc con cùng dự án")
    kiem(cha2["con"][1]["nguoi_lam_id"] == ids["nv2"] and cha2["con"][2]["nguoi_lam_id"] == ids["nv1"] and nv1.get(f"/api/cong-viec/{cha2['con'][1]['id']}").json()["noi_dung"] == "Báo giá theo bản khảo sát",
         "bước có người cố định; bước không phòng / người -> người áp; nội dung bước")
    kiem(cha2["noi_dung"] == "Khách cần gấp", "ghi chú lúc áp vào nội dung việc cha")
    kiem(nv1.post(f"/api/quy-trinh-mau/{qid}/ap", json={"nguoi": [99999]}).status_code == 400, "người làm lạ -> 400 (không tạo dở dang)")
    kiem(nv1.post(f"/api/quy-trinh-mau/{qid}/ap", json={"nguoi": [None] * 9}).status_code == 400, "danh sách người dài hơn số bước -> 400")
    with db.phien() as s:
        from app.models import CongViec
        kiem(len(s.scalars(select(CongViec).where(CongViec.quy_trinh_id == qid)).all()) == 1, "áp hỏng không để lại việc cha thừa")

    print("Loại bị ẩn / mẫu ẩn / xoá")
    with db.phien() as s:
        l = s.scalar(select(LoaiCongViec))
        lid = l.id
    sa.put(f"/api/quy-trinh-mau/{qid}", json={"ten": "Tư vấn lắp tiệm", "loai_id": lid, "buoc": [dict(buoc[0], loai_id=lid)]})
    with db.phien() as s:
        s.get(LoaiCongViec, lid).an = True
    kiem(nv1.post(f"/api/quy-trinh-mau/{qid}/ap", json={}).status_code == 200, "loại công việc bị ẩn sau này: áp mẫu vẫn chạy (bỏ loại)")
    sa.put(f"/api/quy-trinh-mau/{qid}", json={"ten": "Tư vấn lắp tiệm", "buoc": buoc, "an": True})
    kiem(qid not in [x["id"] for x in nv1.get("/api/quy-trinh-mau").json()], "mẫu ẩn không hiện cho nhân viên")
    kiem(qid in [x["id"] for x in sa.get("/api/quy-trinh-mau?ca_an=true").json()], "Cài đặt (ca_an) vẫn thấy mẫu ẩn")
    kiem(nv1.post(f"/api/quy-trinh-mau/{qid}/ap", json={}).status_code == 400, "không áp mẫu đang ẩn")
    kiem(nv1.delete(f"/api/quy-trinh-mau/{qid}").status_code == 403, "nhân viên không xoá mẫu")
    kiem(sa.delete(f"/api/quy-trinh-mau/{qid}").status_code == 200 and nv1.get(f"/api/quy-trinh-mau/{qid}").status_code == 404, "xoá mẫu")
    kiem(nv1.get(f"/api/cong-viec/{cha2['id']}").json()["quy_trinh"]["ten"] == "Tư vấn lắp tiệm", "việc đã tạo vẫn nhớ tên mẫu sau khi xoá mẫu")

    print("Nâng cấp CSDL cũ")
    with db.phien() as s:
        from app.models import CongViec
        for v in s.scalars(select(CongViec)):
            v.quy_trinh_id = None
        s.execute(delete(QuyTrinhMau))
        s.scalar(select(CongTy)).muc_nang_cap = 2
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        kiem(len(s.scalars(select(QuyTrinhMau)).all()) == 1, "CSDL cũ: thêm mẫu 'Bán hàng lắp đặt'")
        s.scalar(select(CongTy)).muc_nang_cap = 2
    with db.phien() as s:
        mac_dinh.bo_sung_quyen(s)
    with db.phien() as s:
        kiem(len(s.scalars(select(QuyTrinhMau)).all()) == 1, "chạy lại không thêm trùng")

    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI")
        sys.exit(1)
    print("XONG — tất cả qua")


if __name__ == "__main__":
    main()
