"""Luật nhắc chăm sóc — 06/12/2026 Lượt 2H (KE_HOACH_DAY_DU 4.6, thay việc tự tạo việc của phần mềm cũ).

Mỗi luật: KHI khách (mối quan hệ thuộc danh sách chọn — trống = mọi MQH) không liên hệ >= N ngày THÌ tạo 1 công việc (tên / nội dung
theo mẫu có biến {{...}}) cho người phụ trách khách (hoặc 1 người cố định), hạn H giờ.
08/12/2026 Lượt 4E — thêm loại điều kiện (cột dieu_kien), N = so_ngay:
- "chua_mua_lai": khách đã có đơn (Đã duyệt / Hoàn thành) nhưng đơn gần nhất đặt cách đây >= N ngày.
- "bao_gia_chua_don": khách có báo giá (chưa xoá) tạo cách đây >= N ngày mà chưa thành đơn.
- 2 loại này nhắc 1 LẦN cho mỗi mốc (lần mua gần nhất / báo giá mới nhất quá N ngày): làm xong việc mà khách vẫn chưa mua thì
  không tạo lại liên tục; khách mua đơn mới / có báo giá mới quá hạn thì nhắc tiếp.
- Mặc định TẮT: luật mới tạo ra ở trạng thái tắt; không có luật nào bật thì không chạy gì.
- Chống trùng: khách đang có việc nhắc (của bất kỳ luật nào) chưa xong / chưa huỷ thì KHÔNG tạo thêm (phần mềm cũ tạo lặp mỗi ngày
  -> 367 việc quá hạn ở 1 tài khoản). 1 khách khớp nhiều luật trong 1 lần chạy -> chỉ luật đầu tiên (theo thứ tự).
- Kiểm biến khi lưu: biến lạ / ngoặc {{ }} lẻ -> không cho lưu (phần mềm cũ để lọt "{{at.e_account_name}}" ra tên việc).
- Chạy thử: tính danh sách, KHÔNG ghi. Chạy thật: tự chạy mỗi CHU_KY_GIAY (mọi giờ, chỉ khi có luật bật) hoặc Quản trị bấm "Chạy ngay".
  Nhật ký LanChayNhac: bấm tay luôn ghi; tự động chỉ ghi lần có tạo việc.
"""
import logging
import os
import re
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import (CHINH, CongTy, CongViec, CongViecKhach, GiaiDoan, KhachHang, LanChayNhac, LoaiCongViec, LuatNhac, NguoiDung,
                     ThanhVien, TraoDoi, bay_gio)

log = logging.getLogger("crm.luat_nhac")
CHU_KY_GIAY = 600  # tự chạy mỗi 10 phút
TOI_DA_BAO = 500
DIEU_KIEN = {"khong_lien_he": "Không liên hệ N ngày", "chua_mua_lai": "Chưa mua lại N ngày (tính từ đơn gần nhất)",
             "bao_gia_chua_don": "Báo giá chưa thành đơn N ngày"}
CHU_DK = {"khong_lien_he": "ngày chưa liên hệ", "chua_mua_lai": "ngày chưa mua lại", "bao_gia_chua_don": "ngày báo giá chưa thành đơn"}
BIEN = {"ten_khach": "Tên khách", "ma_kh": "Mã khách", "sdt": "SĐT khách", "mqh": "Mối quan hệ", "so_ngay": "Số ngày (chưa liên hệ / chưa mua lại / báo giá chờ)",
        "nguoi_phu_trach": "Người phụ trách"}
GIAO = {"phu_trach": "Người phụ trách khách", "nguoi": "1 người cố định"}
MO = ("moi", "dang_lam", "cho_xac_nhan")
_RE_BIEN = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")


def kiem_mau(v: str, ten: str, toi_da: int) -> str:
    v = str(v or "").strip()
    if len(v) > toi_da:
        raise HTTPException(400, f"{ten} tối đa {toi_da} ký tự.")
    la = [b for b in _RE_BIEN.findall(v) if b not in BIEN]
    if la:
        raise HTTPException(400, f"{ten} có biến lạ: {', '.join('{{' + b + '}}' for b in la)}. Chỉ dùng được: "
                                 + ", ".join("{{" + b + "}}" for b in BIEN) + ".")
    if "{{" in _RE_BIEN.sub("", v) or "}}" in _RE_BIEN.sub("", v):
        raise HTTPException(400, f"{ten} có ngoặc {{{{ }}}} chưa đóng / mở đủ.")
    return v


