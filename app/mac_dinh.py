"""Dữ liệu mặc định khi tạo công ty mới + lệnh tạo tài khoản Quản trị đầu tiên.

Chạy:  .venv\\Scripts\\python -m app.mac_dinh --cong-ty ventek "VENTEK" --cong-ty tahico "TAHICO" --quan-tri duy "Lê Bá Duy"
(mật khẩu hỏi khi chạy, không gõ trên dòng lệnh để khỏi lưu vào lịch sử lệnh).
"""
import argparse
import getpass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import db
from . import quyen as Q
from .bao_mat import bam_mat_khau, kiem_do_manh
from .models import BoPhan, CongTy, GiaiDoan, MauTraoDoi, MoHinhKhach, NguoiDung, NguonKhach, NhomKhach, ThanhVien

# 9 giai đoạn + định nghĩa TAHICO đang dùng trên Getfly (khảo sát 03/11/2026), màu tự chọn.
# 05/12/2026 Lượt 1: thêm Số ngày đừng quên; Ngoài tệp / Không hợp lệ bắt buộc lý do. (tên, định nghĩa, màu, mặc định, lý do, đừng quên)
GIAI_DOAN = [
    ("Mới tiếp nhận", "Hồ sơ mới tạo / mới được giao, chưa xử lý. Chuyển sang 'Đang xác định nhu cầu' khi có tương tác "
     "hợp lệ đầu tiên.", "#0ea5e9", True, False, 3),
    ("Đang xác định nhu cầu", "Đã tiếp cận nhưng chưa đủ thông tin để biết là khách bán lẻ hay dự án / đại lý.",
     "#f59e0b", False, False, 60),
    ("Khách hàng mục tiêu", "Đúng người, đúng tệp (tiệm rửa xe, garage, car care, doanh nghiệp, chủ xe) nhưng chưa có nhu "
     "cầu mua cụ thể.", "#f97316", False, False, 14),
    ("Khách hàng tiềm năng", "Đúng tệp, có nhu cầu hoặc khả năng mua có căn cứ, chưa giao dịch.", "#e11d48", False, False, 7),
    ("Khách hàng", "Đã có ít nhất 1 đơn hàng / hợp đồng / giao dịch hợp lệ.", "#16a34a", False, False, 90),
    ("Ngoài tệp mục tiêu", "Hồ sơ thật nhưng ngoài nhóm khách công ty phục vụ.", "#64748b", False, True, 120),
    ("Dữ liệu không hợp lệ", "Dữ liệu giả, spam, không xác định được người thật.", "#94a3b8", False, True, 365),
    ("Thất bại", "Khách từ chối, chọn đối thủ, dự án huỷ — BẮT BUỘC ghi lý do.", "#7f1d1d", False, True, None),
]
# Khách phần lớn đến từ online (Duy 03/11/2026).
NGUON = ["Facebook / Fanpage", "Zalo OA", "Zalo cá nhân", "TikTok", "YouTube", "Shopee", "Website", "Tổng đài",
         "Khách giới thiệu", "Sale tự tìm", "Khác"]
NHOM = ["Cá nhân / chủ xe", "Tiệm rửa xe", "Garage / car care", "Đại lý", "Doanh nghiệp"]
# 05/12/2026 Lượt 0: cây phòng ban như Getfly TAHICO rút gọn (xem bù A2) — tạm; Quản trị tự sửa trong Cài đặt → Phòng ban. (tên, phòng cha)
BO_PHAN = [("BAN GIÁM ĐỐC", None), ("P. KINH DOANH", "BAN GIÁM ĐỐC"), ("Team Bán lẻ", "P. KINH DOANH"),
           ("Team Thương mại điện tử", "P. KINH DOANH"), ("Team CSKH", "P. KINH DOANH"), ("P. MARKETING", "BAN GIÁM ĐỐC"),
           ("P. KẾ TOÁN", "BAN GIÁM ĐỐC"), ("KHO - VẬN", "BAN GIÁM ĐỐC"), ("P. KỸ THUẬT", "BAN GIÁM ĐỐC"),
           ("P. HÀNH CHÍNH NHÂN SỰ", "BAN GIÁM ĐỐC")]
CHUC_VU = ["Giám đốc", "Trưởng phòng", "Trưởng nhóm", "Nhân viên"]
MO_HINH = ["Cá nhân", "Tiệm / cửa hàng", "Doanh nghiệp", "Đại lý"]  # 05/12/2026 Lượt 1 (thay "Loại khách" cố định)
MAU_TRAO_DOI = [("Chăm sóc (mẫu chuẩn)", "1. Chân dung & Rào cản: \n2. Kế hoạch nuôi dưỡng & HẸN: ")]


