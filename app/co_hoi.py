"""Cơ hội — 07/12/2026 Lượt 3B (KE_HOACH_DAY_DU 5.3–5.4, khảo sát quản trị lượt 3 mục 6.3–6.4).

Cơ hội = 1 khách trong 1 chiến dịch: bước (theo các bước của chiến dịch), người phụ trách, xác suất, doanh thu dự kiến, nguồn.
Kết quả: "mo" (đang thực hiện) / "thanh_cong" (số tiền) / "that_bai" (lý do bắt buộc) — trạng thái THẬT, không phải 1 bước.

Quyền "Cơ hội" (T / Th / S / X / A):
- Xem: Xem tất cả -> mọi cơ hội. Không: cơ hội mình phụ trách + mọi cơ hội ở chiến dịch mình quản lý / tạo (hoặc có Xem tất cả
  chiến dịch) + ở chiến dịch mình tham gia: cơ hội "Chưa có" người phụ trách (để tự lấy), và tất cả nếu chiến dịch bật "xem toàn bộ".
- Thêm: ô Thêm + mình tham gia / quản lý chiến dịch + khách mình xem được. Người không quản lý chỉ giao cho chính mình hoặc để trống.
- Sửa (đổi bước, kết quả, thông tin): ô Sửa + (Xem tất cả / mình phụ trách / quản lý chiến dịch).
- Xoá: ô Xoá + (Xem tất cả / quản lý chiến dịch / người tạo cơ hội).
- "Ẩn thông tin" của chiến dịch: người không phụ trách / không quản lý thấy SĐT, email bị che.
"""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import and_, false, func, or_, select
from sqlalchemy.orm import Session

from . import chien_dich as CD
from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import (ChienDich, TepCoHoi, ChienDichNguoi, CoHoi, KhachHang, LyDoThatBai, NguoiDung, NguoiLienHe, NhatKy, ThanhVien,
                     TraoDoiCoHoi, bay_gio)

NGUON = {"du_lieu_khach": "Dữ liệu khách hàng", "du_lieu_cong_ty": "Dữ liệu công ty", "tu_dong": "Tự động", "chien_dich": "Chuyển từ chiến dịch khác"}
KET_QUA = {"mo": "Đang thực hiện", "thanh_cong": "Thành công", "that_bai": "Thất bại"}
TIEN_TOI_DA = 10 ** 13  # 10 nghìn tỷ đồng


# ---------------------------------------------------------------- phạm vi chiến dịch của 1 người
class PhamVi:
    """Chiến dịch người này quản lý / tham gia (tính 1 lần cho mỗi yêu cầu)."""

    def __init__(self, s: Session, nd: NguoiDangDung):
        self.tat_ca = nd.co("chien_dich", Q.A)
        toi = nd.nguoi.id
        self.quan_ly: set[int] = set()
        self.tham_gia: set[int] = set()
        self.xem_toan_bo: set[int] = set()
        trong_bang = set(s.scalars(select(ChienDichNguoi.chien_dich_id).where(ChienDichNguoi.nguoi_dung_id == toi)))
        phong = nd.thanh_vien.bo_phan_id if nd.thanh_vien else None
        for cd in s.scalars(select(ChienDich).where(ChienDich.cong_ty_id == nd.cong_ty_id)):
            if self.tat_ca or toi in (cd.quan_ly_id, cd.tao_boi_id):
                self.quan_ly.add(cd.id)
            tg = (cd.tham_gia_kieu == "tat_ca" or (cd.tham_gia_kieu == "nhan_vien" and cd.id in trong_bang)
                  or (cd.tham_gia_kieu == "phong_ban" and phong is not None and phong in CD.phong_tham_gia(s, cd)))
            if tg or cd.id in self.quan_ly:
                self.tham_gia.add(cd.id)
                if cd.xem_toan_bo:
                    self.xem_toan_bo.add(cd.id)


def dieu_kien_xem(s: Session, nd: NguoiDangDung, pv: PhamVi | None = None) -> list:
    nd.can("co_hoi", Q.T, "Nhóm quyền của bạn chưa được vào Cơ hội.")
    co_ban = [CoHoi.cong_ty_id == nd.cong_ty_id, CoHoi.xoa_luc.is_(None)]
    if nd.co("co_hoi", Q.A):
        return co_ban
    pv = pv or PhamVi(s, nd)
    hoac = [CoHoi.phu_trach_id == nd.nguoi.id]
    if pv.quan_ly:
        hoac.append(CoHoi.chien_dich_id.in_(pv.quan_ly))
    if pv.xem_toan_bo:
        hoac.append(CoHoi.chien_dich_id.in_(pv.xem_toan_bo))
    if pv.tham_gia:
        hoac.append(and_(CoHoi.phu_trach_id.is_(None), CoHoi.ket_qua == "mo", CoHoi.chien_dich_id.in_(pv.tham_gia)))
    return co_ban + [or_(*hoac)]


def lay(s: Session, nd: NguoiDangDung, ch_id: int) -> CoHoi:
    ch = s.scalar(select(CoHoi).where(CoHoi.id == ch_id, *dieu_kien_xem(s, nd)))
    if not ch:
        raise HTTPException(404, "Không tìm thấy cơ hội (hoặc bạn không có quyền xem).")
    return ch


def quan_ly_cd(nd: NguoiDangDung, cd: ChienDich) -> bool:
    return CD.la_quan_ly(nd, cd)


