"""Báo cáo — phần nền dùng chung + Mục tiêu doanh số + Báo cáo Telesales (08/12/2026 Lượt 5A).

Đặc tả: DAC_TA_LUOT_5.md. Khảo sát phần mềm cũ: quan_tri lượt 5 (5.10 Telesales, 5.14 KPI).
Cách tính chung:
- Chỉ đơn Đã duyệt / Hoàn thành, theo NGÀY ĐẶT trong kỳ. Doanh số = Σ SL × đơn giá (trước chiết khấu);
  Doanh thu = Σ tổng cộng đơn; Đã thu = Σ phiếu thu còn hiệu lực có ngày thu trong kỳ.
- Phạm vi: ô "Xem tất cả" của dòng báo cáo -> cả công ty; "Báo cáo của phòng ban trực thuộc" -> phòng mình + phòng con;
  còn lại -> chỉ số của chính mình.
"""
import io
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import quyen as Q
from .bao_mat import NguoiDangDung
from .excel_an_toan import an_toan
from .khach import ghi_nhat_ky
from .loc_khach import GIO_VN, _luc_utc, khoang_ngay
from .models import (CHINH, BoPhan, CongViec, CongViecKhach, DongBan, DonHang, KhachHang, MucTieu, NguoiDung, PhieuThu,
                     ThanhVien, TraoDoi)

DON_TINH = ("da_duyet", "hoan_thanh")  # đơn được tính vào báo cáo
TOI_DA_CHI_TIET = 500


# ---------------------------------------------------------------- phạm vi + kỳ
def pham_vi(s: Session, nd: NguoiDangDung, dong: str) -> list[int] | None:
    """Người mà người xem được thấy số liệu trong báo cáo 'dong'. None = cả công ty."""
    nd.can(dong, Q.T, "Nhóm quyền của bạn chưa được xem báo cáo này.")
    if nd.co(dong, Q.A):
        return None
    if nd.co("bao_cao_phong_ban", Q.T) and nd.thanh_vien:
        return sorted(set(Q.nguoi_phong_truc_thuoc(s, nd.thanh_vien)) | {nd.nguoi.id})
    return [nd.nguoi.id]


def ky(L: dict, khoa: str = "tg", mac_dinh: str = "thang_nay") -> tuple[date | None, date | None]:
    """Kỳ [từ, đến) theo giờ VN. L[khoa] = mã (thang_nay...) / "khoang" (+ L[khoa_tu], L[khoa_den]) / "moi_luc"."""
    ma = L.get(khoa) or mac_dinh
    if ma == "moi_luc":
        return None, None
    return khoang_ngay(ma, L.get(khoa + "_tu") or "", L.get(khoa + "_den") or "")


def dk_luc(cot, a: date | None, b: date | None) -> list:
    """Điều kiện cột ngày giờ (UTC) nằm trong [a, b) ngày VN."""
    dk = []
    if a:
        dk.append(cot >= _luc_utc(a))
    if b:
        dk.append(cot < _luc_utc(b))
    return dk


def dk_ngay(cot, a: date | None, b: date | None) -> list:
    """Điều kiện cột kiểu Date nằm trong [a, b)."""
    dk = []
    if a:
        dk.append(cot >= a)
    if b:
        dk.append(cot < b)
    return dk


def hom_nay() -> date:
    return datetime.now(GIO_VN).date()


def ten_nguoi(s: Session, ct: int) -> dict[int, str]:
    return dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten).join(ThanhVien, ThanhVien.nguoi_dung_id == NguoiDung.id)
                          .where(ThanhVien.cong_ty_id == ct)).all())


def phong_cua(s: Session, ct: int) -> tuple[dict[int, int | None], dict[int, str]]:
    """(người -> phòng ban, phòng ban -> tên)."""
    pb = dict(s.execute(select(ThanhVien.nguoi_dung_id, ThanhVien.bo_phan_id).where(ThanhVien.cong_ty_id == ct)).all())
    ten = dict(s.execute(select(BoPhan.id, BoPhan.ten).where(BoPhan.cong_ty_id == ct)).all())
    return pb, ten


