"""Nghiệp vụ khách hàng (đợt 1). API trong main.py chỉ gọi các hàm ở đây.

Luật (THIET_KE_CRM_V0.md):
- 1 SĐT = 1 khách trong 1 công ty (chống trùng); khách chưa có SĐT -> Hộp chờ (chỉ có mã kênh).
- Mỗi khách chính luôn có đúng 1 người phụ trách.
- Xoá = cho vào thùng rác; mọi thay đổi ghi nhật ký (trước / sau).
"""
from datetime import date, datetime, timezone

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select, update
from sqlalchemy.orm import Session

from . import quyen as Q
from . import sdt as sdt_lib
from .bao_mat import NguoiDangDung
from .models import (CHINH, HOP_CHO, KENH, LOAI_KHACH, CongTy, GiaiDoan, KhachHang, MaKenh, NguoiDung,
                     NguoiLienQuan, NguonKhach, NhatKy, NhomKhach, ThanhVien, TraoDoi, TruongRieng, bay_gio)

TRUONG_SUA_DUOC = ("ten", "sdt", "sdt_phu", "email", "dia_chi", "tinh", "loai_khach", "nhom_id", "nguon_id", "ghi_chu")


class TrungKhach(HTTPException):
    def __init__(self, khach: KhachHang, xem_duoc: bool):
        chi_tiet = {"loi": "Số điện thoại này đã có khách.", "khach_id": khach.id if xem_duoc else None,
                    "ma_kh": khach.ma_kh, "ten": khach.ten if xem_duoc else None}
        super().__init__(409, chi_tiet)


# ---------------------------------------------------------------- nhật ký
def ghi_nhat_ky(s: Session, nd: NguoiDangDung | None, doi_tuong: str, doi_tuong_id: int | None, hanh_dong: str,
                truoc: dict | None = None, sau: dict | None = None, cong_ty_id: int | None = None):
    s.add(NhatKy(cong_ty_id=cong_ty_id if cong_ty_id is not None else (nd.cong_ty_id if nd else None),
                 nguoi_dung_id=nd.nguoi.id if nd else None, doi_tuong=doi_tuong, doi_tuong_id=doi_tuong_id,
                 hanh_dong=hanh_dong, truoc=_json(truoc or {}), sau=_json(sau or {})))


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
    ra = {}
    for ma, v in (gia_tri or {}).items():
        t = truong.get(ma)
        if not t:
            continue  # trường đã xoá / không có -> bỏ qua, không báo lỗi
        if v in (None, "", []):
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
        thieu = [t.ten for t in truong.values() if t.bat_buoc and ra.get(t.ma) in (None, "", [])]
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


