"""Công việc — 06/12/2026 Lượt 2A (nền: quyền, tạo / sửa / xoá, danh sách đơn giản, khách liên quan).

Quyền (Cài đặt -> Phân quyền): "Công việc" (Truy cập / Thêm / Sửa / Xoá / Xem tất cả) + "Công việc của phòng ban trực thuộc".
- Không "Xem tất cả": thấy việc mình LÀM / mình GIAO / mình LIÊN QUAN (+ việc người phòng mình & phòng con làm nếu có quyền phòng ban).
- Sửa: cần ô Sửa + (Xem tất cả / mình giao / mình làm / phòng ban Sửa). Xoá (vào thùng rác): ô Xoá + (Xem tất cả / mình giao /
  phòng ban Xoá).
- Giao việc cho bất kỳ ai đang làm trong công ty (như phần mềm cũ). Khách liên quan: chỉ gắn được khách mình được xem.
Giờ: trình duyệt gửi giờ VN không kèm múi (ô datetime-local) -> hiểu là giờ VN; lưu UTC.
"""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select, update
from sqlalchemy.orm import Session

from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongTy, CongViec, CongViecKhach, CongViecNguoi, KhachHang, LoaiCongViec, ThanhVien, TraoDoi, bay_gio

GIO_VN = timezone(timedelta(hours=7))
MUC_DO = {"khan_cap": "Khẩn cấp", "cao": "Cao", "trung_binh": "Trung bình", "thap": "Thấp"}
TRANG_THAI = {"moi": "Mới giao", "dang_lam": "Đang thực hiện", "cho_xac_nhan": "Chờ xác nhận", "xong": "Đã hoàn thành", "huy": "Huỷ"}
MAU = ["#0f766e", "#2563eb", "#7c3aed", "#db2777", "#dc2626", "#d97706", "#64748b"]
TOI_DA_KHACH = 20
TOI_DA_LIEN_QUAN = 30
TRUONG = ("ten", "noi_dung", "bat_dau", "ket_thuc", "du_kien_xong", "muc_do", "loai_id", "mau", "khoi_luong", "nguoi_lam_id", "cha_id", "du_an_id",
          "quan_trong")


def _utc(d: datetime | None) -> datetime | None:
    return None if d is None else (d if d.tzinfo else d.replace(tzinfo=timezone.utc))


def _iso(d: datetime | None) -> str | None:
    return _utc(d).isoformat() if d else None


def doc_gio(v, ten: str, bat_buoc: bool = True) -> datetime | None:
    """'2026-12-06T09:30' (giờ VN) hoặc ISO có múi -> datetime UTC."""
    if v in (None, ""):
        if bat_buoc:
            raise HTTPException(400, f"Chưa nhập {ten}.")
        return None
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(400, f"{ten[:1].upper() + ten[1:]} không hợp lệ.")
    if d.tzinfo is None:
        d = d.replace(tzinfo=GIO_VN)
    return d.astimezone(timezone.utc)


# ---------------------------------------------------------------- quyền
def _phong(s: Session, nd: NguoiDangDung) -> list[int]:
    return Q.nguoi_phong_truc_thuoc(s, nd.thanh_vien) if nd.thanh_vien else [nd.nguoi.id]


def dieu_kien_xem(s: Session, nd: NguoiDangDung) -> list:
    nd.can("cong_viec", Q.T, "Nhóm quyền của bạn chưa được vào Công việc.")
    co_ban = [CongViec.cong_ty_id == nd.cong_ty_id, CongViec.xoa_luc.is_(None)]
    if nd.co("cong_viec", Q.A):
        return co_ban
    toi = nd.nguoi.id
    hoac = [CongViec.nguoi_lam_id == toi, CongViec.nguoi_giao_id == toi,
            exists().where(CongViecNguoi.cong_viec_id == CongViec.id, CongViecNguoi.nguoi_dung_id == toi)]
    if nd.co("cong_viec_phong_ban", Q.T):
        hoac.append(CongViec.nguoi_lam_id.in_(_phong(s, nd)))
    return co_ban + [or_(*hoac)]


