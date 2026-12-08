"""Báo cáo Công việc · Sản phẩm · Chiến dịch (08/12/2026 Lượt 5D) — khảo sát lượt 5 mục 5.5–5.7.

Công việc (dòng quyền bao_cao_cong_viec): Tổng quan · Theo trạng thái (bảng từng người) · Theo khối lượng (số việc từng tháng).
  Việc tính theo NGƯỜI THỰC HIỆN, kỳ theo HẠN KẾT THÚC. Việc đã xoá không tính.
Sản phẩm (bao_cao_san_pham): dòng đơn Đã duyệt / Hoàn thành đặt trong kỳ. Doanh số dòng = SL × đơn giá; doanh thu dòng = thành tiền dòng
  (đã trừ chiết khấu dòng, gồm VAT dòng). Chiết khấu cả đơn / phí vận chuyển / lắp đặt KHÔNG chia vào sản phẩm. Chưa có hàng trả.
  KHÔNG BAO GIỜ trả giá mua / lợi nhuận.
Chiến dịch (bao_cao_chien_dich): chọn 1 chiến dịch; cơ hội theo người phụ trách, doanh thu = đơn gắn chiến dịch.
"""
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bao_cao as BC
from .bao_cao_nv import _ky_ra, _nguoi_phong, lua_chon
from .bao_mat import NguoiDangDung
from .cong_viec import MUC_DO, _utc
from .khach import ghi_nhat_ky
from .models import (ChienDich, CoHoi, CongViec, DongBan, DonHang, KhachHang, NhomKhach, NhomSanPham, NguonDon, NguonKhach, SanPham,
                     bay_gio)

HE_THONG = "Hệ thống"  # đơn không có người thực hiện (hệ thống tạo)


def _ten_bang(s: Session, bang, ct: int) -> dict:
    return dict(s.execute(select(bang.id, bang.ten).where(bang.cong_ty_id == ct)).all())


def _pham_vi_nguoi(s: Session, nd: NguoiDangDung, L: dict, dong: str) -> tuple[list[int] | None, list[int] | None, dict]:
    """(phạm vi gốc, người được tính sau lọc phòng ban / người, lựa chọn). None = cả công ty, không lọc."""
    pv = BC.pham_vi(s, nd, dong)
    lc = lua_chon(s, nd, pv)
    ids = None
    if L.get("phong_ban_id"):
        ids, _ = _nguoi_phong(s, nd, L, pv)
    elif pv is not None:
        ids = list(pv)
    nid = BC._int(L.get("nguoi_id"), "Nhân viên")
    if nid:
        if pv is not None and nid not in pv:
            raise HTTPException(403, "Bạn không được xem báo cáo của người này.")
        ids = [nid] if ids is None or nid in ids else []
    return pv, ids, lc


# ================================================================ CÔNG VIỆC
KIEU_CV = ("tong_quan", "trang_thai", "khoi_luong")
COT_TT = [("sao_1", "1 sao"), ("sao_2", "2 sao"), ("sao_3", "3 sao"), ("sao_4", "4 sao"), ("sao_5", "5 sao"), ("xong", "Hoàn thành"),
          ("xong_cham", "Hoàn thành chậm"), ("cham", "Chậm tiến độ"), ("dang_lam", "Đang thực hiện"), ("cho_xac_nhan", "Chờ xác nhận"),
          ("huy", "Huỷ")]


def _phan_loai(c, luc) -> str:
    """1 việc thuộc đúng 1 cột trạng thái."""
    if c.trang_thai == "huy":
        return "huy"
    if c.trang_thai == "xong":
        return "xong_cham" if c.xong_luc and _utc(c.xong_luc) > _utc(c.ket_thuc) else "xong"
    if _utc(c.ket_thuc) < luc:
        return "cham"
    return "cho_xac_nhan" if c.trang_thai == "cho_xac_nhan" else "dang_lam"


