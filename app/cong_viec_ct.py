"""Chi tiết công việc — 06/12/2026 Lượt 2B.

- Trạng thái: Mới giao -> Đang thực hiện -> Chờ xác nhận -> Đã hoàn thành (hoặc Huỷ). "Chậm tiến độ" tự tính (cong_viec.cham_tien_do).
  Người THỰC HIỆN: bắt đầu làm, báo xong (-> Chờ xác nhận). Người GIAO (hoặc quản lý: Xem tất cả / Sửa phòng ban trực thuộc):
  xác nhận hoàn thành + đánh giá sao 1–5 (bắt buộc khi xác nhận việc người khác làm), trả lại, mở lại, huỷ, khôi phục.
  Người tự giao cho mình bấm "Hoàn thành" là xong luôn (không chấm sao cho mình).
- Hoàn thành việc có gắn khách -> khách được tính "đã chăm sóc": cập nhật Liên hệ lần cuối (luật thu hồi / Đừng quên dùng mốc này).
- Trao đổi trong việc (+ dòng hệ thống khi đổi trạng thái), việc liên quan, tệp đính kèm (≤10 MB, chặn tệp chạy được).
"""
import re
import uuid
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import config
from . import cong_viec as CV
from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongViec, CongViecLienKet, KhachHang, NguoiDung, NhatKy, TepCV, ThanhVien, TraoDoi, TraoDoiCV, bay_gio

TOI_DA_BYTE = 10 * 1024 * 1024
TOI_DA_TEP = 30
# Đuôi tệp chạy được / chứa mã -> không nhận (tránh nhân viên mở nhầm tệp độc).
DUOI_CAM = {"exe", "bat", "cmd", "com", "msi", "msp", "ps1", "psm1", "vbs", "vbe", "js", "jse", "jar", "scr", "dll", "sh", "reg",
            "hta", "lnk", "pif", "cpl", "wsf", "wsh", "msc", "gadget", "application", "appx", "msix", "html", "htm", "svg", "xhtml",
            "php", "py", "iso", "img", "vhd", "apk",
            # 10/12/2026 (kiểm thử KT-12): tệp Office có macro + mã chạy trên máy chủ web
            "xlsm", "xlsb", "xltm", "xlam", "docm", "dotm", "pptm", "potm", "ppsm", "ppam", "sldm", "jsp", "jspx", "asp", "aspx", "ashx",
            "cgi", "pl", "rb", "chm", "jnlp", "inf", "vb", "ws", "wsc", "ade", "adp", "mde", "mht", "mhtml"}
THU_MUC_TEP = "tep/cong_viec"


def _ten(s: Session, nid: int | None) -> str:
    return (s.get(NguoiDung, nid).ho_ten if nid and s.get(NguoiDung, nid) else "Hệ thống")


def quan_ly(s: Session, nd: NguoiDangDung, cv: CongViec) -> bool:
    """Người giao việc hoặc quản lý (Xem tất cả / Sửa việc phòng ban trực thuộc)."""
    if cv.nguoi_giao_id == nd.nguoi.id or nd.co("cong_viec", Q.A):
        return True
    return nd.co("cong_viec_phong_ban", Q.S) and cv.nguoi_lam_id in CV._phong(s, nd)


def _ghi_he_thong(s: Session, nd: NguoiDangDung | None, cv: CongViec, noi_dung: str):
    s.add(TraoDoiCV(cong_ty_id=cv.cong_ty_id, cong_viec_id=cv.id, nguoi_dung_id=nd.nguoi.id if nd else None,
                    loai="he_thong", noi_dung=noi_dung))


# ---------------------------------------------------------------- trạng thái
def nut_trang_thai(s: Session, nd: NguoiDangDung, cv: CongViec) -> list[str]:
    """Các trạng thái người này chuyển được từ trạng thái hiện tại (giao diện hiện nút theo danh sách này)."""
    if not (nd.co("cong_viec", Q.S) or nd.co("cong_viec_phong_ban", Q.S)):
        return []
    lam, ql, tt = cv.nguoi_lam_id == nd.nguoi.id, quan_ly(s, nd, cv), cv.trang_thai
    ra = []
    if tt == "moi" and (lam or ql):
        ra.append("dang_lam")
    if tt in ("moi", "dang_lam"):
        if ql:
            ra.append("xong")
        elif lam:
            ra.append("cho_xac_nhan")
    if tt == "cho_xac_nhan" and ql:
        ra += ["xong", "dang_lam"]  # xác nhận / trả lại
    if tt == "xong" and ql:
        ra.append("dang_lam")  # mở lại
    if tt != "huy" and tt != "xong" and ql:
        ra.append("huy")
    if tt == "huy" and ql:
        ra.append("moi")  # khôi phục
    return ra


