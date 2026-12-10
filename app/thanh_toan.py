"""Thanh toán đơn hàng (phiếu thu) + số liệu mua hàng của khách — 08/12/2026 Lượt 4C (DAC_TA_LUOT_4.md mục 4C).

- Thu tiền: cần ô "Thanh toán" (TT) của "Đơn hàng bán" + đơn mình xem được; đơn phải Đã duyệt / Đã hoàn thành.
  Không cho thu quá số còn phải thu (phần mềm cũ có "Tiền thừa" -> rối sổ). Số tiền mặc định = còn phải thu.
- MỖI khoản thu trừ vào kỳ (sửa lỗi phần mềm cũ: kỳ 100% vẫn "Chưa thanh toán" dù đã thu đủ): bắt đầu từ kỳ người thu chọn
  (mặc định kỳ sớm nhất chưa đủ), thừa thì dồn sang kỳ kế tiếp (hết kỳ cuối thì quay lại các kỳ trước còn thiếu).
- Huỷ phiếu thu: phải ghi lý do, có nhật ký; số đã thu của đơn + kỳ tính lại.
- Đơn đã có phiếu thu (còn hiệu lực) thì không huỷ được đơn (app/don_hang.py huy()).
- Sửa đơn (đổi kỳ): phân bổ lại mọi phiếu theo thứ tự, mỗi phiếu vẫn bắt đầu từ kỳ (thứ tự) đã chọn lúc thu.
"""
from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import don_hang as DH
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongTy, DonHang, HinhThucTT, KhachHang, KyThanhToan, PhieuThu, bay_gio
from .san_pham import tien


def _ma_moi(s: Session, ct: int) -> str:
    s.execute(update(CongTy).where(CongTy.id == ct).values(so_dem_pt=func.coalesce(CongTy.so_dem_pt, 0) + 1))
    c = s.get(CongTy, ct)
    s.refresh(c)
    return f"PT/{DH.hom_nay().year}/{c.so_dem_pt:06d}"


def phieu_cua(s: Session, don_id: int, ca_huy: bool = True) -> list[PhieuThu]:
    q = select(PhieuThu).where(PhieuThu.don_id == don_id)
    if not ca_huy:
        q = q.where(PhieuThu.huy_luc.is_(None))
    return list(s.scalars(q.order_by(PhieuThu.id)))


def phan_bo_lai(s: Session, dh: DonHang):
    """Tính lại đã thu của đơn + từng kỳ từ các phiếu còn hiệu lực."""
    ky = DH.ky_cua(s, dh.id)
    for k in ky:
        k.da_thu = 0
    tong = 0
    for p in phieu_cua(s, dh.id, ca_huy=False):
        con = p.so_tien
        tong += con
        bat_dau = min(max(p.ky_thu_tu or 0, 0), max(len(ky) - 1, 0))
        thu_tu = list(range(bat_dau, len(ky))) + list(range(0, bat_dau))
        pb = []
        for i in thu_tu:
            if con <= 0:
                break
            k = ky[i]
            lay = min(con, k.so_tien - k.da_thu)
            if lay > 0:
                k.da_thu += lay
                con -= lay
                pb.append({"ky": i, "so_tien": lay})
        p.phan_bo = pb
    dh.da_thu = tong


def ky_mac_dinh(s: Session, dh: DonHang) -> int:
    for i, k in enumerate(DH.ky_cua(s, dh.id)):
        if (k.da_thu or 0) < k.so_tien:
            return i
    return 0


