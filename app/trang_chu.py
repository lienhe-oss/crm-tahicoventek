"""Trang chủ + Người bán hàng xuất sắc (08/12/2026 Lượt 5E) — khảo sát lượt 5 mục 5.1, 5.8.

Trang chủ (mọi người đăng nhập): chào theo buổi, truy cập nhanh (theo quyền), việc hôm nay + quá hạn của mình, khách "Đừng quên"
của mình, khách mới được chia cho mình 7 ngày qua, doanh thu của mình (tháng này / tháng cao nhất năm / kỷ lục / % mục tiêu).
Không có Bảng tin (công ty trao đổi qua Zalo).

Người bán hàng xuất sắc (Bán hàng → tab đầu, ai có quyền Đơn hàng): doanh thu của mình + công ty, top 3, bảng xếp hạng cả công ty
(doanh số · doanh thu · đã thu · số đơn), doanh thu công ty theo ngày. Đơn không có người thực hiện -> "Hệ thống".
Cách tính giống báo cáo (đơn Đã duyệt / Hoàn thành, theo ngày đặt). Không bao giờ có giá mua / lợi nhuận.
"""
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import bao_cao as BC
from . import quyen as Q
from .bao_cao_khac import _theo_ngay_tien
from .bao_cao_nv import _ky_ra
from .bao_mat import NguoiDangDung
from .cong_viec import _iso, _utc
from .loc_khach import GIO_VN, _luc_utc, dk_dung_quen
from .models import CHINH, CongViec, DonHang, GiaiDoan, KhachHang, NhatKy, bay_gio

HE_THONG = "Hệ thống"
TOI_DA = 20


def _chao(luc: datetime) -> str:
    g = luc.hour
    # 10/12/2026 (KT-14): trước "g < 14" gom luôn 0h–3h vào "trưa"; nay trưa chỉ 11h–14h, 0h–4h là buổi tối
    return "Chào buổi sáng" if 4 <= g < 11 else "Chào buổi trưa" if 11 <= g < 14 else "Chào buổi chiều" if 14 <= g < 18 else "Chào buổi tối"


def _thang_cot(s: Session):
    return func.strftime("%Y-%m", DonHang.ngay_dat) if s.bind.dialect.name == "sqlite" else func.to_char(DonHang.ngay_dat, "YYYY-MM")


def _theo_thang(s: Session, ct: int, nguoi: int | None, ca_cong_ty: bool) -> dict[str, int]:
    """{"YYYY-MM": doanh thu} của 1 người (hoặc cả công ty) mọi lúc."""
    cot = _thang_cot(s)
    dk = [DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH)]
    if not ca_cong_ty:
        dk.append(DonHang.nguoi_thuc_hien_id == nguoi)
    return {m: int(v or 0) for m, v in s.execute(select(cot, func.sum(DonHang.tong_cong)).where(*dk).group_by(cot))}


def _ba_moc(thang: dict[str, int], hom_nay: date) -> dict:
    """Tháng này · tháng cao nhất năm nay · kỷ lục (tháng cao nhất mọi lúc)."""
    nay = hom_nay.strftime("%Y-%m")
    nam = [(m, v) for m, v in thang.items() if m.startswith(str(hom_nay.year)) and v > 0]
    cao = max(nam, key=lambda x: x[1], default=None)
    kl = max(((m, v) for m, v in thang.items() if v > 0), key=lambda x: x[1], default=None)
    mo = lambda x: {"thang": x[0], "gt": x[1]} if x else None  # noqa: E731
    return {"thang_nay": thang.get(nay, 0), "cao_nhat_nam": mo(cao), "ky_luc": mo(kl)}


