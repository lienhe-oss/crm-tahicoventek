"""Báo cáo Phòng ban + Nhân viên (08/12/2026 Lượt 5C) — khảo sát lượt 5 mục 5.3, 5.4.

Phòng ban (chọn phòng = phòng đó + phòng con; "Tất cả" = mọi người trong phạm vi): Tổng quan · Thống kê tổng hợp · Khách hàng tạo mới.
Nhân viên (chọn 1 người trong phạm vi, mặc định chính mình): Tổng quan · Báo cáo công việc (kế hoạch vs phát sinh) · Thống kê tổng hợp ·
Khách hàng tạo mới. Quyền: dòng "Phòng ban / Nhân viên" (bao_cao_nhan_vien).
"""
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import bao_cao as BC
from . import quyen as Q
from .bao_cao_khach import _nhom_dem, _ten, _theo_ngay
from .bao_mat import NguoiDangDung
from .khach import _iso, ghi_nhat_ky
from .models import (CHINH, BaoGia, BoPhan, CongViec, CongViecKhach, DonHang, GiaiDoan, KhachHang, NguoiDung, NguonKhach, ThanhVien,
                     TraoDoi)

DONG = "bao_cao_nhan_vien"
TT_CV = {"moi": "Mới giao", "dang_lam": "Đang thực hiện", "cho_xac_nhan": "Chờ xác nhận", "xong": "Đã hoàn thành", "huy": "Huỷ"}


# ---------------------------------------------------------------- chọn người
def _nguoi_cong_ty(s: Session, ct: int) -> list:
    return s.execute(select(ThanhVien.nguoi_dung_id, NguoiDung.ho_ten, ThanhVien.bo_phan_id, ThanhVien.chuc_vu, ThanhVien.dang_dung)
                     .join(NguoiDung, NguoiDung.id == ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == ct).order_by(NguoiDung.ho_ten)).all()


def lua_chon(s: Session, nd: NguoiDangDung, pv: list[int] | None) -> dict:
    """Danh sách người + phòng ban được chọn trong ô lọc (theo phạm vi)."""
    ct = nd.cong_ty_id
    ds = [x for x in _nguoi_cong_ty(s, ct) if pv is None or x.nguoi_dung_id in pv]
    _, ten_pb = BC.phong_cua(s, ct)
    phong = sorted({x.bo_phan_id for x in ds if x.bo_phan_id})
    if pv is None:
        phong = list(s.scalars(select(BoPhan.id).where(BoPhan.cong_ty_id == ct).order_by(BoPhan.thu_tu, BoPhan.id)))
    return {"nguoi": [{"id": x.nguoi_dung_id, "ten": x.ho_ten, "bo_phan": ten_pb.get(x.bo_phan_id, ""), "dang_dung": bool(x.dang_dung)} for x in ds],
            "phong_ban": [{"id": i, "ten": ten_pb.get(i, "?")} for i in phong]}


def _nguoi_phong(s: Session, nd: NguoiDangDung, L: dict, pv: list[int] | None) -> tuple[list[int], int | None]:
    ct = nd.cong_ty_id
    pb = BC._int(L.get("phong_ban_id"), "Phòng ban")
    ds = _nguoi_cong_ty(s, ct)
    if pb:
        if not s.scalar(select(BoPhan.id).where(BoPhan.id == pb, BoPhan.cong_ty_id == ct)):
            raise HTTPException(400, "Phòng ban không hợp lệ.")
        con = Q.phong_con(s, ct, pb)
        ds = [x for x in ds if x.bo_phan_id in con]
    ids = [x.nguoi_dung_id for x in ds if pv is None or x.nguoi_dung_id in pv]
    return ids, pb


def _mot_nguoi(nd: NguoiDangDung, L: dict, pv: list[int] | None) -> int:
    nid = BC._int(L.get("nguoi_id"), "Nhân viên") or nd.nguoi.id
    if pv is not None and nid not in pv:
        raise HTTPException(403, "Bạn không được xem báo cáo của người này.")
    return nid


