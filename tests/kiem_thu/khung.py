"""Khung dùng chung cho các thử nghiệm của người kiểm thử độc lập (10/12/2026).
CSDL TẠM (thư mục tạm), không đụng dữ liệu thật. Dùng: from khung import *
"""
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="crm_kt_")
os.environ["CRM_DATA"] = TMP
os.environ["CRM_DB"] = f"sqlite:///{Path(TMP, 'kt.db').as_posix()}"
if os.environ.get("KT_PG"):  # chạy trên PostgreSQL thử (.pg_thu, cổng 55432) — dữ liệu tạm
    import subprocess
    _psql = str(Path(__file__).resolve().parent.parent.parent / ".pg_thu/Library/bin/psql.exe")
    for _q in ("drop database if exists crm_kt", "create database crm_kt"):
        subprocess.run([_psql, "-h", "127.0.0.1", "-p", "55432", "-U", "crm", "-d", "postgres", "-qc", _q], check=True)
    os.environ["CRM_DB_EP"] = "postgresql+psycopg://crm@127.0.0.1:55432/crm_kt"
for k in ("CRM_THU_HOI_TU_DONG", "CRM_NHAC_TU_DONG", "CRM_TU_THEM_TU_DONG", "CRM_THONG_BAO_TU_DONG"):
    os.environ[k] = "0"
os.environ["PYTHONIOENCODING"] = "utf-8"
GOC = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(GOC))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import db, mac_dinh, quyen as Q  # noqa: E402
from app.main import app  # noqa: E402
from app.models import BoPhan, NhomQuyen, ThanhVien  # noqa: E402

MK = "matkhau123"
KET_QUA = []


def kiem(dk, ten, chi_tiet=""):
    print(("  OK   " if dk else "  LỖI  ") + ten + (f"   [{chi_tiet}]" if chi_tiet and not dk else ""))
    KET_QUA.append((bool(dk), ten))
    return dk


NGUOI = [  # (tên đăng nhập, nhóm, phòng)
    ("qt", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("bgd", "Ban Giám Đốc", "BAN GIÁM ĐỐC"), ("sa", "Sales Admin", "P. KINH DOANH"),
    ("tn", "Trưởng nhóm kinh doanh", "Team Bán lẻ"), ("nv1", "Nhân viên kinh doanh", "Team Bán lẻ"),
    ("nv2", "Nhân viên kinh doanh", "Team Bán lẻ"), ("nv3", "Nhân viên kinh doanh", "Team CSKH"),
    ("kt", "Kế toán", "P. KẾ TOÁN"), ("kho", "Kho", "KHO - VẬN"), ("cx", "Chỉ xem", "P. KINH DOANH"),
    ("mk", "Marketing", "P. MARKETING"), ("nghi", "Nhân viên kinh doanh", "Team Bán lẻ"),
]
IDS = {}


def chuan_bi():
    db.tao_bang()
    with db.phien() as s:
        for ma, ten in (("ventek", "VENTEK"), ("tahico", "TAHICO")):
            ct = mac_dinh.tao_cong_ty(s, ma, ten)
            for t, nhom, phong in (NGUOI if ma == "ventek" else [("tahq", Q.NHOM_ADMIN, "BAN GIÁM ĐỐC"), ("tahnv", "Nhân viên kinh doanh", "Team Bán lẻ")]):
                n = mac_dinh.tao_nguoi(s, t, t.upper(), MK)
                nq = s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == ct.id, NhomQuyen.ten == nhom))
                bp = s.scalar(select(BoPhan).where(BoPhan.cong_ty_id == ct.id, BoPhan.ten == phong))
                s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=ct.id, nhom_quyen_id=nq.id, bo_phan_id=bp.id, chuc_vu="Nhân viên",
                                dang_dung=(t != "nghi")))
                IDS[t] = n.id
    return IDS


def vao(ten, mk=MK) -> TestClient:
    c = TestClient(app, raise_server_exceptions=False)
    c.headers["X-CRM"] = "1"
    r = c.post("/api/dang-nhap", json={"ten_dang_nhap": ten, "mat_khau": mk})
    assert r.status_code == 200, (ten, r.status_code, r.text)
    return c


def tong_ket():
    loi = [t for ok, t in KET_QUA if not ok]
    print(f"\nTỔNG: {len(KET_QUA) - len(loi)}/{len(KET_QUA)} đạt; {len(loi)} lỗi")
    for t in loi:
        print("  - " + t)
