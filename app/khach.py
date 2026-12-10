"""Nghiệp vụ khách hàng (đợt 1). API trong main.py chỉ gọi các hàm ở đây.

Luật (THIET_KE_CRM_V0.md):
- 1 SĐT = 1 khách trong 1 công ty (chống trùng); khách chưa có SĐT -> Hộp chờ (chỉ có mã kênh).
- Mỗi khách chính luôn có đúng 1 người phụ trách.
- Xoá = cho vào thùng rác; mọi thay đổi ghi nhật ký (trước / sau).
"""
import re
from datetime import date, datetime, timezone

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select, update
from sqlalchemy.orm import Session

from . import quyen as Q
from . import sdt as sdt_lib
from .bao_mat import NguoiDangDung
from .models import (CHINH, HOP_CHO, KENH, LOAI_KHACH, CongTy, GiaiDoan, KhachHang, KhachNguon, MaKenh, MoHinhKhach,
                     NguoiDung, NguoiLienHe, NguoiLienQuan, NguonKhach, NhatKy, NhomKhach, ThanhVien, TraoDoi, TruongRieng,
                     bay_gio)

TRUONG_SUA_DUOC = ("ten", "sdt", "sdt_phu", "email", "dia_chi", "tinh", "loai_khach", "nhom_id", "nguon_id", "ghi_chu",
                   # 05/12/2026 Lượt 1
                   "gioi_tinh", "ngay_sinh", "ma_so_thue", "quoc_gia", "quan_huyen", "phuong_xa", "mo_hinh_id",
                   "gioi_thieu_khach_id", "gioi_thieu_nguoi_id")
GIOI_TINH = ("", "nam", "nu", "khac")
# Trường hệ thống Quản trị đổi được tên hiển thị / bắt buộc / ẩn (Cài đặt -> Định nghĩa dữ liệu). (mã, tên mặc định, đổi bắt buộc được)
TRUONG_HE_THONG = [
    ("ten", "Tên KH/DN", False), ("sdt", "Số ĐT", False), ("sdt_phu", "Số ĐT khác", True), ("dia_chi", "Địa chỉ", True),
    ("tinh", "Tỉnh/TP", True), ("quoc_gia", "Quốc gia", True), ("gioi_tinh", "Giới tính", True),
    ("ngay_sinh", "Sinh nhật / Ngày thành lập", True), ("ma_so_thue", "Mã số thuế", True), ("email", "Email", True),
    ("phuong_xa", "Phường/Xã", True), ("quan_huyen", "Quận/Huyện", True), ("nguon_ids", "Nguồn", True),
    ("nhom_id", "Nhóm khách hàng", True), ("mo_hinh_id", "Mô hình hoạt động", True), ("ghi_chu", "Ghi chú", True),
    ("giai_doan_id", "Mối quan hệ", False), ("phu_trach_id", "Sales owner", False), ("gioi_thieu", "Người giới thiệu", True),
]
MA_HE_THONG = {m for m, _, _ in TRUONG_HE_THONG}


class TrungKhach(HTTPException):
    def __init__(self, khach: KhachHang, xem_duoc: bool, ly_do: str = "Số điện thoại này đã có khách."):
        chi_tiet = {"loi": ly_do, "khach_id": khach.id if xem_duoc else None,
                    "ma_kh": khach.ma_kh, "ten": khach.ten if xem_duoc else None}
        super().__init__(409, chi_tiet)


# ---------------------------------------------------------------- nhật ký
def ghi_nhat_ky(s: Session, nd: NguoiDangDung | None, doi_tuong: str, doi_tuong_id: int | None, hanh_dong: str,
                truoc: dict | None = None, sau: dict | None = None, cong_ty_id: int | None = None):
    s.add(NhatKy(cong_ty_id=cong_ty_id if cong_ty_id is not None else (nd.cong_ty_id if nd else None),
                 nguoi_dung_id=nd.nguoi.id if nd else None, doi_tuong=doi_tuong, doi_tuong_id=doi_tuong_id,
                 hanh_dong=hanh_dong, truoc=_json(truoc or {}), sau=_json(sau or {})))
    # 08/12/2026 Lượt 5F: sinh thông báo chuông từ nhật ký (lỗi chỉ ghi log, không làm hỏng việc chính)
    from . import thong_bao
    thong_bao.an_toan(thong_bao.tu_nhat_ky, s, cong_ty_id if cong_ty_id is not None else (nd.cong_ty_id if nd else None),
                      nd.nguoi.id if nd else None, doi_tuong, doi_tuong_id, hanh_dong, truoc or {}, sau or {})


def _json(d: dict) -> dict:
    return {k: (v.isoformat() if isinstance(v, (datetime, date)) else v) for k, v in d.items()}


def _he_thong(s: Session, khach: KhachHang, nd: NguoiDangDung | None, noi_dung: str):
    s.add(TraoDoi(cong_ty_id=khach.cong_ty_id, khach_id=khach.id, nguoi_dung_id=nd.nguoi.id if nd else None,
                  loai="he_thong", noi_dung=noi_dung))


# ---------------------------------------------------------------- quyền xem
# 05/12/2026 Lượt 0: theo nhóm quyền kiểu Getfly (app/quyen.py) — 3 mức: của mình -> phòng ban trực thuộc -> tất cả.
def _nguoi_phong(s: Session, nd: NguoiDangDung) -> list[int]:
    return Q.nguoi_phong_truc_thuoc(s, nd.thanh_vien) if nd.thanh_vien else [nd.nguoi.id]


def dieu_kien_xem(s: Session, nd: NguoiDangDung):
    """Điều kiện SQL: khách nào người này được thấy."""
    nd.can("khach_hang", Q.T, "Nhóm quyền của bạn chưa được vào Khách hàng.")
    co_ban = [KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.xoa_luc.is_(None)]
    if nd.xem_tat_ca_khach():
        return co_ban
    la_lien_quan = exists().where(NguoiLienQuan.khach_id == KhachHang.id, NguoiLienQuan.nguoi_dung_id == nd.nguoi.id)
    nguoi_phu_trach = _nguoi_phong(s, nd) if nd.co("khach_phong_ban", Q.T) else [nd.nguoi.id]
    return co_ban + [or_(KhachHang.trang_thai == HOP_CHO, KhachHang.phu_trach_id.in_(nguoi_phu_trach), la_lien_quan)]


def lay_khach(s: Session, nd: NguoiDangDung, khach_id: int, ca_thung_rac: bool = False) -> KhachHang:
    if ca_thung_rac:
        nd.can("xoa_han_khach", Q.T, "Chỉ nhóm có quyền 'Xóa hẳn khách hàng' được vào thùng rác.")
        k = s.get(KhachHang, khach_id)
        if not k or k.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(404, "Không tìm thấy khách.")
        return k
    k = s.scalar(select(KhachHang).where(KhachHang.id == khach_id, *dieu_kien_xem(s, nd)))
    if not k:
        raise HTTPException(404, "Không tìm thấy khách (hoặc bạn không có quyền xem).")
    return k


def _trong_pham_vi(s: Session, nd: NguoiDangDung, k: KhachHang, cot: str) -> bool:
    """Khách này có thuộc phạm vi người này được làm 'cot' (sửa / xoá) không."""
    if not nd.co("khach_hang", cot):
        return False
    if nd.xem_tat_ca_khach() or k.trang_thai == HOP_CHO or k.phu_trach_id == nd.nguoi.id:
        return True
    return nd.co("khach_phong_ban", cot) and k.phu_trach_id in _nguoi_phong(s, nd)


def _sua_duoc(s: Session, nd: NguoiDangDung, k: KhachHang) -> bool:
    return _trong_pham_vi(s, nd, k, Q.S)


def can_sua(s: Session, nd: NguoiDangDung, k: KhachHang):
    if not _sua_duoc(s, nd, k):
        raise HTTPException(403, "Bạn không có quyền sửa khách này (chỉ người phụ trách hoặc người quản lý phòng ban).")