# ---------------------------------------------------------------- số liệu dùng chung
def _tien(s: Session, ct: int, ids: list[int], a, b) -> dict:
    """{người: {muc_tieu, doanh_so, doanh_thu, da_thu, don}}"""
    don = BC.so_don(s, ct, a, b, ids)
    thu = BC.da_thu(s, ct, a, b, ids)
    mt = BC.muc_tieu_ky(s, ct, a, b, ids)
    return {i: {"muc_tieu": mt.get(i, 0), "doanh_so": don.get(i, {}).get("doanh_so", 0), "doanh_thu": don.get(i, {}).get("doanh_thu", 0),
                "da_thu": thu.get(i, 0), "don": don.get(i, {}).get("don", 0)} for i in ids}


def _cong(ds: list[dict], khoa: list[str]) -> dict:
    return {k: sum(x[k] for x in ds) for k in khoa}


def _doanh_thu_ngay(s: Session, ct: int, ids: list[int], a: date, b: date) -> list[int]:
    ra = {a + timedelta(days=i): 0 for i in range((b - a).days)}
    if ids:
        for d, v in s.execute(select(DonHang.ngay_dat, func.sum(DonHang.tong_cong)).where(
                DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH), DonHang.nguoi_thuc_hien_id.in_(ids),
                DonHang.ngay_dat >= a, DonHang.ngay_dat < b).group_by(DonHang.ngay_dat)):
            if d in ra:
                ra[d] = int(v or 0)
    return list(ra.values())


def _tong_quan(s: Session, nd: NguoiDangDung, ids: list[int], a, b) -> dict:
    ct = nd.cong_ty_id
    ten = BC.ten_nguoi(s, ct)
    t = _tien(s, ct, ids, a, b)
    dong = sorted(({"id": i, "ten": ten.get(i, "?"), **v} for i, v in t.items()), key=lambda x: (-x["doanh_thu"], x["ten"]))
    tong = _cong(dong, ["muc_tieu", "doanh_so", "doanh_thu", "da_thu", "don"])
    ra = {"nhan_vien": dong, "tong": tong}
    # So sánh doanh thu theo ngày: kỳ này vs kỳ trước cùng độ dài (chỉ khi kỳ ≤ 62 ngày)
    if a and b and (b - a).days <= 62:
        n = (b - a).days
        ra["so_sanh"] = {"nhan": [(a + timedelta(days=i)).strftime("%d/%m") for i in range(n)],
                         "ky_nay": _doanh_thu_ngay(s, ct, ids, a, b), "ky_truoc": _doanh_thu_ngay(s, ct, ids, a - timedelta(days=n), a)}
    return ra


def _tong_hop(s: Session, nd: NguoiDangDung, ids: list[int], a, b) -> list[dict]:
    """Bảng theo người: KH phụ trách (hiện tại) · Tìm mới (khách người đó tạo trong kỳ) · Ghi chú · Cuộc gọi · Công việc (việc người đó làm có hạn
    trong kỳ / đã xong) · Báo giá · Đơn · Doanh thu · Đã thu."""
    ct = nd.cong_ty_id
    if not ids:
        return []
    ten = BC.ten_nguoi(s, ct)
    pb_cua, ten_pb = BC.phong_cua(s, ct)

    def dem(q):
        return {k: int(v or 0) for k, v in s.execute(q)}

    kh = dem(select(KhachHang.phu_trach_id, func.count()).where(KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH,
                                                               KhachHang.phu_trach_id.in_(ids)).group_by(KhachHang.phu_trach_id))
    moi = dem(select(KhachHang.tao_boi_id, func.count()).where(KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.tao_boi_id.in_(ids),
                                                              *BC.dk_luc(KhachHang.tao_luc, a, b)).group_by(KhachHang.tao_boi_id))
    td = {}
    for nid, loai, n in s.execute(select(TraoDoi.nguoi_dung_id, TraoDoi.loai, func.count()).where(
            TraoDoi.cong_ty_id == ct, TraoDoi.xoa_luc.is_(None), TraoDoi.nguoi_dung_id.in_(ids), TraoDoi.loai.in_(("ghi_chu", "cuoc_goi")),
            *BC.dk_luc(TraoDoi.tao_luc, a, b)).group_by(TraoDoi.nguoi_dung_id, TraoDoi.loai)):
        td[(nid, loai)] = n
    cv = dem(select(CongViec.nguoi_lam_id, func.count()).where(CongViec.cong_ty_id == ct, CongViec.xoa_luc.is_(None), CongViec.trang_thai != "huy",
                                                              CongViec.nguoi_lam_id.in_(ids), *BC.dk_luc(CongViec.ket_thuc, a, b)).group_by(CongViec.nguoi_lam_id))
    bg = dem(select(BaoGia.nguoi_thuc_hien_id, func.count()).where(BaoGia.cong_ty_id == ct, BaoGia.xoa_luc.is_(None), BaoGia.nguoi_thuc_hien_id.in_(ids),
                                                                  *BC.dk_ngay(BaoGia.ngay_tao, a, b)).group_by(BaoGia.nguoi_thuc_hien_id))
    t = _tien(s, ct, ids, a, b)
    ra = [{"id": i, "ten": ten.get(i, "?"), "phong": ten_pb.get(pb_cua.get(i), ""), "khach": kh.get(i, 0), "tim_moi": moi.get(i, 0),
           "ghi_chu": td.get((i, "ghi_chu"), 0), "goi": td.get((i, "cuoc_goi"), 0), "cong_viec": cv.get(i, 0), "bao_gia": bg.get(i, 0),
           "don": t[i]["don"], "doanh_thu": t[i]["doanh_thu"], "da_thu": t[i]["da_thu"]} for i in ids]
    return sorted(ra, key=lambda x: (-x["doanh_thu"], -x["khach"], x["ten"]))


