"""Lọc / sắp xếp danh sách khách, bộ lọc đã lưu, cài đặt cột riêng từng người (05/12/2026 Lượt 1B).

Theo màn "Danh sách khách hàng" phần mềm cũ: lọc thời gian, nút Mới cập nhật / Đừng quên / Sinh nhật, bộ lọc nâng cao
(điều kiện trên mọi trường, cả người liên hệ và trường riêng), bộ lọc đã lưu (riêng / chia sẻ), cột + thứ tự nhớ theo từng người.
Mọi điều kiện chỉ THU HẸP danh sách: luôn cộng với dieu_kien_xem (quyền xem khách) ở khach.danh_sach.
"""
import json
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import and_, exists, func, not_, or_, select
from sqlalchemy.orm import Session

from .bao_mat import NguoiDangDung
from .models import BoLoc, CaiDatNguoi, GiaiDoan, KhachHang, KhachNguon, NguoiLienHe, TruongRieng, bay_gio

GIO_VN = timezone(timedelta(hours=7))

# ---------------------------------------------------------------- thời gian
THOI_GIAN = ("hom_nay", "hom_qua", "tuan_nay", "tuan_truoc", "thang_nay", "thang_truoc", "quy_nay", "quy_truoc",
             "nam_nay", "nam_truoc", "khoang")
COT_THOI_GIAN = {"tao_luc": KhachHang.tao_luc, "sua_luc": KhachHang.sua_luc, "lien_he_cuoi": KhachHang.lien_he_cuoi}


def _ngay(v: str, ten: str) -> date:
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        raise HTTPException(400, f"{ten} không đúng dạng ngày (năm-tháng-ngày).")


def _thang_dau(y: int, m: int) -> date:
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return date(y, m, 1)


def khoang_ngay(ma: str, tu: str = "", den: str = "", hom_nay: date | None = None) -> tuple[date | None, date | None]:
    """Khoảng [từ, đến) theo ngày giờ Việt Nam. Trả None ở đầu nào không giới hạn."""
    d = hom_nay or datetime.now(GIO_VN).date()
    if ma == "hom_nay":
        return d, d + timedelta(days=1)
    if ma == "hom_qua":
        return d - timedelta(days=1), d
    if ma in ("tuan_nay", "tuan_truoc"):
        dau = d - timedelta(days=d.weekday()) - (timedelta(days=7) if ma == "tuan_truoc" else timedelta())
        return dau, dau + timedelta(days=7)
    if ma in ("thang_nay", "thang_truoc"):
        dau = _thang_dau(d.year, d.month - (1 if ma == "thang_truoc" else 0))
        return dau, _thang_dau(dau.year, dau.month + 1)
    if ma in ("quy_nay", "quy_truoc"):
        m = (d.month - 1) // 3 * 3 + 1 - (3 if ma == "quy_truoc" else 0)
        dau = _thang_dau(d.year, m)
        return dau, _thang_dau(dau.year, dau.month + 3)
    if ma in ("nam_nay", "nam_truoc"):
        y = d.year - (1 if ma == "nam_truoc" else 0)
        return date(y, 1, 1), date(y + 1, 1, 1)
    if ma == "khoang":
        a = _ngay(tu, "Từ ngày") if tu else None
        b = _ngay(den, "Đến ngày") + timedelta(days=1) if den else None
        if a and b and a >= b:
            raise HTTPException(400, "Từ ngày phải trước Đến ngày.")
        return a, b
    raise HTTPException(400, "Khoảng thời gian không hợp lệ.")


def _luc_utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=GIO_VN).astimezone(timezone.utc)


def dk_thoi_gian(cot, ma: str, tu: str = "", den: str = "") -> list:
    a, b = khoang_ngay(ma, tu, den)
    dk = []
    if a:
        dk.append(cot >= _luc_utc(a))
    if b:
        dk.append(cot < _luc_utc(b))
    return dk


