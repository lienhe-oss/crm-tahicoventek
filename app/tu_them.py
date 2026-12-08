"""Tự thêm khách vào chiến dịch + luật đổi mối quan hệ khi cơ hội thành công — 07/12/2026 Lượt 3F (DAC_TA_LUOT_3.md mục 3F).

Cả 2 mặc định TẮT.

1) Tự thêm khách (cd.tu_them):
   {"bat": bool,
    "danh_sach": {"bat": bool, "tu": "YYYY-MM-DD", "den": "YYYY-MM-DD", "khong_tuong_tac_ngay": N},   # thời gian tạo khách, không liên hệ N ngày
    "nhom": {"bat": bool, "nhom_ids": [], "tinh": [], "phu_trach_ids": [], "giai_doan_ids": []},
    "don_hang": {"bat": bool, "khong_dat_hang_ngay": N, "tu": d, "den": d, "gia_tri_tu": đ, "gia_tri_den": đ,
                 "san_pham": [{"id", "ma", "ten"}]},                                                # 08/12/2026 Lượt 4E
    "lan_cuoi": {"luc": iso, "so": n, "loi": "..."}}                                               # máy ghi
   - Khối "Từ đơn hàng" chỉ tính đơn Đã duyệt / Hoàn thành. "Không đặt hàng N ngày" = khách ĐÃ từng mua nhưng N ngày nay
     không có đơn nào. Ngày đặt / giá trị / sản phẩm: khách có ÍT NHẤT 1 đơn khớp cùng lúc mọi điều kiện đã điền.
   - Khối bật phải có ít nhất 1 điều kiện (không cho "thêm mọi khách" do quên điền).
   - Bật 2 khối: khách khớp 1 trong 2 khối là được thêm. Trong 1 khối: khớp TẤT CẢ điều kiện đã điền.
   - Không thêm trùng: khách đã có cơ hội (kể cả đã kết thúc) trong chiến dịch thì bỏ qua -> chạy lại không thêm lại.
   - Khách Hộp chờ / đã xoá bỏ qua. Mỗi lượt tối đa TOI_DA_MOI_LUOT khách (cũ nhất trước), lượt sau thêm tiếp.
   - Máy tự chạy mỗi 10 phút (CRM_TU_THEM_TU_DONG=0 để tắt cả máy); cơ hội tạo bởi "Hệ thống", nguồn "Tự động", rồi chiến dịch tự chia.
2) Luật đổi mối quan hệ (CongTy.luat_mqh): {"bat": bool, "giai_doan_id": id, "khong_ha": bool}
   Cơ hội thành công -> đổi mối quan hệ của khách thành giai_doan_id. khong_ha (mặc định bật): khách đang ở mối quan hệ
   đứng SAU (thứ tự lớn hơn) thì giữ nguyên, không bị kéo lùi.
"""
import logging
import os
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from . import chia
from . import chien_dich as CD
from . import co_hoi as CH
from . import cong_viec as CV
from . import db
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import ChienDich, CoHoi, CongTy, DongBan, DonHang, GiaiDoan, KhachHang, bay_gio

log = logging.getLogger("crm.tu_them")
CHU_KY_GIAY = 600
TOI_DA_MOI_LUOT = 500


def bat_tu_dong() -> bool:
    return os.environ.get("CRM_TU_THEM_TU_DONG", "1") != "0"


def _ds_so(v, ten: str) -> list[int]:
    if v in (None, ""):
        return []
    if not isinstance(v, list):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    try:
        return list(dict.fromkeys(int(x) for x in v))
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")


def _ngay(v, ten: str) -> str:
    v = str(v or "").strip()[:10]
    if v:
        CV.doc_gio(v + "T00:00", ten)
    return v


