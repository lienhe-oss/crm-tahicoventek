"""Dự án — 06/12/2026 Lượt 2E (KE_HOACH_DAY_DU 4.2: thư mục -> dự án, dự án riêng tư có ổ khoá; Tên · Mã · Thời gian · Mô tả ·
Người phụ trách · Người tham gia · Đính kèm).

Quyền "Dự án": Truy cập = xem dự án công khai + dự án mình phụ trách / tham gia / tạo; Xem tất cả = thấy cả dự án riêng tư.
Thêm = tạo dự án + thư mục. Sửa / Xoá: ô tương ứng + (người phụ trách / người tạo / Xem tất cả).
Công việc gắn vào dự án qua ô "Dự án" của công việc (CongViec.du_an_id); quyền xem từng việc vẫn theo luật công việc.
"""
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select, update
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import cong_viec_ct as CVT
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongTy, CongViec, DuAn, DuAnNguoi, NguoiDung, TepDuAn, ThuMucDuAn, bay_gio

TOI_DA_THAM_GIA = 50
THU_MUC_TEP = "tep/du_an"


# ---------------------------------------------------------------- quyền
def dieu_kien_xem(s: Session, nd: NguoiDangDung) -> list:
    nd.can("du_an", Q.T, "Nhóm quyền của bạn chưa được vào Dự án.")
    co_ban = [DuAn.cong_ty_id == nd.cong_ty_id, DuAn.xoa_luc.is_(None)]
    if nd.co("du_an", Q.A):
        return co_ban
    toi = nd.nguoi.id
    return co_ban + [or_(DuAn.rieng_tu.is_not(True), DuAn.phu_trach_id == toi, DuAn.tao_boi_id == toi,
                         exists().where(DuAnNguoi.du_an_id == DuAn.id, DuAnNguoi.nguoi_dung_id == toi))]


def lay(s: Session, nd: NguoiDangDung, da_id: int) -> DuAn:
    da = s.scalar(select(DuAn).where(DuAn.id == da_id, *dieu_kien_xem(s, nd)))
    if not da:
        raise HTTPException(404, "Không tìm thấy dự án (hoặc bạn không có quyền xem).")
    return da


def _duoc(nd: NguoiDangDung, da: DuAn, cot: str) -> bool:
    if not nd.co("du_an", cot):
        return False
    return nd.co("du_an", Q.A) or nd.nguoi.id in (da.phu_trach_id, da.tao_boi_id)


def sua_duoc(nd: NguoiDangDung, da: DuAn) -> bool:
    return _duoc(nd, da, Q.S)


def xoa_duoc(nd: NguoiDangDung, da: DuAn) -> bool:
    return _duoc(nd, da, Q.X)


# ---------------------------------------------------------------- kiểm dữ liệu
def _ngay(v, ten: str) -> date | None:
    if v in (None, ""):
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        raise HTTPException(400, f"{ten} không đúng dạng ngày (năm-tháng-ngày).")


def _ma_moi(s: Session, ct: int) -> str:
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_da=func.coalesce(CongTy.so_dem_da, 0) + 1))
    c = s.get(CongTy, ct)
    s.refresh(c)
    return f"DA/{datetime.now(CV.GIO_VN).year}/{c.so_dem_da:04d}"


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: DuAn | None) -> dict:
    ct, ra = nd.cong_ty_id, {}
    if "ten" in d or cu is None:
        ten = str(d.get("ten") or "").strip()
        if not ten:
            raise HTTPException(400, "Chưa nhập tên dự án.")
        if len(ten) > 255:
            raise HTTPException(400, "Tên dự án tối đa 255 ký tự.")
        ra["ten"] = ten
    if "ma" in d and str(d.get("ma") or "").strip():
        ma = str(d["ma"]).strip()[:40]
        if s.scalar(select(DuAn.id).where(DuAn.cong_ty_id == ct, func.lower(DuAn.ma) == ma.lower(), DuAn.id != (cu.id if cu else 0))):
            raise HTTPException(400, f"Mã dự án {ma} đã có.")
        ra["ma"] = ma
    if "mo_ta" in d:
        ra["mo_ta"] = str(d.get("mo_ta") or "").strip()[:20000]
    for f, ten in (("bat_dau", "Ngày bắt đầu"), ("ket_thuc", "Ngày kết thúc")):
        if f in d:
            ra[f] = _ngay(d.get(f), ten)
    bd = ra.get("bat_dau", cu.bat_dau if cu else None)
    kt = ra.get("ket_thuc", cu.ket_thuc if cu else None)
    if bd and kt and kt < bd:
        raise HTTPException(400, "Ngày kết thúc phải sau ngày bắt đầu.")
    if "phu_trach_id" in d or cu is None:
        ra["phu_trach_id"] = CV._dang_lam(s, ct, d.get("phu_trach_id") or nd.nguoi.id)
    if "rieng_tu" in d:
        ra["rieng_tu"] = bool(d.get("rieng_tu"))
    if "thu_muc_id" in d:
        tm = d.get("thu_muc_id") or None
        if tm is not None:
            t = s.get(ThuMucDuAn, int(tm)) if str(tm).isdigit() else None
            if not t or t.cong_ty_id != ct:
                raise HTTPException(400, "Thư mục không hợp lệ.")
            tm = t.id
        ra["thu_muc_id"] = tm
    return ra