# ---------------------------------------------------------------- tạo / sửa
def tao_khach(s: Session, nd: NguoiDangDung, du_lieu: dict) -> KhachHang:
    ct = nd.cong_ty_id
    nd.can("khach_hang", Q.TH, "Nhóm quyền của bạn không được thêm khách.")
    ten = (du_lieu.get("ten") or "").strip()
    if not ten:
        raise HTTPException(400, "Chưa nhập tên khách.")
    so = _chuan_sdt(du_lieu.get("sdt"))
    kenh = du_lieu.get("kenh") or []
    if not so and not kenh:
        raise HTTPException(400, "Cần số điện thoại, hoặc mã kênh (Facebook / Zalo / TikTok...) để cho vào Hộp chờ.")
    if so:
        trung = tim_theo_sdt(s, ct, so)
        if trung:
            raise TrungKhach(trung, _co_the_xem(s, nd, trung))
    if du_lieu.get("loai_khach", "ca_nhan") not in LOAI_KHACH:
        raise HTTPException(400, "Loại khách không hợp lệ.")
    _thuoc_cong_ty(s, NhomKhach, du_lieu.get("nhom_id"), ct, "Nhóm khách")
    _thuoc_cong_ty(s, NguonKhach, du_lieu.get("nguon_id"), ct, "Nguồn khách")

    trang_thai = CHINH if so else HOP_CHO
    phu_trach = None
    if trang_thai == CHINH:
        phu_trach = du_lieu.get("phu_trach_id") or nd.nguoi.id
        if phu_trach != nd.nguoi.id and not (nd.co("chuyen_phu_trach") and _co_the_giao_cho(s, nd, phu_trach)):
            raise HTTPException(403, "Bạn chỉ tạo khách cho chính mình phụ trách.")
        _nguoi_trong_cong_ty(s, phu_trach, ct)

    k = KhachHang(cong_ty_id=ct, ma_kh=_ma_kh_moi(s, ct), trang_thai=trang_thai, ten=ten, sdt=so,
                  sdt_phu=(du_lieu.get("sdt_phu") or "").strip(), email=(du_lieu.get("email") or "").strip(),
                  dia_chi=(du_lieu.get("dia_chi") or "").strip(), tinh=(du_lieu.get("tinh") or "").strip(),
                  loai_khach=du_lieu.get("loai_khach", "ca_nhan"), nhom_id=du_lieu.get("nhom_id"),
                  nguon_id=du_lieu.get("nguon_id"), giai_doan_id=giai_doan_mac_dinh(s, ct),
                  phu_trach_id=phu_trach, tao_boi_id=nd.nguoi.id, ghi_chu=(du_lieu.get("ghi_chu") or "").strip(),
                  truong_rieng=kiem_truong_rieng(s, ct, du_lieu.get("truong_rieng") or {}, trang_thai == CHINH))
    s.add(k)
    s.flush()
    for kv in kenh:
        them_ma_kenh(s, nd, k, kv.get("kenh"), kv.get("ma"), kv.get("ten_hien_thi", ""), ghi=False)
    _he_thong(s, k, nd, "Tạo mới khách hàng" + (" (Hộp chờ — chưa có SĐT)" if trang_thai == HOP_CHO else ""))
    ghi_nhat_ky(s, nd, "khach", k.id, "tao", sau=khach_tom_tat(k))
    return k


def _co_the_xem(s: Session, nd: NguoiDangDung, k: KhachHang) -> bool:
    return s.scalar(select(KhachHang.id).where(KhachHang.id == k.id, *dieu_kien_xem(s, nd))) is not None


def khach_tom_tat(k: KhachHang) -> dict:
    return {f: getattr(k, f) for f in TRUONG_SUA_DUOC + ("trang_thai", "giai_doan_id", "phu_trach_id", "truong_rieng")}


def sua_khach(s: Session, nd: NguoiDangDung, k: KhachHang, du_lieu: dict) -> KhachHang:
    """Sửa thông tin. Hộp chờ được thêm SĐT -> thành khách chính; SĐT đã có khách -> gộp vào khách đó."""
    can_sua(s, nd, k)
    truoc = khach_tom_tat(k)
    moi = {f: du_lieu[f] for f in TRUONG_SUA_DUOC if f in du_lieu}
    if "ten" in moi and not str(moi["ten"]).strip():
        raise HTTPException(400, "Tên khách không được để trống.")
    if "sdt" in moi:
        moi["sdt"] = _chuan_sdt(moi["sdt"])
        if not moi["sdt"] and k.trang_thai == CHINH:
            raise HTTPException(400, "Khách chính phải có số điện thoại.")
    if "loai_khach" in moi and moi["loai_khach"] not in LOAI_KHACH:
        raise HTTPException(400, "Loại khách không hợp lệ.")
    _thuoc_cong_ty(s, NhomKhach, moi.get("nhom_id"), k.cong_ty_id, "Nhóm khách")
    _thuoc_cong_ty(s, NguonKhach, moi.get("nguon_id"), k.cong_ty_id, "Nguồn khách")

    if moi.get("sdt") and moi["sdt"] != k.sdt:
        trung = tim_theo_sdt(s, k.cong_ty_id, moi["sdt"], tru_id=k.id)
        if trung:
            if k.trang_thai == HOP_CHO:
                # Khách nhắn tin trước, nay cho số -> số đó đã là khách cũ: gộp hộp chờ vào khách cũ.
                return gop_khach(s, nd, giu=trung, bo=k, kiem_quyen=False)
            raise TrungKhach(trung, _co_the_xem(s, nd, trung))

    for f, v in moi.items():
        setattr(k, f, v.strip() if isinstance(v, str) else v)
    if "truong_rieng" in du_lieu:
        tr = dict(k.truong_rieng or {})
        tr.update(kiem_truong_rieng(s, k.cong_ty_id, du_lieu["truong_rieng"], False))
        k.truong_rieng = tr
    if k.trang_thai == HOP_CHO and k.sdt:
        k.trang_thai = CHINH
        if not k.phu_trach_id:
            k.phu_trach_id = nd.nguoi.id
        _he_thong(s, k, nd, "Có số điện thoại -> chuyển từ Hộp chờ thành khách chính")
    if k.trang_thai == CHINH:
        kiem_truong_rieng(s, k.cong_ty_id, k.truong_rieng or {}, True)
    k.sua_luc = bay_gio()
    sau = khach_tom_tat(k)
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