def dien_mau(v: str, gt: dict) -> str:
    return _RE_BIEN.sub(lambda m: str(gt.get(m.group(1), "")), v)


def _luat_dict(l: LuatNhac) -> dict:
    return {"id": l.id, "ten": l.ten, "bat": bool(l.bat), "thu_tu": l.thu_tu, "giai_doan_ids": l.giai_doan_ids or [], "so_ngay": l.so_ngay,
            "ten_viec": l.ten_viec, "noi_dung": l.noi_dung, "loai_id": l.loai_id, "muc_do": l.muc_do, "giao_cho": l.giao_cho,
            "nguoi_id": l.nguoi_id, "han_gio": l.han_gio, "dieu_kien": l.dieu_kien or "khong_lien_he"}


def _lan_dict(x: LanChayNhac, ten: dict) -> dict:
    return {"id": x.id, "luc": CV._iso(x.luc), "nguoi": ten.get(x.nguoi_dung_id, "Tự động") if x.nguoi_dung_id else "Tự động",
            "so_tao": x.so_tao, "so_bo_qua": x.so_bo_qua, "chi_tiet": x.chi_tiet}


def xem(s: Session, nd: NguoiDangDung) -> dict:
    nd.can("cai_dat_crm", Q.T, "Nhóm quyền của bạn không xem được Cài đặt CRM.")
    ct = nd.cong_ty_id
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return {"luat": [_luat_dict(l) for l in _ds_luat(s, ct)], "sua_duoc": nd.co("cai_dat_crm", Q.S), "bien": BIEN, "giao": GIAO, "dieu_kien": DIEU_KIEN,
            "lan_chay": [_lan_dict(x, ten) for x in s.scalars(select(LanChayNhac).where(LanChayNhac.cong_ty_id == ct)
                                                              .order_by(LanChayNhac.luc.desc()).limit(30))]}


def _ds_luat(s: Session, ct: int, chi_bat: bool = False) -> list[LuatNhac]:
    dk = [LuatNhac.cong_ty_id == ct, LuatNhac.xoa_luc.is_(None)]
    if chi_bat:
        dk.append(LuatNhac.bat.is_(True))
    return list(s.scalars(select(LuatNhac).where(*dk).order_by(LuatNhac.thu_tu, LuatNhac.id)))


def co_luat_bat(s: Session, ct: int) -> bool:
    return bool(_ds_luat(s, ct, True))


def lay(s: Session, nd: NguoiDangDung, lid: int) -> LuatNhac:
    l = s.get(LuatNhac, lid)
    if not l or l.cong_ty_id != nd.cong_ty_id or l.xoa_luc is not None:
        raise HTTPException(404, "Không tìm thấy luật nhắc.")
    return l