# ---------------------------------------------------------------- nút nhanh
NHANH = ("moi_cap_nhat", "dung_quen", "sinh_nhat", "sap_thu_hoi")  # sap_thu_hoi: Lượt 1G
SO_NGAY_MOI_CAP_NHAT = 7
SO_NGAY_SINH_NHAT = 7  # hôm nay + 6 ngày tới


def dk_dung_quen(s: Session, cong_ty_id: int, luc: datetime | None = None) -> list:
    """Quá "Số ngày đừng quên" của mối quan hệ mà không liên hệ (chưa liên hệ lần nào -> tính từ ngày tạo)."""
    luc = luc or bay_gio()
    moc = func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc)
    nhanh = [and_(KhachHang.giai_doan_id == g.id, moc < luc - timedelta(days=g.so_ngay_dung_quen))
             for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == cong_ty_id,
                                                       GiaiDoan.so_ngay_dung_quen.is_not(None)))
             if g.so_ngay_dung_quen and g.so_ngay_dung_quen > 0]
    return [or_(*nhanh)] if nhanh else [KhachHang.id < 0]


def dk_sinh_nhat(hom_nay: date | None = None, so_ngay: int = SO_NGAY_SINH_NHAT) -> list:
    """Sinh nhật / ngày thành lập của khách hoặc người liên hệ rơi vào hôm nay ... + so_ngay-1 ngày (bỏ qua năm)."""
    d = hom_nay or datetime.now(GIO_VN).date()
    ngay = [(d + timedelta(days=i)).strftime("%m-%d") for i in range(so_ngay)]
    return [or_(func.substr(KhachHang.ngay_sinh, 6, 5).in_(ngay),
                exists().where(NguoiLienHe.khach_id == KhachHang.id, func.substr(NguoiLienHe.ngay_sinh, 6, 5).in_(ngay)))]


def dk_moi_cap_nhat(luc: datetime | None = None) -> list:
    return [KhachHang.sua_luc >= (luc or bay_gio()) - timedelta(days=SO_NGAY_MOI_CAP_NHAT)]


# ---------------------------------------------------------------- bộ lọc nâng cao
# mã trường -> (nhóm, cột). Nhóm quyết định phép so sánh được dùng.
TRUONG_LOC = {
    "ten": ("chu", KhachHang.ten), "ma_kh": ("chu", KhachHang.ma_kh), "sdt": ("chu", KhachHang.sdt),
    "sdt_phu": ("chu", KhachHang.sdt_phu), "email": ("chu", KhachHang.email), "dia_chi": ("chu", KhachHang.dia_chi),
    "tinh": ("chu", KhachHang.tinh), "quan_huyen": ("chu", KhachHang.quan_huyen), "phuong_xa": ("chu", KhachHang.phuong_xa),
    "quoc_gia": ("chu", KhachHang.quoc_gia), "ma_so_thue": ("chu", KhachHang.ma_so_thue), "ghi_chu": ("chu", KhachHang.ghi_chu),
    "gioi_tinh": ("ma", KhachHang.gioi_tinh), "ngay_sinh": ("ngay", KhachHang.ngay_sinh),
    "giai_doan_id": ("id", KhachHang.giai_doan_id), "phu_trach_id": ("id", KhachHang.phu_trach_id),
    "nhom_id": ("id", KhachHang.nhom_id), "mo_hinh_id": ("id", KhachHang.mo_hinh_id), "tao_boi_id": ("id", KhachHang.tao_boi_id),
    "nguon_dau": ("id", KhachHang.nguon_id), "nguon": ("nguon", None),
    "so_tuong_tac": ("so", KhachHang.so_tuong_tac),
    "tao_luc": ("thoi_gian", KhachHang.tao_luc), "sua_luc": ("thoi_gian", KhachHang.sua_luc),
    "lien_he_cuoi": ("thoi_gian", KhachHang.lien_he_cuoi),
    "lh_ten": ("lh", NguoiLienHe.ten), "lh_sdt": ("lh", NguoiLienHe.sdt), "lh_email": ("lh", NguoiLienHe.email),
    "lh_chuc_vu": ("lh", NguoiLienHe.chuc_vu),
}
PHEP = {
    "chu": ("chua", "khong_chua", "bang", "khac", "bat_dau", "trong", "khong_trong"),
    "lh": ("chua", "khong_chua", "bang", "bat_dau", "trong", "khong_trong"),
    "ma": ("thuoc", "khong_thuoc", "trong", "khong_trong"),
    "id": ("thuoc", "khong_thuoc", "trong", "khong_trong"),
    "nguon": ("thuoc", "khong_thuoc", "trong", "khong_trong"),
    "so": ("bang", "khac", "lon_hon", "nho_hon", "trong", "khong_trong"),
    "ngay": ("tu", "den", "trong", "khong_trong"),
    "thoi_gian": ("tu", "den", "khoang_tg", "trong", "khong_trong"),
    "hop_tich": ("co", "khong"),
}
KIEU_TR_NHOM = {"chu": "chu", "chu_dai": "chu", "lien_ket": "chu", "chon_1": "ma", "chon_nhieu": "chon_nhieu",
                "so": "so", "ngay": "ngay", "ngay_gio": "ngay", "hop_tich": "hop_tich"}