def doi_trang_thai(s: Session, nd: NguoiDangDung, cv: CongViec, moi: str, sao=None, ly_do: str = "") -> CongViec:
    if moi not in CV.TRANG_THAI:
        raise HTTPException(400, "Trạng thái không hợp lệ.")
    if moi not in nut_trang_thai(s, nd, cv):
        raise HTTPException(403, f"Bạn không chuyển được việc này từ \"{CV.TRANG_THAI[cv.trang_thai]}\" sang \"{CV.TRANG_THAI[moi]}\".")
    ly_do = (ly_do or "").strip()[:2000]
    cu = cv.trang_thai
    # Trả lại / mở lại / huỷ phải ghi lý do (người làm biết vì sao).
    if (moi == "huy" or (moi == "dang_lam" and cu in ("cho_xac_nhan", "xong"))) and not ly_do:
        raise HTTPException(400, "Phải ghi lý do.")
    if moi == "xong" and cv.nguoi_lam_id != nd.nguoi.id:
        try:
            sao = int(sao)
        except (TypeError, ValueError):
            raise HTTPException(400, "Chọn số sao đánh giá (1–5).")
        if not 1 <= sao <= 5:
            raise HTTPException(400, "Số sao từ 1 đến 5.")
    else:
        sao = None
    truoc = {"trang_thai": cu, "sao": cv.sao}
    cv.trang_thai = moi
    cv.sua_luc = bay_gio()
    if moi == "xong":
        cv.xong_luc, cv.sao = bay_gio(), sao
        _cham_soc_khach(s, nd, cv)
    elif cu == "xong":
        cv.xong_luc, cv.sao = None, None
    chu = f"{CV.TRANG_THAI[cu]} → {CV.TRANG_THAI[moi]}"
    if moi == "xong" and sao:
        chu += f" · đánh giá {sao}★"
    _ghi_he_thong(s, nd, cv, "Đổi trạng thái: " + chu + (f" — Lý do: {ly_do}" if ly_do else ""))
    K.ghi_nhat_ky(s, nd, "cong_viec", cv.id, "doi_trang_thai", truoc=truoc,
                  sau={"trang_thai": moi, "sao": cv.sao, **({"ly_do": ly_do} if ly_do else {})})
    return cv


def _cham_soc_khach(s: Session, nd: NguoiDangDung, cv: CongViec):
    """Hoàn thành việc có gắn khách = đã chăm sóc khách: cập nhật Liên hệ lần cuối + tổng tương tác + 1 dòng trao đổi hệ thống."""
    ids = CV.khach_cua(s, cv.id)
    if not ids:
        return
    luc = bay_gio()
    for k in s.scalars(select(KhachHang).where(KhachHang.id.in_(ids), KhachHang.cong_ty_id == cv.cong_ty_id,
                                               KhachHang.xoa_luc.is_(None))):
        k.lien_he_cuoi = luc
        k.so_tuong_tac = (k.so_tuong_tac or 0) + 1
        s.add(TraoDoi(cong_ty_id=k.cong_ty_id, khach_id=k.id, nguoi_dung_id=nd.nguoi.id, loai="he_thong",
                      noi_dung=f"Hoàn thành công việc {cv.ma}: {cv.ten}"))


# ---------------------------------------------------------------- trao đổi
def ds_trao_doi(s: Session, cv: CongViec) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "loai": t.loai, "noi_dung": t.noi_dung, "nguoi": ten.get(t.nguoi_dung_id, "Hệ thống"),
             "nguoi_dung_id": t.nguoi_dung_id, "tao_luc": CV._iso(t.tao_luc),
             "nhac": [{"id": i, "ten": ten.get(i, "")} for i in (t.nhac or [])]}
            for t in s.scalars(select(TraoDoiCV).where(TraoDoiCV.cong_viec_id == cv.id).order_by(TraoDoiCV.tao_luc.desc(),
                                                                                                 TraoDoiCV.id.desc()).limit(500))]