def sua_duoc(nd: NguoiDangDung, ch: CoHoi, cd: ChienDich) -> bool:
    if not nd.co("co_hoi", Q.S):
        return False
    return nd.co("co_hoi", Q.A) or ch.phu_trach_id == nd.nguoi.id or quan_ly_cd(nd, cd)


def xoa_duoc(nd: NguoiDangDung, ch: CoHoi, cd: ChienDich) -> bool:
    if not nd.co("co_hoi", Q.X):
        return False
    return nd.co("co_hoi", Q.A) or quan_ly_cd(nd, cd) or ch.tao_boi_id == nd.nguoi.id


def _an(nd: NguoiDangDung, ch: CoHoi, cd: ChienDich) -> bool:
    """Ẩn SĐT / email với người không phụ trách, không quản lý."""
    return bool(cd.an_thong_tin) and ch.phu_trach_id != nd.nguoi.id and not quan_ly_cd(nd, cd) and not nd.co("co_hoi", Q.A)


def che(v: str) -> str:
    v = v or ""
    if not v:
        return ""
    if "@" in v:
        a, b = v.split("@", 1)
        return a[:2] + "***@" + b
    return v[:3] + "****" + v[-3:] if len(v) > 6 else "****"


# ---------------------------------------------------------------- kiểm dữ liệu
def _buoc(cd: ChienDich, bid) -> dict:
    try:
        bid = int(bid)
    except (TypeError, ValueError):
        raise HTTPException(400, "Bước không hợp lệ.")
    for b in cd.buoc or []:
        if b["id"] == bid:
            return b
    raise HTTPException(400, "Bước không thuộc chiến dịch này.")


def _tien(v, ten: str) -> int:
    if v in (None, ""):
        return 0
    try:
        n = int(round(float(str(v).replace(".", "").replace(",", "")))) if isinstance(v, str) else int(round(float(v)))
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} phải là số.")
    if not 0 <= n <= TIEN_TOI_DA:
        raise HTTPException(400, f"{ten} không hợp lệ.")
    return n


def kiem_trung(s: Session, cd: ChienDich, khach_id: int, tru_id: int | None = None):
    """Chiến dịch không cho trùng: khách đã có cơ hội đang mở -> 409 (báo ai đang phụ trách)."""
    if cd.cho_trung:
        return
    cu = s.scalar(select(CoHoi).where(CoHoi.chien_dich_id == cd.id, CoHoi.khach_id == khach_id, CoHoi.ket_qua == "mo",
                                      CoHoi.xoa_luc.is_(None), CoHoi.id != (tru_id or 0)))
    if cu:
        ai = s.get(NguoiDung, cu.phu_trach_id).ho_ten if cu.phu_trach_id else "chưa có người phụ trách"
        raise HTTPException(409, f"Khách này đã có cơ hội đang mở trong chiến dịch {cd.ma} ({ai}) — chiến dịch không cho trùng cơ hội.")


def _kiem_phu_trach(s: Session, nd: NguoiDangDung, cd: ChienDich, v, cu: int | None) -> int | None:
    if v in (None, "", 0, "0"):
        return None
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, "Người phụ trách không hợp lệ.")
    if v == cu:
        return v
    if not quan_ly_cd(nd, cd) and v != nd.nguoi.id:
        raise HTTPException(403, "Chỉ người quản lý chiến dịch được giao cơ hội cho người khác.")
    CV._dang_lam(s, nd.cong_ty_id, v)
    if not CD.la_tham_gia(s, cd, v):
        raise HTTPException(400, "Người phụ trách phải là người tham gia chiến dịch.")
    return v


def _chuan(s: Session, nd: NguoiDangDung, cd: ChienDich, d: dict, cu: CoHoi | None) -> dict:
    ra = {}
    if "ten" in d:
        ten = str(d.get("ten") or "").strip()
        if len(ten) > 255:
            raise HTTPException(400, "Tên cơ hội tối đa 255 ký tự.")
        if ten or cu is None:
            ra["ten"] = ten
        elif cu is not None:
            raise HTTPException(400, "Tên cơ hội không được để trống.")
    if "noi_dung" in d:
        ra["noi_dung"] = str(d.get("noi_dung") or "").strip()[:20000]
    if "email" in d:
        ra["email"] = str(d.get("email") or "").strip()[:200]
    if "sdt" in d:
        v = str(d.get("sdt") or "").strip()
        if v:
            from .sdt import chuan_hoa
            try:
                c = chuan_hoa(v)
            except ValueError:
                c = None
            if not c:
                raise HTTPException(400, "Số điện thoại không hợp lệ.")
            v = c
        ra["sdt"] = v
    if "buoc_id" in d:
        b = _buoc(cd, d["buoc_id"])
        ra["buoc_id"] = b["id"]
        if "xac_suat" not in d and b.get("xac_suat") is not None and (cu is None or cu.buoc_id != b["id"]):
            ra["xac_suat"] = b["xac_suat"]
    if "xac_suat" in d:
        v = d.get("xac_suat")
        ra["xac_suat"] = None if v in (None, "") else CD._so(v, "Xác suất", 0, 100)
    if "doanh_thu" in d:
        ra["doanh_thu"] = _tien(d.get("doanh_thu"), "Doanh thu dự kiến")
    if "nguon" in d:
        if d["nguon"] not in NGUON:
            raise HTTPException(400, "Nguồn cơ hội không hợp lệ.")
        ra["nguon"] = d["nguon"]
    if "chi_tiet_nguon" in d:
        ra["chi_tiet_nguon"] = str(d.get("chi_tiet_nguon") or "").strip()[:255]
    if "phu_trach_id" in d:
        ra["phu_trach_id"] = _kiem_phu_trach(s, nd, cd, d.get("phu_trach_id"), cu.phu_trach_id if cu else None)
    return ra