def tham_gia_cua(s: Session, da_id: int) -> list[int]:
    return list(s.scalars(select(DuAnNguoi.nguoi_dung_id).where(DuAnNguoi.du_an_id == da_id).order_by(DuAnNguoi.id)))


def _dat_tham_gia(s: Session, nd: NguoiDangDung, da: DuAn, ds):
    if not isinstance(ds, list):
        raise HTTPException(400, "Người tham gia không hợp lệ.")
    ids = [i for i in dict.fromkeys(CV._dang_lam(s, nd.cong_ty_id, x) for x in ds) if i != da.phu_trach_id]
    if len(ids) > TOI_DA_THAM_GIA:
        raise HTTPException(400, f"Tối đa {TOI_DA_THAM_GIA} người tham gia.")
    cu = set(tham_gia_cua(s, da.id))
    for i in cu - set(ids):
        s.execute(DuAnNguoi.__table__.delete().where(DuAnNguoi.du_an_id == da.id, DuAnNguoi.nguoi_dung_id == i))
    for i in ids:
        if i not in cu:
            s.add(DuAnNguoi(du_an_id=da.id, nguoi_dung_id=i))


def _tom_tat(s: Session, da: DuAn) -> dict:
    return {"ma": da.ma, "ten": da.ten, "mo_ta": da.mo_ta, "bat_dau": da.bat_dau.isoformat() if da.bat_dau else None,
            "ket_thuc": da.ket_thuc.isoformat() if da.ket_thuc else None, "phu_trach_id": da.phu_trach_id,
            "rieng_tu": bool(da.rieng_tu), "thu_muc_id": da.thu_muc_id, "tham_gia": tham_gia_cua(s, da.id)}


# ---------------------------------------------------------------- tạo / sửa / xoá
def tao(s: Session, nd: NguoiDangDung, d: dict) -> DuAn:
    nd.can("du_an", Q.TH, "Nhóm quyền của bạn không được thêm dự án.")
    o = _chuan(s, nd, d, None)
    o.setdefault("ma", _ma_moi(s, nd.cong_ty_id))
    da = DuAn(cong_ty_id=nd.cong_ty_id, tao_boi_id=nd.nguoi.id, **o)
    s.add(da)
    s.flush()
    _dat_tham_gia(s, nd, da, d.get("tham_gia") or [])
    s.flush()
    K.ghi_nhat_ky(s, nd, "du_an", da.id, "tao", sau=_tom_tat(s, da))
    return da


def sua(s: Session, nd: NguoiDangDung, da: DuAn, d: dict) -> DuAn:
    if not sua_duoc(nd, da):
        raise HTTPException(403, "Bạn không có quyền sửa dự án này.")
    truoc = _tom_tat(s, da)
    for f, v in _chuan(s, nd, d, da).items():
        setattr(da, f, v)
    if "tham_gia" in d or "phu_trach_id" in d:
        _dat_tham_gia(s, nd, da, d["tham_gia"] if "tham_gia" in d else tham_gia_cua(s, da.id))
    da.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(s, da)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    if doi:
        K.ghi_nhat_ky(s, nd, "du_an", da.id, "sua", truoc={f: truoc[f] for f in doi}, sau=doi)
    return da


def xoa(s: Session, nd: NguoiDangDung, da: DuAn):
    if not xoa_duoc(nd, da):
        raise HTTPException(403, "Bạn không có quyền xoá dự án này.")
    da.xoa_luc = bay_gio()  # việc trong dự án giữ nguyên (chỉ không còn hiện tên dự án)
    K.ghi_nhat_ky(s, nd, "du_an", da.id, "xoa", truoc=_tom_tat(s, da))


