"""Test Lượt 1F (06/12/2026): nhập / xuất Excel khách hàng — CHỈ DỮ LIỆU GIẢ.

Tệp mẫu, xem trước, kiểm tra = chạy thử không ghi (dòng lỗi, trùng khách cũ, trùng trong tệp), nhập thật (mỗi dòng riêng,
dòng lỗi không làm hỏng dòng khác), ghi đè mặc định TẮT, giới hạn 2000 dòng / 5 MB, quyền Import / Download, xuất đúng cột +
bộ lọc + phạm vi xem, nhật ký.

Chạy: .venv\\Scripts\\python tests\\test_khach_luot1f.py
"""
import io
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_test_l1f_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'test.db').as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from openpyxl import Workbook, load_workbook  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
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
    with db.phien() as s:
        ven = mac_dinh.tao_cong_ty(s, "ventek", "VENTEK")
        for ten, ho_ten, nhom, phong in (("qt", "Quản Trị", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"),
                                         ("sa", "Sales Admin", "Sales Admin", "P. KINH DOANH"),
                                         ("nv1", "Nguyễn Văn A", "Nhân viên kinh doanh", "Team Bán lẻ"),
                                         ("nv2", "Trần Thị B", "Nhân viên kinh doanh", "Team Bán lẻ")):
            n = mac_dinh.tao_nguoi(s, ten, ho_ten, MK)
            nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ven.id, NhomQuyen.ten == nhom))
            bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ven.id, BoPhan.ten == phong))
            s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ven.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên"))


def vao(ten) -> TestClient:
    c = TestClient(app)
    c.headers["X-CRM"] = "1"
    assert c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": MK}).status_code == 200
    return c


def tep(dong: list[list], tieu_de=None) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(tieu_de or ["Mã KH", "Tên KH/DN *", "Số ĐT *", "Email", "Giới tính", "Sinh nhật / Ngày thành lập", "Nguồn",
                          "Mối quan hệ", "Lý do mối quan hệ", "Người phụ trách", "Nhóm khách hàng", "Người liên hệ - Tên",
                          "Người liên hệ - Số ĐT", "Cột lạ"])
    for r in dong:
        ws.append(r)
        for o in ws[ws.max_row]:
            if isinstance(o.value, str) and o.value.startswith("="):
                o.data_type = "s"  # chữ, không phải công thức
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def gui(c, noi_dung, ghi_de=False, chay_thu=True, ten="khach_gia.xlsx"):
    return c.post("/api/khach/nhap", files={"tep": (ten, noi_dung)},
                  data={"ghi_de": "true" if ghi_de else "false", "chay_thu": "true" if chay_thu else "false"})


def so_khach():
    with db.phien() as s:
        return s.scalar(select(func.count()).select_from(KhachHang).where(KhachHang.xoa_luc.is_(None)))