COT_TH = [("khach", "KH phụ trách"), ("tim_moi", "Tìm mới"), ("ghi_chu", "Ghi chú"), ("goi", "Cuộc gọi"), ("cong_viec", "Công việc"),
          ("bao_gia", "Báo giá"), ("don", "Đơn hàng"), ("doanh_thu", "Doanh thu"), ("da_thu", "Đã thu")]


def _khach_moi(s: Session, nd: NguoiDangDung, ids: list[int], a, b) -> dict:
    """Khách tạo mới trong kỳ mà người phụ trách thuộc danh sách."""
    ct = nd.cong_ty_id
    dk = [KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH, KhachHang.phu_trach_id.in_(ids or [-1]),
          *BC.dk_luc(KhachHang.tao_luc, a, b)]
    ds = s.execute(select(KhachHang.nguon_id, KhachHang.tao_luc).where(*dk)).all()
    nhan, gt = _theo_ngay([x.tao_luc for x in ds], a, b)
    return {"tong": len(ds), "theo_nguon": _nhom_dem([(x.nguon_id, 1) for x in ds], _ten(s, NguonKhach, ct), "Chưa có nguồn"),
            "theo_ngay": {"nhan": nhan, "gt": gt}}


def _ky_ra(a, b) -> dict:
    return {"tu": a.isoformat() if a else None, "den": (b - timedelta(days=1)).isoformat() if b else None}