def _lien_he(s: Session, khach_id: int, v) -> int | None:
    if v in (None, "", 0):
        return None
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise HTTPException(400, "Người liên hệ không hợp lệ.")
    lh = s.get(NguoiLienHe, v)
    if not lh or lh.khach_id != khach_id:
        raise HTTPException(400, "Người liên hệ không thuộc khách này.")
    return v


def _tom_tat(ch: CoHoi) -> dict:
    return {"ten": ch.ten, "buoc_id": ch.buoc_id, "ket_qua": ch.ket_qua, "phu_trach_id": ch.phu_trach_id, "xac_suat": ch.xac_suat,
            "doanh_thu": ch.doanh_thu, "nguon": ch.nguon, "chi_tiet_nguon": ch.chi_tiet_nguon, "sdt": ch.sdt, "email": ch.email,
            "lien_he_id": ch.lien_he_id, "noi_dung": ch.noi_dung, "so_tien": ch.so_tien, "ly_do_id": ch.ly_do_id, "ly_do_ghi": ch.ly_do_ghi,
            "chien_dich_id": ch.chien_dich_id}


def he_thong(s: Session, ch: CoHoi, nd: NguoiDangDung | None, noi_dung: str):
    s.add(TraoDoiCoHoi(cong_ty_id=ch.cong_ty_id, co_hoi_id=ch.id, nguoi_dung_id=nd.nguoi.id if nd else None, loai="he_thong", noi_dung=noi_dung))


# ---------------------------------------------------------------- tạo
def tao_mot(s: Session, nd: NguoiDangDung | None, cd: ChienDich, k: KhachHang, d: dict, tu_dong: bool = False) -> CoHoi:
    """Tạo 1 cơ hội (đã kiểm quyền ở ngoài). tu_dong=True: hệ thống tạo (chuyển chiến dịch / tự thêm), bỏ qua kiểm người phụ trách."""
    if cd.xoa_luc is not None:
        raise HTTPException(400, "Chiến dịch đã xoá — khôi phục rồi mới thêm cơ hội.")
    if k.trang_thai != K.CHINH:
        raise HTTPException(400, "Khách trong Hộp chờ (chưa có SĐT) chưa thêm vào chiến dịch được.")
    kiem_trung(s, cd, k.id)
    o = _chuan(s, nd, cd, {f: v for f, v in d.items() if not (tu_dong and f == "phu_trach_id")}, None) if nd else {}
    if tu_dong and d.get("phu_trach_id"):
        o["phu_trach_id"] = d["phu_trach_id"]
    if "buoc_id" not in o:
        b = cd.buoc[0]
        o["buoc_id"] = b["id"]
        o.setdefault("xac_suat", b.get("xac_suat"))
    if not o.get("ten"):
        o["ten"] = f"{k.ten} - {k.sdt}" if k.sdt else k.ten
    o.setdefault("sdt", k.sdt or "")
    o.setdefault("email", k.email or "")
    if tu_dong:
        o["nguon"] = d.get("nguon") or "tu_dong"
        o["chi_tiet_nguon"] = str(d.get("chi_tiet_nguon") or "")[:255]
    ch = CoHoi(cong_ty_id=cd.cong_ty_id, chien_dich_id=cd.id, khach_id=k.id, tao_boi_id=nd.nguoi.id if nd else None,
               lien_he_id=_lien_he(s, k.id, d.get("lien_he_id")), **o)
    if ch.phu_trach_id:
        ch.giao_luc = bay_gio()
    s.add(ch)
    s.flush()
    he_thong(s, ch, nd, "Tạo cơ hội")
    K._he_thong(s, k, nd, f"Thêm vào chiến dịch {cd.ma} — {cd.ten} (cơ hội \"{ch.ten}\")")
    K.ghi_nhat_ky(s, nd, "co_hoi", ch.id, "tao", sau=_tom_tat(ch), cong_ty_id=cd.cong_ty_id)
    return ch


def tao(s: Session, nd: NguoiDangDung, d: dict) -> CoHoi:
    nd.can("co_hoi", Q.TH, "Nhóm quyền của bạn không được thêm cơ hội.")
    try:
        cd_id, k_id = int(d.get("chien_dich_id")), int(d.get("khach_id"))
    except (TypeError, ValueError):
        raise HTTPException(400, "Chưa chọn chiến dịch / khách hàng.")
    cd = s.scalar(select(ChienDich).where(ChienDich.id == cd_id, ChienDich.cong_ty_id == nd.cong_ty_id, ChienDich.xoa_luc.is_(None)))
    if not cd or not (quan_ly_cd(nd, cd) or CD.la_tham_gia(s, cd, nd.nguoi.id)):
        raise HTTPException(400, "Chiến dịch không tồn tại hoặc bạn không tham gia chiến dịch này.")
    k = K.lay_khach(s, nd, k_id)
    ch = tao_mot(s, nd, cd, k, d)
    from . import chia
    if ch.phu_trach_id is None:
        chia.chia_mot(s, nd, cd, ch)
    else:
        chia.dat_npt_khach(s, nd, cd, ch)  # 07/12/2026 Lượt 3C
    return ch


