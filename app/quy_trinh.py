"""Quy trình mẫu — 06/12/2026 Lượt 2F (KE_HOACH_DAY_DU 4.1: nhóm quy trình · các bước, mỗi bước có người làm mặc định theo
phòng ban / người + hạn; áp mẫu -> tạo việc cha + việc con).

Quản lý mẫu: quyền "Cài đặt CRM" ô Sửa (như Loại công việc). Xem + áp mẫu: ai thêm được công việc.
Áp mẫu: việc cha (người điều phối, mặc định người áp) chạy từ lúc bắt đầu tới hết bước cuối; mỗi bước 1 việc con bắt đầu khi
bước trước hết hạn. Người làm từng bước: người chọn lúc áp; không chọn thì gợi ý = người cố định của bước -> trưởng phòng
của phòng ban -> người đầu tiên đang làm ở phòng đó -> người áp. Người làm các bước được thêm làm "người liên quan" của việc cha
để thấy cả quy trình (khách hàng gắn vào việc cha).
"""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import BoPhan, LoaiCongViec, QuyTrinhMau, ThanhVien, bay_gio

DON_VI = {"gio": 1, "ngay": 24}
TOI_DA_BUOC = 30
TOI_DA_GIO = 24 * 366  # cả quy trình tối đa ~1 năm


def _so_nguyen(v, ten: str) -> int | None:
    if v in (None, "", 0, "0"):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")


def _nguoi_dang_lam(s: Session, ct: int, nid: int | None) -> bool:
    return bool(nid) and bool(s.scalar(select(ThanhVien.id).where(ThanhVien.nguoi_dung_id == nid, ThanhVien.cong_ty_id == ct,
                                                                    ThanhVien.dang_dung.is_(True))))


def _loai_dung_duoc(s: Session, ct: int, lid: int | None) -> int | None:
    """Loại còn dùng được thì giữ; loại đã ẩn / không thuộc công ty thì bỏ (áp mẫu không hỏng vì loại bị ẩn sau này)."""
    if not lid:
        return None
    l = s.get(LoaiCongViec, lid)
    return l.id if l and l.cong_ty_id == ct and not l.an else None


def _chuan_buoc(s: Session, ct: int, ds) -> list[dict]:
    if not isinstance(ds, list) or not ds:
        raise HTTPException(400, "Quy trình phải có ít nhất 1 bước.")
    if len(ds) > TOI_DA_BUOC:
        raise HTTPException(400, f"Tối đa {TOI_DA_BUOC} bước.")
    ra, tong = [], 0
    for i, b in enumerate(ds, 1):
        if not isinstance(b, dict):
            raise HTTPException(400, f"Bước {i} không hợp lệ.")
        ten = str(b.get("ten") or "").strip()
        if not ten or len(ten) > 200:
            raise HTTPException(400, f"Bước {i}: tên bước 1–200 ký tự.")
        bp = _so_nguyen(b.get("bo_phan_id"), f"Bước {i}: phòng ban")
        if bp is not None:
            o = s.get(BoPhan, bp)
            if not o or o.cong_ty_id != ct:
                raise HTTPException(400, f"Bước {i}: phòng ban không hợp lệ.")
        nguoi = _so_nguyen(b.get("nguoi_id"), f"Bước {i}: người làm")
        if nguoi is not None and not _nguoi_dang_lam(s, ct, nguoi):
            raise HTTPException(400, f"Bước {i}: người làm không thuộc công ty hoặc đã nghỉ.")
        lid = _so_nguyen(b.get("loai_id"), f"Bước {i}: loại công việc")
        if lid is not None and _loai_dung_duoc(s, ct, lid) is None:
            raise HTTPException(400, f"Bước {i}: loại công việc không hợp lệ.")
        dv = b.get("han_dv") or "gio"
        if dv not in DON_VI:
            raise HTTPException(400, f"Bước {i}: đơn vị hạn phải là giờ hoặc ngày.")
        try:
            han = int(b.get("han_so") or 0)
        except (TypeError, ValueError):
            raise HTTPException(400, f"Bước {i}: hạn phải là số.")
        if han < 1 or han > 999:
            raise HTTPException(400, f"Bước {i}: hạn từ 1 tới 999 {'giờ' if dv == 'gio' else 'ngày'}.")
        tong += han * DON_VI[dv]
        ra.append({"ten": ten, "bo_phan_id": bp, "nguoi_id": nguoi, "loai_id": lid, "han_so": han, "han_dv": dv,
                   "noi_dung": str(b.get("noi_dung") or "").strip()[:5000]})
    if tong > TOI_DA_GIO:
        raise HTTPException(400, "Tổng thời gian các bước tối đa 1 năm.")
    return ra