def them_trao_doi(s: Session, nd: NguoiDangDung, k: KhachHang, noi_dung: str, loai: str = "ghi_chu") -> TraoDoi:
    # Ai thấy khách thì ghi trao đổi được (kể cả người liên quan).
    if loai not in ("ghi_chu", "cuoc_goi"):
        raise HTTPException(400, "Loại trao đổi không hợp lệ.")
    noi_dung = (noi_dung or "").strip()
    if not noi_dung:
        raise HTTPException(400, "Nội dung trống.")
    td = TraoDoi(cong_ty_id=k.cong_ty_id, khach_id=k.id, nguoi_dung_id=nd.nguoi.id, loai=loai, noi_dung=noi_dung)
    s.add(td)
    k.lien_he_cuoi = bay_gio()
    k.so_tuong_tac = (k.so_tuong_tac or 0) + 1
    return td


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


def gop_khach(s: Session, nd: NguoiDangDung, giu: KhachHang, bo: KhachHang, kiem_quyen: bool = True) -> KhachHang:
    """Gộp 'bo' vào 'giu': chuyển mã kênh, trao đổi, người liên quan; 'bo' vào thùng rác."""
    if giu.id == bo.id or giu.cong_ty_id != bo.cong_ty_id:
        raise HTTPException(400, "Không gộp được 2 khách này.")
    if kiem_quyen and not nd.co("merge_khach"):
        raise HTTPException(403, "Nhóm quyền của bạn không được gộp (merge) khách.")
    s.execute(update(MaKenh).where(MaKenh.khach_id == bo.id).values(khach_id=giu.id))
    s.execute(update(TraoDoi).where(TraoDoi.khach_id == bo.id).values(khach_id=giu.id))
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
    ghi_nhat_ky(s, nd, "khach", giu.id, "gop", truoc={"bo_id": bo.id, "bo_ma_kh": bo.ma_kh})
    return giu


