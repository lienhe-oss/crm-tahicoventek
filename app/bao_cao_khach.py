"""Báo cáo Khách hàng (08/12/2026 Lượt 5B) — 5 kiểu như phần mềm cũ (khảo sát lượt 5 mục 5.2):
Tổng quan · Tỷ lệ chuyển đổi · Chân dung khách hàng · Chu kỳ khách hàng · Thời gian mua hàng.

Khách trong báo cáo = khách (không trong thùng rác, không ở hộp chờ) có người phụ trách thuộc phạm vi người xem, tạo trong kỳ
"Thời gian tạo KH" (mặc định Tháng này; "Mọi lúc" = mọi khách). Doanh thu = đơn Đã duyệt / Hoàn thành có ngày đặt trong kỳ.
"""
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import bao_cao as BC
from .bao_mat import NguoiDangDung
from .khach import ghi_nhat_ky
from .loc_khach import GIO_VN
from .models import (CHINH, BaoGia, ChienDich, CoHoi, CongViec, CongViecKhach, DonHang, GiaiDoan, KhachHang, NguonKhach, NhatKy, NhomKhach,
                     TraoDoi)

DONG = "bao_cao_khach"
KIEU = ("tong_quan", "chuyen_doi", "chan_dung", "chu_ky", "mua_hang")
LOAI_KHACH = {"ca_nhan": "Cá nhân", "tiem": "Tiệm / cửa hàng", "doanh_nghiep": "Doanh nghiệp", "dai_ly": "Đại lý"}
GIOI_TINH = {"nam": "Nam", "nu": "Nữ", "khac": "Khác"}
TUOI = [("Dưới 18", 0, 18), ("18–25", 18, 26), ("26–30", 26, 31), ("31–35", 31, 36), ("36–40", 36, 41), ("41–50", 41, 51), ("Trên 50", 51, 200)]


def _dk(s: Session, nd: NguoiDangDung, L: dict, theo_ky: bool = True) -> tuple[list, list[int] | None, tuple]:
    pv = BC.pham_vi(s, nd, DONG)
    a, b = BC.ky(L, "tg")
    dk = [KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH]
    if theo_ky:
        dk += BC.dk_luc(KhachHang.tao_luc, a, b)
    if pv is not None:
        dk.append(KhachHang.phu_trach_id.in_(pv))
    pt = BC._int(L.get("phu_trach_id"), "Người phụ trách")
    if pt is not None:
        dk.append(KhachHang.phu_trach_id == pt if pt else KhachHang.phu_trach_id.is_(None))
    for khoa, cot in (("nhom_id", KhachHang.nhom_id), ("nguon_id", KhachHang.nguon_id)):
        v = BC._int(L.get(khoa), khoa)
        if v:
            dk.append(cot == v)
    return dk, pv, (a, b)


def _ten(s: Session, bang, ct: int) -> dict:
    return dict(s.execute(select(bang.id, bang.ten).where(bang.cong_ty_id == ct)).all())


def _nhom_dem(pairs, ten: dict | None, rong: str) -> list[dict]:
    """[(khoá, số)] -> [{"ten", "gt"}] sắp giảm dần; khoá None -> chữ 'rong'; ten None = khoá chính là tên (vd tỉnh)."""
    ra = {}
    for k, v in pairs:
        t = rong if k is None else (str(k) if ten is None else ten.get(k, rong))
        ra[t] = ra.get(t, 0) + int(v or 0)
    return sorted(({"ten": t, "gt": v} for t, v in ra.items() if v), key=lambda x: -x["gt"])


def _ngay_vn(d: datetime) -> date:
    if d.tzinfo is None:
        from datetime import timezone
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(GIO_VN).date()


def _theo_ngay(ds_luc: list, a: date | None, b: date | None) -> tuple[list[str], list[int]]:
    """Đếm theo ngày (kỳ ≤ 62 ngày) hoặc theo tháng (kỳ dài / mọi lúc)."""
    ngay = [_ngay_vn(x) for x in ds_luc]
    if not a:
        a = min(ngay) if ngay else BC.hom_nay()
    if not b:
        b = BC.hom_nay() + timedelta(days=1)
    if (b - a).days <= 62:
        nhan = [a + timedelta(days=i) for i in range((b - a).days)]
        dem = {d: 0 for d in nhan}
        for d in ngay:
            if d in dem:
                dem[d] += 1
        return [d.strftime("%d/%m") for d in nhan], [dem[d] for d in nhan]
    thang, d = [], date(a.year, a.month, 1)
    while d < b:
        thang.append((d.year, d.month))
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    dem = {t: 0 for t in thang}
    for d in ngay:
        if (d.year, d.month) in dem:
            dem[(d.year, d.month)] += 1
    return [f"{m:02d}/{y}" for y, m in thang], [dem[t] for t in thang]


