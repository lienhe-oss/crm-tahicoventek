"""Các bảng dữ liệu CRM (đợt 1: công ty, người dùng, khách hàng, trao đổi, nhật ký).

Mọi bảng nghiệp vụ có cột cong_ty_id: VENTEK và TAHICO là 2 công ty riêng (khác mã số thuế) -> dữ liệu tách hẳn,
khách 2 bên KHÔNG thấy nhau (04/11/2026, Duy chốt tạm).
"""
from datetime import date, datetime, timezone

from sqlalchemy import (JSON, BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def bay_gio() -> datetime:
    return datetime.now(timezone.utc)


class CongTy(Base):
    __tablename__ = "cong_ty"
    id: Mapped[int] = mapped_column(primary_key=True)
    ma: Mapped[str] = mapped_column(String(30), unique=True)  # vd "ventek", "tahico"
    ten: Mapped[str] = mapped_column(String(200))
    tien_to_ma_kh: Mapped[str] = mapped_column(String(10), default="KH")
    so_dem_kh: Mapped[int] = mapped_column(Integer, default=0)  # đếm để sinh mã khách KH/2026/000001
    # 05/12/2026 Lượt 0: dấu ngăn mã khách (Getfly: KH/2026/019233), bộ đếm mã tiếp thị liên kết UC0001.
    ngan_ma_kh: Mapped[str | None] = mapped_column(String(3), default="/", nullable=True)
    so_dem_tiep_thi: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    # 05/12/2026 Lượt 1: trường hệ thống của khách — đổi tên hiển thị / bắt buộc / ẩn. {mã: {"ten", "bat_buoc", "an"}}
    cau_hinh_truong: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)
    # 05/12/2026 Lượt 1E: bố cục Hành trình khách hàng [{"ten", "mqh": [id...]}] (chỉ hiển thị); None = mặc định.
    hanh_trinh: Mapped[list | None] = mapped_column(JSON, nullable=True)
    so_dem_cv: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)  # 06/12/2026 Lượt 2A: mã công việc CV/2026/000001
    # 06/12/2026 Lượt 2E: mã dự án DA/2026/0001 + mức nâng cấp quyền mặc định đã áp (CSDL cũ tự thêm quyền mới 1 lần)
    so_dem_da: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    muc_nang_cap: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    so_dem_cd: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)  # 07/12/2026 Lượt 3A: mã chiến dịch CD0001
    luat_mqh: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # 07/12/2026 Lượt 3F: cơ hội thành công -> đổi mối quan hệ (mặc định tắt)
    # 08/12/2026 Lượt 4B: mã đơn DH/2026/000001, mã báo giá BG/2026/000001, quy trình duyệt bán hàng {dung_duyet_don, cam_tu_duyet, ...}
    so_dem_dh: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    so_dem_bg: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)
    cau_hinh_ban: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    so_dem_pt: Mapped[int | None] = mapped_column(Integer, default=0, nullable=True)  # 08/12/2026 Lượt 4C: mã phiếu thu PT/2026/000001


class BoPhan(Base):
    """Phòng ban — cây nhiều cấp như Getfly (BAN GIÁM ĐỐC -> P. KINH DOANH -> Team...)."""
    __tablename__ = "bo_phan"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(200))
    cha_id: Mapped[int | None] = mapped_column(ForeignKey("bo_phan.id"), nullable=True)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    # 05/12/2026 Lượt 0 (form "Thêm mới phòng ban" Getfly; bỏ Fax / đính kèm / chấm công).
    truong_phong_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    dia_chi: Mapped[str | None] = mapped_column(String(400), default="", nullable=True)
    thanh_pho: Mapped[str | None] = mapped_column(String(100), default="", nullable=True)
    dien_thoai: Mapped[str | None] = mapped_column(String(50), default="", nullable=True)
    mo_ta: Mapped[str | None] = mapped_column(Text, default="", nullable=True)
    chuc_vu: Mapped[list | None] = mapped_column(JSON, default=list, nullable=True)  # chức vụ riêng từng phòng


class NguoiDung(Base):
    __tablename__ = "nguoi_dung"
    id: Mapped[int] = mapped_column(primary_key=True)
    ten_dang_nhap: Mapped[str] = mapped_column(String(80), unique=True)
    ho_ten: Mapped[str] = mapped_column(String(200))
    mat_khau: Mapped[str] = mapped_column(String(300))  # đã băm (scrypt), không bao giờ lưu mật khẩu thật
    dang_dung: Mapped[bool] = mapped_column(Boolean, default=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    # 05/12/2026 Lượt 0 (form "Thêm mới Người dùng" Getfly).
    ho_dem: Mapped[str | None] = mapped_column(String(150), default="", nullable=True)
    ten: Mapped[str | None] = mapped_column(String(60), default="", nullable=True)
    gioi_tinh: Mapped[str | None] = mapped_column(String(10), default="", nullable=True)  # nam / nu / khac
    email: Mapped[str | None] = mapped_column(String(200), default="", nullable=True)
    di_dong: Mapped[str | None] = mapped_column(String(20), default="", nullable=True)
    dang_nhap_cuoi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_cuoi: Mapped[str | None] = mapped_column(String(64), default="", nullable=True)


class NhomQuyen(Base):
    """Nhóm quyền (Cài đặt -> Phân quyền, như Getfly). quyen = {mã dòng: [mã cột đã tích]} — xem app/quyen.py.

    05/12/2026 Lượt 0: thay 4 vai trò cố định của bản 0.1.0.
    """
    __tablename__ = "nhom_quyen"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(150))
    cha_id: Mapped[int | None] = mapped_column(ForeignKey("nhom_quyen.id"), nullable=True)  # chỉ để xếp cây
    mo_ta: Mapped[str | None] = mapped_column(Text, default="", nullable=True)
    khoa: Mapped[bool] = mapped_column(Boolean, default=False)  # Nhóm Admin: đủ quyền, không sửa / xoá
    quyen: Mapped[dict] = mapped_column(JSON, default=dict)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)