# ---------------------------------------------------------------- Báo cáo công việc (1 người): kế hoạch vs phát sinh
def _cong_viec(s: Session, nd: NguoiDangDung, nid: int, a, b) -> dict:
    """Kế hoạch = việc của người đó TẠO TRƯỚC ngày đầu kỳ, có hạn kết thúc trong kỳ. Phát sinh = việc tạo trong kỳ.
    (Phần mềm cũ: tiêu đề in "undefined%" khi trống -> ở đây trống thì 0 việc, không có %.)"""
    ct = nd.cong_ty_id
    if not a or not b:
        raise HTTPException(400, "Báo cáo công việc cần chọn 1 kỳ (không chọn Mọi lúc).")
    goc = [CongViec.cong_ty_id == ct, CongViec.xoa_luc.is_(None), CongViec.nguoi_lam_id == nid]
    dau = BC.dk_luc(CongViec.tao_luc, None, a)
    ke_hoach = s.scalars(select(CongViec).where(*goc, *dau, *BC.dk_luc(CongViec.ket_thuc, a, b)).order_by(CongViec.ket_thuc)).all()
    phat_sinh = s.scalars(select(CongViec).where(*goc, *BC.dk_luc(CongViec.tao_luc, a, b)).order_by(CongViec.ket_thuc)).all()
    ids = [c.id for c in ke_hoach + phat_sinh]
    khach = {}
    if ids:
        for cid, kid, ten in s.execute(select(CongViecKhach.cong_viec_id, KhachHang.id, KhachHang.ten).join(KhachHang, KhachHang.id == CongViecKhach.khach_id)
                                       .where(CongViecKhach.cong_viec_id.in_(ids))):
            khach.setdefault(cid, []).append({"id": kid, "ten": ten})
    from .cong_viec import cham_tien_do

    def ds(v):
        return [{"id": c.id, "ma": c.ma, "ten": c.ten, "trang_thai": c.trang_thai, "ten_tt": TT_CV.get(c.trang_thai, c.trang_thai),
                 "ket_thuc": _iso(c.ket_thuc), "cham": cham_tien_do(c),
                 "khach": khach.get(c.id, [])} for c in v]

    def tom(v):
        xong = sum(1 for c in v if c.trang_thai == "xong")
        song = [c for c in v if c.trang_thai != "huy"]
        return {"so": len(v), "xong": xong, "pt": BC.pt(xong, len(song)) if song else None}

    # Khách được chăm sóc: khách có ghi chú / cuộc gọi của người này trong kỳ, chia theo MQH hiện tại.
    cham = s.execute(select(KhachHang.giai_doan_id, func.count(func.distinct(KhachHang.id))).join(TraoDoi, TraoDoi.khach_id == KhachHang.id).where(
        TraoDoi.nguoi_dung_id == nid, TraoDoi.xoa_luc.is_(None), TraoDoi.loai.in_(("ghi_chu", "cuoc_goi")), KhachHang.cong_ty_id == ct,
        *BC.dk_luc(TraoDoi.tao_luc, a, b)).group_by(KhachHang.giai_doan_id)).all()
    return {"ke_hoach": {**tom(ke_hoach), "viec": ds(ke_hoach)}, "phat_sinh": {**tom(phat_sinh), "viec": ds(phat_sinh)},
            "cham_soc": {"so": sum(n for _, n in cham), "theo_mqh": _nhom_dem(cham, _ten(s, GiaiDoan, ct), "Chưa có")}}


def _thang_nam(s: Session, ct: int, nid: int, nam: int) -> dict:
    """12 tháng của 1 người: mục tiêu + doanh thu."""
    mt = BC.ds_muc_tieu_nguoi(s, ct, nid, nam)
    dt = [0] * 12
    thang = func.strftime("%m", DonHang.ngay_dat) if s.bind.dialect.name == "sqlite" else func.to_char(DonHang.ngay_dat, "MM")
    for m, v in s.execute(select(thang, func.sum(DonHang.tong_cong)).where(
            DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH), DonHang.nguoi_thuc_hien_id == nid,
            DonHang.ngay_dat >= date(nam, 1, 1), DonHang.ngay_dat < date(nam + 1, 1, 1)).group_by(thang)):
        dt[int(m) - 1] = int(v or 0)
    return {"nam": nam, "muc_tieu": mt, "doanh_thu": dt}


# ---------------------------------------------------------------- 2 báo cáo
KIEU_PB = ("tong_quan", "tong_hop", "khach_moi")
KIEU_NV = ("tong_quan", "cong_viec", "tong_hop", "khach_moi")