def lay(s: Session, nd: NguoiDangDung, cv_id: int) -> CongViec:
    cv = s.scalar(select(CongViec).where(CongViec.id == cv_id, *dieu_kien_xem(s, nd)))
    if not cv:
        raise HTTPException(404, "Không tìm thấy công việc (hoặc bạn không có quyền xem).")
    return cv


def _duoc(s: Session, nd: NguoiDangDung, cv: CongViec, cot: str) -> bool:
    if not nd.co("cong_viec", cot):
        return False
    toi = nd.nguoi.id
    if nd.co("cong_viec", Q.A) or cv.nguoi_giao_id == toi or (cot == Q.S and cv.nguoi_lam_id == toi):
        return True
    return nd.co("cong_viec_phong_ban", cot) and cv.nguoi_lam_id in _phong(s, nd)


def sua_duoc(s: Session, nd: NguoiDangDung, cv: CongViec) -> bool:
    return _duoc(s, nd, cv, Q.S)


def xoa_duoc(s: Session, nd: NguoiDangDung, cv: CongViec) -> bool:
    return _duoc(s, nd, cv, Q.X)


# ---------------------------------------------------------------- kiểm dữ liệu
def _dang_lam(s: Session, ct: int, nguoi_id) -> int:
    try:
        nid = int(nguoi_id)
    except (TypeError, ValueError):
        raise HTTPException(400, "Người không hợp lệ.")
    if not s.scalar(select(ThanhVien.id).where(ThanhVien.nguoi_dung_id == nid, ThanhVien.cong_ty_id == ct,
                                                ThanhVien.dang_dung.is_(True))):
        raise HTTPException(400, "Người được chọn không thuộc công ty hoặc đã nghỉ.")
    return nid


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: CongViec | None) -> dict:
    """Kiểm + chuẩn hoá các ô gửi lên (chỉ ô có trong d). cu = việc đang sửa (None khi tạo)."""
    ct, ra = nd.cong_ty_id, {}
    if "ten" in d or cu is None:
        ten = str(d.get("ten") or "").strip()
        if not ten:
            raise HTTPException(400, "Chưa nhập tên công việc.")
        if len(ten) > 255:
            raise HTTPException(400, "Tên công việc tối đa 255 ký tự.")
        ra["ten"] = ten
    if "noi_dung" in d:
        ra["noi_dung"] = str(d.get("noi_dung") or "").strip()[:20000]
    if "bat_dau" in d or cu is None:
        ra["bat_dau"] = doc_gio(d.get("bat_dau"), "thời gian bắt đầu") if d.get("bat_dau") else bay_gio().replace(second=0, microsecond=0)
    if "ket_thuc" in d or cu is None:
        ra["ket_thuc"] = (doc_gio(d.get("ket_thuc"), "thời gian kết thúc") if d.get("ket_thuc")
                          else (ra.get("bat_dau") or _utc(cu.bat_dau)) + timedelta(hours=1))  # KT-08: cu.bat_dau từ SQLite không kèm múi giờ -> so sánh lỗi 500
    bd, kt = ra.get("bat_dau", _utc(cu.bat_dau) if cu else None), ra.get("ket_thuc", _utc(cu.ket_thuc) if cu else None)
    if bd and kt and kt < bd:
        raise HTTPException(400, "Thời gian kết thúc phải sau thời gian bắt đầu.")
    if "du_kien_xong" in d:
        ra["du_kien_xong"] = doc_gio(d.get("du_kien_xong"), "ngày dự kiến hoàn thành", False)
    if "muc_do" in d or cu is None:
        m = d.get("muc_do") or "trung_binh"
        if m not in MUC_DO:
            raise HTTPException(400, "Mức độ không hợp lệ.")
        ra["muc_do"] = m
    if "loai_id" in d:
        lid = d.get("loai_id") or None
        if lid is not None:
            if isinstance(lid, bool) or not isinstance(lid, (int, str)) or not str(lid).strip().lstrip("-").isdigit():
                raise HTTPException(400, "Loại công việc không hợp lệ.")  # KT-08: danh sách / từ điển làm lỗi 500
            l = s.get(LoaiCongViec, int(lid))
            if not l or l.cong_ty_id != ct or (l.an and (not cu or cu.loai_id != l.id)):
                raise HTTPException(400, "Loại công việc không hợp lệ.")
            lid = l.id
        ra["loai_id"] = lid
    if "mau" in d:
        m = d.get("mau") or ""
        if m and m not in MAU:
            raise HTTPException(400, "Màu không hợp lệ.")
        ra["mau"] = m
    if "khoi_luong" in d:
        v = d.get("khoi_luong")
        if v in (None, ""):
            ra["khoi_luong"] = None
        else:
            try:
                ra["khoi_luong"] = float(v)
            except (TypeError, ValueError):
                raise HTTPException(400, "Khối lượng phải là số.")
            if ra["khoi_luong"] < 0:
                raise HTTPException(400, "Khối lượng không được âm.")
    if "nguoi_lam_id" in d or cu is None:
        ra["nguoi_lam_id"] = _dang_lam(s, ct, d.get("nguoi_lam_id") or nd.nguoi.id)
    if "du_an_id" in d:  # 06/12/2026 Lượt 2E
        from . import du_an as DA
        ra["du_an_id"] = DA.kiem_gan_viec(s, nd, d.get("du_an_id"), cu.du_an_id if cu else None)
    if "quan_trong" in d:
        ra["quan_trong"] = bool(d.get("quan_trong"))
    if "cha_id" in d:  # 06/12/2026 Lượt 2B: việc con
        cid = d.get("cha_id") or None
        if cid is not None:
            try:
                cha = lay(s, nd, int(cid))
            except (HTTPException, TypeError, ValueError):
                raise HTTPException(400, "Việc cha không tồn tại hoặc bạn không được xem.")
            if cu and (cha.id == cu.id or cu.id in to_tien(s, cha)):
                raise HTTPException(400, "Không chọn chính việc này (hoặc việc con của nó) làm việc cha.")
            cid = cha.id
        ra["cha_id"] = cid
    return ra