HANG_LOAT_TOI_DA = 1000


def hang_loat(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    """07/12/2026 Lượt 3D: thêm cơ hội cho nhiều khách (từ danh sách khách). Từng khách qua đúng kiểm tra như thêm tay
    (quyền xem khách, Hộp chờ, chặn trùng); khách nào lỗi ghi lại khách đó, khách khác vẫn thêm.
    phu_trach_id trống = để chiến dịch tự chia (hoặc vào "Chưa có")."""
    nd.can("co_hoi", Q.TH, "Nhóm quyền của bạn không được thêm cơ hội.")
    try:
        ids = list(dict.fromkeys(int(x) for x in (d.get("khach_ids") or [])))
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách khách không hợp lệ.")
    if not ids:
        raise HTTPException(400, "Chưa chọn khách.")
    if len(ids) > HANG_LOAT_TOI_DA:
        raise HTTPException(400, f"Tối đa {HANG_LOAT_TOI_DA} khách mỗi lần.")
    chung = {f: d.get(f) for f in ("chien_dich_id", "buoc_id", "phu_trach_id", "nguon", "chi_tiet_nguon", "xac_suat", "doanh_thu") if d.get(f) not in (None, "")}
    tao_ds, loi = [], []
    for kid in ids:
        try:
            with s.begin_nested():
                ch = tao(s, nd, dict(chung, khach_id=kid))
            tao_ds.append(ch)
        except HTTPException as e:
            if e.status_code == 400 and str(e.detail).startswith("Chiến dịch không tồn tại"):
                raise
            loi.append({"id": kid, "loi": e.detail if isinstance(e.detail, str) else str(e.detail)})
    giao: dict[int | None, int] = {}
    for ch in tao_ds:
        giao[ch.phu_trach_id] = giao.get(ch.phu_trach_id, 0) + 1
    return {"tao": len(tao_ds), "loi": loi, "giao": [{"nguoi_dung_id": k, "so": v} for k, v in giao.items()]}


# ---------------------------------------------------------------- sửa / kết quả / xoá
def sua(s: Session, nd: NguoiDangDung, ch: CoHoi, d: dict) -> CoHoi:
    cd = s.get(ChienDich, ch.chien_dich_id)
    if not sua_duoc(nd, ch, cd):
        raise HTTPException(403, "Bạn không có quyền sửa cơ hội này.")
    if cd.xoa_luc is not None:
        raise HTTPException(400, "Chiến dịch đã xoá — khôi phục rồi mới sửa cơ hội.")
    truoc = _tom_tat(ch)
    o = _chuan(s, nd, cd, d, ch)
    if "lien_he_id" in d:
        o["lien_he_id"] = _lien_he(s, ch.khach_id, d.get("lien_he_id"))
    if "buoc_id" in o and ch.ket_qua != "mo":
        raise HTTPException(400, "Cơ hội đã kết thúc — bấm Mở lại trước khi đổi bước.")
    for f, v in o.items():
        setattr(ch, f, v)
    if "phu_trach_id" in o and o["phu_trach_id"] != truoc["phu_trach_id"]:
        ch.giao_luc = bay_gio() if o["phu_trach_id"] else None
        ch.tu_lay = False
    ch.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(ch)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    if doi:
        K.ghi_nhat_ky(s, nd, "co_hoi", ch.id, "sua", truoc={f: truoc[f] for f in doi}, sau=doi)
        if "buoc_id" in doi:
            ten = {b["id"]: b["ten"] for b in cd.buoc}
            he_thong(s, ch, nd, f"Chuyển bước: {ten.get(truoc['buoc_id'], '?')} → {ten.get(ch.buoc_id, '?')}")
        if "phu_trach_id" in doi:
            he_thong(s, ch, nd, f"Đổi người phụ trách: {_ten(s, truoc['phu_trach_id'])} → {_ten(s, ch.phu_trach_id)}")
            if ch.phu_trach_id and cd.dat_npt_khach:
                from . import chia
                chia.dat_npt_khach(s, nd, cd, ch)
    return ch


def _ten(s: Session, nid: int | None) -> str:
    return (s.get(NguoiDung, nid).ho_ten if nid and s.get(NguoiDung, nid) else "Chưa có")


def ly_do_dung(s: Session, cd: ChienDich) -> list[LyDoThatBai]:
    q = select(LyDoThatBai).where(LyDoThatBai.cong_ty_id == cd.cong_ty_id, LyDoThatBai.an.is_(False))
    if cd.ly_do_ids:
        q = q.where(LyDoThatBai.id.in_(cd.ly_do_ids))
    return list(s.scalars(q.order_by(LyDoThatBai.thu_tu, LyDoThatBai.id)))


def ket_qua(s: Session, nd: NguoiDangDung, ch: CoHoi, d: dict) -> CoHoi:
    """Thành công (so_tien) / Thất bại (ly_do_id bắt buộc, ly_do_ghi) / Mở lại (buoc_id tuỳ chọn)."""
    cd = s.get(ChienDich, ch.chien_dich_id)
    if not sua_duoc(nd, ch, cd):
        raise HTTPException(403, "Bạn không có quyền đổi kết quả cơ hội này.")
    if cd.xoa_luc is not None:
        raise HTTPException(400, "Chiến dịch đã xoá — khôi phục rồi mới sửa cơ hội.")
    kq = d.get("ket_qua")
    if kq not in KET_QUA:
        raise HTTPException(400, "Kết quả không hợp lệ.")
    truoc = _tom_tat(ch)
    k = s.get(KhachHang, ch.khach_id)
    if kq == "thanh_cong":
        if ch.ket_qua == "thanh_cong":
            raise HTTPException(400, "Cơ hội đã thành công.")
        ch.so_tien = _tien(d.get("so_tien") if d.get("so_tien") not in (None, "") else ch.doanh_thu, "Số tiền")
        ch.ly_do_id, ch.ly_do_ghi = None, ""
        ch.xac_suat = 100
        ch.ket_thuc_luc = bay_gio()
        chu = f"Thành công · {ch.so_tien:,} đ".replace(",", ".")
    elif kq == "that_bai":
        if ch.ket_qua == "that_bai":
            raise HTTPException(400, "Cơ hội đã thất bại.")
        try:
            ld = int(d.get("ly_do_id"))
        except (TypeError, ValueError):
            raise HTTPException(400, "Chọn lý do thất bại.")
        if ld not in {x.id for x in ly_do_dung(s, cd)}:
            raise HTTPException(400, "Lý do thất bại không dùng được trong chiến dịch này.")
        ch.ly_do_id, ch.ly_do_ghi = ld, str(d.get("ly_do_ghi") or "").strip()[:2000]
        ch.so_tien = None
        ch.xac_suat = 0
        ch.ket_thuc_luc = bay_gio()
        chu = f"Thất bại · {s.get(LyDoThatBai, ld).ten}" + (f" — {ch.ly_do_ghi}" if ch.ly_do_ghi else "")
    else:
        if ch.ket_qua == "mo":
            raise HTTPException(400, "Cơ hội đang mở.")
        kiem_trung(s, cd, ch.khach_id, ch.id)
        b = _buoc(cd, d["buoc_id"]) if d.get("buoc_id") else next((x for x in cd.buoc if x["id"] == ch.buoc_id), cd.buoc[0])
        ch.buoc_id = b["id"]
        ch.xac_suat = b.get("xac_suat")
        ch.so_tien, ch.ly_do_id, ch.ly_do_ghi, ch.ket_thuc_luc = None, None, "", None
        chu = "Mở lại cơ hội"
    ch.ket_qua = kq
    ch.sua_luc = bay_gio()
    s.flush()
    sau = _tom_tat(ch)
    doi = {f: sau[f] for f in sau if sau[f] != truoc[f]}
    K.ghi_nhat_ky(s, nd, "co_hoi", ch.id, "ket_qua", truoc={f: truoc[f] for f in doi}, sau=doi)
    he_thong(s, ch, nd, chu)
    K._he_thong(s, k, nd, f"Cơ hội \"{ch.ten}\" ({cd.ma}): {chu}")
    if kq != "mo":
        k.lien_he_cuoi = bay_gio()  # chốt / đóng cơ hội = đã chăm sóc khách
        from . import chia
        chia.sau_ket_qua(s, nd, cd, ch, k)
    return ch


def xoa(s: Session, nd: NguoiDangDung, ch: CoHoi):
    cd = s.get(ChienDich, ch.chien_dich_id)
    if not xoa_duoc(nd, ch, cd):
        raise HTTPException(403, "Bạn không có quyền xoá cơ hội này.")
    ch.xoa_luc = bay_gio()
    K.ghi_nhat_ky(s, nd, "co_hoi", ch.id, "xoa", truoc=_tom_tat(ch))


# ---------------------------------------------------------------- trao đổi
def them_trao_doi(s: Session, nd: NguoiDangDung, ch: CoHoi, noi_dung: str) -> TraoDoiCoHoi:
    noi_dung = (noi_dung or "").strip()
    if not noi_dung:
        raise HTTPException(400, "Nội dung trống.")
    if len(noi_dung) > 20000:
        raise HTTPException(400, "Nội dung quá dài.")
    td = TraoDoiCoHoi(cong_ty_id=ch.cong_ty_id, co_hoi_id=ch.id, nguoi_dung_id=nd.nguoi.id, loai="ghi_chu", noi_dung=noi_dung)
    s.add(td)
    k = s.get(KhachHang, ch.khach_id)
    k.lien_he_cuoi = bay_gio()  # ghi trao đổi trong cơ hội = đã chăm sóc khách
    k.so_tuong_tac = (k.so_tuong_tac or 0) + 1
    s.flush()
    return td


def ds_trao_doi(s: Session, ch: CoHoi) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "loai": t.loai, "noi_dung": t.noi_dung, "nguoi": ten.get(t.nguoi_dung_id, "Hệ thống"), "nguoi_dung_id": t.nguoi_dung_id,
             "tao_luc": CV._iso(t.tao_luc)}
            for t in s.scalars(select(TraoDoiCoHoi).where(TraoDoiCoHoi.co_hoi_id == ch.id).order_by(TraoDoiCoHoi.tao_luc.desc(), TraoDoiCoHoi.id.desc()).limit(500))]