def them_trao_doi(s: Session, nd: NguoiDangDung, cv: CongViec, noi_dung: str, nhac=None) -> TraoDoiCV:
    """Ai xem được việc thì trao đổi được (như trao đổi ở trang khách)."""
    noi_dung = (noi_dung or "").strip()
    if not noi_dung:
        raise HTTPException(400, "Nội dung trống.")
    if len(noi_dung) > 10000:
        raise HTTPException(400, "Nội dung tối đa 10.000 ký tự.")
    ids = []
    for x in (nhac or [])[:20]:
        try:
            x = int(x)
        except (TypeError, ValueError):
            raise HTTPException(400, "Người được nhắc không hợp lệ.")
        if x not in ids:
            ids.append(x)
    if ids:
        co = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == cv.cong_ty_id, ThanhVien.nguoi_dung_id.in_(ids))))
        if set(ids) - co:
            raise HTTPException(400, "Người được nhắc không thuộc công ty này.")
    td = TraoDoiCV(cong_ty_id=cv.cong_ty_id, cong_viec_id=cv.id, nguoi_dung_id=nd.nguoi.id, loai="ghi_chu",
                   noi_dung=noi_dung, nhac=ids or None)
    s.add(td)
    if ids:  # 08/12/2026 Lượt 5F: thông báo cho người được @nhắc
        from . import thong_bao
        thong_bao.an_toan(thong_bao.nhac_ten, s, nd, ids, "cong_viec", cv.id, f"việc {cv.ma}", noi_dung)
    s.flush()
    return td


def ds_nhat_ky(s: Session, cv: CongViec) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"hanh_dong": n.hanh_dong, "truoc": n.truoc, "sau": n.sau, "nguoi": ten.get(n.nguoi_dung_id, "Hệ thống"), "luc": CV._iso(n.luc)}
            for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "cong_viec", NhatKy.doi_tuong_id == cv.id,
                                                    NhatKy.cong_ty_id == cv.cong_ty_id).order_by(NhatKy.luc.desc()).limit(300))]


# ---------------------------------------------------------------- việc liên quan
def _tom(cv: CongViec) -> dict:
    return {"id": cv.id, "ma": cv.ma, "ten": cv.ten, "trang_thai": cv.trang_thai, "cham": CV.cham_tien_do(cv),
            "nguoi_lam_id": cv.nguoi_lam_id, "bat_dau": CV._iso(cv.bat_dau), "ket_thuc": CV._iso(cv.ket_thuc),
            "muc_do": cv.muc_do, "mau": cv.mau or "", "loai_id": cv.loai_id}


def ds_lien_ket(s: Session, nd: NguoiDangDung, cv: CongViec) -> tuple[list[dict], int]:
    """Việc liên quan người này xem được + số việc liên quan không xem được."""
    ids = set(s.scalars(select(CongViecLienKet.b_id).where(CongViecLienKet.a_id == cv.id))) | \
        set(s.scalars(select(CongViecLienKet.a_id).where(CongViecLienKet.b_id == cv.id)))
    if not ids:
        return [], 0
    ds = s.scalars(select(CongViec).where(CongViec.id.in_(ids), *CV.dieu_kien_xem(s, nd)).order_by(CongViec.ket_thuc)).all()
    an = s.scalar(select(func.count()).select_from(CongViec).where(CongViec.id.in_(ids), CongViec.xoa_luc.is_(None))) - len(ds)
    return [_tom(x) for x in ds], an


def lien_ket(s: Session, nd: NguoiDangDung, cv: CongViec, khac_id, bo: bool = False):
    if not CV.sua_duoc(s, nd, cv):
        raise HTTPException(403, "Bạn không có quyền sửa công việc này.")
    try:
        khac = CV.lay(s, nd, int(khac_id))
    except (HTTPException, TypeError, ValueError):
        raise HTTPException(400, "Công việc liên quan không tồn tại hoặc bạn không được xem.")
    if khac.id == cv.id:
        raise HTTPException(400, "Không liên kết công việc với chính nó.")
    a, b = sorted((cv.id, khac.id))
    dong = s.scalar(select(CongViecLienKet).where(CongViecLienKet.a_id == a, CongViecLienKet.b_id == b))
    if bo:
        if dong:
            s.delete(dong)
            _ghi_he_thong(s, nd, cv, f"Bỏ công việc liên quan {khac.ma}: {khac.ten}")
        return
    if dong:
        return
    if s.scalar(select(func.count()).select_from(CongViecLienKet).where(or_(CongViecLienKet.a_id == cv.id, CongViecLienKet.b_id == cv.id))) >= 50:
        raise HTTPException(400, "Tối đa 50 công việc liên quan.")
    s.add(CongViecLienKet(a_id=a, b_id=b))
    _ghi_he_thong(s, nd, cv, f"Thêm công việc liên quan {khac.ma}: {khac.ten}")