def to_tien(s: Session, cv: CongViec) -> list[int]:
    """Các việc cha, ông… của cv (tối đa 50 cấp)."""
    ra, cid = [], cv.cha_id
    while cid and cid not in ra and len(ra) < 50:
        ra.append(cid)
        cid = s.scalar(select(CongViec.cha_id).where(CongViec.id == cid))
    return ra


def _ds_lien_quan(s: Session, nd: NguoiDangDung, ds) -> list[int]:
    if not isinstance(ds, list):
        raise HTTPException(400, "Người liên quan không hợp lệ.")
    ids = list(dict.fromkeys(_dang_lam(s, nd.cong_ty_id, x) for x in ds))
    if len(ids) > TOI_DA_LIEN_QUAN:
        raise HTTPException(400, f"Tối đa {TOI_DA_LIEN_QUAN} người liên quan.")
    return ids


def _ds_khach(s: Session, nd: NguoiDangDung, ds, cu: list[int] | None = None) -> list[int]:
    """Khách liên quan: khách MỚI gắn thêm phải là khách người này được xem; khách đã gắn từ trước được giữ nguyên."""
    if not isinstance(ds, list):
        raise HTTPException(400, "Khách hàng liên quan không hợp lệ.")
    try:
        ids = list(dict.fromkeys(int(x) for x in ds))
    except (TypeError, ValueError):
        raise HTTPException(400, "Khách hàng liên quan không hợp lệ.")
    if len(ids) > TOI_DA_KHACH:
        raise HTTPException(400, f"Tối đa {TOI_DA_KHACH} khách hàng liên quan.")
    moi = [i for i in ids if i not in (cu or [])]
    if moi:
        thay = set(s.scalars(select(KhachHang.id).where(KhachHang.id.in_(moi), *K.dieu_kien_xem(s, nd))))
        if len(thay) != len(moi):
            raise HTTPException(400, "Có khách hàng liên quan không tồn tại hoặc bạn không được xem.")
    return ids