def luu(s: Session, nd: NguoiDangDung, d: dict, l: LuatNhac | None = None) -> LuatNhac:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (luật nhắc chăm sóc).")
    ct = nd.cong_ty_id
    ten = str(d.get("ten") or "").strip()
    if not ten or len(ten) > 200:
        raise HTTPException(400, "Tên luật 1–200 ký tự.")
    try:
        gd = sorted({int(x) for x in d.get("giai_doan_ids") or []})
        so_ngay = int(d.get("so_ngay") or 0)
        han = int(d.get("han_gio") or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "Số ngày / hạn / mối quan hệ không hợp lệ.")
    if gd and len(set(s.scalars(select(GiaiDoan.id).where(GiaiDoan.cong_ty_id == ct, GiaiDoan.id.in_(gd))))) != len(gd):
        raise HTTPException(400, "Mối quan hệ không hợp lệ.")
    if not 1 <= so_ngay <= 3650:
        raise HTTPException(400, "Số ngày từ 1 tới 3650.")
    dkien = d.get("dieu_kien") or "khong_lien_he"
    if not isinstance(dkien, str) or dkien not in DIEU_KIEN:  # 10/12/2026: gửi mảng / đối tượng -> trước đây lỗi 500
        raise HTTPException(400, "Loại điều kiện không hợp lệ.")
    if not 1 <= han <= 24 * 365:
        raise HTTPException(400, "Hạn công việc từ 1 giờ tới 1 năm.")
    ten_viec = kiem_mau(d.get("ten_viec"), "Tên công việc", 255)
    if not ten_viec:
        raise HTTPException(400, "Chưa nhập tên công việc.")
    noi_dung = kiem_mau(d.get("noi_dung"), "Nội dung", 5000)
    giao = d.get("giao_cho") or "phu_trach"
    if not isinstance(giao, str) or giao not in GIAO:  # 10/12/2026: như trên
        raise HTTPException(400, "Cách giao việc không hợp lệ.")
    nguoi = CV._dang_lam(s, ct, d.get("nguoi_id")) if giao == "nguoi" else None
    muc_do = d.get("muc_do") or "trung_binh"
    if muc_do not in CV.MUC_DO:
        raise HTTPException(400, "Mức độ không hợp lệ.")
    loai = d.get("loai_id") or None
    if loai is not None and not (l and str(l.loai_id) == str(loai)):
        loai = CV._chuan(s, nd, {"ten": "x", "loai_id": loai}, None)["loai_id"]
    truoc = _luat_dict(l) if l else None
    if l is None:
        l = LuatNhac(cong_ty_id=ct, tao_boi_id=nd.nguoi.id, bat=False,
                     thu_tu=(s.scalar(select(func.max(LuatNhac.thu_tu)).where(LuatNhac.cong_ty_id == ct)) or 0) + 1)
        s.add(l)
    l.ten, l.giai_doan_ids, l.so_ngay, l.han_gio, l.ten_viec, l.noi_dung = ten, gd, so_ngay, han, ten_viec, noi_dung
    l.giao_cho, l.nguoi_id, l.muc_do, l.loai_id = giao, nguoi, muc_do, loai
    l.dieu_kien = None if dkien == "khong_lien_he" else dkien
    if "bat" in d and truoc is not None:  # luật MỚI luôn tắt; bật ở danh sách sau khi đã chạy thử
        l.bat = bool(d.get("bat"))
    l.sua_luc = bay_gio()
    s.flush()
    sau = _luat_dict(l)
    if truoc is None:
        K.ghi_nhat_ky(s, nd, "luat_nhac", l.id, "tao", sau=sau)
    else:
        doi = {k: sau[k] for k in sau if sau[k] != truoc[k]}
        if doi:
            K.ghi_nhat_ky(s, nd, "luat_nhac", l.id, "sua", truoc={k: truoc[k] for k in doi}, sau=doi)
    return l


def bat_tat(s: Session, nd: NguoiDangDung, l: LuatNhac, bat: bool) -> LuatNhac:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (luật nhắc chăm sóc).")
    if bool(l.bat) != bat:
        K.ghi_nhat_ky(s, nd, "luat_nhac", l.id, "sua", truoc={"bat": bool(l.bat)}, sau={"bat": bat})
        l.bat, l.sua_luc = bat, bay_gio()
    return l


def xoa(s: Session, nd: NguoiDangDung, l: LuatNhac):
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (luật nhắc chăm sóc).")
    l.xoa_luc, l.bat = bay_gio(), False
    K.ghi_nhat_ky(s, nd, "luat_nhac", l.id, "xoa", truoc=_luat_dict(l))


