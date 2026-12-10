"""Chiến dịch — 07/12/2026 Lượt 3A (KE_HOACH_DAY_DU 5.1–5.2, khảo sát quản trị lượt 3 mục 6.2).

Chiến dịch = đường ống bán hàng (các bước riêng) + giỏ khách có người phụ trách; mỗi khách trong chiến dịch là 1 cơ hội (app/co_hoi.py).
Quyền "Chiến dịch": Truy cập = thấy chiến dịch mình quản lý / tạo / tham gia; Xem tất cả = thấy mọi chiến dịch.
Thêm = tạo chiến dịch. Sửa / Xoá: ô tương ứng + (người quản lý / người tạo / Xem tất cả).
Người tham gia: "tat_ca" (mọi người trong công ty) / "phong_ban" (phòng đã chọn + phòng con) / "nhan_vien" (bảng nhân viên).
"""
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import case, exists, func, or_, select, update
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import BoPhan, ChienDich, ChienDichNguoi, CoHoi, CongTy, LyDoThatBai, ThanhVien, bay_gio

BUOC_MAC_DINH = [("Thông tin khách hàng", 20), ("Tiếp cận khách hàng", 40), ("Gặp mặt và chăm sóc", 60), ("Chốt sales - Bán hàng", 80)]
KIEU_THAM_GIA = ("tat_ca", "phong_ban", "nhan_vien")
CACH_CHIA = {"tay": "Không tự chia", "deu": "Chia đều số lượng", "luot": "Chia theo lượt", "phan_tram": "Chia theo %"}
TOI_DA_BUOC = 20
TOI_DA_NGUOI = 200


# ---------------------------------------------------------------- người tham gia
def phong_tham_gia(s: Session, cd: ChienDich) -> set[int]:
    ra: set[int] = set()
    for p in cd.tham_gia_phong or []:
        ra |= Q.phong_con(s, cd.cong_ty_id, p)
    return ra


def bang_nguoi(s: Session, cd_id: int) -> list[ChienDichNguoi]:
    return list(s.scalars(select(ChienDichNguoi).where(ChienDichNguoi.chien_dich_id == cd_id)
                          .order_by(ChienDichNguoi.thu_tu, ChienDichNguoi.id)))


def la_tham_gia(s: Session, cd: ChienDich, nguoi_id: int) -> bool:
    """Người này có trong chiến dịch (người quản lý luôn có)."""
    if nguoi_id == cd.quan_ly_id:
        return True
    tv = s.scalar(select(ThanhVien).where(ThanhVien.cong_ty_id == cd.cong_ty_id, ThanhVien.nguoi_dung_id == nguoi_id))
    if not tv:
        return False
    if cd.tham_gia_kieu == "tat_ca":
        return True
    if cd.tham_gia_kieu == "phong_ban":
        return tv.bo_phan_id in phong_tham_gia(s, cd)
    return bool(s.scalar(select(ChienDichNguoi.id).where(ChienDichNguoi.chien_dich_id == cd.id, ChienDichNguoi.nguoi_dung_id == nguoi_id)))


def nguoi_tham_gia(s: Session, cd: ChienDich) -> list[int]:
    """Mọi người đang làm trong chiến dịch (để hiện danh sách / chọn người phụ trách cơ hội)."""
    q = select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == cd.cong_ty_id, ThanhVien.dang_dung.is_(True))
    if cd.tham_gia_kieu == "phong_ban":
        q = q.where(ThanhVien.bo_phan_id.in_(phong_tham_gia(s, cd) or {0}))
    elif cd.tham_gia_kieu == "nhan_vien":
        q = q.where(ThanhVien.nguoi_dung_id.in_(select(ChienDichNguoi.nguoi_dung_id).where(ChienDichNguoi.chien_dich_id == cd.id)))
    ra = list(dict.fromkeys([cd.quan_ly_id, *s.scalars(q)]))
    return ra