def _ma_moi(s: Session, ct: int) -> str:
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_cv=func.coalesce(CongTy.so_dem_cv, 0) + 1))
    c = s.get(CongTy, ct)
    s.refresh(c)
    return f"CV/{datetime.now(GIO_VN).year}/{c.so_dem_cv:06d}"


def ma_lien_tiep(s: Session, ct: int, n: int) -> list[str]:
    """Giữ chỗ n mã liên tiếp 1 lần (tạo hàng loạt — lịch đi tuyến 2G)."""
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_cv=func.coalesce(CongTy.so_dem_cv, 0) + n))
    c = s.get(CongTy, ct)
    s.refresh(c)
    nam = datetime.now(GIO_VN).year
    return [f"CV/{nam}/{i:06d}" for i in range(c.so_dem_cv - n + 1, c.so_dem_cv + 1)]


def lien_quan_cua(s: Session, cv_id: int) -> list[int]:
    return list(s.scalars(select(CongViecNguoi.nguoi_dung_id).where(CongViecNguoi.cong_viec_id == cv_id).order_by(CongViecNguoi.id)))


def khach_cua(s: Session, cv_id: int) -> list[int]:
    return list(s.scalars(select(CongViecKhach.khach_id).where(CongViecKhach.cong_viec_id == cv_id).order_by(CongViecKhach.id)))


def _dat_ds(s: Session, bang, cot, cv_id: int, ids: list[int]):
    cu = set(s.scalars(select(cot).where(bang.cong_viec_id == cv_id)))
    for i in cu - set(ids):
        s.execute(bang.__table__.delete().where(bang.cong_viec_id == cv_id, cot == i))
    for i in ids:
        if i not in cu:
            s.add(bang(cong_viec_id=cv_id, **{cot.key: i}))


def _tom_tat(s: Session, cv: CongViec) -> dict:
    return {**{f: (_iso(getattr(cv, f)) if f in ("bat_dau", "ket_thuc", "du_kien_xong") else getattr(cv, f)) for f in TRUONG},
            "trang_thai": cv.trang_thai, "lien_quan": lien_quan_cua(s, cv.id), "khach": khach_cua(s, cv.id)}


def _ghi_khach(s: Session, nd: NguoiDangDung, cv: CongViec, khach_ids: list[int], viec: str):
    """Ghi 1 dòng hệ thống vào trao đổi của khách liên quan (khách thấy lịch sử công việc của mình)."""
    for kid in khach_ids:
        s.add(TraoDoi(cong_ty_id=cv.cong_ty_id, khach_id=kid, nguoi_dung_id=nd.nguoi.id, loai="he_thong",
                      noi_dung=f"{viec} công việc {cv.ma}: {cv.ten}"))


# ---------------------------------------------------------------- tạo / sửa / xoá
def tao(s: Session, nd: NguoiDangDung, d: dict) -> CongViec:
    nd.can("cong_viec", Q.TH, "Nhóm quyền của bạn không được thêm công việc.")
    o = _chuan(s, nd, d, None)
    lq = _ds_lien_quan(s, nd, d.get("lien_quan") or [])
    kh = _ds_khach(s, nd, d.get("khach") or [])
    cv = CongViec(cong_ty_id=nd.cong_ty_id, ma=_ma_moi(s, nd.cong_ty_id), nguoi_giao_id=nd.nguoi.id, trang_thai="moi", **o)
    s.add(cv)
    s.flush()
    _dat_ds(s, CongViecNguoi, CongViecNguoi.nguoi_dung_id, cv.id, [i for i in lq if i != cv.nguoi_lam_id])
    _dat_ds(s, CongViecKhach, CongViecKhach.khach_id, cv.id, kh)
    s.flush()
    _ghi_khach(s, nd, cv, kh, "Tạo")
    K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "tao", sau=_tom_tat(s, cv))
    return cv


