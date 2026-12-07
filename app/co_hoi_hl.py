"""Thao tác hàng loạt trên cơ hội + sao chép chiến dịch + tab Khách hàng của chiến dịch — 07/12/2026 Lượt 3E (DAC_TA_LUOT_3.md mục 3E).

Hàng loạt: mỗi cơ hội qua đúng kiểm tra như làm tay (co_hoi.sua / xoa / tao, cong_viec.tao) trong 1 savepoint;
cơ hội nào lỗi bỏ cơ hội đó (báo lý do), cơ hội khác vẫn làm. Tối đa 1.000 cơ hội / lần.
"""
from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from . import chia
from . import chien_dich as CD
from . import co_hoi as CH
from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import ChienDich, CoHoi, KhachHang, bay_gio

TOI_DA = 1000
VIEC = {"phu_trach": "Chuyển người phụ trách", "buoc": "Đổi bước", "sao_chep": "Sao chép sang chiến dịch khác", "xoa": "Xoá", "cong_viec": "Thêm công việc"}


def _ids(v) -> list[int]:
    try:
        ra = list(dict.fromkeys(int(x) for x in (v or [])))
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách cơ hội không hợp lệ.")
    if not ra:
        raise HTTPException(400, "Chưa chọn cơ hội.")
    if len(ra) > TOI_DA:
        raise HTTPException(400, f"Tối đa {TOI_DA} cơ hội mỗi lần.")
    return ra