# ---------------------------------------------------------------- quyền
def dieu_kien_xem(s: Session, nd: NguoiDangDung, ca_da_xoa: bool = False) -> list:
    nd.can("chien_dich", Q.T, "Nhóm quyền của bạn chưa được vào Chiến dịch.")
    co_ban = [ChienDich.cong_ty_id == nd.cong_ty_id]
    if not ca_da_xoa:
        co_ban.append(ChienDich.xoa_luc.is_(None))
    if nd.co("chien_dich", Q.A):
        return co_ban
    toi = nd.nguoi.id
    hoac = [ChienDich.quan_ly_id == toi, ChienDich.tao_boi_id == toi, ChienDich.tham_gia_kieu == "tat_ca",
            exists().where(ChienDichNguoi.chien_dich_id == ChienDich.id, ChienDichNguoi.nguoi_dung_id == toi,
                           ChienDich.tham_gia_kieu == "nhan_vien")]
    tv = nd.thanh_vien
    if tv and tv.bo_phan_id:
        # chiến dịch theo phòng ban: phòng của mình nằm trong (phòng đã chọn + phòng con) — lọc lại bằng Python (JSON)
        ids = [cd.id for cd in s.scalars(select(ChienDich).where(ChienDich.cong_ty_id == nd.cong_ty_id, ChienDich.tham_gia_kieu == "phong_ban"))
               if tv.bo_phan_id in phong_tham_gia(s, cd)]
        if ids:
            hoac.append(ChienDich.id.in_(ids))
    return co_ban + [or_(*hoac)]


def lay(s: Session, nd: NguoiDangDung, cd_id: int, ca_da_xoa: bool = False) -> ChienDich:
    cd = s.scalar(select(ChienDich).where(ChienDich.id == cd_id, *dieu_kien_xem(s, nd, ca_da_xoa)))
    if not cd:
        raise HTTPException(404, "Không tìm thấy chiến dịch (hoặc bạn không có quyền xem).")
    return cd


def la_quan_ly(nd: NguoiDangDung, cd: ChienDich) -> bool:
    """Người quản lý / người tạo / có Xem tất cả chiến dịch: thấy mọi cơ hội, trộn / chia được."""
    return nd.co("chien_dich", Q.A) or nd.nguoi.id in (cd.quan_ly_id, cd.tao_boi_id)


def _duoc(nd: NguoiDangDung, cd: ChienDich, cot: str) -> bool:
    return nd.co("chien_dich", cot) and la_quan_ly(nd, cd)


def sua_duoc(nd: NguoiDangDung, cd: ChienDich) -> bool:
    return _duoc(nd, cd, Q.S)


def xoa_duoc(nd: NguoiDangDung, cd: ChienDich) -> bool:
    return _duoc(nd, cd, Q.X)


# ---------------------------------------------------------------- kiểm dữ liệu
def _so(v, ten: str, nho: int, lon: int) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} phải là số.")
    if not nho <= n <= lon:
        raise HTTPException(400, f"{ten} từ {nho} đến {lon}.")
    return n


def _ma_moi(s: Session, ct: int) -> str:
    while True:
        s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_cd=func.coalesce(CongTy.so_dem_cd, 0) + 1))
        c = s.get(CongTy, ct)
        s.refresh(c)
        ma = f"CD{c.so_dem_cd:04d}"
        if not s.scalar(select(ChienDich.id).where(ChienDich.cong_ty_id == ct, func.lower(ChienDich.ma) == ma.lower())):
            return ma