def tao_cong_ty(s: Session, ma: str, ten: str, tien_to: str = "KH") -> CongTy:
    ct = s.scalar(select(CongTy).where(CongTy.ma == ma))
    if ct:
        return ct
    ct = CongTy(ma=ma, ten=ten, tien_to_ma_kh=tien_to)
    s.add(ct)
    s.flush()
    for i, (t, dn, mau, mac_dinh, ly_do, dung_quen) in enumerate(GIAI_DOAN):
        s.add(GiaiDoan(cong_ty_id=ct.id, ten=t, dinh_nghia=dn, mau=mau, thu_tu=i, mac_dinh=mac_dinh, can_ly_do=ly_do,
                       so_ngay_dung_quen=dung_quen))
    for i, t in enumerate(MO_HINH):
        s.add(MoHinhKhach(cong_ty_id=ct.id, ten=t, thu_tu=i))
    for i, t in enumerate(NGUON):
        s.add(NguonKhach(cong_ty_id=ct.id, ten=t, thu_tu=i))
    for i, t in enumerate(NHOM):
        s.add(NhomKhach(cong_ty_id=ct.id, ten=t, thu_tu=i))
    tao_phong_ban_mac_dinh(s, ct.id)
    Q.tao_nhom_mac_dinh(s, ct.id)
    for t, nd in MAU_TRAO_DOI:
        s.add(MauTraoDoi(cong_ty_id=ct.id, ten=t, noi_dung=nd))
    s.flush()
    _cong_viec_mac_dinh(s, ct.id)
    tao_quy_trinh_mau(s, ct.id)
    tao_ly_do_that_bai(s, ct.id)
    tao_danh_muc_ban_hang(s, ct.id)
    ct.muc_nang_cap = MUC_NANG_CAP  # công ty mới đã có đủ quyền mặc định mới nhất
    return ct


# 06/12/2026 Lượt 2A: danh mục công việc mặc định (Quản trị sửa trong Cài đặt).
LOAI_CONG_VIEC = [("Gọi điện", "goi_dien", "#2563eb"), ("Gặp khách", "gap_khach", "#0f766e"), ("Gửi báo giá", "bao_gia", "#7c3aed"),
                  ("Giao hàng", "giao_hang", "#d97706"), ("Lắp đặt", "lap_dat", "#db2777"), ("Bảo hành / sửa chữa", "bao_hanh", "#dc2626"),
                  ("Việc nội bộ", "noi_bo", "#64748b")]
MAU_TRA_LOI_CV = [("Đã xong", "Đã làm xong, nhờ anh/chị xác nhận."), ("Đang làm", "Đang làm, sẽ xong trước hạn."),
                  ("Cần thêm thông tin", "Cần thêm thông tin để làm tiếp: ")]


def _cong_viec_mac_dinh(s: Session, cong_ty_id: int):
    from .models import LoaiCongViec, MauTraLoiCV
    for i, (t, ma, mau) in enumerate(LOAI_CONG_VIEC):
        s.add(LoaiCongViec(cong_ty_id=cong_ty_id, ten=t, ma=ma, mau=mau, thu_tu=i))
    for t, nd in MAU_TRA_LOI_CV:
        s.add(MauTraLoiCV(cong_ty_id=cong_ty_id, ten=t, noi_dung=nd))
    s.flush()


def bo_sung_luot_2(s: Session):
    """CSDL cũ (tạo trước Lượt 2A): công ty chưa có loại công việc nào -> thêm danh mục mặc định + quyền "Công việc" cho
    các nhóm quyền MẶC ĐỊNH (theo tên) chưa có dòng này. Chạy 1 lần (lần sau công ty đã có loại công việc -> bỏ qua)."""
    from .models import LoaiCongViec, NhomQuyen
    mac = {ten: q for ten, _, _, _, q in Q.NHOM_MAC_DINH}
    for ct in s.scalars(select(CongTy)):
        if s.scalar(select(LoaiCongViec.id).where(LoaiCongViec.cong_ty_id == ct.id)):
            continue
        _cong_viec_mac_dinh(s, ct.id)
        for n in s.scalars(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct.id)):
            them = {k: v for k, v in (mac.get(n.ten) or {}).items() if k.startswith("cong_viec") and k not in (n.quyen or {})}
            if them:
                n.quyen = dict(n.quyen or {}, **them)
    s.flush()