def chuan(d, cu: dict | None = None) -> dict:
    """Kiểm + chuẩn hoá cấu hình tự thêm khách (giữ lan_cuoi cũ)."""
    if d in (None, ""):
        d = {}
    if not isinstance(d, dict):
        raise HTTPException(400, "Cấu hình tự thêm khách không hợp lệ.")
    ds, nh, dh = d.get("danh_sach") or {}, d.get("nhom") or {}, d.get("don_hang") or {}
    if not isinstance(ds, dict) or not isinstance(nh, dict) or not isinstance(dh, dict):
        raise HTTPException(400, "Cấu hình tự thêm khách không hợp lệ.")
    n = ds.get("khong_tuong_tac_ngay")
    try:
        n = int(n) if n not in (None, "") else None
    except (TypeError, ValueError):
        raise HTTPException(400, "Số ngày không tương tác phải là số.")
    if n is not None and not 1 <= n <= 3650:
        raise HTTPException(400, "Số ngày không tương tác: 1–3650.")
    ra = {"bat": bool(d.get("bat")),
          "danh_sach": {"bat": bool(ds.get("bat")), "tu": _ngay(ds.get("tu"), "ngày tạo khách từ"), "den": _ngay(ds.get("den"), "ngày tạo khách đến"),
                        "khong_tuong_tac_ngay": n},
          "nhom": {"bat": bool(nh.get("bat")), "nhom_ids": _ds_so(nh.get("nhom_ids"), "Nhóm khách"),
                   "tinh": [str(x).strip()[:100] for x in (nh.get("tinh") or []) if str(x).strip()][:50],
                   "phu_trach_ids": _ds_so(nh.get("phu_trach_ids"), "Người phụ trách"), "giai_doan_ids": _ds_so(nh.get("giai_doan_ids"), "Mối quan hệ")}}
    if ra["danh_sach"]["bat"] and not (ra["danh_sach"]["tu"] or ra["danh_sach"]["den"] or n):
        raise HTTPException(400, "Khối \"Từ danh sách\" đang bật nhưng chưa có điều kiện nào (ngày tạo / không tương tác N ngày).")
    if ra["nhom"]["bat"] and not any(ra["nhom"][f] for f in ("nhom_ids", "tinh", "phu_trach_ids", "giai_doan_ids")):
        raise HTTPException(400, "Khối \"Từ nhóm\" đang bật nhưng chưa chọn điều kiện nào (nhóm / tỉnh / người phụ trách / mối quan hệ).")
    ra["don_hang"] = _chuan_don(dh)
    if ra["bat"] and not (ra["danh_sach"]["bat"] or ra["nhom"]["bat"] or ra["don_hang"]["bat"]):
        raise HTTPException(400, "Bật tự thêm khách thì phải bật ít nhất 1 khối điều kiện.")
    if cu and cu.get("lan_cuoi"):
        ra["lan_cuoi"] = cu["lan_cuoi"]
    return ra


def _so_nguyen(v, ten: str, nho: int, lon: int) -> int | None:
    if v in (None, ""):
        return None
    try:
        n = int(str(v).replace(".", "").replace(",", "").strip())
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} phải là số.")
    if not nho <= n <= lon:
        raise HTTPException(400, f"{ten}: {nho:,}–{lon:,}.".replace(",", "."))
    return n


def _chuan_don(dh: dict) -> dict:
    """08/12/2026 Lượt 4E: khối "Từ đơn hàng"."""
    sp = []
    for x in dh.get("san_pham") or []:
        try:
            sp.append({"id": int(x["id"]), "ma": str(x.get("ma") or "")[:80], "ten": str(x.get("ten") or "")[:255]})
        except (TypeError, ValueError, KeyError):
            raise HTTPException(400, "Sản phẩm (khối Từ đơn hàng) không hợp lệ.")
    sp = list({x["id"]: x for x in sp}.values())[:50]
    ra = {"bat": bool(dh.get("bat")), "khong_dat_hang_ngay": _so_nguyen(dh.get("khong_dat_hang_ngay"), "Số ngày không đặt hàng", 1, 3650),
          "tu": _ngay(dh.get("tu"), "ngày đặt đơn từ"), "den": _ngay(dh.get("den"), "ngày đặt đơn đến"),
          "gia_tri_tu": _so_nguyen(dh.get("gia_tri_tu"), "Giá trị đơn từ", 0, 10**13), "gia_tri_den": _so_nguyen(dh.get("gia_tri_den"), "Giá trị đơn đến", 0, 10**13),
          "san_pham": sp}
    if ra["tu"] and ra["den"] and ra["tu"] > ra["den"]:
        raise HTTPException(400, "Ngày đặt đơn: \"từ\" phải trước \"đến\".")
    if ra["gia_tri_tu"] is not None and ra["gia_tri_den"] is not None and ra["gia_tri_tu"] > ra["gia_tri_den"]:
        raise HTTPException(400, "Giá trị đơn: \"từ\" phải nhỏ hơn \"đến\".")
    if ra["bat"] and not any(ra[f] not in (None, "", []) for f in ("khong_dat_hang_ngay", "tu", "den", "gia_tri_tu", "gia_tri_den", "san_pham")):
        raise HTTPException(400, "Khối \"Từ đơn hàng\" đang bật nhưng chưa có điều kiện nào.")
    return ra