def _co_the_giao_cho(s: Session, nd: NguoiDangDung, nguoi_id: int) -> bool:
    """Được giao khách cho người này không: xem tất cả -> ai cũng được; không thì chỉ người trong phòng mình + phòng con."""
    return nd.xem_tat_ca_khach() or nguoi_id in _nguoi_phong(s, nd)


# ---------------------------------------------------------------- kiểm dữ liệu
def _thuoc_cong_ty(s: Session, bang, id_: int | None, cong_ty_id: int, ten: str):
    if id_ is None:
        return
    o = s.get(bang, id_)
    if not o or o.cong_ty_id != cong_ty_id:
        raise HTTPException(400, f"{ten} không hợp lệ.")


def _nguoi_trong_cong_ty(s: Session, nguoi_id: int, cong_ty_id: int):
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == cong_ty_id,
                                          ThanhVien.dang_dung.is_(True)))
    if not tv:
        raise HTTPException(400, "Người phụ trách không thuộc công ty này hoặc đã nghỉ.")


def kiem_truong_rieng(s: Session, cong_ty_id: int, gia_tri: dict, bat_buoc: bool) -> dict:
    truong = {t.ma: t for t in s.scalars(select(TruongRieng).where(TruongRieng.cong_ty_id == cong_ty_id,
                                                                   TruongRieng.an.is_(False)))}
    if gia_tri and not isinstance(gia_tri, dict):  # KT-08: số / danh sách làm lỗi 500
        raise HTTPException(400, "Trường riêng không hợp lệ.")
    ra = {}
    for ma, v in (gia_tri or {}).items():
        t = truong.get(ma)
        if not t:
            continue  # trường đã xoá / không có -> bỏ qua, không báo lỗi
        if v in (None, "", []):
            continue
        if t.kieu == "nhan":
            continue  # Nhãn: chỉ hiện chữ, không lưu giá trị
        if t.kieu == "hop_tich":
            ra[ma] = v in (True, 1, "1", "true", "co")
            continue
        if t.kieu == "lien_ket":
            v = str(v).strip()
            if not re.fullmatch(r"https?://\S+", v):
                raise HTTPException(400, f"'{t.ten}' phải là đường link bắt đầu bằng http:// hoặc https://")
            ra[ma] = v[:500]
            continue
        if t.kieu == "ngay_gio":
            try:
                v = datetime.fromisoformat(str(v)).isoformat(timespec="minutes")
            except ValueError:
                raise HTTPException(400, f"'{t.ten}' phải là ngày giờ.")
            ra[ma] = v
            continue
        if t.kieu == "so":
            try:
                v = float(v)
            except (TypeError, ValueError):
                raise HTTPException(400, f"'{t.ten}' phải là số.")
        elif t.kieu == "ngay":
            try:
                v = date.fromisoformat(str(v)).isoformat()
            except ValueError:
                raise HTTPException(400, f"'{t.ten}' phải là ngày (năm-tháng-ngày).")
        elif t.kieu == "chon_1":
            if v not in t.lua_chon:
                raise HTTPException(400, f"'{t.ten}': '{v}' không có trong danh sách chọn.")
        elif t.kieu == "chon_nhieu":
            v = [x for x in (v if isinstance(v, list) else [v])]
            if any(x not in t.lua_chon for x in v):
                raise HTTPException(400, f"'{t.ten}': có lựa chọn không có trong danh sách.")
        else:
            v = str(v).strip()
        ra[ma] = v
    if bat_buoc:
        thieu = [t.ten for t in truong.values() if t.bat_buoc and t.kieu not in ("nhan", "hop_tich") and ra.get(t.ma) in (None, "", [])]
        if thieu:
            raise HTTPException(400, "Chưa nhập trường bắt buộc: " + ", ".join(thieu))
    return ra


def _chuan_sdt(v) -> str | None:
    try:
        return sdt_lib.chuan_hoa(v)
    except ValueError as e:
        raise HTTPException(400, str(e))


def tim_theo_sdt(s: Session, cong_ty_id: int, sdt: str, tru_id: int | None = None) -> KhachHang | None:
    q = select(KhachHang).where(KhachHang.cong_ty_id == cong_ty_id, KhachHang.sdt == sdt, KhachHang.xoa_luc.is_(None))
    if tru_id:
        q = q.where(KhachHang.id != tru_id)
    return s.scalar(q)


def _ma_kh_moi(s: Session, cong_ty_id: int) -> str:
    # Tăng bộ đếm ngay trong CSDL (an toàn khi 2 người tạo khách cùng lúc).
    s.execute(update(CongTy).where(CongTy.id == cong_ty_id).values(so_dem_kh=CongTy.so_dem_kh + 1))
    ct = s.get(CongTy, cong_ty_id)
    s.refresh(ct)
    ngan = ct.ngan_ma_kh if ct.ngan_ma_kh is not None else "/"  # 05/12/2026: mặc định như Getfly KH/2026/000001
    return f"{ct.tien_to_ma_kh}{ngan}{datetime.now().year}{ngan}{ct.so_dem_kh:06d}"


def giai_doan_mac_dinh(s: Session, cong_ty_id: int) -> int | None:
    g = s.scalar(select(GiaiDoan).where(GiaiDoan.cong_ty_id == cong_ty_id, GiaiDoan.mac_dinh.is_(True)))
    return g.id if g else None


# ---------------------------------------------------------------- 05/12/2026 Lượt 1: ô mới, nguồn, người liên hệ, chống trùng
def cau_hinh_truong(s: Session, cong_ty_id: int) -> dict:
    """{mã: {"ten", "bat_buoc", "an", "doi_bat_buoc"}} — mặc định + phần Quản trị đã sửa."""
    ch = (s.get(CongTy, cong_ty_id).cau_hinh_truong or {})
    ra = {}
    for ma, ten, doi in TRUONG_HE_THONG:
        c = ch.get(ma) or {}
        ra[ma] = {"ten": c.get("ten") or ten, "bat_buoc": bool(c.get("bat_buoc")) if doi else ma != "phu_trach_id" and ma != "sdt",
                  "an": bool(c.get("an")) if doi else False, "doi_bat_buoc": doi}
    ra["ten"]["bat_buoc"] = True
    return ra


def _rong(v) -> bool:
    return v in (None, "", [], {})


def _kiem_o_moi(s: Session, ct: int, d: dict, khach_id: int | None = None):
    """Kiểm + chuẩn hoá các ô mới (sửa thẳng vào d)."""
    for f, dai in (("ma_so_thue", 20), ("quoc_gia", 80), ("quan_huyen", 100), ("phuong_xa", 100), ("email", 200)):
        if f in d:
            d[f] = str(d[f] or "").strip()[:dai]
    if "gioi_tinh" in d:
        d["gioi_tinh"] = d["gioi_tinh"] or ""
        if d["gioi_tinh"] not in GIOI_TINH:
            raise HTTPException(400, "Giới tính không hợp lệ.")
    if d.get("ngay_sinh"):
        try:
            d["ngay_sinh"] = date.fromisoformat(str(d["ngay_sinh"])[:10]).isoformat()
        except ValueError:
            raise HTTPException(400, "Sinh nhật / Ngày thành lập phải là ngày (năm-tháng-ngày).")
    elif "ngay_sinh" in d:
        d["ngay_sinh"] = ""
    if d.get("ma_so_thue") and not re.fullmatch(r"[0-9]{10}(-[0-9]{3})?|[0-9]{12}", d["ma_so_thue"]):
        raise HTTPException(400, "Mã số thuế gồm 10 số (chi nhánh: 10 số-3 số) hoặc 12 số.")
    if d.get("email") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d["email"]):
        raise HTTPException(400, "Email không hợp lệ.")
    _thuoc_cong_ty(s, MoHinhKhach, d.get("mo_hinh_id"), ct, "Mô hình hoạt động")
    if d.get("gioi_thieu_khach_id"):
        g = s.get(KhachHang, d["gioi_thieu_khach_id"])
        if not g or g.cong_ty_id != ct or g.xoa_luc is not None or g.id == khach_id:
            raise HTTPException(400, "Người giới thiệu (khách hàng) không hợp lệ.")
        d["gioi_thieu_nguoi_id"] = None
    if d.get("gioi_thieu_nguoi_id"):
        if not s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == d["gioi_thieu_nguoi_id"], ThanhVien.cong_ty_id == ct)):
            raise HTTPException(400, "Người giới thiệu (người dùng) không hợp lệ.")
        d["gioi_thieu_khach_id"] = None