def main():
    chuan_bi()
    sa, nv1 = vao("sa"), vao("nv1")

    print("Quyền")
    kiem(nv1.get("/api/khach/nhap/mau").status_code == 403, "nhân viên không có quyền Import -> không tải được tệp mẫu")
    kiem(gui(nv1, tep([["", "X", "0911000001"]])).status_code == 403, "nhân viên không nhập được")
    kiem(nv1.get("/api/khach/xuat").status_code == 403, "nhân viên không có quyền Download -> không xuất được")

    print("Tệp mẫu")
    r = sa.get("/api/khach/nhap/mau")
    kiem(r.status_code == 200 and "spreadsheet" in r.headers["content-type"], "Sales Admin tải tệp mẫu .xlsx")
    wb = load_workbook(io.BytesIO(r.content))
    td = [c.value for c in wb.worksheets[0][1]]
    kiem(td[:3] == ["Mã KH", "Tên KH/DN *", "Số ĐT *"] and "Hướng dẫn" in wb.sheetnames, "tệp mẫu có cột + * bắt buộc + sheet Hướng dẫn")
    kiem(wb.worksheets[0].max_row == 1 or all(c.value is None for c in wb.worksheets[0][2]), "tệp mẫu không có dòng khách mẫu (tránh nhập nhầm)")
    kiem(gui(sa, r.content).json()["tong"] == 0, "nhập lại tệp mẫu trống -> 0 dòng")

    print("Xem trước")
    du_lieu = [
        ["", "Khách Một", "0911000001", "mot@vd.vn", "Nam", "25/12/1990", "Facebook / Fanpage, Zalo OA", "", "", "", "Tiệm rửa xe", "Anh Lâm", "0911000091", "bỏ"],
        ["", "Khách Hai", 911000002, "", "nữ", datetime(1995, 3, 8), "", "Khách hàng tiềm năng", "", "nv2", "", "", "", ""],
        ["", "Thiếu SĐT", "", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Sai ngày", "0911000004", "", "", "31/02/2020", "", "", "", "", "", "", "", ""],
        ["", "Nguồn lạ", "0911000005", "", "", "", "Nguồn không có", "", "", "", "", "", "", ""],
        ["", "Trùng trong tệp", "+84 911 000 001", "", "", "", "", "", "", "", "", "", "", ""],
        ["", "Thất bại thiếu lý do", "0911000007", "", "", "", "", "Thất bại", "", "", "", "", "", ""],
        ["", "Thất bại có lý do", "0911000008", "", "", "", "", "Thất bại", "Chọn đối thủ", "", "", "", "", ""],
        ["", "Email sai", "0911000009", "khong-phai-email", "", "", "", "", "", "", "", "", "", ""],
        ["", "Phụ trách lạ", "0911000010", "", "", "", "", "", "", "khong_co_ai", "", "", "", ""],
        ["", "=CMD()", "0911000011", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    noi = tep(du_lieu)
    r = sa.post("/api/khach/nhap/xem-truoc", files={"tep": ("khach_gia.xlsx", noi)})
    d = r.json()
    kiem(r.status_code == 200 and d["so_dong"] == 11, "xem trước: đếm 11 dòng")
    nhan = {c["tieu_de"]: c["nhan"] for c in d["cot"]}
    kiem(nhan["Số ĐT *"] == "Số ĐT" and nhan["Cột lạ"] is None, "nhận đúng cột, cột lạ -> bỏ qua")
    kiem(d["dong"][1]["o"][2] == "911000002" and d["dong"][1]["o"][5] == "08/03/1995", "xem trước hiện số + ngày dễ đọc")

    print("Kiểm tra = chạy thử không ghi")
    truoc = so_khach()
    d = gui(sa, noi).json()
    kiem(d["chay_thu"] and so_khach() == truoc, "chạy thử không tạo khách nào")
    kiem(d["so_them"] == 4, f"chạy thử: 4 dòng sẽ thêm (được {d['so_them']})")
    loi = {x["dong"]: x["loi"] for x in d["loi"]}
    kiem(set(loi) == {4, 5, 6, 8, 10, 11}, f"đúng 6 dòng lỗi (được {sorted(loi)})")
    kiem("số điện thoại" in loi.get(4, "").lower(), "thiếu SĐT -> lỗi")
    kiem("ngày" in loi.get(5, ""), "ngày sai -> lỗi")
    kiem("Nguồn không có" in loi.get(6, ""), "nguồn không có trong Cài đặt -> lỗi (không tự tạo)")
    kiem("lý do" in loi.get(8, ""), "Thất bại thiếu lý do -> lỗi")
    kiem("Email" in loi.get(10, ""), "email sai -> lỗi")
    kiem("khong_co_ai" in loi.get(11, ""), "người phụ trách không có -> lỗi")
    kiem([(x["dong"], x["dong_dau"]) for x in d["trung_tep"]] == [(7, 2)], "trùng trong tệp: dòng 7 trùng SĐT dòng 2")
    with db.phien() as s:
        kiem(s.scalar(select(NhatKy).where(NhatKy.hanh_dong == "nhap_excel")) is None, "chạy thử không ghi nhật ký nhập")

    print("Nhập thật")
    d = gui(sa, noi, chay_thu=False).json()
    kiem(not d["chay_thu"] and d["so_them"] == 4 and d["so_loi"] == 6, "nhập thật: 4 thêm, 6 lỗi (dòng lỗi không làm hỏng dòng khác)")
    kiem(so_khach() == truoc + 4, "đúng 4 khách mới trong CSDL")
    with db.phien() as s:
        k1 = s.scalar(select(KhachHang).where(KhachHang.sdt == "0911000001"))
        k2 = s.scalar(select(KhachHang).where(KhachHang.sdt == "0911000002"))
        k8 = s.scalar(select(KhachHang).where(KhachHang.sdt == "0911000008"))
        k11 = s.scalar(select(KhachHang).where(KhachHang.sdt == "0911000011"))
        from app.models import GiaiDoan, KhachNguon, NguoiDung, NguoiLienHe
        gd = {g.id: g.ten for g in s.scalars(select(GiaiDoan))}
        nv2 = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == "nv2"))
        kiem(k1.gioi_tinh == "nam" and k1.ngay_sinh == "1990-12-25" and k1.email == "mot@vd.vn", "ô giới tính / ngày / email đúng")
        kiem(s.scalar(select(func.count()).select_from(KhachNguon).where(KhachNguon.khach_id == k1.id)) == 2, "2 nguồn (cách nhau dấu phẩy)")
        lh = s.scalar(select(NguoiLienHe).where(NguoiLienHe.khach_id == k1.id))
        kiem(lh is not None and lh.ten == "Anh Lâm" and lh.sdt == "0911000091", "người liên hệ được tạo")
        kiem(k2.gioi_tinh == "nu" and k2.ngay_sinh == "1995-03-08", "SĐT kiểu số (mất số 0) + ô ngày Excel vẫn đúng")
        kiem(k2.phu_trach_id == nv2.id and gd[k2.giai_doan_id] == "Khách hàng tiềm năng", "người phụ trách theo tên đăng nhập + mối quan hệ")
        kiem(k2.lien_he_cuoi is None, "nhập không tính là đã liên hệ")
        kiem(gd[k8.giai_doan_id] == "Thất bại" and k8.ly_do_giai_doan == "Chọn đối thủ", "mối quan hệ cần lý do + có lý do -> nhập được")
        kiem(k11.ten == "=CMD()", "tên bắt đầu bằng = vẫn lưu nguyên chữ")
        kiem(s.scalar(select(TraoDoi).where(TraoDoi.khach_id == k1.id, TraoDoi.noi_dung.like("%nhập từ Excel%"))) is not None,
             "trao đổi ghi 'nhập từ Excel'")
        nk = s.scalar(select(NhatKy).where(NhatKy.hanh_dong == "nhap_excel"))
        kiem(nk is not None and nk.sau["them"] == 4 and nk.sau["ten_tep"] == "khach_gia.xlsx", "nhật ký: ai nhập, tệp gì, bao nhiêu")
        ma1 = k1.ma_kh

    print("Trùng khách cũ / ghi đè")
    lai = tep([["", "Khách Một ĐỔI TÊN", "0911000001", "", "", "", "Tổng đài", "", "", "", "", "Chị Mai", "0911000092", ""],
               [ma1, "", "", "", "Khác", "", "", "", "", "", "", "", "", ""],
               ["", "Trùng email", "0911000020", "mot@vd.vn", "", "", "", "", "", "", "", "", "", ""],
               ["", "Trùng SĐT người liên hệ", "0911000091", "", "", "", "", "", "", "", "", "", "", ""],
               ["KH/2020/999999", "Mã không có", "0911000021", "", "", "", "", "", "", "", "", "", "", ""]])
    d = gui(sa, lai).json()
    kiem(d["so_them"] == 0 and d["so_ghi_de"] == 0, "ghi đè TẮT (mặc định): không thêm / không sửa")
    tc = {x["dong"]: x for x in d["trung_cu"]}
    kiem(set(tc) == {2, 4, 5}, f"3 dòng trùng khách cũ (được {sorted(tc)})")
    kiem([(x["dong"], x["dong_dau"]) for x in d["trung_tep"]] == [(3, 2)], "dòng Mã KH cùng khách với dòng trên -> trùng trong tệp")
    kiem(tc[2]["ma_kh"] == ma1 and tc[2]["phu_trach"] == "Sales Admin", "báo trùng: mã khách + người phụ trách")
    kiem(any("Không có khách mã" in x["loi"] for x in d["loi"]), "Mã KH không có -> lỗi")
    d = gui(sa, lai, ghi_de=True, chay_thu=False).json()
    kiem(d["so_ghi_de"] == 1, f"ghi đè BẬT: dòng trùng SĐT được cập nhật (được {d['so_ghi_de']})")
    kiem(any(x["dong"] == 3 for x in d["trung_tep"]), "dòng Mã KH cùng khách với dòng trên -> trùng trong tệp")
    kiem({x["dong"] for x in d["trung_cu"]} == {4, 5}, "trùng email / SĐT người liên hệ: không ghi đè, chỉ báo")
    with db.phien() as s:
        k1 = s.scalar(select(KhachHang).where(KhachHang.sdt == "0911000001"))
        kiem(k1.ten == "Khách Một ĐỔI TÊN" and k1.email == "mot@vd.vn" and k1.ngay_sinh == "1990-12-25",
             "ghi đè: ô có chữ được sửa, ô trống giữ nguyên")
        kiem(s.scalar(select(func.count()).select_from(KhachNguon).where(KhachNguon.khach_id == k1.id)) == 3, "ghi đè: nguồn được THÊM, không thay")
        kiem(s.scalar(select(func.count()).select_from(NguoiLienHe).where(NguoiLienHe.khach_id == k1.id)) == 2, "ghi đè: người liên hệ được THÊM")
    nv1_ghi_de = gui(nv1, lai, ghi_de=True)
    kiem(nv1_ghi_de.status_code == 403, "nhân viên vẫn không nhập được dù ghi đè")

    print("Giới hạn")
    kiem(sa.post("/api/khach/nhap", files={"tep": ("x.xlsx", b"khong phai excel")}).status_code == 400, "tệp hỏng -> 400")
    kiem(sa.post("/api/khach/nhap", files={"tep": ("x.csv", b"a,b")}).status_code == 400, "tệp .csv -> 400 (báo lưu thành .xlsx)")
    kiem(sa.post("/api/khach/nhap", files={"tep": ("x.xlsx", b"0" * (5 * 1024 * 1024 + 10))}).status_code == 400, "tệp > 5 MB -> 400")
    nhieu = tep([["", f"K{i}", f"09120{i:05d}"] for i in range(2001)])
    r = sa.post("/api/khach/nhap", files={"tep": ("x.xlsx", nhieu)})
    kiem(r.status_code == 400 and "2000" in r.json()["detail"], "2001 dòng -> 400")
    r = gui(sa, tep([["", "Không có cột SĐT"]], tieu_de=["Mã KH", "Tên KH/DN"]))
    kiem(r.status_code == 400 and "Số ĐT" in r.json()["detail"], "thiếu cột bắt buộc -> 400")
    du = tep([["", f"Lô {i}", f"09130{i:05d}"] for i in range(2000)])
    t0 = datetime.now()
    d = gui(sa, du).json()
    giay = (datetime.now() - t0).total_seconds()
    kiem(d["so_them"] == 2000, f"chạy thử 2000 dòng được ({giay:.1f} giây)")
    kiem(giay < 120, "2000 dòng dưới 2 phút")

    print("Xuất")
    r = sa.get("/api/khach/xuat?cot=ma_kh,ten,sdt,giai_doan_id,phu_trach_id,ngay_sinh,cot_la&q=Khách")
    kiem(r.status_code == 200 and "attachment" in r.headers.get("content-disposition", ""), "xuất trả tệp tải về")
    ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
    hang = [[c.value for c in row] for row in ws.iter_rows()]
    kiem(hang[0] == ["Mã", "Tên KH/DN", "Số ĐT", "Mối quan hệ", "Người phụ trách", "Sinh nhật / Ngày thành lập"],
         f"đúng cột đã chọn, bỏ cột lạ, tên theo Định nghĩa dữ liệu ({hang[0]})")
    kiem(sorted(x[1] for x in hang[1:]) == ["Khách Hai", "Khách Một ĐỔI TÊN"], "đúng bộ lọc đang áp (tìm 'Khách')")
    hai = next(x for x in hang[1:] if x[1] == "Khách Hai")
    kiem(hai[2] == "0911000002" and hai[3] == "Khách hàng tiềm năng" and hai[4] == "Trần Thị B" and hai[5] == "08/03/1995",
         "giá trị dễ đọc (tên mối quan hệ, tên người, ngày/tháng/năm)")
    r = sa.get("/api/khach/xuat?cot=ten&q=CMD")
    ten = load_workbook(io.BytesIO(r.content)).worksheets[0]["A2"]
    kiem(ten.data_type == "s" and str(ten.value).startswith("'="), "chữ bắt đầu bằng = không thành công thức Excel")
    with db.phien() as s:
        nk = s.scalars(select(NhatKy).where(NhatKy.hanh_dong == "xuat_excel").order_by(NhatKy.id)).all()
        kiem(len(nk) == 2 and nk[0].sau["so_dong"] == 2 and nk[0].sau["loc"].get("q") == "Khách", "nhật ký xuất: ai, bao nhiêu dòng, lọc gì")
    # Phạm vi xem: Trưởng nhóm có quyền Download (Quản trị cấp) chỉ xuất được khách mình được xem.
    with db.phien() as s:
        nq = s.scalar(select(NhomQuyen).where(NhomQuyen.ten == "Nhân viên kinh doanh"))
        nq.quyen = dict(nq.quyen, download_khach=["truy_cap"])
    nv1 = vao("nv1")
    nv1.post("/api/khach", json={"ten": "Của nv1", "sdt": "0914000001"})
    ws = load_workbook(io.BytesIO(nv1.get("/api/khach/xuat?cot=ten").content)).worksheets[0]
    kiem([c.value for c in ws["A"]][1:] == ["Của nv1"], "nhân viên có quyền Download chỉ xuất khách mình được xem")

    print()
    print(f"{'XONG — tất cả qua' if not LOI else f'CÓ {len(LOI)} LỖI'}")
    sys.exit(1 if LOI else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