# ================================================================ Trang chủ
def trang_chu(s: Session, nd: NguoiDangDung) -> dict:
    ct, toi = nd.cong_ty_id, nd.nguoi.id
    luc = bay_gio()
    hom_nay = BC.hom_nay()
    het_ngay = _luc_utc(hom_nay + timedelta(days=1))
    # Việc hôm nay + quá hạn (chưa xong, chưa huỷ) mình thực hiện
    dk_viec = [CongViec.cong_ty_id == ct, CongViec.xoa_luc.is_(None), CongViec.nguoi_lam_id == toi,
               CongViec.trang_thai.not_in(("xong", "huy")), CongViec.ket_thuc < het_ngay]
    so_viec = s.scalar(select(func.count()).select_from(CongViec).where(*dk_viec)) or 0
    viec = s.scalars(select(CongViec).where(*dk_viec).order_by(CongViec.ket_thuc).limit(TOI_DA)).all()
    # Khách "Đừng quên" của mình
    dk_k = [KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH, KhachHang.phu_trach_id == toi]
    dq = [*dk_k, *dk_dung_quen(s, ct, luc)]
    so_dq = s.scalar(select(func.count()).select_from(KhachHang).where(*dq)) or 0
    ten_gd = dict(s.execute(select(GiaiDoan.id, GiaiDoan.ten).where(GiaiDoan.cong_ty_id == ct)).all())
    ds_dq = s.execute(select(KhachHang.id, KhachHang.ten, KhachHang.giai_doan_id, func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc).label("moc"))
                      .where(*dq).order_by(func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc)).limit(TOI_DA)).all()
    # Khách mới được chia cho mình 7 ngày qua: người khác đổi phụ trách sang mình, hoặc người khác tạo khách giao mình
    tu = luc - timedelta(days=7)
    chia = {}
    for kid, sau, ai, khi in s.execute(select(NhatKy.doi_tuong_id, NhatKy.sau, NhatKy.nguoi_dung_id, NhatKy.luc).where(
            NhatKy.cong_ty_id == ct, NhatKy.doi_tuong == "khach", NhatKy.hanh_dong == "doi_phu_trach", NhatKy.luc >= tu)):
        if (sau or {}).get("phu_trach_id") == toi and ai != toi:
            chia[kid] = max(chia.get(kid, khi), khi)
    for kid, khi in s.execute(select(KhachHang.id, KhachHang.tao_luc).where(*dk_k, KhachHang.tao_luc >= tu, KhachHang.tao_boi_id != toi)):
        chia.setdefault(kid, khi)
    ds_chia = []
    if chia:
        con = dict(s.execute(select(KhachHang.id, KhachHang.ten).where(*dk_k, KhachHang.id.in_(list(chia)))).all())  # còn là khách của mình
        ds_chia = sorted(({"id": k, "ten": con[k], "luc": _iso(_utc(v))} for k, v in chia.items() if k in con), key=lambda x: x["luc"], reverse=True)
    # Doanh thu của mình
    tien = None
    if nd.co("don_hang", Q.T) or BC.ds_muc_tieu_nguoi(s, ct, toi, hom_nay.year)[hom_nay.month - 1]:
        moc = _ba_moc(_theo_thang(s, ct, toi, False), hom_nay)
        mt = BC.ds_muc_tieu_nguoi(s, ct, toi, hom_nay.year)[hom_nay.month - 1]
        tien = {**moc, "muc_tieu": mt, "pt": BC.pt(moc["thang_nay"], mt) if mt else None}
    gio = luc.astimezone(GIO_VN)
    return {"ten": nd.nguoi.ho_ten, "chao": _chao(gio), "hom_nay": hom_nay.isoformat(),
            "nhanh": {"tao_viec": nd.co("cong_viec", Q.TH), "them_khach": nd.co("khach_hang", Q.TH), "tao_don": nd.co("don_hang", Q.TH),
                      "muc_tieu": nd.co("muc_tieu", Q.T)},
            "viec": {"so": so_viec, "ds": [{"id": c.id, "ma": c.ma, "ten": c.ten, "ket_thuc": _iso(c.ket_thuc), "qua_han": _utc(c.ket_thuc) < luc,
                                            "muc_do": c.muc_do} for c in viec]},
            "dung_quen": {"so": so_dq, "ds": [{"id": x.id, "ten": x.ten, "giai_doan": ten_gd.get(x.giai_doan_id, ""),
                                               "so_ngay": (luc - _utc(x.moc)).days} for x in ds_dq]},
            "khach_chia": {"so": len(ds_chia), "ds": ds_chia[:TOI_DA]},
            "doanh_thu": tien}


# ================================================================ Người bán hàng xuất sắc
def xep_hang(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    nd.can("don_hang", Q.T, "Nhóm quyền của bạn chưa được xem bán hàng.")
    ct, toi = nd.cong_ty_id, nd.nguoi.id
    hom_nay = BC.hom_nay()
    a, b = BC.ky(L, "tg")
    ten = BC.ten_nguoi(s, ct)
    don = BC.so_don(s, ct, a, b, None)
    thu = BC.da_thu(s, ct, a, b, None)
    bang = []
    for k in set(don) | set(thu):
        x = don.get(k, {})
        bang.append({"id": k, "ten": ten.get(k, "?") if k else HE_THONG, "doanh_so": x.get("doanh_so", 0), "doanh_thu": x.get("doanh_thu", 0),
                     "da_thu": thu.get(k, 0), "don": x.get("don", 0)})
    bang.sort(key=lambda x: (-x["doanh_thu"], -x["doanh_so"], x["ten"]))
    for i, x in enumerate(bang, 1):
        x["hang"] = i
    # Doanh thu công ty theo ngày trong kỳ (kỳ cụ thể; Mọi lúc -> 12 tháng gần nhất theo tháng)
    a2 = a or date(hom_nay.year - 1, hom_nay.month, 1)
    b2 = b or hom_nay + timedelta(days=1)
    nhan, gt = _theo_ngay_tien(s.execute(select(DonHang.ngay_dat, DonHang.tong_cong).where(
        DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH), *BC.dk_ngay(DonHang.ngay_dat, a2, b2))).all(), a2, b2)
    return {**_ky_ra(a, b), "toi": {**_ba_moc(_theo_thang(s, ct, toi, False), hom_nay), "hang": next((x["hang"] for x in bang if x["id"] == toi), None)},
            "cong_ty": _ba_moc(_theo_thang(s, ct, None, True), hom_nay), "top": bang[:3], "bang": bang,
            "tong": {k: sum(x[k] for x in bang) for k in ("doanh_so", "doanh_thu", "da_thu", "don")},
            "theo_ngay": {"nhan": nhan, "gt": gt}}