DON_TINH = ("da_duyet", "hoan_thanh")


def _dk_don(cong_ty_id: int, dh: dict, luc) -> list:
    """Điều kiện SQL (trên KhachHang) của khối Từ đơn hàng."""
    dk = []
    co_ban = [DonHang.cong_ty_id == cong_ty_id, DonHang.khach_id == KhachHang.id, DonHang.trang_thai.in_(DON_TINH)]
    if dh.get("khong_dat_hang_ngay"):
        moc = (luc.astimezone(CV.GIO_VN).date() if luc else DH_hom_nay()) - timedelta(days=int(dh["khong_dat_hang_ngay"]))
        dk.append(exists().where(*co_ban))
        dk.append(~exists().where(*co_ban, DonHang.ngay_dat > moc))
    rieng = []
    if dh.get("tu"):
        rieng.append(DonHang.ngay_dat >= date.fromisoformat(dh["tu"]))
    if dh.get("den"):
        rieng.append(DonHang.ngay_dat <= date.fromisoformat(dh["den"]))
    if dh.get("gia_tri_tu") is not None:
        rieng.append(DonHang.tong_cong >= int(dh["gia_tri_tu"]))
    if dh.get("gia_tri_den") is not None:
        rieng.append(DonHang.tong_cong <= int(dh["gia_tri_den"]))
    if dh.get("san_pham"):
        rieng.append(exists().where(DongBan.loai == "don", DongBan.cha_id == DonHang.id, DongBan.san_pham_id.in_([x["id"] for x in dh["san_pham"]])))
    if rieng:
        dk.append(exists().where(*co_ban, *rieng))
    return dk


def DH_hom_nay():
    from . import don_hang
    return don_hang.hom_nay()


def dieu_kien(cong_ty_id: int, cfg: dict, cd_id: int | None, luc=None) -> list | None:
    """Điều kiện SQL trên KhachHang; None = không khối nào bật (không thêm ai)."""
    luc = luc or bay_gio()
    khoi = []
    ds = cfg.get("danh_sach") or {}
    if ds.get("bat"):
        dk = []
        if ds.get("tu"):
            dk.append(KhachHang.tao_luc >= CV.doc_gio(ds["tu"] + "T00:00", "ngày"))
        if ds.get("den"):
            dk.append(KhachHang.tao_luc < CV.doc_gio(ds["den"] + "T00:00", "ngày") + timedelta(days=1))
        if ds.get("khong_tuong_tac_ngay"):
            moc = luc - timedelta(days=int(ds["khong_tuong_tac_ngay"]))
            dk.append(func.coalesce(KhachHang.lien_he_cuoi, KhachHang.tao_luc) < moc)
        if dk:
            khoi.append(and_(*dk))
    nh = cfg.get("nhom") or {}
    if nh.get("bat"):
        dk = []
        if nh.get("nhom_ids"):
            dk.append(KhachHang.nhom_id.in_(nh["nhom_ids"]))
        if nh.get("tinh"):
            dk.append(or_(*[KhachHang.tinh.ilike(f"%{t}%") for t in nh["tinh"]]))
        if nh.get("phu_trach_ids"):
            dk.append(KhachHang.phu_trach_id.in_(nh["phu_trach_ids"]))
        if nh.get("giai_doan_ids"):
            dk.append(KhachHang.giai_doan_id.in_(nh["giai_doan_ids"]))
        if dk:
            khoi.append(and_(*dk))
    dhc = cfg.get("don_hang") or {}
    if dhc.get("bat"):
        dk = _dk_don(cong_ty_id, dhc, luc)
        if dk:
            khoi.append(and_(*dk))
    if not khoi:
        return None
    ra = [KhachHang.cong_ty_id == cong_ty_id, KhachHang.xoa_luc.is_(None), KhachHang.trang_thai == K.CHINH, or_(*khoi)]
    if cd_id:
        ra.append(~exists().where(CoHoi.chien_dich_id == cd_id, CoHoi.khach_id == KhachHang.id, CoHoi.xoa_luc.is_(None)))
    return ra