PHEP["chon_nhieu"] = ("co_mot", "trong", "khong_trong")
TOI_DA_DIEU_KIEN = 30


def _rong(cot):
    return or_(cot.is_(None), cot == "")


def _ds(v) -> list:
    ds = v if isinstance(v, list) else [v]
    ds = [x for x in ds if x not in (None, "")]
    if not ds:
        raise HTTPException(400, "Điều kiện lọc thiếu giá trị.")
    return ds[:200]


def _id_ds(v) -> list[int]:
    try:
        return [int(x) for x in _ds(v)]
    except (TypeError, ValueError):
        raise HTTPException(400, "Điều kiện lọc có giá trị không hợp lệ.")


def _chu(nhom_phep: str, cot, phep: str, v):
    if phep == "trong":
        return _rong(cot)
    if phep == "khong_trong":
        return not_(_rong(cot))
    v = str(v if v is not None else "").strip()
    if not v:
        raise HTTPException(400, "Điều kiện lọc thiếu giá trị.")
    v_tim = v.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    if phep == "chua":
        return cot.ilike(f"%{v_tim}%", escape="\\")
    if phep == "khong_chua":
        return or_(_rong(cot), not_(cot.ilike(f"%{v_tim}%", escape="\\")))
    if phep == "bat_dau":
        return cot.ilike(f"{v_tim}%", escape="\\")
    if phep == "bang":
        return func.lower(cot) == v.lower()
    if phep == "khac":
        return or_(_rong(cot), func.lower(cot) != v.lower())
    raise HTTPException(400, "Phép so sánh không hợp lệ.")


