"""Lịch đi tuyến — 06/12/2026 Lượt 2G (KE_HOACH_DAY_DU 4.5).

Chọn khách ở danh sách (thao tác hàng loạt) → chọn Thứ (T2…CN) · Tuần trong tháng (1…5) · khoảng ngày · giờ → tạo SẴN mỗi khách
mỗi ngày khớp 1 công việc "Đi tuyến: <tên khách>" cho người phụ trách khách (hoặc 1 người chọn). Không tạo vô hạn: khoảng ngày
tối đa 1 năm (DAC_TA_LUOT_2 "chỗ chưa chắc" 3), mỗi lần tối đa TOI_DA_VIEC việc.
"Tuần n" = ngày đó là lần thứ n của thứ đó trong tháng (ngày 1–7 = tuần 1, 8–14 = tuần 2, … 29–31 = tuần 5).
Thêm (phần mềm cũ không có): danh sách lịch đi tuyến để xem / huỷ — huỷ = các việc CHƯA TỚI giờ và chưa làm chuyển sang Huỷ.
Mỗi khách chỉ ghi 1 dòng vào trao đổi (không ghi từng việc) cho đỡ rối lịch sử khách.
"""
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongViec, CongViecKhach, KhachHang, LichDiTuyen, ThanhVien, TraoDoi, bay_gio

TEN_THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
TOI_DA_KHACH = 500
TOI_DA_VIEC = 3000


def ngay_khop(thu: list[int], tuan: list[int], tu: date, den: date) -> list[date]:
    ra, d = [], tu
    while d <= den:
        if d.weekday() in thu and (d.day - 1) // 7 + 1 in tuan:
            ra.append(d)
        d += timedelta(days=1)
    return ra


def _ds_so(v, hop_le: range, ten: str) -> list[int]:
    try:
        ra = sorted({int(x) for x in (v or [])})
    except (TypeError, ValueError):
        raise HTTPException(400, f"{ten} không hợp lệ.")
    if not ra or any(x not in hop_le for x in ra):
        raise HTTPException(400, f"Chọn ít nhất 1 {ten.lower()}.")
    return ra


def _ngay(v, ten: str) -> date:
    try:
        return date.fromisoformat(str(v))
    except (TypeError, ValueError):
        raise HTTPException(400, f"Chưa chọn {ten} (năm-tháng-ngày).")


def _gio(v, ten: str) -> str:
    v = str(v or "").strip()
    try:
        g, p = v.split(":")
        if len(g) == 2 and len(p) == 2 and 0 <= int(g) < 24 and 0 <= int(p) < 60:
            return v
    except ValueError:
        pass
    raise HTTPException(400, f"{ten} không hợp lệ (giờ:phút).")


def mo_ta(thu: list[int], tuan: list[int]) -> str:
    t = ", ".join(TEN_THU[i] for i in thu)
    return t + ("" if tuan == [1, 2, 3, 4, 5] else " · tuần " + ", ".join(map(str, tuan)))