def _ds_nguon(s: Session, ct: int, du_lieu: dict) -> list[int] | None:
    """Danh sách nguồn gửi lên (nguon_ids, hoặc nguon_id kiểu cũ). None = không gửi."""
    if "nguon_ids" in du_lieu:
        goc = du_lieu.get("nguon_ids") or []
        if not isinstance(goc, list) or any(isinstance(x, bool) or not isinstance(x, (int, str)) or not str(x).strip().lstrip("-").isdigit()
                                            for x in goc if x):  # KT-08: sai kiểu -> 400 thay vì lỗi 500
            raise HTTPException(400, "Nguồn khách không hợp lệ.")
        ids = [int(x) for x in goc if x]
    elif "nguon_id" in du_lieu:
        ids = [int(du_lieu["nguon_id"])] if du_lieu.get("nguon_id") else []
    else:
        return None
    ids = list(dict.fromkeys(ids))
    for i in ids:
        _thuoc_cong_ty(s, NguonKhach, i, ct, "Nguồn khách")
    return ids


def nguon_cua(s: Session, khach_id: int) -> list[int]:
    return list(s.scalars(select(KhachNguon.nguon_id).where(KhachNguon.khach_id == khach_id).order_by(KhachNguon.id)))


def _dat_nguon(s: Session, k: KhachHang, ids: list[int]):
    """Ghi danh sách nguồn; NGUỒN ĐẦU TIÊN (k.nguon_id) không bị ghi đè — sửa lỗi phần mềm cũ."""
    cu = nguon_cua(s, k.id)
    if k.nguon_id and k.nguon_id not in ids:
        ids = [k.nguon_id] + ids  # nguồn đầu tiên luôn giữ trong danh sách
    for i in cu:
        if i not in ids:
            s.execute(KhachNguon.__table__.delete().where(KhachNguon.khach_id == k.id, KhachNguon.nguon_id == i))
    for i in ids:
        if i not in cu:
            s.add(KhachNguon(khach_id=k.id, nguon_id=i))
    if not k.nguon_id and ids:
        k.nguon_id = ids[0]


def _chuan_lien_he(s: Session, ds) -> list[dict]:
    ra = []
    if ds and not isinstance(ds, list):  # KT-08
        raise HTTPException(400, "Danh sách người liên hệ không hợp lệ.")
    for i, x in enumerate(ds or []):
        if not isinstance(x, dict):
            raise HTTPException(400, "Người liên hệ không hợp lệ.")
        o = {f: str(x.get(f) or "").strip()[:dai] for f, dai in
             (("danh_xung", 20), ("ten", 200), ("chuc_vu", 120), ("email", 200), ("ghi_chu", 2000))}
        o["sdt"] = _chuan_sdt(x.get("sdt"))
        o["gioi_tinh"] = x.get("gioi_tinh") or ""
        if o["gioi_tinh"] not in GIOI_TINH:
            raise HTTPException(400, "Giới tính người liên hệ không hợp lệ.")
        o["ngay_sinh"] = ""
        if x.get("ngay_sinh"):
            try:
                o["ngay_sinh"] = date.fromisoformat(str(x["ngay_sinh"])[:10]).isoformat()
            except ValueError:
                raise HTTPException(400, "Sinh nhật người liên hệ phải là ngày.")
        if o["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", o["email"]):
            raise HTTPException(400, f"Email người liên hệ '{o['ten'] or o['email']}' không hợp lệ.")
        o["nhan_email"], o["chinh"], o["thu_tu"] = bool(x.get("nhan_email")), bool(x.get("chinh")), i
        if not (o["ten"] or o["sdt"] or o["email"]):
            continue  # dòng trống -> bỏ
        ra.append(o)
    if sum(o["chinh"] for o in ra) > 1:
        raise HTTPException(400, "Chỉ 1 người liên hệ chính.")
    if ra and not any(o["chinh"] for o in ra):
        ra[0]["chinh"] = True
    return ra


def tim_trung(s: Session, ct: int, sdt: str | None = None, email: str = "", mst: str = "", sdt_lh: list | None = None,
              tru_id: int | None = None) -> tuple[KhachHang, str] | None:
    """Khách khác (đang dùng) trùng SĐT khách / SĐT người liên hệ / email / mã số thuế."""
    song = [KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None)] + ([KhachHang.id != tru_id] if tru_id else [])
    so = [x for x in [sdt] + list(sdt_lh or []) if x]
    for x in so:
        k = s.scalar(select(KhachHang).where(*song, KhachHang.sdt == x))
        if k:
            return k, f"Số {x} đã là số của khách khác."
        k = s.scalar(select(KhachHang).join(NguoiLienHe, NguoiLienHe.khach_id == KhachHang.id).where(*song, NguoiLienHe.sdt == x))
        if k:
            return k, f"Số {x} đã là số người liên hệ của khách khác."
    if email:
        k = s.scalar(select(KhachHang).where(*song, func.lower(KhachHang.email) == email.lower()))
        if k:
            return k, "Email này đã có khách."
    if mst:
        k = s.scalar(select(KhachHang).where(*song, KhachHang.ma_so_thue == mst))
        if k:
            return k, "Mã số thuế này đã có khách."
    return None


def _ghi_lien_he(s: Session, k: KhachHang, ds: list[dict]):
    s.execute(NguoiLienHe.__table__.delete().where(NguoiLienHe.khach_id == k.id))
    for o in ds:
        s.add(NguoiLienHe(cong_ty_id=k.cong_ty_id, khach_id=k.id, **o))


def lien_he_cua(s: Session, khach_id: int) -> list[dict]:
    return [{f: getattr(x, f) for f in ("id", "danh_xung", "ten", "chuc_vu", "sdt", "email", "ngay_sinh", "gioi_tinh", "ghi_chu",
                                         "nhan_email", "chinh")}
            for x in s.scalars(select(NguoiLienHe).where(NguoiLienHe.khach_id == khach_id).order_by(NguoiLienHe.thu_tu, NguoiLienHe.id))]


def _kiem_bat_buoc_he_thong(s: Session, k: KhachHang):
    ch = cau_hinh_truong(s, k.cong_ty_id)
    thieu = []
    for ma, c in ch.items():
        if not c["bat_buoc"] or c["an"] or ma in ("ten", "sdt", "giai_doan_id", "phu_trach_id"):
            continue
        if ma == "nguon_ids":
            v = nguon_cua(s, k.id)
        elif ma == "gioi_thieu":
            v = k.gioi_thieu_khach_id or k.gioi_thieu_nguoi_id
        else:
            v = getattr(k, ma, None)
        if _rong(v):
            thieu.append(c["ten"])
    if thieu:
        raise HTTPException(400, "Chưa nhập trường bắt buộc: " + ", ".join(thieu))


