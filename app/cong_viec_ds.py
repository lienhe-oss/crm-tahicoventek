"""Timeline + Dashboard công việc — 06/12/2026 Lượt 2C.

Nhóm (giờ Việt Nam, chỉ việc chưa xong / chưa huỷ, trừ nhóm Hoàn thành):
- Quá hạn: đã qua giờ kết thúc.
- Hôm nay: chưa quá hạn và bắt đầu trước hết ngày hôm nay (đang diễn ra / bắt đầu trong hôm nay).
- Sắp tới: bắt đầu từ ngày mai.
- Hoàn thành: trạng thái Đã hoàn thành.
Việc Huỷ không thuộc nhóm nào (lọc trạng thái "Huỷ" để xem).
"""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import du_an as DA
from . import khach as K
from . import loc_khach as LK
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongViec, CongViecKhach, CongViecNguoi, KhachHang, KhachNguon, ThanhVien, TraoDoiCV, bay_gio

NHOM = ("qua_han", "hom_nay", "sap_toi", "hoan_thanh")
MO = ("moi", "dang_lam", "cho_xac_nhan")
TIEN_DO_TT = {"moi": 0, "dang_lam": 50, "cho_xac_nhan": 90, "xong": 100, "huy": 0}
COT_TG = {"thuc_hien": CongViec.bat_dau, "ket_thuc": CongViec.ket_thuc, "tao": CongViec.tao_luc, "xong": CongViec.xong_luc}


def _het_hom_nay(luc: datetime) -> datetime:
    d = luc.astimezone(CV.GIO_VN).date() + timedelta(days=1)
    return datetime(d.year, d.month, d.day, tzinfo=CV.GIO_VN).astimezone(timezone.utc)


def dk_nhom(nhom: str, luc: datetime | None = None) -> list:
    luc = luc or bay_gio()
    if nhom == "qua_han":
        return [CongViec.trang_thai.in_(MO), CongViec.ket_thuc < luc]
    if nhom == "hom_nay":
        return [CongViec.trang_thai.in_(MO), CongViec.ket_thuc >= luc, CongViec.bat_dau < _het_hom_nay(luc)]
    if nhom == "sap_toi":
        return [CongViec.trang_thai.in_(MO), CongViec.ket_thuc >= luc, CongViec.bat_dau >= _het_hom_nay(luc)]
    if nhom == "hoan_thanh":
        return [CongViec.trang_thai == "xong"]
    raise HTTPException(400, "Nhóm công việc không hợp lệ.")


def _so(v, ten: str) -> int | None:
    if v in (None, ""):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")