def pt(a: int, b: int) -> float:
    return round(a * 100 / b, 1) if b else 0.0


def _int(v, ten: str, nho: int | None = None, lon: int | None = None) -> int | None:
    if v in (None, ""):
        return None
    try:
        x = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    if (nho is not None and x < nho) or (lon is not None and x > lon):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    return x


# ---------------------------------------------------------------- số tiền chung
def so_don(s: Session, ct: int, a: date | None, b: date | None, nguoi: list[int] | None, theo: str = "nguoi_thuc_hien_id",
           them_dk: list | None = None) -> dict:
    """{người thực hiện (None = Hệ thống): {"don", "doanh_so", "doanh_thu", "da_thu_don"}} của đơn đặt trong kỳ."""
    dk = [DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(DON_TINH), *dk_ngay(DonHang.ngay_dat, a, b), *(them_dk or [])]
    if nguoi is not None:
        dk.append(DonHang.nguoi_thuc_hien_id.in_(nguoi))
    cot = getattr(DonHang, theo)
    ra: dict = {}
    for k, n, tong, thu in s.execute(select(cot, func.count(DonHang.id), func.coalesce(func.sum(DonHang.tong_cong), 0),
                                            func.coalesce(func.sum(DonHang.da_thu), 0)).where(*dk).group_by(cot)):
        ra[k] = {"don": n, "doanh_so": 0, "doanh_thu": int(tong), "da_thu_don": int(thu)}
    ds = select(cot, func.coalesce(func.sum(DongBan.so_luong * DongBan.don_gia), 0)).join(
        DongBan, (DongBan.loai == "don") & (DongBan.cha_id == DonHang.id)).where(*dk).group_by(cot)
    for k, v in s.execute(ds):
        ra.setdefault(k, {"don": 0, "doanh_so": 0, "doanh_thu": 0, "da_thu_don": 0})["doanh_so"] = int(round(v or 0))
    return ra


def da_thu(s: Session, ct: int, a: date | None, b: date | None, nguoi: list[int] | None) -> dict:
    """{người thực hiện đơn: tổng phiếu thu còn hiệu lực có ngày thu trong kỳ}."""
    dk = [PhieuThu.cong_ty_id == ct, PhieuThu.huy_luc.is_(None), *dk_ngay(PhieuThu.ngay, a, b)]
    if nguoi is not None:
        dk.append(DonHang.nguoi_thuc_hien_id.in_(nguoi))
    q = (select(DonHang.nguoi_thuc_hien_id, func.coalesce(func.sum(PhieuThu.so_tien), 0))
         .join(DonHang, DonHang.id == PhieuThu.don_id).where(*dk).group_by(DonHang.nguoi_thuc_hien_id))
    return {k: int(v) for k, v in s.execute(q)}


