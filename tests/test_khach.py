"""Test: đăng nhập, quyền theo nhóm quyền (Lượt 0), phòng ban trực thuộc, chống trùng SĐT, Hộp chờ, gộp, giai đoạn, nhật ký, 2 công ty tách riêng.

Chạy: .venv\\Scripts\\python tests\\test_khach.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhatKy, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def _them(s, ct_id, ten, nhom, phong):
    n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
    nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct_id, NhomQuyen.ten == nhom))
    bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ct_id, BoPhan.ten == phong))
    s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ct_id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))
    return n.id


def chuan_bi():
    db.tao_bang()
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        tah = mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        # Team Bán lẻ + Team TMĐT là 2 phòng con ngang hàng của P. KINH DOANH.
        ds = {"qt": (Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), "truong": ("Trưởng nhóm kinh doanh", "Team Bán lẻ"),
              "nv1": ("Nhân viên kinh doanh", "Team Bán lẻ"), "nv2": ("Nhân viên kinh doanh", "Team Bán lẻ"),
              "nv3": ("Nhân viên kinh doanh", "Team Thương mại điện tử"), "kho": ("Marketing", "KHO - VẬN"),
              "truongkd": ("Trưởng nhóm kinh doanh", "P. KINH DOANH"), "ketoan": ("Kế toán", "P. KẾ TOÁN")}
        ids = {ten: _them(s, ven.id, ten, nhom, phong) for ten, (nhom, phong) in ds.items()}
        ids["tah"] = _them(s, tah.id, "tah", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC")
    return ids


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    r = c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK})
    assert r.status_code == 200, r.text
    return c


def main():
    ids = chuan_bi()
    with TestClient(app):
        pass
    qt, truong, nv1, nv2, nv3, kho, tah, truongkd, ketoan = (
        vao(t) for t in ("qt", "truong", "nv1", "nv2", "nv3", "kho", "tah", "truongkd", "ketoan"))
    ch = qt.get("/api/cau-hinh").json()
    gd = {g["ten"]: g["id"] for g in ch["giai_doan"]}
    nhom = {n["ten"]: n["id"] for n in ch["nhom_quyen"]}
    phong = {b["ten"]: b["id"] for b in ch["bo_phan"]}

    print("Đăng nhập / bảo vệ")
    c = TestClient(app)
    kiem(c.get("/api/khach").status_code == 401, "chưa đăng nhập -> 401")
    r = c.post("/api/dang-nhap", json={"ten_dang_nhap": "nv1", "mat_khau": "sai"})
    kiem(r.status_code == 403, "thiếu tiêu đề X-CRM -> chặn (chống CSRF)")
    c.headers["X-CRM"] = "1"
    kiem(c.post("/api/dang-nhap", json={"ten_dang_nhap": "nv1", "mat_khau": "sai"}).status_code == 401, "sai mật khẩu -> 401")
    for _ in range(5):
        c.post("/api/dang-nhap", json={"ten_dang_nhap": "ai_do", "mat_khau": "x"})
    kiem(c.post("/api/dang-nhap", json={"ten_dang_nhap": "ai_do", "mat_khau": "x"}).status_code == 429, "sai 5 lần -> khoá")

    print("Tạo khách + chống trùng")
    r = nv1.post("/api/khach", json={"ten": "Anh A", "sdt": "+84 912.345.678"})
    kiem(r.status_code == 200 and r.json()["sdt"] == "0912345678", "SĐT chuẩn hoá về 0912345678")
    a = r.json()
    kiem(a["giai_doan_id"] == gd["Mới tiếp nhận"] and a["phu_trach_id"] == ids["nv1"], "giai đoạn mặc định + tự phụ trách")
    kiem(a["ma_kh"].startswith("KH/") and a["ma_kh"].endswith("/000001"), "mã khách tự sinh dạng KH/2026/000001")
    r = nv2.post("/api/khach", json={"ten": "Trùng", "sdt": "0912 345 678"})
    kiem(r.status_code == 409 and r.json()["detail"]["ten"] is None, "trùng SĐT -> 409, không lộ tên khách người khác")
    kiem(nv2.get("/api/khach/kiem-sdt", params={"sdt": "84912345678"}).json()["trung"]["phu_trach"] == "NV1",
         "kiểm SĐT báo ai đang phụ trách")
    kiem(nv1.post("/api/khach", json={"ten": "X", "sdt": "123"}).status_code == 400, "SĐT sai -> 400")
    kiem(nv1.post("/api/khach", json={"ten": "X"}).status_code == 400, "không SĐT không mã kênh -> 400")
    kiem(nv1.post("/api/khach", json={"ten": "X", "sdt": "0911111111", "phu_trach_id": ids["nv2"]}).status_code == 403,
         "nhân viên không tạo khách cho người khác")
    b = truong.post("/api/khach", json={"ten": "Chị B", "sdt": "0987654321", "phu_trach_id": ids["nv2"]}).json()
    c3 = qt.post("/api/khach", json={"ten": "Shop C", "sdt": "0901234567", "phu_trach_id": ids["nv3"]}).json()

    print("Quyền xem")
    kiem(nv1.get(f"/api/khach/{b['id']}").status_code == 404, "nv1 không thấy khách của nv2")
    kiem(nv1.get("/api/khach").json()["tong"] == 1, "nv1 chỉ thấy 1 khách của mình")
    kiem(truong.get("/api/khach").json()["tong"] == 2, "trưởng Team Bán lẻ thấy khách cả team (không thấy Team TMĐT)")
    kiem(truongkd.get("/api/khach").json()["tong"] == 3, "trưởng P. KINH DOANH thấy khách các team con (phòng ban trực thuộc)")
    kiem(qt.get("/api/khach").json()["tong"] == 3, "Nhóm Admin thấy hết")
    kiem(kho.get("/api/khach").status_code == 403, "nhóm không có quyền Khách hàng (Marketing) -> 403")
    kiem(ketoan.get("/api/khach").json()["tong"] == 3, "Kế toán (Xem tất cả) thấy hết")
    kiem(ketoan.put(f"/api/khach/{a['id']}", json={"ten": "sửa"}).status_code == 403, "Kế toán chỉ đọc, không sửa")
    kiem(ketoan.delete(f"/api/khach/{a['id']}").status_code == 403, "Kế toán không xoá")
    kiem(tah.get("/api/khach").json()["tong"] == 0, "TAHICO không thấy khách VENTEK")
    kiem(tah.post("/api/khach", json={"ten": "Anh A bên TAHICO", "sdt": "0912345678"}).status_code == 200,
         "cùng SĐT tạo được ở công ty khác (2 công ty tách riêng)")
    kiem(nv1.put(f"/api/khach/{b['id']}", json={"ten": "hack"}).status_code == 404, "nv1 không sửa được khách nv2")
    qt.post(f"/api/khach/{b['id']}/lien-quan", json={"nguoi_dung_id": ids["nv1"]})
    kiem(nv1.get(f"/api/khach/{b['id']}").status_code == 200, "thêm nv1 làm người liên quan -> nv1 thấy")
    kiem(nv1.put(f"/api/khach/{b['id']}", json={"ten": "hack"}).status_code == 403, "người liên quan không sửa hồ sơ")
    kiem(nv1.post(f"/api/khach/{b['id']}/trao-doi", json={"noi_dung": "đã gọi"}).status_code == 200,
         "người liên quan ghi trao đổi được")

    print("Giai đoạn / phụ trách")
    kiem(nv1.post(f"/api/khach/{a['id']}/giai-doan", json={"giai_doan_id": gd["Thất bại"]}).status_code == 400,
         "Thất bại không lý do -> 400")
    r = nv1.post(f"/api/khach/{a['id']}/giai-doan", json={"giai_doan_id": gd["Khách hàng tiềm năng"]})
    kiem(r.status_code == 200 and r.json()["giai_doan_id"] == gd["Khách hàng tiềm năng"], "đổi giai đoạn")
    kiem(nv1.post(f"/api/khach/{a['id']}/phu-trach", json={"nguoi_dung_id": ids["nv2"]}).status_code == 403,
         "nhân viên không tự chuyển khách")
    kiem(truong.post(f"/api/khach/{c3['id']}/phu-trach", json={"nguoi_dung_id": ids["nv1"]}).status_code in (403, 404),
         "trưởng không chuyển khách bộ phận khác")
    r = truong.post(f"/api/khach/{a['id']}/phu-trach", json={"nguoi_dung_id": ids["nv2"]})
    kiem(r.status_code == 200, "trưởng chuyển khách trong bộ phận")
    kiem(nv1.get(f"/api/khach/{a['id']}").status_code == 404, "chuyển xong nv1 hết thấy")
    td = nv2.get(f"/api/khach/{a['id']}/trao-doi").json()
    kiem(any("Đổi người phụ trách" in t["noi_dung"] for t in td) and any("Đổi mối quan hệ" in t["noi_dung"] for t in td),
         "trao đổi có dòng hệ thống đổi giai đoạn / phụ trách")
    nk = nv2.get(f"/api/khach/{a['id']}/nhat-ky").json()
    kiem({"tao", "doi_giai_doan", "doi_phu_trach"} <= {n["hanh_dong"] for n in nk}, "nhật ký ghi đủ")

    print("Hộp chờ")
    r = nv3.post("/api/khach", json={"ten": "Khách FB", "kenh": [{"kenh": "facebook", "ma": "fb_111", "ten_hien_thi": "Tuấn"}]})
    h = r.json()
    kiem(r.status_code == 200 and h["trang_thai"] == "cho" and h["phu_trach_id"] is None, "không SĐT -> Hộp chờ")
    kiem(nv1.get("/api/khach", params={"hop_cho": True}).json()["tong"] == 1, "mọi nhân viên thấy Hộp chờ")
    kiem(nv1.get("/api/khach", params={"q": "fb_111", "hop_cho": True}).json()["tong"] == 1, "tìm theo mã kênh")
    r = nv1.post("/api/khach", json={"ten": "Lặp", "kenh": [{"kenh": "facebook", "ma": "fb_111"}]})
    kiem(r.status_code == 409, "mã kênh đã gắn khách khác -> 409")
    r = nv3.put(f"/api/khach/{h['id']}", json={"sdt": "0933333333"})
    kiem(r.status_code == 200 and r.json()["trang_thai"] == "chinh" and r.json()["phu_trach_id"] == ids["nv3"],
         "Hộp chờ có SĐT -> khách chính, người cho số thành người phụ trách")
    h2 = nv1.post("/api/khach", json={"ten": "Zalo lạ", "kenh": [{"kenh": "zalo_oa", "ma": "z_9"}]}).json()
    nv1.post(f"/api/khach/{h2['id']}/trao-doi", json={"noi_dung": "khách hỏi CLEANX"})
    r = nv1.put(f"/api/khach/{h2['id']}", json={"sdt": "0987 654 321"})  # = SĐT chị B (nv2 phụ trách, nv1 là liên quan)
    kiem(r.status_code == 200 and r.json().get("gop_vao") == b["id"], "Hộp chờ cho SĐT trùng khách cũ -> tự gộp vào khách cũ")
    bb = qt.get(f"/api/khach/{b['id']}").json()
    kiem(any(k["ma"] == "z_9" for k in bb["kenh"]), "mã Zalo chuyển sang khách cũ")
    kiem(any(t["noi_dung"] == "khách hỏi CLEANX" for t in qt.get(f"/api/khach/{b['id']}/trao-doi").json()),
         "trao đổi chuyển sang khách cũ")
    kiem(qt.get(f"/api/khach/{h2['id']}").status_code == 404, "hồ sơ hộp chờ vào thùng rác")

    print("Trường riêng")
    tr = qt.post("/api/cai-dat/truong_rieng", json={"ten": "Mảng bán hàng", "kieu": "chon_1",
                                                    "lua_chon": ["Bán lẻ", "Đại lý"], "bat_buoc": True}).json()
    kiem(tr["ma"] == "mang_ban_hang", "mã trường sinh từ tên (bỏ dấu)")
    kiem(nv1.post("/api/khach", json={"ten": "D", "sdt": "0944444444"}).status_code == 400, "thiếu trường bắt buộc -> 400")
    kiem(nv1.post("/api/khach", json={"ten": "D", "sdt": "0944444444",
                                      "truong_rieng": {"mang_ban_hang": "Sỉ"}}).status_code == 400, "giá trị ngoài danh sách -> 400")
    r = nv1.post("/api/khach", json={"ten": "D", "sdt": "0944444444", "truong_rieng": {"mang_ban_hang": "Đại lý"}})
    kiem(r.status_code == 200 and r.json()["truong_rieng"]["mang_ban_hang"] == "Đại lý", "lưu trường riêng")
    kiem(nv1.post("/api/cai-dat/nguon", json={"ten": "x"}).status_code == 403, "nhân viên không vào cài đặt")
    kiem(qt.delete(f"/api/cai-dat/giai_doan/{gd['Khách hàng tiềm năng']}").json().get("an") is True,
         "giai đoạn đang có khách -> chỉ ẩn, không xoá")

    print("Hàng loạt / xoá / khôi phục")
    ds = [k["id"] for k in truong.get("/api/khach").json()["khach"]]
    r = truong.post("/api/khach/hang-loat", json={"ids": ds + [c3["id"]], "hanh_dong": "doi_giai_doan",
                                                  "gia_tri": gd["Khách hàng mục tiêu"]}).json()
    kiem(r["thanh_cong"] == len(ds) and len(r["loi"]) == 1, "hàng loạt: khách bộ phận khác báo lỗi riêng, còn lại làm")
    kiem(nv1.delete(f"/api/khach/{b['id']}").status_code == 403, "nhân viên không xoá khách")
    kiem(qt.delete(f"/api/khach/{b['id']}").status_code == 200, "quản trị xoá -> thùng rác")
    kiem(qt.post("/api/khach", json={"ten": "B mới", "sdt": "0987654321", "truong_rieng": {"mang_ban_hang": "Bán lẻ"}}).status_code == 200,
         "SĐT khách trong thùng rác dùng lại được")
    kiem(qt.post(f"/api/khach/{b['id']}/khoi-phuc").status_code == 409, "khôi phục bị chặn khi SĐT đã có khách khác")

    kiem(nv1.get("/api/thung-rac").status_code == 403 and qt.get("/api/thung-rac").status_code == 200,
         "thùng rác chỉ nhóm có quyền Xóa hẳn khách")

    print("Người dùng")
    kiem(qt.put(f"/api/nguoi-dung/{ids['qt']}", json={"nhom_quyen_id": nhom["Nhân viên kinh doanh"]}).status_code == 400,
         "không tự đổi nhóm quyền của mình")
    kiem(qt.put(f"/api/nguoi-dung/{ids['qt']}", json={"dang_dung": False}).status_code == 400, "không tự khoá mình")
    moi = {"ten_dang_nhap": "moi", "ho_dem": "Nguyễn Văn", "ten": "Mới", "gioi_tinh": "nam", "mat_khau": "123",
           "nhap_lai_mat_khau": "123", "bo_phan_id": phong["Team Bán lẻ"], "chuc_vu": "Nhân viên",
           "nhom_quyen_id": nhom["Nhân viên kinh doanh"]}
    kiem(qt.post("/api/nguoi-dung", json=moi).status_code == 400, "mật khẩu < 8 ký tự -> 400")
    kiem(qt.post("/api/nguoi-dung", json=dict(moi, mat_khau=MK, nhap_lai_mat_khau="khac12345")).status_code == 400,
         "nhập lại mật khẩu không khớp -> 400")
    kiem(qt.post("/api/nguoi-dung", json=dict(moi, mat_khau=MK, nhap_lai_mat_khau=MK, nhom_quyen_id=None)).status_code == 400,
         "thiếu nhóm quyền -> 400")
    r = qt.post("/api/nguoi-dung", json=dict(moi, mat_khau=MK, nhap_lai_mat_khau=MK))
    kiem(r.status_code == 200, "thêm người dùng đủ ô")
    u = next(x for x in qt.get("/api/cau-hinh").json()["nguoi_dung"] if x["id"] == r.json()["id"])
    kiem(u["ho_ten"] == "Nguyễn Văn Mới" and u["ma_tiep_thi"].startswith("UC"), "họ tên ghép + mã tiếp thị UCxxxx")
    kiem("ten_dang_nhap" not in nv1.get("/api/cau-hinh").json()["nguoi_dung"][0], "nhân viên không thấy chi tiết người dùng")
    r = qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "tah", "nhom_quyen_id": nhom["Nhân viên kinh doanh"],
                                         "bo_phan_id": phong["Team Bán lẻ"], "chuc_vu": "Nhân viên"})
    kiem(r.status_code == 200, "thêm người công ty kia vào VENTEK (giữ mật khẩu cũ)")
    kiem(len(tah.get("/api/toi").json()["cong_ty"]) == 2, "người làm 2 công ty thấy cả 2")
    qt.put(f"/api/nguoi-dung/{ids['nv2']}", json={"dang_dung": False})
    kiem(nv2.get("/api/khach").status_code == 403, "khoá -> mất quyền công ty ngay")
    qt.put(f"/api/nguoi-dung/{ids['nv2']}", json={"dang_dung": True})

    print("Nhóm quyền (Phân quyền)")
    ad = nhom[Q.NHOM_ADMIN]
    kiem(qt.put(f"/api/nhom-quyen/{ad}", json={"quyen": {}}).status_code == 400, "không sửa ô quyền Nhóm Admin")
    kiem(qt.delete(f"/api/nhom-quyen/{ad}").status_code == 400, "không xoá Nhóm Admin")
    kiem(qt.delete(f"/api/nhom-quyen/{nhom['Nhân viên kinh doanh']}").status_code == 409, "không xoá nhóm còn người")
    r = qt.post("/api/nhom-quyen", json={"ten": "Chỉ xem 2", "quyen": {"khach_hang": ["truy_cap", "sua", "bay_ba"]}})
    kiem(r.status_code == 200 and r.json()["canh_bao"] and r.json()["quyen"] == {"khach_hang": ["truy_cap", "sua"]},
         "nhóm tên 'chỉ xem' có quyền sửa -> cảnh báo; ô lạ bị bỏ")
    with db.phien() as s:
        nk = s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "nhom_quyen", NhatKy.doi_tuong_id == r.json()["id"])).all()
        kiem(any("+khach_hang.sua" in (n.sau or {}).get("thay_doi", []) for n in nk), "nhật ký ghi ô quyền bật / tắt")
    kiem(qt.put(f"/api/nhom-quyen/{nhom['Nhân viên kinh doanh']}", json={"cha_id": nhom["Nhân viên kinh doanh"]}
                ).status_code == 400, "không chọn chính mình làm nhóm cha")
    # Nhóm nhân sự: quản lý người dùng nhưng quyền khách nhỏ -> không được gán quyền lớn hơn mình.
    ns_nhom = qt.post("/api/nhom-quyen", json={"ten": "Nhân sự", "quyen": {
        "quan_ly_nguoi_dung": ["truy_cap", "them", "sua"], "quan_ly_quyen": ["truy_cap", "them", "sua"],
        "khach_hang": ["truy_cap", "them", "sua"], "cong_viec": ["truy_cap", "them", "sua"], "du_an": ["truy_cap"],
        "chien_dich": ["truy_cap"], "co_hoi": ["truy_cap", "them", "sua"],
        # 08/12/2026 Lượt 4A: nhóm Nhân viên kinh doanh có thêm quyền bán hàng -> nhóm Nhân sự cũng cần để "lớn hơn hoặc bằng"
        "san_pham": ["truy_cap"], "bao_gia": ["truy_cap", "them", "sua", "xoa"], "don_hang": ["truy_cap", "them", "sua"],
        # 08/12/2026 Lượt 5: nhóm Nhân viên kinh doanh có thêm quyền báo cáo -> nhóm Nhân sự cũng cần
        "bao_cao_nhan_vien": ["truy_cap"], "bao_cao_cong_viec": ["truy_cap"], "bao_cao_telesales": ["truy_cap"], "muc_tieu": ["truy_cap"]}}).json()["id"]
    r = qt.post("/api/nguoi-dung", json=dict(moi, ten_dang_nhap="nhansu", mat_khau=MK, nhap_lai_mat_khau=MK, nhom_quyen_id=ns_nhom))
    ns = vao("nhansu")
    kiem(ns.post("/api/nguoi-dung", json=dict(moi, ten_dang_nhap="nhansu2", mat_khau=MK, nhap_lai_mat_khau=MK,
                                              nhom_quyen_id=ad)).status_code == 403, "không gán người vào Nhóm Admin khi mình không là Admin")
    kiem(ns.post("/api/nguoi-dung", json=dict(moi, ten_dang_nhap="nhansu2", mat_khau=MK, nhap_lai_mat_khau=MK,
                                              nhom_quyen_id=nhom["Ban Giám Đốc"])).status_code == 403, "không gán nhóm quyền lớn hơn mình")
    kiem(ns.post("/api/nguoi-dung", json=dict(moi, ten_dang_nhap="nhansu2", mat_khau=MK, nhap_lai_mat_khau=MK,
                                              nhom_quyen_id=nhom["Nhân viên kinh doanh"])).status_code == 200, "gán nhóm nhỏ hơn được")
    kiem(ns.put(f"/api/nguoi-dung/{ids['qt']}", json={"mat_khau": "doimatkhau99"}).status_code == 403,
         "không đổi mật khẩu người có quyền lớn hơn (chống chiếm tài khoản)")
    kiem(ns.put(f"/api/nhom-quyen/{ns_nhom}", json={"quyen": {"khach_hang": ["truy_cap"]}}).status_code == 400,
         "không tự sửa quyền nhóm của mình")
    kiem(ns.post("/api/nhom-quyen", json={"ten": "Lớn", "quyen": {"khach_hang": ["truy_cap", "xem_tat_ca"]}}).status_code == 403,
         "không tạo nhóm có quyền lớn hơn mình")
    kiem(ns.post("/api/cai-dat/nguon", json={"ten": "x"}).status_code == 403, "không có Cài đặt CRM -> không sửa danh mục")
    kiem(ns.put(f"/api/nhom-quyen/{nhom['Ban Giám Đốc']}", json={"ten": "BGĐ bị đổi"}).status_code == 403,
         "không sửa nhóm có quyền lớn hơn mình")
    kiem(qt.put(f"/api/nhom-quyen/{ad}", json={"ten": "Admin 2"}).status_code == 400, "không đổi tên Nhóm Admin")

    print("Phòng ban")
    kiem(qt.put(f"/api/cai-dat/bo_phan/{phong['P. KINH DOANH']}", json={"cha_id": phong["Team Bán lẻ"]}).status_code == 400,
         "không chọn phòng con làm phòng trực thuộc (vòng lặp)")
    kiem(qt.delete(f"/api/cai-dat/bo_phan/{phong['P. KINH DOANH']}").status_code == 409, "không xoá phòng còn người / phòng con")
    r = qt.post("/api/cai-dat/bo_phan", json={"ten": "Team Dự án", "cha_id": phong["P. KINH DOANH"],
                                              "chuc_vu": ["Trưởng nhóm", "Nhân viên", "Nhân viên"], "truong_phong_id": ids["truongkd"]})
    kiem(r.status_code == 200 and r.json()["chuc_vu"] == ["Trưởng nhóm", "Nhân viên"], "thêm phòng con + chức vụ (bỏ trùng)")
    kiem(nv1.post("/api/cai-dat/bo_phan", json={"ten": "x"}).status_code == 403, "nhân viên không thêm phòng ban")
    kiem(qt.delete(f"/api/cai-dat/bo_phan/{r.json()['id']}").status_code == 200, "xoá phòng trống")

    print("Cho nghỉ việc")
    so = len(nv2.get("/api/khach", params={"cua_toi": True}).json()["khach"])
    kiem(qt.post(f"/api/nguoi-dung/{ids['nv2']}/nghi-viec", json={}).status_code == 400 and so > 0,
         "còn khách mà chưa chọn người nhận -> 400")
    r = qt.post(f"/api/nguoi-dung/{ids['nv2']}/nghi-viec", json={"nhan_id": ids["nv1"]})
    kiem(r.status_code == 200 and r.json()["so_khach_chuyen"] == so, f"chuyển hết {so} khách sang người nhận")
    kiem(nv2.get("/api/khach").status_code == 403, "người nghỉ mất quyền ngay")
    kiem(len(nv1.get("/api/khach", params={"cua_toi": True}).json()["khach"]) >= so, "người nhận thấy khách được chuyển")
    kiem(qt.post(f"/api/nguoi-dung/{ids['qt']}/nghi-viec", json={}).status_code == 400, "không tự cho mình nghỉ")

    print("Cấu hình hệ thống")
    kiem(qt.put("/api/quy-tac-ma", json={"ngan_ma_kh": "x"}).status_code == 400, "dấu ngăn lạ -> 400")
    qt.put("/api/quy-tac-ma", json={"tien_to_ma_kh": "VT", "ngan_ma_kh": "-"})
    r = qt.post("/api/khach", json={"ten": "Mã mới", "sdt": "0955555555", "truong_rieng": {"mang_ban_hang": "Bán lẻ"}})
    kiem(r.json()["ma_kh"].startswith("VT-"), "đổi quy tắc mã -> khách mới VT-2026-...")
    kiem(nv1.put("/api/quy-tac-ma", json={"ngan_ma_kh": "-"}).status_code == 403, "nhân viên không đổi quy tắc mã")
    toi = nv1.get("/api/toi").json()
    kiem(toi["nhom_quyen"] == "Nhân viên kinh doanh" and not toi["admin"] and "khach_hang" in toi["quyen"],
         "/api/toi trả nhóm quyền + ô quyền")

    print("Nâng cấp CSDL cũ (tự thêm cột)")
    from sqlalchemy import inspect, text
    db.dat_lai(f"sqlite:///{Path(TMP, 'cu.db').as_posix()}")
    db.tao_bang()
    with db.engine.begin() as c:
        c.execute(text("ALTER TABLE nguoi_dung DROP COLUMN ip_cuoi"))
    db.tao_bang()
    kiem("ip_cuoi" in {x["name"] for x in inspect(db.engine).get_columns("nguoi_dung")}, "khởi động tự thêm cột còn thiếu")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