# ---------------------------------------------------------------- quản lý mẫu
def lay(s: Session, nd: NguoiDangDung, qid: int) -> QuyTrinhMau:
    nd.can("cong_viec", Q.T, "Nhóm quyền của bạn chưa được vào Công việc.")
    qt = s.get(QuyTrinhMau, qid)
    if not qt or qt.cong_ty_id != nd.cong_ty_id or qt.xoa_luc is not None:
        raise HTTPException(404, "Không tìm thấy quy trình mẫu.")
    return qt


def _tom_tat(qt: QuyTrinhMau) -> dict:
    return {"nhom": qt.nhom, "ten": qt.ten, "mo_ta": qt.mo_ta, "loai_id": qt.loai_id, "an": bool(qt.an), "so_buoc": len(qt.buoc or []),
            "buoc": [b["ten"] for b in qt.buoc or []]}


def luu(s: Session, nd: NguoiDangDung, d: dict, qt: QuyTrinhMau | None = None) -> QuyTrinhMau:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (quy trình mẫu).")
    ct = nd.cong_ty_id
    ten = str(d.get("ten") or "").strip()
    if not ten or len(ten) > 255:
        raise HTTPException(400, "Tên quy trình 1–255 ký tự.")
    trung = s.scalar(select(QuyTrinhMau.id).where(QuyTrinhMau.cong_ty_id == ct, QuyTrinhMau.xoa_luc.is_(None),
                                                  func.lower(QuyTrinhMau.ten) == ten.lower(), QuyTrinhMau.id != (qt.id if qt else 0)))
    if trung:
        raise HTTPException(400, f"Đã có quy trình mẫu tên \"{ten}\".")
    nhom = str(d.get("nhom") or "").strip()
    if len(nhom) > 120:
        raise HTTPException(400, "Tên nhóm quy trình tối đa 120 ký tự.")
    lid = _so_nguyen(d.get("loai_id"), "Loại công việc")
    if lid is not None and _loai_dung_duoc(s, ct, lid) is None and not (qt and qt.loai_id == lid):
        raise HTTPException(400, "Loại công việc không hợp lệ.")
    buoc = _chuan_buoc(s, ct, d.get("buoc"))
    truoc = _tom_tat(qt) if qt else None
    if qt is None:
        qt = QuyTrinhMau(cong_ty_id=ct, tao_boi_id=nd.nguoi.id)
        s.add(qt)
    qt.ten, qt.nhom, qt.loai_id, qt.buoc = ten, nhom, lid, buoc
    qt.mo_ta = str(d.get("mo_ta") or "").strip()[:5000]
    qt.an = bool(d.get("an"))
    qt.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(qt)
    if truoc is None:
        K.ghi_nhat_ky(s, nd, "quy_trinh_mau", qt.id, "tao", sau=sau)
    else:
        doi = {k: sau[k] for k in sau if sau[k] != truoc[k]}
        if doi:
            K.ghi_nhat_ky(s, nd, "quy_trinh_mau", qt.id, "sua", truoc={k: truoc[k] for k in doi}, sau=doi)
    return qt


def xoa(s: Session, nd: NguoiDangDung, qt: QuyTrinhMau):
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (quy trình mẫu).")
    qt.xoa_luc = bay_gio()
    K.ghi_nhat_ky(s, nd, "quy_trinh_mau", qt.id, "xoa", truoc=_tom_tat(qt))


def goi_y_nguoi(s: Session, ct: int, b: dict, mac_dinh: int) -> int:
    if _nguoi_dang_lam(s, ct, b.get("nguoi_id")):
        return b["nguoi_id"]
    if b.get("bo_phan_id"):
        bp = s.get(BoPhan, b["bo_phan_id"])
        if bp and _nguoi_dang_lam(s, ct, bp.truong_phong_id):
            return bp.truong_phong_id
        nid = s.scalar(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == ct, ThanhVien.bo_phan_id == b["bo_phan_id"],
                                                              ThanhVien.dang_dung.is_(True)).order_by(ThanhVien.id))
        if nid:
            return nid
    return mac_dinh


def tong_gio(qt: QuyTrinhMau) -> int:
    return sum(b["han_so"] * DON_VI[b["han_dv"]] for b in qt.buoc or [])


