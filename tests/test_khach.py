"""Test đợt 1: đăng nhập, quyền xem theo vai trò, chống trùng SĐT, Hộp chờ, gộp, giai đoạn, nhật ký, 2 công ty tách riêng.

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

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, ThanhVien  # noqa: E402

MK = "matkhau123"
LOI = []


def kiem(dk, ten):
    print(("  OK  " if dk else "  SAI ") + ten)
    if not dk:
        LOI.append(ten)


def chuan_bi():
    db.tao_bang()
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        tah = mac_dinh.tao_cong_ty(s, "tahico", "TAHICO")
        kd = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == "Kinh doanh"))
        tmdt = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == "Thương mại điện tử"))
        ds = {"qt": ("quan_tri", None), "truong": ("truong_bo_phan", kd.id), "nv1": ("nhan_vien", kd.id),
              "nv2": ("nhan_vien", kd.id), "nv3": ("nhan_vien", tmdt.id), "kho": ("ke_toan_kho", None)}
        ids = {}
        for ten, (vt, bp) in ds.items():
            n = mac_dinh.tao_nguoi(s, ten, ten.upper(), MK)
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, vai_tro=vt, bo_phan_id=bp))
            ids[ten] = n.id
        n = mac_dinh.tao_nguoi(s, "tah", "TAH", MK)
        s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=tah.id, vai_tro="quan_tri"))
        ids["tah"] = n.id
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
    qt, truong, nv1, nv2, nv3, kho, tah = (vao(t) for t in ("qt", "truong", "nv1", "nv2", "nv3", "kho", "tah"))
    ch = qt.get("/api/cau-hinh").json()
    gd = {g["ten"]: g["id"] for g in ch["giai_doan"]}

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
    kiem(a["ma_kh"].startswith("KH-") and a["ma_kh"].endswith("000001"), "mã khách tự sinh")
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
    kiem(truong.get("/api/khach").json()["tong"] == 2, "trưởng bộ phận thấy khách cả bộ phận (không thấy bộ phận khác)")
    kiem(qt.get("/api/khach").json()["tong"] == 3, "quản trị thấy hết")
    kiem(kho.get("/api/khach").status_code == 403, "kế toán / kho chưa xem khách")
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

    print("Người dùng")
    kiem(qt.put(f"/api/nguoi-dung/{ids['qt']}", json={"vai_tro": "nhan_vien"}).status_code == 400, "không tự bỏ quyền QT")
    kiem(qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "moi", "ho_ten": "Mới", "mat_khau": "123"}).status_code == 400,
         "mật khẩu < 8 ký tự -> 400")
    r = qt.post("/api/nguoi-dung", json={"ten_dang_nhap": "tah", "vai_tro": "nhan_vien"})
    kiem(r.status_code == 200, "thêm người công ty kia vào VENTEK (giữ mật khẩu cũ)")
    kiem(len(tah.get("/api/toi").json()["cong_ty"]) == 2, "người làm 2 công ty thấy cả 2")
    qt.put(f"/api/nguoi-dung/{ids['nv2']}", json={"dang_dung": False})
    kiem(nv2.get("/api/khach").status_code == 403, "nghỉ việc -> mất quyền công ty ngay")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    main()
