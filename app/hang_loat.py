"""Thao tác hàng loạt trên khách + hoàn tác trong 24 giờ — 05/12/2026 Lượt 1D.

Mỗi lần làm hàng loạt lưu 1 "lô" (lo_hang_loat): ảnh chụp các ô bị đổi của từng khách TRƯỚC và SAU.
Hoàn tác: chỉ người làm hoặc Nhóm Admin, trong 24 giờ, mỗi lô 1 lần; khách nào đã bị sửa tiếp các ô đó sau lô
(hoặc đã xoá) thì BỎ QUA khách đó (không ghi đè việc người khác vừa làm) và báo lại.
Từng khách vẫn qua đúng kiểm quyền như làm tay (khach.py); lỗi khách nào ghi lại khách đó.
"""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import khach as K
from .bao_mat import NguoiDangDung
from .models import KhachHang, LoHangLoat, NguoiDung, NguoiLienQuan, bay_gio

TOI_DA = 1000
HAN_HOAN_TAC = timedelta(hours=24)
# Ô mà mỗi thao tác đổi (dùng để chụp trước / sau + kiểm "đã bị sửa tiếp chưa" khi hoàn tác).
TRUONG = {
    "doi_phu_trach": ("phu_trach_id", "lien_quan"),
    "doi_giai_doan": ("giai_doan_id", "ly_do_giai_doan"),
    "doi_nhom": ("nhom_id",),
    "doi_nguon": ("nguon_ids",),
    "doi_nguoi_xem": ("lien_quan",),
}
TEN = {"doi_phu_trach": "Đổi người phụ trách", "doi_giai_doan": "Đổi mối quan hệ", "doi_nhom": "Đổi nhóm khách",
       "doi_nguon": "Chỉ định nguồn", "doi_nguoi_xem": "Đổi người liên quan (người xem)"}


def _lien_quan(s: Session, kid: int) -> list[int]:
    return sorted(s.scalars(select(NguoiLienQuan.nguoi_dung_id).where(NguoiLienQuan.khach_id == kid)))


def _anh(s: Session, k: KhachHang) -> dict:
    s.flush()
    return {"phu_trach_id": k.phu_trach_id, "giai_doan_id": k.giai_doan_id, "ly_do_giai_doan": k.ly_do_giai_doan or "",
            "nhom_id": k.nhom_id, "lien_he_cuoi": K._iso(k.lien_he_cuoi),
            "nguon_ids": K.nguon_cua(s, k.id), "lien_quan": _lien_quan(s, k.id)}


def _giong(a, b) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        return sorted(a) == sorted(b)
    return a == b


def _ds_id(v, ten: str) -> list[int]:
    try:
        ra = [int(x) for x in (v or [])]
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    return list(dict.fromkeys(ra))


def _dat_lien_quan(s: Session, nd: NguoiDangDung, k: KhachHang, ids: list[int]):
    """Đặt danh sách người liên quan đúng bằng ids (bỏ người phụ trách ra), ghi nhật ký từng người.

    Người gọi đã kiểm quyền (sửa khách / chuyển người phụ trách). Không gọi them_lien_quan vì sau khi chuyển
    khách cho người khác, người làm có thể không còn quyền sửa khách đó nữa."""
    cu = _lien_quan(s, k.id)
    for x in s.scalars(select(NguoiLienQuan).where(NguoiLienQuan.khach_id == k.id)).all():
        if x.nguoi_dung_id not in ids or x.nguoi_dung_id == k.phu_trach_id:
            s.delete(x)
            K.ghi_nhat_ky(s, nd, "khach", k.id, "bo_lien_quan", sau={"nguoi_dung_id": x.nguoi_dung_id})
    s.flush()
    for u in ids:
        if u not in cu and u != k.phu_trach_id:
            K._nguoi_trong_cong_ty(s, u, k.cong_ty_id)
            s.add(NguoiLienQuan(khach_id=k.id, nguoi_dung_id=u))
            K.ghi_nhat_ky(s, nd, "khach", k.id, "them_lien_quan", sau={"nguoi_dung_id": u})