def qt_dict(s: Session, nd: NguoiDangDung, qt: QuyTrinhMau, goi_y: bool = False) -> dict:
    d = {"id": qt.id, "nhom": qt.nhom, "ten": qt.ten, "mo_ta": qt.mo_ta, "loai_id": qt.loai_id, "an": bool(qt.an),
         "buoc": [dict(b) for b in qt.buoc or []], "tong_gio": tong_gio(qt), "sua_luc": CV._iso(qt.sua_luc)}
    if goi_y:
        for b in d["buoc"]:
            b["nguoi_goi_y"] = goi_y_nguoi(s, nd.cong_ty_id, b, nd.nguoi.id)
    return d


def danh_sach(s: Session, nd: NguoiDangDung, ca_an: bool = False) -> list[dict]:
    nd.can("cong_viec", Q.T, "Nhóm quyền của bạn chưa được vào Công việc.")
    dk = [QuyTrinhMau.cong_ty_id == nd.cong_ty_id, QuyTrinhMau.xoa_luc.is_(None)]
    if not (ca_an and nd.co("cai_dat_crm", Q.S)):
        dk.append(QuyTrinhMau.an.is_not(True))
    return [qt_dict(s, nd, x) for x in s.scalars(select(QuyTrinhMau).where(*dk).order_by(QuyTrinhMau.nhom, QuyTrinhMau.ten))]


# ---------------------------------------------------------------- áp mẫu
def ap(s: Session, nd: NguoiDangDung, qt: QuyTrinhMau, d: dict):
    nd.can("cong_viec", Q.TH, "Nhóm quyền của bạn không được thêm công việc.")
    if qt.an:
        raise HTTPException(400, "Quy trình mẫu này đang ẩn.")
    ct = nd.cong_ty_id
    buoc = qt.buoc or []
    if not buoc:
        raise HTTPException(400, "Quy trình mẫu chưa có bước nào.")
    bd = CV.doc_gio(d.get("bat_dau"), "thời gian bắt đầu", False) or bay_gio().replace(second=0, microsecond=0)
    chon = d.get("nguoi") or []
    if not isinstance(chon, list) or len(chon) > len(buoc):
        raise HTTPException(400, "Danh sách người làm không khớp số bước.")
    nguoi = []
    for i, b in enumerate(buoc):
        nid = _so_nguyen(chon[i] if i < len(chon) else None, f"Bước {i + 1}: người làm")
        nguoi.append(nid or goi_y_nguoi(s, ct, b, nd.nguoi.id))
    # Tính giờ từng bước: bước sau bắt đầu khi bước trước hết hạn.
    moc, gio = bd, []
    for b in buoc:
        kt = moc + timedelta(hours=b["han_so"] * DON_VI[b["han_dv"]])
        gio.append((moc, kt))
        moc = kt
    iso = lambda t: t.isoformat()  # noqa: E731
    ten = str(d.get("ten") or "").strip() or qt.ten
    dieu_phoi = _so_nguyen(d.get("nguoi_dieu_phoi_id"), "Người điều phối") or nd.nguoi.id
    noi_dung = "\n\n".join(x for x in (str(d.get("noi_dung") or "").strip(), qt.mo_ta) if x)
    cha = CV.tao(s, nd, {"ten": ten, "noi_dung": noi_dung, "bat_dau": iso(bd), "ket_thuc": iso(moc),
                         "loai_id": _loai_dung_duoc(s, ct, qt.loai_id), "nguoi_lam_id": dieu_phoi, "muc_do": d.get("muc_do") or "trung_binh",
                         "khach": d.get("khach") or [], "du_an_id": d.get("du_an_id"), "quan_trong": bool(d.get("quan_trong")),
                         "lien_quan": sorted({n for n in nguoi if n != dieu_phoi})})
    cha.quy_trinh_id = qt.id
    con = []
    for i, b in enumerate(buoc):
        v = CV.tao(s, nd, {"ten": f"{i + 1}. {b['ten']}"[:255], "noi_dung": b.get("noi_dung") or "", "bat_dau": iso(gio[i][0]),
                           "ket_thuc": iso(gio[i][1]), "loai_id": _loai_dung_duoc(s, ct, b.get("loai_id")), "nguoi_lam_id": nguoi[i],
                           "cha_id": cha.id, "du_an_id": cha.du_an_id})
        con.append(v.id)
    s.flush()
    K.ghi_nhat_ky(s, nd, "quy_trinh_mau", qt.id, "ap", sau={"cong_viec_id": cha.id, "ma": cha.ma, "so_buoc": len(con)})
    return cha, con


def ten_quy_trinh(s: Session, qid: int | None) -> dict | None:
    if not qid:
        return None
    qt = s.get(QuyTrinhMau, qid)
    return {"id": qt.id, "ten": qt.ten} if qt else None