# ---------------------------------------------------------------- tạo / sửa
def kiem_kieu_do_dai(d: dict):
    """10/12/2026 (kiểm thử KT-08, KT-09): ô chữ phải là chữ và không dài quá cột trong CSDL (tên 250, địa chỉ 400, email 200...).
    Trước đây tên 200.000 ký tự / ghi chú 3 MB được nhận (SQLite không giới hạn; PostgreSQL thì báo lỗi 500), tên = -1 làm lỗi 500."""
    for f in TRUONG_SUA_DUOC + ("sdt_phu", "phu_trach_id", "giai_doan_id"):
        v = d.get(f)
        if v is None or f in ("sdt", "gioi_thieu_khach_id"):
            continue
        if f.endswith("_id"):  # mã số: số nguyên (hoặc chữ số), không phải danh sách / từ điển / đúng-sai
            if isinstance(v, (list, dict, bool)):
                raise HTTPException(400, f"Ô \"{f}\" không hợp lệ.")
            continue
        if not isinstance(v, str):
            raise HTTPException(400, f"Ô \"{f}\" phải là chữ.")
        col = KhachHang.__table__.columns.get(f)
        toi_da = getattr(col.type, "length", None) if col is not None else None
        if f == "ghi_chu":
            toi_da = 20000
        if toi_da and len(v.strip()) > toi_da:
            raise HTTPException(400, f"Ô \"{f}\" tối đa {toi_da} ký tự (đang {len(v.strip())}).")


def tao_khach(s: Session, nd: NguoiDangDung, du_lieu: dict, nhan: str = "") -> KhachHang:
    """nhan: ghi thêm vào dòng trao đổi "Tạo mới khách hàng" (vd " — nhập từ Excel", 06/12/2026 Lượt 1F)."""
    ct = nd.cong_ty_id
    nd.can("khach_hang", Q.TH, "Nhóm quyền của bạn không được thêm khách.")
    kiem_kieu_do_dai(du_lieu)
    ten = (du_lieu.get("ten") or "").strip()
    if not ten:
        raise HTTPException(400, "Chưa nhập tên khách.")
    so = _chuan_sdt(du_lieu.get("sdt"))
    kenh = du_lieu.get("kenh") or []
    if not so and not kenh:
        raise HTTPException(400, "Cần số điện thoại, hoặc mã kênh (Facebook / Zalo / TikTok...) để cho vào Hộp chờ.")
    if du_lieu.get("loai_khach", "ca_nhan") not in LOAI_KHACH:
        raise HTTPException(400, "Loại khách không hợp lệ.")
    _thuoc_cong_ty(s, NhomKhach, du_lieu.get("nhom_id"), ct, "Nhóm khách")
    o_moi = {f: du_lieu.get(f) for f in TRUONG_SUA_DUOC[10:] if f in du_lieu}
    o_moi["email"] = du_lieu.get("email") or ""
    _kiem_o_moi(s, ct, o_moi)
    nguon = _ds_nguon(s, ct, du_lieu) or []
    lien_he = _chuan_lien_he(s, du_lieu.get("lien_he"))
    if len({x["sdt"] for x in lien_he if x["sdt"]} | ({so} if so else set())) < len([x for x in lien_he if x["sdt"]]) + (1 if so else 0):
        raise HTTPException(400, "Có số điện thoại bị lặp trong khách / người liên hệ.")
    trung = tim_trung(s, ct, so, o_moi["email"], o_moi.get("ma_so_thue", ""), [x["sdt"] for x in lien_he])
    if trung:
        raise TrungKhach(trung[0], _co_the_xem(s, nd, trung[0]), trung[1])

    trang_thai = CHINH if so else HOP_CHO
    phu_trach = None
    if trang_thai == CHINH:
        phu_trach = du_lieu.get("phu_trach_id") or nd.nguoi.id
        if phu_trach != nd.nguoi.id and not (nd.co("chuyen_phu_trach") and _co_the_giao_cho(s, nd, phu_trach)):
            raise HTTPException(403, "Bạn chỉ tạo khách cho chính mình phụ trách.")
        _nguoi_trong_cong_ty(s, phu_trach, ct)

    k = KhachHang(cong_ty_id=ct, ma_kh=_ma_kh_moi(s, ct), trang_thai=trang_thai, ten=ten, sdt=so,
                  sdt_phu=(du_lieu.get("sdt_phu") or "").strip(), email=o_moi.pop("email"),
                  dia_chi=(du_lieu.get("dia_chi") or "").strip(), tinh=(du_lieu.get("tinh") or "").strip(),
                  loai_khach=du_lieu.get("loai_khach", "ca_nhan"), nhom_id=du_lieu.get("nhom_id"),
                  nguon_id=nguon[0] if nguon else None, giai_doan_id=giai_doan_mac_dinh(s, ct), **o_moi,
                  phu_trach_id=phu_trach, tao_boi_id=nd.nguoi.id, ghi_chu=(du_lieu.get("ghi_chu") or "").strip(),
                  truong_rieng=kiem_truong_rieng(s, ct, du_lieu.get("truong_rieng") or {}, trang_thai == CHINH))
    s.add(k)
    s.flush()
    _dat_nguon(s, k, nguon)
    _ghi_lien_he(s, k, lien_he)
    s.flush()
    if trang_thai == CHINH:
        _kiem_bat_buoc_he_thong(s, k)
    for kv in kenh:
        them_ma_kenh(s, nd, k, kv.get("kenh"), kv.get("ma"), kv.get("ten_hien_thi", ""), ghi=False)
    _he_thong(s, k, nd, "Tạo mới khách hàng" + (" (Hộp chờ — chưa có SĐT)" if trang_thai == HOP_CHO else "") + nhan)
    ghi_nhat_ky(s, nd, "khach", k.id, "tao", sau=khach_tom_tat(k))
    return k


def _co_the_xem(s: Session, nd: NguoiDangDung, k: KhachHang) -> bool:
    return s.scalar(select(KhachHang.id).where(KhachHang.id == k.id, *dieu_kien_xem(s, nd))) is not None


def khach_tom_tat(k: KhachHang) -> dict:
    return {f: getattr(k, f) for f in TRUONG_SUA_DUOC + ("trang_thai", "giai_doan_id", "phu_trach_id", "truong_rieng")}


def _tom_tat_day_du(s: Session, k: KhachHang) -> dict:
    d = khach_tom_tat(k)
    d["nguon_ids"] = nguon_cua(s, k.id)
    d["lien_he"] = [{f: x[f] for f in ("ten", "sdt", "email", "chuc_vu", "chinh")} for x in lien_he_cua(s, k.id)]
    return d


