"""Dữ liệu mặc định khi tạo công ty mới + lệnh tạo tài khoản Quản trị đầu tiên.

Chạy:  .venv\\Scripts\\python -m app.mac_dinh --cong-ty ventek "VENTEK" --cong-ty tahico "TAHICO" --quan-tri duy "Lê Bá Duy"
(mật khẩu hỏi khi chạy, không gõ trên dòng lệnh để khỏi lưu vào lịch sử lệnh).
"""
import argparse
import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import db
from .bao_mat import bam_mat_khau, kiem_do_manh
from .models import (QUAN_TRI, BoPhan, CongTy, GiaiDoan, MauTraoDoi, NguoiDung, NguonKhach, NhomKhach, ThanhVien)

# 9 giai đoạn + định nghĩa TAHICO đang dùng trên Getfly (khảo sát 03/11/2026), màu tự chọn.
GIAI_DOAN = [
    ("Mới tiếp nhận", "Hồ sơ mới tạo / mới được giao, chưa xử lý. Chuyển sang 'Đang xác định nhu cầu' khi có tương tác "
     "hợp lệ đầu tiên.", "#0ea5e9", True, False),
    ("Đang xác định nhu cầu", "Đã tiếp cận nhưng chưa đủ thông tin để biết là khách bán lẻ hay dự án / đại lý.",
     "#f59e0b", False, False),
    ("Khách hàng mục tiêu", "Đúng người, đúng tệp (tiệm rửa xe, garage, car care, doanh nghiệp, chủ xe) nhưng chưa có nhu "
     "cầu mua cụ thể.", "#f97316", False, False),
    ("Khách hàng tiềm năng", "Đúng tệp, có nhu cầu hoặc khả năng mua có căn cứ, chưa giao dịch.", "#e11d48", False, False),
    ("Khách hàng", "Đã có ít nhất 1 đơn hàng / hợp đồng / giao dịch hợp lệ.", "#16a34a", False, False),
    ("Ngoài tệp mục tiêu", "Hồ sơ thật nhưng ngoài nhóm khách công ty phục vụ.", "#64748b", False, False),
    ("Dữ liệu không hợp lệ", "Dữ liệu giả, spam, không xác định được người thật.", "#94a3b8", False, False),
    ("Thất bại", "Khách từ chối, chọn đối thủ, dự án huỷ — BẮT BUỘC ghi lý do.", "#7f1d1d", False, True),
]
# Khách phần lớn đến từ online (Duy 03/11/2026).
NGUON = ["Facebook / Fanpage", "Zalo OA", "Zalo cá nhân", "TikTok", "YouTube", "Shopee", "Website", "Tổng đài",
         "Khách giới thiệu", "Sale tự tìm", "Khác"]
NHOM = ["Cá nhân / chủ xe", "Tiệm rửa xe", "Garage / car care", "Đại lý", "Doanh nghiệp"]
BO_PHAN = ["Ban Giám đốc", "Kinh doanh", "Thương mại điện tử", "CSKH", "Marketing", "Kế toán", "Kho – Vận", "Kỹ thuật",
           "Hành chính nhân sự"]
MAU_TRAO_DOI = [("Chăm sóc (mẫu chuẩn)", "1. Chân dung & Rào cản: \n2. Kế hoạch nuôi dưỡng & HẸN: ")]


def tao_cong_ty(s: Session, ma: str, ten: str, tien_to: str = "KH") -> CongTy:
    ct = s.scalar(select(CongTy).where(CongTy.ma == ma))
    if ct:
        return ct
    ct = CongTy(ma=ma, ten=ten, tien_to_ma_kh=tien_to)
    s.add(ct)
    s.flush()
    for i, (t, dn, mau, mac_dinh, ly_do) in enumerate(GIAI_DOAN):
        s.add(GiaiDoan(cong_ty_id=ct.id, ten=t, dinh_nghia=dn, mau=mau, thu_tu=i, mac_dinh=mac_dinh, can_ly_do=ly_do))
    for i, t in enumerate(NGUON):
        s.add(NguonKhach(cong_ty_id=ct.id, ten=t, thu_tu=i))
    for i, t in enumerate(NHOM):
        s.add(NhomKhach(cong_ty_id=ct.id, ten=t, thu_tu=i))
    for i, t in enumerate(BO_PHAN):
        s.add(BoPhan(cong_ty_id=ct.id, ten=t, thu_tu=i))
    for t, nd in MAU_TRAO_DOI:
        s.add(MauTraoDoi(cong_ty_id=ct.id, ten=t, noi_dung=nd))
    s.flush()
    return ct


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
                    s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ct.id, vai_tro=QUAN_TRI))
            print(f"Quản trị: {n.ten_dang_nhap}")


if __name__ == "__main__":
    main()