def _chuan(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    nd.can("cong_viec", Q.TH, "Nhóm quyền của bạn không được thêm công việc.")
    try:
        khach = list(dict.fromkeys(int(x) for x in d.get("khach") or []))
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách khách không hợp lệ.")
    if not khach:
        raise HTTPException(400, "Chưa chọn khách hàng.")
    if len(khach) > TOI_DA_KHACH:
        raise HTTPException(400, f"Mỗi lần tối đa {TOI_DA_KHACH} khách.")
    ds_k = s.scalars(select(KhachHang).where(KhachHang.id.in_(khach), *K.dieu_kien_xem(s, nd))).all()
    if len(ds_k) != len(khach):
        raise HTTPException(400, "Có khách không tồn tại hoặc bạn không được xem.")
    thu = _ds_so(d.get("thu"), range(7), "Thứ")
    tuan = _ds_so(d.get("tuan") or [1, 2, 3, 4, 5], range(1, 6), "Tuần")
    tu, den = _ngay(d.get("tu"), "ngày bắt đầu"), _ngay(d.get("den"), "ngày kết thúc")
    if den < tu:
        raise HTTPException(400, "Ngày kết thúc phải sau ngày bắt đầu.")
    try:
        cuoi = tu.replace(year=tu.year + 1) - timedelta(days=1)
    except ValueError:  # 29/02
        cuoi = date(tu.year + 1, 2, 28)
    if den > cuoi:
        raise HTTPException(400, f"Lịch đi tuyến tối đa 1 năm mỗi lần (bắt đầu {tu:%d/%m/%Y} thì kết thúc muộn nhất {cuoi:%d/%m/%Y}).")
    gio_bd, gio_kt = _gio(d.get("gio_bd") or "08:00", "Giờ bắt đầu"), _gio(d.get("gio_kt") or "09:00", "Giờ kết thúc")
    if gio_kt <= gio_bd:
        raise HTTPException(400, "Giờ kết thúc phải sau giờ bắt đầu.")
    nguoi_lam = d.get("nguoi_lam_id") or None
    if nguoi_lam is not None:
        nguoi_lam = CV._dang_lam(s, nd.cong_ty_id, nguoi_lam)
    loai = d.get("loai_id") or None
    if loai is not None:
        loai = CV._chuan(s, nd, {"ten": "x", "loai_id": loai}, None)["loai_id"]  # dùng chung cách kiểm loại công việc
    ngay = ngay_khop(thu, tuan, tu, den)
    if not ngay:
        raise HTTPException(400, "Không có ngày nào khớp Thứ / Tuần đã chọn trong khoảng ngày này.")
    so = len(ngay) * len(ds_k)
    if so > TOI_DA_VIEC:
        raise HTTPException(400, f"Sẽ tạo {so} việc — quá {TOI_DA_VIEC} việc mỗi lần. Rút ngắn khoảng ngày hoặc chọn ít khách hơn.")
    # Người làm từng khách: người chọn; không chọn -> người phụ trách khách (còn làm) -> người tạo lịch.
    dang_lam = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == nd.cong_ty_id, ThanhVien.dang_dung.is_(True))))
    lam = {k.id: nguoi_lam or (k.phu_trach_id if k.phu_trach_id in dang_lam else nd.nguoi.id) for k in ds_k}
    thu_tu = {kid: i for i, kid in enumerate(khach)}
    return {"khach": sorted(ds_k, key=lambda k: thu_tu[k.id]), "thu": thu, "tuan": tuan, "tu": tu, "den": den, "gio_bd": gio_bd,
            "gio_kt": gio_kt, "nguoi_lam_id": nguoi_lam, "loai_id": loai, "noi_dung": str(d.get("noi_dung") or "").strip()[:5000],
            "ngay": ngay, "lam": lam, "so_viec": so}


