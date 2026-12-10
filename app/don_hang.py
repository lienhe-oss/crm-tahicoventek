"""Đơn hàng bán — 08/12/2026 Lượt 4B (DAC_TA_LUOT_4.md mục 4B; khảo sát quản trị lượt 4 mục 4.3–4.5).

Tiền: đồng, số nguyên. MỌI phép tính tiền ở đây (giao diện chỉ xem trước):
- Dòng: gốc = SL × đơn giá; CK dòng (% hoặc đồng, không quá gốc); VAT dòng % trên phần sau CK; thành tiền = gốc − CK + VAT.
- Tiền hàng = Σ thành tiền. Tổng cộng = tiền hàng − CK đơn + VAT đơn (% trên tiền hàng sau CK đơn) + phí vận chuyển + phí lắp đặt.
- Kỳ thanh toán: tổng các kỳ = tổng cộng (nhập % thì máy tự ra số tiền, số lẻ dồn vào kỳ cuối). Không nhập kỳ = 1 kỳ 100%.

Trạng thái: cho_duyet → da_duyet → hoan_thanh; da_huy. Cài đặt "Dùng duyệt đơn hàng" tắt: đơn tạo xong là Đã duyệt.
Quyền "Đơn hàng bán" (T Th S X D TT A) + "Đơn hàng bán của phòng ban trực thuộc" (T S X):
- Xem: Xem tất cả -> mọi đơn; không: đơn mình thực hiện / mình tạo (+ đơn người trong phòng mình & phòng con nếu có ô phòng ban).
- Sửa / Huỷ (Xoá): ô Sửa / Xoá + đơn trong phạm vi đó. Duyệt / Thanh toán: ô Duyệt / Thanh toán + đơn mình xem được.
- "Người tạo không được tự duyệt" (Cài đặt, mặc định tắt): người tạo / người thực hiện không duyệt đơn của chính mình.
Đơn do hệ thống tạo (web / sàn, sau này): tao_boi_id = None -> hiện "Hệ thống", không đứng tên giám đốc.
"""
import math
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import (CHINH, ChienDich, CoHoi, CongTy, DonHang, DongBan, HinhThucTT, KhachHang, KyThanhToan, NguoiDung, NguonDon, NhatKy,
                     SanPham, ThanhVien, TraoDoiBan, bay_gio)
from .san_pham import TIEN_TOI_DA, tien

TRANG_THAI = {"cho_duyet": "Chờ duyệt", "da_duyet": "Đã duyệt", "hoan_thanh": "Đã hoàn thành", "da_huy": "Đã hủy"}
QUY_TRINH_MAC_DINH = {"dung_duyet_don": True, "dung_duyet_bao_gia": False, "khoa_sua_don_duyet": False, "khoa_sua_bg_duyet": False,
                      "cam_tu_duyet": False}
TEN_QUY_TRINH = {"dung_duyet_don": "Dùng duyệt đơn hàng", "dung_duyet_bao_gia": "Dùng duyệt báo giá",
                 "khoa_sua_don_duyet": "Không cho sửa đơn đã duyệt", "khoa_sua_bg_duyet": "Không cho sửa báo giá đã duyệt",
                 "cam_tu_duyet": "Người tạo không được tự duyệt"}
TOI_DA_DONG = 300


def _tron(x: float) -> int:
    """Làm tròn tiền .5 lên (round() của Python làm tròn về số chẵn -> lệch 1đ so với xem trước trên giao diện)."""
    return int(math.floor(x + 0.5))


TOI_DA_KY = 24


# ---------------------------------------------------------------- quy trình duyệt (Cài đặt)
def quy_trinh(s: Session, ct_id: int) -> dict:
    ct = s.get(CongTy, ct_id)
    return {**QUY_TRINH_MAC_DINH, **{k: bool(v) for k, v in (ct.cau_hinh_ban or {}).items() if k in QUY_TRINH_MAC_DINH}}