def thu(s: Session, nd: NguoiDangDung, dh: DonHang, d: dict) -> PhieuThu:
    DH.khoa_don(s, dh)  # 10/12/2026 KT-07: chống 2 người thu cùng lúc
    if not DH._duoc(s, nd, dh, Q.TT):
        raise HTTPException(403, "Nhóm quyền của bạn không được thu tiền đơn này (ô \"Thanh toán\" của Đơn hàng bán).")
    if dh.trang_thai not in ("da_duyet", "hoan_thanh"):
        raise HTTPException(400, "Đơn phải Đã duyệt mới thu tiền được." if dh.trang_thai == "cho_duyet" else "Đơn đã hủy — không thu tiền.")
    con_lai = dh.tong_cong - (dh.da_thu or 0)
    if con_lai <= 0:
        raise HTTPException(400, "Đơn đã thu đủ.")
    so_tien = tien(d.get("so_tien"), "Số tiền") if d.get("so_tien") not in (None, "") else con_lai
    if so_tien <= 0:
        raise HTTPException(400, "Số tiền phải lớn hơn 0.")
    if so_tien > con_lai:
        raise HTTPException(400, f"Số tiền ({so_tien:,}đ) lớn hơn số còn phải thu ({con_lai:,}đ).".replace(",", "."))
    ngay = DH._ngay(d.get("ngay"), "ngày thu") or DH.hom_nay()
    if ngay > DH.hom_nay():
        raise HTTPException(400, "Ngày thu không được sau hôm nay.")
    httt = DH._danh_muc(s, nd.cong_ty_id, HinhThucTT, d.get("hinh_thuc_tt_id") or dh.hinh_thuc_tt_id, "hình thức thanh toán", True, dh.hinh_thuc_tt_id)
    so_ky = len(DH.ky_cua(s, dh.id))
    if d.get("ky") not in (None, ""):
        try:
            ky = int(d["ky"])
        except (TypeError, ValueError):
            raise HTTPException(400, "Kỳ thanh toán không hợp lệ.")
        if not 0 <= ky < so_ky:
            raise HTTPException(400, "Kỳ thanh toán không hợp lệ.")
    else:
        ky = ky_mac_dinh(s, dh)
    p = PhieuThu(cong_ty_id=dh.cong_ty_id, ma=_ma_moi(s, dh.cong_ty_id), don_id=dh.id, khach_id=dh.khach_id, so_tien=so_tien, ngay=ngay,
                 hinh_thuc_tt_id=httt, ky_thu_tu=ky, ghi_chu=str(d.get("ghi_chu") or "").strip()[:2000], tao_boi_id=nd.nguoi.id)
    s.add(p)
    s.flush()
    phan_bo_lai(s, dh)
    DH.he_thong(s, dh, nd, f"Thu tiền {p.ma}: {so_tien:,}đ".replace(",", ".") + (f" — {p.ghi_chu}" if p.ghi_chu else ""))
    K._he_thong(s, s.get(KhachHang, dh.khach_id), nd, f"Thu tiền đơn {dh.ma}: {so_tien:,}đ ({p.ma})".replace(",", "."))
    K.ghi_nhat_ky(s, nd, "phieu_thu", p.id, "tao", sau={"ma": p.ma, "don": dh.ma, "so_tien": so_tien, "ngay": ngay, "hinh_thuc_tt_id": httt})
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "thu_tien", sau={"phieu": p.ma, "so_tien": so_tien, "da_thu": dh.da_thu})
    return p


def huy_phieu(s: Session, nd: NguoiDangDung, dh: DonHang, pid: int, ly_do: str) -> PhieuThu:
    DH.khoa_don(s, dh)
    p = s.get(PhieuThu, pid)
    if not p or p.don_id != dh.id:
        raise HTTPException(404, "Không tìm thấy phiếu thu.")
    if p.huy_luc is not None:
        raise HTTPException(400, "Phiếu thu đã hủy.")
    if not DH._duoc(s, nd, dh, Q.TT):
        raise HTTPException(403, "Nhóm quyền của bạn không được hủy phiếu thu.")
    ly_do = (ly_do or "").strip()
    if not ly_do:
        raise HTTPException(400, "Nhập lý do hủy phiếu thu.")
    p.huy_luc, p.huy_boi_id, p.ly_do_huy = bay_gio(), nd.nguoi.id, ly_do[:2000]
    s.flush()
    phan_bo_lai(s, dh)
    DH.he_thong(s, dh, nd, f"Hủy phiếu thu {p.ma} ({p.so_tien:,}đ) — lý do: {ly_do[:500]}".replace(",", "."))
    K.ghi_nhat_ky(s, nd, "phieu_thu", p.id, "huy", truoc={"so_tien": p.so_tien}, sau={"ly_do_huy": p.ly_do_huy})
    K.ghi_nhat_ky(s, nd, "don_hang", dh.id, "huy_phieu", truoc={"phieu": p.ma, "so_tien": p.so_tien}, sau={"da_thu": dh.da_thu})
    return p


def phieu_dict(p: PhieuThu, don: DonHang | None = None, khach: dict | None = None) -> dict:
    d = {"id": p.id, "ma": p.ma, "don_id": p.don_id, "so_tien": p.so_tien, "ngay": p.ngay.isoformat(), "hinh_thuc_tt_id": p.hinh_thuc_tt_id,
         "ky_thu_tu": p.ky_thu_tu, "phan_bo": p.phan_bo or [], "ghi_chu": p.ghi_chu, "tao_boi_id": p.tao_boi_id, "tao_luc": CV._iso(p.tao_luc),
         "huy": p.huy_luc is not None, "huy_luc": CV._iso(p.huy_luc), "huy_boi_id": p.huy_boi_id, "ly_do_huy": p.ly_do_huy}
    if don is not None:
        d["don"] = {"id": don.id, "ma": don.ma}
    if khach is not None:
        d["khach"] = khach
    return d