def chay_thu(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    o = _chuan(s, nd, d)
    dem: dict[int, int] = {}
    for k in o["khach"]:
        dem[o["lam"][k.id]] = dem.get(o["lam"][k.id], 0) + len(o["ngay"])
    return {"so_viec": o["so_viec"], "so_ngay": len(o["ngay"]), "ngay_dau": [x.isoformat() for x in o["ngay"][:8]],
            "nguoi": [{"id": i, "so_viec": n} for i, n in dem.items()], "mo_ta": mo_ta(o["thu"], o["tuan"])}


def tao(s: Session, nd: NguoiDangDung, d: dict) -> LichDiTuyen:
    o = _chuan(s, nd, d)
    lt = LichDiTuyen(cong_ty_id=nd.cong_ty_id, thu=o["thu"], tuan=o["tuan"], tu=o["tu"], den=o["den"], gio_bd=o["gio_bd"], gio_kt=o["gio_kt"],
                     nguoi_lam_id=o["nguoi_lam_id"], loai_id=o["loai_id"], noi_dung=o["noi_dung"], khach=[k.id for k in o["khach"]],
                     so_viec=o["so_viec"], tao_boi_id=nd.nguoi.id)
    s.add(lt)
    s.flush()
    # Ghi hàng loạt (đã kiểm hết ở _chuan): CV.tao từng việc mất ~37 ms / việc (2.080 việc = 77 giây) -> giữ chỗ mã 1 lần, thêm 1 lượt.
    ma = CV.ma_lien_tiep(s, nd.cong_ty_id, o["so_viec"])
    viec, i = [], 0
    for k in o["khach"]:
        for ng in o["ngay"]:
            viec.append((k.id, CongViec(cong_ty_id=nd.cong_ty_id, ma=ma[i], ten=f"Đi tuyến: {k.ten}"[:255], noi_dung=o["noi_dung"],
                                        bat_dau=CV.doc_gio(f"{ng.isoformat()}T{o['gio_bd']}", "giờ bắt đầu"),
                                        ket_thuc=CV.doc_gio(f"{ng.isoformat()}T{o['gio_kt']}", "giờ kết thúc"), muc_do="trung_binh",
                                        loai_id=o["loai_id"], mau="", nguoi_lam_id=o["lam"][k.id], nguoi_giao_id=nd.nguoi.id,
                                        trang_thai="moi", quan_trong=False, lich_tuyen_id=lt.id)))
            i += 1
    s.add_all([cv for _, cv in viec])
    s.flush()
    s.add_all([CongViecKhach(cong_viec_id=cv.id, khach_id=kid) for kid, cv in viec])
    for kid, cv in viec:
        K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "tao", sau={**{f: (CV._iso(getattr(cv, f)) if f in ("bat_dau", "ket_thuc", "du_kien_xong")
                                                                  else getattr(cv, f)) for f in CV.TRUONG},
                                                              "trang_thai": "moi", "lien_quan": [], "khach": [kid], "lich_tuyen_id": lt.id})
    for k in o["khach"]:
        s.add(TraoDoi(cong_ty_id=nd.cong_ty_id, khach_id=k.id, nguoi_dung_id=nd.nguoi.id, loai="he_thong",
                      noi_dung=f"Thêm lịch đi tuyến {mo_ta(o['thu'], o['tuan'])} từ {o['tu']:%d/%m/%Y} tới {o['den']:%d/%m/%Y} "
                               f"({len(o['ngay'])} lần, {o['gio_bd']}–{o['gio_kt']})"))
    s.flush()
    K.ghi_nhat_ky(s, nd, "lich_di_tuyen", lt.id, "tao", sau={"khach": lt.khach, "mo_ta": mo_ta(lt.thu, lt.tuan), "tu": str(lt.tu),
                                                              "den": str(lt.den), "so_viec": lt.so_viec})
    return lt


# ---------------------------------------------------------------- xem / huỷ
def _dieu_kien(nd: NguoiDangDung) -> list:
    nd.can("cong_viec", Q.T, "Nhóm quyền của bạn chưa được vào Công việc.")
    dk = [LichDiTuyen.cong_ty_id == nd.cong_ty_id]
    if not nd.co("cong_viec", Q.A):
        toi = nd.nguoi.id
        dk.append(or_(LichDiTuyen.tao_boi_id == toi, exists().where(CongViec.lich_tuyen_id == LichDiTuyen.id, CongViec.nguoi_lam_id == toi)))
    return dk


def lay(s: Session, nd: NguoiDangDung, lid: int) -> LichDiTuyen:
    lt = s.scalar(select(LichDiTuyen).where(LichDiTuyen.id == lid, *_dieu_kien(nd)))
    if not lt:
        raise HTTPException(404, "Không tìm thấy lịch đi tuyến.")
    return lt


def huy_duoc(nd: NguoiDangDung, lt: LichDiTuyen) -> bool:
    return lt.huy_luc is None and (lt.tao_boi_id == nd.nguoi.id or nd.co("cong_viec", Q.A))


