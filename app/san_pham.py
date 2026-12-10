"""Sản phẩm (Bán hàng → Sản phẩm) — 08/12/2026 Lượt 4A.

Theo khảo sát phần mềm cũ lượt 4 (mục 4.6): tab Tất cả · Mới · Hết hàng · Đã xoá; form Mã* · Tên* · Danh mục · Đơn vị · Thương hiệu · Xuất xứ ·
Mô tả ngắn · Mô tả · 4 loại giá · VAT · Sản phẩm dịch vụ · Trọng lượng.
Khác phần mềm cũ (lỗi dữ liệu thấy ở TAHICO): danh mục tách rõ; mô tả là chữ thường (bỏ mã HTML thô khi nhập);
mã không trùng; giá mua chỉ người có quyền "Lợi nhuận ĐH" thấy. "Hết hàng" chưa có (chưa nối tồn kho) -> tab "Ngừng bán".
"""
import io
import re
from datetime import timedelta
from html import unescape

from fastapi import HTTPException
from openpyxl import Workbook
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from .excel_an_toan import an_toan
from . import cong_viec_ct as CVT
from . import excel_khach as XL
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .khach import ghi_nhat_ky
from .models import DonViTinh, NhomSanPham, SanPham, ThuongHieu, XuatXu, bay_gio

TIEN_TOI_DA = 10 ** 13
THU_MUC_ANH = "tep/san_pham"
DUOI_ANH = {"jpg", "jpeg", "png", "webp", "gif"}
NGAY_MOI = 30
TRUONG_DM = {"nhom_id": (NhomSanPham, "nhóm sản phẩm"), "don_vi_id": (DonViTinh, "đơn vị tính"),
             "thuong_hieu_id": (ThuongHieu, "thương hiệu"), "xuat_xu_id": (XuatXu, "xuất xứ")}
GIA = ("gia_le", "gia_buon", "gia_online", "gia_mua")


def tien(v, ten: str) -> int:
    """Số tiền (đồng): nhận 1200000 / "1.200.000" / "1,200,000"; trống = 0."""
    if v in (None, ""):
        return 0
    try:
        n = int(round(float(str(v).replace(".", "").replace(",", "").replace(" ", "")))) if isinstance(v, str) else int(round(float(v)))
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} phải là số.")
    if not 0 <= n <= TIEN_TOI_DA:
        raise HTTPException(400, f"{ten} không hợp lệ.")
    return n


