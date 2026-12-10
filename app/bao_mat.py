"""Đăng nhập, phiên, quyền.

- Mật khẩu băm bằng scrypt (thư viện chuẩn Python, không cần cài thêm).
- Mã phiên ngẫu nhiên nằm trong cookie HttpOnly; cơ sở dữ liệu chỉ giữ bản băm sha256 (lộ CSDL cũng không dùng được phiên).
- Chặn đoán mật khẩu: sai 5 lần / 15 phút -> khoá cặp (tên đăng nhập + địa chỉ) đó 15 phút (+ trần rộng theo tên / theo địa chỉ).
"""
import base64
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, quyen as Q
from .models import NguoiDung, NhomQuyen, PhienDangNhap, ThanhVien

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


def kiem_do_manh(mk):
    if not isinstance(mk, str):  # 10/12/2026 (KT-05): số / danh sách làm máy chủ lỗi 500
        raise HTTPException(400, "Mật khẩu không hợp lệ.")
    if len(mk) < 8:
        raise HTTPException(400, "Mật khẩu phải có ít nhất 8 ký tự.")


# ---- Chặn đoán mật khẩu (giữ trong bộ nhớ; khởi động lại thì xoá — chấp nhận được) ----
# 10/12/2026 (kiểm thử KT-02): trước chỉ khoá theo TÊN -> ai gõ sai 5 lần tên "qt" là Quản trị bị khoá 15 phút (từ chối dịch vụ), và
# mỗi tên bịa tạo 1 mục không bao giờ dọn. Nay: 5 lần sai / 15 phút khoá CẶP (tên + địa chỉ) — người khác đoán sai không làm
# chủ tài khoản bị khoá; kèm 2 trần rộng hơn chống đoán rải nhiều địa chỉ: 30 lần / tên và 30 lần / địa chỉ. Mục cũ được dọn.
_sai: dict[str, list[float]] = {}
SAI_TOI_DA, KHOA_GIAY = 5, 15 * 60
SAI_TOI_DA_TEN, SAI_TOI_DA_IP, TRAN_MUC = 30, 30, 20000


def _khoa(ten: str, ip: str) -> tuple[tuple[str, int], ...]:
    ten = ten.lower()[:200]
    return ((f"n:{ten}|{ip}", SAI_TOI_DA), (f"t:{ten}", SAI_TOI_DA_TEN), (f"i:{ip}", SAI_TOI_DA_IP))


def _gan(khoa: str) -> list[float]:
    gan = [t for t in _sai.get(khoa, []) if time.time() - t < KHOA_GIAY]
    if gan:
        _sai[khoa] = gan
    else:
        _sai.pop(khoa, None)
    return gan


def bi_khoa(ten: str, ip: str = "") -> bool:
    return any(len(_gan(k)) >= toi_da for k, toi_da in _khoa(ten, ip))


def ghi_sai(ten: str, ip: str = ""):
    if len(_sai) > TRAN_MUC:  # dọn mục hết hạn; vẫn quá nhiều (bị dội tên bịa) thì xoá hết — chỉ mất bộ đếm, không hại ai
        for k in list(_sai):
            _gan(k)
        if len(_sai) > TRAN_MUC:
            _sai.clear()
    for k, _ in _khoa(ten, ip):
        _sai.setdefault(k, []).append(time.time())


def xoa_sai(ten: str, ip: str = ""):
    _sai.pop(_khoa(ten, ip)[0][0], None)


# 10/12/2026 (KT-13): cổng nối /api/noi/... không đăng nhập -> đoán sai mã quá 20 lần / 15 phút từ 1 địa chỉ thì tạm từ chối địa chỉ đó
# (mã đúng của tổng đài / Chatwoot vẫn vào được từ địa chỉ khác; mã đúng không bị tính là sai).
_noi_sai: dict[str, list[float]] = {}
NOI_SAI_TOI_DA = 20


def noi_bi_khoa(ip: str) -> bool:
    gan = [t for t in _noi_sai.get(ip, []) if time.time() - t < KHOA_GIAY]
    if gan:
        _noi_sai[ip] = gan
    else:
        _noi_sai.pop(ip, None)
    return len(gan) >= NOI_SAI_TOI_DA


