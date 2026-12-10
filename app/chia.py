"""Chia cơ hội — 07/12/2026 Lượt 3C (DAC_TA_LUOT_3.md mục 3C).

Cách chia của chiến dịch (cd.cach_chia):
- "tay": không tự chia — cơ hội nằm ở "Chưa có"; Sales bấm Nhận (có thời gian chờ cd.cho_giay) hoặc quản lý bấm Trộn.
- "deu": ai đang giữ ÍT cơ hội đang mở nhất (trong chiến dịch) nhận trước; bằng nhau thì theo thứ tự bảng nhân viên.
- "luot": lần lượt từ trên xuống theo bảng nhân viên (con trỏ cd.luot_tiep).
- "phan_tram": người đang "thiếu" nhiều nhất so với % của mình nhận trước (đếm mọi cơ hội đã giao trong chiến dịch).
Người được chia = bảng nhân viên có tích "Nhận cơ hội tự động", còn làm (chưa nghỉ) và vẫn là người tham gia chiến dịch.
Ưu tiên người phụ trách khách (cd.uu_tien_npt): khách có người phụ trách đang nằm trong danh sách được chia -> giao luôn.
Đặt người phụ trách khách (cd.dat_npt_khach, mặc định tắt): chia xong đổi người phụ trách khách thành người nhận cơ hội.
"""
import logging
from datetime import timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from . import chien_dich as CD
from . import khach as K
from .bao_mat import NguoiDangDung
from .models import ChienDich, ChienDichNguoi, CoHoi, KhachHang, NguoiDung, ThanhVien, bay_gio

TRON_TOI_DA = 5000


def _ten(s: Session, nid: int | None) -> str:
    n = s.get(NguoiDung, nid) if nid else None
    return n.ho_ten if n else "Chưa có"


def nguoi_nhan(s: Session, cd: ChienDich) -> list[ChienDichNguoi]:
    """Người được chia tự động, theo thứ tự bảng nhân viên."""
    dang = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == cd.cong_ty_id, ThanhVien.dang_dung.is_(True))))
    return [x for x in CD.bang_nguoi(s, cd.id) if x.nhan_tu_dong and x.nguoi_dung_id in dang and CD.la_tham_gia(s, cd, x.nguoi_dung_id)]


def _dem(s: Session, cd: ChienDich, ids: list[int], chi_mo: bool) -> dict[int, int]:
    q = select(CoHoi.phu_trach_id, func.count()).where(CoHoi.chien_dich_id == cd.id, CoHoi.xoa_luc.is_(None), CoHoi.phu_trach_id.in_(ids or [0]))
    if chi_mo:
        q = q.where(CoHoi.ket_qua == "mo")
    d = dict(s.execute(q.group_by(CoHoi.phu_trach_id)).all())
    return {i: d.get(i, 0) for i in ids}


def chon_nguoi(s: Session, cd: ChienDich, khach_npt: int | None = None) -> int | None:
    """Người nhận cơ hội tiếp theo theo cách chia (None = không ai nhận được / chiến dịch không tự chia)."""
    if cd.cach_chia not in ("deu", "luot", "phan_tram"):
        return None
    # 10/12/2026 (vòng kiểm thử 2): khoá dòng chiến dịch tới hết lần ghi này — 8 cơ hội tạo cùng lúc trên PostgreSQL trước đây cùng thấy "người ít nhất"
    # nên cả 8 dồn cho 1 người (chia đều) / con trỏ lượt bị đọc trùng (chia theo lượt). Chỉ khoá khoảng ngắn.
    s.refresh(cd, ["luot_tiep"], with_for_update={"key_share": True})  # FOR NO KEY UPDATE: không đụng khoá của khoá ngoại (tránh chết khoá khi cơ hội mới vừa thêm)
    ds = nguoi_nhan(s, cd)
    if not ds:
        return None
    ids = [x.nguoi_dung_id for x in ds]
    if cd.uu_tien_npt and khach_npt in ids:
        return khach_npt
    if cd.cach_chia == "deu":
        dem = _dem(s, cd, ids, True)
        return min(ids, key=lambda i: (dem[i], ids.index(i)))
    if cd.cach_chia == "luot":
        vi_tri = (cd.luot_tiep or 0) % len(ids)
        cd.luot_tiep = vi_tri + 1
        return ids[vi_tri]
    pt = {x.nguoi_dung_id: max(0, x.phan_tram or 0) for x in ds}
    tong_pt = sum(pt.values())
    if not tong_pt:
        return None
    dem = _dem(s, cd, ids, False)
    tong = sum(dem.values()) + 1
    return max(ids, key=lambda i: (pt[i] / tong_pt * tong - dem[i], -ids.index(i)))