# ---------------------------------------------------------------- việc con / việc cha
def thong_tin_cha_con(s: Session, nd: NguoiDangDung, cv: CongViec) -> dict:
    cha = None
    if cv.cha_id:
        c = s.scalar(select(CongViec).where(CongViec.id == cv.cha_id, *CV.dieu_kien_xem(s, nd)))
        cha = _tom(c) if c else {"id": None, "ma": s.scalar(select(CongViec.ma).where(CongViec.id == cv.cha_id))}
    con = s.scalars(select(CongViec).where(CongViec.cha_id == cv.id, *CV.dieu_kien_xem(s, nd)).order_by(CongViec.bat_dau)).all()
    tong = s.scalar(select(func.count()).select_from(CongViec).where(CongViec.cha_id == cv.id, CongViec.xoa_luc.is_(None)))
    xong = s.scalar(select(func.count()).select_from(CongViec).where(CongViec.cha_id == cv.id, CongViec.xoa_luc.is_(None),
                                                                     CongViec.trang_thai.in_(("xong", "huy"))))
    return {"cha": cha, "con": [_tom(x) for x in con], "so_con": tong, "so_con_xong": xong}


# ---------------------------------------------------------------- tệp đính kèm
_TEN_HONG = re.compile(r'[\x00-\x1f\\/:*?"<>|]+')


def _ten_sach(ten: str) -> str:
    ten = _TEN_HONG.sub("_", Path(ten or "").name).strip(" .")
    return (ten or "tep")[:200]


def ds_tep(s: Session, cv: CongViec) -> list[dict]:
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "ten": t.ten, "kich_thuoc": t.kich_thuoc, "nguoi": ten.get(t.nguoi_dung_id, ""),
             "nguoi_dung_id": t.nguoi_dung_id, "tao_luc": CV._iso(t.tao_luc)}
            for t in s.scalars(select(TepCV).where(TepCV.cong_viec_id == cv.id, TepCV.xoa_luc.is_(None)).order_by(TepCV.id))]


def kiem_va_luu_tep(ct_id: int, thu_muc: str, doi_tuong_id: int, ten: str, noi_dung: bytes, so_dang_co: int) -> tuple[str, str]:
    """Kiểm tệp (đuôi, cỡ, số lượng) rồi ghi vào thư mục dữ liệu. Trả (tên đã làm sạch, đường dẫn tương đối). Dùng chung việc / dự án."""
    goc = (ten or "").split("::")[0].strip().rstrip(". ")  # "a.exe::$DATA" / "a.exe." trên Windows vẫn là a.exe
    ten = _ten_sach(ten)
    duoi = ten.rsplit(".", 1)[-1].lower() if "." in ten else ""
    duoi_goc = goc.rsplit(".", 1)[-1].lower() if "." in goc else ""
    if duoi_goc in DUOI_CAM:
        duoi = duoi_goc
    if duoi in DUOI_CAM:
        raise HTTPException(400, f"Không nhận tệp .{duoi} (tệp chạy được / chứa mã). Nén lại bằng .zip nếu thật sự cần gửi.")
    if len(noi_dung) > TOI_DA_BYTE:
        raise HTTPException(400, "Tệp quá 10 MB.")
    if not noi_dung:
        raise HTTPException(400, "Tệp rỗng.")
    if so_dang_co >= TOI_DA_TEP:
        raise HTTPException(400, f"Tối đa {TOI_DA_TEP} tệp.")
    tuong_doi = f"{thu_muc}/{ct_id}/{doi_tuong_id}/{uuid.uuid4().hex}"
    duong = config.THU_MUC_DU_LIEU / tuong_doi
    duong.parent.mkdir(parents=True, exist_ok=True)
    duong.write_bytes(noi_dung)
    return ten, tuong_doi


def duong_tep(tuong_doi: str) -> Path:
    duong = (config.THU_MUC_DU_LIEU / tuong_doi).resolve()
    if not duong.is_file() or config.THU_MUC_DU_LIEU.resolve() not in duong.parents:
        raise HTTPException(404, "Không tìm thấy tệp.")
    return duong


