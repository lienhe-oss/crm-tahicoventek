"""Báo giá — 08/12/2026 Lượt 4D (DAC_TA_LUOT_4.md mục 4D).

Dòng sản phẩm + cách tính tiền dùng chung với đơn hàng (app/don_hang.py: chuan_dong / tinh / ghi_dong, bảng dong_ban loai="bao_gia").
Không có kỳ thanh toán. trang_thai: cho_duyet / da_duyet (Cài đặt "Dùng duyệt báo giá" tắt -> tạo xong là Đã duyệt). Xoá = xoá mềm (tab Đã xóa).
"Lần báo giá" mặc định = số báo giá (chưa xoá) của khách + 1, sửa được.
"Tạo đơn hàng từ báo giá": form đơn điền sẵn (khách + sản phẩm + phí); lưu đơn thì báo giá ghi "Đã tạo đơn hàng" (don_id).
Quyền "Báo giá" (T Th S X D A) + "Báo giá của phòng ban trực thuộc" (T S X), phạm vi như đơn hàng.
"""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import don_hang as DH
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CHINH, BaoGia, ChienDich, CoHoi, CongTy, DonHang, HinhThucTT, KhachHang, bay_gio

TRANG_THAI = {"cho_duyet": "Chờ duyệt", "da_duyet": "Đã duyệt"}


def _phong(s: Session, nd: NguoiDangDung) -> list[int]:
    return DH._phong(s, nd)


def dieu_kien_xem(s: Session, nd: NguoiDangDung, ca_da_xoa: bool = False) -> list:
    nd.can("bao_gia", Q.T, "Nhóm quyền của bạn chưa được vào Báo giá.")
    co_ban = [BaoGia.cong_ty_id == nd.cong_ty_id]
    if not ca_da_xoa:
        co_ban.append(BaoGia.xoa_luc.is_(None))
    if nd.co("bao_gia", Q.A):
        return co_ban
    toi = nd.nguoi.id
    hoac = [BaoGia.nguoi_thuc_hien_id == toi, BaoGia.tao_boi_id == toi]
    if nd.co("bao_gia_phong_ban", Q.T):
        hoac.append(BaoGia.nguoi_thuc_hien_id.in_(_phong(s, nd)))
    return co_ban + [or_(*hoac)]


def lay(s: Session, nd: NguoiDangDung, bid: int, ca_da_xoa: bool = False) -> BaoGia:
    bg = s.scalar(select(BaoGia).where(BaoGia.id == bid, *dieu_kien_xem(s, nd, ca_da_xoa)))
    if not bg:
        raise HTTPException(404, "Không tìm thấy báo giá (hoặc bạn không có quyền xem).")
    return bg


def _duoc(s: Session, nd: NguoiDangDung, bg: BaoGia, cot: str) -> bool:
    if not nd.co("bao_gia", cot):
        return False
    toi = nd.nguoi.id
    if nd.co("bao_gia", Q.A) or toi in (bg.nguoi_thuc_hien_id, bg.tao_boi_id):
        return True
    return nd.co("bao_gia_phong_ban", cot if cot in (Q.S, Q.X) else Q.T) and bg.nguoi_thuc_hien_id in _phong(s, nd)


def don_con(s: Session, bg: BaoGia):
    """Đơn đã tạo từ báo giá và chưa hủy (None nếu chưa có / đơn đã hủy). 08/12/2026: 1 báo giá chỉ ra 1 đơn còn hiệu lực."""
    if not bg.don_id:
        return None
    dh = s.get(DonHang, bg.don_id)
    return dh if dh and dh.trang_thai != "da_huy" else None


def quyen_tren(s: Session, nd: NguoiDangDung, bg: BaoGia) -> dict:
    qt = DH.quy_trinh(s, nd.cong_ty_id)
    song = bg.xoa_luc is None
    return {
        "sua": song and _duoc(s, nd, bg, Q.S) and not (bg.trang_thai == "da_duyet" and qt["khoa_sua_bg_duyet"]),
        "xoa": song and _duoc(s, nd, bg, Q.X),
        "khoi_phuc": not song and _duoc(s, nd, bg, Q.X),
        "duyet": song and bg.trang_thai == "cho_duyet" and _duoc(s, nd, bg, Q.D) and not DH.tu_duyet_bi_cam(s, nd, bg.tao_boi_id, bg.nguoi_thuc_hien_id),
        "tao_don": song and bg.trang_thai == "da_duyet" and nd.co("don_hang", Q.TH) and don_con(s, bg) is None,
        "sao_chep": nd.co("bao_gia", Q.TH),
    }