def dk_loc(s: Session, nd: NguoiDangDung, loc: dict) -> list:
    """Điều kiện SQL theo bộ lọc Timeline (mọi ô tuỳ chọn). Luôn kèm phạm vi được xem."""
    dk = CV.dieu_kien_xem(s, nd)
    q = str(loc.get("q") or "").strip()
    if q:
        dk.append(or_(CongViec.ten.ilike(f"%{q}%"), CongViec.ma.ilike(f"%{q}%")))
    if str(loc.get("cua_toi") or "").lower() in ("1", "true"):
        dk.append(CongViec.nguoi_lam_id == nd.nguoi.id)
    if loc.get("tg"):
        if loc["tg"] not in LK.THOI_GIAN:
            raise HTTPException(400, "Khoảng thời gian không hợp lệ.")
        cot = COT_TG.get(loc.get("tg_truong") or "thuc_hien")
        if cot is None:
            raise HTTPException(400, "Lọc thời gian theo trường không hợp lệ.")
        dk += LK.dk_thoi_gian(cot, loc["tg"], loc.get("tu", ""), loc.get("den", ""))
    ma = str(loc.get("ma") or "").strip()
    if ma:
        dk.append(CongViec.ma.ilike(f"%{ma}%"))
    if str(loc.get("quan_trong") or "").lower() in ("1", "true"):  # 06/12/2026 Lượt 2E (bù 2C)
        dk.append(CongViec.quan_trong.is_(True))
    for khoa, cot, ten in (("luat_nhac_id", CongViec.luat_nhac_id, "Luật nhắc"), ("lich_tuyen_id", CongViec.lich_tuyen_id, "Lịch đi tuyến"), ("du_an_id", CongViec.du_an_id, "Dự án"), ("loai_id", CongViec.loai_id, "Loại công việc"), ("nguoi_giao_id", CongViec.nguoi_giao_id, "Người giao"),
                           ("nguoi_lam_id", CongViec.nguoi_lam_id, "Người thực hiện"), ("cha_id", CongViec.cha_id, "Việc cha"),
                           ("sao", CongViec.sao, "Số sao")):
        v = _so(loc.get(khoa), ten)
        if v is not None:
            dk.append(cot == v)
    if loc.get("muc_do"):
        if loc["muc_do"] not in CV.MUC_DO:
            raise HTTPException(400, "Mức độ không hợp lệ.")
        dk.append(CongViec.muc_do == loc["muc_do"])
    tt = loc.get("trang_thai") or ""
    if tt == "cham":
        dk += dk_nhom("qua_han")
    elif tt:
        if tt not in CV.TRANG_THAI:
            raise HTTPException(400, "Trạng thái không hợp lệ.")
        dk.append(CongViec.trang_thai == tt)
    bp = _so(loc.get("bo_phan_id"), "Phòng ban")
    if bp is not None:  # người thực hiện thuộc phòng này hoặc phòng con
        phong = Q.phong_con(s, nd.cong_ty_id, bp)
        dk.append(CongViec.nguoi_lam_id.in_(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == nd.cong_ty_id,
                                                                                  ThanhVien.bo_phan_id.in_(phong or [bp]))))
    # Theo khách liên quan: chỉ xét khách người này được xem (không dò được khách ngoài phạm vi).
    dk_k = []
    kq = str(loc.get("khach_q") or "").strip()
    if kq:
        dk_k.append(or_(KhachHang.ten.ilike(f"%{kq}%"), KhachHang.sdt.ilike(f"%{kq}%"), KhachHang.ma_kh.ilike(f"%{kq}%")))
    for khoa, cot, ten in (("khach_id", KhachHang.id, "Khách hàng"), ("khach_nhom_id", KhachHang.nhom_id, "Nhóm khách"),
                           ("khach_giai_doan_id", KhachHang.giai_doan_id, "Mối quan hệ")):
        v = _so(loc.get(khoa), ten)
        if v is not None:
            dk_k.append(cot == v)
    v = _so(loc.get("khach_nguon_id"), "Nguồn khách")
    if v is not None:
        dk_k.append(exists().where(KhachNguon.khach_id == KhachHang.id, KhachNguon.nguon_id == v))
    if dk_k:
        if not nd.co("khach_hang"):
            raise HTTPException(403, "Nhóm quyền của bạn không xem được khách hàng nên không lọc theo khách.")
        dk.append(exists(select(CongViecKhach.id).join(KhachHang, KhachHang.id == CongViecKhach.khach_id).where(
            CongViecKhach.cong_viec_id == CongViec.id, *K.dieu_kien_xem(s, nd), *dk_k)))
    return dk


def _thu_tu(nhom: str):
    if nhom == "hoan_thanh":
        return (CongViec.xong_luc.desc(), CongViec.id.desc())
    if nhom in ("qua_han",):
        return (CongViec.ket_thuc.asc(), CongViec.id)
    if nhom in ("hom_nay", "sap_toi"):
        return (CongViec.bat_dau.asc(), CongViec.id)
    return (CongViec.ket_thuc.desc(), CongViec.id.desc())