# ---------------------------------------------------------------- Excel chung
def excel(trang: list[tuple[str, list[str], list[list]]]) -> bytes:
    """trang = [(tên trang, tiêu đề cột, các dòng)] -> tệp .xlsx."""
    wb = Workbook()
    wb.remove(wb.active)
    for ten, cot, dong in trang:
        ws = wb.create_sheet((ten or "Bao cao")[:31])
        ws.append(cot)
        for c in ws[1]:
            c.font = Font(bold=True)
        for d in dong:
            ws.append(["" if v is None else an_toan(v) for v in d])  # KT-11: chống chèn công thức
        for i, t in enumerate(cot, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(10, min(40, len(str(t)) + 4))
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def can_tai(nd: NguoiDangDung):
    nd.can("download_bao_cao", Q.T, "Nhóm quyền của bạn không được tải báo cáo (Download báo cáo).")


# ================================================================ Mục tiêu doanh số
def _nguoi_muc_tieu(s: Session, nd: NguoiDangDung) -> list[int] | None:
    nd.can("muc_tieu", Q.T, "Nhóm quyền của bạn chưa được xem Mục tiêu doanh số.")
    if nd.co("muc_tieu", Q.S) or nd.co("bao_cao_nhan_vien", Q.A):
        return None
    if nd.co("bao_cao_phong_ban", Q.T) and nd.thanh_vien:
        return sorted(set(Q.nguoi_phong_truc_thuoc(s, nd.thanh_vien)) | {nd.nguoi.id})
    return [nd.nguoi.id]


def ds_muc_tieu(s: Session, nd: NguoiDangDung, nam: int) -> dict:
    nam = _int(nam, "Năm", 2000, 2100) or hom_nay().year
    ct = nd.cong_ty_id
    pv = _nguoi_muc_tieu(s, nd)
    q = (select(ThanhVien.nguoi_dung_id, NguoiDung.ho_ten, ThanhVien.bo_phan_id, ThanhVien.chuc_vu, ThanhVien.dang_dung)
         .join(NguoiDung, NguoiDung.id == ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == ct))
    if pv is not None:
        q = q.where(ThanhVien.nguoi_dung_id.in_(pv))
    _, ten_pb = phong_cua(s, ct)
    co_mt: dict[int, list[int]] = {}
    for m in s.scalars(select(MucTieu).where(MucTieu.cong_ty_id == ct, MucTieu.nam == nam)):
        co_mt.setdefault(m.nguoi_dung_id, [0] * 12)[m.thang - 1] = m.so_tien
    nguoi = []
    for nid, ten, pb, cv, dung in s.execute(q.order_by(NguoiDung.ho_ten)):
        if not dung and nid not in co_mt:
            continue  # người đã nghỉ chỉ hiện khi năm đó có mục tiêu
        nguoi.append({"id": nid, "ho_ten": ten, "bo_phan_id": pb, "bo_phan": ten_pb.get(pb, ""), "chuc_vu": cv or "",
                      "dang_dung": bool(dung), "thang": co_mt.get(nid, [0] * 12)})
    # Doanh thu thật từng tháng (để so) — cùng phạm vi.
    ids = [x["id"] for x in nguoi]
    thuc = {i: [0] * 12 for i in ids}
    if ids:
        thang = func.strftime("%m", DonHang.ngay_dat) if s.bind.dialect.name == "sqlite" else func.to_char(DonHang.ngay_dat, "MM")
        for nid, m, v in s.execute(select(DonHang.nguoi_thuc_hien_id, thang, func.sum(DonHang.tong_cong)).where(
                DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(DON_TINH), DonHang.nguoi_thuc_hien_id.in_(ids),
                DonHang.ngay_dat >= date(nam, 1, 1), DonHang.ngay_dat < date(nam + 1, 1, 1)).group_by(DonHang.nguoi_thuc_hien_id, thang)):
            thuc[nid][int(m) - 1] = int(v or 0)
    for x in nguoi:
        x["thuc_te"] = thuc.get(x["id"], [0] * 12)
    return {"nam": nam, "nguoi": nguoi, "sua_duoc": nd.co("muc_tieu", Q.S)}


def luu_muc_tieu(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    """d = {"nam", "dong": [{"nguoi_id", "thang": [12 số tiền]}]} — chỉ ghi ô thay đổi, ghi nhật ký."""
    nd.can("muc_tieu", Q.S, "Nhóm quyền của bạn không được đặt Mục tiêu doanh số.")
    ct = nd.cong_ty_id
    nam = _int(d.get("nam"), "Năm", 2000, 2100)
    if not nam:
        raise HTTPException(400, "Thiếu năm.")
    trong_ct = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == ct)))
    cu = {(m.nguoi_dung_id, m.thang): m for m in s.scalars(select(MucTieu).where(MucTieu.cong_ty_id == ct, MucTieu.nam == nam))}
    doi = []
    for dong in d.get("dong") or []:
        nid = _int(dong.get("nguoi_id"), "Người")
        if nid not in trong_ct:
            raise HTTPException(400, "Người không thuộc công ty này.")
        ds = dong.get("thang") or []
        if len(ds) != 12:
            raise HTTPException(400, "Mỗi người phải đủ 12 tháng.")
        for i, v in enumerate(ds, 1):
            tien = _int(v if v not in (None, "") else 0, f"Mục tiêu tháng {i}", 0, 10 ** 13)
            m = cu.get((nid, i))
            if m and m.so_tien == tien:
                continue
            if not m and not tien:
                continue
            doi.append({"nguoi_id": nid, "thang": i, "truoc": m.so_tien if m else 0, "sau": tien})
            if m:
                m.so_tien, m.sua_boi_id, m.sua_luc = tien, nd.nguoi.id, datetime.now(GIO_VN)
            else:
                s.add(MucTieu(cong_ty_id=ct, nguoi_dung_id=nid, nam=nam, thang=i, so_tien=tien, sua_boi_id=nd.nguoi.id))
    if doi:
        ghi_nhat_ky(s, nd, "muc_tieu", None, "sua", sau={"nam": nam, "doi": doi[:200], "so_o": len(doi)})
    s.flush()
    return {"so_o": len(doi)}