def noi_ghi_sai(ip: str):
    if len(_noi_sai) > TRAN_MUC:
        _noi_sai.clear()
    _noi_sai.setdefault(ip, []).append(time.time())


# 10/12/2026: giới hạn gửi đăng ký — 5 lần / giờ / địa chỉ
_dk: dict[str, list[float]] = {}
DK_TOI_DA, DK_GIAY = 5, 3600


def dk_bi_khoa(ip: str) -> bool:
    gan = [t for t in _dk.get(ip, []) if time.time() - t < DK_GIAY]
    if gan:
        _dk[ip] = gan
    else:
        _dk.pop(ip, None)
    return len(gan) >= DK_TOI_DA


def dk_ghi(ip: str):
    if len(_dk) > TRAN_MUC:
        _dk.clear()
    _dk.setdefault(ip, []).append(time.time())


def ip_khach(request: Request) -> str:
    """Địa chỉ người dùng thật. Máy chủ chỉ nghe 127.0.0.1 sau Cloudflare Tunnel -> khi kết nối đến từ chính máy thì tin tiêu đề của Cloudflare."""
    ip = request.client.host if request.client else ""
    if ip in ("127.0.0.1", "::1", ""):
        ip = (request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "").split(",")[0] or ip).strip()
    return ip[:64]


_GIA: list[str] = []


def bam_gia() -> str:
    """Bản băm giả để tên đăng nhập không có thật cũng tốn thời gian băm như tên có thật (KT-04: không dò được tên qua thời gian trả lời)."""
    if not _GIA:
        _GIA.append(bam_mat_khau(secrets.token_urlsafe(12)))
    return _GIA[0]


def huy_phien_cua(s: Session, nguoi_id: int, giu_id: int | None = None):
    """10/12/2026 (KT-03): đổi / đặt lại mật khẩu thì đá mọi phiên đang mở của người đó (trừ phiên giu_id = chính phiên đang đổi)."""
    for p in s.scalars(select(PhienDangNhap).where(PhienDangNhap.nguoi_dung_id == nguoi_id)):
        if p.id != giu_id:
            s.delete(p)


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
    """Người đang dùng + quyền ở công ty đang chọn (05/12/2026 Lượt 0: theo nhóm quyền, không còn 4 vai trò cố định)."""
    nguoi: NguoiDung
    phien: PhienDangNhap | None
    thanh_vien: ThanhVien | None  # None = chưa chọn công ty / không còn quyền ở công ty đó
    nhom: NhomQuyen | None = None
    quyen: dict = field(default_factory=dict)

    @property
    def cong_ty_id(self) -> int:
        if not self.thanh_vien:
            raise HTTPException(403, "Chưa chọn công ty hoặc không có quyền ở công ty này.")
        return self.thanh_vien.cong_ty_id

    def la_admin(self) -> bool:
        """Nhóm Admin (khoá, đủ quyền)."""
        return bool(self.nhom and self.nhom.khoa)

    def co(self, dong: str, cot: str = Q.T) -> bool:
        return cot in self.quyen.get(dong, [])

    def can(self, dong: str, cot: str = Q.T, loi: str = "Bạn không có quyền làm việc này."):
        if not self.co(dong, cot):
            raise HTTPException(403, loi)

    def xem_tat_ca_khach(self) -> bool:
        return self.co("khach_hang", Q.A)


def nguoi_tu_thanh_vien(s: Session, nguoi: NguoiDung, phien, tv: ThanhVien | None) -> NguoiDangDung:
    nhom = s.get(NhomQuyen, tv.nhom_quyen_id) if tv and tv.nhom_quyen_id else None
    if nhom and tv and nhom.cong_ty_id != tv.cong_ty_id:
        nhom = None
    return NguoiDangDung(nguoi, phien, tv, nhom, Q.quyen_cua(nhom))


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
    return nguoi_tu_thanh_vien(s, nguoi, p, tv)


def _utc(d: datetime) -> datetime:
    # SQLite trả ngày giờ không kèm múi giờ -> coi là UTC.
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