def _ma_moi(s: Session, ct: int) -> str:
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_bg=func.coalesce(CongTy.so_dem_bg, 0) + 1))
    c = s.get(CongTy, ct)
    s.refresh(c)
    return f"BG/{DH.hom_nay().year}/{c.so_dem_bg:06d}"


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: BaoGia | None) -> tuple[dict, list[dict]]:
    ct = nd.cong_ty_id
    g = (lambda f, md=None: d[f] if f in d else (getattr(cu, f) if cu is not None else md))
    o: dict = {}
    try:
        kid = int(g("khach_id"))
    except (TypeError, ValueError):
        raise HTTPException(400, "Chưa chọn khách hàng.")
    if cu is None or kid != cu.khach_id:
        k = K.lay_khach(s, nd, kid)
        if k.trang_thai != CHINH:
            raise HTTPException(400, "Khách trong Hộp chờ (chưa có SĐT) chưa báo giá được — bổ sung SĐT trước.")
    o["khach_id"] = kid
    o["ngay_tao"] = DH._ngay(g("ngay_tao"), "ngày tạo") or DH.hom_nay()
    o["ngay_het_han"] = DH._ngay(g("ngay_het_han"), "ngày hết hạn")
    if o["ngay_het_han"] and o["ngay_het_han"] < o["ngay_tao"]:
        raise HTTPException(400, "Ngày hết hạn phải từ ngày tạo trở đi.")
    o["nguoi_thuc_hien_id"] = DH._nguoi_thuc_hien(s, nd, g("nguoi_thuc_hien_id", nd.nguoi.id), cu.nguoi_thuc_hien_id if cu else None, "bao_gia")
    o["hinh_thuc_tt_id"] = DH._danh_muc(s, ct, HinhThucTT, g("hinh_thuc_tt_id"), "phương thức thanh toán", False, cu.hinh_thuc_tt_id if cu else None)
    lan = g("lan")
    if lan in (None, ""):
        lan = (s.scalar(select(func.count()).select_from(BaoGia).where(BaoGia.cong_ty_id == ct, BaoGia.khach_id == kid, BaoGia.xoa_luc.is_(None))) or 0) + 1
    o["lan"] = int(DH._so(lan, "Lần báo giá", 1, 999))
    o["tieu_de"] = str(g("tieu_de", "") or "").strip()[:255]
    o["mo_ta"] = str(g("mo_ta", "") or "")[:20000]
    o["dieu_khoan"] = str(g("dieu_khoan", "") or "")[:20000]
    o["ghi_chu"] = str(g("ghi_chu", "") or "")[:20000]
    cd_id, ch_id = g("chien_dich_id"), g("co_hoi_id")
    o["co_hoi_id"] = None
    for _v in (ch_id, cd_id):  # 10/12/2026: gửi mảng / đối tượng -> trước đây lỗi 500
        if isinstance(_v, (list, dict, bool)):
            raise HTTPException(400, "Chiến dịch / cơ hội không hợp lệ.")
    if ch_id not in (None, ""):
        ch = s.get(CoHoi, int(ch_id))
        if not ch or ch.cong_ty_id != ct or ch.xoa_luc is not None or ch.khach_id != kid:
            raise HTTPException(400, "Cơ hội không hợp lệ (phải là cơ hội của chính khách này).")
        o["co_hoi_id"], cd_id = ch.id, ch.chien_dich_id
    o["chien_dich_id"] = None
    if cd_id not in (None, ""):
        cdo = s.get(ChienDich, int(cd_id))
        if not cdo or cdo.cong_ty_id != ct:
            raise HTTPException(400, "Chiến dịch không hợp lệ.")
        o["chien_dich_id"] = cdo.id
    cu_dong = {x.id: x for x in DH.dong_cua(s, "bao_gia", cu.id)} if cu else None
    dong = DH.chuan_dong(s, ct, d["dong"] if "dong" in d else [dict(DH.dong_dict(x), id=x.id) for x in cu_dong.values()], cu_dong)
    vat = DH._so(g("vat"), "VAT", 0, 100)
    kq = DH.tinh(dong, g("ck_kieu", "d"), g("ck_gia_tri", 0), vat, g("phi_van_chuyen", 0), g("phi_lap_dat", 0))
    for f in ("tien_hang", "ck_kieu", "ck_gia_tri", "ck_tien", "vat_tien", "phi_van_chuyen", "phi_lap_dat", "tong_cong"):
        o[f] = kq[f]
    o["vat"] = vat or None
    for x, t in zip(dong, kq["dong"]):
        x.update(t)
    return o, dong