def sua_khach(s: Session, nd: NguoiDangDung, k: KhachHang, du_lieu: dict) -> KhachHang:
    """Sửa thông tin. Hộp chờ được thêm SĐT -> thành khách chính; SĐT đã có khách -> gộp vào khách đó."""
    can_sua(s, nd, k)
    truoc = _tom_tat_day_du(s, k)
    moi = {f: du_lieu[f] for f in TRUONG_SUA_DUOC if f in du_lieu and f != "nguon_id"}
    kiem_kieu_do_dai(du_lieu)
    _kiem_o_moi(s, k.cong_ty_id, moi, k.id)
    nguon = _ds_nguon(s, k.cong_ty_id, du_lieu)
    lien_he = _chuan_lien_he(s, du_lieu["lien_he"]) if "lien_he" in du_lieu else None
    if "ten" in moi and not str(moi["ten"]).strip():
        raise HTTPException(400, "Tên khách không được để trống.")
    if "sdt" in moi:
        moi["sdt"] = _chuan_sdt(moi["sdt"])
        if not moi["sdt"] and k.trang_thai == CHINH:
            raise HTTPException(400, "Khách chính phải có số điện thoại.")
    if "loai_khach" in moi and moi["loai_khach"] not in LOAI_KHACH:
        raise HTTPException(400, "Loại khách không hợp lệ.")
    _thuoc_cong_ty(s, NhomKhach, moi.get("nhom_id"), k.cong_ty_id, "Nhóm khách")

    if moi.get("sdt") and moi["sdt"] != k.sdt:
        trung = tim_theo_sdt(s, k.cong_ty_id, moi["sdt"], tru_id=k.id)
        if trung:
            if k.trang_thai == HOP_CHO:
                # Khách nhắn tin trước, nay cho số -> số đó đã là khách cũ: gộp hộp chờ vào khách cũ.
                return gop_khach(s, nd, giu=trung, bo=k, kiem_quyen=False)
            raise TrungKhach(trung, _co_the_xem(s, nd, trung))
    sdt_moi = moi.get("sdt", k.sdt)
    sdt_lh = [x["sdt"] for x in lien_he if x["sdt"]] if lien_he is not None else []
    if len(set(sdt_lh) | ({sdt_moi} if sdt_moi else set())) < len(sdt_lh) + (1 if sdt_moi else 0):
        raise HTTPException(400, "Có số điện thoại bị lặp trong khách / người liên hệ.")
    trung = tim_trung(s, k.cong_ty_id, moi.get("sdt") if moi.get("sdt") != k.sdt else None,
                      moi.get("email", "") if moi.get("email", "").lower() != (k.email or "").lower() else "",
                      moi.get("ma_so_thue", "") if moi.get("ma_so_thue") != k.ma_so_thue else "", sdt_lh, tru_id=k.id)
    if trung:
        raise TrungKhach(trung[0], _co_the_xem(s, nd, trung[0]), trung[1])

    for f, v in moi.items():
        setattr(k, f, v.strip() if isinstance(v, str) else v)
    if nguon is not None:
        _dat_nguon(s, k, nguon)
    if lien_he is not None:
        _ghi_lien_he(s, k, lien_he)
    s.flush()
    if "truong_rieng" in du_lieu:
        tr = dict(k.truong_rieng or {})
        tr.update(kiem_truong_rieng(s, k.cong_ty_id, du_lieu["truong_rieng"], False))
        k.truong_rieng = tr
    if k.trang_thai == HOP_CHO and k.sdt:
        k.trang_thai = CHINH
        if not k.phu_trach_id:
            k.phu_trach_id, k.giao_luc = nd.nguoi.id, bay_gio()
        _he_thong(s, k, nd, "Có số điện thoại -> chuyển từ Hộp chờ thành khách chính")
    if k.trang_thai == CHINH:
        kiem_truong_rieng(s, k.cong_ty_id, k.truong_rieng or {}, True)
        _kiem_bat_buoc_he_thong(s, k)
    k.sua_luc = bay_gio()
    sau = _tom_tat_day_du(s, k)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    if doi:
        ghi_nhat_ky(s, nd, "khach", k.id, "sua", truoc={f: truoc[f] for f in doi}, sau=doi)
    return k


def doi_giai_doan(s: Session, nd: NguoiDangDung, k: KhachHang, giai_doan_id: int, ly_do: str = "") -> KhachHang:
    can_sua(s, nd, k)
    g = s.get(GiaiDoan, giai_doan_id)
    if not g or g.cong_ty_id != k.cong_ty_id:
        raise HTTPException(400, "Giai đoạn không hợp lệ.")
    if g.can_ly_do and not (ly_do or "").strip():
        raise HTTPException(400, f"Chuyển sang '{g.ten}' bắt buộc ghi lý do.")
    if g.id == k.giai_doan_id:
        return k
    cu = s.get(GiaiDoan, k.giai_doan_id) if k.giai_doan_id else None
    ghi_nhat_ky(s, nd, "khach", k.id, "doi_giai_doan", {"giai_doan_id": k.giai_doan_id}, {"giai_doan_id": g.id})
    k.giai_doan_id, k.ly_do_giai_doan, k.sua_luc = g.id, (ly_do or "").strip(), bay_gio()
    k.lien_he_cuoi = k.sua_luc  # 05/12/2026 Lượt 1C: đổi mối quan hệ = có chăm sóc
    _he_thong(s, k, nd, f"Đổi mối quan hệ: {cu.ten if cu else '—'} -> {g.ten}" + (f". Lý do: {ly_do.strip()}" if ly_do else ""))
    return k


def doi_phu_trach(s: Session, nd: NguoiDangDung, k: KhachHang, nguoi_id: int) -> KhachHang:
    nhan_hop_cho = k.trang_thai == HOP_CHO and not k.phu_trach_id and nguoi_id == nd.nguoi.id
    if not nhan_hop_cho:
        nd.can("chuyen_phu_trach", Q.T, "Nhóm quyền của bạn không được chuyển người phụ trách.")
        if not _sua_duoc(s, nd, k) or not _co_the_giao_cho(s, nd, nguoi_id):
            raise HTTPException(403, "Chỉ chuyển khách trong phạm vi bạn quản lý (phòng mình + phòng con).")
    _nguoi_trong_cong_ty(s, nguoi_id, k.cong_ty_id)
    if nguoi_id == k.phu_trach_id:
        return k
    cu = s.get(NguoiDung, k.phu_trach_id) if k.phu_trach_id else None
    moi = s.get(NguoiDung, nguoi_id)
    ghi_nhat_ky(s, nd, "khach", k.id, "doi_phu_trach", {"phu_trach_id": k.phu_trach_id}, {"phu_trach_id": nguoi_id})
    k.phu_trach_id, k.sua_luc = nguoi_id, bay_gio()
    k.giao_luc = k.sua_luc  # 06/12/2026 Lượt 1G: mốc luật thu hồi tính lại từ lúc giao
    _he_thong(s, k, nd, f"Đổi người phụ trách: {cu.ho_ten if cu else '—'} -> {moi.ho_ten}")
    return k


def them_lien_quan(s: Session, nd: NguoiDangDung, k: KhachHang, nguoi_id: int, bo: bool = False):
    can_sua(s, nd, k)
    _nguoi_trong_cong_ty(s, nguoi_id, k.cong_ty_id)
    cu = s.scalar(select(NguoiLienQuan).where(NguoiLienQuan.khach_id == k.id, NguoiLienQuan.nguoi_dung_id == nguoi_id))
    if bo and cu:
        s.delete(cu)
        ghi_nhat_ky(s, nd, "khach", k.id, "bo_lien_quan", sau={"nguoi_dung_id": nguoi_id})
    elif not bo and not cu:
        s.add(NguoiLienQuan(khach_id=k.id, nguoi_dung_id=nguoi_id))
        ghi_nhat_ky(s, nd, "khach", k.id, "them_lien_quan", sau={"nguoi_dung_id": nguoi_id})


def them_ma_kenh(s: Session, nd: NguoiDangDung, k: KhachHang, kenh: str, ma: str, ten_hien_thi: str = "",
                 ghi: bool = True):
    if kenh not in KENH:
        raise HTTPException(400, f"Kênh không hợp lệ: {kenh}")
    ma = (ma or "").strip()
    if not ma:
        raise HTTPException(400, "Chưa nhập mã kênh.")
    cu = s.scalar(select(MaKenh).where(MaKenh.cong_ty_id == k.cong_ty_id, MaKenh.kenh == kenh, MaKenh.ma == ma))
    if cu:
        if cu.khach_id == k.id:
            return cu
        raise HTTPException(409, {"loi": "Mã kênh này đã gắn với khách khác.", "khach_id": cu.khach_id})
    mk = MaKenh(cong_ty_id=k.cong_ty_id, khach_id=k.id, kenh=kenh, ma=ma, ten_hien_thi=(ten_hien_thi or "").strip())
    s.add(mk)
    if ghi:
        ghi_nhat_ky(s, nd, "khach", k.id, "them_kenh", sau={"kenh": kenh, "ma": ma})
    return mk