class ThanhVien(Base):
    """1 người làm ở công ty nào, nhóm quyền gì, phòng ban nào (1 người có thể làm cho cả 2 công ty)."""
    __tablename__ = "thanh_vien"
    __table_args__ = (UniqueConstraint("nguoi_dung_id", "cong_ty_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nhom_quyen_id: Mapped[int | None] = mapped_column(ForeignKey("nhom_quyen.id"), nullable=True)
    bo_phan_id: Mapped[int | None] = mapped_column(ForeignKey("bo_phan.id"), nullable=True)
    chuc_vu: Mapped[str | None] = mapped_column(String(120), default="", nullable=True)
    may_le: Mapped[str | None] = mapped_column(String(20), default="", nullable=True)  # máy lẻ OmiCall
    ma_tiep_thi: Mapped[str | None] = mapped_column(String(20), default="", nullable=True)  # UC0001
    dang_dung: Mapped[bool] = mapped_column(Boolean, default=True)
    nghi_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PhienDangNhap(Base):
    __tablename__ = "phien_dang_nhap"
    id: Mapped[int] = mapped_column(primary_key=True)
    ma_bam: Mapped[str] = mapped_column(String(64), unique=True)  # sha256 của mã phiên trong cookie
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    cong_ty_id: Mapped[int | None] = mapped_column(ForeignKey("cong_ty.id"), nullable=True)
    het_han: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GiaiDoan(Base):
    """'Mối quan hệ' (giai đoạn khách) — mỗi công ty tự đặt, có định nghĩa + màu."""
    __tablename__ = "giai_doan"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    dinh_nghia: Mapped[str] = mapped_column(Text, default="")
    mau: Mapped[str] = mapped_column(String(20), default="#64748b")
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    mac_dinh: Mapped[bool] = mapped_column(Boolean, default=False)  # khách mới vào giai đoạn này
    can_ly_do: Mapped[bool] = mapped_column(Boolean, default=False)  # vd "Thất bại": bắt buộc ghi lý do
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    # 05/12/2026 Lượt 1: quá số ngày này không liên hệ -> lọc "Đừng quên".
    so_ngay_dung_quen: Mapped[int | None] = mapped_column(Integer, nullable=True)


class NguonKhach(Base):
    __tablename__ = "nguon_khach"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    cha_id: Mapped[int | None] = mapped_column(ForeignKey("nguon_khach.id"), nullable=True)  # 05/12/2026 Lượt 1: nguồn cha


class MoHinhKhach(Base):
    """MÔ HÌNH HOẠT ĐỘNG (05/12/2026 Lượt 1) — thay 'Loại khách' cố định của 0.1.0."""
    __tablename__ = "mo_hinh_khach"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class NhomKhach(Base):
    __tablename__ = "nhom_khach"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


# 05/12/2026 Lượt 1: 10 dạng như "Định nghĩa dữ liệu" (Text Input, Numeric, Text Area, Checkbox, Select 1 / nhiều, Label, Weblink, Datetime, Date).
KIEU_TRUONG = ("chu", "so", "chu_dai", "hop_tich", "chon_1", "chon_nhieu", "nhan", "lien_ket", "ngay_gio", "ngay")


class TruongRieng(Base):
    """Trường tuỳ chỉnh của khách (TAHICO có ~25 trường riêng; VENTEK tự đặt)."""
    __tablename__ = "truong_rieng"
    __table_args__ = (UniqueConstraint("cong_ty_id", "ma"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(60))
    ten: Mapped[str] = mapped_column(String(200))
    kieu: Mapped[str] = mapped_column(String(20), default="chu")
    lua_chon: Mapped[list] = mapped_column(JSON, default=list)
    bat_buoc: Mapped[bool] = mapped_column(Boolean, default=False)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    an_khi_them: Mapped[bool | None] = mapped_column(Boolean, default=False, nullable=True)  # Lượt 1
    do_rong: Mapped[int | None] = mapped_column(Integer, default=1, nullable=True)  # cột danh sách: 1x = 100px


class MauTraoDoi(Base):
    """Khung ghi chăm sóc mẫu (vd '1. Chân dung & Rào cản / 2. Kế hoạch nuôi dưỡng & HẸN')."""
    __tablename__ = "mau_trao_doi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    noi_dung: Mapped[str] = mapped_column(Text)


# Trạng thái hồ sơ khách: "chinh" = khách thật (có SĐT); "cho" = Hộp chờ (chỉ có mã kênh, chưa có SĐT).
CHINH, HOP_CHO = "chinh", "cho"
LOAI_KHACH = ("ca_nhan", "tiem", "doanh_nghiep", "dai_ly")


class KhachHang(Base):
    __tablename__ = "khach_hang"
    __table_args__ = (
        # Chống trùng: 1 SĐT chỉ 1 khách (đang dùng) trong 1 công ty.
        Index("uq_khach_sdt", "cong_ty_id", "sdt", unique=True,
              sqlite_where=text("sdt IS NOT NULL AND xoa_luc IS NULL"),
              postgresql_where=text("sdt IS NOT NULL AND xoa_luc IS NULL")),
        Index("ix_khach_cong_ty_giai_doan", "cong_ty_id", "giai_doan_id"),
        Index("ix_khach_cong_ty_phu_trach", "cong_ty_id", "phu_trach_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma_kh: Mapped[str] = mapped_column(String(40), index=True)
    trang_thai: Mapped[str] = mapped_column(String(10), default=CHINH)
    ten: Mapped[str] = mapped_column(String(250))
    sdt: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sdt_phu: Mapped[str] = mapped_column(String(100), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    dia_chi: Mapped[str] = mapped_column(String(400), default="")
    tinh: Mapped[str] = mapped_column(String(100), default="")
    loai_khach: Mapped[str] = mapped_column(String(20), default="ca_nhan")
    nhom_id: Mapped[int | None] = mapped_column(ForeignKey("nhom_khach.id"), nullable=True)
    nguon_id: Mapped[int | None] = mapped_column(ForeignKey("nguon_khach.id"), nullable=True)
    giai_doan_id: Mapped[int | None] = mapped_column(ForeignKey("giai_doan.id"), nullable=True)
    ly_do_giai_doan: Mapped[str] = mapped_column(Text, default="")
    phu_trach_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    truong_rieng: Mapped[dict] = mapped_column(JSON, default=dict)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    lien_he_cuoi: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    so_tuong_tac: Mapped[int] = mapped_column(Integer, default=0)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # thùng rác
    # 05/12/2026 Lượt 1 (form "Tạo khách hàng" 3 cột). nguon_id = NGUỒN ĐẦU TIÊN (cố định); mọi nguồn ở bảng khach_nguon.
    gioi_tinh: Mapped[str | None] = mapped_column(String(10), default="", nullable=True)
    ngay_sinh: Mapped[str | None] = mapped_column(String(10), default="", nullable=True)  # Sinh nhật / Ngày thành lập
    ma_so_thue: Mapped[str | None] = mapped_column(String(20), default="", nullable=True, index=True)
    quoc_gia: Mapped[str | None] = mapped_column(String(80), default="Việt Nam", nullable=True)
    quan_huyen: Mapped[str | None] = mapped_column(String(100), default="", nullable=True)
    phuong_xa: Mapped[str | None] = mapped_column(String(100), default="", nullable=True)
    # 06/12/2026 Lượt 1G: lúc được giao cho người phụ trách hiện tại (mốc tính "chưa chăm sóc" của luật thu hồi —
    # khách vừa được chia lại không bị thu hồi ngay).
    giao_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    mo_hinh_id: Mapped[int | None] = mapped_column(ForeignKey("mo_hinh_khach.id"), nullable=True)
    gioi_thieu_khach_id: Mapped[int | None] = mapped_column(ForeignKey("khach_hang.id"), nullable=True)
    gioi_thieu_nguoi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)

    kenh: Mapped[list["MaKenh"]] = relationship(back_populates="khach", cascade="all, delete-orphan")


class KhachNguon(Base):
    """1 khách nhiều nguồn (05/12/2026 Lượt 1)."""
    __tablename__ = "khach_nguon"
    __table_args__ = (UniqueConstraint("khach_id", "nguon_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id", ondelete="CASCADE"), index=True)
    nguon_id: Mapped[int] = mapped_column(ForeignKey("nguon_khach.id"), index=True)


class NguoiLienHe(Base):
    """Người liên hệ của khách (cột 2 form "Tạo khách hàng") — 05/12/2026 Lượt 1."""
    __tablename__ = "nguoi_lien_he"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id", ondelete="CASCADE"), index=True)
    danh_xung: Mapped[str] = mapped_column(String(20), default="")
    ten: Mapped[str] = mapped_column(String(200), default="")
    chuc_vu: Mapped[str] = mapped_column(String(120), default="")
    sdt: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    email: Mapped[str] = mapped_column(String(200), default="")
    ngay_sinh: Mapped[str] = mapped_column(String(10), default="")
    gioi_tinh: Mapped[str] = mapped_column(String(10), default="")
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    nhan_email: Mapped[bool] = mapped_column(Boolean, default=False)
    chinh: Mapped[bool] = mapped_column(Boolean, default=False)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)


class NguoiLienQuan(Base):
    """Người được xem kèm 1 khách (ngoài người phụ trách)."""
    __tablename__ = "nguoi_lien_quan"
    __table_args__ = (UniqueConstraint("khach_id", "nguoi_dung_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id", ondelete="CASCADE"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)


# 09/12/2026 Lượt 6A: + "chatwoot" (mã liên hệ Chatwoot — cổng nối tin nhắn tự gắn)
KENH = ("facebook", "zalo_oa", "zalo_ca_nhan", "tiktok", "youtube", "shopee", "website", "chatwoot", "khac")


class MaKenh(Base):
    """Mã khách trên từng kênh (Facebook, Zalo, TikTok, Shopee...) — để sau gắn chat Pancake đúng người."""
    __tablename__ = "ma_kenh"
    __table_args__ = (UniqueConstraint("cong_ty_id", "kenh", "ma"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id", ondelete="CASCADE"), index=True)
    kenh: Mapped[str] = mapped_column(String(30))
    ma: Mapped[str] = mapped_column(String(200))
    ten_hien_thi: Mapped[str] = mapped_column(String(250), default="")
    khach: Mapped[KhachHang] = relationship(back_populates="kenh")


LOAI_TRAO_DOI = ("ghi_chu", "cuoc_goi", "he_thong")


class TraoDoi(Base):
    __tablename__ = "trao_doi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id", ondelete="CASCADE"), index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    loai: Mapped[str] = mapped_column(String(20), default="ghi_chu")
    noi_dung: Mapped[str] = mapped_column(Text)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # 05/12/2026 Lượt 1C: ghim lên đầu + @nhắc tên (danh sách id người dùng; thông báo làm ở Lượt 5).
    ghim_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ghim_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    nhac: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # 08/12/2026 Lượt 5A: kết quả cuộc gọi ("duoc" = gọi được / "nho" = không nghe máy) cho báo cáo Telesales; None = cuộc gọi cũ chưa ghi.
    ket_qua_goi: Mapped[str | None] = mapped_column(String(10), nullable=True)


class NhatKy(Base):
    """Ai sửa gì lúc nào (giá trị trước / sau) — không bao giờ xoá."""
    __tablename__ = "nhat_ky"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int | None] = mapped_column(ForeignKey("cong_ty.id"), nullable=True, index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    doi_tuong: Mapped[str] = mapped_column(String(40))
    doi_tuong_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    hanh_dong: Mapped[str] = mapped_column(String(60))
    truoc: Mapped[dict] = mapped_column(JSON, default=dict)
    sau: Mapped[dict] = mapped_column(JSON, default=dict)
    luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)


class BoLoc(Base):
    """Bộ lọc khách đã lưu (05/12/2026 Lượt 1B) — riêng 1 người hoặc chia sẻ cả công ty."""
    __tablename__ = "bo_loc"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    ten: Mapped[str] = mapped_column(String(100))
    du_lieu: Mapped[dict] = mapped_column(JSON, default=dict)
    chia_se: Mapped[bool] = mapped_column(Boolean, default=False)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)


class CaiDatNguoi(Base):
    """Cài đặt riêng từng người ở từng công ty (vd cột danh sách khách) — 05/12/2026 Lượt 1B."""
    __tablename__ = "cai_dat_nguoi"
    __table_args__ = (UniqueConstraint("nguoi_dung_id", "cong_ty_id", "khoa"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"))
    khoa: Mapped[str] = mapped_column(String(40))
    gia_tri: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)


class LoHangLoat(Base):
    """1 lần thao tác hàng loạt trên khách (ảnh chụp trước / sau từng khách) để hoàn tác trong 24 giờ — 05/12/2026 Lượt 1D."""
    __tablename__ = "lo_hang_loat"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    hanh_dong: Mapped[str] = mapped_column(String(40))
    gia_tri: Mapped[dict | list | int | str | None] = mapped_column(JSON, nullable=True)
    so_khach: Mapped[int] = mapped_column(Integer, default=0)
    truoc: Mapped[dict] = mapped_column(JSON, default=dict)
    sau: Mapped[dict] = mapped_column(JSON, default=dict)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    hoan_tac_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hoan_tac_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)


class LuatThuHoi(Base):
    """Luật thu hồi khách theo mối quan hệ — 06/12/2026 Lượt 1G. Mặc định không có luật = TẮT.

    Quá nhac_phut phút chưa chăm sóc -> khách vào bộ lọc "Sắp thu hồi" của người phụ trách; quá thu_hoi_phut phút -> thu về
    thu_ve: "cho_chia" (bỏ trống người phụ trách, chờ quản lý chia lại) / "nguoi" (nguoi_nhan_id) / "truong_phong".
    """
    __tablename__ = "luat_thu_hoi"
    __table_args__ = (UniqueConstraint("cong_ty_id", "giai_doan_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    giai_doan_id: Mapped[int] = mapped_column(ForeignKey("giai_doan.id"))
    bat: Mapped[bool] = mapped_column(Boolean, default=False)
    # Tính bằng PHÚT (giao diện cho chọn phút / giờ / ngày) — luật TAHICO cũ: Mới tiếp nhận nhắc 15 phút / thu 60 phút.
    nhac_phut: Mapped[int | None] = mapped_column(Integer, nullable=True)
    thu_hoi_phut: Mapped[int | None] = mapped_column(Integer, nullable=True)
    thu_ve: Mapped[str] = mapped_column(String(20), default="cho_chia")
    nguoi_nhan_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)


class LanChayThuHoi(Base):
    """Nhật ký mỗi lần chạy THẬT luật thu hồi — 06/12/2026 Lượt 1G. Bấm "Chạy ngay": luôn ghi; tự động (mỗi 5 phút):
    chỉ ghi lần có thu hồi khách."""
    __tablename__ = "lan_chay_thu_hoi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)  # trống = tự động
    so_thu_hoi: Mapped[int] = mapped_column(Integer, default=0)
    so_bo_qua: Mapped[int] = mapped_column(Integer, default=0)
    chi_tiet: Mapped[dict] = mapped_column(JSON, default=dict)


# ================================================================ 06/12/2026 Lượt 2A: công việc
class LoaiCongViec(Base):
    """Loại công việc (gộp "nhãn" + "loại" của phần mềm cũ). Mã sinh từ tên lúc tạo, KHÔNG đổi khi đổi tên (tránh mã lệch nghĩa)."""
    __tablename__ = "loai_cong_viec"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    ma: Mapped[str] = mapped_column(String(60), default="")
    bo_phan_id: Mapped[int | None] = mapped_column(ForeignKey("bo_phan.id"), nullable=True)  # bộ phận sở hữu
    mau: Mapped[str | None] = mapped_column(String(20), default="#0f766e", nullable=True)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class MauTraLoiCV(Base):
    """Mẫu trả lời nhanh khi trao đổi trong công việc."""
    __tablename__ = "mau_tra_loi_cv"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    noi_dung: Mapped[str] = mapped_column(Text, default="")


class CongViec(Base):
    __tablename__ = "cong_viec"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(40))
    ten: Mapped[str] = mapped_column(String(255))
    noi_dung: Mapped[str] = mapped_column(Text, default="")
    bat_dau: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ket_thuc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    du_kien_xong: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    muc_do: Mapped[str] = mapped_column(String(20), default="trung_binh")  # khan_cap / cao / trung_binh / thap
    loai_id: Mapped[int | None] = mapped_column(ForeignKey("loai_cong_viec.id"), nullable=True)
    mau: Mapped[str | None] = mapped_column(String(20), default="", nullable=True)
    khoi_luong: Mapped[float | None] = mapped_column(nullable=True)
    du_an_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Lượt 2E
    cha_id: Mapped[int | None] = mapped_column(ForeignKey("cong_viec.id"), nullable=True)  # việc con (2B / 2F)
    trang_thai: Mapped[str] = mapped_column(String(20), default="moi", index=True)  # moi / dang_lam / cho_xac_nhan / xong / huy
    nguoi_lam_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    nguoi_giao_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    sao: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quan_trong: Mapped[bool | None] = mapped_column(Boolean, default=False, nullable=True)  # 06/12/2026 Lượt 2E (bù 2C): đánh dấu quan trọng
    # 06/12/2026 Lượt 2F: việc cha tạo bằng "Áp quy trình mẫu" nhớ mẫu nào (hiện ở trang việc).
    quy_trinh_id: Mapped[int | None] = mapped_column(ForeignKey("quy_trinh_mau.id"), nullable=True)
    lich_tuyen_id: Mapped[int | None] = mapped_column(ForeignKey("lich_di_tuyen.id"), nullable=True, index=True)  # 06/12/2026 Lượt 2G
    luat_nhac_id: Mapped[int | None] = mapped_column(ForeignKey("luat_nhac.id"), nullable=True, index=True)  # 06/12/2026 Lượt 2H
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xong_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CongViecNguoi(Base):
    """Người liên quan của công việc (xem được việc)."""
    __tablename__ = "cong_viec_nguoi"
    __table_args__ = (UniqueConstraint("cong_viec_id", "nguoi_dung_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_viec_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)


class CongViecKhach(Base):
    """Khách hàng liên quan của công việc."""
    __tablename__ = "cong_viec_khach"
    __table_args__ = (UniqueConstraint("cong_viec_id", "khach_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_viec_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"), index=True)


# 06/12/2026 Lượt 2B: trao đổi trong công việc, công việc liên quan, tệp đính kèm.
class TraoDoiCV(Base):
    __tablename__ = "trao_doi_cv"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    cong_viec_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    loai: Mapped[str] = mapped_column(String(20), default="ghi_chu")  # ghi_chu / he_thong
    noi_dung: Mapped[str] = mapped_column(Text)
    nhac: Mapped[list | None] = mapped_column(JSON, nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)


class CongViecLienKet(Base):
    """2 công việc liên quan nhau (lưu 1 dòng, a_id < b_id)."""
    __tablename__ = "cong_viec_lien_ket"
    __table_args__ = (UniqueConstraint("a_id", "b_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    a_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)
    b_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)


class TepCV(Base):
    """Tệp đính kèm công việc — lưu ở thư mục dữ liệu của máy chạy CRM (tep/cong_viec/...)."""
    __tablename__ = "tep_cv"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    cong_viec_id: Mapped[int] = mapped_column(ForeignKey("cong_viec.id"), index=True)
    ten: Mapped[str] = mapped_column(String(255))
    duong_dan: Mapped[str] = mapped_column(String(255))  # tương đối trong thư mục dữ liệu
    kich_thuoc: Mapped[int] = mapped_column(Integer, default=0)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# 06/12/2026 Lượt 2E: dự án (thư mục -> dự án; dự án riêng tư chỉ người tham gia + người có "Xem tất cả" dự án thấy).
class LuatNhac(Base):
    """06/12/2026 Lượt 2H: luật nhắc chăm sóc — khách (MQH thuộc giai_doan_ids, trống = mọi MQH) không liên hệ >= so_ngay ngày
    -> tạo việc (tên / nội dung có biến {{...}}) cho người phụ trách / 1 người, hạn han_gio giờ. Mới tạo luôn TẮT."""
    __tablename__ = "luat_nhac"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(200))
    bat: Mapped[bool] = mapped_column(Boolean, default=False)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    giai_doan_ids: Mapped[list] = mapped_column(JSON, default=list)
    so_ngay: Mapped[int] = mapped_column(Integer, default=30)
    ten_viec: Mapped[str] = mapped_column(String(255))
    noi_dung: Mapped[str] = mapped_column(Text, default="")
    loai_id: Mapped[int | None] = mapped_column(ForeignKey("loai_cong_viec.id"), nullable=True)
    muc_do: Mapped[str] = mapped_column(String(20), default="trung_binh")
    giao_cho: Mapped[str] = mapped_column(String(20), default="phu_trach")  # phu_trach / nguoi
    nguoi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    han_gio: Mapped[int] = mapped_column(Integer, default=24)
    tao_boi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dieu_kien: Mapped[str | None] = mapped_column(String(20), nullable=True)  # 08/12/2026 Lượt 4E: None = không liên hệ · chua_mua_lai · bao_gia_chua_don


class LanChayNhac(Base):
    """Nhật ký mỗi lần chạy THẬT luật nhắc (bấm tay: luôn ghi; tự động: chỉ lần có tạo việc) — 06/12/2026 Lượt 2H."""
    __tablename__ = "lan_chay_nhac"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)  # trống = tự động
    so_tao: Mapped[int] = mapped_column(Integer, default=0)
    so_bo_qua: Mapped[int] = mapped_column(Integer, default=0)
    chi_tiet: Mapped[dict] = mapped_column(JSON, default=dict)


class LichDiTuyen(Base):
    """06/12/2026 Lượt 2G: 1 lần "Thêm lịch đi tuyến" từ danh sách khách. Việc tạo ra có CongViec.lich_tuyen_id trỏ về đây."""
    __tablename__ = "lich_di_tuyen"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    thu: Mapped[list] = mapped_column(JSON, default=list)   # 0 = Thứ Hai … 6 = Chủ nhật
    tuan: Mapped[list] = mapped_column(JSON, default=list)  # tuần trong tháng 1…5
    tu: Mapped[date] = mapped_column(Date)
    den: Mapped[date] = mapped_column(Date)
    gio_bd: Mapped[str] = mapped_column(String(5), default="08:00")
    gio_kt: Mapped[str] = mapped_column(String(5), default="09:00")
    nguoi_lam_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)  # trống = người phụ trách từng khách
    loai_id: Mapped[int | None] = mapped_column(ForeignKey("loai_cong_viec.id"), nullable=True)
    noi_dung: Mapped[str] = mapped_column(Text, default="")
    khach: Mapped[list] = mapped_column(JSON, default=list)
    so_viec: Mapped[int] = mapped_column(Integer, default=0)
    tao_boi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    huy_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    huy_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)


class QuyTrinhMau(Base):
    """06/12/2026 Lượt 2F: quy trình mẫu — các bước (tên, phòng ban / người làm mặc định, hạn giờ / ngày sau bước trước).
    Áp mẫu -> 1 việc cha + mỗi bước 1 việc con. Bước lưu dạng danh sách JSON:
    [{"ten", "bo_phan_id", "nguoi_id", "loai_id", "han_so", "han_dv": "gio" | "ngay", "noi_dung"}]."""
    __tablename__ = "quy_trinh_mau"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nhom: Mapped[str] = mapped_column(String(120), default="")
    ten: Mapped[str] = mapped_column(String(255))
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    loai_id: Mapped[int | None] = mapped_column(ForeignKey("loai_cong_viec.id"), nullable=True)
    buoc: Mapped[list] = mapped_column(JSON, default=list)
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ThuMucDuAn(Base):
    __tablename__ = "thu_muc_du_an"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)


class DuAn(Base):
    __tablename__ = "du_an"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    thu_muc_id: Mapped[int | None] = mapped_column(ForeignKey("thu_muc_du_an.id"), nullable=True)
    ma: Mapped[str] = mapped_column(String(40))
    ten: Mapped[str] = mapped_column(String(255))
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    bat_dau: Mapped[date | None] = mapped_column(Date, nullable=True)
    ket_thuc: Mapped[date | None] = mapped_column(Date, nullable=True)
    phu_trach_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    rieng_tu: Mapped[bool] = mapped_column(Boolean, default=False)
    tao_boi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DuAnNguoi(Base):
    """Người tham gia dự án."""
    __tablename__ = "du_an_nguoi"
    __table_args__ = (UniqueConstraint("du_an_id", "nguoi_dung_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    du_an_id: Mapped[int] = mapped_column(ForeignKey("du_an.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)


class TepDuAn(Base):
    __tablename__ = "tep_du_an"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    du_an_id: Mapped[int] = mapped_column(ForeignKey("du_an.id"), index=True)
    ten: Mapped[str] = mapped_column(String(255))
    duong_dan: Mapped[str] = mapped_column(String(255))
    kich_thuoc: Mapped[int] = mapped_column(Integer, default=0)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ================================================================ 07/12/2026 Lượt 3: chiến dịch + cơ hội
class TepCoHoi(Base):
    """08/12/2026 Lượt 3G: tệp đính kèm cơ hội (phần mềm cũ có ô Đính kèm ở form cơ hội)."""
    __tablename__ = "tep_co_hoi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    co_hoi_id: Mapped[int] = mapped_column(ForeignKey("co_hoi.id"), index=True)
    ten: Mapped[str] = mapped_column(String(255))
    duong_dan: Mapped[str] = mapped_column(String(255))
    kich_thuoc: Mapped[int] = mapped_column(Integer, default=0)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LyDoThatBai(Base):
    """Danh mục CHUNG lý do thất bại của cơ hội (phần mềm cũ: gõ lại riêng từng chiến dịch, lẫn cả "chuyển người lên đơn")."""
    __tablename__ = "ly_do_that_bai"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(200))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class ChienDich(Base):
    """Chiến dịch = đường ống bán hàng + giỏ khách. Các bước lưu JSON [{"id", "ten", "mo_ta", "xac_suat"}] (id cố định, không đổi khi
    đổi tên / thứ tự). Thành công / Thất bại là kết quả thật của cơ hội, không phải 1 bước.
    tham_gia_kieu: "tat_ca" (mọi người trong công ty) / "phong_ban" (tham_gia_phong + phòng con) / "nhan_vien" (bảng ChienDichNguoi).
    cach_chia: "tay" (không tự chia) / "deu" (cân bằng số cơ hội đang mở) / "luot" (lần lượt) / "phan_tram"."""
    __tablename__ = "chien_dich"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(40))
    ten: Mapped[str] = mapped_column(String(255))
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    cho_giay: Mapped[int] = mapped_column(Integer, default=0)  # thời gian chờ giữa 2 lần tự lấy cơ hội
    cho_trung: Mapped[bool] = mapped_column(Boolean, default=True)  # cho 1 khách nhiều cơ hội đang mở trong chiến dịch
    quan_ly_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    tham_gia_kieu: Mapped[str] = mapped_column(String(20), default="nhan_vien")
    tham_gia_phong: Mapped[list] = mapped_column(JSON, default=list)
    xem_toan_bo: Mapped[bool] = mapped_column(Boolean, default=False)
    an_thong_tin: Mapped[bool] = mapped_column(Boolean, default=False)
    ly_do_ids: Mapped[list] = mapped_column(JSON, default=list)  # trống = dùng mọi lý do thất bại
    thanh_cong_cd_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # thành công -> tạo cơ hội ở chiến dịch này
    that_bai_cd_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cach_chia: Mapped[str] = mapped_column(String(20), default="tay")
    uu_tien_npt: Mapped[bool] = mapped_column(Boolean, default=False)  # ưu tiên chia cho người phụ trách khách
    dat_npt_khach: Mapped[bool] = mapped_column(Boolean, default=False)  # chia xong đặt luôn người phụ trách khách
    luot_tiep: Mapped[int] = mapped_column(Integer, default=0)  # con trỏ chia theo lượt
    buoc: Mapped[list] = mapped_column(JSON, default=list)
    tu_them: Mapped[dict] = mapped_column(JSON, default=dict)  # 3F: tự thêm khách theo điều kiện
    tao_boi_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"))
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChienDichNguoi(Base):
    """Bảng nhân viên của chiến dịch: ai nhận cơ hội tự động, % (chia theo %), thứ tự (chia theo lượt)."""
    __tablename__ = "chien_dich_nguoi"
    __table_args__ = (UniqueConstraint("chien_dich_id", "nguoi_dung_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    chien_dich_id: Mapped[int] = mapped_column(ForeignKey("chien_dich.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    nhan_tu_dong: Mapped[bool] = mapped_column(Boolean, default=True)
    phan_tram: Mapped[int] = mapped_column(Integer, default=0)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)


class CoHoi(Base):
    """Cơ hội = 1 khách trong 1 chiến dịch. ket_qua: "mo" (đang thực hiện) / "thanh_cong" / "that_bai"."""
    __tablename__ = "co_hoi"
    __table_args__ = (Index("ix_co_hoi_cd_ket_qua", "chien_dich_id", "ket_qua"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    chien_dich_id: Mapped[int] = mapped_column(ForeignKey("chien_dich.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"), index=True)
    ten: Mapped[str] = mapped_column(String(255))
    noi_dung: Mapped[str] = mapped_column(Text, default="")
    lien_he_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_lien_he.id"), nullable=True)
    email: Mapped[str] = mapped_column(String(200), default="")
    sdt: Mapped[str] = mapped_column(String(20), default="")
    buoc_id: Mapped[int] = mapped_column(Integer, default=1)
    ket_qua: Mapped[str] = mapped_column(String(20), default="mo", index=True)
    phu_trach_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True, index=True)
    xac_suat: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doanh_thu: Mapped[int] = mapped_column(BigInteger, default=0)  # doanh thu dự kiến (đồng); 08/12/2026: BigInteger (PostgreSQL Integer chỉ tới ~2,1 tỷ)
    nguon: Mapped[str] = mapped_column(String(30), default="du_lieu_khach")
    chi_tiet_nguon: Mapped[str] = mapped_column(String(255), default="")
    so_tien: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # thành công: số tiền kiếm được
    ly_do_id: Mapped[int | None] = mapped_column(ForeignKey("ly_do_that_bai.id"), nullable=True)
    ly_do_ghi: Mapped[str] = mapped_column(Text, default="")
    ket_thuc_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    giao_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    tu_lay: Mapped[bool] = mapped_column(Boolean, default=False)  # người phụ trách tự lấy ở "Chưa có" (tính thời gian chờ)
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TraoDoiCoHoi(Base):
    """Trao đổi + dòng hệ thống trong 1 cơ hội."""
    __tablename__ = "trao_doi_co_hoi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    co_hoi_id: Mapped[int] = mapped_column(ForeignKey("co_hoi.id"), index=True)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    loai: Mapped[str] = mapped_column(String(20), default="ghi_chu")
    noi_dung: Mapped[str] = mapped_column(Text)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)


# ================================================================ 08/12/2026 Lượt 4A: bán hàng — danh mục + sản phẩm
class NhomSanPham(Base):
    """Danh mục sản phẩm dạng cây. Phần mềm cũ: lẫn loại hàng với thương hiệu -> ở đây thương hiệu / xuất xứ / đơn vị là danh mục riêng."""
    __tablename__ = "nhom_san_pham"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    cha_id: Mapped[int | None] = mapped_column(ForeignKey("nhom_san_pham.id"), nullable=True)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class ThuongHieu(Base):
    __tablename__ = "thuong_hieu"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class XuatXu(Base):
    """Xuất xứ = quốc gia (không phải thương hiệu)."""
    __tablename__ = "xuat_xu"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class DonViTinh(Base):
    __tablename__ = "don_vi_tinh"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class NguonDon(Base):
    """Nguồn đơn hàng — danh mục RIÊNG, khác nguồn khách."""
    __tablename__ = "nguon_don"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class HinhThucTT(Base):
    """Hình thức thanh toán (phần mềm cũ có mục trùng nghĩa: COD / Trả tiền mặt khi nhận hàng…)."""
    __tablename__ = "hinh_thuc_tt"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(120))
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class SanPham(Base):
    __tablename__ = "san_pham"
    __table_args__ = (Index("uq_san_pham_ma", "cong_ty_id", "ma", unique=True,
                            sqlite_where=text("xoa_luc IS NULL"), postgresql_where=text("xoa_luc IS NULL")),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(60))
    ten: Mapped[str] = mapped_column(String(255))
    nhom_id: Mapped[int | None] = mapped_column(ForeignKey("nhom_san_pham.id"), nullable=True, index=True)
    don_vi_id: Mapped[int | None] = mapped_column(ForeignKey("don_vi_tinh.id"), nullable=True)
    thuong_hieu_id: Mapped[int | None] = mapped_column(ForeignKey("thuong_hieu.id"), nullable=True)
    xuat_xu_id: Mapped[int | None] = mapped_column(ForeignKey("xuat_xu.id"), nullable=True)
    mo_ta_ngan: Mapped[str] = mapped_column(String(500), default="")
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    gia_le: Mapped[int] = mapped_column(BigInteger, default=0)
    gia_buon: Mapped[int] = mapped_column(BigInteger, default=0)
    gia_online: Mapped[int] = mapped_column(BigInteger, default=0)
    gia_mua: Mapped[int] = mapped_column(BigInteger, default=0)  # chỉ người có quyền "Lợi nhuận ĐH" thấy
    vat: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None = không chịu thuế
    dich_vu: Mapped[bool] = mapped_column(Boolean, default=False)
    trong_luong: Mapped[int | None] = mapped_column(Integer, nullable=True)  # gram
    ma_vach: Mapped[str] = mapped_column(String(60), default="")
    anh: Mapped[str | None] = mapped_column(String(255), nullable=True)  # đường dẫn tương đối trong thư mục dữ liệu
    ngung_ban: Mapped[bool] = mapped_column(Boolean, default=False)
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, onupdate=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ================================================================ 08/12/2026 Lượt 4B: đơn hàng bán
class DonHang(Base):
    """Đơn hàng bán. trang_thai: cho_duyet / da_duyet / hoan_thanh / da_huy. Tiền tính ở máy chủ (app/don_hang.py)."""
    __tablename__ = "don_hang"
    __table_args__ = (Index("ix_don_hang_ct_ngay", "cong_ty_id", "ngay_dat"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(40))
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"), index=True)
    ngay_dat: Mapped[date] = mapped_column(Date)
    nguoi_thuc_hien_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True, index=True)  # None chỉ khi hệ thống tạo
    nguon_don_id: Mapped[int | None] = mapped_column(ForeignKey("nguon_don.id"), nullable=True)
    hinh_thuc_tt_id: Mapped[int | None] = mapped_column(ForeignKey("hinh_thuc_tt.id"), nullable=True)
    ma_van_don: Mapped[str] = mapped_column(String(80), default="")
    dia_chi_giao: Mapped[str] = mapped_column(String(500), default="")
    chien_dich_id: Mapped[int | None] = mapped_column(ForeignKey("chien_dich.id"), nullable=True)
    co_hoi_id: Mapped[int | None] = mapped_column(ForeignKey("co_hoi.id"), nullable=True, index=True)
    bao_gia_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)  # 4D
    tien_hang: Mapped[int] = mapped_column(BigInteger, default=0)  # tổng thành tiền các dòng (đã trừ CK dòng, cộng VAT dòng)
    ck_kieu: Mapped[str] = mapped_column(String(4), default="d")  # "pt" (%) / "d" (đồng)
    ck_gia_tri: Mapped[float] = mapped_column(default=0)
    ck_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    vat: Mapped[float | None] = mapped_column(nullable=True)  # VAT đơn (%), None = không
    vat_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    phi_van_chuyen: Mapped[int] = mapped_column(BigInteger, default=0)
    phi_lap_dat: Mapped[int] = mapped_column(BigInteger, default=0)
    tong_cong: Mapped[int] = mapped_column(BigInteger, default=0)
    da_thu: Mapped[int] = mapped_column(BigInteger, default=0)  # 4C: tổng phiếu thu còn hiệu lực
    hinh_thuc: Mapped[str | None] = mapped_column(String(10), nullable=True)  # 4C: "lan_dau" / "tai_mua" (ghi lúc đơn thành Đã duyệt)
    trang_thai: Mapped[str] = mapped_column(String(20), default="cho_duyet", index=True)
    dieu_khoan: Mapped[str] = mapped_column(Text, default="")
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    duyet_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    duyet_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hoan_thanh_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    hoan_thanh_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    huy_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    huy_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ly_do_huy: Mapped[str] = mapped_column(Text, default="")
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)  # None = "Hệ thống"
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)