def them_tep(s: Session, nd: NguoiDangDung, cv: CongViec, ten: str, noi_dung: bytes) -> TepCV:
    if not CV.sua_duoc(s, nd, cv):
        raise HTTPException(403, "Bạn không có quyền đính kèm tệp vào công việc này.")
    dang = s.scalar(select(func.count()).select_from(TepCV).where(TepCV.cong_viec_id == cv.id, TepCV.xoa_luc.is_(None)))
    ten, tuong_doi = kiem_va_luu_tep(cv.cong_ty_id, THU_MUC_TEP, cv.id, ten, noi_dung, dang)
    t = TepCV(cong_ty_id=cv.cong_ty_id, cong_viec_id=cv.id, ten=ten, duong_dan=tuong_doi, kich_thuoc=len(noi_dung),
              nguoi_dung_id=nd.nguoi.id)
    s.add(t)
    s.flush()
    _ghi_he_thong(s, nd, cv, f"Đính kèm tệp: {ten}")
    return t


def lay_tep(s: Session, cv: CongViec, tep_id: int) -> tuple[TepCV, Path]:
    t = s.scalar(select(TepCV).where(TepCV.id == tep_id, TepCV.cong_viec_id == cv.id, TepCV.xoa_luc.is_(None)))
    if not t:
        raise HTTPException(404, "Không tìm thấy tệp.")
    return t, duong_tep(t.duong_dan)


def xoa_tep(s: Session, nd: NguoiDangDung, cv: CongViec, tep_id: int):
    t, _ = lay_tep(s, cv, tep_id)
    if not (CV.sua_duoc(s, nd, cv) or t.nguoi_dung_id == nd.nguoi.id):
        raise HTTPException(403, "Bạn không có quyền xoá tệp này.")
    t.xoa_luc = bay_gio()  # xoá mềm: tệp vẫn nằm trên ổ (khôi phục được khi cần)
    _ghi_he_thong(s, nd, cv, f"Xoá tệp: {t.ten}")


# ---------------------------------------------------------------- gộp cho trang chi tiết
def chi_tiet(s: Session, nd: NguoiDangDung, cv: CongViec) -> dict:
    d = CV.cv_dict(s, nd, cv, day_du=True)
    d["nut_trang_thai"] = nut_trang_thai(s, nd, cv)
    d["quan_ly"] = quan_ly(s, nd, cv)
    d["doi_nguoi_lam"] = d["sua_duoc"] and quan_ly(s, nd, cv)
    d.update(thong_tin_cha_con(s, nd, cv))
    d["lien_ket"], d["lien_ket_an"] = ds_lien_ket(s, nd, cv)
    d["tep"] = ds_tep(s, cv)
    from . import du_an as DA
    d["du_an"] = DA.ten_du_an(s, nd, {cv.du_an_id}).get(cv.du_an_id) if cv.du_an_id else None
    from . import quy_trinh as QT
    d["quy_trinh"] = QT.ten_quy_trinh(s, cv.quy_trinh_id)
    if cv.luat_nhac_id:  # 06/12/2026 Lượt 2H
        from .models import LuatNhac
        ln = s.get(LuatNhac, cv.luat_nhac_id)
        d["luat_nhac"] = {"id": ln.id, "ten": ln.ten} if ln else None
    if cv.lich_tuyen_id:  # 06/12/2026 Lượt 2G
        from . import di_tuyen as DT
        from .models import LichDiTuyen
        lt = s.get(LichDiTuyen, cv.lich_tuyen_id)
        d["lich_tuyen"] = {"id": lt.id, "mo_ta": DT.mo_ta(lt.thu, lt.tuan), "huy": lt.huy_luc is not None} if lt else None
    d["so_trao_doi"] = s.scalar(select(func.count()).select_from(TraoDoiCV).where(TraoDoiCV.cong_viec_id == cv.id,
                                                                                  TraoDoiCV.loai == "ghi_chu"))
    return d


def so_trao_doi(s: Session, ids: list[int]) -> dict[int, int]:
    if not ids:
        return {}
    return dict(s.execute(select(TraoDoiCV.cong_viec_id, func.count()).where(TraoDoiCV.cong_viec_id.in_(ids), TraoDoiCV.loai == "ghi_chu")
                          .group_by(TraoDoiCV.cong_viec_id)).all())

