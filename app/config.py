"""Cấu hình CRM — đọc từ biến môi trường (máy chủ đặt trong .env của Docker).

04/11/2026: máy chủ dùng PostgreSQL (CRM_DB=postgresql+psycopg://...), laptop / test dùng SQLite 1 file.
"""
import os
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
THU_MUC_DU_LIEU = Path(os.environ.get("CRM_DATA", GOC / "du_lieu"))
THU_MUC_DU_LIEU.mkdir(parents=True, exist_ok=True)

# 09/12/2026: CRM_DB_EP (chỉ dùng khi thử) ép mọi test chạy trên CSDL khác (vd PostgreSQL) dù test tự đặt CRM_DB = SQLite tạm.
DB_URL = os.environ.get("CRM_DB_EP") or os.environ.get("CRM_DB") or f"sqlite:///{(THU_MUC_DU_LIEU / 'crm.db').as_posix()}"

# Phiên đăng nhập giữ 12 giờ (1 ca làm việc), hết thì đăng nhập lại.
PHIEN_GIO = int(os.environ.get("CRM_PHIEN_GIO", "12"))
# Cookie chỉ gửi qua https khi chạy sau Cloudflare (máy chủ đặt CRM_HTTPS=1).
COOKIE_HTTPS = os.environ.get("CRM_HTTPS", "0") == "1"
TEN_COOKIE = "crm_phien"
# 10/12/2026: tự đăng ký ở trang đăng nhập (chờ Quản trị duyệt). CRM_DANG_KY=0 để tắt hẳn.
DANG_KY_BAT = os.environ.get("CRM_DANG_KY", "1") != "0"

VERSION = (GOC / "VERSION").read_text(encoding="utf-8").strip() if (GOC / "VERSION").exists() else "0.0.0"