def them_trao_doi(s: Session, nd: NguoiDangDung, k: KhachHang, noi_dung: str, loai: str = "ghi_chu",
                  nhac: list | None = None, ket_qua_goi: str | None = None) -> TraoDoi:
    # Ai thấy khách thì ghi trao đổi được (kể cả người liên quan).
    if loai not in ("ghi_chu", "cuoc_goi"):
        raise HTTPException(400, "Loại trao đổi không hợp lệ.")
    if not isinstance(noi_dung, (str, type(None))):
        raise HTTPException(400, "Nội dung phải là chữ.")
    noi_dung = (noi_dung or "").strip()
    if not noi_dung:
        raise HTTPException(400, "Nội dung trống.")
    if len(noi_dung) > 20000:  # KT-09 (khớp giới hạn nội dung việc / cơ hội)
        raise HTTPException(400, "Nội dung tối đa 20.000 ký tự.")
    # 05/12/2026 Lượt 1C: @nhắc tên — chỉ người trong công ty; thông báo cho người được nhắc làm ở Lượt 5.
    ids = []
    for x in (nhac or [])[:20]:
        try:
            x = int(x)
        except (TypeError, ValueError):
            raise HTTPException(400, "Người được nhắc không hợp lệ.")
        if x not in ids:
            ids.append(x)
    if ids:
        co = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == k.cong_ty_id,
                                                                 ThanhVien.nguoi_dung_id.in_(ids))))
        if set(ids) - co:
            raise HTTPException(400, "Người được nhắc không thuộc công ty này.")
    # 08/12/2026 Lượt 5A: cuộc gọi ghi kết quả (gọi được / không nghe máy) cho báo cáo Telesales.
    if loai == "cuoc_goi":
        if ket_qua_goi not in (None, "", "duoc", "nho"):
            raise HTTPException(400, "Kết quả cuộc gọi không hợp lệ.")
        ket_qua_goi = ket_qua_goi or None
    else:
        ket_qua_goi = None
    td = TraoDoi(cong_ty_id=k.cong_ty_id, khach_id=k.id, nguoi_dung_id=nd.nguoi.id, loai=loai, noi_dung=noi_dung,
                 nhac=ids or None, ket_qua_goi=ket_qua_goi)
    if ids:  # 08/12/2026 Lượt 5F: thông báo cho người được @nhắc
        from . import thong_bao
        thong_bao.an_toan(thong_bao.nhac_ten, s, nd, ids, "khach", k.id, f"khách {k.ten}", noi_dung)
    s.add(td)
    k.lien_he_cuoi = bay_gio()
    k.so_tuong_tac = (k.so_tuong_tac or 0) + 1
    return td


GHIM_TOI_DA = 5


def ghim_trao_doi(s: Session, nd: NguoiDangDung, k: KhachHang, trao_doi_id: int, ghim: bool) -> TraoDoi:
    """05/12/2026 Lượt 1C: ghim / bỏ ghim 1 trao đổi lên đầu (người sửa được khách; tối đa 5 ghim / khách; ghi nhật ký)."""
    can_sua(s, nd, k)
    td = s.get(TraoDoi, trao_doi_id)
    if not td or td.khach_id != k.id or td.xoa_luc is not None:
        raise HTTPException(404, "Không tìm thấy trao đổi.")
    if bool(td.ghim_luc) == bool(ghim):
        return td
    if ghim:
        dang = s.scalar(select(func.count()).select_from(TraoDoi).where(
            TraoDoi.khach_id == k.id, TraoDoi.ghim_luc.is_not(None), TraoDoi.xoa_luc.is_(None)))
        if dang >= GHIM_TOI_DA:
            raise HTTPException(400, f"Mỗi khách ghim tối đa {GHIM_TOI_DA} trao đổi. Bỏ ghim bớt trước.")
        td.ghim_luc, td.ghim_boi_id = bay_gio(), nd.nguoi.id
    else:
        td.ghim_luc, td.ghim_boi_id = None, None
    ghi_nhat_ky(s, nd, "khach", k.id, "ghim_trao_doi" if ghim else "bo_ghim_trao_doi",
                sau={"trao_doi_id": td.id, "noi_dung": td.noi_dung[:80]})
    return td


def ds_trao_doi(s: Session, k: KhachHang, nguoi_dung_id: int | None = None, loai: str = "") -> list[TraoDoi]:
    """Đã ghim lên đầu (ghim mới nhất trước), rồi mới nhất trước. nguoi_dung_id = 0 -> trao đổi của hệ thống."""
    dk = [TraoDoi.khach_id == k.id, TraoDoi.xoa_luc.is_(None)]
    if nguoi_dung_id == 0:
        dk.append(TraoDoi.nguoi_dung_id.is_(None))
    elif nguoi_dung_id:
        dk.append(TraoDoi.nguoi_dung_id == nguoi_dung_id)
    if loai:
        if loai not in ("ghi_chu", "cuoc_goi", "he_thong"):
            raise HTTPException(400, "Loại trao đổi không hợp lệ.")
        dk.append(TraoDoi.loai == loai)
    return list(s.scalars(select(TraoDoi).where(*dk).order_by(
        TraoDoi.ghim_luc.is_(None), TraoDoi.ghim_luc.desc(), TraoDoi.tao_luc.desc(), TraoDoi.id.desc()).limit(500)))


def hoan_thien(s: Session, k: KhachHang, nguon_ids: list[int] | None = None) -> dict:
    """05/12/2026 Lượt 1C: % hồ sơ đã điền = ô đang hiện (hệ thống + trường riêng, trừ Nhãn) có giá trị / tổng.

    Không tính Mối quan hệ, Người phụ trách (luôn có) và ô Quản trị đã ẩn."""
    ch = cau_hinh_truong(s, k.cong_ty_id)
    if nguon_ids is None:
        nguon_ids = nguon_cua(s, k.id)
    gia_tri = {"nguon_ids": nguon_ids, "gioi_thieu": k.gioi_thieu_khach_id or k.gioi_thieu_nguoi_id}
    co, thieu = 0, []
    for ma, _, _ in TRUONG_HE_THONG:
        if ma in ("giai_doan_id", "phu_trach_id") or ch[ma]["an"]:
            continue
        v = gia_tri[ma] if ma in gia_tri else getattr(k, ma, None)
        if _rong(v):
            thieu.append(ch[ma]["ten"])
        else:
            co += 1
    tr = k.truong_rieng or {}
    for t in s.scalars(select(TruongRieng).where(TruongRieng.cong_ty_id == k.cong_ty_id, TruongRieng.an.is_not(True))
                       .order_by(TruongRieng.thu_tu, TruongRieng.id)):
        if t.kieu == "nhan":
            continue
        v = tr.get(t.ma)
        if _rong(v) or (t.kieu == "hop_tich" and v is not True):
            thieu.append(t.ten)
        else:
            co += 1
    tong = co + len(thieu)
    return {"phan_tram": round(co * 100 / tong) if tong else 100, "da_dien": co, "tong": tong, "thieu": thieu}


def xoa_khach(s: Session, nd: NguoiDangDung, k: KhachHang):
    if not _trong_pham_vi(s, nd, k, Q.X):
        raise HTTPException(403, "Nhóm quyền của bạn không được xoá khách này.")
    k.xoa_luc = bay_gio()
    ghi_nhat_ky(s, nd, "khach", k.id, "xoa", truoc={"ten": k.ten, "sdt": k.sdt})


def khoi_phuc_khach(s: Session, nd: NguoiDangDung, k: KhachHang):
    nd.can("xoa_han_khach", Q.T, "Chỉ nhóm có quyền 'Xóa hẳn khách hàng' được khôi phục.")
    if k.xoa_luc is None:
        return
    if k.sdt and tim_theo_sdt(s, k.cong_ty_id, k.sdt, tru_id=k.id):
        raise HTTPException(409, "Đã có khách khác dùng số điện thoại này — gộp thay vì khôi phục.")
    k.xoa_luc = None
    ghi_nhat_ky(s, nd, "khach", k.id, "khoi_phuc")


# 05/12/2026 Lượt 1D: ô so sánh khi gộp — người gộp chọn giữ giá trị bên nào ("giu" / "bo"); trường riêng dạng "tr:<mã>".
TRUONG_GOP = ("ten", "sdt", "sdt_phu", "email", "dia_chi", "tinh", "quan_huyen", "phuong_xa", "quoc_gia", "ma_so_thue",
              "gioi_tinh", "ngay_sinh", "nhom_id", "mo_hinh_id", "giai_doan_id", "phu_trach_id", "gioi_thieu", "ghi_chu")