def dong(s: Session, nd: NguoiDangDung, ds: list[CongViec]) -> list[dict]:
    """Dòng danh sách: thêm số trao đổi, số việc con, tiến độ %."""
    ids = [x.id for x in ds]
    td, con, con_xong = {}, {}, {}
    if ids:
        td = dict(s.execute(select(TraoDoiCV.cong_viec_id, func.count()).where(TraoDoiCV.cong_viec_id.in_(ids), TraoDoiCV.loai == "ghi_chu")
                            .group_by(TraoDoiCV.cong_viec_id)).all())
        for cid, tt, n in s.execute(select(CongViec.cha_id, CongViec.trang_thai, func.count()).where(
                CongViec.cha_id.in_(ids), CongViec.xoa_luc.is_(None)).group_by(CongViec.cha_id, CongViec.trang_thai)).all():
            con[cid] = con.get(cid, 0) + n
            if tt in ("xong", "huy"):
                con_xong[cid] = con_xong.get(cid, 0) + n
    ten_da = DA.ten_du_an(s, nd, {x.du_an_id for x in ds})
    ra = []
    for cv in ds:
        d = CV.cv_dict(s, nd, cv)
        d["du_an"] = ten_da.get(cv.du_an_id)
        d["so_trao_doi"] = td.get(cv.id, 0)
        d["so_con"], d["so_con_xong"] = con.get(cv.id, 0), con_xong.get(cv.id, 0)
        # Tiến độ: có việc con -> % việc con đã đóng; không có -> theo trạng thái.
        d["tien_do"] = 100 if cv.trang_thai == "xong" else (round(100 * d["so_con_xong"] / d["so_con"]) if d["so_con"]
                                                             else TIEN_DO_TT.get(cv.trang_thai, 0))
        ra.append(d)
    return ra


def danh_sach(s: Session, nd: NguoiDangDung, loc: dict, nhom: str = "", trang: int = 1, so_dong: int = 50) -> dict:
    dk = dk_loc(s, nd, loc) + (dk_nhom(nhom) if nhom else [])
    tong = s.scalar(select(func.count()).select_from(CongViec).where(*dk))
    so_dong, trang = max(1, min(int(so_dong), 500)), max(1, int(trang))
    ds = s.scalars(select(CongViec).where(*dk).order_by(*_thu_tu(nhom)).offset((trang - 1) * so_dong).limit(so_dong)).all()
    return {"tong": tong, "trang": trang, "so_dong": so_dong, "viec": dong(s, nd, ds)}


def timeline(s: Session, nd: NguoiDangDung, loc: dict, moi_nhom: int = 20) -> dict:
    """Đếm + vài dòng đầu của từng nhóm (Xem thêm -> danh_sach với nhom)."""
    co_so = dk_loc(s, nd, loc)
    luc = bay_gio()
    ra = {"dem": {}, "nhom": {}}
    for n in NHOM:
        dk = co_so + dk_nhom(n, luc)
        ra["dem"][n] = s.scalar(select(func.count()).select_from(CongViec).where(*dk))
        ra["nhom"][n] = dong(s, nd, s.scalars(select(CongViec).where(*dk).order_by(*_thu_tu(n)).limit(moi_nhom)).all()) if ra["dem"][n] else []
    ra["dem"]["huy"] = s.scalar(select(func.count()).select_from(CongViec).where(*co_so, CongViec.trang_thai == "huy"))
    return ra