def _utc(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- danh sách
SAP_XEP = {"moi": KhachHang.tao_luc.desc(), "cu": KhachHang.tao_luc.asc(), "ten": KhachHang.ten.asc(),
           "lien_he": KhachHang.lien_he_cuoi.desc()}


def danh_sach(s: Session, nd: NguoiDangDung, q: str = "", giai_doan_id: int | None = None,
              phu_trach_id: int | None = None, nguon_id: int | None = None, nhom_id: int | None = None,
              hop_cho: bool = False, cua_toi: bool = False, trang: int = 1, so_dong: int = 50,
              sap_xep: str = "moi") -> dict:
    dk = dieu_kien_xem(s, nd) + [KhachHang.trang_thai == (HOP_CHO if hop_cho else CHINH)]
    if q:
        q = q.strip()
        try:
            so = sdt_lib.chuan_hoa(q) if any(c.isdigit() for c in q) and len(q.replace(" ", "")) >= 9 else None
        except ValueError:
            so = None
        tim = [KhachHang.ten.ilike(f"%{q}%"), KhachHang.ma_kh.ilike(f"%{q}%"), KhachHang.sdt.like(f"%{q.replace(' ', '')}%"),
               KhachHang.email.ilike(f"%{q}%")]
        if so:
            tim.append(KhachHang.sdt == so)
        tim.append(exists().where(MaKenh.khach_id == KhachHang.id,
                                  or_(MaKenh.ma == q, MaKenh.ten_hien_thi.ilike(f"%{q}%"))))
        dk.append(or_(*tim))
    if phu_trach_id:
        dk.append(KhachHang.phu_trach_id == phu_trach_id)
    if cua_toi:
        dk.append(KhachHang.phu_trach_id == nd.nguoi.id)
    if nguon_id:
        dk.append(KhachHang.nguon_id == nguon_id)
    if nhom_id:
        dk.append(KhachHang.nhom_id == nhom_id)

    # Đếm theo giai đoạn (cho các tab) — tính TRƯỚC khi lọc giai đoạn.
    dem = {str(gd or 0): n for gd, n in s.execute(
        select(KhachHang.giai_doan_id, func.count()).where(*dk).group_by(KhachHang.giai_doan_id))}
    if giai_doan_id:
        dk.append(KhachHang.giai_doan_id == giai_doan_id)
    tong = s.scalar(select(func.count()).select_from(KhachHang).where(*dk))
    so_dong = max(1, min(int(so_dong), 500))
    trang = max(1, int(trang))
    ds = s.scalars(select(KhachHang).where(*dk).order_by(SAP_XEP.get(sap_xep, SAP_XEP["moi"]), KhachHang.id.desc())
                   .offset((trang - 1) * so_dong).limit(so_dong)).all()
    return {"tong": tong, "trang": trang, "so_dong": so_dong, "dem_giai_doan": dem,
            "khach": [khach_dict(k) for k in ds]}


def khach_dict(k: KhachHang, day_du: bool = False) -> dict:
    d = {"id": k.id, "ma_kh": k.ma_kh, "trang_thai": k.trang_thai, "ten": k.ten, "sdt": k.sdt, "email": k.email,
         "tinh": k.tinh, "loai_khach": k.loai_khach, "nhom_id": k.nhom_id, "nguon_id": k.nguon_id,
         "giai_doan_id": k.giai_doan_id, "phu_trach_id": k.phu_trach_id, "tao_luc": _iso(k.tao_luc),
         "lien_he_cuoi": _iso(k.lien_he_cuoi), "so_tuong_tac": k.so_tuong_tac,
         "kenh": [{"kenh": m.kenh, "ma": m.ma, "ten_hien_thi": m.ten_hien_thi} for m in k.kenh]}
    if day_du:
        d.update({"sdt_phu": k.sdt_phu, "dia_chi": k.dia_chi, "ghi_chu": k.ghi_chu, "truong_rieng": k.truong_rieng or {},
                  "ly_do_giai_doan": k.ly_do_giai_doan, "tao_boi_id": k.tao_boi_id, "sua_luc": _iso(k.sua_luc),
                  "xoa_luc": _iso(k.xoa_luc)})
    return d


def _iso(d: datetime | None) -> str | None:
    return _utc(d).isoformat() if d else None


def hang_loat(s: Session, nd: NguoiDangDung, ids: list[int], hanh_dong: str, gia_tri) -> dict:
    """Thao tác hàng loạt — từng khách vẫn qua đúng kiểm quyền như làm tay; lỗi khách nào ghi lại khách đó."""
    if len(ids) > 1000:
        raise HTTPException(400, "Tối đa 1000 khách mỗi lần.")
    ok, loi = 0, []
    for kid in ids:
        try:
            with s.begin_nested():
                k = lay_khach(s, nd, kid)
                if hanh_dong == "doi_phu_trach":
                    doi_phu_trach(s, nd, k, int(gia_tri))
                elif hanh_dong == "doi_giai_doan":
                    gd = gia_tri if isinstance(gia_tri, dict) else {"id": gia_tri}
                    doi_giai_doan(s, nd, k, int(gd["id"]), gd.get("ly_do", ""))
                elif hanh_dong == "doi_nhom":
                    sua_khach(s, nd, k, {"nhom_id": int(gia_tri) if gia_tri else None})
                else:
                    raise HTTPException(400, "Thao tác không hợp lệ.")
            ok += 1
        except HTTPException as e:
            loi.append({"id": kid, "loi": e.detail if isinstance(e.detail, str) else e.detail.get("loi")})
    return {"thanh_cong": ok, "loi": loi}
