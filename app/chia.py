"""Chia cơ hội + việc chạy sau khi cơ hội có kết quả — 07/12/2026 Lượt 3B (khung).

3B: cơ hội tạo không có người phụ trách -> nằm ở "Chưa có" (chưa tự chia).
Phần 3C làm chia tự động (đều / lượt / %), 3E làm chuyển sang chiến dịch khác khi thành công / thất bại, 3F đổi MQH theo sự kiện.
"""
from sqlalchemy.orm import Session

from .bao_mat import NguoiDangDung
from .models import ChienDich, CoHoi, KhachHang


def chia_mot(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi) -> int | None:
    """Giao 1 cơ hội chưa có người phụ trách theo cách chia của chiến dịch. Trả người được giao (None = để "Chưa có")."""
    return None


def dat_npt_khach(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi):
    """Chiến dịch bật "Khi chia cơ hội thì đặt luôn người phụ trách khách hàng" (3C)."""
    return None


def sau_ket_qua(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi, k: KhachHang):
    """Cơ hội vừa thành công / thất bại (3E: tạo cơ hội ở chiến dịch đích; 3F: đổi MQH)."""
    return None