# ---------------------------------------------------------------- 08/12/2026 Lượt 3G: tệp đính kèm cơ hội
THU_MUC_TEP = "tep/co_hoi"


def ds_tep(s: Session, ch: CoHoi) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "ten": t.ten, "kich_thuoc": t.kich_thuoc, "nguoi": ten.get(t.nguoi_dung_id, ""), "nguoi_dung_id": t.nguoi_dung_id,
             "tao_luc": CV._iso(t.tao_luc)}
            for t in s.scalars(select(TepCoHoi).where(TepCoHoi.co_hoi_id == ch.id, TepCoHoi.xoa_luc.is_(None)).order_by(TepCoHoi.id))]


def them_tep(s: Session, nd: NguoiDangDung, ch: CoHoi, ten: str, noi_dung: bytes) -> TepCoHoi:
    from . import cong_viec_ct as CVT
    cd = s.get(ChienDich, ch.chien_dich_id)
    if not sua_duoc(nd, ch, cd) or cd.xoa_luc is not None:
        raise HTTPException(403, "Bạn không có quyền đính kèm tệp vào cơ hội này.")
    dang = s.scalar(select(func.count()).select_from(TepCoHoi).where(TepCoHoi.co_hoi_id == ch.id, TepCoHoi.xoa_luc.is_(None)))
    ten, tuong_doi = CVT.kiem_va_luu_tep(ch.cong_ty_id, THU_MUC_TEP, ch.id, ten, noi_dung, dang)
    t = TepCoHoi(cong_ty_id=ch.cong_ty_id, co_hoi_id=ch.id, ten=ten, duong_dan=tuong_doi, kich_thuoc=len(noi_dung), nguoi_dung_id=nd.nguoi.id)
    s.add(t)
    s.flush()
    he_thong(s, ch, nd, f"Đính kèm tệp: {ten}")
    return t