# ---------------------------------------------------------------- tính + chạy
def tinh(s: Session, ct: int, luat: list[LuatNhac], luc=None) -> tuple[list[dict], list[dict]]:
    """[(việc sẽ tạo)], [(khách khớp nhưng bỏ qua + lý do)] — không ghi gì."""
    luc = luc or bay_gio()
    gd = dict(s.execute(select(GiaiDoan.id, GiaiDoan.ten).where(GiaiDoan.cong_ty_id == ct)).all())
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    dang_lam = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == ct, ThanhVien.dang_dung.is_(True))))
    dang_nhac = exists().where(CongViecKhach.khach_id == KhachHang.id, CongViecKhach.cong_viec_id == CongViec.id,
                               CongViec.luat_nhac_id.is_not(None), CongViec.xoa_luc.is_(None), CongViec.trang_thai.in_(MO))
    da = set()
    tao, bo = [], []
    hom_nay = luc.astimezone(CV.GIO_VN).date()
    for l in luat:
        loai_dk = l.dieu_kien or "khong_lien_he"
        dk = [KhachHang.cong_ty_id == ct, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == CHINH]
        if loai_dk == "khong_lien_he":
            dk.append(func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc) < luc - timedelta(days=l.so_ngay))
            cot_moc = func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc)
        else:
            cot_moc = _cot_moc(ct, loai_dk, hom_nay - timedelta(days=l.so_ngay))
            dk.append(cot_moc.is_not(None))
            if loai_dk == "chua_mua_lai":
                dk.append(cot_moc <= hom_nay - timedelta(days=l.so_ngay))
        if l.giai_doan_ids:
            dk.append(KhachHang.giai_doan_id.in_(l.giai_doan_ids))
        hang = s.execute(select(KhachHang, dang_nhac, cot_moc).where(*dk).order_by(KhachHang.id)).all()
        da_nhac = _lan_nhac_cuoi(s, l.id, [r[0].id for r in hang]) if loai_dk != "khong_lien_he" else {}
        for k, co_viec, moc in hang:
            if k.id in da:
                continue
            if loai_dk == "khong_lien_he":
                so_ngay = (luc - CV._utc(k.lien_he_cuoi or k.tao_luc)).days
            else:
                moc = moc if isinstance(moc, date) else date.fromisoformat(str(moc)[:10])
                so_ngay = (hom_nay - moc).days
                if k.id in da_nhac and da_nhac[k.id] >= moc:
                    continue  # mốc này đã nhắc rồi (việc đã làm xong) -> chờ mốc mới
            da.add(k.id)
            muc = {"luat_id": l.id, "luat": l.ten, "khach_id": k.id, "ma_kh": k.ma_kh, "ten_khach": k.ten, "so_ngay": so_ngay,
                   "chu": CHU_DK[loai_dk]}
            if co_viec:
                bo.append(dict(muc, ly_do="đang có việc nhắc chưa xong"))
                continue
            nguoi = l.nguoi_id if l.giao_cho == "nguoi" else k.phu_trach_id
            if not nguoi:
                bo.append(dict(muc, ly_do="khách chưa có người phụ trách"))
                continue
            if nguoi not in dang_lam:
                bo.append(dict(muc, ly_do="người nhận việc đã nghỉ"))
                continue
            gt = {"ten_khach": k.ten, "ma_kh": k.ma_kh, "sdt": k.sdt or "", "mqh": gd.get(k.giai_doan_id, ""), "so_ngay": so_ngay,
                  "nguoi_phu_trach": ten.get(k.phu_trach_id, "")}
            tao.append(dict(muc, nguoi_id=nguoi, nguoi=ten.get(nguoi, ""), ten_viec=dien_mau(l.ten_viec, gt)[:255],
                            noi_dung=dien_mau(l.noi_dung or "", gt), han_gio=l.han_gio, muc_do=l.muc_do, loai_id=l.loai_id,
                            giao_boi=l.tao_boi_id))
    return tao, bo


def _cot_moc(ct: int, loai_dk: str, han: date):
    """Mốc (ngày) theo khách: ngày đặt đơn gần nhất / ngày tạo báo giá mới nhất đã quá N ngày mà chưa thành đơn."""
    from .models import BaoGia, DonHang
    if loai_dk == "chua_mua_lai":
        return (select(func.max(DonHang.ngay_dat)).where(DonHang.cong_ty_id == ct, DonHang.khach_id == KhachHang.id,
                                                       DonHang.trang_thai.in_(("da_duyet", "hoan_thanh"))).correlate(KhachHang).scalar_subquery())
    return (select(func.max(BaoGia.ngay_tao)).where(BaoGia.cong_ty_id == ct, BaoGia.khach_id == KhachHang.id, BaoGia.xoa_luc.is_(None),
                                                  BaoGia.don_id.is_(None), BaoGia.ngay_tao <= han).correlate(KhachHang).scalar_subquery())


def _lan_nhac_cuoi(s: Session, luat_id: int, khach_ids: list[int]) -> dict[int, date]:
    """Ngày (giờ VN) luật này tạo việc nhắc gần nhất cho từng khách."""
    if not khach_ids:
        return {}
    ra = {}
    for kid, luc in s.execute(select(CongViecKhach.khach_id, func.max(CongViec.tao_luc)).join(CongViec, CongViec.id == CongViecKhach.cong_viec_id)
                              .where(CongViec.luat_nhac_id == luat_id, CongViecKhach.khach_id.in_(khach_ids)).group_by(CongViecKhach.khach_id)):
        ra[kid] = CV._utc(luc).astimezone(CV.GIO_VN).date()
    return ra