# ---------------------------------------------------------------- xem
def _thong_ke(s: Session, ids: list[int]) -> dict[int, dict]:
    ra = {i: {"tong": 0, "xong": 0, "huy": 0, "qua_han": 0} for i in ids}
    if not ids:
        return ra
    luc = bay_gio()
    for da_id, tt, qh, n in s.execute(select(CongViec.du_an_id, CongViec.trang_thai,
                                             (CongViec.ket_thuc < luc).label("qh"), func.count())
                                      .where(CongViec.du_an_id.in_(ids), CongViec.xoa_luc.is_(None))
                                      .group_by(CongViec.du_an_id, CongViec.trang_thai, "qh")).all():
        x = ra[da_id]
        x["tong"] += n
        if tt in ("xong", "huy"):
            x[tt] += n
        elif qh:
            x["qua_han"] += n
    for x in ra.values():
        con = x["tong"] - x["huy"]
        x["tien_do"] = round(100 * x["xong"] / con) if con else 0
    return ra


def da_dict(s: Session, nd: NguoiDangDung, da: DuAn, tk: dict | None = None, day_du: bool = False) -> dict:
    d = {"id": da.id, "ma": da.ma, "ten": da.ten, "bat_dau": da.bat_dau.isoformat() if da.bat_dau else None,
         "ket_thuc": da.ket_thuc.isoformat() if da.ket_thuc else None, "phu_trach_id": da.phu_trach_id, "rieng_tu": bool(da.rieng_tu),
         "thu_muc_id": da.thu_muc_id, "tao_boi_id": da.tao_boi_id, "tao_luc": CV._iso(da.tao_luc),
         "thong_ke": tk if tk is not None else _thong_ke(s, [da.id])[da.id]}
    if day_du:
        d["mo_ta"] = da.mo_ta
        d["tham_gia"] = tham_gia_cua(s, da.id)
        d["sua_duoc"], d["xoa_duoc"] = sua_duoc(nd, da), xoa_duoc(nd, da)
        d["tep"] = ds_tep(s, da)
    return d


def danh_sach(s: Session, nd: NguoiDangDung, q: str = "", thu_muc_id: str = "") -> dict:
    dk = dieu_kien_xem(s, nd)
    if q.strip():
        dk.append(or_(DuAn.ten.ilike(f"%{q.strip()}%"), DuAn.ma.ilike(f"%{q.strip()}%")))
    if thu_muc_id == "0":
        dk.append(DuAn.thu_muc_id.is_(None))
    elif thu_muc_id:
        try:
            dk.append(DuAn.thu_muc_id == int(thu_muc_id))
        except ValueError:
            raise HTTPException(400, "Thư mục không hợp lệ.")
    ds = s.scalars(select(DuAn).where(*dk).order_by(DuAn.tao_luc.desc(), DuAn.id.desc()).limit(500)).all()
    tk = _thong_ke(s, [x.id for x in ds])
    thu_muc = [{"id": t.id, "ten": t.ten, "thu_tu": t.thu_tu} for t in
               s.scalars(select(ThuMucDuAn).where(ThuMucDuAn.cong_ty_id == nd.cong_ty_id).order_by(ThuMucDuAn.thu_tu, ThuMucDuAn.ten))]
    return {"du_an": [da_dict(s, nd, x, tk[x.id]) for x in ds], "thu_muc": thu_muc}


def ds_gon(s: Session, nd: NguoiDangDung) -> list[dict]:
    """Dự án người này xem được (cho ô chọn "Dự án" của công việc)."""
    if not nd.co("du_an"):
        return []
    return [{"id": x.id, "ma": x.ma, "ten": x.ten, "rieng_tu": bool(x.rieng_tu)}
            for x in s.scalars(select(DuAn).where(*dieu_kien_xem(s, nd)).order_by(DuAn.ten).limit(1000))]


def ten_du_an(s: Session, nd: NguoiDangDung, ids: set[int]) -> dict[int, dict]:
    """Tên dự án cho dòng công việc: dự án không xem được chỉ hiện mã."""
    ids = {i for i in ids if i}
    if not ids:
        return {}
    xem = set(s.scalars(select(DuAn.id).where(DuAn.id.in_(ids), *dieu_kien_xem(s, nd)))) if nd.co("du_an") else set()
    return {x.id: ({"id": x.id, "ma": x.ma, "ten": x.ten} if x.id in xem else {"id": None, "ma": x.ma, "ten": None})
            for x in s.scalars(select(DuAn).where(DuAn.id.in_(ids), DuAn.xoa_luc.is_(None)))}


