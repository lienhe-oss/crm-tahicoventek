"""Luật thu hồi khách + nhắc "Sắp thu hồi" — 06/12/2026 Lượt 1G.

Bảng luật (Cài đặt -> Luật thu hồi khách): mỗi mối quan hệ (MQH) -> nhắc người phụ trách sau X ngày -> thu hồi sau Y ngày
chưa chăm sóc -> thu về: "Chờ chia lại" (bỏ trống người phụ trách; người xem được tất cả khách chia lại) / 1 người / trưởng phòng
của người đang phụ trách. Mặc định KHÔNG có luật nào bật = TẮT.

"Đã chăm sóc" = có trao đổi / đổi MQH (khach.lien_he_cuoi; sau thêm cuộc gọi, việc xong). Mốc tính = muộn nhất trong
(liên hệ cuối, lúc được giao cho người hiện tại, ngày tạo) -> khách vừa được chia lại không bị thu hồi ngay.
Chạy thử = tính danh sách khách sẽ bị thu, KHÔNG ghi. Chạy thật: tự chạy mỗi ngày từ 7:00 (giờ VN, 1 lần / ngày / công ty,
chỉ khi có luật bật) hoặc Quản trị bấm "Chạy ngay"; mỗi lần chạy thật ghi LanChayThuHoi + nhật ký + trao đổi hệ thống từng khách.
"""
import logging
import os
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import (CHINH, BoPhan, CongTy, GiaiDoan, KhachHang, LanChayThuHoi, LuatThuHoi, NguoiDung, ThanhVien,
                     bay_gio)

log = logging.getLogger("crm.thu_hoi")
GIO_VN = timezone(timedelta(hours=7))
THU_VE = {"cho_chia": "Chờ chia lại", "nguoi": "1 người", "truong_phong": "Trưởng phòng"}
GIO_TU_CHAY = 7
TOI_DA_NGAY = 3650
TOI_DA_BAO = 500


def _utc(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _luat_bat(s: Session, ct: int) -> list[LuatThuHoi]:
    return list(s.scalars(select(LuatThuHoi).where(LuatThuHoi.cong_ty_id == ct, LuatThuHoi.bat.is_(True),
                                                   LuatThuHoi.thu_hoi_sau.is_not(None))))


def co_luat_bat(s: Session, ct: int) -> bool:
    return bool(_luat_bat(s, ct))


def _qua_ngay(so_ngay: int, luc: datetime) -> list:
    """Điều kiện SQL: mốc chăm sóc (muộn nhất của liên hệ cuối / lúc giao / ngày tạo) cũ hơn so_ngay ngày."""
    han = luc - timedelta(days=so_ngay)
    return [func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc) < han,
            func.coalesce(KhachHang.giao_luc, KhachHang.tao_luc) < han, KhachHang.tao_luc < han]


def dk_sap_thu_hoi(s: Session, ct: int, luc: datetime | None = None) -> list:
    """Bộ lọc nhanh "Sắp thu hồi": khách quá số ngày NHẮC của luật đang bật (chưa thu hồi vì chưa tới lượt chạy / chưa đủ ngày)."""
    luc = luc or bay_gio()
    nhanh = [and_(KhachHang.giai_doan_id == l.giai_doan_id, KhachHang.phu_trach_id.is_not(None),
                  *_qua_ngay(l.nhac_sau if l.nhac_sau is not None else l.thu_hoi_sau, luc))
             for l in _luat_bat(s, ct)]
    return [or_(*nhanh)] if nhanh else [KhachHang.id < 0]


def _ngay_chua_cham(k: KhachHang, luc: datetime) -> int:
    moc = max(_utc(x) for x in (k.lien_he_cuoi, k.giao_luc, k.tao_luc) if x)
    return (luc - moc).days