def luu_quy_trinh(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    nd.can("cai_dat_crm", Q.S, "Chỉ bộ phận Quản trị (quyền Cài đặt CRM) đổi quy trình duyệt.")
    cu = quy_trinh(s, nd.cong_ty_id)
    moi = {k: bool(d[k]) if k in d else cu[k] for k in QUY_TRINH_MAC_DINH}
    ct = s.get(CongTy, nd.cong_ty_id)
    ct.cau_hinh_ban = moi
    doi = {k: moi[k] for k in moi if moi[k] != cu[k]}
    if doi:
        K.ghi_nhat_ky(s, nd, "quy_trinh_ban", ct.id, "sua", truoc={k: cu[k] for k in doi}, sau=doi)
    return moi


# ---------------------------------------------------------------- phạm vi
def _phong(s: Session, nd: NguoiDangDung) -> list[int]:
    return Q.nguoi_phong_truc_thuoc(s, nd.thanh_vien) if nd.thanh_vien else [nd.nguoi.id]


def dieu_kien_xem(s: Session, nd: NguoiDangDung) -> list:
    nd.can("don_hang", Q.T, "Nhóm quyền của bạn chưa được vào Đơn hàng bán.")
    co_ban = [DonHang.cong_ty_id == nd.cong_ty_id]
    if nd.co("don_hang", Q.A):
        return co_ban
    toi = nd.nguoi.id
    hoac = [DonHang.nguoi_thuc_hien_id == toi, DonHang.tao_boi_id == toi]
    if nd.co("don_hang_phong_ban", Q.T):
        hoac.append(DonHang.nguoi_thuc_hien_id.in_(_phong(s, nd)))
    return co_ban + [or_(*hoac)]


def lay(s: Session, nd: NguoiDangDung, did: int) -> DonHang:
    dh = s.scalar(select(DonHang).where(DonHang.id == did, *dieu_kien_xem(s, nd)))
    if not dh:
        raise HTTPException(404, "Không tìm thấy đơn hàng (hoặc bạn không có quyền xem).")
    return dh


def _duoc(s: Session, nd: NguoiDangDung, dh: DonHang, cot: str) -> bool:
    """cot = S / X: trong phạm vi của mình (+ phòng ban nếu có ô tương ứng). D / TT: đơn mình xem được."""
    if not nd.co("don_hang", cot):
        return False
    toi = nd.nguoi.id
    if nd.co("don_hang", Q.A) or toi in (dh.nguoi_thuc_hien_id, dh.tao_boi_id):
        return True
    cot_pb = cot if cot in (Q.S, Q.X) else Q.T
    return nd.co("don_hang_phong_ban", cot_pb) and dh.nguoi_thuc_hien_id in _phong(s, nd)


def tu_duyet_bi_cam(s: Session, nd: NguoiDangDung, tao_boi_id, thuc_hien_id) -> bool:
    return quy_trinh(s, nd.cong_ty_id)["cam_tu_duyet"] and nd.nguoi.id in (tao_boi_id, thuc_hien_id)


def quyen_tren(s: Session, nd: NguoiDangDung, dh: DonHang) -> dict:
    qt = quy_trinh(s, nd.cong_ty_id)
    mo = dh.trang_thai in ("cho_duyet", "da_duyet")
    return {
        "sua": mo and _duoc(s, nd, dh, Q.S) and not (dh.trang_thai == "da_duyet" and qt["khoa_sua_don_duyet"]),
        "huy": mo and _duoc(s, nd, dh, Q.X),
        "duyet": dh.trang_thai == "cho_duyet" and _duoc(s, nd, dh, Q.D) and not tu_duyet_bi_cam(s, nd, dh.tao_boi_id, dh.nguoi_thuc_hien_id),
        "hoan_thanh": dh.trang_thai == "da_duyet" and (_duoc(s, nd, dh, Q.D) or _duoc(s, nd, dh, Q.S)),
        "thanh_toan": dh.trang_thai in ("da_duyet", "hoan_thanh") and dh.da_thu < dh.tong_cong and _duoc(s, nd, dh, Q.TT),
        "sao_chep": nd.co("don_hang", Q.TH),
        "huy_phieu": _duoc(s, nd, dh, Q.TT),  # 4C
    }


# ---------------------------------------------------------------- đọc số
def _so(v, ten: str, nho: float, lon: float, mac_dinh=None):
    if v in (None, ""):
        return mac_dinh
    try:
        n = float(str(v).replace(",", ".")) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} phải là số.")
    if n != n or not nho <= n <= lon:
        raise HTTPException(400, f"{ten} phải từ {nho:g} đến {lon:g}.")
    return n


def _ngay(v, ten: str, bat_buoc: bool = False) -> date | None:
    if v in (None, ""):
        if bat_buoc:
            raise HTTPException(400, f"Chưa nhập {ten}.")
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        raise HTTPException(400, f"{ten} không đúng dạng ngày (YYYY-MM-DD).")


def hom_nay() -> date:
    return datetime.now(CV.GIO_VN).date()


def _ck(kieu: str, gt, goc: int, ten: str) -> tuple[str, float, int]:
    kieu = "pt" if kieu == "pt" else "d"
    if kieu == "pt":
        g = _so(gt, f"Chiết khấu % {ten}", 0, 100, 0)
        return kieu, g, _tron(goc * g / 100)
    g = tien(gt, f"Chiết khấu {ten}")
    if g > goc:
        raise HTTPException(400, f"Chiết khấu {ten} ({g:,}đ) lớn hơn số tiền ({goc:,}đ).".replace(",", "."))
    return kieu, g, g


# ---------------------------------------------------------------- tính tiền (dùng chung đơn hàng + báo giá)
def tinh(dong: list[dict], ck_kieu="d", ck_gia_tri=0, vat=None, phi_van_chuyen=0, phi_lap_dat=0) -> dict:
    """dong: [{so_luong, don_gia, ck_kieu, ck_gia_tri, vat}] (đã chuẩn hoá). Trả số liệu từng dòng + tổng."""
    ra, tien_hang, truoc_vat = [], 0, 0
    for i, x in enumerate(dong, 1):
        goc = _tron(x["so_luong"] * x["don_gia"])
        k, g, ck = _ck(x.get("ck_kieu"), x.get("ck_gia_tri"), goc, f"dòng {i}")
        v = x.get("vat")
        vt = _tron((goc - ck) * v / 100) if v else 0
        tt = goc - ck + vt
        ra.append({"ck_kieu": k, "ck_gia_tri": g, "ck_tien": ck, "vat_tien": vt, "thanh_tien": tt})
        tien_hang += tt
        truoc_vat += goc - ck
    k, g, ck = _ck(ck_kieu, ck_gia_tri, tien_hang, "đơn")
    vt = _tron((tien_hang - ck) * vat / 100) if vat else 0
    pvc, pld = tien(phi_van_chuyen, "Phí vận chuyển"), tien(phi_lap_dat, "Phí lắp đặt")
    tong = tien_hang - ck + vt + pvc + pld
    if tong > TIEN_TOI_DA:
        raise HTTPException(400, "Tổng cộng quá lớn.")
    return {"dong": ra, "tien_hang": tien_hang, "truoc_vat": truoc_vat, "ck_kieu": k, "ck_gia_tri": g, "ck_tien": ck, "vat": vat, "vat_tien": vt,
            "phi_van_chuyen": pvc, "phi_lap_dat": pld, "tong_cong": tong}