def lay_tep(s: Session, ch: CoHoi, tep_id: int):
    from . import cong_viec_ct as CVT
    t = s.scalar(select(TepCoHoi).where(TepCoHoi.id == tep_id, TepCoHoi.co_hoi_id == ch.id, TepCoHoi.xoa_luc.is_(None)))
    if not t:
        raise HTTPException(404, "Không tìm thấy tệp.")
    return t, CVT.duong_tep(t.duong_dan)


def xoa_tep(s: Session, nd: NguoiDangDung, ch: CoHoi, tep_id: int):
    t, _ = lay_tep(s, ch, tep_id)
    if not (sua_duoc(nd, ch, s.get(ChienDich, ch.chien_dich_id)) or t.nguoi_dung_id == nd.nguoi.id):
        raise HTTPException(403, "Bạn không có quyền xoá tệp này.")
    t.xoa_luc = bay_gio()
    he_thong(s, ch, nd, f"Xoá tệp: {t.ten}")


def khach_cua(s: Session, nd: NguoiDangDung, ids) -> list[int]:
    """08/12/2026 Lượt 3G: khách (không trùng) của các cơ hội đã chọn mà mình xem được — cho "Tải khách hàng" / "Nhóm khách hàng"."""
    try:
        ids = [int(i) for i in (ids or [])][:5000]
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách cơ hội không hợp lệ.")
    if not ids:
        raise HTTPException(400, "Chưa chọn cơ hội nào.")
    pv = PhamVi(s, nd) if not nd.co("co_hoi", Q.A) else None
    dk = dieu_kien_xem(s, nd, pv)
    return list(dict.fromkeys(s.scalars(select(CoHoi.khach_id).where(*dk, CoHoi.id.in_(ids)).order_by(CoHoi.id))))


def nhat_ky(s: Session, ch: CoHoi) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"hanh_dong": n.hanh_dong, "truoc": n.truoc, "sau": n.sau, "nguoi": ten.get(n.nguoi_dung_id, "Hệ thống"), "luc": CV._iso(n.luc)}
            for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "co_hoi", NhatKy.doi_tuong_id == ch.id, NhatKy.cong_ty_id == ch.cong_ty_id)
                               .order_by(NhatKy.luc.desc()).limit(300))]


# ---------------------------------------------------------------- xem
def so_ngay(ch: CoHoi) -> int:
    het = ch.ket_thuc_luc or bay_gio()
    return max(0, (CV._utc(het) - CV._utc(ch.tao_luc)).days)


def ch_dict(nd: NguoiDangDung, ch: CoHoi, cd: ChienDich, khach: dict | None = None, day_du: bool = False) -> dict:
    an = _an(nd, ch, cd)
    d = {"id": ch.id, "ten": ch.ten, "chien_dich_id": ch.chien_dich_id, "khach_id": ch.khach_id, "buoc_id": ch.buoc_id, "ket_qua": ch.ket_qua,
         "phu_trach_id": ch.phu_trach_id, "xac_suat": ch.xac_suat, "doanh_thu": ch.doanh_thu, "nguon": ch.nguon,
         "so_tien": ch.so_tien, "ly_do_id": ch.ly_do_id, "tao_luc": CV._iso(ch.tao_luc), "tao_boi_id": ch.tao_boi_id,
         "sua_luc": CV._iso(ch.sua_luc), "ket_thuc_luc": CV._iso(ch.ket_thuc_luc), "so_ngay": so_ngay(ch),
         "sdt": che(ch.sdt) if an else ch.sdt, "email": che(ch.email) if an else ch.email, "an": an}
    if khach is not None:
        d["khach"] = khach
    if day_du:
        d.update({"noi_dung": ch.noi_dung, "chi_tiet_nguon": ch.chi_tiet_nguon, "lien_he_id": ch.lien_he_id, "ly_do_ghi": ch.ly_do_ghi,
                  "sua_duoc": sua_duoc(nd, ch, cd), "xoa_duoc": xoa_duoc(nd, ch, cd), "quan_ly": quan_ly_cd(nd, cd)})
    return d