# ---------------------------------------------------------------- xem / lưu luật
def _luat_dict(l: LuatThuHoi | None, g: GiaiDoan) -> dict:
    return {"giai_doan_id": g.id, "bat": bool(l and l.bat), "nhac_sau": l.nhac_sau if l else None,
            "thu_hoi_sau": l.thu_hoi_sau if l else None, "thu_ve": l.thu_ve if l else "cho_chia",
            "nguoi_nhan_id": l.nguoi_nhan_id if l else None}


def xem(s: Session, nd: NguoiDangDung) -> dict:
    nd.can("cai_dat_crm", Q.T, "Nhóm quyền của bạn không xem được Cài đặt CRM.")
    ct = nd.cong_ty_id
    luat = {l.giai_doan_id: l for l in s.scalars(select(LuatThuHoi).where(LuatThuHoi.cong_ty_id == ct))}
    gd = s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == ct).order_by(GiaiDoan.thu_tu, GiaiDoan.id)).all()
    lan = s.scalars(select(LanChayThuHoi).where(LanChayThuHoi.cong_ty_id == ct).order_by(LanChayThuHoi.id.desc()).limit(20)).all()
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return {"luat": [_luat_dict(luat.get(g.id), g) for g in gd if not g.an or luat.get(g.id)],
            "sua_duoc": nd.co("cai_dat_crm", Q.S), "gio_tu_chay": GIO_TU_CHAY, "thu_ve": THU_VE,
            "lan_chay": [{"id": x.id, "luc": _utc(x.luc).isoformat(), "nguoi": ten.get(x.nguoi_dung_id) if x.nguoi_dung_id else None,
                          "so_thu_hoi": x.so_thu_hoi, "so_bo_qua": x.so_bo_qua, "chi_tiet": x.chi_tiet} for x in lan]}


def _so_ngay(v, ten: str, bat_buoc: bool) -> int | None:
    if v in (None, ""):
        if bat_buoc:
            raise HTTPException(400, f"{ten}: cần số ngày.")
        return None
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten}: phải là số ngày.")
    if not 1 <= n <= TOI_DA_NGAY:
        raise HTTPException(400, f"{ten}: từ 1 đến {TOI_DA_NGAY} ngày.")
    return n


def luu(s: Session, nd: NguoiDangDung, body) -> dict:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    ct = nd.cong_ty_id
    ds = body.get("luat") if isinstance(body, dict) else None
    if not isinstance(ds, list):
        raise HTTPException(400, "Dữ liệu luật không hợp lệ.")
    gd = {g.id: g for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == ct))}
    cu = {l.giai_doan_id: l for l in s.scalars(select(LuatThuHoi).where(LuatThuHoi.cong_ty_id == ct))}
    truoc = {str(i): _luat_dict(l, gd[i]) for i, l in cu.items() if i in gd}
    da = set()
    for x in ds:
        if not isinstance(x, dict):
            raise HTTPException(400, "Dữ liệu luật không hợp lệ.")
        try:
            gid = int(x.get("giai_doan_id"))
        except (TypeError, ValueError):
            raise HTTPException(400, "Mối quan hệ không hợp lệ.")
        g = gd.get(gid)
        if not g or gid in da:
            raise HTTPException(400, "Mối quan hệ không hợp lệ hoặc bị lặp.")
        da.add(gid)
        bat = bool(x.get("bat"))
        thu_hoi = _so_ngay(x.get("thu_hoi_sau"), f"'{g.ten}' — thu hồi sau", bat)
        nhac = _so_ngay(x.get("nhac_sau"), f"'{g.ten}' — nhắc sau", False)
        if nhac and thu_hoi and nhac >= thu_hoi:
            raise HTTPException(400, f"'{g.ten}': số ngày nhắc phải ít hơn số ngày thu hồi.")
        thu_ve = x.get("thu_ve") or "cho_chia"
        if thu_ve not in THU_VE:
            raise HTTPException(400, f"'{g.ten}': nơi thu về không hợp lệ.")
        nhan = None
        if thu_ve == "nguoi":
            try:
                nhan = int(x.get("nguoi_nhan_id") or 0)
            except (TypeError, ValueError):
                nhan = 0
            if not nhan:
                raise HTTPException(400, f"'{g.ten}': chọn người nhận khách thu hồi.")
            K._nguoi_trong_cong_ty(s, nhan, ct)
        l = cu.get(gid)
        if not l:
            if not bat and thu_hoi is None and nhac is None:
                continue  # dòng trống, chưa có luật -> không cần lưu
            l = LuatThuHoi(cong_ty_id=ct, giai_doan_id=gid)
            s.add(l)
        l.bat, l.nhac_sau, l.thu_hoi_sau, l.thu_ve, l.nguoi_nhan_id = bat, nhac, thu_hoi, thu_ve, nhan
    s.flush()
    sau = {str(l.giai_doan_id): _luat_dict(l, gd[l.giai_doan_id])
           for l in s.scalars(select(LuatThuHoi).where(LuatThuHoi.cong_ty_id == ct)) if l.giai_doan_id in gd}
    if sau != truoc:
        K.ghi_nhat_ky(s, nd, "luat_thu_hoi", ct, "sua", truoc=truoc, sau=sau)
    return xem(s, nd)