def cong_viec(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    ct = nd.cong_ty_id
    kieu = L.get("kieu") or "tong_quan"
    if kieu not in KIEU_CV:
        raise HTTPException(400, "Kiểu báo cáo không hợp lệ.")
    pv, ids, lc = _pham_vi_nguoi(s, nd, L, "bao_cao_cong_viec")
    ra = {"kieu": kieu, "lua_chon": lc, "tai_duoc": nd.co("download_bao_cao")}
    goc = [CongViec.cong_ty_id == ct, CongViec.xoa_luc.is_(None)]
    if ids is not None:
        goc.append(CongViec.nguoi_lam_id.in_(ids or [-1]))
    ten = BC.ten_nguoi(s, ct)
    pb_cua, ten_pb = BC.phong_cua(s, ct)
    luc = bay_gio()
    if kieu == "khoi_luong":
        nam = BC._int(L.get("nam"), "Năm", 2000, 2100) or BC.hom_nay().year
        a, b = date(nam, 1, 1), date(nam + 1, 1, 1)
        bang: dict[int, list[int]] = {}
        for nl, kt in s.execute(select(CongViec.nguoi_lam_id, CongViec.ket_thuc).where(*goc, CongViec.trang_thai != "huy",
                                                                                         *BC.dk_luc(CongViec.ket_thuc, a, b))):
            thang = _utc(kt).astimezone(BC.GIO_VN).month
            bang.setdefault(nl, [0] * 12)[thang - 1] += 1
        dong = sorted(({"id": i, "ten": ten.get(i, "?"), "phong": ten_pb.get(pb_cua.get(i), ""), "thang": v, "tong": sum(v)} for i, v in bang.items()),
                      key=lambda x: (-x["tong"], x["ten"]))
        ra.update(nam=nam, dong=dong, tong_thang=[sum(x["thang"][i] for x in dong) for i in range(12)])
        return ra
    a, b = BC.ky(L, "tg")
    ra.update(_ky_ra(a, b))
    ds = s.scalars(select(CongViec).where(*goc, *BC.dk_luc(CongViec.ket_thuc, a, b))).all()
    if kieu == "tong_quan":
        loai = {k: 0 for k, _ in COT_TT if not k.startswith("sao")}
        muc = {k: 0 for k in MUC_DO}
        phong: dict = {}
        for c in ds:
            k = _phan_loai(c, luc)
            loai[k] += 1
            muc[c.muc_do] = muc.get(c.muc_do, 0) + 1
            p = phong.setdefault(pb_cua.get(c.nguoi_lam_id), {"so": 0, "xong": 0, "cham": 0, "sao": []})
            p["so"] += 1
            p["xong"] += k in ("xong", "xong_cham")
            p["cham"] += k == "cham"
            if c.sao:
                p["sao"].append(c.sao)
        chua_lam = sum(1 for c in ds if c.trang_thai == "moi")
        ra.update(tong=len(ds), loai=loai, chua_ai_lam=chua_lam,
                  muc_do=[{"ma": k, "ten": MUC_DO[k], "gt": muc.get(k, 0)} for k in MUC_DO],
                  phong_ban=sorted(({"ten": ten_pb.get(k, "Chưa có phòng ban"), "so": v["so"], "xong": v["xong"], "cham": v["cham"],
                                     "pt_xong": BC.pt(v["xong"], v["so"]),
                                     "sao_tb": round(sum(v["sao"]) / len(v["sao"]), 1) if v["sao"] else None} for k, v in phong.items()),
                                   key=lambda x: -x["so"]))
        return ra
    # trang_thai: bảng từng người
    bang = {}
    for c in ds:
        d = bang.setdefault(c.nguoi_lam_id, {k: 0 for k, _ in COT_TT})
        d[_phan_loai(c, luc)] += 1
        if c.sao in (1, 2, 3, 4, 5):
            d[f"sao_{c.sao}"] += 1
    dong = sorted(({"id": i, "ten": ten.get(i, "?"), "phong": ten_pb.get(pb_cua.get(i), ""), **v,
                    "tong": sum(v[k] for k, _ in COT_TT if not k.startswith("sao"))} for i, v in bang.items()), key=lambda x: (-x["tong"], x["ten"]))
    ra.update(dong=dong, cot=COT_TT)
    return ra


def cong_viec_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    BC.can_tai(nd)
    d = cong_viec(s, nd, L)
    k = d["kieu"]
    if k == "tong_quan":
        trang = [("Tong quan", ["Chỉ tiêu", "Số việc"], [["Tổng", d["tong"]], ["Chưa ai làm (Mới giao)", d["chua_ai_lam"]]]
                  + [[t, d["loai"][c]] for c, t in COT_TT if not c.startswith("sao")] + [["Mức độ " + x["ten"], x["gt"]] for x in d["muc_do"]]),
                 ("Phong ban", ["Phòng ban", "Số việc", "Đã xong", "% xong", "Chậm tiến độ", "Sao trung bình"],
                  [[x["ten"], x["so"], x["xong"], x["pt_xong"], x["cham"], x["sao_tb"] or ""] for x in d["phong_ban"]])]
    elif k == "trang_thai":
        trang = [("Theo trang thai", ["Nhân viên", "Phòng ban", "Tổng"] + [t for _, t in COT_TT],
                  [[x["ten"], x["phong"], x["tong"]] + [x[c] for c, _ in COT_TT] for x in d["dong"]])]
    else:
        trang = [(f"Khoi luong {d['nam']}", ["Nhân viên", "Phòng ban"] + [f"T{i}" for i in range(1, 13)] + ["Cả năm"],
                  [[x["ten"], x["phong"]] + x["thang"] + [x["tong"]] for x in d["dong"]])]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": "cong_viec", "kieu": k})
    return BC.excel(trang)


# ================================================================ SẢN PHẨM
def _dong_sp(s: Session, nd: NguoiDangDung, L: dict, ids: list[int] | None, a, b) -> list:
    """Các dòng sản phẩm của đơn được tính, đặt trong [a, b), theo bộ lọc."""
    ct = nd.cong_ty_id
    dk = [DonHang.cong_ty_id == ct, DonHang.trang_thai.in_(BC.DON_TINH), *BC.dk_ngay(DonHang.ngay_dat, a, b)]
    if ids is not None:
        dk.append(DonHang.nguoi_thuc_hien_id.in_(ids or [-1]))
    if v := BC._int(L.get("san_pham_id"), "Sản phẩm"):
        dk.append(DongBan.san_pham_id == v)
    if v := BC._int(L.get("nhom_sp_id"), "Nhóm sản phẩm"):
        dk.append(SanPham.nhom_id.in_(_nhom_con(s, ct, v)))
    if v := BC._int(L.get("nguon_don_id"), "Nguồn đơn"):
        dk.append(DonHang.nguon_don_id == v)
    if v := BC._int(L.get("nguon_id"), "Nguồn khách"):
        dk.append(KhachHang.nguon_id == v)
    if v := BC._int(L.get("nhom_id"), "Nhóm khách"):
        dk.append(KhachHang.nhom_id == v)
    q = (select(DongBan.san_pham_id, DongBan.ma, DongBan.ten, DongBan.don_vi, DongBan.so_luong, DongBan.don_gia, DongBan.ck_tien,
                DongBan.thanh_tien, SanPham.nhom_id, KhachHang.tinh, DonHang.id.label("don_id"))
         .join(DonHang, (DongBan.loai == "don") & (DongBan.cha_id == DonHang.id))
         .join(KhachHang, KhachHang.id == DonHang.khach_id)
         .outerjoin(SanPham, SanPham.id == DongBan.san_pham_id).where(*dk))
    return s.execute(q).all()


def _nhom_con(s: Session, ct: int, goc: int) -> set[int]:
    cha = dict(s.execute(select(NhomSanPham.id, NhomSanPham.cha_id).where(NhomSanPham.cong_ty_id == ct)).all())
    if goc not in cha:
        raise HTTPException(400, "Nhóm sản phẩm không hợp lệ.")
    ra, them = {goc}, True
    while them:
        them = False
        for i, c in cha.items():
            if c in ra and i not in ra:
                ra.add(i)
                them = True
    return ra


def _khoa_sp(x) -> tuple:
    return ("sp", x.san_pham_id) if x.san_pham_id else ("ten", (x.ten or "").strip().lower())


def _tong_theo(rows, khoa, ten_cua) -> dict:
    ra: dict = {}
    for x in rows:
        k = khoa(x)
        d = ra.setdefault(k, {"ten": ten_cua(x, k), "so_luong": 0.0, "doanh_so": 0, "doanh_thu": 0, "ck": 0, "don": set()})
        d["so_luong"] += x.so_luong or 0
        d["doanh_so"] += int(round((x.so_luong or 0) * (x.don_gia or 0)))
        d["doanh_thu"] += x.thanh_tien or 0
        d["ck"] += x.ck_tien or 0
        d["don"].add(x.don_id)
    return ra


def _sl(v: float) -> float | int:
    return int(v) if float(v).is_integer() else round(v, 2)


def san_pham(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    ct = nd.cong_ty_id
    pv, ids, lc = _pham_vi_nguoi(s, nd, L, "bao_cao_san_pham")
    a, b = BC.ky(L, "tg")
    rows = _dong_sp(s, nd, L, ids, a, b)
    ten_nhom = _ten_bang(s, NhomSanPham, ct)
    sp = _tong_theo(rows, _khoa_sp, lambda x, k: x.ten)
    tong_dt = sum(v["doanh_thu"] for v in sp.values())
    bang = sorted(({"san_pham_id": k[1] if k[0] == "sp" else None, "ma": next((x.ma for x in rows if _khoa_sp(x) == k), ""), "ten": v["ten"],
                    "don_vi": next((x.don_vi for x in rows if _khoa_sp(x) == k), ""), "so_luong": _sl(v["so_luong"]), "so_don": len(v["don"]),
                    "ck": v["ck"], "doanh_so": v["doanh_so"], "doanh_thu": v["doanh_thu"], "ty_trong": BC.pt(v["doanh_thu"], tong_dt)}
                   for k, v in sp.items()), key=lambda x: (-x["doanh_thu"], x["ten"]))
    nhom = _tong_theo(rows, lambda x: x.nhom_id, lambda x, k: ten_nhom.get(k, "Chưa có nhóm"))
    ra = {"lua_chon": {**lc, "nhom_sp": [{"id": i, "ten": t} for i, t in ten_nhom.items()],
                       "nguon_don": [{"id": i, "ten": t} for i, t in _ten_bang(s, NguonDon, ct).items()],
                       "nguon_khach": [{"id": i, "ten": t} for i, t in _ten_bang(s, NguonKhach, ct).items()],
                       "nhom_khach": [{"id": i, "ten": t} for i, t in _ten_bang(s, NhomKhach, ct).items()],
                       "san_pham": [{"id": i, "ma": m, "ten": t} for i, m, t in s.execute(select(SanPham.id, SanPham.ma, SanPham.ten).where(
                           SanPham.cong_ty_id == ct, SanPham.xoa_luc.is_(None)).order_by(SanPham.ten))]},
          **_ky_ra(a, b), "tai_duoc": nd.co("download_bao_cao"),
          "tong": {"doanh_so": sum(x["doanh_so"] for x in bang), "doanh_thu": tong_dt, "so_dong": len(rows), "so_don": len({x.don_id for x in rows})},
          "bang": bang,
          "top_ban_chay": [{"ten": x["ten"], "gt": x["so_luong"]} for x in sorted(bang, key=lambda x: -x["so_luong"])[:5]],
          "top_doanh_thu": [{"ten": x["ten"], "gt": x["doanh_thu"]} for x in bang[:5]],
          "top_nhom": sorted(({"ten": v["ten"], "gt": v["doanh_thu"]} for v in nhom.values()), key=lambda x: -x["gt"])[:5]}
    # Biến động so kỳ trước (cùng số ngày, ngay trước kỳ này) — top 3 sản phẩm / nhóm / tỉnh theo doanh thu kỳ này
    if a and b:
        n = (b - a).days
        truoc = _dong_sp(s, nd, L, ids, a - timedelta(days=n), a)
        ra["ky_truoc"] = _ky_ra(a - timedelta(days=n), a)

        def bien(khoa, ten_cua):
            nay, cu = _tong_theo(rows, khoa, ten_cua), _tong_theo(truoc, khoa, ten_cua)
            top = sorted(nay.items(), key=lambda kv: -kv[1]["doanh_thu"])[:3]
            return [{"ten": v["ten"], "ky_nay": v["doanh_thu"], "ky_truoc": cu.get(k, {}).get("doanh_thu", 0),
                     "doi": BC.pt(v["doanh_thu"] - cu[k]["doanh_thu"], cu[k]["doanh_thu"]) if cu.get(k, {}).get("doanh_thu") else None}
                    for k, v in top]
        ra["bien_dong"] = {"san_pham": bien(_khoa_sp, lambda x, k: x.ten),
                           "nhom": bien(lambda x: x.nhom_id, lambda x, k: ten_nhom.get(k, "Chưa có nhóm")),
                           "tinh": bien(lambda x: (x.tinh or "").strip() or None, lambda x, k: k or "Chưa có tỉnh")}
    return ra


def san_pham_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    BC.can_tai(nd)
    d = san_pham(s, nd, L)
    trang = [("San pham", ["Mã", "Sản phẩm", "Đơn vị", "Số lượng", "Số đơn", "Chiết khấu dòng", "Doanh số", "Doanh thu", "Tỷ trọng (%)"],
              [[x["ma"], x["ten"], x["don_vi"], x["so_luong"], x["so_don"], x["ck"], x["doanh_so"], x["doanh_thu"], x["ty_trong"]] for x in d["bang"]])]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": "san_pham"})
    return BC.excel(trang)


# ================================================================ CHIẾN DỊCH
def chien_dich(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    ct = nd.cong_ty_id
    pv, ids, lc = _pham_vi_nguoi(s, nd, L, "bao_cao_chien_dich")
    ds_cd = s.execute(select(ChienDich.id, ChienDich.ma, ChienDich.ten).where(ChienDich.cong_ty_id == ct, ChienDich.xoa_luc.is_(None))
                      .order_by(ChienDich.id.desc())).all()
    ra = {"lua_chon": {**lc, "chien_dich": [{"id": x.id, "ma": x.ma, "ten": x.ten} for x in ds_cd]}, "tai_duoc": nd.co("download_bao_cao")}
    if not ds_cd:
        return {**ra, "chien_dich_id": None}
    cid = BC._int(L.get("chien_dich_id"), "Chiến dịch") or ds_cd[0].id
    cd = s.get(ChienDich, cid)
    if not cd or cd.cong_ty_id != ct or cd.xoa_luc:
        raise HTTPException(400, "Chiến dịch không hợp lệ.")
    # Chiến dịch thường kéo dài -> mặc định Mọi lúc
    a, b = BC.ky(L, "tg", "moi_luc")
    dk = [CoHoi.cong_ty_id == ct, CoHoi.chien_dich_id == cid, CoHoi.xoa_luc.is_(None), *BC.dk_luc(CoHoi.tao_luc, a, b)]
    if ids is not None:
        dk.append(CoHoi.phu_trach_id.in_(ids or [-1]))
    ch = s.execute(select(CoHoi.buoc_id, CoHoi.ket_qua, CoHoi.phu_trach_id).where(*dk)).all()
    tong = len(ch)
    buoc = []
    for bb in cd.buoc or []:
        n = sum(1 for x in ch if x.buoc_id == bb["id"] and x.ket_qua == "mo")
        buoc.append({"id": bb["id"], "ten": bb["ten"], "so": n})
    so_mo = sum(1 for x in ch if x.ket_qua == "mo")
    for x in buoc:
        x["pt"] = BC.pt(x["so"], so_mo)
    ket_qua = {k: sum(1 for x in ch if x.ket_qua == k) for k in ("mo", "thanh_cong", "that_bai")}
    # Doanh thu: đơn gắn chiến dịch, đặt trong kỳ
    them = [DonHang.chien_dich_id == cid]
    don = BC.so_don(s, ct, a, b, ids, them_dk=them)
    ten = BC.ten_nguoi(s, ct)
    nguoi = {}
    for x in ch:
        d = nguoi.setdefault(x.phu_trach_id, {"nhan": 0, "thanh_cong": 0, "that_bai": 0, "dang_mo": 0})
        d["nhan"] += 1
        d["thanh_cong"] += x.ket_qua == "thanh_cong"
        d["that_bai"] += x.ket_qua == "that_bai"
        d["dang_mo"] += x.ket_qua == "mo"
    for k in don:
        nguoi.setdefault(k, {"nhan": 0, "thanh_cong": 0, "that_bai": 0, "dang_mo": 0})
    bang = sorted(({"id": k, "ten": ten.get(k, "?") if k else ("Chưa phụ trách / " + HE_THONG), "doanh_thu": don.get(k, {}).get("doanh_thu", 0),
                    "don": don.get(k, {}).get("don", 0), **v, "pt_thanh_cong": BC.pt(v["thanh_cong"], v["nhan"])} for k, v in nguoi.items()),
                  key=lambda x: (-x["doanh_thu"], -x["nhan"]))
    # Doanh thu theo ngày (kỳ cụ thể; Mọi lúc = từ ngày tạo chiến dịch tới hôm nay)
    a2 = a or _utc(cd.tao_luc).astimezone(BC.GIO_VN).date()
    b2 = b or BC.hom_nay() + timedelta(days=1)
    dn = [DonHang.cong_ty_id == ct, DonHang.chien_dich_id == cid, DonHang.trang_thai.in_(BC.DON_TINH), *BC.dk_ngay(DonHang.ngay_dat, a2, b2)]
    if ids is not None:
        dn.append(DonHang.nguoi_thuc_hien_id.in_(ids or [-1]))
    nhan, gt = _theo_ngay_tien(s.execute(select(DonHang.ngay_dat, DonHang.tong_cong).where(*dn)).all(), a2, b2)
    return {**ra, "chien_dich_id": cid, "ten": cd.ten, "ma": cd.ma, **_ky_ra(a, b), "tong_co_hoi": tong, "buoc": buoc, "ket_qua": ket_qua,
            "doanh_thu": sum(x["doanh_thu"] for x in bang), "so_don": sum(x["don"] for x in bang), "nhan_vien": bang,
            "theo_ngay": {"nhan": nhan, "gt": gt}}


def _theo_ngay_tien(rows, a: date, b: date) -> tuple[list[str], list[int]]:
    """Cộng tiền theo ngày (≤ 62 ngày) hoặc theo tháng."""
    if (b - a).days <= 62:
        ngay = [a + timedelta(days=i) for i in range((b - a).days)]
        gt = {d: 0 for d in ngay}
        for d, v in rows:
            if d in gt:
                gt[d] += v or 0
        return [d.strftime("%d/%m") for d in ngay], [gt[d] for d in ngay]
    thang, d = [], date(a.year, a.month, 1)
    while d < b:
        thang.append((d.year, d.month))
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    gt = {k: 0 for k in thang}
    for d, v in rows:
        if (d.year, d.month) in gt:
            gt[(d.year, d.month)] += v or 0
    return [f"{m:02d}/{y}" for y, m in thang], [gt[k] for k in thang]


def chien_dich_excel(s: Session, nd: NguoiDangDung, L: dict) -> bytes:
    BC.can_tai(nd)
    d = chien_dich(s, nd, L)
    if not d.get("chien_dich_id"):
        raise HTTPException(400, "Chưa có chiến dịch.")
    trang = [("Nhan vien", ["Nhân viên", "Doanh thu", "Số đơn", "Cơ hội nhận", "Đang mở", "Thành công", "Thất bại", "% thành công"],
              [[x["ten"], x["doanh_thu"], x["don"], x["nhan"], x["dang_mo"], x["thanh_cong"], x["that_bai"], x["pt_thanh_cong"]] for x in d["nhan_vien"]]),
             ("Buoc", ["Bước", "Cơ hội đang mở", "%"], [[x["ten"], x["so"], x["pt"]] for x in d["buoc"]])]
    ghi_nhat_ky(s, nd, "bao_cao", None, "tai_excel", sau={"bao_cao": "chien_dich", "chien_dich_id": d["chien_dich_id"]})
    return BC.excel(trang)