def giao(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi, nguoi_id: int, ghi: str, tu_lay: bool = False):
    """Ghi người phụ trách cơ hội + dòng hệ thống + nhật ký; đặt luôn người phụ trách khách nếu chiến dịch bật."""
    from . import co_hoi as CH
    cu = ch.phu_trach_id
    ch.phu_trach_id, ch.giao_luc, ch.tu_lay, ch.sua_luc = nguoi_id, bay_gio(), tu_lay, bay_gio()
    CH.he_thong(s, ch, nd, f"{ghi}: {_ten(s, nguoi_id)}")
    K.ghi_nhat_ky(s, nd, "co_hoi", ch.id, "chia", {"phu_trach_id": cu}, {"phu_trach_id": nguoi_id, "cach": ghi}, cong_ty_id=cd.cong_ty_id)
    dat_npt_khach(s, nd, cd, ch)


def chia_mot(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi) -> int | None:
    """Giao 1 cơ hội chưa có người phụ trách theo cách chia của chiến dịch. Trả người được giao (None = để "Chưa có")."""
    if ch.phu_trach_id or ch.ket_qua != "mo":
        return ch.phu_trach_id
    k = s.get(KhachHang, ch.khach_id)
    nguoi = chon_nguoi(s, cd, k.phu_trach_id if k else None)
    if nguoi:
        giao(s, nd, cd, ch, nguoi, "Chiến dịch tự chia cho")
        s.flush()
    return nguoi


def dat_npt_khach(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi):
    """Chiến dịch bật "Khi chia cơ hội thì đặt luôn người phụ trách khách hàng": khách đổi người phụ trách theo cơ hội.
    Là luật của chiến dịch (người quản lý đã bật) nên không kiểm quyền "chuyển người phụ trách" của người bấm."""
    if not cd.dat_npt_khach or not ch.phu_trach_id:
        return
    k = s.get(KhachHang, ch.khach_id)
    if not k or k.phu_trach_id == ch.phu_trach_id or k.xoa_luc is not None:
        return
    cu = k.phu_trach_id
    K.ghi_nhat_ky(s, nd, "khach", k.id, "doi_phu_trach", {"phu_trach_id": cu}, {"phu_trach_id": ch.phu_trach_id, "theo_chien_dich": cd.ma},
                  cong_ty_id=k.cong_ty_id)
    k.phu_trach_id, k.sua_luc = ch.phu_trach_id, bay_gio()
    k.giao_luc = k.sua_luc
    K._he_thong(s, k, nd, f"Đổi người phụ trách: {_ten(s, cu) if cu else '—'} -> {_ten(s, ch.phu_trach_id)} (theo chiến dịch {cd.ma})")


def sau_ket_qua(s: Session, nd: NguoiDangDung | None, cd: ChienDich, ch: CoHoi, k: KhachHang):
    """Cơ hội vừa thành công / thất bại: 3E tạo cơ hội ở chiến dịch đích (nếu chiến dịch có cài); 3F đổi MQH."""
    from . import co_hoi_hl, tu_them
    co_hoi_hl.chuyen_sau_ket_qua(s, nd, cd, ch, k)
    try:  # 07/12/2026 Lượt 3F: lỗi luật đổi mối quan hệ không được làm hỏng việc ghi kết quả
        with s.begin_nested():
            tu_them.ap_luat_mqh(s, nd, cd, ch, k)
    except Exception:
        logging.getLogger("crm.chia").exception("Áp luật đổi mối quan hệ lỗi (cơ hội %s)", ch.id)


def chuyen_theo_khach(s: Session, nd: NguoiDangDung | None, k: KhachHang, cu: int | None, moi: int) -> dict:
    """07/12/2026 Lượt 3D: đổi người phụ trách khách có tích "chuyển cơ hội": mọi cơ hội ĐANG MỞ của khách mà người cũ phụ trách
    -> người mới. Cơ hội ở chiến dịch đã xoá, hoặc người mới không tham gia chiến dịch đó -> giữ nguyên (đếm bo_qua)."""
    ra = {"chuyen": 0, "bo_qua": 0}
    if not cu or cu == moi:
        return ra
    for ch in s.scalars(select(CoHoi).where(CoHoi.khach_id == k.id, CoHoi.phu_trach_id == cu, CoHoi.ket_qua == "mo", CoHoi.xoa_luc.is_(None))):
        cd = s.get(ChienDich, ch.chien_dich_id)
        if cd.xoa_luc is not None or not CD.la_tham_gia(s, cd, moi):
            ra["bo_qua"] += 1
            continue
        giao(s, nd, cd, ch, moi, "Chuyển theo người phụ trách khách")
        ra["chuyen"] += 1
    return ra


# ---------------------------------------------------------------- Nhận (tự lấy ở "Chưa có") + Trộn
def con_cho(s: Session, cd: ChienDich, nguoi_id: int) -> int:
    """Số giây còn phải chờ trước khi người này được tự nhận cơ hội tiếp theo (0 = nhận được)."""
    if not cd.cho_giay:
        return 0
    cuoi = s.scalar(select(func.max(CoHoi.giao_luc)).where(CoHoi.chien_dich_id == cd.id, CoHoi.phu_trach_id == nguoi_id, CoHoi.tu_lay.is_(True)))
    if not cuoi:
        return 0
    if cuoi.tzinfo is None:
        cuoi = cuoi.replace(tzinfo=timezone.utc)
    con = (cuoi + timedelta(seconds=cd.cho_giay) - bay_gio()).total_seconds()
    return max(0, int(con + 0.999))