class DongBan(Base):
    """1 dòng sản phẩm của đơn hàng (loai="don") hoặc báo giá (loai="bao_gia"). Chụp lại mã / tên / giá lúc lên đơn."""
    __tablename__ = "dong_ban"
    __table_args__ = (Index("ix_dong_ban_cha", "loai", "cha_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    loai: Mapped[str] = mapped_column(String(10), default="don")
    cha_id: Mapped[int] = mapped_column(Integer)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    san_pham_id: Mapped[int | None] = mapped_column(ForeignKey("san_pham.id"), nullable=True, index=True)
    ma: Mapped[str] = mapped_column(String(60), default="")
    ten: Mapped[str] = mapped_column(String(255))
    don_vi: Mapped[str] = mapped_column(String(60), default="")
    so_luong: Mapped[float] = mapped_column(default=1)
    don_gia: Mapped[int] = mapped_column(BigInteger, default=0)
    ck_kieu: Mapped[str] = mapped_column(String(4), default="pt")
    ck_gia_tri: Mapped[float] = mapped_column(default=0)
    ck_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    vat: Mapped[float | None] = mapped_column(nullable=True)
    vat_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    thanh_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    gia_mua: Mapped[int] = mapped_column(BigInteger, default=0)  # chụp giá mua lúc lên đơn (lợi nhuận) — chỉ quyền "Lợi nhuận ĐH" thấy
    ghi_chu: Mapped[str] = mapped_column(String(500), default="")


class KyThanhToan(Base):
    """Kỳ thanh toán của đơn: tổng các kỳ = tổng cộng đơn. da_thu: phiếu thu trừ vào kỳ (4C)."""
    __tablename__ = "ky_thanh_toan"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    don_id: Mapped[int] = mapped_column(ForeignKey("don_hang.id"), index=True)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)
    noi_dung: Mapped[str] = mapped_column(String(255), default="")
    phan_tram: Mapped[float | None] = mapped_column(nullable=True)
    so_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    han: Mapped[date | None] = mapped_column(Date, nullable=True)
    da_thu: Mapped[int] = mapped_column(BigInteger, default=0)


class TraoDoiBan(Base):
    """Trao đổi + dòng hệ thống của đơn hàng (loai_cha="don") / báo giá ("bao_gia")."""
    __tablename__ = "trao_doi_ban"
    __table_args__ = (Index("ix_trao_doi_ban_cha", "loai_cha", "cha_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    loai_cha: Mapped[str] = mapped_column(String(10), default="don")
    cha_id: Mapped[int] = mapped_column(Integer)
    nguoi_dung_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    loai: Mapped[str] = mapped_column(String(20), default="ghi_chu")
    noi_dung: Mapped[str] = mapped_column(Text)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)


class PhieuThu(Base):
    """08/12/2026 Lượt 4C: phiếu thu tiền của đơn hàng. phan_bo = [{"ky": thứ tự kỳ, "so_tien"}] (tính lại mỗi khi thu / huỷ / sửa đơn)."""
    __tablename__ = "phieu_thu"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(40))
    don_id: Mapped[int] = mapped_column(ForeignKey("don_hang.id"), index=True)
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"), index=True)
    so_tien: Mapped[int] = mapped_column(BigInteger)
    ngay: Mapped[date] = mapped_column(Date, index=True)
    hinh_thuc_tt_id: Mapped[int | None] = mapped_column(ForeignKey("hinh_thuc_tt.id"), nullable=True)
    ky_thu_tu: Mapped[int] = mapped_column(Integer, default=0)  # kỳ bắt đầu trừ (người thu chọn)
    phan_bo: Mapped[list | None] = mapped_column(JSON, nullable=True)
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    huy_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    huy_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    ly_do_huy: Mapped[str] = mapped_column(Text, default="")


class BaoGia(Base):
    """08/12/2026 Lượt 4D: báo giá. Dòng sản phẩm ở dong_ban (loai="bao_gia"). trang_thai: cho_duyet / da_duyet; don_id = đơn đã tạo từ báo giá."""
    __tablename__ = "bao_gia"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ma: Mapped[str] = mapped_column(String(40))
    lan: Mapped[int] = mapped_column(Integer, default=1)  # lần báo giá cho khách
    khach_id: Mapped[int] = mapped_column(ForeignKey("khach_hang.id"), index=True)
    ngay_tao: Mapped[date] = mapped_column(Date)
    ngay_het_han: Mapped[date | None] = mapped_column(Date, nullable=True)
    nguoi_thuc_hien_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True, index=True)
    hinh_thuc_tt_id: Mapped[int | None] = mapped_column(ForeignKey("hinh_thuc_tt.id"), nullable=True)
    tieu_de: Mapped[str] = mapped_column(String(255), default="")
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    chien_dich_id: Mapped[int | None] = mapped_column(ForeignKey("chien_dich.id"), nullable=True)
    co_hoi_id: Mapped[int | None] = mapped_column(ForeignKey("co_hoi.id"), nullable=True, index=True)
    tien_hang: Mapped[int] = mapped_column(BigInteger, default=0)
    ck_kieu: Mapped[str] = mapped_column(String(4), default="d")
    ck_gia_tri: Mapped[float] = mapped_column(default=0)
    ck_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    vat: Mapped[float | None] = mapped_column(nullable=True)
    vat_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    phi_van_chuyen: Mapped[int] = mapped_column(BigInteger, default=0)
    phi_lap_dat: Mapped[int] = mapped_column(BigInteger, default=0)
    tong_cong: Mapped[int] = mapped_column(BigInteger, default=0)
    trang_thai: Mapped[str] = mapped_column(String(20), default="cho_duyet", index=True)
    dieu_khoan: Mapped[str] = mapped_column(Text, default="")
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    duyet_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    duyet_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    don_id: Mapped[int | None] = mapped_column(ForeignKey("don_hang.id"), nullable=True, index=True)
    tao_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    xoa_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PhapNhan(Base):
    """08/12/2026 Lượt 4F: pháp nhân bên bán (thông tin công ty in trên báo giá / đơn / phiếu thu / biên bản / hợp đồng). 1 cái mặc định."""
    __tablename__ = "phap_nhan"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten: Mapped[str] = mapped_column(String(255))
    dia_chi: Mapped[str] = mapped_column(String(500), default="")
    mst: Mapped[str] = mapped_column(String(30), default="")
    dien_thoai: Mapped[str] = mapped_column(String(50), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    website: Mapped[str] = mapped_column(String(200), default="")
    so_tk: Mapped[str] = mapped_column(String(50), default="")
    ngan_hang: Mapped[str] = mapped_column(String(200), default="")
    nguoi_dai_dien: Mapped[str] = mapped_column(String(120), default="")
    chuc_vu: Mapped[str] = mapped_column(String(120), default="")
    logo: Mapped[str] = mapped_column(Text, default="")  # data URL ảnh, ≤ ~300 KB
    mac_dinh: Mapped[bool] = mapped_column(Boolean, default=False)
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)