# 06/12/2026 Lượt 2E: mức nâng cấp quyền mặc định. Mỗi mức = 1 lần thêm dòng quyền MỚI cho nhóm mặc định (theo tên) chưa có dòng đó;
# đã áp thì ghi CongTy.muc_nang_cap, không áp lại (Quản trị bỏ quyền đi rồi thì không bị thêm lại khi khởi động).
MUC_NANG_CAP = 6
NANG_CAP_QUYEN = {2: ("du_an",), 4: ("chien_dich", "co_hoi"),  # 07/12/2026 Lượt 3A: mức 4 = chiến dịch + cơ hội
                  5: ("san_pham", "download_san_pham", "bao_gia", "don_hang", "download_don_hang", "loi_nhuan_don",
                      "don_hang_phong_ban", "bao_gia_phong_ban"),  # 08/12/2026 Lượt 4A: bán hàng
                  # 08/12/2026 Lượt 5A: báo cáo. bao_cao_khach có từ trước -> nhóm đã có dòng này giữ nguyên ô Quản trị đã tích.
                  6: ("bao_cao_khach", "bao_cao_nhan_vien", "bao_cao_san_pham", "bao_cao_chien_dich", "bao_cao_cong_viec",
                      "bao_cao_telesales", "bao_cao_phong_ban", "download_bao_cao", "muc_tieu")}

# 08/12/2026 Lượt 4A: danh mục bán hàng mặc định (Quản trị sửa ở Cài đặt). Xuất xứ = quốc gia; HTTT không trùng nghĩa.
DM_BAN_HANG = {
    "nhom_san_pham": ["Hoá chất", "Phụ kiện", "Máy móc / thiết bị", "Dịch vụ"],
    "don_vi_tinh": ["Cái", "Bộ", "Chai", "Can", "Thùng", "Hộp", "Gói", "Lít", "Kg", "Mét", "Cuộn", "Lần"],
    "xuat_xu": ["Việt Nam", "Trung Quốc", "Đài Loan", "Hàn Quốc", "Nhật Bản", "Thái Lan", "Đức", "Ý", "Mỹ", "Hà Lan"],
    "nguon_don": ["Website", "Facebook", "Zalo", "TikTok Shop", "Shopee", "Sale tự tìm", "Khách giới thiệu", "Đại lý"],
    "hinh_thuc_tt": ["Tiền mặt", "Chuyển khoản", "COD (thu hộ khi giao)"],
}


def tao_danh_muc_ban_hang(s: Session, cong_ty_id: int):
    from .models import DonViTinh, HinhThucTT, NguonDon, NhomSanPham, XuatXu
    bang = {"nhom_san_pham": NhomSanPham, "don_vi_tinh": DonViTinh, "xuat_xu": XuatXu, "nguon_don": NguonDon, "hinh_thuc_tt": HinhThucTT}
    for ma, ds in DM_BAN_HANG.items():
        b = bang[ma]
        if s.scalar(select(b.id).where(b.cong_ty_id == cong_ty_id)):
            continue
        for i, t in enumerate(ds):
            s.add(b(cong_ty_id=cong_ty_id, ten=t, thu_tu=i))
    s.flush()

# 07/12/2026 Lượt 3A: lý do thất bại chung (theo lý do mất khách thật ở phần mềm cũ, bỏ các dòng "chuyển người lên đơn" = bàn giao).
LY_DO_THAT_BAI = ["Giá / ngân sách không phù hợp", "Chọn đơn vị khác", "Dừng nhu cầu", "Không có hàng phù hợp",
                  "Sai số điện thoại / không liên lạc được", "Trùng khách / trùng đơn", "Khách bấm nhầm", "Khác"]


def tao_ly_do_that_bai(s: Session, cong_ty_id: int):
    from .models import LyDoThatBai
    if s.scalar(select(LyDoThatBai.id).where(LyDoThatBai.cong_ty_id == cong_ty_id)):
        return
    for i, t in enumerate(LY_DO_THAT_BAI):
        s.add(LyDoThatBai(cong_ty_id=cong_ty_id, ten=t, thu_tu=i))
    s.flush()

# 06/12/2026 Lượt 2F: quy trình mẫu ví dụ (KE_HOACH_DAY_DU 4.1). Hạn từng bước là số đặt tạm — Quản trị sửa ở Cài đặt → Quy trình mẫu.
QUY_TRINH_MAU = [("Bán hàng", "Bán hàng lắp đặt", "Đơn bán có lắp đặt: từ duyệt phiếu xuất kho tới kinh doanh xác nhận với khách.", [
    ("Duyệt phiếu xuất kho", "P. KẾ TOÁN", 4, "gio"), ("Kế toán xuất hàng", "P. KẾ TOÁN", 4, "gio"),
    ("In đơn và xuất kho", "KHO - VẬN", 4, "gio"), ("Kỹ thuật kiểm tra hàng", "P. KỸ THUẬT", 1, "ngay"),
    ("Giao hàng", "KHO - VẬN", 1, "ngay"), ("Kỹ thuật lắp đặt / hướng dẫn", "P. KỸ THUẬT", 1, "ngay"),
    ("Kinh doanh xác nhận với khách", "P. KINH DOANH", 4, "gio")])]