# ---------------------------------------------------------------- tính + chạy
def _dang_lam(s: Session, nguoi_id: int, ct: int) -> ThanhVien | None:
    return s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == ct,
                                            ThanhVien.dang_dung.is_(True)))


def _truong_phong(s: Session, ct: int, nguoi_id: int) -> int | None:
    """Trưởng phòng của người phụ trách; phòng không có trưởng (hoặc chính người đó là trưởng) -> lên phòng cha."""
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == ct))
    bp = s.get(BoPhan, tv.bo_phan_id) if tv and tv.bo_phan_id else None
    da = set()
    while bp and bp.id not in da:
        da.add(bp.id)
        if bp.truong_phong_id and bp.truong_phong_id != nguoi_id and _dang_lam(s, bp.truong_phong_id, ct):
            return bp.truong_phong_id
        bp = s.get(BoPhan, bp.cha_id) if bp.cha_id else None
    return None


def tinh(s: Session, ct: int, luc: datetime | None = None) -> tuple[list[dict], list[dict]]:
    """[(khách sẽ thu hồi)], [(bỏ qua + lý do)] — không ghi gì."""
    luc = luc or bay_gio()
    gd = dict(s.execute(select(GiaiDoan.id, GiaiDoan.ten).where(GiaiDoan.cong_ty_id == ct)).all())
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    thu, bo = [], []
    for l in _luat_bat(s, ct):
        ks = s.scalars(select(KhachHang).where(KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None),
                                               KhachHang.trang_thai == CHINH, KhachHang.giai_doan_id == l.giai_doan_id,
                                               KhachHang.phu_trach_id.is_not(None), *_qua_ngay(l.thu_hoi_sau, luc))
                       .order_by(KhachHang.id)).all()
        for k in ks:
            muc = {"khach_id": k.id, "ma_kh": k.ma_kh, "ten": k.ten, "mqh": gd.get(k.giai_doan_id, ""),
                   "tu_id": k.phu_trach_id, "tu": ten.get(k.phu_trach_id, ""), "so_ngay": _ngay_chua_cham(k, luc),
                   "thu_hoi_sau": l.thu_hoi_sau, "thu_ve": l.thu_ve}
            if l.thu_ve == "cho_chia":
                muc.update(ve_id=None, ve=THU_VE["cho_chia"])
            else:
                nhan = l.nguoi_nhan_id if l.thu_ve == "nguoi" else _truong_phong(s, ct, k.phu_trach_id)
                if l.thu_ve == "nguoi" and nhan and not _dang_lam(s, nhan, ct):
                    nhan = None
                if not nhan:
                    bo.append(dict(muc, ly_do="không tìm thấy trưởng phòng đang làm" if l.thu_ve == "truong_phong"
                                   else "người nhận đã nghỉ / không còn trong công ty"))
                    continue
                if nhan == k.phu_trach_id:
                    bo.append(dict(muc, ly_do="người nhận chính là người đang phụ trách"))
                    continue
                muc.update(ve_id=nhan, ve=ten.get(nhan, ""))
            thu.append(muc)
    return thu, bo