def _chuan_buoc(ds, cu: list | None) -> list[dict]:
    if not isinstance(ds, list) or not ds:
        raise HTTPException(400, "Chiến dịch phải có ít nhất 1 bước xử lý.")
    if len(ds) > TOI_DA_BUOC:
        raise HTTPException(400, f"Tối đa {TOI_DA_BUOC} bước.")
    co_id = {b["id"] for b in (cu or [])}
    lon = max(co_id, default=0)
    ra, ten_da = [], set()
    for i, b in enumerate(ds, 1):
        if not isinstance(b, dict):
            raise HTTPException(400, "Bước không hợp lệ.")
        ten = str(b.get("ten") or "").strip()
        if not ten or len(ten) > 120:
            raise HTTPException(400, f"Bước {i}: tên 1–120 ký tự.")
        if ten.lower() in ten_da:
            raise HTTPException(400, f"Bước \"{ten}\" bị trùng tên.")
        ten_da.add(ten.lower())
        bid = b.get("id")
        if bid in co_id:
            co_id.discard(bid)  # giữ id cũ (cơ hội đang ở bước này không đổi)
        else:
            lon += 1
            bid = lon
        xs = b.get("xac_suat")
        ra.append({"id": bid, "ten": ten, "mo_ta": str(b.get("mo_ta") or "").strip()[:500],
                   "xac_suat": None if xs in (None, "") else _so(xs, f"Bước {i}: xác suất", 0, 100)})
    return ra


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: ChienDich | None) -> dict:
    ct, ra = nd.cong_ty_id, {}
    if "ten" in d or cu is None:
        ten = str(d.get("ten") or "").strip() or f"Chiến dịch bán hàng ngày {datetime.now(CV.GIO_VN):%d/%m/%Y}"
        if len(ten) > 255:
            raise HTTPException(400, "Tên chiến dịch tối đa 255 ký tự.")
        ra["ten"] = ten
    if str(d.get("ma") or "").strip():
        ma = str(d["ma"]).strip()[:40]
        if s.scalar(select(ChienDich.id).where(ChienDich.cong_ty_id == ct, func.lower(ChienDich.ma) == ma.lower(),
                                               ChienDich.id != (cu.id if cu else 0))):
            raise HTTPException(400, f"Mã chiến dịch {ma} đã có.")
        ra["ma"] = ma
    if "mo_ta" in d:
        ra["mo_ta"] = str(d.get("mo_ta") or "").strip()[:20000]
    if "cho_giay" in d:
        ra["cho_giay"] = _so(d.get("cho_giay") or 0, "Thời gian chờ", 0, 86400)
    for f in ("cho_trung", "xem_toan_bo", "an_thong_tin", "uu_tien_npt", "dat_npt_khach"):
        if f in d:
            ra[f] = bool(d.get(f))
    if "tu_them" in d:  # 07/12/2026 Lượt 3F
        from . import tu_them
        ra["tu_them"] = tu_them.chuan(d.get("tu_them"), cu.tu_them if cu else None)
    if cu is None or ("quan_ly_id" in d and str(d.get("quan_ly_id")) != str(cu.quan_ly_id)):  # giữ nguyên người cũ (kể cả đã nghỉ) thì không kiểm lại
        ra["quan_ly_id"] = CV._dang_lam(s, ct, d.get("quan_ly_id") or nd.nguoi.id)
    if "tham_gia_kieu" in d:
        if d["tham_gia_kieu"] not in KIEU_THAM_GIA:
            raise HTTPException(400, "Kiểu người tham gia không hợp lệ.")
        ra["tham_gia_kieu"] = d["tham_gia_kieu"]
    if "tham_gia_phong" in d:
        ds = d.get("tham_gia_phong") or []
        if not isinstance(ds, list):
            raise HTTPException(400, "Phòng ban tham gia không hợp lệ.")
        co = set(s.scalars(select(BoPhan.id).where(BoPhan.cong_ty_id == ct)))
        try:
            ds = list(dict.fromkeys(int(x) for x in ds))
        except (TypeError, ValueError):
            raise HTTPException(400, "Phòng ban tham gia không hợp lệ.")
        if set(ds) - co:
            raise HTTPException(400, "Phòng ban tham gia không hợp lệ.")
        ra["tham_gia_phong"] = ds
    kieu = ra.get("tham_gia_kieu", cu.tham_gia_kieu if cu else "nhan_vien")
    if kieu == "phong_ban" and not ra.get("tham_gia_phong", cu.tham_gia_phong if cu else []):
        raise HTTPException(400, "Chọn ít nhất 1 phòng ban tham gia.")
    if "ly_do_ids" in d:
        ds = d.get("ly_do_ids") or []
        co = set(s.scalars(select(LyDoThatBai.id).where(LyDoThatBai.cong_ty_id == ct)))
        try:
            ds = list(dict.fromkeys(int(x) for x in ds))
        except (TypeError, ValueError):
            raise HTTPException(400, "Lý do thất bại không hợp lệ.")
        if set(ds) - co:
            raise HTTPException(400, "Lý do thất bại không hợp lệ.")
        ra["ly_do_ids"] = ds
    for f, ten in (("thanh_cong_cd_id", "Chiến dịch khi thành công"), ("that_bai_cd_id", "Chiến dịch khi thất bại")):
        if f in d:
            v = d.get(f) or None
            if v is not None:
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    raise HTTPException(400, f"{ten} không hợp lệ.")
                if cu and v == cu.id:
                    raise HTTPException(400, f"{ten} phải là chiến dịch khác.")
                if not s.scalar(select(ChienDich.id).where(ChienDich.id == v, ChienDich.cong_ty_id == ct, ChienDich.xoa_luc.is_(None))):
                    raise HTTPException(400, f"{ten} không tồn tại.")
            ra[f] = v
    if "cach_chia" in d:
        if not isinstance(d["cach_chia"], str) or d["cach_chia"] not in CACH_CHIA:  # KT-08: [] / {} làm lỗi 500
            raise HTTPException(400, "Cách chia không hợp lệ.")
        ra["cach_chia"] = d["cach_chia"]
    if "buoc" in d or cu is None:
        mac = [{"ten": t, "xac_suat": x} for t, x in BUOC_MAC_DINH]
        ra["buoc"] = _chuan_buoc(d["buoc"] if "buoc" in d else mac, cu.buoc if cu else None)
    return ra