def chay(s: Session, ct: int, nd: NguoiDangDung | None = None, chay_thu: bool = True, luat_id: int | None = None, luc=None) -> dict:
    """nd = None: tự động (chỉ luật bật). Bấm tay: luat_id = 1 luật (chạy thử được cả luật đang tắt) hoặc mọi luật bật."""
    luc = luc or bay_gio()
    if luat_id:
        luat = [l for l in _ds_luat(s, ct) if l.id == luat_id]
        if not luat:
            raise HTTPException(404, "Không tìm thấy luật nhắc.")
        if not chay_thu and not luat[0].bat:
            raise HTTPException(400, "Luật đang tắt — bật luật trước khi chạy thật.")
    else:
        luat = _ds_luat(s, ct, True)
    tao, bo = tinh(s, ct, luat, luc)
    kq = {"chay_thu": chay_thu, "so_tao": len(tao), "so_bo_qua": len(bo), "tao": tao[:TOI_DA_BAO], "bo_qua": bo[:TOI_DA_BAO],
          "co_luat": bool(luat)}
    if chay_thu:
        return kq
    if tao:
        loai_dung = {lid for lid in s.scalars(select(LoaiCongViec.id).where(LoaiCongViec.cong_ty_id == ct, LoaiCongViec.an.is_not(True)))}
        ma = CV.ma_lien_tiep(s, ct, len(tao))
        viec = []
        for i, m in enumerate(tao):
            viec.append(CongViec(cong_ty_id=ct, ma=ma[i], ten=m["ten_viec"], noi_dung=m["noi_dung"], bat_dau=luc.replace(microsecond=0),
                                 ket_thuc=luc.replace(microsecond=0) + timedelta(hours=m["han_gio"]), muc_do=m["muc_do"],
                                 loai_id=m["loai_id"] if m["loai_id"] in loai_dung else None, mau="", nguoi_lam_id=m["nguoi_id"],
                                 nguoi_giao_id=nd.nguoi.id if nd else m["giao_boi"], trang_thai="moi", quan_trong=False,
                                 luat_nhac_id=m["luat_id"]))
        s.add_all(viec)
        s.flush()
        for m, cv in zip(tao, viec):
            m["cong_viec_id"], m["ma"] = cv.id, cv.ma
            s.add(CongViecKhach(cong_viec_id=cv.id, khach_id=m["khach_id"]))
            K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "tao", sau={"ten": cv.ten, "nguoi_lam_id": cv.nguoi_lam_id, "khach": [m["khach_id"]],
                                                                  "luat_nhac_id": m["luat_id"]}, cong_ty_id=ct)
            s.add(TraoDoi(cong_ty_id=ct, khach_id=m["khach_id"], nguoi_dung_id=nd.nguoi.id if nd else None, loai="he_thong",
                          noi_dung=f"Luật nhắc \"{m['luat']}\": {m['so_ngay']} {m['chu']} → tạo công việc {cv.ma}: {cv.ten} "
                                   f"cho {m['nguoi']}"))
        kq["tao"] = tao[:TOI_DA_BAO]
    if nd is None and not tao:
        return kq  # tự động: không tạo gì -> không ghi lần chạy
    s.add(LanChayNhac(cong_ty_id=ct, luc=luc, nguoi_dung_id=nd.nguoi.id if nd else None, so_tao=len(tao), so_bo_qua=len(bo),
                      chi_tiet={"tao": tao[:TOI_DA_BAO], "bo_qua": bo[:TOI_DA_BAO]}))
    s.flush()
    return kq


def chay_bang_tay(s: Session, nd: NguoiDangDung, chay_thu: bool, luat_id: int | None) -> dict:
    nd.can("cai_dat_crm", Q.T if chay_thu else Q.S, "Nhóm quyền của bạn không được chạy luật nhắc chăm sóc.")
    return chay(s, nd.cong_ty_id, nd, chay_thu, luat_id)


def tu_chay(luc=None) -> list[int]:
    """Gọi định kỳ: mỗi công ty có luật bật -> chạy thật. Lỗi 1 công ty không làm hỏng công ty khác."""
    from . import db
    co_tao = []
    with db.phien() as s:
        cts = [c for c in s.scalars(select(CongTy.id)) if co_luat_bat(s, c)]
    for ct in cts:
        try:
            with db.phien() as s:
                if chay(s, ct, None, chay_thu=False, luc=luc)["so_tao"]:
                    co_tao.append(ct)
        except Exception:
            log.exception("Luật nhắc chăm sóc tự động công ty %s lỗi", ct)
    return co_tao


def bat_tu_dong() -> bool:
    return os.environ.get("CRM_NHAC_TU_DONG", "1") != "0"