def chuan_dong(s: Session, ct_id: int, ds, cu: dict[int, DongBan] | None = None) -> list[dict]:
    """Chuẩn hoá danh sách dòng sản phẩm. Có san_pham_id: lấy mã / tên / đơn vị / giá lẻ / VAT mặc định từ sản phẩm; chụp giá mua."""
    if not isinstance(ds, list) or not ds:
        raise HTTPException(400, "Chưa có sản phẩm nào.")
    if len(ds) > TOI_DA_DONG:
        raise HTTPException(400, f"Tối đa {TOI_DA_DONG} dòng sản phẩm.")
    ids = {int(x["san_pham_id"]) for x in ds if isinstance(x, dict) and str(x.get("san_pham_id") or "").isdigit()}
    sps = {p.id: p for p in s.scalars(select(SanPham).where(SanPham.cong_ty_id == ct_id, SanPham.id.in_(ids or {0})))}
    from .models import DonViTinh
    dv = dict(s.execute(select(DonViTinh.id, DonViTinh.ten).where(DonViTinh.cong_ty_id == ct_id)).all())
    ra = []
    for i, x in enumerate(ds, 1):
        if not isinstance(x, dict):
            raise HTTPException(400, f"Dòng {i} không hợp lệ.")
        sp = None
        if x.get("san_pham_id") not in (None, ""):
            try:
                sp = sps.get(int(x["san_pham_id"]))
            except (TypeError, ValueError):
                sp = None
            if sp is None:
                raise HTTPException(400, f"Dòng {i}: sản phẩm không tồn tại.")
        ten = str(x.get("ten") or (sp.ten if sp else "")).strip()[:255]
        if not ten:
            raise HTTPException(400, f"Dòng {i}: chưa có tên sản phẩm.")
        sl = _so(x.get("so_luong"), f"Số lượng dòng {i}", 0, 1e9, 1)
        if sl <= 0:
            raise HTTPException(400, f"Dòng {i}: số lượng phải lớn hơn 0.")
        don_gia = tien(x["don_gia"], f"Đơn giá dòng {i}") if x.get("don_gia") not in (None, "") else (sp.gia_le if sp else 0)
        vat = _so(x.get("vat"), f"VAT dòng {i}", 0, 100) if "vat" in x else (sp.vat if sp else None)
        cu_dong = (cu or {}).get(x.get("id")) if isinstance(x.get("id"), int) else None
        if sp is not None and sp.xoa_luc is not None and not (cu_dong is not None and cu_dong.san_pham_id == sp.id):
            raise HTTPException(400, f"Dòng {i}: sản phẩm {sp.ma} đã bị xoá.")
        gia_mua = cu_dong.gia_mua if cu_dong is not None and cu_dong.san_pham_id == (sp.id if sp else None) else (sp.gia_mua if sp else 0)
        ra.append({"san_pham_id": sp.id if sp else None, "ma": str(x.get("ma") or (sp.ma if sp else ""))[:60], "ten": ten,
                   "don_vi": str(x.get("don_vi") or (dv.get(sp.don_vi_id, "") if sp else ""))[:60], "so_luong": round(sl, 3), "don_gia": don_gia,
                   "ck_kieu": "d" if x.get("ck_kieu") == "d" else "pt", "ck_gia_tri": x.get("ck_gia_tri") or 0, "vat": vat or None,
                   "gia_mua": gia_mua or 0, "ghi_chu": str(x.get("ghi_chu") or "")[:500]})
    return ra


def chia_ky(ds, tong: int) -> list[dict]:
    """Kỳ thanh toán -> [{noi_dung, phan_tram, so_tien, han}], tổng = tong."""
    if not ds:
        return [{"noi_dung": "Thanh toán 1 lần", "phan_tram": 100.0, "so_tien": tong, "han": None}]
    if not isinstance(ds, list) or len(ds) > TOI_DA_KY:
        raise HTTPException(400, f"Tối đa {TOI_DA_KY} kỳ thanh toán.")
    ra = []
    for i, x in enumerate(ds, 1):
        if not isinstance(x, dict):
            raise HTTPException(400, f"Kỳ {i} không hợp lệ.")
        pt = _so(x.get("phan_tram"), f"% kỳ {i}", 0, 100)
        st = _tron(tong * pt / 100) if pt is not None else tien(x.get("so_tien"), f"Số tiền kỳ {i}")
        ra.append({"noi_dung": str(x.get("noi_dung") or f"Kỳ {i}").strip()[:255], "phan_tram": pt, "so_tien": st, "han": _ngay(x.get("han"), f"hạn kỳ {i}")})
    if all(x["phan_tram"] is not None for x in ra) and abs(sum(x["phan_tram"] for x in ra) - 100) < 1e-6:
        ra[-1]["so_tien"] += tong - sum(x["so_tien"] for x in ra)  # số lẻ do làm tròn dồn vào kỳ cuối
    tong_ky = sum(x["so_tien"] for x in ra)
    if tong_ky != tong:
        raise HTTPException(400, f"Tổng các kỳ thanh toán ({tong_ky:,}đ) phải bằng tổng cộng đơn ({tong:,}đ).".replace(",", "."))
    return ra