def _chuan_nguoi(s: Session, nd: NguoiDangDung, ds, cu: ChienDich | None = None) -> list[dict]:
    """Bảng nhân viên: [{"nguoi_dung_id", "nhan_tu_dong", "phan_tram"}] theo thứ tự trên xuống.
    Người đã có trong bảng mà nay đã nghỉ: lặng lẽ bỏ ra (không báo lỗi khi sửa chiến dịch); người mới phải đang làm."""
    if not isinstance(ds, list):
        raise HTTPException(400, "Bảng nhân viên không hợp lệ.")
    if len(ds) > TOI_DA_NGUOI:
        raise HTTPException(400, f"Tối đa {TOI_DA_NGUOI} nhân viên.")
    ra, da = [], set()
    for x in ds:
        if not isinstance(x, dict):
            x = {"nguoi_dung_id": x}
        try:
            nid = CV._dang_lam(s, nd.cong_ty_id, x.get("nguoi_dung_id"))
        except HTTPException:
            if cu and str(x.get("nguoi_dung_id")) in {str(o.nguoi_dung_id) for o in bang_nguoi(s, cu.id)}:
                continue
            raise
        if nid in da:
            continue
        da.add(nid)
        ra.append({"nguoi_dung_id": nid, "nhan_tu_dong": x.get("nhan_tu_dong", True) is not False,
                   "phan_tram": _so(x.get("phan_tram") or 0, "Phần trăm", 0, 100)})
    return ra


def _dat_nguoi(s: Session, cd: ChienDich, ds: list[dict]):
    cu = {x.nguoi_dung_id: x for x in bang_nguoi(s, cd.id)}
    moi = {x["nguoi_dung_id"] for x in ds}
    for nid, x in cu.items():
        if nid not in moi:
            s.delete(x)
    for i, x in enumerate(ds):
        o = cu.get(x["nguoi_dung_id"])
        if not o:
            o = ChienDichNguoi(chien_dich_id=cd.id, nguoi_dung_id=x["nguoi_dung_id"])
            s.add(o)
        o.nhan_tu_dong, o.phan_tram, o.thu_tu = x["nhan_tu_dong"], x["phan_tram"], i
    s.flush()


def _kiem_chia(s: Session, cd: ChienDich):
    """Chia theo %: tổng % của người nhận tự động phải = 100. Kiểm sau khi đã ghi bảng nhân viên."""
    if cd.cach_chia != "phan_tram":
        return
    tong = sum(x.phan_tram for x in bang_nguoi(s, cd.id) if x.nhan_tu_dong)
    if tong != 100:
        raise HTTPException(400, f"Chia theo %: tổng % của người nhận cơ hội tự động phải bằng 100 (đang là {tong}).")


def _tom_tat(s: Session, cd: ChienDich) -> dict:
    return {"ma": cd.ma, "ten": cd.ten, "mo_ta": cd.mo_ta, "cho_giay": cd.cho_giay, "cho_trung": cd.cho_trung, "quan_ly_id": cd.quan_ly_id,
            "tham_gia_kieu": cd.tham_gia_kieu, "tham_gia_phong": list(cd.tham_gia_phong or []), "xem_toan_bo": cd.xem_toan_bo,
            "an_thong_tin": cd.an_thong_tin, "ly_do_ids": list(cd.ly_do_ids or []), "thanh_cong_cd_id": cd.thanh_cong_cd_id,
            "that_bai_cd_id": cd.that_bai_cd_id, "cach_chia": cd.cach_chia, "uu_tien_npt": cd.uu_tien_npt, "dat_npt_khach": cd.dat_npt_khach,
            "buoc": [dict(b) for b in cd.buoc or []],
            "nguoi": [[x.nguoi_dung_id, x.nhan_tu_dong, x.phan_tram] for x in bang_nguoi(s, cd.id)]}