def _tom_tat(bg: BaoGia) -> dict:
    return {f: getattr(bg, f) for f in ("ma", "lan", "khach_id", "ngay_tao", "ngay_het_han", "nguoi_thuc_hien_id", "tieu_de", "tien_hang", "ck_tien",
                                        "vat_tien", "phi_van_chuyen", "phi_lap_dat", "tong_cong", "trang_thai")}


def tao(s: Session, nd: NguoiDangDung, d: dict) -> BaoGia:
    nd.can("bao_gia", Q.TH, "Nhóm quyền của bạn không được thêm báo giá.")
    o, dong = _chuan(s, nd, d, None)
    dung_duyet = DH.quy_trinh(s, nd.cong_ty_id)["dung_duyet_bao_gia"]
    bg = BaoGia(cong_ty_id=nd.cong_ty_id, ma=_ma_moi(s, nd.cong_ty_id), tao_boi_id=nd.nguoi.id, trang_thai="cho_duyet" if dung_duyet else "da_duyet", **o)
    if not dung_duyet:
        bg.duyet_luc = bay_gio()
    s.add(bg)
    s.flush()
    DH.ghi_dong(s, bg.cong_ty_id, "bao_gia", bg.id, dong)
    DH.he_thong(s, bg, nd, "Tạo báo giá", "bao_gia")
    K._he_thong(s, s.get(KhachHang, bg.khach_id), nd, f"Báo giá {bg.ma} (lần {bg.lan}) — {bg.tong_cong:,}đ".replace(",", "."))
    K.ghi_nhat_ky(s, nd, "bao_gia", bg.id, "tao", sau=_tom_tat(bg))
    s.flush()
    return bg


def sua(s: Session, nd: NguoiDangDung, bg: BaoGia, d: dict) -> BaoGia:
    if bg.xoa_luc is not None:
        raise HTTPException(400, "Báo giá đã xoá — khôi phục rồi mới sửa.")
    if not _duoc(s, nd, bg, Q.S):
        raise HTTPException(403, "Bạn không có quyền sửa báo giá này.")
    if bg.trang_thai == "da_duyet" and DH.quy_trinh(s, nd.cong_ty_id)["khoa_sua_bg_duyet"]:
        raise HTTPException(400, "Báo giá đã duyệt — Cài đặt đang không cho sửa báo giá đã duyệt.")
    truoc = _tom_tat(bg)
    o, dong = _chuan(s, nd, d, bg)
    for f, v in o.items():
        setattr(bg, f, v)
    bg.sua_luc = bay_gio()
    DH.ghi_dong(s, bg.cong_ty_id, "bao_gia", bg.id, dong)
    s.flush()
    sau = _tom_tat(bg)
    doi = {f for f in sau if sau[f] != truoc[f]}
    K.ghi_nhat_ky(s, nd, "bao_gia", bg.id, "sua", truoc={f: truoc[f] for f in doi}, sau={f: sau[f] for f in doi} | {"dong_sp": len(dong)})
    return bg


def duyet(s: Session, nd: NguoiDangDung, bg: BaoGia) -> BaoGia:
    s.refresh(bg, with_for_update=True)  # 10/12/2026: nhiều người bấm Duyệt cùng lúc -> chỉ 1 lần ghi (đỡ nhật ký lặp)
    if bg.xoa_luc is not None or bg.trang_thai != "cho_duyet":
        raise HTTPException(400, "Báo giá không ở trạng thái Chờ duyệt.")
    if not _duoc(s, nd, bg, Q.D):
        raise HTTPException(403, "Bạn không có quyền duyệt báo giá.")
    if DH.tu_duyet_bi_cam(s, nd, bg.tao_boi_id, bg.nguoi_thuc_hien_id):
        raise HTTPException(403, "Cài đặt không cho người tạo / người thực hiện tự duyệt — nhờ người khác duyệt.")
    bg.trang_thai, bg.duyet_boi_id, bg.duyet_luc = "da_duyet", nd.nguoi.id, bay_gio()
    DH.he_thong(s, bg, nd, "Duyệt báo giá", "bao_gia")
    K.ghi_nhat_ky(s, nd, "bao_gia", bg.id, "duyet", truoc={"trang_thai": "cho_duyet"}, sau={"trang_thai": "da_duyet"})
    return bg