def lt_dict(s: Session, nd: NguoiDangDung, lt: LichDiTuyen, dem: dict | None = None) -> dict:
    if dem is None:
        dem = _dem(s, [lt.id]).get(lt.id, {})
    ten = dict(s.execute(select(KhachHang.id, KhachHang.ten).where(KhachHang.id.in_(lt.khach or []), *K.dieu_kien_xem(s, nd))).all()) \
        if nd.co("khach_hang") else {}
    return {"id": lt.id, "mo_ta": mo_ta(lt.thu, lt.tuan), "thu": lt.thu, "tuan": lt.tuan, "tu": lt.tu.isoformat(), "den": lt.den.isoformat(),
            "gio_bd": lt.gio_bd, "gio_kt": lt.gio_kt, "nguoi_lam_id": lt.nguoi_lam_id, "loai_id": lt.loai_id, "noi_dung": lt.noi_dung,
            "khach": [{"id": i, "ten": ten.get(i)} for i in lt.khach or []], "so_viec": lt.so_viec,
            "so_xong": dem.get("xong", 0), "so_huy": dem.get("huy", 0), "tao_boi_id": lt.tao_boi_id, "tao_luc": CV._iso(lt.tao_luc),
            "huy_luc": CV._iso(lt.huy_luc), "huy_duoc": huy_duoc(nd, lt)}


def _dem(s: Session, ids: list[int]) -> dict[int, dict]:
    ra: dict[int, dict] = {}
    if ids:
        for lid, tt, n in s.execute(select(CongViec.lich_tuyen_id, CongViec.trang_thai, func.count()).where(
                CongViec.lich_tuyen_id.in_(ids), CongViec.xoa_luc.is_(None)).group_by(CongViec.lich_tuyen_id, CongViec.trang_thai)).all():
            ra.setdefault(lid, {})[tt] = n
    return ra


def danh_sach(s: Session, nd: NguoiDangDung) -> list[dict]:
    ds = s.scalars(select(LichDiTuyen).where(*_dieu_kien(nd)).order_by(LichDiTuyen.huy_luc.is_not(None), LichDiTuyen.tao_luc.desc()).limit(300)).all()
    dem = _dem(s, [x.id for x in ds])
    return [lt_dict(s, nd, x, dem.get(x.id, {})) for x in ds]


def huy(s: Session, nd: NguoiDangDung, lt: LichDiTuyen) -> int:
    if not huy_duoc(nd, lt):
        raise HTTPException(403, "Chỉ người tạo lịch (hoặc quản lý xem tất cả công việc) huỷ được lịch đi tuyến này.")
    luc = bay_gio()
    viec = s.scalars(select(CongViec).where(CongViec.lich_tuyen_id == lt.id, CongViec.xoa_luc.is_(None), CongViec.trang_thai == "moi",
                                            CongViec.bat_dau >= luc)).all()
    for cv in viec:
        cv.trang_thai, cv.sua_luc = "huy", luc
        K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "doi_trang_thai", truoc={"trang_thai": "moi"},
                      sau={"trang_thai": "huy", "ly_do": "Huỷ lịch đi tuyến"})
    lt.huy_luc, lt.huy_boi_id = luc, nd.nguoi.id
    for kid in lt.khach or []:
        if s.get(KhachHang, kid):
            s.add(TraoDoi(cong_ty_id=lt.cong_ty_id, khach_id=kid, nguoi_dung_id=nd.nguoi.id, loai="he_thong",
                          noi_dung=f"Huỷ lịch đi tuyến {mo_ta(lt.thu, lt.tuan)} ({lt.tu:%d/%m/%Y}–{lt.den:%d/%m/%Y}): các lần chưa tới được huỷ"))
    K.ghi_nhat_ky(s, nd, "lich_di_tuyen", lt.id, "huy", sau={"so_viec_huy": len(viec)})
    s.flush()
    return len(viec)