# ---------------------------------------------------------------- tạo / sửa / xoá
def tao(s: Session, nd: NguoiDangDung, d: dict) -> ChienDich:
    nd.can("chien_dich", Q.TH, "Nhóm quyền của bạn không được thêm chiến dịch.")
    o = _chuan(s, nd, d, None)
    o.setdefault("ma", _ma_moi(s, nd.cong_ty_id))
    cd = ChienDich(cong_ty_id=nd.cong_ty_id, tao_boi_id=nd.nguoi.id, **o)
    s.add(cd)
    s.flush()
    _dat_nguoi(s, cd, _chuan_nguoi(s, nd, d.get("nguoi") or []))
    _kiem_chia(s, cd)
    K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "tao", sau=_tom_tat(s, cd))
    return cd


def sua(s: Session, nd: NguoiDangDung, cd: ChienDich, d: dict) -> ChienDich:
    if not sua_duoc(nd, cd):
        raise HTTPException(403, "Bạn không có quyền sửa chiến dịch này.")
    truoc = _tom_tat(s, cd)
    o = _chuan(s, nd, d, cd)
    if "buoc" in o:
        con = {b["id"] for b in o["buoc"]}
        bo = [b for b in cd.buoc or [] if b["id"] not in con]
        for b in bo:
            n = s.scalar(select(func.count()).select_from(CoHoi).where(CoHoi.chien_dich_id == cd.id, CoHoi.buoc_id == b["id"],
                                                                      CoHoi.xoa_luc.is_(None)))
            if n:
                raise HTTPException(409, f"Bước \"{b['ten']}\" đang có {n} cơ hội — chuyển các cơ hội sang bước khác rồi mới xoá bước.")
    for f, v in o.items():
        setattr(cd, f, v)
    if "nguoi" in d:
        _dat_nguoi(s, cd, _chuan_nguoi(s, nd, d.get("nguoi") or [], cd))
    _kiem_chia(s, cd)
    cd.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(s, cd)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    if doi:
        K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "sua", truoc={f: truoc[f] for f in doi}, sau=doi)
    return cd


def xoa(s: Session, nd: NguoiDangDung, cd: ChienDich):
    """Xoá = chuyển sang "Đã xoá" (cơ hội giữ nguyên, khôi phục được)."""
    if not xoa_duoc(nd, cd):
        raise HTTPException(403, "Bạn không có quyền xoá chiến dịch này.")
    cd.xoa_luc = bay_gio()
    K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "xoa", truoc={"ma": cd.ma, "ten": cd.ten})


def khoi_phuc(s: Session, nd: NguoiDangDung, cd: ChienDich):
    if not xoa_duoc(nd, cd):
        raise HTTPException(403, "Bạn không có quyền khôi phục chiến dịch này.")
    cd.xoa_luc = None
    K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "khoi_phuc", sau={"ma": cd.ma, "ten": cd.ten})


# ---------------------------------------------------------------- xem
def dau_thang_vn() -> datetime:
    n = datetime.now(CV.GIO_VN)
    return n.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _thong_ke(s: Session, ids: list[int]) -> dict[int, dict]:
    ra = {i: {"moi_thang": 0, "so_khach": 0, "so_co_hoi": 0, "dang_mo": 0} for i in ids}
    if not ids:
        return ra
    dau = dau_thang_vn()
    for cid, tong, khach, mo, moi in s.execute(
            select(CoHoi.chien_dich_id, func.count(), func.count(CoHoi.khach_id.distinct()),
                   func.sum(case((CoHoi.ket_qua == "mo", 1), else_=0)), func.sum(case((CoHoi.tao_luc >= dau, 1), else_=0)))
            .where(CoHoi.chien_dich_id.in_(ids), CoHoi.xoa_luc.is_(None)).group_by(CoHoi.chien_dich_id)).all():
        ra[cid] = {"moi_thang": int(moi or 0), "so_khach": int(khach or 0), "so_co_hoi": int(tong or 0), "dang_mo": int(mo or 0)}
    return ra