def _mot_dieu_kien(s: Session, ct: int, d: dict, truong_rieng: dict):
    if not isinstance(d, dict):
        raise HTTPException(400, "Điều kiện lọc không hợp lệ.")
    ma, phep, v = str(d.get("truong") or ""), str(d.get("phep") or ""), d.get("gia_tri")
    if ma.startswith("tr:"):
        t = truong_rieng.get(ma[3:])
        if not t:
            raise HTTPException(400, "Trường riêng trong bộ lọc không còn (có thể đã bị xoá).")
        nhom = KIEU_TR_NHOM.get(t.kieu)
        if not nhom:
            raise HTTPException(400, f'Không lọc được theo trường "{t.ten}".')
        goc = KhachHang.truong_rieng[t.ma]
        cot = goc.as_float() if nhom == "so" else goc.as_boolean() if nhom == "hop_tich" else goc.as_string()
    elif ma in TRUONG_LOC:
        nhom, cot = TRUONG_LOC[ma]
    else:
        raise HTTPException(400, "Trường lọc không hợp lệ.")
    if phep not in PHEP[nhom]:
        raise HTTPException(400, "Phép so sánh không hợp lệ.")

    if nhom == "chu":
        return _chu(nhom, cot, phep, v)
    if nhom == "lh":
        if phep == "trong":
            return not_(exists().where(NguoiLienHe.khach_id == KhachHang.id, not_(_rong(cot))))
        if phep == "khong_trong":
            return exists().where(NguoiLienHe.khach_id == KhachHang.id, not_(_rong(cot)))
        return exists().where(NguoiLienHe.khach_id == KhachHang.id, _chu(nhom, cot, phep, v))
    if nhom in ("id", "ma"):
        if phep == "trong":
            return cot.is_(None) if nhom == "id" else _rong(cot)
        if phep == "khong_trong":
            return cot.is_not(None) if nhom == "id" else not_(_rong(cot))
        ds = _id_ds(v) if nhom == "id" else [str(x) for x in _ds(v)]
        return cot.in_(ds) if phep == "thuoc" else or_(cot.is_(None), cot.not_in(ds))
    if nhom == "nguon":
        co_nguon = exists().where(KhachNguon.khach_id == KhachHang.id)
        if phep == "trong":
            return not_(co_nguon)
        if phep == "khong_trong":
            return co_nguon
        ds = _id_ds(v)
        trong = exists().where(KhachNguon.khach_id == KhachHang.id, KhachNguon.nguon_id.in_(ds))
        return trong if phep == "thuoc" else not_(trong)
    if nhom == "so":
        if phep == "trong":
            return cot.is_(None)
        if phep == "khong_trong":
            return cot.is_not(None)
        try:
            so = float(str(v).replace(",", "."))
        except (TypeError, ValueError):
            raise HTTPException(400, "Điều kiện lọc cần 1 con số.")
        return {"bang": cot == so, "khac": or_(cot.is_(None), cot != so), "lon_hon": cot >= so, "nho_hon": cot <= so}[phep]
    if nhom == "hop_tich":
        return cot.is_(True) if phep == "co" else or_(cot.is_(None), cot.is_(False))
    if nhom == "chon_nhieu":
        if phep == "trong":
            return or_(_rong(cot), cot == "[]")
        if phep == "khong_trong":
            return and_(not_(_rong(cot)), cot != "[]")
        # Lưu dạng danh sách JSON -> tìm chuỗi "lựa chọn" (có ngoặc kép) trong chữ JSON. Chữ có dấu có thể được lưu
        # dạng mã ấ (bắt được khi test "Hoá chất") -> tìm cả 2 dạng.
        mau = {json.dumps(str(x), ensure_ascii=a).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
               for x in _ds(v) for a in (True, False)}
        return or_(*[cot.like(f"%{m}%", escape="\\") for m in mau])
    if nhom == "ngay":  # lưu chữ "YYYY-MM-DD" (ngày giờ: "YYYY-MM-DDTHH:MM") -> so chữ đúng thứ tự
        if phep == "trong":
            return _rong(cot)
        if phep == "khong_trong":
            return not_(_rong(cot))
        n = _ngay(v, "Ngày lọc").isoformat()
        return and_(not_(_rong(cot)), cot >= n) if phep == "tu" else and_(not_(_rong(cot)), func.substr(cot, 1, 10) <= n)
    if nhom == "thoi_gian":
        if phep == "trong":
            return cot.is_(None)
        if phep == "khong_trong":
            return cot.is_not(None)
        if phep == "khoang_tg":
            g = v if isinstance(v, dict) else {"ma": v}
            if g.get("ma") not in THOI_GIAN:
                raise HTTPException(400, "Khoảng thời gian không hợp lệ.")
            return and_(*dk_thoi_gian(cot, g["ma"], g.get("tu", ""), g.get("den", ""))) if g["ma"] != "khoang" or g.get("tu") or g.get("den") else cot.is_not(None)
        n = _ngay(v, "Ngày lọc")
        return cot >= _luc_utc(n) if phep == "tu" else cot < _luc_utc(n + timedelta(days=1))
    raise HTTPException(400, "Điều kiện lọc không hợp lệ.")