def xoa(s: Session, nd: NguoiDangDung, bg: BaoGia):
    if not _duoc(s, nd, bg, Q.X):
        raise HTTPException(403, "Bạn không có quyền xoá báo giá này.")
    bg.xoa_luc = bay_gio()
    K.ghi_nhat_ky(s, nd, "bao_gia", bg.id, "xoa", truoc=_tom_tat(bg))


def khoi_phuc(s: Session, nd: NguoiDangDung, bg: BaoGia):
    if bg.xoa_luc is None:
        return
    if not _duoc(s, nd, bg, Q.X):
        raise HTTPException(403, "Bạn không có quyền khôi phục báo giá này.")
    bg.xoa_luc = None
    K.ghi_nhat_ky(s, nd, "bao_gia", bg.id, "khoi_phuc")


def gan_don(s: Session, nd: NguoiDangDung, bid, dh: DonHang):
    """Đơn tạo từ báo giá: kiểm báo giá (xem được, cùng khách, đã duyệt) rồi ghi "Đã tạo đơn hàng"."""
    try:
        bg = lay(s, nd, int(bid))
    except (TypeError, ValueError):
        raise HTTPException(400, "Báo giá không hợp lệ.")
    if bg.khach_id != dh.khach_id:
        raise HTTPException(400, "Báo giá của khách khác — không gắn vào đơn này được.")
    if bg.trang_thai != "da_duyet":
        raise HTTPException(400, "Báo giá chưa được duyệt — chưa tạo đơn được.")
    cu = don_con(s, bg)
    if cu is not None and cu.id != dh.id:
        raise HTTPException(409, f"Báo giá này đã tạo đơn {cu.ma} — muốn tạo lại thì hủy đơn đó trước.")
    bg.don_id = dh.id
    dh.bao_gia_id = bg.id
    DH.he_thong(s, bg, nd, f"Tạo đơn hàng {dh.ma} từ báo giá này", "bao_gia")
    DH.he_thong(s, dh, nd, f"Tạo từ báo giá {bg.ma} (lần {bg.lan})")


def bg_dict(s: Session, nd: NguoiDangDung, bg: BaoGia, khach: dict | None = None, day_du: bool = False) -> dict:
    d = {"id": bg.id, "ma": bg.ma, "lan": bg.lan, "khach_id": bg.khach_id, "ngay_tao": bg.ngay_tao.isoformat(),
         "ngay_het_han": bg.ngay_het_han.isoformat() if bg.ngay_het_han else None, "het_han": bool(bg.ngay_het_han and bg.ngay_het_han < DH.hom_nay()),
         "nguoi_thuc_hien_id": bg.nguoi_thuc_hien_id, "tieu_de": bg.tieu_de, "tong_cong": bg.tong_cong, "trang_thai": bg.trang_thai,
         "don_id": bg.don_id, "da_xoa": bg.xoa_luc is not None, "tao_boi_id": bg.tao_boi_id, "tao_luc": CV._iso(bg.tao_luc)}
    if khach is not None:
        d["khach"] = khach
    if day_du:
        ln = nd.co("loi_nhuan_don")
        dong = DH.dong_cua(s, "bao_gia", bg.id)
        d.update({f: getattr(bg, f) for f in ("mo_ta", "hinh_thuc_tt_id", "chien_dich_id", "co_hoi_id", "tien_hang", "ck_kieu", "ck_gia_tri", "ck_tien", "vat",
                                              "vat_tien", "phi_van_chuyen", "phi_lap_dat", "dieu_khoan", "ghi_chu", "duyet_boi_id")})
        d.update({"duyet_luc": CV._iso(bg.duyet_luc), "sua_luc": CV._iso(bg.sua_luc), "dong": [dict(DH.dong_dict(x, ln), id=x.id) for x in dong],
                  "quyen": quyen_tren(s, nd, bg)})
        if bg.don_id:
            dh = s.get(DonHang, bg.don_id)
            d["don"] = {"id": dh.id, "ma": dh.ma, "trang_thai": dh.trang_thai}
        if bg.chien_dich_id:
            cd = s.get(ChienDich, bg.chien_dich_id)
            d["chien_dich"] = {"id": cd.id, "ma": cd.ma, "ten": cd.ten}
        if bg.co_hoi_id:
            ch = s.get(CoHoi, bg.co_hoi_id)
            d["co_hoi"] = {"id": ch.id, "ten": ch.ten}
        if ln:
            von = sum(DH._tron(x.gia_mua * x.so_luong) for x in dong)
            dt = sum(x.thanh_tien - x.vat_tien for x in dong) - bg.ck_tien
            d["loi_nhuan"] = {"gia_von": von, "doanh_thu": dt, "loi_nhuan": dt - von}
    return d