# ---------------------------------------------------------------- 1. Tổng quan
def tong_quan(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    ct = nd.cong_ty_id
    dk, pv, (a, b) = _dk(s, nd, L)
    ds = s.execute(select(KhachHang.id, KhachHang.tao_luc, KhachHang.giai_doan_id, KhachHang.phu_trach_id).where(*dk)).all()
    nhan, gt = _theo_ngay([x.tao_luc for x in ds], a, b)
    gd = s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == ct).order_by(GiaiDoan.thu_tu, GiaiDoan.id)).all()
    ten_nd = BC.ten_nguoi(s, ct)
    pb_cua, ten_pb = BC.phong_cua(s, ct)
    mqh = {g.id: 0 for g in gd}
    nv: dict = {}
    pb: dict = {}
    for x in ds:
        mqh[x.giai_doan_id] = mqh.get(x.giai_doan_id, 0) + 1
        for bang, k in ((nv, x.phu_trach_id), (pb, pb_cua.get(x.phu_trach_id) if x.phu_trach_id else None)):
            dong = bang.setdefault(k, {})
            dong[x.giai_doan_id] = dong.get(x.giai_doan_id, 0) + 1
    cot = [{"id": g.id, "ten": g.ten, "mau": g.mau} for g in gd if mqh.get(g.id) or not g.an]

    def ma_tran(bang, ten, rong):
        ra = [{"ma": k or 0, "ten": ten.get(k, rong) if k else rong, "tong": sum(v.values()), "o": [v.get(c["id"], 0) for c in cot]} for k, v in bang.items()]
        return sorted(ra, key=lambda x: (-x["tong"], x["ten"]))

    return {"kieu": "tong_quan", **_ky_ra(a, b), "tong": len(ds), "tang_truong": {"nhan": nhan, "gt": gt},
            "theo_mqh": [{"ten": c["ten"], "mau": c["mau"], "gt": mqh.get(c["id"], 0)} for c in cot],
            "cot_mqh": cot, "nhan_vien": ma_tran(nv, ten_nd, "Chưa phụ trách"),
            "phong_ban": ma_tran(pb, ten_pb, "Chưa có phòng ban"), "tai_duoc": nd.co("download_bao_cao")}


def _ky_ra(a, b) -> dict:
    return {"tu": a.isoformat() if a else None, "den": (b - timedelta(days=1)).isoformat() if b else None}