def kiem_gan_viec(s: Session, nd: NguoiDangDung, du_an_id, cu: int | None) -> int | None:
    """Ô "Dự án" của công việc: phải là dự án người này xem được (giữ nguyên dự án cũ thì không kiểm lại)."""
    if du_an_id in (None, "", 0, "0"):
        return None
    try:
        du_an_id = int(du_an_id)
    except (TypeError, ValueError):
        raise HTTPException(400, "Dự án không hợp lệ.")
    if cu and du_an_id == cu:
        return du_an_id
    if not nd.co("du_an") or not s.scalar(select(DuAn.id).where(DuAn.id == du_an_id, *dieu_kien_xem(s, nd))):
        raise HTTPException(400, "Dự án không tồn tại hoặc bạn không được xem.")
    return du_an_id


# ---------------------------------------------------------------- thư mục
def luu_thu_muc(s: Session, nd: NguoiDangDung, d: dict, tm_id: int | None = None) -> ThuMucDuAn:
    nd.can("du_an", Q.TH if tm_id is None else Q.S, "Nhóm quyền của bạn không được sửa thư mục dự án.")
    ten = str(d.get("ten") or "").strip()
    if not ten or len(ten) > 120:
        raise HTTPException(400, "Tên thư mục 1–120 ký tự.")
    if tm_id is None:
        t = ThuMucDuAn(cong_ty_id=nd.cong_ty_id, ten=ten, thu_tu=int(d.get("thu_tu") or 0))
        s.add(t)
    else:
        t = s.get(ThuMucDuAn, tm_id)
        if not t or t.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(404, "Không tìm thấy thư mục.")
        t.ten = ten
        if "thu_tu" in d:
            t.thu_tu = int(d.get("thu_tu") or 0)
    s.flush()
    return t


def xoa_thu_muc(s: Session, nd: NguoiDangDung, tm_id: int):
    nd.can("du_an", Q.X, "Nhóm quyền của bạn không được xoá thư mục dự án.")
    t = s.get(ThuMucDuAn, tm_id)
    if not t or t.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy thư mục.")
    s.execute(update(DuAn).where(DuAn.thu_muc_id == t.id).values(thu_muc_id=None))  # dự án trong thư mục -> "Chưa xếp thư mục"
    s.delete(t)


# ---------------------------------------------------------------- tệp
def ds_tep(s: Session, da: DuAn) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "ten": t.ten, "kich_thuoc": t.kich_thuoc, "nguoi": ten.get(t.nguoi_dung_id, ""), "nguoi_dung_id": t.nguoi_dung_id,
             "tao_luc": CV._iso(t.tao_luc)}
            for t in s.scalars(select(TepDuAn).where(TepDuAn.du_an_id == da.id, TepDuAn.xoa_luc.is_(None)).order_by(TepDuAn.id))]


def them_tep(s: Session, nd: NguoiDangDung, da: DuAn, ten: str, noi_dung: bytes) -> TepDuAn:
    # Người phụ trách / tham gia / người sửa được dự án đều đính kèm được.
    if not (sua_duoc(nd, da) or nd.nguoi.id == da.phu_trach_id or nd.nguoi.id in tham_gia_cua(s, da.id)):
        raise HTTPException(403, "Bạn không có quyền đính kèm tệp vào dự án này.")
    dang = s.scalar(select(func.count()).select_from(TepDuAn).where(TepDuAn.du_an_id == da.id, TepDuAn.xoa_luc.is_(None)))
    ten, tuong_doi = CVT.kiem_va_luu_tep(da.cong_ty_id, THU_MUC_TEP, da.id, ten, noi_dung, dang)
    t = TepDuAn(cong_ty_id=da.cong_ty_id, du_an_id=da.id, ten=ten, duong_dan=tuong_doi, kich_thuoc=len(noi_dung), nguoi_dung_id=nd.nguoi.id)
    s.add(t)
    s.flush()
    return t


def lay_tep(s: Session, da: DuAn, tep_id: int):
    t = s.scalar(select(TepDuAn).where(TepDuAn.id == tep_id, TepDuAn.du_an_id == da.id, TepDuAn.xoa_luc.is_(None)))
    if not t:
        raise HTTPException(404, "Không tìm thấy tệp.")
    return t, CVT.duong_tep(t.duong_dan)


def xoa_tep(s: Session, nd: NguoiDangDung, da: DuAn, tep_id: int):
    t, _ = lay_tep(s, da, tep_id)
    if not (sua_duoc(nd, da) or t.nguoi_dung_id == nd.nguoi.id):
        raise HTTPException(403, "Bạn không có quyền xoá tệp này.")
    t.xoa_luc = bay_gio()