# ---------------------------------------------------------------- chuẩn hoá đơn
def _danh_muc(s: Session, ct: int, bang, v, ten: str, bat_buoc: bool, cu=None):
    if v in (None, ""):
        if bat_buoc:
            raise HTTPException(400, f"Chưa chọn {ten}.")
        return None
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    o = s.get(bang, v)
    if not o or o.cong_ty_id != ct or (o.an and v != cu):
        raise HTTPException(400, f"{ten} không hợp lệ (hoặc đã ẩn).")
    return v


def _nguoi_thuc_hien(s: Session, nd: NguoiDangDung, v, cu, dong: str = "don_hang") -> int:
    """dong = "don_hang" / "bao_gia": quyền dùng để xét chọn người khác."""
    if v in (None, ""):
        raise HTTPException(400, "Chưa chọn người thực hiện.")
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, "Người thực hiện không hợp lệ.")
    if v == cu:
        return v
    tv = s.scalar(select(ThanhVien).where(ThanhVien.cong_ty_id == nd.cong_ty_id, ThanhVien.nguoi_dung_id == v))
    if not tv or not tv.dang_dung:
        raise HTTPException(400, "Người thực hiện không thuộc công ty hoặc đã nghỉ.")
    if v != nd.nguoi.id and not nd.co(dong, Q.A) and not (nd.co(dong + "_phong_ban", Q.T) and v in _phong(s, nd)):
        raise HTTPException(403, "Bạn chỉ chọn được chính mình (hoặc người trong phòng ban mình quản lý) làm người thực hiện.")
    return v


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: DonHang | None) -> tuple[dict, list[dict], list[dict], dict]:
    ct = nd.cong_ty_id
    g = (lambda f, md=None: d[f] if f in d else (getattr(cu, f) if cu is not None else md))
    o: dict = {}
    kid = g("khach_id")
    try:
        kid = int(kid)
    except (TypeError, ValueError):
        raise HTTPException(400, "Chưa chọn khách hàng.")
    if cu is None or kid != cu.khach_id:
        k = K.lay_khach(s, nd, kid)
        if k.trang_thai != CHINH:
            raise HTTPException(400, "Khách trong Hộp chờ (chưa có SĐT) chưa lên đơn được — bổ sung SĐT trước.")
    o["khach_id"] = kid
    o["ngay_dat"] = _ngay(g("ngay_dat"), "ngày đặt") or hom_nay()
    o["nguoi_thuc_hien_id"] = _nguoi_thuc_hien(s, nd, g("nguoi_thuc_hien_id", nd.nguoi.id), cu.nguoi_thuc_hien_id if cu else None)
    o["nguon_don_id"] = _danh_muc(s, ct, NguonDon, g("nguon_don_id"), "nguồn đơn hàng", True, cu.nguon_don_id if cu else None)
    o["hinh_thuc_tt_id"] = _danh_muc(s, ct, HinhThucTT, g("hinh_thuc_tt_id"), "phương thức thanh toán", True, cu.hinh_thuc_tt_id if cu else None)
    o["ma_van_don"] = str(g("ma_van_don", "") or "").strip()[:80]
    o["dia_chi_giao"] = str(g("dia_chi_giao", "") or "").strip()[:500]
    o["dieu_khoan"] = str(g("dieu_khoan", "") or "")[:20000]
    o["ghi_chu"] = str(g("ghi_chu", "") or "")[:20000]
    cd_id, ch_id = g("chien_dich_id"), g("co_hoi_id")
    o["co_hoi_id"] = None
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
    cu_dong = {x.id: x for x in dong_cua(s, "don", cu.id)} if cu else None
    dong = chuan_dong(s, ct, d["dong"] if "dong" in d else [dict(dong_dict(x), id=x.id) for x in cu_dong.values()], cu_dong)
    vat = _so(g("vat"), "VAT đơn", 0, 100)
    kq = tinh(dong, g("ck_kieu", "d"), g("ck_gia_tri", 0), vat, g("phi_van_chuyen", 0), g("phi_lap_dat", 0))
    for f in ("tien_hang", "ck_kieu", "ck_gia_tri", "ck_tien", "vat_tien", "phi_van_chuyen", "phi_lap_dat", "tong_cong"):
        o[f] = kq[f]
    o["vat"] = vat or None
    for x, t in zip(dong, kq["dong"]):
        x.update(t)
    if "ky" in d:
        ky = chia_ky(d["ky"], kq["tong_cong"])
    elif cu is not None:
        cu_ky = ky_cua(s, cu.id)
        ky = chia_ky([{"noi_dung": x.noi_dung, "phan_tram": x.phan_tram, "so_tien": x.so_tien, "han": x.han.isoformat() if x.han else None} for x in cu_ky]
                     if not (len(cu_ky) == 1 and cu_ky[0].phan_tram == 100) else [], kq["tong_cong"])
    else:
        ky = chia_ky([], kq["tong_cong"])
    return o, dong, ky, kq