def bo_html(v) -> str:
    """Mô tả đổ từ web thường lẫn mã HTML (<ul><li style=…>) -> chữ thường, giữ xuống dòng."""
    t = str(v or "")
    if "<" not in t and "&" not in t:
        return t.strip()
    t = re.sub(r"(?i)<\s*(br|/p|/li|/div|/h\d)\s*/?>", "\n", t)
    t = re.sub(r"(?i)<\s*li[^>]*>", "- ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = unescape(t).replace("\u00a0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", t)).strip()


def _vat(v):
    if v in (None, "", "khong"):
        return None
    try:
        n = int(float(str(v).replace(",", ".").replace("%", "")))
    except (TypeError, ValueError):
        raise HTTPException(400, "VAT phải là số % (0–100) hoặc để trống = không chịu thuế.")
    if not 0 <= n <= 100:
        raise HTTPException(400, "VAT phải từ 0 đến 100%.")
    return n


def _dm(s: Session, nd: NguoiDangDung, f: str, v):
    if v in (None, "", 0, "0"):
        return None
    bang, ten = TRUONG_DM[f]
    try:
        o = s.get(bang, int(v))
    except (TypeError, ValueError):
        o = None
    if not o or o.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(400, f"Chọn {ten} không hợp lệ.")
    return o.id


def _chuan(s: Session, nd: NguoiDangDung, d: dict, cu: SanPham | None) -> dict:
    ra = {}
    if "ma" in d or not cu:
        ma = str(d.get("ma") or "").strip()
        if not ma:
            raise HTTPException(400, "Chưa nhập mã sản phẩm.")
        if len(ma) > 60 or any(c in ma for c in "\n\r\t"):
            raise HTTPException(400, "Mã sản phẩm tối đa 60 ký tự, không xuống dòng.")
        trung = s.scalar(select(SanPham).where(SanPham.cong_ty_id == nd.cong_ty_id, func.lower(SanPham.ma) == ma.lower(),
                                               SanPham.xoa_luc.is_(None), SanPham.id != (cu.id if cu else 0)))
        if trung:
            raise HTTPException(400, f"Mã \"{ma}\" đã có ở sản phẩm \"{trung.ten}\".")
        ra["ma"] = ma
    if "ten" in d or not cu:
        ten = str(d.get("ten") or "").strip()
        if not ten:
            raise HTTPException(400, "Chưa nhập tên sản phẩm.")
        ra["ten"] = ten[:255]
    for f in TRUONG_DM:
        if f in d:
            ra[f] = _dm(s, nd, f, d[f])
    if "mo_ta_ngan" in d:
        ra["mo_ta_ngan"] = bo_html(d["mo_ta_ngan"])[:500]
    if "mo_ta" in d:
        ra["mo_ta"] = bo_html(d["mo_ta"])[:20000]
    ten_gia = {"gia_le": "Giá bán lẻ", "gia_buon": "Giá bán buôn", "gia_online": "Giá bán online", "gia_mua": "Giá mua"}
    for f in GIA:
        if f in d:
            if f == "gia_mua" and not nd.co("loi_nhuan_don"):
                continue  # không thấy giá mua thì cũng không sửa được (giữ nguyên)
            ra[f] = tien(d[f], ten_gia[f])
    if "vat" in d:
        ra["vat"] = _vat(d["vat"])
    if "dich_vu" in d:
        ra["dich_vu"] = bool(d["dich_vu"])
    if "ngung_ban" in d:
        ra["ngung_ban"] = bool(d["ngung_ban"])
    if "trong_luong" in d:
        v = d["trong_luong"]
        if v in (None, ""):
            ra["trong_luong"] = None
        else:
            try:
                ra["trong_luong"] = int(float(v))
            except (TypeError, ValueError):
                raise HTTPException(400, "Trọng lượng (gram) phải là số.")
            if not 0 <= ra["trong_luong"] <= 10 ** 9:
                raise HTTPException(400, "Trọng lượng không hợp lệ.")
    if "ma_vach" in d:
        ra["ma_vach"] = str(d["ma_vach"] or "").strip()[:60]
    return ra


def sp_dict(nd: NguoiDangDung, sp: SanPham) -> dict:
    d = {"id": sp.id, "ma": sp.ma, "ten": sp.ten, "nhom_id": sp.nhom_id, "don_vi_id": sp.don_vi_id, "thuong_hieu_id": sp.thuong_hieu_id,
         "xuat_xu_id": sp.xuat_xu_id, "mo_ta_ngan": sp.mo_ta_ngan or "", "mo_ta": sp.mo_ta or "", "gia_le": sp.gia_le, "gia_buon": sp.gia_buon,
         "gia_online": sp.gia_online, "vat": sp.vat, "dich_vu": bool(sp.dich_vu), "trong_luong": sp.trong_luong, "ma_vach": sp.ma_vach or "",
         "co_anh": bool(sp.anh), "ngung_ban": bool(sp.ngung_ban), "tao_boi_id": sp.tao_boi_id, "tao_luc": CV._iso(sp.tao_luc),
         "sua_luc": CV._iso(sp.sua_luc), "da_xoa": sp.xoa_luc is not None}
    if nd.co("loi_nhuan_don"):
        d["gia_mua"] = sp.gia_mua
    return d


def lay(s: Session, nd: NguoiDangDung, sid: int, ca_da_xoa: bool = False) -> SanPham:
    nd.can("san_pham", Q.T, "Nhóm quyền của bạn chưa được vào Sản phẩm.")
    sp = s.get(SanPham, sid)
    if not sp or sp.cong_ty_id != nd.cong_ty_id or (sp.xoa_luc is not None and not ca_da_xoa):
        raise HTTPException(404, "Không tìm thấy sản phẩm.")
    return sp


def tao(s: Session, nd: NguoiDangDung, d: dict) -> SanPham:
    nd.can("san_pham", Q.TH, "Nhóm quyền của bạn không được thêm sản phẩm.")
    sp = SanPham(cong_ty_id=nd.cong_ty_id, tao_boi_id=nd.nguoi.id, **_chuan(s, nd, d, None))
    s.add(sp)
    s.flush()
    ghi_nhat_ky(s, nd, "san_pham", sp.id, "tao", sau={"ma": sp.ma, "ten": sp.ten})
    return sp


def sua(s: Session, nd: NguoiDangDung, sp: SanPham, d: dict) -> SanPham:
    nd.can("san_pham", Q.S, "Nhóm quyền của bạn không được sửa sản phẩm.")
    if sp.xoa_luc is not None:
        raise HTTPException(400, "Sản phẩm đã xoá — khôi phục trước khi sửa.")
    o = _chuan(s, nd, d, sp)
    truoc = {k: getattr(sp, k) for k in o}
    for k, v in o.items():
        setattr(sp, k, v)
    s.flush()
    doi = {k: v for k, v in o.items() if truoc[k] != v}
    if doi:
        an = {"gia_mua"}  # nhật ký không ghi giá mua (người xem nhật ký có thể không được thấy)
        ghi_nhat_ky(s, nd, "san_pham", sp.id, "sua", truoc={k: v for k, v in truoc.items() if k in doi and k not in an},
                    sau={k: v for k, v in doi.items() if k not in an})
    return sp


def xoa(s: Session, nd: NguoiDangDung, sp: SanPham):
    nd.can("san_pham", Q.X, "Nhóm quyền của bạn không được xoá sản phẩm.")
    sp.xoa_luc = bay_gio()
    ghi_nhat_ky(s, nd, "san_pham", sp.id, "xoa")


def khoi_phuc(s: Session, nd: NguoiDangDung, sp: SanPham):
    nd.can("san_pham", Q.X, "Nhóm quyền của bạn không được khôi phục sản phẩm.")
    if sp.xoa_luc is None:
        return
    if s.scalar(select(SanPham.id).where(SanPham.cong_ty_id == sp.cong_ty_id, func.lower(SanPham.ma) == sp.ma.lower(), SanPham.xoa_luc.is_(None))):
        raise HTTPException(409, f"Đã có sản phẩm khác dùng mã \"{sp.ma}\" — đổi mã sản phẩm kia trước.")
    sp.xoa_luc = None
    ghi_nhat_ky(s, nd, "san_pham", sp.id, "khoi_phuc")


def _nhom_con(s: Session, ct: int, goc: int) -> set[int]:
    con: dict[int, list[int]] = {}
    for i, c in s.execute(select(NhomSanPham.id, NhomSanPham.cha_id).where(NhomSanPham.cong_ty_id == ct)):
        if c:
            con.setdefault(c, []).append(i)
    ra, cho = {goc}, [goc]
    while cho:
        for x in con.get(cho.pop(), []):
            if x not in ra:
                ra.add(x)
                cho.append(x)
    return ra


def dieu_kien(s: Session, nd: NguoiDangDung, L: dict) -> list:
    nd.can("san_pham", Q.T, "Nhóm quyền của bạn chưa được vào Sản phẩm.")
    dk = [SanPham.cong_ty_id == nd.cong_ty_id]
    tab = L.get("tab") or "tat_ca"
    if tab == "da_xoa":
        dk.append(SanPham.xoa_luc.is_not(None))
    else:
        dk.append(SanPham.xoa_luc.is_(None))
        if tab == "moi":
            dk.append(SanPham.tao_luc >= bay_gio() - timedelta(days=NGAY_MOI))
        elif tab == "ngung_ban":
            dk.append(SanPham.ngung_ban.is_(True))
        elif tab == "dang_ban":
            dk.append(SanPham.ngung_ban.is_(False))
    q = str(L.get("q") or "").strip()
    if q:
        tim = f"%{q}%"
        dk.append(or_(SanPham.ten.ilike(tim), SanPham.ma.ilike(tim), SanPham.ma_vach.ilike(tim)))
    for f, cot in (("nhom_id", SanPham.nhom_id), ("thuong_hieu_id", SanPham.thuong_hieu_id), ("xuat_xu_id", SanPham.xuat_xu_id)):
        v = L.get(f)
        if v not in (None, ""):
            try:
                v = int(v)
            except (TypeError, ValueError):
                raise HTTPException(400, "Bộ lọc không hợp lệ.")
            dk.append(cot.in_(_nhom_con(s, nd.cong_ty_id, v)) if f == "nhom_id" else cot == v)
    return dk


def danh_sach(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    dk = dieu_kien(s, nd, L)
    so_dong = max(1, min(500, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    tong = s.scalar(select(func.count()).select_from(SanPham).where(*dk))
    sx = {"moi": (SanPham.tao_luc.desc(), SanPham.id.desc()), "ten": (SanPham.ten, SanPham.id), "ma": (SanPham.ma, SanPham.id),
          "gia": (SanPham.gia_le.desc(), SanPham.id)}
    sx = sx.get(L.get("sap_xep") or "moi") or sx["moi"]  # KT-08: kiểu sắp xếp lạ -> mặc định (trước đây lỗi 500)
    ds = s.scalars(select(SanPham).where(*dk).order_by(*sx).offset((trang - 1) * so_dong).limit(so_dong)).all()
    dem = {}
    for t in ("tat_ca", "moi", "ngung_ban", "da_xoa"):
        dem[t] = s.scalar(select(func.count()).select_from(SanPham).where(*dieu_kien(s, nd, {"tab": t})))
    return {"san_pham": [sp_dict(nd, x) for x in ds], "tong": tong, "trang": trang, "so_dong": so_dong, "dem": dem}


# ---------------------------------------------------------------- ảnh
def them_anh(s: Session, nd: NguoiDangDung, sp: SanPham, ten: str, noi_dung: bytes):
    nd.can("san_pham", Q.S, "Nhóm quyền của bạn không được sửa sản phẩm.")
    duoi = ten.rsplit(".", 1)[-1].lower() if "." in ten else ""
    if duoi not in DUOI_ANH:
        raise HTTPException(400, "Ảnh sản phẩm chỉ nhận .jpg, .png, .webp, .gif.")
    _, tuong_doi = CVT.kiem_va_luu_tep(sp.cong_ty_id, THU_MUC_ANH, sp.id, ten, noi_dung, 0)
    sp.anh = tuong_doi
    ghi_nhat_ky(s, nd, "san_pham", sp.id, "doi_anh")


def duong_anh(sp: SanPham):
    """Trả (đường dẫn, kiểu ảnh) — kiểu xem từ mấy byte đầu tệp (tệp lưu không có đuôi)."""
    if not sp.anh:
        raise HTTPException(404, "Sản phẩm chưa có ảnh.")
    duong = CVT.duong_tep(sp.anh)
    with open(duong, "rb") as f:
        dau = f.read(12)
    kieu = ("image/png" if dau[1:4] == b"PNG" else "image/gif" if dau.startswith(b"GIF8")
            else "image/webp" if dau[:4] == b"RIFF" and dau[8:12] == b"WEBP" else "image/jpeg")
    return duong, kieu


def xoa_anh(s: Session, nd: NguoiDangDung, sp: SanPham):
    nd.can("san_pham", Q.S, "Nhóm quyền của bạn không được sửa sản phẩm.")
    sp.anh = None
    ghi_nhat_ky(s, nd, "san_pham", sp.id, "xoa_anh")


# ---------------------------------------------------------------- Excel
COT = [("ma", "Mã sản phẩm (*)"), ("ten", "Tên sản phẩm (*)"), ("nhom", "Nhóm sản phẩm"), ("don_vi", "Đơn vị tính"), ("thuong_hieu", "Thương hiệu"),
       ("xuat_xu", "Xuất xứ"), ("mo_ta_ngan", "Mô tả ngắn"), ("mo_ta", "Mô tả"), ("gia_le", "Giá bán lẻ"), ("gia_buon", "Giá bán buôn"),
       ("gia_online", "Giá bán online"), ("gia_mua", "Giá mua"), ("vat", "VAT (%)"), ("dich_vu", "Sản phẩm dịch vụ (Có / để trống)"),
       ("trong_luong", "Trọng lượng (gram)"), ("ma_vach", "Mã vạch"), ("ngung_ban", "Ngừng bán (Có / để trống)")]
COT_DM = {"nhom": ("nhom_id", NhomSanPham), "don_vi": ("don_vi_id", DonViTinh), "thuong_hieu": ("thuong_hieu_id", ThuongHieu),
          "xuat_xu": ("xuat_xu_id", XuatXu)}


def _cot_cho(nd: NguoiDangDung) -> list[tuple[str, str]]:
    return [c for c in COT if c[0] != "gia_mua" or nd.co("loi_nhuan_don")]


def tep_mau(nd: NguoiDangDung) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "San pham"
    ws.append([t for _, t in _cot_cho(nd)])
    vd = {"ma": "VD-001", "ten": "Dung dịch rửa xe ví dụ (xoá dòng này)", "nhom": "Hoá chất", "don_vi": "Can", "xuat_xu": "Việt Nam",
          "mo_ta_ngan": "Can 20 lít", "gia_le": 450000, "gia_buon": 400000, "vat": 8}
    ws.append([vd.get(m, "") for m, _ in _cot_cho(nd)])
    for i, (_, t) in enumerate(_cot_cho(nd), 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = max(14, len(t) + 2)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def _co(v) -> bool:
    return str(v or "").strip().lower() in ("có", "co", "x", "1", "true", "yes", "c")


def nhap(s: Session, nd: NguoiDangDung, noi_dung: bytes, ten_tep: str, chay_thu: bool = True, them_danh_muc: bool = False,
         cap_nhat: bool = False) -> dict:
    """Nhập Excel. chay_thu=True: chỉ kiểm, không ghi. Trùng mã: cap_nhat=True thì cập nhật theo mã, không thì bỏ qua (báo lại).
    Tên nhóm / đơn vị / thương hiệu / xuất xứ chưa có: them_danh_muc=True thì tự thêm, không thì báo lỗi dòng đó."""
    nd.can("san_pham", Q.TH, "Nhóm quyền của bạn không được thêm sản phẩm.")
    if cap_nhat:
        nd.can("san_pham", Q.S, "Nhóm quyền của bạn không được sửa sản phẩm (cập nhật theo mã).")
    tieu_de, dong = XL._doc_tep(noi_dung, ten_tep)
    theo_ten = {}
    for m, t in COT:
        theo_ten[XL._chuan(t)] = m
        theo_ten[XL._chuan(t.split(" (")[0])] = m
    ghep = [theo_ten.get(XL._chuan(t)) for t in tieu_de]
    if "ma" not in ghep or "ten" not in ghep:
        raise HTTPException(400, "Tệp thiếu cột \"Mã sản phẩm\" hoặc \"Tên sản phẩm\" (dùng tệp mẫu).")
    ct = nd.cong_ty_id
    dm = {k: {o.ten.strip().lower(): o for o in s.scalars(select(b).where(b.cong_ty_id == ct))} for k, (_, b) in COT_DM.items()}
    da_co = {x.ma.lower(): x for x in s.scalars(select(SanPham).where(SanPham.cong_ty_id == ct, SanPham.xoa_luc.is_(None)))}
    ket = {"them": 0, "cap_nhat": 0, "bo_qua": [], "loi": [], "dm_moi": {}, "tong": len(dong)}
    thay_trong_tep = set()
    for so, r in dong:
        d = {m: v for m, v in zip(ghep, r) if m}
        ma = str(d.get("ma") or "").strip()
        try:
            if not ma:
                raise HTTPException(400, "Thiếu mã sản phẩm.")
            if ma.lower() in thay_trong_tep:
                raise HTTPException(400, f"Mã \"{ma}\" lặp lại trong tệp.")
            thay_trong_tep.add(ma.lower())
            vao = {k: d[k] for k in ("ma", "ten", "mo_ta_ngan", "mo_ta", "gia_le", "gia_buon", "gia_online", "gia_mua", "vat", "trong_luong", "ma_vach") if k in d}
            for k in ("dich_vu", "ngung_ban"):
                if k in d:
                    vao[k] = _co(d[k])
            for k, (f, bang) in COT_DM.items():
                if k not in d:
                    continue
                ten = str(d[k] or "").strip()
                if not ten:
                    vao[f] = None
                    continue
                o = dm[k].get(ten.lower())
                if not o:
                    if not them_danh_muc:
                        raise HTTPException(400, f"{dict(COT)[k].split(' (')[0]} \"{ten}\" chưa có trong danh mục.")
                    ket["dm_moi"].setdefault(k, set()).add(ten)
                    if chay_thu:
                        continue
                    o = bang(cong_ty_id=ct, ten=ten[:120], thu_tu=len(dm[k]))
                    s.add(o)
                    s.flush()
                    dm[k][ten.lower()] = o
                vao[f] = o.id
            cu = da_co.get(ma.lower())
            if cu and not cap_nhat:
                ket["bo_qua"].append({"dong": so, "ma": ma, "ly_do": "Đã có mã này (không tích Cập nhật)"})
                continue
            with s.begin_nested():
                if cu:
                    vao.pop("ma", None)
                    o = _chuan(s, nd, vao, cu)
                    if not chay_thu:
                        for k, v in o.items():
                            setattr(cu, k, v)
                    ket["cap_nhat"] += 1
                else:
                    if not str(vao.get("ten") or "").strip():
                        raise HTTPException(400, "Thiếu tên sản phẩm.")
                    o = _chuan(s, nd, vao, None)
                    if not chay_thu:
                        sp = SanPham(cong_ty_id=ct, tao_boi_id=nd.nguoi.id, **o)
                        s.add(sp)
                        s.flush()
                        da_co[ma.lower()] = sp
                    ket["them"] += 1
        except HTTPException as e:
            ket["loi"].append({"dong": so, "ma": ma, "loi": e.detail if isinstance(e.detail, str) else str(e.detail)})
    ket["dm_moi"] = {k: sorted(v) for k, v in ket["dm_moi"].items()}
    ket["chay_thu"] = chay_thu
    if not chay_thu and (ket["them"] or ket["cap_nhat"]):
        ghi_nhat_ky(s, nd, "san_pham", None, "nhap_excel", sau={"them": ket["them"], "cap_nhat": ket["cap_nhat"], "loi": len(ket["loi"])})
    return ket


def xuat(s: Session, nd: NguoiDangDung, L: dict) -> tuple[bytes, int]:
    nd.can("download_san_pham", Q.T, "Nhóm quyền của bạn không được tải danh sách sản phẩm (Download sản phẩm).")
    dk = dieu_kien(s, nd, L)
    ds = s.scalars(select(SanPham).where(*dk).order_by(SanPham.ma)).all()
    if len(ds) > 20000:
        raise HTTPException(400, "Quá 20.000 sản phẩm — lọc bớt rồi tải.")
    ten = {k: dict(s.execute(select(b.id, b.ten).where(b.cong_ty_id == nd.cong_ty_id)).all()) for k, (_, b) in COT_DM.items()}
    wb = Workbook()
    ws = wb.active
    ws.title = "San pham"
    cot = _cot_cho(nd)
    ws.append([t for _, t in cot])
    for sp in ds:
        dong = []
        for m, _ in cot:
            if m in COT_DM:
                dong.append(ten[m].get(getattr(sp, COT_DM[m][0]), ""))
            elif m in ("dich_vu", "ngung_ban"):
                dong.append("Có" if getattr(sp, m) else "")
            else:
                v = getattr(sp, m)
                dong.append("" if v is None else v)
        ws.append([an_toan(v) for v in dong])  # KT-11: chống chèn công thức
    b = io.BytesIO()
    wb.save(b)
    ghi_nhat_ky(s, nd, "san_pham", None, "tai_excel", sau={"so": len(ds)})
    return b.getvalue(), len(ds)