def lam(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    viec = d.get("hanh_dong")
    if viec not in VIEC:
        raise HTTPException(400, "Thao tác không hợp lệ.")
    ids = _ids(d.get("ids"))
    gt = d.get("gia_tri") if isinstance(d.get("gia_tri"), dict) else {}
    if viec == "cong_viec":
        nd.can("cong_viec", Q.TH, "Nhóm quyền của bạn không được thêm công việc.")
        if not str(gt.get("ten") or "").strip():
            raise HTTPException(400, "Nhập tên công việc.")
    if viec == "sao_chep":
        try:
            dich = int(gt.get("chien_dich_id"))
        except (TypeError, ValueError):
            raise HTTPException(400, "Chọn chiến dịch đích.")
        cd_dich = s.scalar(select(ChienDich).where(ChienDich.id == dich, ChienDich.cong_ty_id == nd.cong_ty_id, ChienDich.xoa_luc.is_(None)))
        if not cd_dich:
            raise HTTPException(400, "Chiến dịch đích không tồn tại.")
    ok, loi = 0, []
    for hid in ids:
        try:
            with s.begin_nested():
                ch = CH.lay(s, nd, hid)
                _mot(s, nd, ch, viec, gt)
            ok += 1
        except HTTPException as e:
            loi.append({"id": hid, "loi": e.detail if isinstance(e.detail, str) else str(e.detail)})
    if ok:
        K.ghi_nhat_ky(s, nd, "co_hoi_hang_loat", None, viec, sau={"so": ok, "gia_tri": gt, "ids": ids[:200]})
    return {"thanh_cong": ok, "loi": loi}


def _mot(s: Session, nd: NguoiDangDung, ch: CoHoi, viec: str, gt: dict):
    if viec == "phu_trach":
        v = gt.get("phu_trach_id")
        CH.sua(s, nd, ch, {"phu_trach_id": v if v not in ("", None) else None})
    elif viec == "buoc":
        if ch.chien_dich_id != int(gt.get("chien_dich_id") or 0):
            raise HTTPException(400, "Cơ hội thuộc chiến dịch khác (đổi bước chỉ làm trong 1 chiến dịch).")
        if ch.ket_qua != "mo":
            raise HTTPException(400, "Cơ hội đã kết thúc.")
        CH.sua(s, nd, ch, {"buoc_id": gt.get("buoc_id")})
    elif viec == "sao_chep":
        cd = s.get(ChienDich, ch.chien_dich_id)
        moi = {"chien_dich_id": gt.get("chien_dich_id"), "khach_id": ch.khach_id, "nguon": "chien_dich",
               "chi_tiet_nguon": f"Sao chép từ {cd.ma} — {cd.ten}", "doanh_thu": ch.doanh_thu, "noi_dung": ch.noi_dung or ""}
        if gt.get("buoc_id"):
            moi["buoc_id"] = gt.get("buoc_id")
        if gt.get("phu_trach_id"):
            moi["phu_trach_id"] = gt.get("phu_trach_id")
        CH.tao(s, nd, moi)
    elif viec == "xoa":
        CH.xoa(s, nd, ch)
    elif viec == "cong_viec":
        nguoi = gt.get("nguoi_lam_id") or ch.phu_trach_id or nd.nguoi.id
        k = s.get(KhachHang, ch.khach_id)
        CV.tao(s, nd, {"ten": f"{str(gt['ten']).strip()} — {k.ten}"[:255], "nguoi_lam_id": nguoi, "ket_thuc": gt.get("ket_thuc") or None,
                       "noi_dung": f"Cơ hội: {ch.ten}", "khach": [ch.khach_id]})
        CH.he_thong(s, ch, nd, f"Thêm công việc: {gt['ten']}")


# ---------------------------------------------------------------- sao chép chiến dịch
def sao_chep(s: Session, nd: NguoiDangDung, goc: ChienDich, d: dict) -> tuple[ChienDich, int]:
    nd.can("chien_dich", Q.TH, "Nhóm quyền của bạn không được thêm chiến dịch.")
    moi = {f: getattr(goc, f) for f in ("mo_ta", "cho_giay", "cho_trung", "tham_gia_kieu", "xem_toan_bo", "an_thong_tin",
                                        "thanh_cong_cd_id", "that_bai_cd_id", "cach_chia", "uu_tien_npt", "dat_npt_khach")}
    moi.update({"ten": str(d.get("ten") or "").strip() or f"{goc.ten} (bản sao)", "tham_gia_phong": list(goc.tham_gia_phong or []),
                "ly_do_ids": list(goc.ly_do_ids or []), "quan_ly_id": nd.nguoi.id,
                "buoc": [{"ten": b["ten"], "mo_ta": b.get("mo_ta", ""), "xac_suat": b.get("xac_suat")} for b in goc.buoc],
                "nguoi": [{"nguoi_dung_id": x.nguoi_dung_id, "nhan_tu_dong": x.nhan_tu_dong, "phan_tram": x.phan_tram} for x in CD.bang_nguoi(s, goc.id)]})
    if goc.tu_them:  # 07/12/2026 Lượt 3F: chép điều kiện tự thêm khách nhưng để TẮT (tránh bản sao tự kéo khách khi chưa ai bật)
        moi["tu_them"] = {k: v for k, v in goc.tu_them.items() if k != "lan_cuoi"} | {"bat": False}
    if d.get("ma"):
        moi["ma"] = d["ma"]
    cd = CD.tao(s, nd, moi)
    so = 0
    if d.get("lay_co_hoi"):
        doi_buoc = {b["id"]: cd.buoc[i]["id"] for i, b in enumerate(goc.buoc)}
        tg = set(CD.nguoi_tham_gia(s, cd))
        dk = CH.dieu_kien_loc(s, nd, {"chien_dich_id": goc.id, "ket_qua": "mo"})
        for ch in s.scalars(select(CoHoi).where(*dk).order_by(CoHoi.tao_luc, CoHoi.id)):
            k = s.get(KhachHang, ch.khach_id)
            if not k or k.xoa_luc is not None or k.trang_thai != K.CHINH:
                continue
            m = CoHoi(cong_ty_id=cd.cong_ty_id, chien_dich_id=cd.id, khach_id=ch.khach_id, ten=ch.ten, noi_dung=ch.noi_dung, lien_he_id=ch.lien_he_id,
                      email=ch.email, sdt=ch.sdt, buoc_id=doi_buoc.get(ch.buoc_id, cd.buoc[0]["id"]), xac_suat=ch.xac_suat, doanh_thu=ch.doanh_thu,
                      phu_trach_id=ch.phu_trach_id if ch.phu_trach_id in tg else None, nguon="chien_dich",
                      chi_tiet_nguon=f"Sao chép từ {goc.ma} — {goc.ten}"[:255], tao_boi_id=nd.nguoi.id)
            m.giao_luc = bay_gio() if m.phu_trach_id else None
            s.add(m)
            s.flush()
            CH.he_thong(s, m, nd, f"Sao chép từ cơ hội ở {goc.ma}")
            so += 1
    K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "sao_chep", sau={"tu": goc.ma, "so_co_hoi": so})
    return cd, so