def dk_nang_cao(s: Session, cong_ty_id: int, ds, cach: str = "va") -> list:
    if not ds:
        return []
    if isinstance(ds, str):
        try:
            ds = json.loads(ds)
        except ValueError:
            raise HTTPException(400, "Bộ lọc nâng cao không đọc được.")
    if not isinstance(ds, list):
        raise HTTPException(400, "Bộ lọc nâng cao không hợp lệ.")
    if len(ds) > TOI_DA_DIEU_KIEN:
        raise HTTPException(400, f"Tối đa {TOI_DA_DIEU_KIEN} điều kiện.")
    tr = {t.ma: t for t in s.scalars(select(TruongRieng).where(TruongRieng.cong_ty_id == cong_ty_id))}
    dk = [_mot_dieu_kien(s, cong_ty_id, d, tr) for d in ds]
    if not dk:
        return []
    return [or_(*dk)] if cach == "hoac" else dk


# ---------------------------------------------------------------- sắp xếp
COT_SAP_XEP = {"ma_kh": KhachHang.ma_kh, "ten": KhachHang.ten, "sdt": KhachHang.sdt, "email": KhachHang.email,
               "tinh": KhachHang.tinh, "tao_luc": KhachHang.tao_luc, "sua_luc": KhachHang.sua_luc,
               "lien_he_cuoi": KhachHang.lien_he_cuoi, "so_tuong_tac": KhachHang.so_tuong_tac,
               "ngay_sinh": KhachHang.ngay_sinh, "giai_doan_id": KhachHang.giai_doan_id,
               "phu_trach_id": KhachHang.phu_trach_id, "nhom_id": KhachHang.nhom_id, "ma_so_thue": KhachHang.ma_so_thue}
SAP_XEP_CU = {"moi": "-tao_luc", "cu": "tao_luc", "ten": "ten", "lien_he": "-lien_he_cuoi"}


def thu_tu(sap_xep: str):
    """'ten' tăng dần, '-ten' giảm dần; ô trống luôn xuống cuối."""
    sx = SAP_XEP_CU.get(sap_xep, sap_xep or "-tao_luc")
    giam = sx.startswith("-")
    cot = COT_SAP_XEP.get(sx.lstrip("-"), KhachHang.tao_luc)
    return (cot.desc() if giam else cot.asc()).nulls_last()


# ---------------------------------------------------------------- bộ lọc đã lưu
TOI_DA_BO_LOC = 50


def bo_loc_dict(b: BoLoc, nd: NguoiDangDung) -> dict:
    return {"id": b.id, "ten": b.ten, "du_lieu": b.du_lieu or {}, "chia_se": b.chia_se, "nguoi_dung_id": b.nguoi_dung_id,
            "cua_toi": b.nguoi_dung_id == nd.nguoi.id}


def ds_bo_loc(s: Session, nd: NguoiDangDung) -> list[dict]:
    ds = s.scalars(select(BoLoc).where(BoLoc.cong_ty_id == nd.cong_ty_id,
                                       or_(BoLoc.nguoi_dung_id == nd.nguoi.id, BoLoc.chia_se.is_(True)))
                   .order_by(BoLoc.ten)).all()
    return [bo_loc_dict(b, nd) for b in ds]


