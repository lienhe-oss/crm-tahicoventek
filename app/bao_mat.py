"""Đăng nhập, phiên, quyền.

- Mật khẩu băm bằng scrypt (thư viện chuẩn Python, không cần cài thêm).
- Mã phiên ngẫu nhiên nằm trong cookie HttpOnly; cơ sở dữ liệu chỉ giữ bản băm sha256 (lộ CSDL cũng không dùng được phiên).
- Chặn đoán mật khẩu: sai 5 lần / 15 phút -> khoá tên đăng nhập đó 15 phút.
"""
import base64
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .models import KE_TOAN_KHO, QUAN_TRI, TRUONG_BO_PHAN, NguoiDung, PhienDangNhap, ThanhVien

_N, _R, _P = 2 ** 14, 8, 1


def bam_mat_khau(mk: str) -> str:
    muoi = secrets.token_bytes(16)
    h = hashlib.scrypt(mk.encode(), salt=muoi, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(muoi).decode()}${base64.b64encode(h).decode()}"


def kiem_mat_khau(mk: str, da_bam: str) -> bool:
    try:
        _, n, r, p, muoi, h = da_bam.split("$")
        tinh = hashlib.scrypt(mk.encode(), salt=base64.b64decode(muoi), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(tinh, base64.b64decode(h))
    except Exception:
        return False


def kiem_do_manh(mk: str):
    if len(mk) < 8:
        raise HTTPException(400, "Mật khẩu phải có ít nhất 8 ký tự.")


# ---- Chặn đoán mật khẩu (giữ trong bộ nhớ; khởi động lại thì xoá — chấp nhận được) ----
_sai: dict[str, list[float]] = {}
SAI_TOI_DA, KHOA_GIAY = 5, 15 * 60


def bi_khoa(ten: str) -> bool:
    gan = [t for t in _sai.get(ten.lower(), []) if time.time() - t < KHOA_GIAY]
    _sai[ten.lower()] = gan
    return len(gan) >= SAI_TOI_DA


def ghi_sai(ten: str):
    _sai.setdefault(ten.lower(), []).append(time.time())


def xoa_sai(ten: str):
    _sai.pop(ten.lower(), None)


def _bam_phien(ma: str) -> str:
    return hashlib.sha256(ma.encode()).hexdigest()


def tao_phien(s: Session, nguoi: NguoiDung, cong_ty_id: int | None) -> str:
    ma = secrets.token_urlsafe(32)
    s.add(PhienDangNhap(ma_bam=_bam_phien(ma), nguoi_dung_id=nguoi.id, cong_ty_id=cong_ty_id,
                        het_han=datetime.now(timezone.utc) + timedelta(hours=config.PHIEN_GIO)))
    return ma


def huy_phien(s: Session, ma: str | None):
    if ma:
        p = s.scalar(select(PhienDangNhap).where(PhienDangNhap.ma_bam == _bam_phien(ma)))
        if p:
            s.delete(p)


@dataclass
class NguoiDangDung:
    nguoi: NguoiDung
    phien: PhienDangNhap
    thanh_vien: ThanhVien | None  # None = chưa chọn công ty / không còn quyền ở công ty đó

    @property
    def cong_ty_id(self) -> int:
        if not self.thanh_vien:
            raise HTTPException(403, "Chưa chọn công ty hoặc không có quyền ở công ty này.")
        return self.thanh_vien.cong_ty_id

    @property
    def vai_tro(self) -> str:
        return self.thanh_vien.vai_tro if self.thanh_vien else ""

    def la_quan_tri(self) -> bool:
        return self.vai_tro == QUAN_TRI

    def can_quan_tri(self):
        if not self.la_quan_tri():
            raise HTTPException(403, "Chỉ Quản trị được làm việc này.")

    def xem_duoc_khach(self) -> bool:
        return self.vai_tro != KE_TOAN_KHO

    def la_truong(self) -> bool:
        return self.vai_tro == TRUONG_BO_PHAN


def lay_nguoi(request: Request, s: Session) -> NguoiDangDung:
    ma = request.cookies.get(config.TEN_COOKIE)
    if not ma:
        raise HTTPException(401, "Chưa đăng nhập.")
    p = s.scalar(select(PhienDangNhap).where(PhienDangNhap.ma_bam == _bam_phien(ma)))
    if not p or _utc(p.het_han) < datetime.now(timezone.utc):
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn, mời đăng nhập lại.")
    nguoi = s.get(NguoiDung, p.nguoi_dung_id)
    if not nguoi or not nguoi.dang_dung:
        raise HTTPException(401, "Tài khoản đã bị khoá.")
    tv = None
    if p.cong_ty_id:
        tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi.id,
                                              ThanhVien.cong_ty_id == p.cong_ty_id, ThanhVien.dang_dung.is_(True)))
    return NguoiDangDung(nguoi, p, tv)


def _utc(d: datetime) -> datetime:
    # SQLite trả ngày giờ không kèm múi giờ -> coi là UTC.
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