def chay_thu(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    """Đếm + liệt kê khách sẽ được thêm (KHÔNG ghi gì). d = {"chien_dich_id": (tuỳ), "tu_them": cấu hình}."""
    nd.can("chien_dich", Q.T, "Nhóm quyền của bạn chưa được vào Chiến dịch.")
    if not (nd.co("chien_dich", Q.TH) or nd.co("chien_dich", Q.S)):
        raise HTTPException(403, "Nhóm quyền của bạn không được thêm / sửa chiến dịch.")
    cd_id = None
    if d.get("chien_dich_id"):
        cd_id = CD.lay(s, nd, int(d["chien_dich_id"])).id
    cfg = chuan(dict(d.get("tu_them") or {}, bat=False))
    dk = dieu_kien(nd.cong_ty_id, cfg, cd_id)
    if dk is None:
        return {"so": 0, "mau": [], "so_xem_duoc": 0, "toi_da": TOI_DA_MOI_LUOT}
    so = s.scalar(select(func.count()).select_from(KhachHang).where(*dk))
    xem = K.dieu_kien_xem(s, nd)
    so_xem = s.scalar(select(func.count()).select_from(KhachHang).where(*dk, *xem))
    mau = [{"id": k.id, "ma_kh": k.ma_kh, "ten": k.ten} for k in s.scalars(select(KhachHang).where(*dk, *xem).order_by(KhachHang.tao_luc, KhachHang.id).limit(20))]
    return {"so": so, "so_xem_duoc": so_xem, "mau": mau, "toi_da": TOI_DA_MOI_LUOT}


def chay(s: Session, cd: ChienDich, luc=None) -> int:
    """Thêm khách khớp điều kiện vào chiến dịch (hệ thống làm). Trả số cơ hội đã tạo."""
    cfg = cd.tu_them or {}
    if not cfg.get("bat") or cd.xoa_luc is not None:
        return 0
    dk = dieu_kien(cd.cong_ty_id, cfg, cd.id, luc)
    if dk is None:
        return 0
    so, loi = 0, ""
    for k in s.scalars(select(KhachHang).where(*dk).order_by(KhachHang.tao_luc, KhachHang.id).limit(TOI_DA_MOI_LUOT)).all():
        try:
            with s.begin_nested():
                ch = CH.tao_mot(s, None, cd, k, {"nguon": "tu_dong", "chi_tiet_nguon": "Tự thêm theo điều kiện chiến dịch"}, tu_dong=True)
                chia.chia_mot(s, None, cd, ch)
            so += 1
        except HTTPException as e:  # vd chặn trùng (khách có cơ hội mở do vừa thêm tay) -> bỏ qua khách đó
            loi = str(e.detail)
    cd.tu_them = dict(cfg, lan_cuoi={"luc": CV._iso(bay_gio()), "so": so, "loi": loi})
    if so:
        K.ghi_nhat_ky(s, None, "chien_dich", cd.id, "tu_them", sau={"so": so}, cong_ty_id=cd.cong_ty_id)
    return so


def chay_ngay(s: Session, nd: NguoiDangDung, cd: ChienDich) -> dict:
    if not CD.sua_duoc(nd, cd):
        raise HTTPException(403, "Chỉ người quản lý chiến dịch (có ô Sửa) được chạy ngay.")
    if not (cd.tu_them or {}).get("bat"):
        raise HTTPException(400, "Chiến dịch chưa bật tự thêm khách.")
    return {"so": chay(s, cd)}


def tu_chay(luc=None) -> int:
    """Mỗi 10 phút: chạy mọi chiến dịch đang bật. Lỗi 1 chiến dịch chỉ ghi log, chiến dịch khác vẫn chạy."""
    with db.phien() as s:
        ids = [c.id for c in s.scalars(select(ChienDich).where(ChienDich.xoa_luc.is_(None))) if (c.tu_them or {}).get("bat")]
    tong = 0
    for cid in ids:
        try:
            with db.phien() as s:
                n = chay(s, s.get(ChienDich, cid), luc)
                if n:
                    log.info("Tự thêm khách: chiến dịch %s thêm %s", cid, n)
                tong += n
        except Exception:
            log.exception("Tự thêm khách chiến dịch %s lỗi", cid)
    return tong


# ---------------------------------------------------------------- luật đổi mối quan hệ
def doc_luat_mqh(s: Session, nd: NguoiDangDung) -> dict:
    nd.can("cai_dat_crm", Q.T, "Nhóm quyền của bạn không xem được Cài đặt CRM.")
    ct = s.get(CongTy, nd.cong_ty_id)
    d = ct.luat_mqh or {}
    return {"bat": bool(d.get("bat")), "giai_doan_id": d.get("giai_doan_id"), "khong_ha": d.get("khong_ha", True), "sua_duoc": nd.co("cai_dat_crm", Q.S),
            "don_dau_bat": bool(d.get("don_dau_bat")), "don_dau_giai_doan_id": d.get("don_dau_giai_doan_id")}


def luu_luat_mqh(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    def _gd(gid):
        if gid in (None, ""):
            return None
        g = s.get(GiaiDoan, int(gid))
        if not g or g.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(400, "Mối quan hệ không hợp lệ.")
        return g.id
    gid, gid2 = _gd(d.get("giai_doan_id")), _gd(d.get("don_dau_giai_doan_id"))
    if d.get("bat") and not gid:
        raise HTTPException(400, "Bật luật thì phải chọn mối quan hệ đích.")
    if d.get("don_dau_bat") and not gid2:
        raise HTTPException(400, "Bật luật \"có đơn hàng đầu tiên\" thì phải chọn mối quan hệ đích.")
    ct = s.get(CongTy, nd.cong_ty_id)
    moi = {"bat": bool(d.get("bat")), "giai_doan_id": gid, "khong_ha": bool(d.get("khong_ha", True)),
           "don_dau_bat": bool(d.get("don_dau_bat")), "don_dau_giai_doan_id": gid2}  # 08/12/2026 Lượt 4E
    K.ghi_nhat_ky(s, nd, "cong_ty", ct.id, "luat_mqh", truoc=ct.luat_mqh or {}, sau=moi)
    ct.luat_mqh = moi
    return doc_luat_mqh(s, nd)


def ap_luat_mqh(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi, k: KhachHang):
    """Cơ hội vừa thành công -> đổi mối quan hệ khách theo luật công ty (nếu bật)."""
    if ch.ket_qua != "thanh_cong":
        return
    luat = s.get(CongTy, cd.cong_ty_id).luat_mqh or {}
    if luat.get("bat"):
        _doi_mqh(s, nd, k, luat.get("giai_doan_id"), luat.get("khong_ha", True), f"Cơ hội thành công ({cd.ma})", "co_hoi_thanh_cong",
                 f"cơ hội thành công ở {cd.ma}")


def ap_luat_don_dau(s: Session, nd: NguoiDangDung | None, dh) -> None:
    """08/12/2026 Lượt 4E: đơn hàng ĐẦU TIÊN của khách vừa được duyệt (hình thức "Đơn lần đầu") -> đổi mối quan hệ (nếu bật)."""
    if dh.hinh_thuc != "lan_dau":
        return
    luat = s.get(CongTy, dh.cong_ty_id).luat_mqh or {}
    if luat.get("don_dau_bat"):
        _doi_mqh(s, nd, s.get(KhachHang, dh.khach_id), luat.get("don_dau_giai_doan_id"), luat.get("khong_ha", True),
                 f"Có đơn hàng đầu tiên ({dh.ma})", "don_dau", f"có đơn hàng đầu tiên {dh.ma}")


def _doi_mqh(s: Session, nd, k: KhachHang, gid, khong_ha: bool, ly_do: str, theo_luat: str, chu: str):
    if not k or not gid or k.giai_doan_id == gid:
        return
    moi = s.get(GiaiDoan, gid)
    if not moi or moi.cong_ty_id != k.cong_ty_id:
        return
    cu = s.get(GiaiDoan, k.giai_doan_id) if k.giai_doan_id else None
    if khong_ha and cu and (cu.thu_tu or 0) > (moi.thu_tu or 0):
        return
    K.ghi_nhat_ky(s, nd, "khach", k.id, "doi_giai_doan", {"giai_doan_id": k.giai_doan_id}, {"giai_doan_id": moi.id, "theo_luat": theo_luat},
                  cong_ty_id=k.cong_ty_id)
    k.giai_doan_id, k.ly_do_giai_doan, k.sua_luc = moi.id, ly_do, bay_gio()
    K._he_thong(s, k, nd, f"Đổi mối quan hệ: {cu.ten if cu else '—'} -> {moi.ten} (luật: {chu})")