def _mot_khach(s: Session, nd: NguoiDangDung, k: KhachHang, hanh_dong: str, gt):
    if hanh_dong == "doi_phu_trach":
        d = gt if isinstance(gt, dict) else {"id": gt}
        moi, cu = int(d.get("id") or 0), k.phu_trach_id
        K.doi_phu_trach(s, nd, k, moi)
        lq = _lien_quan(s, k.id)
        if d.get("giu_nguoi_cu") and cu and cu != moi and cu not in lq:
            try:
                K._nguoi_trong_cong_ty(s, cu, k.cong_ty_id)
                lq.append(cu)  # người cũ vẫn xem được khách (thành người liên quan)
            except HTTPException:
                pass  # người cũ đã nghỉ -> không cần giữ
        _dat_lien_quan(s, nd, k, [u for u in lq if u != moi])
        if d.get("chuyen_co_hoi"):  # 07/12/2026 Lượt 3D: chuyển luôn cơ hội đang mở của người cũ
            from . import chia
            return chia.chuyen_theo_khach(s, nd, k, cu, moi)
    elif hanh_dong == "doi_giai_doan":
        d = gt if isinstance(gt, dict) else {"id": gt}
        K.doi_giai_doan(s, nd, k, int(d.get("id") or 0), d.get("ly_do", ""))
    elif hanh_dong == "doi_nhom":
        K.sua_khach(s, nd, k, {"nhom_id": int(gt) if gt else None})
    elif hanh_dong == "doi_nguon":
        d = gt if isinstance(gt, dict) else {}
        ids = _ds_id(d.get("ids"), "Nguồn")
        if not ids:
            raise HTTPException(400, "Chọn ít nhất 1 nguồn.")
        if d.get("cach") == "thay":
            K.sua_khach(s, nd, k, {"nguon_ids": ids})  # nguồn đầu tiên vẫn giữ (khach._dat_nguon)
        else:
            K.sua_khach(s, nd, k, {"nguon_ids": list(dict.fromkeys(K.nguon_cua(s, k.id) + ids))})
    elif hanh_dong == "doi_nguoi_xem":
        d = gt if isinstance(gt, dict) else {}
        ids, cach = _ds_id(d.get("ids"), "Người"), d.get("cach", "them")
        K.can_sua(s, nd, k)
        cu = _lien_quan(s, k.id)
        if cach == "them":
            moi = cu + [u for u in ids if u not in cu]
        elif cach == "chi":
            moi = ids
        elif cach == "bo":
            moi = [u for u in cu if u not in ids]
        else:
            raise HTTPException(400, "Cách đổi người liên quan không hợp lệ.")
        _dat_lien_quan(s, nd, k, moi)
    else:
        raise HTTPException(400, "Thao tác không hợp lệ.")


def lam(s: Session, nd: NguoiDangDung, ids: list[int], hanh_dong: str, gia_tri) -> dict:
    if hanh_dong not in TRUONG:
        raise HTTPException(400, "Thao tác không hợp lệ.")
    ids = list(dict.fromkeys(ids))
    if len(ids) > TOI_DA:
        raise HTTPException(400, f"Tối đa {TOI_DA} khách mỗi lần.")
    ok, loi, truoc, sau = 0, [], {}, {}
    co_hoi = {"chuyen": 0, "bo_qua": 0}
    for kid in ids:
        try:
            with s.begin_nested():
                k = K.lay_khach(s, nd, kid)
                a = _anh(s, k)
                them = _mot_khach(s, nd, k, hanh_dong, gia_tri)
                b = _anh(s, k)
            for f, v in (them or {}).items():
                co_hoi[f] += v
            if any(not _giong(a[f], b[f]) for f in TRUONG[hanh_dong]):
                truoc[str(kid)], sau[str(kid)] = a, b
            ok += 1
        except HTTPException as e:
            loi.append({"id": kid, "loi": e.detail if isinstance(e.detail, str) else e.detail.get("loi")})
    lo = None
    if truoc:
        lo = LoHangLoat(cong_ty_id=nd.cong_ty_id, nguoi_dung_id=nd.nguoi.id, hanh_dong=hanh_dong, gia_tri=gia_tri,
                        so_khach=len(truoc), truoc=truoc, sau=sau)
        s.add(lo)
        s.flush()
    ra = {"thanh_cong": ok, "loi": loi, "lo_id": lo.id if lo else None, "so_thay_doi": len(truoc)}
    if hanh_dong == "doi_phu_trach" and isinstance(gia_tri, dict) and gia_tri.get("chuyen_co_hoi"):
        ra["co_hoi"] = co_hoi
    return ra


def _duoc_hoan_tac(nd: NguoiDangDung, lo: LoHangLoat) -> bool:
    return (lo.hoan_tac_luc is None and K._utc(lo.tao_luc) > bay_gio() - HAN_HOAN_TAC
            and (lo.nguoi_dung_id == nd.nguoi.id or nd.la_admin()))