def tong_quan(s: Session, nd: NguoiDangDung) -> dict:
    """Dashboard: việc của tôi theo nhóm, 4 số thống kê (trong phạm vi được xem), lịch 7 ngày của tôi."""
    luc = bay_gio()
    xem = CV.dieu_kien_xem(s, nd)
    toi = [*xem, CongViec.nguoi_lam_id == nd.nguoi.id]
    het_nay = _het_hom_nay(luc)
    bay_ngay_truoc = luc - timedelta(days=7)
    dem = lambda *dk: s.scalar(select(func.count()).select_from(CongViec).where(*dk))  # noqa: E731
    cua_toi = {}
    for n in NHOM:
        dk = toi + dk_nhom(n, luc)
        if n == "sap_toi":
            dk.append(CongViec.bat_dau < het_nay + timedelta(days=7))
        if n == "hoan_thanh":
            dk.append(CongViec.xong_luc >= bay_ngay_truoc)
        cua_toi[n] = {"dem": dem(*dk), "viec": dong(s, nd, s.scalars(select(CongViec).where(*dk).order_by(*_thu_tu(n)).limit(10)).all())}
    # Công việc quan trọng (bù 2C theo KE_HOACH_DAY_DU 4.2): việc chưa xong có đánh dấu quan trọng mà mình làm / giao / liên quan.
    lien = or_(CongViec.nguoi_lam_id == nd.nguoi.id, CongViec.nguoi_giao_id == nd.nguoi.id,
               exists().where(CongViecNguoi.cong_viec_id == CongViec.id, CongViecNguoi.nguoi_dung_id == nd.nguoi.id))
    dk_qt = [*xem, CongViec.quan_trong.is_(True), CongViec.trang_thai.in_(MO), lien]
    quan_trong = {"dem": dem(*dk_qt), "viec": dong(s, nd, s.scalars(select(CongViec).where(*dk_qt).order_by(CongViec.ket_thuc).limit(10)).all())}
    so = {
        "dang_mo": dem(*xem, CongViec.trang_thai.in_(MO)),
        "qua_han": dem(*xem, *dk_nhom("qua_han", luc)),
        "xong_7_ngay": dem(*xem, CongViec.trang_thai == "xong", CongViec.xong_luc >= bay_ngay_truoc),
        "cho_toi_xac_nhan": dem(*xem, CongViec.trang_thai == "cho_xac_nhan", CongViec.nguoi_giao_id == nd.nguoi.id),
    }
    # Lịch 7 ngày (hôm nay + 6 ngày): việc của tôi chưa huỷ có thời gian chạm vào từng ngày.
    dau = het_nay - timedelta(days=1)
    ds = s.scalars(select(CongViec).where(*toi, CongViec.trang_thai != "huy", CongViec.bat_dau < dau + timedelta(days=7),
                                          CongViec.ket_thuc >= dau).order_by(CongViec.bat_dau).limit(300)).all()
    lich = []
    for i in range(7):
        a, b = dau + timedelta(days=i), dau + timedelta(days=i + 1)
        lich.append({"ngay": a.astimezone(CV.GIO_VN).date().isoformat(),
                     "viec": [{"id": x.id, "ten": x.ten, "bat_dau": CV._iso(x.bat_dau), "ket_thuc": CV._iso(x.ket_thuc), "mau": x.mau or "",
                               "trang_thai": x.trang_thai, "cham": CV.cham_tien_do(x, luc)}
                              for x in ds if CV._utc(x.bat_dau) < b and CV._utc(x.ket_thuc) >= a]})
    return {"cua_toi": cua_toi, "quan_trong": quan_trong, "so": so, "lich": lich}


# ---------------------------------------------------------------- lịch (06/12/2026 Lượt 2D)
TOI_DA_LICH = 1500
TOI_DA_NGAY_LICH = 62


def lich(s: Session, nd: NguoiDangDung, loc: dict) -> dict:
    """Việc có thời gian thực hiện chạm khoảng [tu, den] (ngày giờ VN, tính cả 2 đầu). Mặc định bỏ việc Huỷ (lọc trạng thái Huỷ để xem)."""
    try:
        tu = datetime.fromisoformat(str(loc.get("tu") or "")[:10]).date()
        den = datetime.fromisoformat(str(loc.get("den") or "")[:10]).date()
    except ValueError:
        raise HTTPException(400, "Khoảng ngày của lịch không hợp lệ (năm-tháng-ngày).")
    if den < tu or (den - tu).days > TOI_DA_NGAY_LICH:
        raise HTTPException(400, f"Lịch xem tối đa {TOI_DA_NGAY_LICH} ngày một lần.")
    a = datetime(tu.year, tu.month, tu.day, tzinfo=CV.GIO_VN).astimezone(timezone.utc)
    b = datetime(den.year, den.month, den.day, tzinfo=CV.GIO_VN).astimezone(timezone.utc) + timedelta(days=1)
    loc = {k: v for k, v in loc.items() if k not in ("tg", "tg_truong", "tu", "den")}  # khoảng ngày của lịch thay cho lọc thời gian
    dk = dk_loc(s, nd, loc) + [CongViec.bat_dau < b, CongViec.ket_thuc >= a]
    if not loc.get("trang_thai"):
        dk.append(CongViec.trang_thai != "huy")
    ds = s.scalars(select(CongViec).where(*dk).order_by(CongViec.bat_dau, CongViec.id).limit(TOI_DA_LICH + 1)).all()
    return {"viec": [CV.cv_dict(s, nd, x) for x in ds[:TOI_DA_LICH]], "con_nua": len(ds) > TOI_DA_LICH}