def chay(s: Session, ct: int, nd: NguoiDangDung | None = None, chay_thu: bool = True, luc: datetime | None = None) -> dict:
    """nd = None: chạy tự động. chay_thu: chỉ trả danh sách, không ghi."""
    luc = luc or bay_gio()
    thu, bo = tinh(s, ct, luc)
    so_nhac = s.scalar(select(func.count()).select_from(KhachHang).where(
        KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH, *dk_sap_thu_hoi(s, ct, luc)))
    kq = {"chay_thu": chay_thu, "so_thu_hoi": len(thu), "so_bo_qua": len(bo), "so_nhac": max(0, so_nhac - len(thu)),
          "thu_hoi": thu[:TOI_DA_BAO], "bo_qua": bo[:TOI_DA_BAO], "co_luat": co_luat_bat(s, ct)}
    if chay_thu:
        return kq
    for m in thu:
        k = s.get(KhachHang, m["khach_id"])
        K.ghi_nhat_ky(s, nd, "khach", k.id, "thu_hoi", {"phu_trach_id": k.phu_trach_id}, {"phu_trach_id": m["ve_id"]},
                      cong_ty_id=ct)
        k.phu_trach_id, k.giao_luc, k.sua_luc = m["ve_id"], luc, luc
        K._he_thong(s, k, nd, f"Thu hồi {'tự động' if nd is None else 'theo luật'}: {m['so_ngay']} ngày chưa chăm sóc "
                    f"(luật '{m['mqh']}': quá {m['thu_hoi_sau']} ngày) — {m['tu']} -> {m['ve']}")
    s.add(LanChayThuHoi(cong_ty_id=ct, luc=luc, nguoi_dung_id=nd.nguoi.id if nd else None, so_thu_hoi=len(thu),
                        so_bo_qua=len(bo), chi_tiet={"thu_hoi": thu[:TOI_DA_BAO], "bo_qua": bo[:TOI_DA_BAO]}))
    s.flush()
    return kq


def chay_bang_tay(s: Session, nd: NguoiDangDung, chay_thu: bool) -> dict:
    nd.can("cai_dat_crm", Q.S if not chay_thu else Q.T, "Nhóm quyền của bạn không được chạy luật thu hồi.")
    return chay(s, nd.cong_ty_id, nd, chay_thu)


def tu_chay(luc: datetime | None = None) -> list[int]:
    """Gọi định kỳ (mỗi 15 phút): công ty có luật bật, đã qua 7:00 giờ VN, hôm nay chưa tự chạy -> chạy thật. Lỗi 1 công ty
    không làm hỏng công ty khác. Trả các công ty đã chạy."""
    from . import db
    luc = luc or bay_gio()
    vn = _utc(luc).astimezone(GIO_VN)
    if vn.hour < GIO_TU_CHAY:
        return []
    dau_ngay = datetime(vn.year, vn.month, vn.day, tzinfo=GIO_VN).astimezone(timezone.utc)
    da_chay = []
    with db.phien() as s:
        cts = [c for c in s.scalars(select(CongTy.id)) if co_luat_bat(s, c)]
    for ct in cts:
        try:
            with db.phien() as s:
                if s.scalar(select(LanChayThuHoi.id).where(LanChayThuHoi.cong_ty_id == ct, LanChayThuHoi.nguoi_dung_id.is_(None),
                                                           LanChayThuHoi.luc >= dau_ngay)):
                    continue
                kq = chay(s, ct, None, chay_thu=False, luc=luc)
                log.info("Thu hồi tự động công ty %s: %s khách", ct, kq["so_thu_hoi"])
                da_chay.append(ct)
        except Exception:
            log.exception("Thu hồi tự động công ty %s lỗi", ct)
    return da_chay


def bat_tu_dong() -> bool:
    return os.environ.get("CRM_THU_HOI_TU_DONG", "1") != "0"