def cd_dict(s: Session, nd: NguoiDangDung, cd: ChienDich, tk: dict | None = None, day_du: bool = False) -> dict:
    d = {"id": cd.id, "ma": cd.ma, "ten": cd.ten, "mo_ta": cd.mo_ta, "quan_ly_id": cd.quan_ly_id, "tao_boi_id": cd.tao_boi_id,
         "tao_luc": CV._iso(cd.tao_luc), "da_xoa": cd.xoa_luc is not None, "cach_chia": cd.cach_chia,
         "thong_ke": tk if tk is not None else _thong_ke(s, [cd.id])[cd.id]}
    if day_du:
        d.update(_tom_tat(s, cd))
        d["nguoi"] = [{"nguoi_dung_id": x.nguoi_dung_id, "nhan_tu_dong": x.nhan_tu_dong, "phan_tram": x.phan_tram}
                      for x in bang_nguoi(s, cd.id)]
        d["tham_gia"] = nguoi_tham_gia(s, cd)
        d["sua_duoc"], d["xoa_duoc"], d["quan_ly"] = sua_duoc(nd, cd), xoa_duoc(nd, cd), la_quan_ly(nd, cd)
        d["la_tham_gia"] = la_tham_gia(s, cd, nd.nguoi.id)
        d["tu_them"] = cd.tu_them or {}
    return d


def _khoang(tg: str, tu: str, den: str):
    n = datetime.now(CV.GIO_VN).replace(hour=0, minute=0, second=0, microsecond=0)
    if tg == "thang_nay":
        a = n.replace(day=1)
        return a, (a + timedelta(days=32)).replace(day=1)
    if tg == "thang_truoc":
        b = n.replace(day=1)
        return (b - timedelta(days=1)).replace(day=1), b
    if tg == "nam_nay":
        return n.replace(month=1, day=1), n.replace(year=n.year + 1, month=1, day=1)
    if tg == "khoang":
        a = CV.doc_gio(tu + "T00:00", "ngày bắt đầu", False) if tu else None
        b = CV.doc_gio(den + "T00:00", "ngày kết thúc", False) + timedelta(days=1) if den else None
        return a, b
    return None, None


def danh_sach(s: Session, nd: NguoiDangDung, q: str = "", tao_boi_id: int | None = None, da_xoa: bool = False, tg: str = "",
              tu: str = "", den: str = "", sap_xep: str = "moi") -> dict:
    dk = dieu_kien_xem(s, nd, ca_da_xoa=True)
    dk.append(ChienDich.xoa_luc.is_not(None) if da_xoa else ChienDich.xoa_luc.is_(None))
    if q.strip():
        dk.append(or_(ChienDich.ten.ilike(f"%{q.strip()}%"), ChienDich.ma.ilike(f"%{q.strip()}%")))
    if tao_boi_id:
        dk.append(ChienDich.tao_boi_id == tao_boi_id)
    a, b = _khoang(tg, tu, den)
    if a:
        dk.append(ChienDich.tao_luc >= a)
    if b:
        dk.append(ChienDich.tao_luc < b)
    thu_tu = {"cu": (ChienDich.tao_luc, ChienDich.id), "ten": (ChienDich.ten, ChienDich.id)}.get(
        sap_xep, (ChienDich.tao_luc.desc(), ChienDich.id.desc()))
    ds = s.scalars(select(ChienDich).where(*dk).order_by(*thu_tu).limit(1000)).all()
    tk = _thong_ke(s, [x.id for x in ds])
    return {"chien_dich": [cd_dict(s, nd, x, tk[x.id]) for x in ds], "them_duoc": nd.co("chien_dich", Q.TH)}


def ds_gon(s: Session, nd: NguoiDangDung) -> list[dict]:
    """Chiến dịch đang dùng mà người này xem được (ô chọn chiến dịch)."""
    if not nd.co("chien_dich"):
        return []
    return [{"id": x.id, "ma": x.ma, "ten": x.ten, "buoc": x.buoc, "cho_trung": x.cho_trung}
            for x in s.scalars(select(ChienDich).where(*dieu_kien_xem(s, nd)).order_by(ChienDich.tao_luc.desc()).limit(1000))]