def ds_muc_tieu_nguoi(s: Session, ct: int, nid: int, nam: int) -> list[int]:
    ra = [0] * 12
    for m, v in s.execute(select(MucTieu.thang, MucTieu.so_tien).where(MucTieu.cong_ty_id == ct, MucTieu.nguoi_dung_id == nid, MucTieu.nam == nam)):
        ra[m - 1] = v
    return ra


def muc_tieu_ky(s: Session, ct: int, a: date | None, b: date | None, nguoi: list[int] | None) -> dict[int, int]:
    """{người: mục tiêu của kỳ [a, b)}. Mỗi tháng tính theo phần ngày nằm trong kỳ (cả tháng = đủ mục tiêu tháng;
    "Tuần này" = mục tiêu tháng × 7 / số ngày của tháng). Kỳ không giới hạn -> {}."""
    if not a or not b:
        return {}
    ra: dict[int, float] = {}
    d = date(a.year, a.month, 1)
    while d < b:
        sau = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        trung = (min(sau, b) - max(d, a)).days
        if trung > 0:
            he_so = trung / (sau - d).days
            q = select(MucTieu.nguoi_dung_id, MucTieu.so_tien).where(MucTieu.cong_ty_id == ct, MucTieu.nam == d.year, MucTieu.thang == d.month)
            if nguoi is not None:
                q = q.where(MucTieu.nguoi_dung_id.in_(nguoi))
            for nid, v in s.execute(q):
                ra[nid] = ra.get(nid, 0) + v * he_so
        d = sau
    return {k: int(round(v)) for k, v in ra.items()}


# ================================================================ Báo cáo Telesales
def _loc_ts(L: dict) -> dict:
    return {"theo": L.get("theo") if L.get("theo") in ("nguoi", "phong_ban") else "nguoi",
            "phu_trach_id": _int(L.get("phu_trach_id"), "Người phụ trách"), "nguon_id": _int(L.get("nguon_id"), "Nguồn"),
            "nhom_id": _int(L.get("nhom_id"), "Nhóm khách")}