# ---------------------------------------------------------------- 2 tab đặc biệt ở danh sách đơn
def ds_da_thu(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Tab "Đã thu trong kỳ": phiếu thu (còn hiệu lực) theo NGÀY THU trong khoảng lọc, của các đơn mình xem được."""
    dk_don = DH.dieu_kien_loc(s, nd, {k: v for k, v in L.items() if k not in ("tu", "den", "hinh_thuc_tt_id")})  # lọc HTTT theo PHIẾU, không theo đơn
    dk = [PhieuThu.cong_ty_id == nd.cong_ty_id, PhieuThu.huy_luc.is_(None), PhieuThu.don_id.in_(select(DonHang.id).where(*dk_don))]
    if L.get("tu"):
        dk.append(PhieuThu.ngay >= DH._ngay(L["tu"], "từ ngày"))
    if L.get("den"):
        dk.append(PhieuThu.ngay <= DH._ngay(L["den"], "đến ngày"))
    if str(L.get("hinh_thuc_tt_id") or "").isdigit():
        dk.append(PhieuThu.hinh_thuc_tt_id == int(L["hinh_thuc_tt_id"]))
    tong = s.execute(select(func.count(), func.coalesce(func.sum(PhieuThu.so_tien), 0)).where(*dk)).one()
    so_dong = max(1, min(500, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    ds = s.scalars(select(PhieuThu).where(*dk).order_by(PhieuThu.ngay.desc(), PhieuThu.id.desc()).offset((trang - 1) * so_dong).limit(so_dong)).all()
    don = {x.id: x for x in s.scalars(select(DonHang).where(DonHang.id.in_({p.don_id for p in ds} or {0})))}
    kh = DH._khach_gon(s, {p.khach_id for p in ds})
    return {"phieu": [phieu_dict(p, don.get(p.don_id), kh.get(p.khach_id)) for p in ds], "tong": tong[0], "tong_tien": int(tong[1]),
            "trang": trang, "so_dong": so_dong}


def ds_ky(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    """Tab "Kỳ thanh toán": các kỳ CÒN THIẾU của đơn Đã duyệt / Hoàn thành, xếp theo hạn (quá hạn lên đầu); lọc hạn từ – đến."""
    dk_don = DH.dieu_kien_loc(s, nd, {k: v for k, v in L.items() if k not in ("tu", "den")})
    dk = [KyThanhToan.cong_ty_id == nd.cong_ty_id, KyThanhToan.da_thu < KyThanhToan.so_tien,
          KyThanhToan.don_id.in_(select(DonHang.id).where(*dk_don, DonHang.trang_thai.in_(("da_duyet", "hoan_thanh"))))]
    if L.get("tu"):
        dk.append(KyThanhToan.han >= DH._ngay(L["tu"], "từ ngày"))
    if L.get("den"):
        dk.append(KyThanhToan.han <= DH._ngay(L["den"], "đến ngày"))
    tong = s.execute(select(func.count(), func.coalesce(func.sum(KyThanhToan.so_tien - KyThanhToan.da_thu), 0)).where(*dk)).one()
    so_dong = max(1, min(500, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    ds = s.scalars(select(KyThanhToan).where(*dk).order_by(KyThanhToan.han.is_(None), KyThanhToan.han, KyThanhToan.id)
                   .offset((trang - 1) * so_dong).limit(so_dong)).all()
    don = {x.id: x for x in s.scalars(select(DonHang).where(DonHang.id.in_({k.don_id for k in ds} or {0})))}
    kh = DH._khach_gon(s, {x.khach_id for x in don.values()})
    nay = DH.hom_nay()
    return {"ky": [{"id": k.id, "noi_dung": k.noi_dung, "so_tien": k.so_tien, "da_thu": k.da_thu, "con": k.so_tien - k.da_thu,
                    "han": k.han.isoformat() if k.han else None, "qua_han": bool(k.han and k.han < nay),
                    "don": {"id": k.don_id, "ma": don[k.don_id].ma, "nguoi_thuc_hien_id": don[k.don_id].nguoi_thuc_hien_id},
                    "khach": kh.get(don[k.don_id].khach_id)} for k in ds],
            "tong": tong[0], "tong_con": int(tong[1]), "trang": trang, "so_dong": so_dong}


# ---------------------------------------------------------------- số liệu mua hàng của khách (đơn Đã duyệt / Hoàn thành)
def so_lieu_khach(s: Session, ct: int, khach_id: int) -> dict:
    dk = [DonHang.cong_ty_id == ct, DonHang.khach_id == khach_id, DonHang.trang_thai.in_(("da_duyet", "hoan_thanh"))]
    so, tong, da_thu, gan = s.execute(select(func.count(), func.coalesce(func.sum(DonHang.tong_cong), 0), func.coalesce(func.sum(DonHang.da_thu), 0),
                                             func.max(DonHang.ngay_dat)).where(*dk)).one()
    return {"so_don": so, "tong_gia_tri": int(tong), "da_thu": int(da_thu), "con_no": int(tong) - int(da_thu),
            "mua_gan_nhat": gan.isoformat() if gan else None}


def ghi_hinh_thuc(s: Session, dh: DonHang, nd: NguoiDangDung | None = None):
    """Lúc đơn thành Đã duyệt: Đơn lần đầu (khách chưa có đơn Đã duyệt / Hoàn thành nào khác) / Đơn tái mua."""
    co_truoc = s.scalar(select(func.count()).select_from(DonHang).where(
        DonHang.cong_ty_id == dh.cong_ty_id, DonHang.khach_id == dh.khach_id, DonHang.id != dh.id,
        DonHang.trang_thai.in_(("da_duyet", "hoan_thanh")))) > 0
    dh.hinh_thuc = "tai_mua" if co_truoc else "lan_dau"
    from . import tu_them  # 4E: luật "có đơn hàng đầu tiên" -> đổi mối quan hệ
    tu_them.ap_luat_don_dau(s, nd, dh)