def luu_bo_loc(s: Session, nd: NguoiDangDung, body: dict, bo_loc_id: int | None = None) -> dict:
    from .khach import ghi_nhat_ky
    ten = str(body.get("ten") or "").strip()
    if not ten or len(ten) > 100:
        raise HTTPException(400, "Tên bộ lọc 1–100 ký tự.")
    du_lieu = body.get("du_lieu") or {}
    if not isinstance(du_lieu, dict) or len(json.dumps(du_lieu, ensure_ascii=False)) > 20000:
        raise HTTPException(400, "Bộ lọc không hợp lệ hoặc quá dài.")
    dk_nang_cao(s, nd.cong_ty_id, du_lieu.get("dk") or [], du_lieu.get("cach", "va"))  # kiểm hợp lệ trước khi lưu
    if bo_loc_id:
        b = s.get(BoLoc, bo_loc_id)
        if not b or b.cong_ty_id != nd.cong_ty_id or (b.nguoi_dung_id != nd.nguoi.id and not nd.la_admin()):
            raise HTTPException(404, "Không tìm thấy bộ lọc (hoặc không phải bộ lọc của bạn).")
    else:
        so = s.scalar(select(func.count()).select_from(BoLoc).where(BoLoc.cong_ty_id == nd.cong_ty_id,
                                                                    BoLoc.nguoi_dung_id == nd.nguoi.id))
        if so >= TOI_DA_BO_LOC:
            raise HTTPException(400, f"Mỗi người tối đa {TOI_DA_BO_LOC} bộ lọc — xoá bớt bộ lọc cũ.")
        b = BoLoc(cong_ty_id=nd.cong_ty_id, nguoi_dung_id=nd.nguoi.id)
        s.add(b)
    b.ten, b.du_lieu, b.chia_se = ten, du_lieu, bool(body.get("chia_se"))
    s.flush()
    ghi_nhat_ky(s, nd, "bo_loc", b.id, "luu", sau={"ten": ten, "chia_se": b.chia_se})
    return bo_loc_dict(b, nd)


def xoa_bo_loc(s: Session, nd: NguoiDangDung, bo_loc_id: int):
    from .khach import ghi_nhat_ky
    b = s.get(BoLoc, bo_loc_id)
    if not b or b.cong_ty_id != nd.cong_ty_id or (b.nguoi_dung_id != nd.nguoi.id and not nd.la_admin()):
        raise HTTPException(404, "Không tìm thấy bộ lọc (hoặc không phải bộ lọc của bạn).")
    ghi_nhat_ky(s, nd, "bo_loc", b.id, "xoa", truoc={"ten": b.ten, "du_lieu": b.du_lieu, "chia_se": b.chia_se})
    s.delete(b)


# ---------------------------------------------------------------- cài đặt riêng từng người
KHOA_CAI_DAT = {"cot_khach": 4000, "thong_bao_tat": 1000}  # khoá được phép -> độ dài tối đa (chữ JSON); 08/12/2026 Lượt 5F thêm thong_bao_tat


def doc_cai_dat(s: Session, nd: NguoiDangDung, khoa: str):
    if khoa not in KHOA_CAI_DAT:
        raise HTTPException(404, "Không có cài đặt này.")
    c = s.scalar(select(CaiDatNguoi).where(CaiDatNguoi.nguoi_dung_id == nd.nguoi.id,
                                           CaiDatNguoi.cong_ty_id == nd.cong_ty_id, CaiDatNguoi.khoa == khoa))
    return {"khoa": khoa, "gia_tri": c.gia_tri if c else None}


def luu_cai_dat(s: Session, nd: NguoiDangDung, khoa: str, gia_tri):
    if khoa not in KHOA_CAI_DAT:
        raise HTTPException(404, "Không có cài đặt này.")
    if len(json.dumps(gia_tri, ensure_ascii=False)) > KHOA_CAI_DAT[khoa]:
        raise HTTPException(400, "Cài đặt quá dài.")
    if khoa == "cot_khach" and gia_tri is not None and (
            not isinstance(gia_tri, list) or not all(isinstance(x, str) and len(x) <= 70 for x in gia_tri)):
        raise HTTPException(400, "Danh sách cột không hợp lệ.")
    c = s.scalar(select(CaiDatNguoi).where(CaiDatNguoi.nguoi_dung_id == nd.nguoi.id,
                                           CaiDatNguoi.cong_ty_id == nd.cong_ty_id, CaiDatNguoi.khoa == khoa))
    if gia_tri is None:
        if c:
            s.delete(c)
        return {"khoa": khoa, "gia_tri": None}
    if not c:
        c = CaiDatNguoi(nguoi_dung_id=nd.nguoi.id, cong_ty_id=nd.cong_ty_id, khoa=khoa)
        s.add(c)
    c.gia_tri = gia_tri
    return {"khoa": khoa, "gia_tri": gia_tri}