def dong_cua(s: Session, loai: str, cha_id: int) -> list[DongBan]:
    return list(s.scalars(select(DongBan).where(DongBan.loai == loai, DongBan.cha_id == cha_id).order_by(DongBan.thu_tu, DongBan.id)))


def ky_cua(s: Session, don_id: int) -> list[KyThanhToan]:
    return list(s.scalars(select(KyThanhToan).where(KyThanhToan.don_id == don_id).order_by(KyThanhToan.thu_tu, KyThanhToan.id)))


def ghi_dong(s: Session, ct: int, loai: str, cha_id: int, dong: list[dict]):
    for x in dong_cua(s, loai, cha_id):
        s.delete(x)
    s.flush()
    for i, x in enumerate(dong):
        s.add(DongBan(cong_ty_id=ct, loai=loai, cha_id=cha_id, thu_tu=i, **{k: v for k, v in x.items() if k != "id"}))


def _ghi_ky(s: Session, dh: DonHang, ky: list[dict]):
    for x in ky_cua(s, dh.id):
        s.delete(x)
    s.flush()
    for i, x in enumerate(ky):
        s.add(KyThanhToan(cong_ty_id=dh.cong_ty_id, don_id=dh.id, thu_tu=i, **x))


def _ma_moi(s: Session, ct: int) -> str:
    from sqlalchemy import update
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_dh=func.coalesce(CongTy.so_dem_dh, 0) + 1))
    c = s.get(CongTy, ct)
    s.refresh(c)
    return f"DH/{hom_nay().year}/{c.so_dem_dh:06d}"


def he_thong(s: Session, dh: DonHang, nd: NguoiDangDung | None, noi_dung: str, loai_cha: str = "don"):
    s.add(TraoDoiBan(cong_ty_id=dh.cong_ty_id, loai_cha=loai_cha, cha_id=dh.id, nguoi_dung_id=nd.nguoi.id if nd else None,
                     loai="he_thong", noi_dung=noi_dung))


def _tom_tat(dh: DonHang) -> dict:
    return {f: getattr(dh, f) for f in ("ma", "khach_id", "ngay_dat", "nguoi_thuc_hien_id", "nguon_don_id", "hinh_thuc_tt_id", "ma_van_don",
                                        "dia_chi_giao", "tien_hang", "ck_tien", "vat_tien", "phi_van_chuyen", "phi_lap_dat", "tong_cong", "trang_thai")}


# ---------------------------------------------------------------- tạo / sửa / duyệt / hoàn thành / huỷ
def tao(s: Session, nd: NguoiDangDung, d: dict) -> DonHang:
    nd.can("don_hang", Q.TH, "Nhóm quyền của bạn không được thêm đơn hàng.")
    o, dong, ky, _ = _chuan(s, nd, d, None)
    dung_duyet = quy_trinh(s, nd.cong_ty_id)["dung_duyet_don"]
    dh = DonHang(cong_ty_id=nd.cong_ty_id, ma=_ma_moi(s, nd.cong_ty_id), tao_boi_id=nd.nguoi.id,
                 trang_thai="cho_duyet" if dung_duyet else "da_duyet", **o)
    if not dung_duyet:
        dh.duyet_luc = bay_gio()
    s.add(dh)
    s.flush()
    if not dung_duyet:
        from . import thanh_toan as TT
        TT.ghi_hinh_thuc(s, dh, nd)
    ghi_dong(s, dh.cong_ty_id, "don", dh.id, dong)
    _ghi_ky(s, dh, ky)
    he_thong(s, dh, nd, "Tạo đơn hàng" + ("" if dung_duyet else " (không dùng duyệt đơn — tự Đã duyệt)"))
    if d.get("bao_gia_id") not in (None, ""):  # 4D: tạo từ báo giá
        from . import bao_gia as BG
        BG.gan_don(s, nd, d["bao_gia_id"], dh)
    if d.get("co_hoi_thanh_cong") and dh.co_hoi_id:  # 4E: nút "Thành công & tạo đơn hàng" ở cơ hội
        from . import co_hoi as CH
        ch = CH.lay(s, nd, dh.co_hoi_id)
        if ch.ket_qua == "thanh_cong":
            raise HTTPException(400, "Cơ hội này đã thành công rồi — tạo đơn thường (không đánh dấu thành công lại).")
        CH.ket_qua(s, nd, ch, {"ket_qua": "thanh_cong", "so_tien": dh.tong_cong})
        he_thong(s, dh, nd, f"Cơ hội \"{ch.ten}\" → Thành công theo đơn này")
    k = s.get(KhachHang, dh.khach_id)
    K._he_thong(s, k, nd, f"Tạo đơn hàng {dh.ma} — {dh.tong_cong:,}đ".replace(",", "."))
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "tao", sau=_tom_tat(dh))
    s.flush()
    return dh