def sua(s: Session, nd: NguoiDangDung, cv: CongViec, d: dict) -> CongViec:
    if not sua_duoc(s, nd, cv):
        raise HTTPException(403, "Bạn không có quyền sửa công việc này.")
    truoc = _tom_tat(s, cv)
    o = _chuan(s, nd, d, cv)
    if "nguoi_lam_id" in o and o["nguoi_lam_id"] != cv.nguoi_lam_id and cv.nguoi_giao_id != nd.nguoi.id \
            and not nd.co("cong_viec", Q.A) and not nd.co("cong_viec_phong_ban", Q.S):
        raise HTTPException(403, "Chỉ người giao việc (hoặc quản lý) đổi được người thực hiện.")
    for f, v in o.items():
        setattr(cv, f, v)
    if "lien_quan" in d:
        _dat_ds(s, CongViecNguoi, CongViecNguoi.nguoi_dung_id, cv.id,
                [i for i in _ds_lien_quan(s, nd, d.get("lien_quan") or []) if i != cv.nguoi_lam_id])
    if "khach" in d:
        cu = khach_cua(s, cv.id)
        moi = _ds_khach(s, nd, d.get("khach") or [], cu)
        _dat_ds(s, CongViecKhach, CongViecKhach.khach_id, cv.id, moi)
        _ghi_khach(s, nd, cv, [i for i in moi if i not in cu], "Gắn vào")
    cv.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(s, cv)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    if doi:
        K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "sua", truoc={f: truoc[f] for f in doi}, sau=doi)
    return cv


def xoa(s: Session, nd: NguoiDangDung, cv: CongViec):
    if not xoa_duoc(s, nd, cv):
        raise HTTPException(403, "Bạn không có quyền xoá công việc này.")
    cv.xoa_luc = bay_gio()
    K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "xoa", truoc=_tom_tat(s, cv))


# ---------------------------------------------------------------- xem
def cham_tien_do(cv: CongViec, luc: datetime | None = None) -> bool:
    return cv.trang_thai not in ("xong", "huy") and _utc(cv.ket_thuc) < (luc or bay_gio())


def cv_dict(s: Session, nd: NguoiDangDung, cv: CongViec, day_du: bool = False) -> dict:
    d = {"id": cv.id, "ma": cv.ma, "ten": cv.ten, "bat_dau": _iso(cv.bat_dau), "ket_thuc": _iso(cv.ket_thuc),
         "du_kien_xong": _iso(cv.du_kien_xong), "muc_do": cv.muc_do, "loai_id": cv.loai_id, "mau": cv.mau or "",
         "khoi_luong": cv.khoi_luong, "trang_thai": cv.trang_thai, "nguoi_lam_id": cv.nguoi_lam_id, "nguoi_giao_id": cv.nguoi_giao_id,
         "sao": cv.sao, "tao_luc": _iso(cv.tao_luc), "xong_luc": _iso(cv.xong_luc), "cham": cham_tien_do(cv), "cha_id": cv.cha_id,
         "du_an_id": cv.du_an_id, "quan_trong": bool(cv.quan_trong), "quy_trinh_id": cv.quy_trinh_id, "lich_tuyen_id": cv.lich_tuyen_id, "luat_nhac_id": cv.luat_nhac_id}
    if day_du:
        d["noi_dung"] = cv.noi_dung
        d["lien_quan"] = lien_quan_cua(s, cv.id)
        ids = khach_cua(s, cv.id)
        xem = set(s.scalars(select(KhachHang.id).where(KhachHang.id.in_(ids), *K.dieu_kien_xem(s, nd)))) if ids and nd.co("khach_hang") else set()
        d["khach"] = [{"id": k.id if k.id in xem else None, "ma_kh": k.ma_kh, "ten": k.ten if k.id in xem else None,
                       "sdt": k.sdt if k.id in xem else None, "khach_id": k.id}
                      for k in s.scalars(select(KhachHang).where(KhachHang.id.in_(ids)))] if ids else []
        d["sua_duoc"], d["xoa_duoc"] = sua_duoc(s, nd, cv), xoa_duoc(s, nd, cv)
    return d


def so_viec_cua_khach(s: Session, nd: NguoiDangDung, khach_id: int) -> int:
    if not nd.co("cong_viec"):
        return 0
    return s.scalar(select(func.count()).select_from(CongViec).where(
        *dieu_kien_xem(s, nd), exists().where(CongViecKhach.cong_viec_id == CongViec.id, CongViecKhach.khach_id == khach_id)))