def nhan(s: Session, nd: NguoiDangDung, ch: CoHoi) -> CoHoi:
    """Người tham gia tự nhận 1 cơ hội ở mục "Chưa có"."""
    nd.can("co_hoi", "sua", "Nhóm quyền của bạn không được nhận cơ hội (cần ô Sửa).")
    cd = s.get(ChienDich, ch.chien_dich_id)
    if cd.xoa_luc is not None:
        raise HTTPException(400, "Chiến dịch đã xoá.")
    toi = nd.nguoi.id
    if not CD.la_tham_gia(s, cd, toi):
        raise HTTPException(403, "Bạn không tham gia chiến dịch này.")
    if ch.ket_qua != "mo":
        raise HTTPException(400, "Cơ hội đã kết thúc.")
    if ch.phu_trach_id:
        raise HTTPException(409, f"Cơ hội đã có người nhận: {_ten(s, ch.phu_trach_id)}.")
    cho = con_cho(s, cd, toi)
    if cho:
        raise HTTPException(429, f"Bạn vừa nhận 1 cơ hội — chờ thêm {cho} giây mới nhận tiếp được (chiến dịch đặt chờ {cd.cho_giay} giây).")
    # Chống 2 người bấm cùng lúc: chỉ ghi khi cơ hội vẫn còn "Chưa có".
    r = s.execute(update(CoHoi).where(CoHoi.id == ch.id, CoHoi.phu_trach_id.is_(None)).values(phu_trach_id=toi))
    s.refresh(ch)
    if r.rowcount != 1:
        raise HTTPException(409, f"Cơ hội vừa được người khác nhận: {_ten(s, ch.phu_trach_id)}.")
    ch.phu_trach_id = None  # để nhật ký ghi đúng "trước: Chưa có"
    giao(s, nd, cd, ch, toi, "Tự nhận cơ hội", tu_lay=True)
    s.flush()
    return ch


def tron(s: Session, nd: NguoiDangDung, cd: ChienDich, d: dict) -> dict:
    """Quản lý chia đều các cơ hội "Chưa có" (đang mở) cho những người được chọn.
    d: {nguoi_ids: [..], so: N (bỏ trống = tất cả), chay_thu: bool}. Ai đang giữ ít cơ hội mở nhất nhận trước."""
    if not CD.la_quan_ly(nd, cd) or not nd.co("co_hoi", "sua"):
        raise HTTPException(403, "Chỉ người quản lý chiến dịch (nhóm quyền có ô Sửa cơ hội) được trộn cơ hội.")
    if cd.xoa_luc is not None:
        raise HTTPException(400, "Chiến dịch đã xoá.")
    try:
        ids = list(dict.fromkeys(int(x) for x in (d.get("nguoi_ids") or [])))
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách người nhận không hợp lệ.")
    if not ids:
        raise HTTPException(400, "Chọn ít nhất 1 người nhận.")
    tham_gia = set(CD.nguoi_tham_gia(s, cd))
    sai = [i for i in ids if i not in tham_gia]
    if sai:
        raise HTTPException(400, f"{', '.join(_ten(s, i) for i in sai)} không phải người tham gia chiến dịch (hoặc đã nghỉ việc).")
    so = d.get("so")
    try:
        so = int(so) if so not in (None, "") else None
    except (TypeError, ValueError):
        raise HTTPException(400, "Số cơ hội phải là số.")
    if so is not None and so < 1:
        raise HTTPException(400, "Số cơ hội phải từ 1 trở lên.")
    chua_co = (CoHoi.chien_dich_id == cd.id, CoHoi.xoa_luc.is_(None), CoHoi.ket_qua == "mo", CoHoi.phu_trach_id.is_(None))
    ds = list(s.scalars(select(CoHoi).where(*chua_co).order_by(CoHoi.tao_luc, CoHoi.id).limit(min(so or TRON_TOI_DA, TRON_TOI_DA))))
    dem = _dem(s, cd, ids, True)
    ket = {i: 0 for i in ids}
    ke_hoach = []
    for ch in ds:
        i = min(ids, key=lambda x: (dem[x], ids.index(x)))
        dem[i] += 1
        ket[i] += 1
        ke_hoach.append((ch, i))
    chay_thu = bool(d.get("chay_thu"))
    if not chay_thu:
        for ch, i in ke_hoach:
            giao(s, nd, cd, ch, i, "Trộn cơ hội — giao cho")
        K.ghi_nhat_ky(s, nd, "chien_dich", cd.id, "tron", sau={"so": len(ke_hoach), "chia": {str(i): n for i, n in ket.items()}})
        s.flush()
    return {"so": len(ke_hoach), "chia": [{"nguoi_dung_id": i, "ten": _ten(s, i), "so": n} for i, n in ket.items()],
            "con_chua_co": s.scalar(select(func.count()).select_from(CoHoi).where(*chua_co)), "chay_thu": chay_thu}
