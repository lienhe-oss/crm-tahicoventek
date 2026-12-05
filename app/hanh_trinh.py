"""Hành trình khách hàng (kanban theo mối quan hệ) — 05/12/2026 Lượt 1E.

Mối quan hệ (MQH) được xếp vào các GIAI ĐOẠN (thư mục) chỉ để HIỂN THỊ — kéo thả không đổi dữ liệu khách.
Bố cục lưu chung cho cả công ty ở cong_ty.hanh_trinh = [{"ten": "...", "mqh": [id, ...]}, ...]; người có quyền
"Cài đặt CRM" (sửa) mới đổi được. Số khách đếm trong phạm vi người đang xem được thấy (không lộ số của phòng khác).
"""
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CHINH, CongTy, GiaiDoan, KhachHang

# Bố cục mặc định theo tên MQH mặc định (mac_dinh.GIAI_DOAN); MQH không khớp tên nào -> giai đoạn "Chưa xếp".
MAC_DINH = [
    ("Tìm hiểu", ["Mới tiếp nhận", "Đang xác định nhu cầu"]),
    ("Nuôi dưỡng", ["Khách hàng mục tiêu", "Khách hàng tiềm năng"]),
    ("Đã mua", ["Khách hàng"]),
    ("Dừng", ["Ngoài tệp mục tiêu", "Dữ liệu không hợp lệ", "Thất bại"]),
]
CHUA_XEP = "Chưa xếp"
TOI_DA_NHOM = 20


def bo_cuc(s: Session, ct: int) -> list[dict]:
    """Bố cục đã làm sạch: bỏ MQH đã xoá / trùng, MQH mới (chưa nằm trong giai đoạn nào) vào "Chưa xếp"."""
    gd = s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == ct).order_by(GiaiDoan.thu_tu, GiaiDoan.id)).all()
    theo_id = {g.id: g for g in gd}
    luu = s.get(CongTy, ct).hanh_trinh
    if not luu:
        theo_ten = {g.ten: g.id for g in gd}
        luu = [{"ten": t, "mqh": [theo_ten[x] for x in ds if x in theo_ten]} for t, ds in MAC_DINH]
    da, ra = set(), []
    for n in luu:
        ids = []
        for i in n.get("mqh") or []:
            if i in theo_id and i not in da:
                ids.append(i)
                da.add(i)
        ra.append({"ten": n.get("ten") or CHUA_XEP, "mqh": ids})
    thieu = [g.id for g in gd if g.id not in da and not g.an]
    if thieu:
        cx = next((n for n in ra if n["ten"] == CHUA_XEP), None)
        if not cx:
            cx = {"ten": CHUA_XEP, "mqh": []}
            ra.append(cx)
        cx["mqh"] += thieu
    return ra


def xem(s: Session, nd: NguoiDangDung) -> dict:
    dem = dict(s.execute(select(KhachHang.giai_doan_id, func.count()).where(
        *K.dieu_kien_xem(s, nd), KhachHang.trang_thai == CHINH).group_by(KhachHang.giai_doan_id)).all())
    tong = sum(dem.values())
    an = {g.id for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == nd.cong_ty_id, GiaiDoan.an.is_(True)))}
    nhom = []
    for n in bo_cuc(s, nd.cong_ty_id):
        # MQH đã ẩn mà không còn khách thì không cần hiện thẻ.
        the = [{"id": i, "so": dem.get(i, 0), "phan_tram": round(dem.get(i, 0) * 100 / tong, 1) if tong else 0}
               for i in n["mqh"] if i not in an or dem.get(i)]
        nhom.append({"ten": n["ten"], "mqh": the, "so": sum(t["so"] for t in the)})
    return {"nhom": nhom, "tong": tong, "sua_duoc": nd.co("cai_dat_crm", Q.S)}


def luu(s: Session, nd: NguoiDangDung, du_lieu) -> dict:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    ds = du_lieu.get("nhom") if isinstance(du_lieu, dict) else None
    if not isinstance(ds, list) or not ds:
        raise HTTPException(400, "Cần ít nhất 1 giai đoạn.")
    if len(ds) > TOI_DA_NHOM:
        raise HTTPException(400, f"Tối đa {TOI_DA_NHOM} giai đoạn.")
    co = set(s.scalars(select(GiaiDoan.id).where(GiaiDoan.cong_ty_id == nd.cong_ty_id)))
    da, moi = set(), []
    for n in ds:
        if not isinstance(n, dict):
            raise HTTPException(400, "Giai đoạn không hợp lệ.")
        ten = str(n.get("ten") or "").strip()
        if not ten or len(ten) > 60:
            raise HTTPException(400, "Tên giai đoạn phải có, tối đa 60 ký tự.")
        try:
            ids = [int(i) for i in n.get("mqh") or []]
        except (TypeError, ValueError):
            raise HTTPException(400, "Mối quan hệ không hợp lệ.")
        for i in ids:
            if i not in co:
                raise HTTPException(400, "Mối quan hệ không thuộc công ty này.")
            if i in da:
                raise HTTPException(400, "1 mối quan hệ chỉ nằm trong 1 giai đoạn.")
            da.add(i)
        moi.append({"ten": ten, "mqh": ids})
    ct = s.get(CongTy, nd.cong_ty_id)
    K.ghi_nhat_ky(s, nd, "hanh_trinh", ct.id, "sua", truoc={"nhom": bo_cuc(s, ct.id)}, sau={"nhom": moi})
    ct.hanh_trinh = moi
    s.flush()
    return xem(s, nd)