# ---------------------------------------------------------------- 2. Tỷ lệ chuyển đổi (phễu 5 bước)
def chuyen_doi(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Khách mới (tạo trong kỳ) -> Tương tác -> Hoạt động (công việc / cơ hội) -> Đơn hàng -> Doanh thu. Tương tác / đơn tính MỌI LÚC
    sau khi khách được tạo (để thấy khách mới tháng này đã đi được tới đâu)."""
    ct = nd.cong_ty_id
    dk, pv, (a, b) = _dk(s, nd, L)
    goc = select(KhachHang.id).where(*dk)
    ten_nguon = _ten(s, NguonKhach, ct)
    moi = s.execute(select(KhachHang.nguon_id, func.count()).where(*dk).group_by(KhachHang.nguon_id)).all()
    tong = sum(n for _, n in moi)
    td = dict(s.execute(select(TraoDoi.loai, func.count(func.distinct(TraoDoi.khach_id))).where(
        TraoDoi.khach_id.in_(goc), TraoDoi.xoa_luc.is_(None), TraoDoi.loai.in_(("ghi_chu", "cuoc_goi"))).group_by(TraoDoi.loai)).all())
    td_kh = s.scalar(select(func.count(func.distinct(TraoDoi.khach_id))).where(
        TraoDoi.khach_id.in_(goc), TraoDoi.xoa_luc.is_(None), TraoDoi.loai.in_(("ghi_chu", "cuoc_goi"))))
    cv = s.scalar(select(func.count(func.distinct(CongViecKhach.khach_id))).join(CongViec, CongViec.id == CongViecKhach.cong_viec_id).where(
        CongViecKhach.khach_id.in_(goc), CongViec.xoa_luc.is_(None), CongViec.trang_thai != "huy"))
    ch = s.scalar(select(func.count(func.distinct(CoHoi.khach_id))).where(CoHoi.khach_id.in_(goc), CoHoi.xoa_luc.is_(None)))
    hd_kh = s.scalar(select(func.count(func.distinct(KhachHang.id))).where(KhachHang.id.in_(goc), (
        KhachHang.id.in_(select(CongViecKhach.khach_id).join(CongViec, CongViec.id == CongViecKhach.cong_viec_id).where(
            CongViec.xoa_luc.is_(None), CongViec.trang_thai != "huy"))) | KhachHang.id.in_(select(CoHoi.khach_id).where(CoHoi.xoa_luc.is_(None)))))
    bg = s.scalar(select(func.count(BaoGia.id)).where(BaoGia.khach_id.in_(goc), BaoGia.xoa_luc.is_(None)))
    bg_kh = s.scalar(select(func.count(func.distinct(BaoGia.khach_id))).where(BaoGia.khach_id.in_(goc), BaoGia.xoa_luc.is_(None)))
    don = s.execute(select(func.count(DonHang.id), func.count(func.distinct(DonHang.khach_id)), func.coalesce(func.sum(DonHang.tong_cong), 0),
                           func.coalesce(func.sum(DonHang.da_thu), 0)).where(DonHang.khach_id.in_(goc), DonHang.trang_thai.in_(BC.DON_TINH))).one()
    dt_nguon = s.execute(select(KhachHang.nguon_id, func.sum(DonHang.tong_cong)).join(KhachHang, KhachHang.id == DonHang.khach_id).where(
        DonHang.khach_id.in_(goc), DonHang.trang_thai.in_(BC.DON_TINH)).group_by(KhachHang.nguon_id)).all()
    buoc = [
        {"ten": "Khách hàng mới", "so": tong, "chi_tiet": _nhom_dem(moi, ten_nguon, "Chưa có nguồn")},
        {"ten": "Tương tác", "so": td_kh or 0, "chi_tiet": [{"ten": "Ghi chú", "gt": td.get("ghi_chu", 0)}, {"ten": "Cuộc gọi", "gt": td.get("cuoc_goi", 0)}]},
        {"ten": "Hoạt động", "so": hd_kh or 0, "chi_tiet": [{"ten": "Công việc", "gt": cv or 0}, {"ten": "Cơ hội (chiến dịch)", "gt": ch or 0}]},
        {"ten": "Đơn hàng", "so": don[1], "chi_tiet": [{"ten": "Báo giá", "gt": bg or 0, "phu": f"{bg_kh or 0} khách"}, {"ten": "Đơn hàng", "gt": don[0], "phu": f"{don[1]} khách mua"}]},
        {"ten": "Doanh thu", "so": int(don[2]), "tien": True, "chi_tiet": _nhom_dem(dt_nguon, ten_nguon, "Chưa có nguồn"),
         "da_thu": int(don[3])},
    ]
    return {"kieu": "chuyen_doi", **_ky_ra(a, b), "buoc": buoc, "tai_duoc": nd.co("download_bao_cao"),
            "ty_le_don_khach": round(don[0] / don[1], 2) if don[1] else 0}


# ---------------------------------------------------------------- 3. Chân dung khách hàng
def _tuoi(ngay_sinh: str, hom_nay: date) -> int | None:
    try:
        d = date.fromisoformat((ngay_sinh or "")[:10])
    except ValueError:
        return None
    t = hom_nay.year - d.year - ((hom_nay.month, hom_nay.day) < (d.month, d.day))
    return t if 0 <= t < 120 else None


def chan_dung(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Số lượng = khách tạo trong kỳ. Doanh thu = đơn có ngày đặt trong kỳ (mọi khách trong phạm vi), chia theo đặc điểm của khách."""
    ct = nd.cong_ty_id
    dk, pv, (a, b) = _dk(s, nd, L)
    dk_moi_luc, _, _ = _dk(s, nd, L, theo_ky=False)
    ds = s.execute(select(KhachHang.id, KhachHang.nguon_id, KhachHang.nhom_id, KhachHang.loai_khach, KhachHang.tinh, KhachHang.gioi_tinh,
                          KhachHang.ngay_sinh, KhachHang.phu_trach_id).where(*dk)).all()
    don = s.execute(select(KhachHang.nguon_id, KhachHang.nhom_id, KhachHang.loai_khach, KhachHang.tinh, DonHang.tong_cong)
                    .join(KhachHang, KhachHang.id == DonHang.khach_id).where(
                        *dk_moi_luc, DonHang.trang_thai.in_(BC.DON_TINH), *BC.dk_ngay(DonHang.ngay_dat, a, b))).all()
    ten_nguon, ten_nhom = _ten(s, NguonKhach, ct), _ten(s, NhomKhach, ct)
    hn = BC.hom_nay()

    def dem(f, ten, rong, nguon=ds):
        return _nhom_dem([(f(x), 1) for x in nguon], ten, rong)

    def tien(f, ten, rong):
        return _nhom_dem([(f(x), x.tong_cong) for x in don], ten, rong)

    tinh = dem(lambda x: (x.tinh or "").strip() or None, None, "Chưa có tỉnh")
    tuoi = {t: 0 for t, _, _ in TUOI}
    khong_ro = 0
    for x in ds:
        t = _tuoi(x.ngay_sinh, hn) if x.loai_khach == "ca_nhan" else None
        if t is None:
            khong_ro += x.loai_khach == "ca_nhan"
            continue
        for ten, tu, den in TUOI:
            if tu <= t < den:
                tuoi[ten] += 1
    # Theo chiến dịch: khách (trong danh sách) có cơ hội ở chiến dịch nào
    ids = select(KhachHang.id).where(*dk)
    cd = s.execute(select(CoHoi.chien_dich_id, func.count(func.distinct(CoHoi.khach_id))).where(CoHoi.khach_id.in_(ids), CoHoi.xoa_luc.is_(None))
                   .group_by(CoHoi.chien_dich_id)).all()
    ten_cd = {i: f"{m} · {t}" for i, m, t in s.execute(select(ChienDich.id, ChienDich.ma, ChienDich.ten).where(ChienDich.cong_ty_id == ct))}
    # Tạo mới vs đã mua (theo người phụ trách): khách tạo trong kỳ / trong số đó đã có đơn
    co_don = set(s.scalars(select(DonHang.khach_id).where(DonHang.khach_id.in_(ids), DonHang.trang_thai.in_(BC.DON_TINH))))
    ten_nd = BC.ten_nguoi(s, ct)
    nv: dict = {}
    for x in ds:
        d = nv.setdefault(x.phu_trach_id, [0, 0])
        d[0] += 1
        d[1] += x.id in co_don
    nv_ds = sorted(({"ten": ten_nd.get(k, "Chưa phụ trách") if k else "Chưa phụ trách", "moi": v[0], "da_mua": v[1]} for k, v in nv.items()),
                   key=lambda x: -x["moi"])
    return {"kieu": "chan_dung", **_ky_ra(a, b), "tong": len(ds), "tai_duoc": nd.co("download_bao_cao"),
            "so_nguon": dem(lambda x: x.nguon_id, ten_nguon, "Chưa có nguồn"), "tien_nguon": tien(lambda x: x.nguon_id, ten_nguon, "Chưa có nguồn"),
            "so_nhom": dem(lambda x: x.nhom_id, ten_nhom, "Chưa có nhóm"), "tien_nhom": tien(lambda x: x.nhom_id, ten_nhom, "Chưa có nhóm"),
            "so_loai": dem(lambda x: x.loai_khach, LOAI_KHACH, "Khác"), "tien_loai": tien(lambda x: x.loai_khach, LOAI_KHACH, "Khác"),
            "so_tinh": tinh[:10], "tien_tinh": tien(lambda x: (x.tinh or "").strip() or None, None, "Chưa có tỉnh")[:10],
            "gioi_tinh": dem(lambda x: x.gioi_tinh or None, GIOI_TINH, "Chưa rõ"),
            "tuoi": [{"ten": t, "gt": v} for t, v in tuoi.items()], "tuoi_khong_ro": khong_ro,
            "chien_dich": _nhom_dem(cd, ten_cd, "?")[:10], "nhan_vien": nv_ds}


# ---------------------------------------------------------------- 4. Chu kỳ khách hàng
def chu_ky(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Khách tạo trong kỳ mất bao nhiêu ngày để sang mối quan hệ X (lấy mốc từ nhật ký đổi mối quan hệ; tạo ra đã ở X = 0 ngày).
    Bảng: dòng = ngày tạo (kỳ ≤ 31 ngày) hoặc tuần tạo; cột = ngày thứ 1…N, ô = % khách của dòng đã sang X tới ngày đó (cộng dồn)."""
    ct = nd.cong_ty_id
    dich = BC._int(L.get("mqh_dich"), "Mối quan hệ đích")
    gd = {g.id: g.ten for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == ct))}
    if not dich or dich not in gd:
        dich = None
    n = BC._int(L.get("so_ngay"), "Số ngày giám sát", 1, 90) or 30
    dk, pv, (a, b) = _dk(s, nd, L)
    ds = s.execute(select(KhachHang.id, KhachHang.tao_luc, KhachHang.giai_doan_id).where(*dk)).all()
    if not dich:
        return {"kieu": "chu_ky", **_ky_ra(a, b), "mqh_dich": None, "so_ngay": n, "tong": len(ds), "dong": [], "tb_ngay": None, "da_chuyen": 0,
                "tai_duoc": nd.co("download_bao_cao")}
    ids = [x.id for x in ds]
    toi: dict[int, datetime] = {}
    for i in range(0, len(ids), 900):
        for kid, sau, luc in s.execute(select(NhatKy.doi_tuong_id, NhatKy.sau, NhatKy.luc).where(
                NhatKy.cong_ty_id == ct, NhatKy.doi_tuong == "khach", NhatKy.hanh_dong == "doi_giai_doan",
                NhatKy.doi_tuong_id.in_(ids[i:i + 900])).order_by(NhatKy.luc)):
            if (sau or {}).get("giai_doan_id") == dich and kid not in toi:
                toi[kid] = luc
    # Khách tạo ra đã ở X mà chưa từng đổi -> 0 ngày.
    co_doi = set()
    for i in range(0, len(ids), 900):
        co_doi |= set(s.scalars(select(NhatKy.doi_tuong_id).where(NhatKy.cong_ty_id == ct, NhatKy.doi_tuong == "khach",
                                                                   NhatKy.hanh_dong == "doi_giai_doan", NhatKy.doi_tuong_id.in_(ids[i:i + 900]))))
    so_ngay: dict[int, int] = {}
    for x in ds:
        if x.id in toi:
            so_ngay[x.id] = max(0, (_ngay_vn(toi[x.id]) - _ngay_vn(x.tao_luc)).days)
        elif x.giai_doan_id == dich and x.id not in co_doi:
            so_ngay[x.id] = 0
    theo_tuan = not a or not b or (b - a).days > 31
    nhom: dict = {}
    for x in ds:
        d = _ngay_vn(x.tao_luc)
        khoa = d - timedelta(days=d.weekday()) if theo_tuan else d
        nhom.setdefault(khoa, []).append(so_ngay.get(x.id))
    hn = BC.hom_nay()
    dong = []
    for khoa in sorted(nhom):
        v = nhom[khoa]
        o = []
        for ngay in range(1, n + 1):
            if (khoa + timedelta(days=ngay - 1)) > hn:
                o.append(None)  # chưa tới ngày đó
            else:
                o.append(BC.pt(sum(1 for x in v if x is not None and x < ngay), len(v)))
        dong.append({"nhan": ("Tuần " if theo_tuan else "") + khoa.strftime("%d/%m/%Y"), "so": len(v), "o": o})
    da = [x for x in so_ngay.values()]
    return {"kieu": "chu_ky", **_ky_ra(a, b), "mqh_dich": dich, "ten_dich": gd[dich], "so_ngay": n, "tong": len(ds),
            "da_chuyen": len(da), "tb_ngay": round(sum(da) / len(da), 1) if da else None, "dong": dong, "theo_tuan": theo_tuan,
            "tai_duoc": nd.co("download_bao_cao")}


# ---------------------------------------------------------------- 5. Thời gian mua hàng
def mua_hang(s: Session, nd: NguoiDangDung, L: dict, toi_da: int = 1000) -> dict:
    """Khách có đơn (Đã duyệt / Hoàn thành) đặt trong kỳ: doanh thu + số đơn trong kỳ, lần mua đầu / gần nhất (mọi lúc). Sắp doanh thu giảm.
    trang_thai="chua_mua": khách (tạo trong kỳ) chưa có đơn nào."""
    ct = nd.cong_ty_id
    dk, pv, (a, b) = _dk(s, nd, L, theo_ky=False)
    ten_nguon, ten_nhom, ten_nd = _ten(s, NguonKhach, ct), _ten(s, NhomKhach, ct), BC.ten_nguoi(s, ct)
    if L.get("trang_thai") == "chua_mua":
        dk2, _, _ = _dk(s, nd, L)
        co = select(DonHang.khach_id).where(DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH))
        ds = s.execute(select(KhachHang).where(*dk2, KhachHang.id.not_in(co)).order_by(KhachHang.tao_luc.desc()).limit(toi_da + 1)).scalars().all()
        dem = s.scalar(select(func.count()).select_from(KhachHang).where(*dk2, KhachHang.id.not_in(co)))
        return {"kieu": "mua_hang", "trang_thai": "chua_mua", **_ky_ra(a, b), "so": dem, "tai_duoc": nd.co("download_bao_cao"),
                "khach": [{"id": k.id, "ma": k.ma_kh, "ten": k.ten, "nguon": ten_nguon.get(k.nguon_id, ""), "nhom": ten_nhom.get(k.nhom_id, ""),
                           "phu_trach": ten_nd.get(k.phu_trach_id, "") if k.phu_trach_id else "", "doanh_thu": 0, "so_don": 0,
                           "dau": None, "cuoi": None} for k in ds[:toi_da]], "tong_doanh_thu": 0, "tong_don": 0}
    q = (select(KhachHang.id, KhachHang.ma_kh, KhachHang.ten, KhachHang.nguon_id, KhachHang.nhom_id, KhachHang.phu_trach_id,
                func.sum(DonHang.tong_cong).label("dt"), func.count(DonHang.id).label("n"))
         .join(DonHang, DonHang.khach_id == KhachHang.id)
         .where(*dk, DonHang.trang_thai.in_(BC.DON_TINH), *BC.dk_ngay(DonHang.ngay_dat, a, b))
         .group_by(KhachHang.id, KhachHang.ma_kh, KhachHang.ten, KhachHang.nguon_id, KhachHang.nhom_id, KhachHang.phu_trach_id))
    ds = s.execute(q.order_by(func.sum(DonHang.tong_cong).desc())).all()
    ids = [x.id for x in ds[:toi_da]]
    moc = {}
    for i in range(0, len(ids), 900):
        for kid, dau, cuoi in s.execute(select(DonHang.khach_id, func.min(DonHang.ngay_dat), func.max(DonHang.ngay_dat)).where(
                DonHang.khach_id.in_(ids[i:i + 900]), DonHang.trang_thai.in_(BC.DON_TINH)).group_by(DonHang.khach_id)):
            moc[kid] = (dau, cuoi)
    return {"kieu": "mua_hang", "trang_thai": "da_mua", **_ky_ra(a, b), "so": len(ds), "tai_duoc": nd.co("download_bao_cao"),
            "tong_doanh_thu": int(sum(x.dt or 0 for x in ds)), "tong_don": sum(x.n for x in ds),
            "khach": [{"id": x.id, "ma": x.ma_kh, "ten": x.ten, "nguon": ten_nguon.get(x.nguon_id, ""), "nhom": ten_nhom.get(x.nhom_id, ""),
                       "phu_trach": ten_nd.get(x.phu_trach_id, "") if x.phu_trach_id else "", "doanh_thu": int(x.dt or 0), "so_don": x.n,
                       "dau": moc.get(x.id, (None, None))[0].isoformat() if moc.get(x.id) else None,
                       "cuoi": moc.get(x.id, (None, None))[1].isoformat() if moc.get(x.id) else None} for x in ds[:toi_da]]}


HAM = {"tong_quan": tong_quan, "chuyen_doi": chuyen_doi, "chan_dung": chan_dung, "chu_ky": chu_ky, "mua_hang": mua_hang}


def bao_cao(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    kieu = L.get("kieu") or "tong_quan"
    if kieu not in HAM:
        raise HTTPException(400, "Kiểu báo cáo không hợp lệ.")
    return HAM[kieu](s, nd, L)


def xuat(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    BC.can_tai(nd)
    kieu = L.get("kieu") or "tong_quan"
    if kieu == "mua_hang":
        d = mua_hang(s, nd, L, toi_da=20000)
        trang = [("Thoi gian mua hang", ["Mã KH", "Khách hàng", "Nguồn", "Nhóm", "Người phụ trách", "Doanh thu", "Số đơn", "Mua lần đầu", "Mua gần nhất"],
                  [[k["ma"], k["ten"], k["nguon"], k["nhom"], k["phu_trach"], k["doanh_thu"], k["so_don"], k["dau"] or "", k["cuoi"] or ""] for k in d["khach"]])]
    elif kieu == "tong_quan":
        d = tong_quan(s, nd, L)
        cot = ["Tổng KH"] + [c["ten"] for c in d["cot_mqh"]]
        trang = [("Theo MQH", ["Mối quan hệ", "Số khách"], [[x["ten"], x["gt"]] for x in d["theo_mqh"]]),
                 ("Nhan vien x MQH", ["Nhân viên"] + cot, [[x["ten"], x["tong"], *x["o"]] for x in d["nhan_vien"]]),
                 ("Phong ban x MQH", ["Phòng ban"] + cot, [[x["ten"], x["tong"], *x["o"]] for x in d["phong_ban"]])]
    elif kieu == "chuyen_doi":
        d = chuyen_doi(s, nd, L)
        trang = [("Ty le chuyen doi", ["Bước", "Số", "Chi tiết", "Số chi tiết"],
                  [[b["ten"], b["so"], c["ten"], c["gt"]] for b in d["buoc"] for c in (b["chi_tiet"] or [{"ten": "", "gt": ""}])])]
    elif kieu == "chan_dung":
        d = chan_dung(s, nd, L)
        trang = [(t, ["Nhóm", "Giá trị"], [[x["ten"], x["gt"]] for x in d[k]]) for t, k in (
            ("So luong theo nguon", "so_nguon"), ("Doanh thu theo nguon", "tien_nguon"), ("So luong theo nhom", "so_nhom"),
            ("Doanh thu theo nhom", "tien_nhom"), ("Theo loai khach", "so_loai"), ("Theo tinh", "so_tinh"), ("Gioi tinh", "gioi_tinh"),
            ("Do tuoi", "tuoi"), ("Chien dich", "chien_dich"))]
        trang.append(("Tao moi va da mua", ["Nhân viên", "KH tạo mới", "Đã mua"], [[x["ten"], x["moi"], x["da_mua"]] for x in d["nhan_vien"]]))
    else:
        d = chu_ky(s, nd, L)
        trang = [("Chu ky khach hang", ["Ngày tạo", "Số KH"] + [f"Ngày {i}" for i in range(1, d["so_ngay"] + 1)],
                  [[x["nhan"], x["so"], *[("" if v is None else v) for v in x["o"]]] for x in d["dong"]])]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": "khach_hang", "kieu": kieu})
    return BC.excel(trang)


def chi_tiet(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Danh sách khách sau 1 ô của ma trận MQH (nguoi = người phụ trách, 0 = chưa phụ trách; mqh = id)."""
    dk, pv, _ = _dk(s, nd, L)
    nguoi = L.get("nguoi")
    if nguoi not in (None, ""):
        x = BC._int(nguoi, "Người")
        dk.append(KhachHang.phu_trach_id == x if x else KhachHang.phu_trach_id.is_(None))
    mqh = BC._int(L.get("mqh"), "Mối quan hệ")
    if mqh:
        dk.append(KhachHang.giai_doan_id == mqh)
    ds = s.scalars(select(KhachHang).where(*dk).order_by(KhachHang.tao_luc.desc()).limit(BC.TOI_DA_CHI_TIET + 1)).all()
    ten = BC.ten_nguoi(s, nd.cong_ty_id)
    dem = s.scalar(select(func.count()).select_from(KhachHang).where(*dk))
    return {"tieu_de": "Khách hàng", "so": dem, "khach": [{"id": k.id, "ma": k.ma_kh, "ten": k.ten, "phu_trach": ten.get(k.phu_trach_id, "") if k.phu_trach_id else "",
                                                            "don": 0, "gia_tri": 0} for k in ds[:BC.TOI_DA_CHI_TIET]]}
