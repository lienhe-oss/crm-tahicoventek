"""Test Lượt 4A (08/12/2026): quyền bán hàng, danh mục bán hàng (cây nhóm, trùng tên, xoá đang dùng = ẩn), sản phẩm
(thêm / sửa / xoá / khôi phục, trùng mã, giá mua theo quyền "Lợi nhuận ĐH", bỏ HTML thô, lọc / tab), ảnh, nhập / xuất Excel.

Chạy: .venv\\Scripts\\python tests\\test_san_pham_luot4a.py
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l4a_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
os.environ["CRM_THU_HOI_TU_DONG"] = "0"
os.environ["CRM_NHAC_TU_DONG"] = "0"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, SanPham, ThanhVien  # noqa: E402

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
    import io

    import openpyxl
    chuan_bi()
    sa, tp, nv1, nv2, kt = (vao(x) for x in ("sa", "tp", "nv1", "nv2", "kt"))
    ch = sa.get("/api/cau-hinh").json()

    print("Quyền + danh mục mặc định")
    ma_dong = [d["ma"] for d in ch["bang_quyen"]["dong"]]
    kiem(ma_dong.index("ban_hang") < ma_dong.index("bao_gia") < ma_dong.index("don_hang") < ma_dong.index("dung_chung") < ma_dong.index("san_pham")
         < ma_dong.index("khach_hang"), "bảng quyền: Bán hàng (Báo giá, Đơn hàng bán…) rồi Dùng chung (Sản phẩm, Khách hàng) đúng thứ tự")
    dh = next(d for d in ch["bang_quyen"]["dong"] if d["ma"] == "don_hang")
    kiem(dh["cot"] == ["truy_cap", "them", "sua", "xoa", "duyet", "thanh_toan", "xem_tat_ca"], "Đơn hàng bán có đủ 7 ô (Duyệt + Thanh toán)")
    for m, n in (("nhom_san_pham", 4), ("don_vi_tinh", 12), ("xuat_xu", 10), ("nguon_don", 8), ("hinh_thuc_tt", 3), ("thuong_hieu", 0)):
        kiem(len(ch[m]) == n, f"danh mục {m}: {len(ch[m])} mục mặc định")
    kiem(not any(x["ten"] in ("Toyota", "Kiotool") for x in ch["xuat_xu"]) and not any(x["ten"] == "Đài Loan" for x in ch["don_vi_tinh"]),
         "xuất xứ chỉ là quốc gia, đơn vị không có tên nước")
    kiem(len({x["ten"] for x in ch["hinh_thuc_tt"]}) == 3, "hình thức thanh toán không trùng nghĩa")

    print("Danh mục: cây nhóm, trùng tên")
    hc = next(x for x in ch["nhom_san_pham"] if x["ten"] == "Hoá chất")
    r = sa.post("/api/cai-dat/nhom_san_pham", json={"ten": "Rửa xe", "cha_id": hc["id"]})
    kiem(r.status_code == 200 and r.json()["cha_id"] == hc["id"], "thêm nhóm con")
    con = r.json()
    kiem(sa.put(f"/api/cai-dat/nhom_san_pham/{hc['id']}", json={"cha_id": con["id"]}).status_code == 400, "không cho nhóm cha là nhóm con của nó (vòng)")
    kiem(sa.post("/api/cai-dat/xuat_xu", json={"ten": "việt nam"}).status_code == 400, "trùng tên (không phân biệt hoa thường) -> 400")
    kiem(sa.post("/api/cai-dat/thuong_hieu", json={"ten": "VENTEK"}).status_code == 200, "thêm thương hiệu")
    kiem(nv1.post("/api/cai-dat/thuong_hieu", json={"ten": "X"}).status_code == 403, "nhân viên không sửa danh mục")
    ch = sa.get("/api/cau-hinh").json()
    th = ch["thuong_hieu"][0]["id"]
    can = next(x["id"] for x in ch["don_vi_tinh"] if x["ten"] == "Can")
    vn = next(x["id"] for x in ch["xuat_xu"] if x["ten"] == "Việt Nam")

    print("Sản phẩm: thêm / sửa / trùng mã / quyền")
    d = {"ma": "VTK-01", "ten": "Dung dịch rửa xe 20L", "nhom_id": con["id"], "don_vi_id": can, "thuong_hieu_id": th, "xuat_xu_id": vn,
         "mo_ta_ngan": "<ul><li style='x'>Can 20 lít</li><li>Bọt dày</li></ul>", "gia_le": "450.000", "gia_buon": 400000, "gia_mua": 250000, "vat": 8}
    r = sa.post("/api/san-pham", json=d)
    kiem(r.status_code == 200, f"Sales Admin thêm sản phẩm ({r.status_code} {r.text[:100]})")
    sp = r.json()
    kiem(sp["gia_le"] == 450000 and sp["vat"] == 8, "giá dạng '450.000' đọc đúng")
    kiem("<" not in sp["mo_ta_ngan"] and "Can 20 lít" in sp["mo_ta_ngan"] and "Bọt dày" in sp["mo_ta_ngan"], f"bỏ mã HTML thô ({sp['mo_ta_ngan']!r})")
    kiem("gia_mua" not in sp, "Sales Admin (không có Lợi nhuận ĐH) không thấy giá mua")
    with db.phien() as s:
        kiem(s.get(SanPham, sp["id"]).gia_mua == 0, "người không thấy giá mua thì cũng không ghi được giá mua")
    r = kt.put(f"/api/san-pham/{sp['id']}", json={"gia_mua": 250000})
    kiem(r.status_code == 200 and r.json()["gia_mua"] == 250000, "Kế toán (có Lợi nhuận ĐH) thấy + sửa giá mua")
    kiem(sa.post("/api/san-pham", json={"ma": "vtk-01", "ten": "Trùng"}).status_code == 400, "trùng mã (không phân biệt hoa thường) -> 400")
    kiem(sa.post("/api/san-pham", json={"ma": "", "ten": "Không mã"}).status_code == 400, "thiếu mã -> 400")
    kiem(sa.post("/api/san-pham", json={"ma": "A2", "ten": "x", "vat": 150}).status_code == 400, "VAT > 100 -> 400")
    kiem(sa.post("/api/san-pham", json={"ma": "A2", "ten": "x", "gia_le": "abc"}).status_code == 400, "giá chữ -> 400")
    kiem(sa.post("/api/san-pham", json={"ma": "A2", "ten": "x", "don_vi_id": 99999}).status_code == 400, "đơn vị không có -> 400")
    kiem(nv1.post("/api/san-pham", json={"ma": "NV", "ten": "x"}).status_code == 403, "nhân viên KD không thêm sản phẩm")
    kiem(nv1.get(f"/api/san-pham/{sp['id']}").status_code == 200, "nhân viên KD xem được sản phẩm")
    r2 = sa.post("/api/san-pham", json={"ma": "PK-01", "ten": "Khăn lau", "nhom_id": next(x["id"] for x in ch["nhom_san_pham"] if x["ten"] == "Phụ kiện"),
                                        "gia_le": 50000, "ngung_ban": True}).json()
    sa.post("/api/san-pham", json={"ma": "HC-02", "ten": "Dung dịch phủ bóng", "nhom_id": hc["id"], "gia_le": 300000})

    print("Danh sách / lọc / tab")
    ds = lambda c, **L: c.get("/api/san-pham", params=L).json()  # noqa: E731
    kiem(ds(sa)["tong"] == 3 and ds(sa)["dem"]["tat_ca"] == 3, "3 sản phẩm")
    kiem({x["ma"] for x in ds(sa, nhom_id=hc["id"])["san_pham"]} == {"VTK-01", "HC-02"}, "lọc nhóm cha lấy cả nhóm con")
    kiem([x["ma"] for x in ds(sa, tab="ngung_ban")["san_pham"]] == ["PK-01"], "tab Ngừng bán")
    kiem(ds(sa, tab="moi")["tong"] == 3, "tab Mới (30 ngày)")
    kiem([x["ma"] for x in ds(sa, q="phủ")["san_pham"]] == ["HC-02"], "tìm theo tên")
    kiem([x["ma"] for x in ds(sa, q="vtk")["san_pham"]] == ["VTK-01"], "tìm theo mã")
    kiem(sa.delete(f"/api/san-pham/{r2['id']}").status_code == 200 and ds(sa)["tong"] == 2 and ds(sa, tab="da_xoa")["tong"] == 1, "xoá -> tab Đã xoá")
    kiem(sa.post("/api/san-pham", json={"ma": "PK-01", "ten": "Khăn mới"}).status_code == 200, "mã của sản phẩm đã xoá dùng lại được")
    kiem(sa.post(f"/api/san-pham/{r2['id']}/khoi-phuc").status_code == 409, "khôi phục khi mã đã bị dùng -> 409 (báo rõ)")
    r = sa.delete(f"/api/cai-dat/don_vi_tinh/{can}")
    kiem(r.status_code == 200 and r.json().get("an"), "xoá đơn vị đang dùng -> chỉ ẩn")

    print("Ảnh")
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
    kiem(sa.post(f"/api/san-pham/{sp['id']}/anh", files={"tep": ("a.exe", b"MZ")}).status_code == 400, "ảnh .exe -> 400")
    r = sa.post(f"/api/san-pham/{sp['id']}/anh", files={"tep": ("anh.png", png)})
    kiem(r.status_code == 200 and r.json()["co_anh"], "tải ảnh lên")
    r = nv1.get(f"/api/san-pham/{sp['id']}/anh")
    kiem(r.status_code == 200 and r.content == png and r.headers["content-type"] == "image/png", "xem ảnh")

    print("Excel")
    r = kt.get("/api/san-pham/mau-nhap")
    ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
    kiem(r.status_code == 200 and ws.cell(1, 1).value == "Mã sản phẩm (*)" and "Giá mua" in [c.value for c in ws[1]], "tệp mẫu (Kế toán có cột Giá mua)")
    kiem("Giá mua" not in [c.value for c in openpyxl.load_workbook(io.BytesIO(sa.get("/api/san-pham/mau-nhap").content)).active[1]],
         "tệp mẫu Sales Admin không có cột Giá mua")
    wb = openpyxl.Workbook()
    w = wb.active
    w.append(["Mã sản phẩm (*)", "Tên sản phẩm (*)", "Nhóm sản phẩm", "Đơn vị tính", "Thương hiệu", "Giá bán lẻ", "VAT (%)", "Mô tả ngắn"])
    w.append(["N-1", "Nhập 1", "Hoá chất", "Chai", "VENTEK", "120.000", 8, "<p>Mô tả&nbsp;web</p>"])
    w.append(["N-2", "Nhập 2", "Nhóm lạ", "Chai", "", 90000, "", ""])
    w.append(["VTK-01", "Đổi tên qua Excel", "", "", "", 460000, 8, ""])
    w.append(["N-1", "Lặp", "", "", "", 1, "", ""])
    w.append(["", "Thiếu mã", "", "", "", 1, "", ""])
    b = io.BytesIO()
    wb.save(b)
    gui = lambda c, **f: c.post("/api/san-pham/nhap", files={"tep": ("sp.xlsx", b.getvalue())}, data={k: str(v).lower() for k, v in f.items()})  # noqa: E731
    r = gui(sa, chay_thu=True)
    k = r.json()
    kiem(r.status_code == 200 and k["them"] == 1 and len(k["bo_qua"]) == 1 and len(k["loi"]) == 3, f"chạy thử: 1 thêm, 1 trùng bỏ qua, 3 lỗi ({k})")
    kiem(ds(sa)["tong"] == 3, "chạy thử không ghi")
    r = gui(sa, chay_thu=False, them_danh_muc=True, cap_nhat=True)
    k = r.json()
    kiem(k["them"] == 2 and k["cap_nhat"] == 1 and k["dm_moi"] == {"nhom": ["Nhóm lạ"]}, f"nhập thật: thêm 2, cập nhật 1, tự thêm nhóm 'Nhóm lạ' ({k})")
    n1 = next(x for x in ds(sa, q="N-1")["san_pham"])
    kiem(n1["gia_le"] == 120000 and n1["mo_ta_ngan"] == "Mô tả web", f"giá + mô tả sạch ({n1['mo_ta_ngan']!r})")
    kiem(sa.get(f"/api/san-pham/{sp['id']}").json()["ten"] == "Đổi tên qua Excel", "cập nhật theo mã")
    kiem(nv1.post("/api/san-pham/nhap", files={"tep": ("sp.xlsx", b.getvalue())}).status_code == 403, "nhân viên không nhập Excel")
    r = kt.get("/api/san-pham/xuat")
    w = openpyxl.load_workbook(io.BytesIO(r.content)).active
    dong = [x for x in w.iter_rows(values_only=True) if any(x)]
    kiem(r.status_code == 200 and len(dong) == 6 and "Giá mua" in dong[0], f"Kế toán tải Excel ({len(dong) - 1} sản phẩm)")
    kiem(sa.get("/api/san-pham/xuat").status_code == 200, "Sales Admin có Download sản phẩm")
    kiem(nv1.get("/api/san-pham/xuat").status_code == 403, "nhân viên KD không tải Excel sản phẩm")


if __name__ == "__main__":
    main()
    print()
    if LOI:
        print(f"CÓ {len(LOI)} LỖI: {LOI}")
        sys.exit(1)
    print("XONG — tất cả qua")