def _khach_gon(s: Session, ids: set[int]) -> dict[int, dict]:
    if not ids:
        return {}
    return {k.id: {"id": k.id, "ma_kh": k.ma_kh, "ten": k.ten, "giai_doan_id": k.giai_doan_id}
            for k in s.scalars(select(KhachHang).where(KhachHang.id.in_(ids)))}


def dieu_kien_loc(s: Session, nd: NguoiDangDung, L: dict, pv: PhamVi | None = None) -> list:
    dk = dieu_kien_xem(s, nd, pv)
    toi = nd.nguoi.id

    def so(f):
        v = L.get(f)
        if v in (None, ""):
            return None
        try:
            return int(v)
        except (TypeError, ValueError):
            raise HTTPException(400, "Bộ lọc không hợp lệ.")
    if so("chien_dich_id"):
        dk.append(CoHoi.chien_dich_id == so("chien_dich_id"))
    if so("khach_id"):  # 07/12/2026 Lượt 3D: tab Cơ hội ở trang khách
        dk.append(CoHoi.khach_id == so("khach_id"))
    che_do = L.get("che_do") or "tat_ca"
    if che_do == "toi":
        dk.append(CoHoi.phu_trach_id == toi)
    elif che_do == "chua_co":
        dk.append(CoHoi.phu_trach_id.is_(None))
    if L.get("ket_qua"):
        if L["ket_qua"] not in KET_QUA:
            raise HTTPException(400, "Bộ lọc kết quả không hợp lệ.")
        dk.append(CoHoi.ket_qua == L["ket_qua"])
    if so("buoc_id"):
        dk.append(CoHoi.buoc_id == so("buoc_id"))
    if str(L.get("phu_trach_id")) == "0":
        dk.append(CoHoi.phu_trach_id.is_(None))
    elif so("phu_trach_id"):
        dk.append(CoHoi.phu_trach_id == so("phu_trach_id"))
    if so("tao_boi_id"):
        dk.append(CoHoi.tao_boi_id == so("tao_boi_id"))
    if L.get("nguon"):
        dk.append(CoHoi.nguon == L["nguon"])
    if L.get("tu"):
        dk.append(CoHoi.tao_luc >= CV.doc_gio(str(L["tu"])[:10] + "T00:00", "ngày bắt đầu"))
    if L.get("den"):
        dk.append(CoHoi.tao_luc < CV.doc_gio(str(L["den"])[:10] + "T00:00", "ngày kết thúc") + timedelta(days=1))
    q = str(L.get("q") or "").strip()
    if q:
        tim = f"%{q}%"
        dk.append(or_(CoHoi.ten.ilike(tim), CoHoi.sdt.ilike(tim),
                      CoHoi.khach_id.in_(select(KhachHang.id).where(KhachHang.cong_ty_id == nd.cong_ty_id,
                                                                     or_(KhachHang.ten.ilike(tim), KhachHang.sdt.ilike(tim), KhachHang.ma_kh.ilike(tim))))))
    loc_k = []
    for f, cot in (("khach_nhom_id", KhachHang.nhom_id), ("khach_giai_doan_id", KhachHang.giai_doan_id), ("khach_nguon_id", KhachHang.nguon_id)):
        if so(f):
            loc_k.append(cot == so(f))
    if loc_k:
        dk.append(CoHoi.khach_id.in_(select(KhachHang.id).where(KhachHang.cong_ty_id == nd.cong_ty_id, *loc_k)))
    # 08/12/2026 Lượt 3G: lọc SĐT / email (của cơ hội hoặc của khách) + "cơ hội trùng SĐT / trùng email" như phần mềm cũ
    for f, cot_ch, cot_k in (("sdt", CoHoi.sdt, KhachHang.sdt), ("email", CoHoi.email, KhachHang.email)):
        v = str(L.get(f) or "").strip()
        if v:
            tim = f"%{v}%"
            dk.append(or_(cot_ch.ilike(tim), CoHoi.khach_id.in_(select(KhachHang.id).where(KhachHang.cong_ty_id == nd.cong_ty_id, cot_k.ilike(tim)))))
    for f, cot in (("trung_sdt", CoHoi.sdt), ("trung_email", CoHoi.email)):
        if L.get(f) in (True, "true", "1"):
            nhom = select(func.lower(cot)).where(CoHoi.cong_ty_id == nd.cong_ty_id, CoHoi.xoa_luc.is_(None), cot != "")
            if so("chien_dich_id"):
                nhom = nhom.where(CoHoi.chien_dich_id == so("chien_dich_id"))
            dk.append(func.lower(cot).in_(nhom.group_by(func.lower(cot)).having(func.count() > 1)))
    if L.get("trung") in (True, "true", "1"):  # khách có từ 2 cơ hội trở lên (trong chiến dịch đang lọc / toàn hệ thống)
        nhom = select(CoHoi.khach_id).where(CoHoi.cong_ty_id == nd.cong_ty_id, CoHoi.xoa_luc.is_(None))
        if so("chien_dich_id"):
            nhom = nhom.where(CoHoi.chien_dich_id == so("chien_dich_id"))
        dk.append(CoHoi.khach_id.in_(nhom.group_by(CoHoi.khach_id).having(func.count() > 1)))
    return dk