# ================================================================ 08/12/2026 Lượt 5A: mục tiêu doanh số (KPI nhẹ)
class MucTieu(Base):
    """Mục tiêu doanh thu 1 người trong 1 tháng (đồng). Mục tiêu phòng ban = tổng người trong phòng."""
    __tablename__ = "muc_tieu"
    __table_args__ = (UniqueConstraint("cong_ty_id", "nguoi_dung_id", "nam", "thang"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nguoi_dung_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    nam: Mapped[int] = mapped_column(Integer)
    thang: Mapped[int] = mapped_column(Integer)
    so_tien: Mapped[int] = mapped_column(BigInteger, default=0)
    sua_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)


# ================================================================ 08/12/2026 Lượt 5F: thông báo (chuông)
class ThongBao(Base):
    """1 thông báo cho 1 người. Gom: so = số đối tượng gộp (ids), dòng gộp mở danh sách (link)."""
    __tablename__ = "thong_bao"
    __table_args__ = (Index("ix_thong_bao_nhan", "cong_ty_id", "nguoi_nhan_id", "da_doc_luc"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    nguoi_nhan_id: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.id"), index=True)
    ma_loai: Mapped[str] = mapped_column(String(30))
    nhom: Mapped[str] = mapped_column(String(20))  # khach / cong_viec / ban_hang (tab)
    quan_trong: Mapped[bool] = mapped_column(Boolean, default=False)
    tieu_de: Mapped[str] = mapped_column(String(300))
    noi_dung: Mapped[str] = mapped_column(Text, default="")
    doi_tuong: Mapped[str] = mapped_column(String(30), default="")
    doi_tuong_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ids: Mapped[list] = mapped_column(JSON, default=list)
    so: Mapped[int] = mapped_column(Integer, default=1)
    link: Mapped[str] = mapped_column(String(200), default="")
    tu_nguoi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio, index=True)
    da_doc_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ================================================================ 09/12/2026 Lượt 6A: cổng nối sẵn (tổng đài, tin nhắn)
# Duy: "cứ cài vào đến lúc cần nối thì nó dễ". Mặc định TẮT; Quản trị bật + tạo mã -> dán địa chỉ nhận vào OmiCall / Chatwoot.
LOAI_CONG_NOI = ("omicall", "chatwoot")


class CongNoi(Base):
    """1 cổng nhận dữ liệu từ phần mềm ngoài cho 1 công ty. CHỈ NHẬN (CRM không gọi / không ghi gì sang phần mềm đó)."""
    __tablename__ = "cong_noi"
    __table_args__ = (UniqueConstraint("cong_ty_id", "loai"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    loai: Mapped[str] = mapped_column(String(20))
    bat: Mapped[bool] = mapped_column(Boolean, default=False)
    ma_bam: Mapped[str] = mapped_column(String(64), default="", index=True)  # sha256 của mã bí mật (mã gốc chỉ hiện 1 lần)
    cau_hinh: Mapped[dict] = mapped_column(JSON, default=dict)
    so_lan: Mapped[int] = mapped_column(Integer, default=0)
    nhan_cuoi_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    loi_cuoi: Mapped[str] = mapped_column(Text, default="")
    sua_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    sua_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)


class NhanNoi(Base):
    """Nhật ký từng lần nhận (giữ GIU_DONG dòng mới nhất / cổng) — để Quản trị xem phần mềm ngoài gửi gì, khớp khách nào."""
    __tablename__ = "nhan_noi"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_noi_id: Mapped[int] = mapped_column(ForeignKey("cong_noi.id", ondelete="CASCADE"), index=True)
    luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    ket_qua: Mapped[str] = mapped_column(String(20))  # ghi_khach / hop_cho / khong_khop / bo_qua / trung / loi
    ma_su_kien: Mapped[str] = mapped_column(String(200), default="", index=True)
    khach_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tom_tat: Mapped[str] = mapped_column(String(500), default="")
    du_lieu: Mapped[dict] = mapped_column(JSON, default=dict)


class YeuCauDangKy(Base):
    """Yêu cầu tự đăng ký tài khoản ở trang đăng nhập (10/12/2026, Duy: "làm phần đăng ký, chọn TAHICO hay VENTEK").

    CHƯA phải tài khoản: người đăng ký không đăng nhập được và không thấy dữ liệu nào cho tới khi Quản trị công ty đó duyệt
    (chọn nhóm quyền + phòng ban). mat_khau lưu bản băm, xoá khi đã xử lý."""
    __tablename__ = "yeu_cau_dang_ky"
    id: Mapped[int] = mapped_column(primary_key=True)
    cong_ty_id: Mapped[int] = mapped_column(ForeignKey("cong_ty.id"), index=True)
    ten_dang_nhap: Mapped[str] = mapped_column(String(80))
    ho_dem: Mapped[str] = mapped_column(String(150), default="")
    ten: Mapped[str] = mapped_column(String(60), default="")
    gioi_tinh: Mapped[str | None] = mapped_column(String(10), default="", nullable=True)
    email: Mapped[str | None] = mapped_column(String(200), default="", nullable=True)
    di_dong: Mapped[str | None] = mapped_column(String(20), default="", nullable=True)
    mat_khau: Mapped[str] = mapped_column(String(300), default="")  # đã băm (scrypt)
    ghi_chu: Mapped[str | None] = mapped_column(String(300), default="", nullable=True)  # người đăng ký: "em ở phòng ... " / lý do từ chối
    ip: Mapped[str | None] = mapped_column(String(64), default="", nullable=True)
    tao_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=bay_gio)
    trang_thai: Mapped[str] = mapped_column(String(10), default="cho", index=True)  # cho / da_duyet / tu_choi
    xu_ly_boi_id: Mapped[int | None] = mapped_column(ForeignKey("nguoi_dung.id"), nullable=True)
    xu_ly_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