def _tinh_ts(s: Session, nd: NguoiDangDung, L: dict) -> tuple[list[dict], dict]:
    """Từng khách (tạo trong kỳ, trong phạm vi) + cờ: đã gọi / gọi được / gọi nhỡ / hẹn / hẹn xong / đơn / giá trị / đã thu."""
    pv = pham_vi(s, nd, "bao_cao_telesales")
    ct = nd.cong_ty_id
    f = _loc_ts(L)
    a, b = ky(L, "tg")
    dk = [KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH, *dk_luc(KhachHang.tao_luc, a, b)]
    if pv is not None:
        dk.append(KhachHang.phu_trach_id.in_(pv))
    if f["phu_trach_id"] is not None:  # 0 = "Chưa phụ trách"
        dk.append(KhachHang.phu_trach_id == f["phu_trach_id"] if f["phu_trach_id"] else KhachHang.phu_trach_id.is_(None))
    if f["nguon_id"]:
        dk.append(KhachHang.nguon_id == f["nguon_id"])
    if f["nhom_id"]:
        dk.append(KhachHang.nhom_id == f["nhom_id"])
    khach = {kid: {"id": kid, "ma": ma, "ten": ten, "pt": ptr, "goi": False, "duoc": False, "nho": False, "hen": False, "hen_xong": False,
                   "don": 0, "gia_tri": 0, "da_thu": 0}
             for kid, ma, ten, ptr in s.execute(select(KhachHang.id, KhachHang.ma_kh, KhachHang.ten, KhachHang.phu_trach_id).where(*dk))}
    if len(khach) > 50000:
        raise HTTPException(400, "Quá 50.000 khách — chọn kỳ ngắn hơn.")
    goc = select(KhachHang.id).where(*dk)
    ga, gb = ky(L, "tg_goi", "moi_luc")
    for kid, kq in s.execute(select(TraoDoi.khach_id, TraoDoi.ket_qua_goi).where(
            TraoDoi.khach_id.in_(goc), TraoDoi.loai == "cuoc_goi", TraoDoi.xoa_luc.is_(None), *dk_luc(TraoDoi.tao_luc, ga, gb))):
        k = khach.get(kid)
        if k:
            k["goi"] = True
            if kq == "duoc":
                k["duoc"] = True
            elif kq == "nho":
                k["nho"] = True
    for k in khach.values():
        if k["duoc"]:
            k["nho"] = False  # gọi nhỡ = đã gọi nhưng chưa lần nào gọi được
    ha, hb = ky(L, "tg_hen", "moi_luc")
    for kid, tt in s.execute(select(CongViecKhach.khach_id, CongViec.trang_thai).join(CongViec, CongViec.id == CongViecKhach.cong_viec_id).where(
            CongViecKhach.khach_id.in_(goc), CongViec.xoa_luc.is_(None), CongViec.trang_thai != "huy", *dk_luc(CongViec.bat_dau, ha, hb))):
        k = khach.get(kid)
        if k:
            k["hen"] = True
            if tt == "xong":
                k["hen_xong"] = True
    da, db_ = ky(L, "tg_don", "moi_luc")
    for kid, n, tong, thu in s.execute(select(DonHang.khach_id, func.count(DonHang.id), func.sum(DonHang.tong_cong), func.sum(DonHang.da_thu)).where(
            DonHang.khach_id.in_(goc), DonHang.trang_thai.in_(DON_TINH), *dk_ngay(DonHang.ngay_dat, da, db_)).group_by(DonHang.khach_id)):
        k = khach.get(kid)
        if k:
            k["don"], k["gia_tri"], k["da_thu"] = n, int(tong or 0), int(thu or 0)
    return list(khach.values()), f


COT_TS = ["khach", "goi", "duoc", "nho", "chua_goi", "hen", "hen_xong", "chua_hen", "don", "gia_tri", "da_thu", "cong_no", "chua_don"]


def _cong(dong: dict, k: dict):
    dong["khach"] += 1
    dong["goi"] += k["goi"]
    dong["duoc"] += k["duoc"]
    dong["nho"] += k["nho"]
    dong["chua_goi"] += not k["goi"]
    dong["hen"] += k["hen"]
    dong["hen_xong"] += k["hen_xong"]
    dong["chua_hen"] += not k["hen"]
    dong["don"] += k["don"]
    dong["khach_co_don"] += k["don"] > 0
    dong["gia_tri"] += k["gia_tri"]
    dong["da_thu"] += k["da_thu"]
    dong["cong_no"] += k["gia_tri"] - k["da_thu"]
    dong["chua_don"] += k["don"] == 0


def _nhom_cua(f: dict, pb_cua: dict, k: dict):
    return pb_cua.get(k["pt"]) if f["theo"] == "phong_ban" else k["pt"]