def _lay_o_ho_so_bo(s: Session, nd: NguoiDangDung, giu: KhachHang, bo: KhachHang, chon: dict) -> dict:
    """Chép các ô người gộp chọn "bo" sang khách giữ lại. Trả {ô: giá trị cũ của khách giữ lại} để ghi nhật ký."""
    cu = {}
    for f, ben in (chon or {}).items():
        if ben not in ("giu", "bo"):
            raise HTTPException(400, f"Ô '{f}': chỉ chọn giữ hoặc lấy từ hồ sơ bị gộp.")
        if f not in TRUONG_GOP and not (f.startswith("tr:") and len(f) > 3):
            raise HTTPException(400, f"Ô '{f}' không gộp được.")
    lay = [f for f, ben in (chon or {}).items() if ben == "bo"]
    for f in lay:
        if f == "sdt":
            if not bo.sdt or bo.sdt == giu.sdt:
                continue
            cu["sdt"], so = giu.sdt, bo.sdt
            bo.sdt = None  # 1 SĐT chỉ 1 khách: nhả SĐT khỏi hồ sơ bị gộp trước
            s.flush()
            giu.sdt = so
            if cu["sdt"] and chon.get("sdt_phu") != "bo":  # SĐT cũ không mất: chuyển sang "Số ĐT khác"
                giu.sdt_phu = ", ".join(x for x in (giu.sdt_phu, cu["sdt"]) if x)[:100]
            if giu.trang_thai == HOP_CHO:
                giu.trang_thai = CHINH
                giu.giai_doan_id = giu.giai_doan_id or bo.giai_doan_id or giai_doan_mac_dinh(s, giu.cong_ty_id)
        elif f == "gioi_thieu":
            if bo.gioi_thieu_khach_id == giu.id:
                continue
            cu[f] = {"khach": giu.gioi_thieu_khach_id, "nguoi": giu.gioi_thieu_nguoi_id}
            giu.gioi_thieu_khach_id, giu.gioi_thieu_nguoi_id = bo.gioi_thieu_khach_id, bo.gioi_thieu_nguoi_id
        elif f == "phu_trach_id":
            if bo.phu_trach_id == giu.phu_trach_id:
                continue
            if bo.phu_trach_id:
                nd.can("chuyen_phu_trach", Q.T, "Nhóm quyền của bạn không được chuyển người phụ trách.")
            cu[f], giu.phu_trach_id = giu.phu_trach_id, bo.phu_trach_id
        elif f == "giai_doan_id":
            if giu.trang_thai == HOP_CHO or not bo.giai_doan_id:
                continue
            cu[f], giu.giai_doan_id, giu.ly_do_giai_doan = giu.giai_doan_id, bo.giai_doan_id, bo.ly_do_giai_doan
        elif f.startswith("tr:"):
            ma = f[3:]
            tr = dict(giu.truong_rieng or {})
            cu[f] = tr.get(ma)
            v = (bo.truong_rieng or {}).get(ma)
            if _rong(v):
                tr.pop(ma, None)
            else:
                tr[ma] = v
            giu.truong_rieng = tr
        else:
            cu[f] = getattr(giu, f)
            setattr(giu, f, getattr(bo, f))
    if cu:
        giu.sua_luc = bay_gio()
    return cu


def gop_khach(s: Session, nd: NguoiDangDung, giu: KhachHang, bo: KhachHang, kiem_quyen: bool = True,
              chon: dict | None = None) -> KhachHang:
    """Gộp 'bo' vào 'giu': chuyển mã kênh, trao đổi, người liên hệ, người liên quan, nguồn; 'bo' vào thùng rác.

    chon (Lượt 1D): {ô: "giu" | "bo"} — ô nào chọn "bo" thì lấy giá trị hồ sơ bị gộp. Không gửi = giữ nguyên như cũ."""
    if giu.id == bo.id or giu.cong_ty_id != bo.cong_ty_id:
        raise HTTPException(400, "Không gộp được 2 khách này.")
    if kiem_quyen and not nd.co("merge_khach"):
        raise HTTPException(403, "Nhóm quyền của bạn không được gộp (merge) khách.")
    lay_tu_bo = _lay_o_ho_so_bo(s, nd, giu, bo, chon)
    if bo.gioi_thieu_khach_id == giu.id:
        bo.gioi_thieu_khach_id = None
    # Khách khác do hồ sơ bị gộp giới thiệu -> chuyển sang khách giữ lại.
    s.execute(update(KhachHang).where(KhachHang.gioi_thieu_khach_id == bo.id, KhachHang.id != giu.id)
              .values(gioi_thieu_khach_id=giu.id))
    if giu.gioi_thieu_khach_id == bo.id:
        giu.gioi_thieu_khach_id = None
    s.execute(update(MaKenh).where(MaKenh.khach_id == bo.id).values(khach_id=giu.id))
    s.execute(update(TraoDoi).where(TraoDoi.khach_id == bo.id).values(khach_id=giu.id))
    s.execute(update(NguoiLienHe).where(NguoiLienHe.khach_id == bo.id).values(khach_id=giu.id, chinh=False))
    _dat_nguon(s, giu, list(dict.fromkeys(nguon_cua(s, giu.id) + nguon_cua(s, bo.id))))
    da_co = set(s.scalars(select(NguoiLienQuan.nguoi_dung_id).where(NguoiLienQuan.khach_id == giu.id)))
    for lq in s.scalars(select(NguoiLienQuan).where(NguoiLienQuan.khach_id == bo.id)).all():
        if lq.nguoi_dung_id in da_co or lq.nguoi_dung_id == giu.phu_trach_id:
            s.delete(lq)
        else:
            lq.khach_id = giu.id
    giu.so_tuong_tac = (giu.so_tuong_tac or 0) + (bo.so_tuong_tac or 0)
    if bo.lien_he_cuoi and (not giu.lien_he_cuoi or _utc(bo.lien_he_cuoi) > _utc(giu.lien_he_cuoi)):
        giu.lien_he_cuoi = bo.lien_he_cuoi
    tr = dict(bo.truong_rieng or {})
    tr.update(giu.truong_rieng or {})  # khách giữ lại được ưu tiên
    giu.truong_rieng = tr
    bo.xoa_luc = bay_gio()
    bo.sdt = None if bo.trang_thai == HOP_CHO else bo.sdt
    s.expire(giu, ["kenh"])
    _he_thong(s, giu, nd, f"Gộp hồ sơ {bo.ma_kh} ({bo.ten}) vào khách này")
    ghi_nhat_ky(s, nd, "khach", giu.id, "gop", truoc=dict({"bo_id": bo.id, "bo_ma_kh": bo.ma_kh}, **lay_tu_bo),
                sau={f: (getattr(giu, f, None) if not f.startswith("tr:") else (giu.truong_rieng or {}).get(f[3:]))
                     for f in lay_tu_bo if f != "gioi_thieu"})
    return giu