def sua(s: Session, nd: NguoiDangDung, dh: DonHang, d: dict) -> DonHang:
    khoa_don(s, dh)
    if dh.trang_thai not in ("cho_duyet", "da_duyet"):
        raise HTTPException(400, f"Đơn {TRANG_THAI[dh.trang_thai].lower()} — không sửa được.")
    if not _duoc(s, nd, dh, Q.S):
        raise HTTPException(403, "Bạn không có quyền sửa đơn này.")
    if dh.trang_thai == "da_duyet" and quy_trinh(s, nd.cong_ty_id)["khoa_sua_don_duyet"]:
        raise HTTPException(400, "Đơn đã duyệt — Cài đặt đang không cho sửa đơn đã duyệt.")
    truoc = _tom_tat(dh)
    o, dong, ky, _ = _chuan(s, nd, d, dh)
    if o["tong_cong"] < (dh.da_thu or 0):
        raise HTTPException(400, f"Tổng cộng mới nhỏ hơn số đã thu ({dh.da_thu:,}đ) — huỷ bớt phiếu thu trước.".replace(",", "."))
    for f, v in o.items():
        setattr(dh, f, v)
    dh.sua_luc = bay_gio()
    ghi_dong(s, dh.cong_ty_id, "don", dh.id, dong)
    _ghi_ky(s, dh, ky)
    s.flush()
    from . import thanh_toan as TT
    TT.phan_bo_lai(s, dh)  # 4C: số đã thu chia lại vào kỳ mới
    sau = _tom_tat(dh)
    doi = {f for f in sau if sau[f] != truoc[f]}
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "sua", truoc={f: truoc[f] for f in doi}, sau={f: sau[f] for f in doi} | {"dong_sp": len(dong)})
    return dh


def khoa_don(s: Session, dh: DonHang) -> None:
    """10/12/2026 (kiểm thử KT-07): khoá dòng đơn rồi đọc lại bản mới nhất trước khi duyệt / thu tiền / sửa / huỷ.
    Không khoá thì 2 người bấm cùng lúc cùng thấy "còn thiếu 1.000.000đ" và cùng thu (PostgreSQL: 8 phiếu trên 1 đơn).
    Người đến sau chờ người trước xong, rồi thấy trạng thái / số đã thu MỚI -> bị chặn đúng như bấm lần 2. SQLite tự khoá cả CSDL nên không cần."""
    s.refresh(dh, with_for_update=True)


def duyet(s: Session, nd: NguoiDangDung, dh: DonHang) -> DonHang:
    khoa_don(s, dh)
    if dh.trang_thai != "cho_duyet":
        raise HTTPException(400, "Đơn không ở trạng thái Chờ duyệt.")
    if not _duoc(s, nd, dh, Q.D):
        raise HTTPException(403, "Bạn không có quyền duyệt đơn hàng.")
    if tu_duyet_bi_cam(s, nd, dh.tao_boi_id, dh.nguoi_thuc_hien_id):
        raise HTTPException(403, "Cài đặt không cho người tạo / người thực hiện tự duyệt đơn của mình — nhờ người khác duyệt.")
    dh.trang_thai, dh.duyet_boi_id, dh.duyet_luc = "da_duyet", nd.nguoi.id, bay_gio()
    from . import thanh_toan as TT
    TT.ghi_hinh_thuc(s, dh, nd)
    he_thong(s, dh, nd, "Duyệt đơn hàng")
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "duyet", truoc={"trang_thai": "cho_duyet"}, sau={"trang_thai": "da_duyet"})
    return dh


def hoan_thanh(s: Session, nd: NguoiDangDung, dh: DonHang) -> DonHang:
    khoa_don(s, dh)
    if dh.trang_thai != "da_duyet":
        raise HTTPException(400, "Chỉ đơn Đã duyệt mới chuyển Hoàn thành được.")
    if not (_duoc(s, nd, dh, Q.D) or _duoc(s, nd, dh, Q.S)):
        raise HTTPException(403, "Bạn không có quyền chuyển đơn này sang Hoàn thành.")
    dh.trang_thai, dh.hoan_thanh_boi_id, dh.hoan_thanh_luc = "hoan_thanh", nd.nguoi.id, bay_gio()
    he_thong(s, dh, nd, "Hoàn thành đơn hàng")
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "hoan_thanh", truoc={"trang_thai": "da_duyet"}, sau={"trang_thai": "hoan_thanh"})
    return dh


def huy(s: Session, nd: NguoiDangDung, dh: DonHang, ly_do: str) -> DonHang:
    khoa_don(s, dh)
    if dh.trang_thai not in ("cho_duyet", "da_duyet"):
        raise HTTPException(400, f"Đơn {TRANG_THAI[dh.trang_thai].lower()} — không hủy được.")
    if not _duoc(s, nd, dh, Q.X):
        raise HTTPException(403, "Bạn không có quyền hủy đơn này.")
    if (dh.da_thu or 0) > 0:
        raise HTTPException(409, "Đơn đã có phiếu thu — hủy phiếu thu trước rồi mới hủy đơn.")
    ly_do = (ly_do or "").strip()
    if not ly_do:
        raise HTTPException(400, "Nhập lý do hủy đơn.")
    cu = dh.trang_thai
    dh.trang_thai, dh.huy_boi_id, dh.huy_luc, dh.ly_do_huy = "da_huy", nd.nguoi.id, bay_gio(), ly_do[:2000]
    he_thong(s, dh, nd, f"Hủy đơn hàng — lý do: {ly_do[:500]}")
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "huy", truoc={"trang_thai": cu}, sau={"trang_thai": "da_huy", "ly_do_huy": dh.ly_do_huy})
    if dh.bao_gia_id:  # 08/12/2026: báo giá về "Chưa tạo đơn", tạo đơn lại được
        from .models import BaoGia
        bgo = s.get(BaoGia, dh.bao_gia_id)
        if bgo is not None and bgo.don_id == dh.id:
            bgo.don_id = None
            he_thong(s, bgo, nd, f"Đơn {dh.ma} tạo từ báo giá này đã bị hủy — báo giá về Chưa tạo đơn", "bao_gia")
    return dh