def phong_ban(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    pv = BC.pham_vi(s, nd, DONG)
    kieu = L.get("kieu") or "tong_quan"
    if kieu not in KIEU_PB:
        raise HTTPException(400, "Kiểu báo cáo không hợp lệ.")
    ids, pb = _nguoi_phong(s, nd, L, pv)
    a, b = BC.ky(L, "tg")
    ra = {"kieu": kieu, **_ky_ra(a, b), "lua_chon": lua_chon(s, nd, pv), "phong_ban_id": pb, "so_nguoi": len(ids), "tai_duoc": nd.co("download_bao_cao")}
    if kieu == "tong_quan":
        ra.update(_tong_quan(s, nd, ids, a, b))
    elif kieu == "tong_hop":
        ra["dong"] = _tong_hop(s, nd, ids, a, b)
        ra["cot"] = COT_TH
    else:
        ra.update(_khach_moi(s, nd, ids, a, b))
    return ra


def nhan_vien(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    pv = BC.pham_vi(s, nd, DONG)
    kieu = L.get("kieu") or "tong_quan"
    if kieu not in KIEU_NV:
        raise HTTPException(400, "Kiểu báo cáo không hợp lệ.")
    nid = _mot_nguoi(nd, L, pv)
    a, b = BC.ky(L, "tg")
    ten = BC.ten_nguoi(s, nd.cong_ty_id)
    ra = {"kieu": kieu, **_ky_ra(a, b), "lua_chon": lua_chon(s, nd, pv), "nguoi_id": nid, "ten": ten.get(nid, "?"), "tai_duoc": nd.co("download_bao_cao")}
    if kieu == "tong_quan":
        t = _tien(s, nd.cong_ty_id, [nid], a, b)[nid]
        ra["tong"] = t
        ra["thang"] = _thang_nam(s, nd.cong_ty_id, nid, (a or BC.hom_nay()).year)
    elif kieu == "cong_viec":
        ra.update(_cong_viec(s, nd, nid, a, b))
    elif kieu == "tong_hop":
        ra["dong"] = _tong_hop(s, nd, [nid], a, b)
        ra["cot"] = COT_TH
    else:
        ra.update(_khach_moi(s, nd, [nid], a, b))
    return ra


def _excel(s: Session, nd: NguoiDangDung, L: dict, d: dict, ten_bc: str) -> bytes:
    BC.can_tai(nd)
    k = d["kieu"]
    if k == "tong_quan" and "nhan_vien" in d:
        trang = [("Tong quan", ["Nhân viên", "Mục tiêu", "Doanh số", "Doanh thu", "Đã thu", "Số đơn", "% đạt mục tiêu"],
                  [[x["ten"], x["muc_tieu"], x["doanh_so"], x["doanh_thu"], x["da_thu"], x["don"], BC.pt(x["doanh_thu"], x["muc_tieu"]) if x["muc_tieu"] else ""]
                   for x in d["nhan_vien"]])]
    elif k == "tong_quan":
        t = d["tong"]
        trang = [("Tong quan", ["Chỉ tiêu", "Số"], [["Mục tiêu", t["muc_tieu"]], ["Doanh số", t["doanh_so"]], ["Doanh thu", t["doanh_thu"]],
                                                    ["Đã thu", t["da_thu"]], ["Số đơn", t["don"]]]),
                 ("12 thang", ["Tháng", "Mục tiêu", "Doanh thu"], [[f"{i + 1}/{d['thang']['nam']}", d["thang"]["muc_tieu"][i], d["thang"]["doanh_thu"][i]] for i in range(12)])]
    elif k == "tong_hop":
        trang = [("Thong ke tong hop", ["Nhân viên", "Phòng ban"] + [t for _, t in COT_TH], [[x["ten"], x["phong"]] + [x[c] for c, _ in COT_TH] for x in d["dong"]])]
    elif k == "cong_viec":
        trang = [(t, ["Mã", "Công việc", "Khách hàng", "Trạng thái", "Hạn", "Chậm tiến độ"],
                  [[v["ma"], v["ten"], ", ".join(x["ten"] for x in v["khach"]), v["ten_tt"], v["ket_thuc"][:10], "Có" if v["cham"] else ""] for v in d[m]["viec"]])
                 for t, m in (("Ke hoach", "ke_hoach"), ("Phat sinh", "phat_sinh"))]
    else:
        trang = [("Khach tao moi", ["Nguồn", "Số khách"], [[x["ten"], x["gt"]] for x in d["theo_nguon"]]),
                 ("Theo ngay", ["Ngày", "Số khách"], list(zip(d["theo_ngay"]["nhan"], d["theo_ngay"]["gt"])))]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": ten_bc, "kieu": k})
    return BC.excel(trang)


def phong_ban_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    return _excel(s, nd, L, phong_ban(s, nd, L), "phong_ban")


def nhan_vien_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    return _excel(s, nd, L, nhan_vien(s, nd, L), "nhan_vien")