def _utc(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- danh sách
SO_DONG_TOI_DA = 1000  # 05/12/2026 Lượt 1B: như phần mềm cũ (20–1000 dòng / trang)


def danh_sach(s: Session, nd: NguoiDangDung, q: str = "", giai_doan_id: int | None = None,
              phu_trach_id: int | None = None, nguon_id: int | None = None, nhom_id: int | None = None,
              hop_cho: bool = False, cua_toi: bool = False, trang: int = 1, so_dong: int = 50,
              sap_xep: str = "moi", them: dict | None = None) -> dict:
    """them (Lượt 1B): tg + tg_truong + tu + den (lọc thời gian), nhanh (moi_cap_nhat / dung_quen / sinh_nhat),
    dk + cach (bộ lọc nâng cao). Mọi điều kiện chỉ thu hẹp thêm, luôn cộng với quyền xem."""
    from . import loc_khach as LK
    dk, sap_xep = dieu_kien_ds(s, nd, q, phu_trach_id, nguon_id, nhom_id, hop_cho, cua_toi, sap_xep, them)
    # Đếm theo giai đoạn (cho các tab) — tính TRƯỚC khi lọc giai đoạn.
    dem = {str(gd or 0): n for gd, n in s.execute(
        select(KhachHang.giai_doan_id, func.count()).where(*dk).group_by(KhachHang.giai_doan_id))}
    if giai_doan_id:
        dk.append(KhachHang.giai_doan_id == giai_doan_id)
    tong = s.scalar(select(func.count()).select_from(KhachHang).where(*dk))
    so_dong = max(1, min(int(so_dong), SO_DONG_TOI_DA))
    trang = max(1, int(trang))
    ds = s.scalars(select(KhachHang).where(*dk).order_by(LK.thu_tu(sap_xep), KhachHang.id.desc())
                   .offset((trang - 1) * so_dong).limit(so_dong)).all()
    from . import thu_hoi as TH
    # 06/12/2026 Lượt 1G: nhắc người phụ trách số khách CỦA MÌNH sắp bị thu hồi (chỉ khi có luật bật).
    sap = None
    if not hop_cho and TH.co_luat_bat(s, nd.cong_ty_id):
        sap = s.scalar(select(func.count()).select_from(KhachHang).where(
            KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH,
            KhachHang.phu_trach_id == nd.nguoi.id, *TH.dk_sap_thu_hoi(s, nd.cong_ty_id)))
    return {"tong": tong, "trang": trang, "so_dong": so_dong, "dem_giai_doan": dem,
            "khach": [khach_dict(k) for k in ds], "sap_thu_hoi": sap}


def dieu_kien_ds(s: Session, nd: NguoiDangDung, q: str = "", phu_trach_id: int | None = None, nguon_id: int | None = None,
                 nhom_id: int | None = None, hop_cho: bool = False, cua_toi: bool = False, sap_xep: str = "moi",
                 them: dict | None = None) -> tuple[list, str]:
    """Điều kiện SQL của danh sách khách (trừ lọc mối quan hệ) + cách sắp xếp. Dùng chung cho danh sách và xuất Excel (1F)."""
    from . import loc_khach as LK
    them = them or {}
    dk = dieu_kien_xem(s, nd) + [KhachHang.trang_thai == (HOP_CHO if hop_cho else CHINH)]
    if them.get("tg"):
        if them["tg"] not in LK.THOI_GIAN:
            raise HTTPException(400, "Khoảng thời gian không hợp lệ.")
        cot = LK.COT_THOI_GIAN.get(them.get("tg_truong") or "tao_luc")
        if cot is None:
            raise HTTPException(400, "Lọc thời gian theo trường không hợp lệ.")
        dk += LK.dk_thoi_gian(cot, them["tg"], them.get("tu", ""), them.get("den", ""))
    nhanh = them.get("nhanh") or ""
    if nhanh and nhanh not in LK.NHANH:
        raise HTTPException(400, "Bộ lọc nhanh không hợp lệ.")
    if nhanh == "moi_cap_nhat":
        dk += LK.dk_moi_cap_nhat()
        sap_xep = "-sua_luc"
    elif nhanh == "dung_quen":
        dk += LK.dk_dung_quen(s, nd.cong_ty_id)
    elif nhanh == "sinh_nhat":
        dk += LK.dk_sinh_nhat()
    elif nhanh == "sap_thu_hoi":  # 06/12/2026 Lượt 1G
        from . import thu_hoi as TH
        dk += TH.dk_sap_thu_hoi(s, nd.cong_ty_id)
    dk += LK.dk_nang_cao(s, nd.cong_ty_id, them.get("dk"), them.get("cach") or "va")
    if q:
        q = q.strip()
        try:
            so = sdt_lib.chuan_hoa(q) if any(c.isdigit() for c in q) and len(q.replace(" ", "")) >= 9 else None
        except ValueError:
            so = None
        tim = [KhachHang.ten.ilike(f"%{q}%"), KhachHang.ma_kh.ilike(f"%{q}%"), KhachHang.sdt.like(f"%{q.replace(' ', '')}%"),
               KhachHang.email.ilike(f"%{q}%"), KhachHang.ma_so_thue == q]
        if so:
            tim.append(KhachHang.sdt == so)
            tim.append(exists().where(NguoiLienHe.khach_id == KhachHang.id, NguoiLienHe.sdt == so))
        tim.append(exists().where(MaKenh.khach_id == KhachHang.id,
                                  or_(MaKenh.ma == q, MaKenh.ten_hien_thi.ilike(f"%{q}%"))))
        dk.append(or_(*tim))
    if phu_trach_id:
        dk.append(KhachHang.phu_trach_id == phu_trach_id)
    elif phu_trach_id == 0:  # 06/12/2026 Lượt 1G: "Chờ chia lại" = khách chính chưa có người phụ trách (luật thu hồi thu về)
        dk.append(KhachHang.phu_trach_id.is_(None))
    if cua_toi:
        dk.append(KhachHang.phu_trach_id == nd.nguoi.id)
    if nguon_id:
        dk.append(exists().where(KhachNguon.khach_id == KhachHang.id, KhachNguon.nguon_id == nguon_id))
    if nhom_id:
        dk.append(KhachHang.nhom_id == nhom_id)
    return dk, sap_xep


def khach_dict(k: KhachHang, day_du: bool = False) -> dict:
    d = {"id": k.id, "ma_kh": k.ma_kh, "trang_thai": k.trang_thai, "ten": k.ten, "sdt": k.sdt, "email": k.email,
         "tinh": k.tinh, "loai_khach": k.loai_khach, "nhom_id": k.nhom_id, "nguon_id": k.nguon_id,
         "mo_hinh_id": k.mo_hinh_id, "gioi_tinh": k.gioi_tinh or "", "ngay_sinh": k.ngay_sinh or "",
         "giai_doan_id": k.giai_doan_id, "phu_trach_id": k.phu_trach_id, "tao_luc": _iso(k.tao_luc),
         "lien_he_cuoi": _iso(k.lien_he_cuoi), "so_tuong_tac": k.so_tuong_tac,
         "kenh": [{"kenh": m.kenh, "ma": m.ma, "ten_hien_thi": m.ten_hien_thi} for m in k.kenh]}
    # 05/12/2026 Lượt 1B: thêm ô cho cột tuỳ chọn ở danh sách (không có ghi chú / lý do — xem ở trang khách).
    d.update({"dia_chi": k.dia_chi, "quan_huyen": k.quan_huyen or "", "phuong_xa": k.phuong_xa or "",
              "quoc_gia": k.quoc_gia or "", "ma_so_thue": k.ma_so_thue or "", "sdt_phu": k.sdt_phu,
              "sua_luc": _iso(k.sua_luc), "tao_boi_id": k.tao_boi_id, "truong_rieng": k.truong_rieng or {}})
    if day_du:
        d.update({"sdt_phu": k.sdt_phu, "dia_chi": k.dia_chi, "ghi_chu": k.ghi_chu, "truong_rieng": k.truong_rieng or {},
                  "ly_do_giai_doan": k.ly_do_giai_doan, "tao_boi_id": k.tao_boi_id, "sua_luc": _iso(k.sua_luc),
                  "xoa_luc": _iso(k.xoa_luc), "ma_so_thue": k.ma_so_thue or "", "quoc_gia": k.quoc_gia or "",
                  "quan_huyen": k.quan_huyen or "", "phuong_xa": k.phuong_xa or "",
                  "gioi_thieu_khach_id": k.gioi_thieu_khach_id, "gioi_thieu_nguoi_id": k.gioi_thieu_nguoi_id})
    return d


def _iso(d: datetime | None) -> str | None:
    return _utc(d).isoformat() if d else None