def tao_quy_trinh_mau(s: Session, cong_ty_id: int):
    """Thêm quy trình mẫu ví dụ nếu công ty chưa có mẫu nào (phòng ban không có thì bước đó để trống phòng)."""
    from .models import QuyTrinhMau
    if s.scalar(select(QuyTrinhMau.id).where(QuyTrinhMau.cong_ty_id == cong_ty_id)):
        return
    phong = {b.ten: b.id for b in s.scalars(select(BoPhan).where(BoPhan.cong_ty_id == cong_ty_id))}
    for nhom, ten, mo_ta, buoc in QUY_TRINH_MAU:
        s.add(QuyTrinhMau(cong_ty_id=cong_ty_id, nhom=nhom, ten=ten, mo_ta=mo_ta, buoc=[
            {"ten": t, "bo_phan_id": phong.get(p), "nguoi_id": None, "loai_id": None, "han_so": n, "han_dv": dv, "noi_dung": ""}
            for t, p, n, dv in buoc]))
    s.flush()


def bo_sung_quyen(s: Session):
    from .models import NhomQuyen
    mac = {ten: q for ten, _, _, _, q in Q.NHOM_MAC_DINH}
    for ct in s.scalars(select(CongTy).where(func.coalesce(CongTy.muc_nang_cap, 0) < MUC_NANG_CAP)):
        for muc in range(max((ct.muc_nang_cap or 0) + 1, 2), MUC_NANG_CAP + 1):
            dong = NANG_CAP_QUYEN.get(muc, ())
            for n in s.scalars(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct.id)):
                them = {k: v for k, v in (mac.get(n.ten) or {}).items() if k in dong and k not in (n.quyen or {})}
                if them:
                    n.quyen = dict(n.quyen or {}, **them)
            if muc == 3:
                tao_quy_trinh_mau(s, ct.id)
            if muc == 4:
                tao_ly_do_that_bai(s, ct.id)
            if muc == 5:
                tao_danh_muc_ban_hang(s, ct.id)
        ct.muc_nang_cap = MUC_NANG_CAP
    s.flush()


def tao_phong_ban_mac_dinh(s: Session, cong_ty_id: int):
    if s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == cong_ty_id)):
        return
    co: dict[str, BoPhan] = {}
    for i, (ten, cha) in enumerate(BO_PHAN):
        b = BoPhan(cong_ty_id=cong_ty_id, ten=ten, cha_id=co[cha].id if cha else None, thu_tu=i, chuc_vu=list(CHUC_VU))
        s.add(b)
        s.flush()
        co[ten] = b


def tao_nguoi(s: Session, ten_dang_nhap: str, ho_ten: str, mat_khau: str) -> NguoiDung:
    kiem_do_manh(mat_khau)
    n = NguoiDung(ten_dang_nhap=ten_dang_nhap.strip().lower(), ho_ten=ho_ten.strip(), mat_khau=bam_mat_khau(mat_khau))
    s.add(n)
    s.flush()
    return n


def main():
    ap = argparse.ArgumentParser(description="Tạo công ty + Quản trị đầu tiên cho CRM")
    ap.add_argument("--cong-ty", nargs=2, action="append", metavar=("MA", "TEN"), default=[])
    ap.add_argument("--quan-tri", nargs=2, metavar=("TEN_DANG_NHAP", "HO_TEN"))
    a = ap.parse_args()
    db.tao_bang()
    with db.phien() as s:
        cts = [tao_cong_ty(s, ma.lower(), ten) for ma, ten in a.cong_ty]
        print("Công ty:", ", ".join(c.ten for c in cts) or "(không tạo thêm)")
        if a.quan_tri:
            ten, ho_ten = a.quan_tri
            n = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten.lower()))
            if not n:
                mk = getpass.getpass(f"Mật khẩu cho {ten} (ít nhất 8 ký tự): ")
                n = tao_nguoi(s, ten, ho_ten, mk)
            for ct in (cts or s.scalars(select(CongTy)).all()):
                if not s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == n.id, ThanhVien.cong_ty_id == ct.id)):
                    nhom = Q.tao_nhom_mac_dinh(s, ct.id)[Q.NHOM_ADMIN]
                    goc = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ct.id, BoPhan.cha_id.is_(None))
                                   .order_by(BoPhan.thu_tu, BoPhan.id))
                    s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ct.id, nhom_quyen_id=nhom.id,
                                    bo_phan_id=goc.id if goc else None, chuc_vu="Giám đốc"))
            print(f"Quản trị: {n.ten_dang_nhap}")


if __name__ == "__main__":
    main()