def ds_lo(s: Session, nd: NguoiDangDung) -> list[dict]:
    """Lô 7 ngày gần nhất: Nhóm Admin thấy cả công ty, người khác thấy lô của mình."""
    q = select(LoHangLoat).where(LoHangLoat.cong_ty_id == nd.cong_ty_id, LoHangLoat.tao_luc > bay_gio() - timedelta(days=7))
    if not nd.la_admin():
        q = q.where(LoHangLoat.nguoi_dung_id == nd.nguoi.id)
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": lo.id, "hanh_dong": lo.hanh_dong, "ten": TEN.get(lo.hanh_dong, lo.hanh_dong), "gia_tri": lo.gia_tri,
             "so_khach": lo.so_khach, "nguoi": ten.get(lo.nguoi_dung_id, "?"), "tao_luc": K._iso(lo.tao_luc),
             "hoan_tac_luc": K._iso(lo.hoan_tac_luc), "hoan_tac_boi": ten.get(lo.hoan_tac_boi_id) if lo.hoan_tac_boi_id else None,
             "hoan_tac_duoc": _duoc_hoan_tac(nd, lo)}
            for lo in s.scalars(q.order_by(LoHangLoat.tao_luc.desc()).limit(100))]


def hoan_tac(s: Session, nd: NguoiDangDung, lo_id: int) -> dict:
    lo = s.get(LoHangLoat, lo_id)
    if not lo or lo.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy thao tác hàng loạt.")
    if lo.nguoi_dung_id != nd.nguoi.id and not nd.la_admin():
        raise HTTPException(403, "Chỉ người làm hoặc Nhóm Admin được hoàn tác.")
    if lo.hoan_tac_luc is not None:
        raise HTTPException(400, "Thao tác này đã được hoàn tác rồi.")
    if K._utc(lo.tao_luc) <= bay_gio() - HAN_HOAN_TAC:
        raise HTTPException(400, "Quá 24 giờ, không hoàn tác được nữa.")
    truong = TRUONG[lo.hanh_dong]
    ok, bo_qua = 0, []
    for kid, sau in lo.sau.items():
        k = s.get(KhachHang, int(kid))
        if not k or k.xoa_luc is not None:
            bo_qua.append({"id": int(kid), "ma_kh": k.ma_kh if k else "?", "ly_do": "khách đã bị xoá"})
            continue
        hien = _anh(s, k)
        if any(not _giong(hien[f], sau[f]) for f in truong):
            bo_qua.append({"id": k.id, "ma_kh": k.ma_kh, "ly_do": "đã bị sửa tiếp sau thao tác này"})
            continue
        cu = lo.truoc[kid]
        if "phu_trach_id" in truong:
            k.phu_trach_id = cu["phu_trach_id"]
            k.giao_luc = bay_gio()  # Lượt 1G: mốc luật thu hồi tính lại
        if "giai_doan_id" in truong:
            k.giai_doan_id, k.ly_do_giai_doan = cu["giai_doan_id"], cu["ly_do_giai_doan"]
        if "nhom_id" in truong:
            k.nhom_id = cu["nhom_id"]
        if "nguon_ids" in truong:
            K._dat_nguon(s, k, cu["nguon_ids"])
        if "lien_quan" in truong:
            for x in s.scalars(select(NguoiLienQuan).where(NguoiLienQuan.khach_id == k.id)).all():
                if x.nguoi_dung_id not in cu["lien_quan"]:
                    s.delete(x)
            s.flush()
            for u in cu["lien_quan"]:
                if u not in hien["lien_quan"]:
                    s.add(NguoiLienQuan(khach_id=k.id, nguoi_dung_id=u))
        k.sua_luc = bay_gio()
        K.ghi_nhat_ky(s, nd, "khach", k.id, "hoan_tac_hang_loat", truoc={f: hien[f] for f in truong},
                      sau={f: cu[f] for f in truong})
        K._he_thong(s, k, nd, f"Hoàn tác thao tác hàng loạt: {TEN.get(lo.hanh_dong, lo.hanh_dong)}")
        ok += 1
    lo.hoan_tac_luc, lo.hoan_tac_boi_id = bay_gio(), nd.nguoi.id
    K.ghi_nhat_ky(s, nd, "hang_loat", lo.id, "hoan_tac", sau={"thanh_cong": ok, "bo_qua": len(bo_qua)})
    return {"thanh_cong": ok, "bo_qua": bo_qua}