TAB = ("tat_ca", "cho_duyet", "da_duyet", "da_tao_don", "chua_tao_don", "da_xoa")


def _dk_tab(tab: str) -> list:
    if tab == "da_xoa":
        return [BaoGia.xoa_luc.is_not(None)]
    co_ban = [BaoGia.xoa_luc.is_(None)]
    if tab in ("cho_duyet", "da_duyet"):
        return co_ban + [BaoGia.trang_thai == tab]
    if tab == "da_tao_don":
        return co_ban + [BaoGia.don_id.is_not(None)]
    if tab == "chua_tao_don":
        return co_ban + [BaoGia.don_id.is_(None)]
    return co_ban


def danh_sach(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    dk = dieu_kien_xem(s, nd, ca_da_xoa=True)
    q = str(L.get("q") or "").strip()
    if q:
        mau = f"%{q}%"
        kh = select(KhachHang.id).where(KhachHang.cong_ty_id == nd.cong_ty_id, or_(KhachHang.ten.ilike(mau), KhachHang.sdt.ilike(mau), KhachHang.ma_kh.ilike(mau)))
        dk.append(or_(BaoGia.ma.ilike(mau), BaoGia.tieu_de.ilike(mau), BaoGia.khach_id.in_(kh)))
    for f, cot in (("nguoi_thuc_hien_id", BaoGia.nguoi_thuc_hien_id), ("khach_id", BaoGia.khach_id)):
        if str(L.get(f) or "").isdigit():
            dk.append(cot == int(L[f]))
    if L.get("tu"):
        dk.append(BaoGia.ngay_tao >= DH._ngay(L["tu"], "từ ngày"))
    if L.get("den"):
        dk.append(BaoGia.ngay_tao <= DH._ngay(L["den"], "đến ngày"))
    tab = L.get("tab") if L.get("tab") in TAB else "tat_ca"
    dem = {t: s.scalar(select(func.count()).select_from(BaoGia).where(*dk, *_dk_tab(t))) for t in TAB}
    dk_tab = dk + _dk_tab(tab)
    tong = s.execute(select(func.count(), func.coalesce(func.sum(BaoGia.tong_cong), 0)).select_from(BaoGia).where(*dk_tab)).one()
    so_dong = max(1, min(500, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    ds = s.scalars(select(BaoGia).where(*dk_tab).order_by(BaoGia.tao_luc.desc(), BaoGia.id.desc()).offset((trang - 1) * so_dong).limit(so_dong)).all()
    kh = DH._khach_gon(s, {x.khach_id for x in ds})
    return {"bao_gia": [bg_dict(s, nd, x, kh.get(x.khach_id)) for x in ds], "tong": tong[0], "tong_tien": int(tong[1]), "trang": trang,
            "so_dong": so_dong, "dem": dem}


def chua_thanh_don(s: Session, ct: int, khach_id: int, so_ngay: int) -> bool:
    """4E (luật nhắc): khách có báo giá (đã duyệt, chưa xoá) quá so_ngay ngày mà chưa thành đơn."""
    moc = DH.hom_nay() - timedelta(days=so_ngay)
    return (s.scalar(select(func.count()).select_from(BaoGia).where(BaoGia.cong_ty_id == ct, BaoGia.khach_id == khach_id, BaoGia.xoa_luc.is_(None),
                                                                     BaoGia.don_id.is_(None), BaoGia.ngay_tao <= moc)) or 0) > 0