SAP_XEP = {"moi": (CoHoi.tao_luc.desc(), CoHoi.id.desc()), "cu": (CoHoi.tao_luc, CoHoi.id), "cap_nhat": (CoHoi.sua_luc.desc(), CoHoi.id.desc()),
           "doanh_thu": (CoHoi.doanh_thu.desc(), CoHoi.id.desc())}


def danh_sach(s: Session, nd: NguoiDangDung, L: dict) -> dict:
    pv = PhamVi(s, nd) if not nd.co("co_hoi", Q.A) else None
    dk = dieu_kien_loc(s, nd, L, pv)
    so_dong = max(1, min(1000, int(L.get("so_dong") or 50)))
    trang = max(1, int(L.get("trang") or 1))
    tong = s.scalar(select(func.count()).select_from(CoHoi).where(*dk))
    ds = s.scalars(select(CoHoi).where(*dk).order_by(*SAP_XEP.get(L.get("sap_xep") or "moi", SAP_XEP["moi"]))
                   .offset((trang - 1) * so_dong).limit(so_dong)).all()
    cds = {c.id: c for c in s.scalars(select(ChienDich).where(ChienDich.id.in_({x.chien_dich_id for x in ds} or {0})))}
    kh = _khach_gon(s, {x.khach_id for x in ds})
    return {"co_hoi": [dict(ch_dict(nd, x, cds[x.chien_dich_id], kh.get(x.khach_id)), chien_dich={"id": x.chien_dich_id, "ma": cds[x.chien_dich_id].ma,
                       "ten": cds[x.chien_dich_id].ten}) for x in ds], "tong": tong, "trang": trang, "so_dong": so_dong}


KANBAN_MOI_COT = 50


def kanban(s: Session, nd: NguoiDangDung, cd: ChienDich, L: dict) -> dict:
    """Mỗi bước 1 cột (cơ hội đang mở) + cột Thành công / Thất bại: số cơ hội, tổng doanh thu, KANBAN_MOI_COT thẻ mới cập nhật nhất."""
    L = dict(L, chien_dich_id=cd.id)
    pv = PhamVi(s, nd) if not nd.co("co_hoi", Q.A) else None
    goc = dieu_kien_loc(s, nd, {k: v for k, v in L.items() if k not in ("che_do", "ket_qua")}, pv)
    dk = dieu_kien_loc(s, nd, {k: v for k, v in L.items() if k != "ket_qua"}, pv)
    dem = {}
    for cd_mode, them in (("toi", CoHoi.phu_trach_id == nd.nguoi.id), ("chua_co", CoHoi.phu_trach_id.is_(None)), ("tat_ca", None)):
        dem[cd_mode] = s.scalar(select(func.count()).select_from(CoHoi).where(*goc, *([them] if them is not None else [])))
    thong_ke = {}
    for kq, bid, n, tien, tien_tc in s.execute(select(CoHoi.ket_qua, CoHoi.buoc_id, func.count(), func.coalesce(func.sum(CoHoi.doanh_thu), 0),
                                                      func.coalesce(func.sum(CoHoi.so_tien), 0))
                                               .where(*dk).group_by(CoHoi.ket_qua, CoHoi.buoc_id)).all():
        khoa = bid if kq == "mo" else kq
        x = thong_ke.setdefault(khoa, {"so": 0, "tien": 0})
        x["so"] += n
        x["tien"] += int(tien_tc if kq == "thanh_cong" else tien)
    cot = []
    the_ids: list[CoHoi] = []
    for b in cd.buoc:
        ds = s.scalars(select(CoHoi).where(*dk, CoHoi.ket_qua == "mo", CoHoi.buoc_id == b["id"])
                       .order_by(CoHoi.sua_luc.desc(), CoHoi.id.desc()).limit(KANBAN_MOI_COT)).all()
        the_ids += ds
        cot.append({"khoa": b["id"], "ten": b["ten"], "xac_suat": b.get("xac_suat"), **thong_ke.get(b["id"], {"so": 0, "tien": 0}), "the": ds})
    for kq in ("thanh_cong", "that_bai"):
        ds = s.scalars(select(CoHoi).where(*dk, CoHoi.ket_qua == kq).order_by(CoHoi.ket_thuc_luc.desc(), CoHoi.id.desc()).limit(KANBAN_MOI_COT)).all()
        the_ids += ds
        cot.append({"khoa": kq, "ten": KET_QUA[kq], **thong_ke.get(kq, {"so": 0, "tien": 0}), "the": ds})
    kh = _khach_gon(s, {x.khach_id for x in the_ids})
    for c in cot:
        c["the"] = [ch_dict(nd, x, cd, kh.get(x.khach_id)) for x in c["the"]]
    # cơ hội đang mở ở bước đã bị xoá khỏi chiến dịch (không xảy ra vì không cho xoá bước có cơ hội; phòng hờ)
    ids_buoc = [b["id"] for b in cd.buoc]
    lac = s.scalar(select(func.count()).select_from(CoHoi).where(*dk, CoHoi.ket_qua == "mo", CoHoi.buoc_id.not_in(ids_buoc) if ids_buoc else false()))
    return {"cot": cot, "dem": dem, "lac_buoc": lac, "moi_cot": KANBAN_MOI_COT,
            "ly_do": [{"id": x.id, "ten": x.ten} for x in ly_do_dung(s, cd)],
            "tham_gia": [i for i in CD.nguoi_tham_gia(s, cd) if s.scalar(select(ThanhVien.dang_dung).where(ThanhVien.cong_ty_id == cd.cong_ty_id, ThanhVien.nguoi_dung_id == i))]}