# ---------------------------------------------------------------- trao đổi / nhật ký
def them_trao_doi(s: Session, nd: NguoiDangDung, dh: DonHang, noi_dung: str, loai_cha: str = "don") -> TraoDoiBan:
    noi_dung = (noi_dung or "").strip()
    if not noi_dung:
        raise HTTPException(400, "Nội dung trống.")
    if len(noi_dung) > 20000:
        raise HTTPException(400, "Nội dung quá dài.")
    td = TraoDoiBan(cong_ty_id=dh.cong_ty_id, loai_cha=loai_cha, cha_id=dh.id, nguoi_dung_id=nd.nguoi.id, loai="ghi_chu", noi_dung=noi_dung)
    s.add(td)
    s.flush()
    return td


def ds_trao_doi(s: Session, ct: int, loai_cha: str, cha_id: int) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "loai": t.loai, "noi_dung": t.noi_dung, "nguoi": ten.get(t.nguoi_dung_id, "Hệ thống"), "nguoi_dung_id": t.nguoi_dung_id,
             "tao_luc": CV._iso(t.tao_luc)}
            for t in s.scalars(select(TraoDoiBan).where(TraoDoiBan.cong_ty_id == ct, TraoDoiBan.loai_cha == loai_cha, TraoDoiBan.cha_id == cha_id)
                               .order_by(TraoDoiBan.tao_luc.desc(), TraoDoiBan.id.desc()).limit(500))]


def nhat_ky(s: Session, ct: int, doi_tuong: str, did: int) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"hanh_dong": n.hanh_dong, "truoc": n.truoc, "sau": n.sau, "nguoi": ten.get(n.nguoi_dung_id, "Hệ thống"), "luc": CV._iso(n.luc)}
            for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == doi_tuong, NhatKy.doi_tuong_id == did, NhatKy.cong_ty_id == ct)
                               .order_by(NhatKy.luc.desc()).limit(300))]


# ---------------------------------------------------------------- xem
def dong_dict(x: DongBan, loi_nhuan: bool = False) -> dict:
    d = {f: getattr(x, f) for f in ("san_pham_id", "ma", "ten", "don_vi", "so_luong", "don_gia", "ck_kieu", "ck_gia_tri", "ck_tien", "vat",
                                    "vat_tien", "thanh_tien", "ghi_chu")}
    if loi_nhuan:
        d["gia_mua"] = x.gia_mua
    return d


def _khach_gon(s: Session, ids: set[int]) -> dict[int, dict]:
    return {k.id: {"id": k.id, "ma_kh": k.ma_kh, "ten": k.ten, "sdt": k.sdt, "dia_chi": k.dia_chi}
            for k in s.scalars(select(KhachHang).where(KhachHang.id.in_(ids or {0})))}


def tt_thanh_toan(dh: DonHang) -> str:
    if dh.trang_thai == "da_huy":
        return ""
    if dh.tong_cong > 0 and (dh.da_thu or 0) >= dh.tong_cong:
        return "du"
    return "mot_phan" if (dh.da_thu or 0) > 0 else "chua"


def dh_dict(s: Session, nd: NguoiDangDung, dh: DonHang, khach: dict | None = None, day_du: bool = False) -> dict:
    d = {"id": dh.id, "ma": dh.ma, "khach_id": dh.khach_id, "ngay_dat": dh.ngay_dat.isoformat(), "nguoi_thuc_hien_id": dh.nguoi_thuc_hien_id,
         "nguon_don_id": dh.nguon_don_id, "hinh_thuc_tt_id": dh.hinh_thuc_tt_id, "tong_cong": dh.tong_cong, "da_thu": dh.da_thu or 0,
         "con_lai": max(0, dh.tong_cong - (dh.da_thu or 0)) if dh.trang_thai != "da_huy" else 0, "trang_thai": dh.trang_thai,
         "tt_thanh_toan": tt_thanh_toan(dh), "hinh_thuc": dh.hinh_thuc, "tao_boi_id": dh.tao_boi_id, "tao_luc": CV._iso(dh.tao_luc), "ma_van_don": dh.ma_van_don}
    if khach is not None:
        d["khach"] = khach
    if day_du:
        ln = nd.co("loi_nhuan_don")
        dong = dong_cua(s, "don", dh.id)
        d.update({f: getattr(dh, f) for f in ("dia_chi_giao", "chien_dich_id", "co_hoi_id", "bao_gia_id", "tien_hang", "ck_kieu", "ck_gia_tri",
                                              "ck_tien", "vat", "vat_tien", "phi_van_chuyen", "phi_lap_dat", "dieu_khoan", "ghi_chu", "duyet_boi_id",
                                              "hoan_thanh_boi_id", "huy_boi_id", "ly_do_huy")})
        d.update({"duyet_luc": CV._iso(dh.duyet_luc), "hoan_thanh_luc": CV._iso(dh.hoan_thanh_luc), "huy_luc": CV._iso(dh.huy_luc),
                  "sua_luc": CV._iso(dh.sua_luc), "dong": [dict(dong_dict(x, ln), id=x.id) for x in dong],
                  "ky": [{"id": k.id, "noi_dung": k.noi_dung, "phan_tram": k.phan_tram, "so_tien": k.so_tien, "han": k.han.isoformat() if k.han else None,
                          "da_thu": k.da_thu or 0} for k in ky_cua(s, dh.id)],
                  "quyen": quyen_tren(s, nd, dh)})
        from . import thanh_toan as TT
        d["phieu_thu"] = [TT.phieu_dict(p) for p in TT.phieu_cua(s, dh.id)]
        d["ky_mac_dinh"] = TT.ky_mac_dinh(s, dh)
        if dh.chien_dich_id:
            cd = s.get(ChienDich, dh.chien_dich_id)
            d["chien_dich"] = {"id": cd.id, "ma": cd.ma, "ten": cd.ten}
        if dh.co_hoi_id:
            ch = s.get(CoHoi, dh.co_hoi_id)
            d["co_hoi"] = {"id": ch.id, "ten": ch.ten}
        if dh.bao_gia_id:
            from .models import BaoGia
            bgo = s.get(BaoGia, dh.bao_gia_id)
            d["bao_gia"] = {"id": bgo.id, "ma": bgo.ma, "lan": bgo.lan} if bgo else None
        if ln:
            von = sum(_tron(x.gia_mua * x.so_luong) for x in dong)
            dt = sum(x.thanh_tien - x.vat_tien for x in dong) - dh.ck_tien
            d["loi_nhuan"] = {"gia_von": von, "doanh_thu": dt, "loi_nhuan": dt - von}
    return d