# ---------------------------------------------------------------- tab Khách hàng của chiến dịch
def ds_khach(s: Session, nd: NguoiDangDung, cd: ChienDich, L: dict) -> dict:
    """Khách có cơ hội (mình được xem) trong chiến dịch: số cơ hội, cơ hội mới nhất (bước / kết quả, người phụ trách), tổng tiền thành công."""
    dk = CH.dieu_kien_loc(s, nd, dict(L, chien_dich_id=cd.id))
    so_dong = max(1, min(200, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    nhom = (select(CoHoi.khach_id, func.count().label("so"), func.max(CoHoi.id).label("moi_nhat"),
                   func.sum(case((CoHoi.ket_qua == "thanh_cong", func.coalesce(CoHoi.so_tien, 0)), else_=0)).label("tien"))
            .where(*dk).group_by(CoHoi.khach_id))
    tong = s.scalar(select(func.count()).select_from(nhom.subquery()))
    dong = s.execute(nhom.order_by(func.max(CoHoi.id).desc()).offset((trang - 1) * so_dong).limit(so_dong)).all()
    kh = {k.id: k for k in s.scalars(select(KhachHang).where(KhachHang.id.in_([r.khach_id for r in dong] or [0])))}
    moi = {c.id: c for c in s.scalars(select(CoHoi).where(CoHoi.id.in_([r.moi_nhat for r in dong] or [0])))}
    ra = []
    for r in dong:
        k, c = kh.get(r.khach_id), moi.get(r.moi_nhat)
        if not k or not c:
            continue
        an = CH._an(nd, c, cd)
        ra.append({"khach": {"id": k.id, "ma_kh": k.ma_kh, "ten": k.ten, "sdt": CH.che(k.sdt) if an else k.sdt, "giai_doan_id": k.giai_doan_id,
                             "phu_trach_id": k.phu_trach_id},
                   "so_co_hoi": r.so, "tien": int(r.tien or 0),
                   "moi_nhat": {"id": c.id, "ten": c.ten, "ket_qua": c.ket_qua, "buoc_id": c.buoc_id, "phu_trach_id": c.phu_trach_id, "sua_luc": CV._iso(c.sua_luc or c.tao_luc)}})
    return {"khach": ra, "tong": tong, "trang": trang, "so_dong": so_dong}


# ---------------------------------------------------------------- thành công / thất bại -> tạo cơ hội ở chiến dịch đích
def chuyen_sau_ket_qua(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi, k: KhachHang):
    """Chiến dịch có cài "Thành công / Thất bại → tạo cơ hội ở chiến dịch X": tạo cơ hội mới cho khách ở X (hệ thống tạo, tự chia theo X).
    Bị chặn (trùng, X đã xoá, khách Hộp chờ…) thì bỏ qua và ghi lý do vào trao đổi của cơ hội gốc — không làm hỏng việc ghi kết quả."""
    dich_id = cd.thanh_cong_cd_id if ch.ket_qua == "thanh_cong" else cd.that_bai_cd_id if ch.ket_qua == "that_bai" else None
    if not dich_id or dich_id == cd.id:
        return None
    dich = s.get(ChienDich, dich_id)
    ten_kq = "thành công" if ch.ket_qua == "thanh_cong" else "thất bại"
    if not dich or dich.cong_ty_id != cd.cong_ty_id or dich.xoa_luc is not None:
        CH.he_thong(s, ch, nd, f"Không tạo cơ hội ở chiến dịch đích (khi {ten_kq}): chiến dịch đích không còn.")
        return None
    try:
        with s.begin_nested():
            m = CH.tao_mot(s, None, dich, k, {"nguon": "chien_dich", "chi_tiet_nguon": f"{cd.ma} — {ten_kq}", "doanh_thu": ch.doanh_thu}, tu_dong=True)
            m.doanh_thu = ch.doanh_thu
            chia.chia_mot(s, None, dich, m)
    except HTTPException as e:
        CH.he_thong(s, ch, nd, f"Không tạo cơ hội ở {dich.ma} (khi {ten_kq}): {e.detail}")
        return None
    CH.he_thong(s, ch, nd, f"Đã tạo cơ hội ở {dich.ma} — {dich.ten} (khi {ten_kq})")
    return m