def telesales(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    ds, f = _tinh_ts(s, nd, L)
    ct = nd.cong_ty_id
    ten = ten_nguoi(s, ct)
    pb_cua, ten_pb = phong_cua(s, ct)
    dong: dict = {}
    tong = {c: 0 for c in COT_TS} | {"khach_co_don": 0}
    for k in ds:
        g = _nhom_cua(f, pb_cua, k)
        _cong(dong.setdefault(g, {c: 0 for c in COT_TS} | {"khach_co_don": 0}), k)
        _cong(tong, k)
    ra = []
    for g, d in dong.items():
        if f["theo"] == "phong_ban":
            nhan = ten_pb.get(g, "?") if g else "Chưa có phòng ban / chưa phụ trách"
        else:
            nhan = ten.get(g, "?") if g else "Chưa phụ trách"
        ra.append({"ma": g or 0, "ten": nhan, **d})
    ra.sort(key=lambda x: (x["ma"] == 0, -x["khach"], x["ten"]))
    a, b = ky(L, "tg")
    return {"theo": f["theo"], "tu": a.isoformat() if a else None, "den": (b - timedelta(days=1)).isoformat() if b else None,
            "dong": ra, "tong": {"ten": "Tổng", **tong}, "tai_duoc": nd.co("download_bao_cao", Q.T)}


TEN_COT_TS = {"khach": "Khách hàng", "goi": "Đã gọi", "duoc": "Gọi được", "nho": "Gọi nhỡ", "chua_goi": "Chưa gọi",
              "hen": "Đã đặt lịch hẹn", "hen_xong": "Hẹn hoàn thành", "chua_hen": "Chưa có lịch hẹn",
              "don": "Đơn hàng", "gia_tri": "Giá trị", "da_thu": "Đã thu", "cong_no": "Công nợ", "chua_don": "Chưa có đơn hàng"}
LOC_O = {"khach": lambda k: True, "goi": lambda k: k["goi"], "duoc": lambda k: k["duoc"], "nho": lambda k: k["nho"],
         "chua_goi": lambda k: not k["goi"], "hen": lambda k: k["hen"], "hen_xong": lambda k: k["hen_xong"],
         "chua_hen": lambda k: not k["hen"], "don": lambda k: k["don"] > 0, "gia_tri": lambda k: k["don"] > 0,
         "da_thu": lambda k: k["da_thu"] > 0, "cong_no": lambda k: k["gia_tri"] > k["da_thu"], "chua_don": lambda k: k["don"] == 0}


def telesales_chi_tiet(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Danh sách khách sau 1 ô số (bấm số trong bảng)."""
    o = L.get("o") or "khach"
    if o not in LOC_O:
        raise HTTPException(400, "Ô không hợp lệ.")
    ds, f = _tinh_ts(s, nd, L)
    pb_cua, _ = phong_cua(s, nd.cong_ty_id)
    nhom = L.get("nhom")
    if nhom not in (None, "", "tat_ca"):
        g = _int(nhom, "Nhóm") or None
        ds = [k for k in ds if _nhom_cua(f, pb_cua, k) == g]
    ds = [k for k in ds if LOC_O[o](k)]
    ten = ten_nguoi(s, nd.cong_ty_id)
    return {"tieu_de": TEN_COT_TS[o], "so": len(ds), "khach": [
        {"id": k["id"], "ma": k["ma"], "ten": k["ten"], "phu_trach": ten.get(k["pt"], "") if k["pt"] else "",
         "don": k["don"], "gia_tri": k["gia_tri"], "da_thu": k["da_thu"]} for k in ds[:TOI_DA_CHI_TIET]]}


def telesales_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    can_tai(nd)
    d = telesales(s, nd, L)
    cot = ["Phòng ban" if d["theo"] == "phong_ban" else "Người phụ trách"] + [TEN_COT_TS[c] for c in COT_TS]
    dong = [[x["ten"]] + [x[c] for c in COT_TS] for x in d["dong"] + [d["tong"]]]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": "telesales", "so_dong": len(d["dong"])})
    return excel([("Telesales", cot, dong)])