TAB = ("tat_ca", "cho_duyet", "da_duyet", "da_huy", "chua_tt", "da_tt", "hoan_thanh")


def _dk_tab(tab: str) -> list:
    if tab in ("cho_duyet", "da_duyet", "da_huy", "hoan_thanh"):
        return [DonHang.trang_thai == tab]
    if tab == "chua_tt":
        return [DonHang.trang_thai != "da_huy", DonHang.da_thu < DonHang.tong_cong]
    if tab == "da_tt":
        return [DonHang.trang_thai != "da_huy", DonHang.tong_cong > 0, DonHang.da_thu >= DonHang.tong_cong]
    return []


def dieu_kien_loc(s: Session, nd: NguoiDangDung, L: dict) -> list:
    dk = dieu_kien_xem(s, nd)
    q = str(L.get("q") or "").strip()
    if q:
        mau = f"%{q}%"
        kh = select(KhachHang.id).where(KhachHang.cong_ty_id == nd.cong_ty_id, or_(KhachHang.ten.ilike(mau), KhachHang.sdt.ilike(mau),
                                                                                    KhachHang.ma_kh.ilike(mau)))
        dk.append(or_(DonHang.ma.ilike(mau), DonHang.ma_van_don.ilike(mau), DonHang.khach_id.in_(kh)))
    for f, cot in (("nguoi_thuc_hien_id", DonHang.nguoi_thuc_hien_id), ("nguon_don_id", DonHang.nguon_don_id), ("khach_id", DonHang.khach_id),
                   ("hinh_thuc_tt_id", DonHang.hinh_thuc_tt_id)):
        if str(L.get(f) or "").isdigit():
            dk.append(cot == int(L[f]))
    if L.get("tu"):
        dk.append(DonHang.ngay_dat >= _ngay(L["tu"], "từ ngày"))
    if L.get("den"):
        dk.append(DonHang.ngay_dat <= _ngay(L["den"], "đến ngày"))
    return dk


SAP_XEP = {"moi": (DonHang.tao_luc.desc(), DonHang.id.desc()), "ngay": (DonHang.ngay_dat.desc(), DonHang.id.desc()),
           "tong": (DonHang.tong_cong.desc(), DonHang.id.desc())}


def danh_sach(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    dk = dieu_kien_loc(s, nd, L)
    tab = L.get("tab") if L.get("tab") in TAB else "tat_ca"
    dem = {t: s.scalar(select(func.count()).select_from(DonHang).where(*dk, *_dk_tab(t))) for t in TAB}
    dk_tab = dk + _dk_tab(tab)
    tong = s.execute(select(func.count(), func.coalesce(func.sum(DonHang.tong_cong), 0), func.coalesce(func.sum(DonHang.da_thu), 0))
                     .select_from(DonHang).where(*dk_tab)).one()
    so_dong = max(1, min(500, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    ds = s.scalars(select(DonHang).where(*dk_tab).order_by(*SAP_XEP.get(L.get("sap_xep") or "moi", SAP_XEP["moi"]))
                   .offset((trang - 1) * so_dong).limit(so_dong)).all()
    kh = _khach_gon(s, {x.khach_id for x in ds})
    from . import thanh_toan as TT  # 4C: 2 tab đặc biệt (phiếu thu theo ngày thu / kỳ còn thiếu) — chỉ đếm ở đây
    dem["thu_trong_ky"] = TT.ds_da_thu(s, nd, dict(L, so_dong=1))["tong"]
    dem["ky_tt"] = TT.ds_ky(s, nd, dict(L, so_dong=1))["tong"]
    return {"don_hang": [dh_dict(s, nd, x, kh.get(x.khach_id)) for x in ds], "tong": tong[0], "trang": trang, "so_dong": so_dong, "dem": dem,
            "tong_tien": int(tong[1]), "tong_da_thu": int(tong[2])}
