"""CRM — API + giao diện. Chạy thử laptop: CHAY.bat  (mở http://127.0.0.1:8100)."""
import asyncio
import logging
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import dang_ky as DK, bao_cao as BC, bao_cao_khach as BCK, bao_cao_nv as BCN, bao_cao_khac as BCX, trang_chu as TC, thong_bao as TB, bao_mat, cai_dat, chia, chien_dich as CD, co_hoi as CH, co_hoi_hl as CHL, config, cong_viec as CV, cong_viec_ct as CVT, cong_viec_ds as CVD, db, du_an as DA, quy_trinh as QT, di_tuyen as DT, luat_nhac as LN, excel_khach as XL, san_pham as SP, don_hang as DH, thanh_toan as TTOAN, bao_gia as BGIA, phap_nhan as PN, hang_loat as HL, hanh_trinh, khach, loc_khach, mac_dinh, thu_hoi, tu_them as TT, cong_noi as CN
from . import quyen as Q
from .models import KENH, CongTy, KhachHang, NguoiDung, NguoiLienQuan, NhatKy, NhomQuyen, ThanhVien, bay_gio

log = logging.getLogger("crm")
TINH = config.GOC / "static"


@asynccontextmanager
async def _vong_doi(_app):
    db.tao_bang()
    with db.phien() as s:
        mac_dinh.bo_sung_luot_2(s)  # 06/12/2026 Lượt 2A: CSDL cũ thêm danh mục + quyền công việc (1 lần)
        mac_dinh.bo_sung_quyen(s)  # 06/12/2026 Lượt 2E: quyền mới (Dự án) cho nhóm mặc định (1 lần / công ty)
    viec = asyncio.create_task(_thu_hoi_dinh_ky()) if thu_hoi.bat_tu_dong() else None
    nhac = asyncio.create_task(_nhac_dinh_ky()) if LN.bat_tu_dong() else None  # 06/12/2026 Lượt 2H
    them = asyncio.create_task(_tu_them_dinh_ky()) if TT.bat_tu_dong() else None  # 07/12/2026 Lượt 3F
    tbao = asyncio.create_task(_thong_bao_dinh_ky()) if TB.bat_tu_dong() else None  # 08/12/2026 Lượt 5F
    yield
    for v in (viec, nhac, them, tbao):
        if v:
            v.cancel()


async def _nhac_dinh_ky():
    """06/12/2026 Lượt 2H: mỗi 10 phút chạy luật nhắc chăm sóc cho công ty có luật bật (mọi giờ). Lỗi chỉ ghi log."""
    while True:
        try:
            await asyncio.to_thread(LN.tu_chay)
        except Exception:
            log.exception("Chạy luật nhắc chăm sóc định kỳ lỗi")
        await asyncio.sleep(LN.CHU_KY_GIAY)


async def _tu_them_dinh_ky():
    """07/12/2026 Lượt 3F: mỗi 10 phút tự thêm khách vào chiến dịch đang bật "Tự động thêm khách". Lỗi chỉ ghi log."""
    while True:
        try:
            await asyncio.to_thread(TT.tu_chay)
        except Exception:
            log.exception("Tự thêm khách định kỳ lỗi")
        await asyncio.sleep(TT.CHU_KY_GIAY)


async def _thong_bao_dinh_ky():
    """08/12/2026 Lượt 5F: mỗi 5 phút báo việc sắp đến hạn (trước 1 giờ) / vừa quá hạn. Lỗi chỉ ghi log."""
    while True:
        try:
            await asyncio.to_thread(TB.tu_chay)
        except Exception:
            log.exception("Quét hạn công việc cho thông báo lỗi")
        await asyncio.sleep(TB.CHU_KY_GIAY)


async def _thu_hoi_dinh_ky():
    """06/12/2026 Lượt 1G: mỗi 5 phút chạy luật thu hồi cho công ty có luật bật (mọi giờ). Lỗi chỉ ghi log, không làm dừng máy chủ."""
    while True:
        try:
            await asyncio.to_thread(thu_hoi.tu_chay)
        except Exception:
            log.exception("Chạy luật thu hồi định kỳ lỗi")
        await asyncio.sleep(thu_hoi.CHU_KY_GIAY)


app = FastAPI(title="CRM", docs_url=None, redoc_url=None, openapi_url=None, lifespan=_vong_doi)

# 10/12/2026 (kiểm thử KT-08): số quá lớn (ví dụ mã nhóm 99999999999999999999) làm CSDL báo lỗi -> trước đây trả 500; nay 400 dễ hiểu.
# Chỉ gom đúng 2 loại lỗi "dữ liệu gửi lên sai / quá lớn"; lỗi khác (lỗi code thật) vẫn là 500 + ghi nhật ký để còn thấy.
from sqlalchemy.exc import DataError  # noqa: E402


@app.exception_handler(ValueError)
async def _loi_gia_tri(request: Request, exc: ValueError):
    """int("abc") / float("x") trên tham số gửi lên (vd ?trang=abc, ?so_dong=abc) -> 400. ValueError khác = lỗi code thật: vẫn 500 + ghi nhật ký."""
    if "invalid literal for int()" in str(exc) or "could not convert string to float" in str(exc):
        return JSONResponse({"detail": "Giá trị gửi lên phải là số."}, status_code=400)
    logging.getLogger("crm").exception("Lỗi giá trị %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Lỗi máy chủ."}, status_code=500)


@app.exception_handler(TypeError)
async def _loi_kieu_du_lieu(request: Request, exc: TypeError):
    """Lưới an toàn 10/12/2026: gửi mảng / đối tượng vào ô đáng lẽ là số / chữ (int([]), "x" in [..] ...) -> 400. TypeError khác = lỗi code thật: vẫn 500."""
    m = str(exc)
    if "int() argument must be" in m or "float() argument must be" in m or "unhashable type" in m:
        return JSONResponse({"detail": "Giá trị gửi lên sai dạng (cần số hoặc chữ)."}, status_code=400)
    logging.getLogger("crm").exception("Lỗi kiểu %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Lỗi máy chủ."}, status_code=500)


@app.exception_handler(DataError)
@app.exception_handler(OverflowError)
async def _loi_du_lieu_sai(request: Request, exc: Exception):
    logging.getLogger("crm").warning("Dữ liệu gửi lên sai / quá lớn %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse({"detail": "Giá trị gửi lên không hợp lệ (quá lớn hoặc sai dạng)."}, status_code=400)



@app.middleware("http")
async def _bao_ve(request: Request, call_next):
    # Chống trang lạ gửi lệnh thay người dùng (CSRF): mọi lệnh ghi phải có tiêu đề X-CRM do app.js tự gắn.
    # 09/12/2026 Lượt 6A: /api/noi/... = phần mềm ngoài (tổng đài, Chatwoot) gửi tới, xác thực bằng mã bí mật trong địa chỉ.
    if request.url.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS") and not request.url.path.startswith("/api/noi/"):
        if request.headers.get("x-crm") != "1":
            return JSONResponse({"detail": "Yêu cầu không hợp lệ."}, status_code=403)
    resp = await call_next(request)
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                                               "frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def phien_db():
    # 05/12/2026: mọi API dùng scope="function" -> GHI XONG (commit) rồi mới trả lời trình duyệt. Mặc định của thư viện là
    # commit SAU khi đã trả lời -> thao tác ngay sau (mở khách vừa tạo, vào trang sau đăng nhập) đôi khi không thấy dữ liệu,
    # và nếu commit hỏng thì người dùng vẫn thấy "thành công" (bắt được khi thử Edge).
    with db.phien() as s:
        yield s


def nguoi(request: Request, s: Session = Depends(phien_db, scope="function")) -> bao_mat.NguoiDangDung:
    return bao_mat.lay_nguoi(request, s)


# ================================================================ đăng nhập
@app.post("/api/dang-nhap")
def dang_nhap(request: Request, response: Response, body: dict = Body(...), s: Session = Depends(phien_db, scope="function")):
    ten = str(body.get("ten_dang_nhap", "")).strip().lower()
    ip = bao_mat.ip_khach(request)
    if bao_mat.bi_khoa(ten, ip):
        raise HTTPException(429, "Sai mật khẩu nhiều lần. Đợi 15 phút rồi thử lại.")
    n = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten))
    # Tên không có thật cũng băm 1 bản giả (KT-04: không để thời gian trả lời lộ tên nào có thật).
    ok = bao_mat.kiem_mat_khau(str(body.get("mat_khau", "")), n.mat_khau if n else bao_mat.bam_gia())
    if not n or not n.dang_dung or not ok:
        bao_mat.ghi_sai(ten, ip)
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu.")
    bao_mat.xoa_sai(ten, ip)
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == n.id, ThanhVien.dang_dung.is_(True))
                  .order_by(ThanhVien.id))
    ma = bao_mat.tao_phien(s, n, tv.cong_ty_id if tv else None)
    # Lần đăng nhập cuối (giờ + IP) hiện ở bảng người dùng.
    n.dang_nhap_cuoi, n.ip_cuoi = bay_gio(), ip
    response.set_cookie(config.TEN_COOKIE, ma, httponly=True, samesite="lax", secure=config.COOKIE_HTTPS or request.headers.get("x-forwarded-proto", "") == "https",  # KT-06: sau Cloudflare (https) luôn có cờ Secure
                        max_age=config.PHIEN_GIO * 3600, path="/")
    khach.ghi_nhat_ky(s, None, "nguoi_dung", n.id, "dang_nhap", cong_ty_id=tv.cong_ty_id if tv else None)
    return {"ok": True}


# ---- 10/12/2026: tự đăng ký (không cần đăng nhập) + Quản trị duyệt
@app.get("/api/dang-ky/cong-ty")
def dk_cong_ty(s: Session = Depends(phien_db, scope="function")):
    return DK.cong_ty_cho_chon(s)


@app.post("/api/dang-ky")
def dk_gui(request: Request, body: dict = Body(...), s: Session = Depends(phien_db, scope="function")):
    return DK.gui(s, bao_mat.ip_khach(request), body)


@app.get("/api/dang-ky")
def dk_ds(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DK.danh_sach(s, nd)


@app.post("/api/dang-ky/{yid}/duyet")
def dk_duyet(yid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DK.duyet(s, nd, yid, body)


@app.post("/api/dang-ky/{yid}/tu-choi")
def dk_tu_choi(yid: int, body: dict = Body(default={}), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DK.tu_choi(s, nd, yid, body)


@app.post("/api/dang-xuat")
def dang_xuat(request: Request, response: Response, s: Session = Depends(phien_db, scope="function")):
    bao_mat.huy_phien(s, request.cookies.get(config.TEN_COOKIE))
    response.delete_cookie(config.TEN_COOKIE, path="/")
    return {"ok": True}


@app.get("/api/toi")
def toi(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    ten_nhom = dict(s.execute(select(NhomQuyen.id, NhomQuyen.ten)).all())
    cts = [{"id": ct.id, "ma": ct.ma, "ten": ct.ten, "nhom_quyen": ten_nhom.get(tv.nhom_quyen_id, "")}
           for tv, ct in s.execute(select(ThanhVien, CongTy).join(CongTy, CongTy.id == ThanhVien.cong_ty_id)
                                   .where(ThanhVien.nguoi_dung_id == nd.nguoi.id, ThanhVien.dang_dung.is_(True)))]
    return {"id": nd.nguoi.id, "ho_ten": nd.nguoi.ho_ten, "ten_dang_nhap": nd.nguoi.ten_dang_nhap,
            "cong_ty_id": nd.thanh_vien.cong_ty_id if nd.thanh_vien else None,
            "nhom_quyen": nd.nhom.ten if nd.nhom else "", "nhom_quyen_id": nd.nhom.id if nd.nhom else None, "admin": nd.la_admin(), "quyen": nd.quyen,
            "bo_phan_id": nd.thanh_vien.bo_phan_id if nd.thanh_vien else None,
            "cong_ty": cts, "version": config.VERSION}


@app.post("/api/chon-cong-ty")
def chon_cong_ty(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    cid = int(body.get("cong_ty_id", 0))
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nd.nguoi.id, ThanhVien.cong_ty_id == cid,
                                          ThanhVien.dang_dung.is_(True)))
    if not tv:
        raise HTTPException(403, "Bạn không làm ở công ty này.")
    nd.phien.cong_ty_id = cid
    s.add(nd.phien)
    return {"ok": True}


@app.post("/api/doi-mat-khau")
def doi_mat_khau(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    if not bao_mat.kiem_mat_khau(str(body.get("mat_khau_cu", "")), nd.nguoi.mat_khau):
        raise HTTPException(400, "Mật khẩu cũ không đúng.")
    bao_mat.kiem_do_manh(body.get("mat_khau_moi"))
    nd.nguoi.mat_khau = bao_mat.bam_mat_khau(body["mat_khau_moi"])
    s.add(nd.nguoi)
    bao_mat.huy_phien_cua(s, nd.nguoi.id, nd.phien.id if nd.phien else None)  # KT-03: đá các phiên khác
    khach.ghi_nhat_ky(s, nd, "nguoi_dung", nd.nguoi.id, "doi_mat_khau")
    return {"ok": True}


# ================================================================ cấu hình (ai cũng đọc được để hiện danh sách chọn)
@app.get("/api/cau-hinh")
def cau_hinh(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    if not nd.thanh_vien:
        raise HTTPException(403, "Bạn chưa thuộc công ty nào.")
    ch = cai_dat.doc_cau_hinh(s, nd)
    ch["kenh"] = list(KENH)
    ch["bang_quyen"] = cai_dat.bang_quyen()
    return ch


@app.post("/api/cai-dat/{ten}")
def tao_danh_muc(ten: str, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_danh_muc(s, nd, ten, body)


@app.put("/api/cai-dat/{ten}/{id_}")
def sua_danh_muc(ten: str, id_: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_danh_muc(s, nd, ten, body, id_)


@app.delete("/api/cai-dat/{ten}/{id_}")
def xoa_danh_muc(ten: str, id_: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.xoa_danh_muc(s, nd, ten, id_)


@app.post("/api/nguoi-dung")
def tao_nguoi_dung(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_nguoi_dung(s, nd, body)


@app.put("/api/nguoi-dung/{nguoi_id}")
def sua_nguoi_dung(nguoi_id: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_nguoi_dung(s, nd, body, nguoi_id)


@app.post("/api/nguoi-dung/{nguoi_id}/nghi-viec")
def nghi_viec(nguoi_id: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    nhan = body.get("nhan_id")
    return cai_dat.cho_nghi_viec(s, nd, nguoi_id, int(nhan) if nhan else None)


@app.get("/api/nguoi-dung/{nguoi_id}/so-khach")
def so_khach_phu_trach(nguoi_id: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    nd.can("quan_ly_nguoi_dung", Q.T, "Nhóm quyền của bạn không xem được người dùng.")
    return {"so_khach": s.scalar(select(func.count()).select_from(KhachHang).where(
        KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.phu_trach_id == nguoi_id, KhachHang.xoa_luc.is_(None)))}


# ================================================================ nhóm quyền (Cài đặt -> Phân quyền)
@app.post("/api/nhom-quyen")
def tao_nhom_quyen(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_nhom_quyen(s, nd, body)


@app.put("/api/nhom-quyen/{id_}")
def sua_nhom_quyen(id_: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_nhom_quyen(s, nd, body, id_)


@app.delete("/api/nhom-quyen/{id_}")
def xoa_nhom_quyen(id_: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.xoa_nhom_quyen(s, nd, id_)


@app.put("/api/cau-hinh-truong")
def cau_hinh_truong(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_cau_hinh_truong(s, nd, body)


@app.put("/api/quy-tac-ma")
def quy_tac_ma(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return cai_dat.luu_quy_tac_ma(s, nd, body)


# ================================================================ khách hàng
@app.get("/api/khach")
def ds_khach(q: str = "", giai_doan_id: int | None = None, phu_trach_id: int | None = None,
             nguon_id: int | None = None, nhom_id: int | None = None, hop_cho: bool = False, cua_toi: bool = False,
             trang: int = 1, so_dong: int = 50, sap_xep: str = "moi", tg: str = "", tg_truong: str = "", tu: str = "",
             den: str = "", nhanh: str = "", dk: str = "", cach: str = "va", nd=Depends(nguoi),
             s: Session = Depends(phien_db, scope="function")):
    return khach.danh_sach(s, nd, q, giai_doan_id, phu_trach_id, nguon_id, nhom_id, hop_cho, cua_toi, trang,
                           so_dong, sap_xep, {"tg": tg, "tg_truong": tg_truong, "tu": tu, "den": den, "nhanh": nhanh,
                                              "dk": dk, "cach": cach})


# 05/12/2026 Lượt 1B: bộ lọc đã lưu + cài đặt riêng từng người (cột danh sách khách).
@app.get("/api/bo-loc")
def ds_bo_loc(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return loc_khach.ds_bo_loc(s, nd)


@app.post("/api/bo-loc")
def tao_bo_loc(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return loc_khach.luu_bo_loc(s, nd, body)


@app.put("/api/bo-loc/{bid}")
def sua_bo_loc(bid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return loc_khach.luu_bo_loc(s, nd, body, bid)


@app.delete("/api/bo-loc/{bid}")
def xoa_bo_loc(bid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    loc_khach.xoa_bo_loc(s, nd, bid)
    return {"ok": True}


@app.get("/api/cai-dat-rieng/{khoa}")
def doc_cai_dat_rieng(khoa: str, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return loc_khach.doc_cai_dat(s, nd, khoa)


@app.put("/api/cai-dat-rieng/{khoa}")
def luu_cai_dat_rieng(khoa: str, body: dict = Body(...), nd=Depends(nguoi),
                      s: Session = Depends(phien_db, scope="function")):
    return loc_khach.luu_cai_dat(s, nd, khoa, body.get("gia_tri"))


@app.post("/api/khach")
def tao_khach(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.tao_khach(s, nd, body)
    return khach.khach_dict(k, day_du=True)


@app.get("/api/khach/kiem-sdt")
def kiem_sdt(sdt: str, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """Gõ SĐT ở form thêm khách -> báo ngay nếu đã có (không lộ tên khách người khác phụ trách)."""
    try:
        so = khach.sdt_lib.chuan_hoa(sdt)
    except ValueError as e:
        return {"hop_le": False, "loi": str(e)}
    k = khach.tim_theo_sdt(s, nd.cong_ty_id, so) if so else None
    if not k:
        return {"hop_le": True, "trung": None}
    xem = khach._co_the_xem(s, nd, k)
    ng = s.get(NguoiDung, k.phu_trach_id) if k.phu_trach_id else None
    return {"hop_le": True, "trung": {"khach_id": k.id if xem else None, "ma_kh": k.ma_kh,
                                       "ten": k.ten if xem else None, "phu_trach": ng.ho_ten if ng else None}}


@app.get("/api/khach/kiem-trung")
def kiem_trung(sdt: str = "", email: str = "", mst: str = "", tru_id: int | None = None, nd=Depends(nguoi),
               s: Session = Depends(phien_db, scope="function")):
    """05/12/2026 Lượt 1: gõ SĐT / email / MST (khách hoặc người liên hệ) ở form -> báo ngay nếu trùng khách khác."""
    try:
        so = khach.sdt_lib.chuan_hoa(sdt) if sdt.strip() else None
    except ValueError as e:
        return {"hop_le": False, "loi": str(e)}
    tr = khach.tim_trung(s, nd.cong_ty_id, so, email.strip(), mst.strip(), tru_id=tru_id)
    if not tr:
        return {"hop_le": True, "trung": None}
    k, ly_do = tr
    xem = khach._co_the_xem(s, nd, k)
    ng = s.get(NguoiDung, k.phu_trach_id) if k.phu_trach_id else None
    return {"hop_le": True, "trung": {"ly_do": ly_do, "khach_id": k.id if xem else None, "ma_kh": k.ma_kh,
                                       "ten": k.ten if xem else None, "phu_trach": ng.ho_ten if ng else None}}


# 06/12/2026 Lượt 1F: nhập / xuất Excel (app/excel_khach.py).
_KIEU_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _tep_tai(noi_dung: bytes, ten: str) -> Response:
    return Response(noi_dung, media_type=_KIEU_XLSX, headers={"Content-Disposition": f'attachment; filename="{ten}"'})


def _doc_upload(tep: UploadFile) -> bytes:
    b = tep.file.read(XL.TOI_DA_BYTE + 1)
    if len(b) > XL.TOI_DA_BYTE:
        raise HTTPException(400, "Tệp quá 5 MB — chia nhỏ tệp rồi nhập từng phần.")
    return b


@app.get("/api/khach/nhap/mau")
def nhap_mau(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _tep_tai(XL.tep_mau(s, nd), "mau_nhap_khach_hang.xlsx")


@app.post("/api/khach/nhap/xem-truoc")
def nhap_xem_truoc(tep: UploadFile = File(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return XL.xem_truoc(s, nd, _doc_upload(tep), tep.filename or "")


@app.post("/api/khach/nhap")
def nhap_khach(tep: UploadFile = File(...), ghi_de: bool = Form(False), chay_thu: bool = Form(True), nd=Depends(nguoi),
               s: Session = Depends(phien_db, scope="function")):
    """chay_thu mặc định BẬT: phải gửi chay_thu=false mới ghi thật."""
    return XL.nhap(s, nd, _doc_upload(tep), tep.filename or "", ghi_de, chay_thu)


@app.get("/api/khach/xuat")
def xuat_khach(cot: str = "", q: str = "", giai_doan_id: int | None = None, phu_trach_id: int | None = None,
               nguon_id: int | None = None, nhom_id: int | None = None, hop_cho: bool = False, cua_toi: bool = False,
               sap_xep: str = "moi", tg: str = "", tg_truong: str = "", tu: str = "", den: str = "", nhanh: str = "",
               dk: str = "", cach: str = "va", ids: str = "", nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    loc = {"q": q, "giai_doan_id": giai_doan_id, "phu_trach_id": phu_trach_id, "nguon_id": nguon_id, "nhom_id": nhom_id,
           "hop_cho": hop_cho, "cua_toi": cua_toi, "sap_xep": sap_xep, "tg": tg, "tg_truong": tg_truong, "tu": tu, "den": den,
           "nhanh": nhanh, "dk": dk, "cach": cach, "ids": ids}
    noi_dung, _ = XL.xuat(s, nd, [c for c in cot.split(",") if c], loc)
    return _tep_tai(noi_dung, XL.ten_tep_xuat())


def _chi_tiet(s: Session, nd, k: KhachHang) -> dict:
    d = khach.khach_dict(k, day_du=True)
    d["nguon_ids"] = khach.nguon_cua(s, k.id)
    d["lien_he"] = khach.lien_he_cua(s, k.id)
    if k.gioi_thieu_khach_id:
        g = s.get(KhachHang, k.gioi_thieu_khach_id)
        xem = bool(g) and khach._co_the_xem(s, nd, g)
        d["gioi_thieu_khach"] = {"id": g.id if xem else None, "ma_kh": g.ma_kh, "ten": g.ten if xem else None} if g else None
    d["lien_quan"] = list(s.scalars(select(NguoiLienQuan.nguoi_dung_id).where(NguoiLienQuan.khach_id == k.id)))
    d["sua_duoc"] = khach._sua_duoc(s, nd, k)
    # 05/12/2026 Lượt 1C: % hồ sơ + số khách do khách này giới thiệu (chỉ đếm khách người này được xem).
    d["hoan_thien"] = khach.hoan_thien(s, k, d["nguon_ids"])
    d["so_cong_viec"] = CV.so_viec_cua_khach(s, nd, k.id)  # 06/12/2026 Lượt 2A
    if nd.co("co_hoi", "truy_cap"):  # 07/12/2026 Lượt 3D: số cơ hội (mình được xem) của khách
        d["so_co_hoi"] = s.scalar(select(func.count()).select_from(CH.CoHoi).where(*CH.dieu_kien_loc(s, nd, {"khach_id": k.id})))
    d["so_gioi_thieu"] = s.scalar(select(func.count()).select_from(KhachHang).where(
        KhachHang.gioi_thieu_khach_id == k.id, *khach.dieu_kien_xem(s, nd)))
    if nd.co("don_hang"):  # 08/12/2026 Lượt 4C: số đơn / giá trị / đã thu / mua gần nhất (đơn Đã duyệt + Hoàn thành)
        d["ban_hang"] = TTOAN.so_lieu_khach(s, k.cong_ty_id, k.id)
        d["so_don_hang"] = s.scalar(select(func.count()).select_from(DH.DonHang).where(*DH.dieu_kien_loc(s, nd, {"khach_id": k.id})))  # 4E: tab trang khách
    if nd.co("bao_gia"):
        d["so_bao_gia"] = s.scalar(select(func.count()).select_from(BGIA.BaoGia).where(*BGIA.dieu_kien_xem(s, nd), BGIA.BaoGia.khach_id == k.id))
    return d


@app.get("/api/khach/{kid}")
def xem_khach(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _chi_tiet(s, nd, khach.lay_khach(s, nd, kid))


@app.put("/api/khach/{kid}")
def sua_khach(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    ra = khach.sua_khach(s, nd, k, body)
    if ra.id != k.id:
        # Hộp chờ đã gộp vào khách cũ có cùng SĐT; người này có thể không được xem khách đó.
        s.flush()
        return {"gop_vao": ra.id if khach._co_the_xem(s, nd, ra) else None, "ma_kh": ra.ma_kh}
    return _chi_tiet(s, nd, ra)


@app.post("/api/khach/{kid}/giai-doan")
def doi_giai_doan(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.doi_giai_doan(s, nd, khach.lay_khach(s, nd, kid), int(body.get("giai_doan_id", 0)), body.get("ly_do", ""))
    return _chi_tiet(s, nd, k)


@app.post("/api/khach/{kid}/phu-trach")
def doi_phu_trach(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.doi_phu_trach(s, nd, khach.lay_khach(s, nd, kid), int(body.get("nguoi_dung_id", 0)))
    s.flush()
    return _chi_tiet(s, nd, k) if khach._co_the_xem(s, nd, k) else {"ok": True}


@app.post("/api/khach/{kid}/lien-quan")
def lien_quan(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    khach.them_lien_quan(s, nd, k, int(body.get("nguoi_dung_id", 0)), bo=bool(body.get("bo")))
    s.flush()
    return _chi_tiet(s, nd, k)


@app.post("/api/khach/{kid}/kenh")
def them_kenh(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    khach.can_sua(s, nd, k)
    khach.them_ma_kenh(s, nd, k, body.get("kenh"), body.get("ma"), body.get("ten_hien_thi", ""))
    s.flush()
    s.refresh(k)
    return _chi_tiet(s, nd, k)


@app.delete("/api/khach/{kid}")
def xoa_khach(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    khach.xoa_khach(s, nd, khach.lay_khach(s, nd, kid))
    return {"ok": True}


@app.post("/api/khach/{kid}/khoi-phuc")
def khoi_phuc(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    khach.khoi_phuc_khach(s, nd, khach.lay_khach(s, nd, kid, ca_thung_rac=True))
    return {"ok": True}


@app.get("/api/thung-rac")
def thung_rac(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    nd.can("xoa_han_khach", Q.T, "Nhóm quyền của bạn không xem được thùng rác.")
    ds = s.scalars(select(KhachHang).where(KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.xoa_luc.is_not(None))
                   .order_by(KhachHang.xoa_luc.desc()).limit(500)).all()
    return [khach.khach_dict(k, day_du=True) for k in ds]


@app.post("/api/khach/{kid}/gop")
def gop(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    giu = khach.lay_khach(s, nd, kid)
    bo = khach.lay_khach(s, nd, int(body.get("bo_id", 0)))
    khach.gop_khach(s, nd, giu, bo, chon=body.get("chon"))
    s.flush()
    s.refresh(giu)
    return _chi_tiet(s, nd, giu)


@app.post("/api/khach/hang-loat")
def hang_loat(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    # 05/12/2026 Lượt 1D: lưu lô để hoàn tác trong 24 giờ (app/hang_loat.py).
    try:
        ids = [int(i) for i in body.get("ids", [])]
    except (TypeError, ValueError):
        raise HTTPException(400, "Danh sách khách không hợp lệ.")
    return HL.lam(s, nd, ids, body.get("hanh_dong", ""), body.get("gia_tri"))


# ================================================================ 06/12/2026 Lượt 2A: công việc
@app.get("/api/cong-viec")
def ds_cong_viec(request: Request, nhom: str = "", trang: int = 1, so_dong: int = 50, nd=Depends(nguoi),
                 s: Session = Depends(phien_db, scope="function")):
    # 06/12/2026 Lượt 2C: mọi bộ lọc Timeline qua tham số URL (q, cua_toi, tg, ma, loai_id, khach_*…); nhom = qua_han / hom_nay / sap_toi / hoan_thanh
    loc = dict(request.query_params)
    if loc.get("khach_id"):  # tab Công việc ở trang khách: khách phải xem được (không thì 404 như trang khách)
        try:
            khach.lay_khach(s, nd, int(loc["khach_id"]))
        except ValueError:
            raise HTTPException(400, "Khách hàng không hợp lệ.")
    return CVD.danh_sach(s, nd, loc, nhom, trang, so_dong)


@app.get("/api/cong-viec/timeline")
def timeline_cong_viec(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVD.timeline(s, nd, dict(request.query_params))


@app.get("/api/cong-viec/lich")
def lich_cong_viec(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVD.lich(s, nd, dict(request.query_params))  # 06/12/2026 Lượt 2D: lịch Tháng / Tuần / Ngày / Danh sách


@app.get("/api/cong-viec/tong-quan")
def tong_quan_cong_viec(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVD.tong_quan(s, nd)


@app.post("/api/cong-viec")
def tao_cong_viec(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    cv = CV.tao(s, nd, body)
    s.flush()
    return CV.cv_dict(s, nd, cv, day_du=True)


@app.get("/api/cong-viec/{cid}")
def xem_cong_viec(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVT.chi_tiet(s, nd, CV.lay(s, nd, cid))  # 06/12/2026 Lượt 2B: kèm nút trạng thái, việc con, liên quan, tệp


@app.put("/api/cong-viec/{cid}")
def sua_cong_viec(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    cv = CV.sua(s, nd, CV.lay(s, nd, cid), body)
    return CV.cv_dict(s, nd, cv, day_du=True)


# 06/12/2026 Lượt 2B: trạng thái, trao đổi, nhật ký, việc liên quan, tệp đính kèm
@app.post("/api/cong-viec/{cid}/trang-thai")
def trang_thai_cong_viec(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    cv = CVT.doi_trang_thai(s, nd, CV.lay(s, nd, cid), body.get("trang_thai"), body.get("sao"), body.get("ly_do") or "")
    s.flush()
    return CVT.chi_tiet(s, nd, cv)


@app.get("/api/cong-viec/{cid}/trao-doi")
def ds_trao_doi_cv(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVT.ds_trao_doi(s, CV.lay(s, nd, cid))


@app.post("/api/cong-viec/{cid}/trao-doi")
def them_trao_doi_cv(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    td = CVT.them_trao_doi(s, nd, CV.lay(s, nd, cid), body.get("noi_dung"), body.get("nhac"))
    return {"id": td.id}


@app.get("/api/cong-viec/{cid}/nhat-ky")
def nhat_ky_cv(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CVT.ds_nhat_ky(s, CV.lay(s, nd, cid))


@app.post("/api/cong-viec/{cid}/lien-ket")
def lien_ket_cv(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CVT.lien_ket(s, nd, CV.lay(s, nd, cid), body.get("cong_viec_id"), bool(body.get("bo")))
    return {"ok": True}


@app.post("/api/cong-viec/{cid}/tep")
def them_tep_cv(cid: int, tep: UploadFile = File(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    b = tep.file.read(CVT.TOI_DA_BYTE + 1)
    t = CVT.them_tep(s, nd, CV.lay(s, nd, cid), tep.filename or "", b)
    return {"id": t.id, "ten": t.ten}


@app.get("/api/cong-viec/{cid}/tep/{tid}")
def tai_tep_cv(cid: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t, duong = CVT.lay_tep(s, CV.lay(s, nd, cid), tid)
    # Luôn tải về (attachment + octet-stream): không mở thẳng trong trình duyệt để tránh tệp chứa mã chạy trong CRM.
    return FileResponse(duong, media_type="application/octet-stream", filename=t.ten,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


@app.delete("/api/cong-viec/{cid}/tep/{tid}")
def xoa_tep_cv(cid: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CVT.xoa_tep(s, nd, CV.lay(s, nd, cid), tid)
    return {"ok": True}


@app.delete("/api/cong-viec/{cid}")
def xoa_cong_viec(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CV.xoa(s, nd, CV.lay(s, nd, cid))
    return {"ok": True}


@app.get("/api/thu-hoi")
def xem_thu_hoi(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return thu_hoi.xem(s, nd)


@app.put("/api/thu-hoi")
def luu_thu_hoi(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return thu_hoi.luu(s, nd, body)


@app.post("/api/thu-hoi/chay")
def chay_thu_hoi(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """chay_thu mặc định BẬT (chỉ xem trước); phải gửi chay_thu=false mới thu hồi thật."""
    return thu_hoi.chay_bang_tay(s, nd, body.get("chay_thu", True) is not False)


@app.get("/api/hanh-trinh")
def xem_hanh_trinh(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return hanh_trinh.xem(s, nd)


@app.put("/api/hanh-trinh")
def luu_hanh_trinh(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return hanh_trinh.luu(s, nd, body)


@app.get("/api/hang-loat")
def ds_hang_loat(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return HL.ds_lo(s, nd)


@app.post("/api/hang-loat/{lo_id}/hoan-tac")
def hoan_tac_hang_loat(lo_id: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return HL.hoan_tac(s, nd, lo_id)


@app.get("/api/khach/{kid}/trao-doi")
def ds_trao_doi(kid: int, nguoi_dung_id: int | None = None, loai: str = "", nd=Depends(nguoi),
                s: Session = Depends(phien_db, scope="function")):
    # 05/12/2026 Lượt 1C: đã ghim lên đầu; lọc theo người viết (0 = Hệ thống) / loại; trả người được @nhắc.
    k = khach.lay_khach(s, nd, kid)
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "loai": t.loai, "noi_dung": t.noi_dung, "nguoi": ten.get(t.nguoi_dung_id, "Hệ thống"),
             "nguoi_dung_id": t.nguoi_dung_id, "tao_luc": khach._iso(t.tao_luc),
             "ghim": t.ghim_luc is not None, "ghim_boi": ten.get(t.ghim_boi_id) if t.ghim_boi_id else None,
             "nhac": [{"id": i, "ten": ten.get(i, "?")} for i in (t.nhac or [])], "ket_qua_goi": t.ket_qua_goi}
            for t in khach.ds_trao_doi(s, k, nguoi_dung_id, loai)]


@app.post("/api/khach/{kid}/trao-doi")
def them_trao_doi(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    t = khach.them_trao_doi(s, nd, k, body.get("noi_dung", ""), body.get("loai", "ghi_chu"), body.get("nhac"), body.get("ket_qua_goi"))
    s.flush()
    return {"id": t.id}


@app.post("/api/khach/{kid}/trao-doi/{tid}/ghim")
def ghim_trao_doi(kid: int, tid: int, body: dict = Body(...), nd=Depends(nguoi),
                  s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    t = khach.ghim_trao_doi(s, nd, k, tid, bool(body.get("ghim")))
    return {"id": t.id, "ghim": t.ghim_luc is not None}


@app.get("/api/khach/{kid}/gioi-thieu")
def ds_gioi_thieu(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """05/12/2026 Lượt 1C: khách do khách này giới thiệu. Chỉ trả khách người này được xem + số khách còn lại (không lộ tên)."""
    k = khach.lay_khach(s, nd, kid)
    xem = s.scalars(select(KhachHang).where(KhachHang.gioi_thieu_khach_id == k.id, *khach.dieu_kien_xem(s, nd))
                    .order_by(KhachHang.tao_luc.desc()).limit(500)).all()
    tong = s.scalar(select(func.count()).select_from(KhachHang).where(
        KhachHang.gioi_thieu_khach_id == k.id, KhachHang.xoa_luc.is_(None), KhachHang.cong_ty_id == k.cong_ty_id))
    return {"khach": [khach.khach_dict(x) for x in xem], "so_khong_xem": max(0, tong - len(xem))}


@app.get("/api/khach/{kid}/nhat-ky")
def nhat_ky(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    k = khach.lay_khach(s, nd, kid)
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"hanh_dong": n.hanh_dong, "truoc": n.truoc, "sau": n.sau, "nguoi": ten.get(n.nguoi_dung_id, "Hệ thống"),
             "luc": khach._iso(n.luc)}
            for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "khach", NhatKy.doi_tuong_id == k.id,
                                                    NhatKy.cong_ty_id == k.cong_ty_id)
                               .order_by(NhatKy.luc.desc()).limit(300))]


# 06/12/2026 Lượt 2E: dự án
@app.get("/api/du-an")
def ds_du_an(q: str = "", thu_muc_id: str = "", gon: bool = False, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DA.ds_gon(s, nd) if gon else DA.danh_sach(s, nd, q, thu_muc_id)


@app.post("/api/du-an")
def tao_du_an(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    da = DA.tao(s, nd, body)
    return DA.da_dict(s, nd, da, day_du=True)


@app.get("/api/du-an/{did}")
def xem_du_an(did: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DA.da_dict(s, nd, DA.lay(s, nd, did), day_du=True)


@app.put("/api/du-an/{did}")
def sua_du_an(did: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DA.da_dict(s, nd, DA.sua(s, nd, DA.lay(s, nd, did), body), day_du=True)


@app.delete("/api/du-an/{did}")
def xoa_du_an(did: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    DA.xoa(s, nd, DA.lay(s, nd, did))
    return {"ok": True}


@app.post("/api/thu-muc-du-an")
def tao_thu_muc_du_an(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t = DA.luu_thu_muc(s, nd, body)
    return {"id": t.id, "ten": t.ten}


@app.put("/api/thu-muc-du-an/{tid}")
def sua_thu_muc_du_an(tid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t = DA.luu_thu_muc(s, nd, body, tid)
    return {"id": t.id, "ten": t.ten}


@app.delete("/api/thu-muc-du-an/{tid}")
def xoa_thu_muc_du_an(tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    DA.xoa_thu_muc(s, nd, tid)
    return {"ok": True}


@app.post("/api/du-an/{did}/tep")
def them_tep_du_an(did: int, tep: UploadFile = File(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t = DA.them_tep(s, nd, DA.lay(s, nd, did), tep.filename or "", tep.file.read(CVT.TOI_DA_BYTE + 1))
    return {"id": t.id, "ten": t.ten}


@app.get("/api/du-an/{did}/tep/{tid}")
def tai_tep_du_an(did: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t, duong = DA.lay_tep(s, DA.lay(s, nd, did), tid)
    return FileResponse(duong, media_type="application/octet-stream", filename=t.ten,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


@app.delete("/api/du-an/{did}/tep/{tid}")
def xoa_tep_du_an(did: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    DA.xoa_tep(s, nd, DA.lay(s, nd, did), tid)
    return {"ok": True}


# 06/12/2026 Lượt 2F: quy trình mẫu
@app.get("/api/quy-trinh-mau")
def ds_quy_trinh(ca_an: bool = False, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return QT.danh_sach(s, nd, ca_an)


@app.post("/api/quy-trinh-mau")
def tao_quy_trinh(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return QT.qt_dict(s, nd, QT.luu(s, nd, body))


@app.get("/api/quy-trinh-mau/{qid}")
def xem_quy_trinh(qid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return QT.qt_dict(s, nd, QT.lay(s, nd, qid), goi_y=True)


@app.put("/api/quy-trinh-mau/{qid}")
def sua_quy_trinh(qid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return QT.qt_dict(s, nd, QT.luu(s, nd, body, QT.lay(s, nd, qid)))


@app.delete("/api/quy-trinh-mau/{qid}")
def xoa_quy_trinh(qid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    QT.xoa(s, nd, QT.lay(s, nd, qid))
    return {"ok": True}


@app.post("/api/quy-trinh-mau/{qid}/ap")
def ap_quy_trinh(qid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    cha, con = QT.ap(s, nd, QT.lay(s, nd, qid), body)
    return {"id": cha.id, "ma": cha.ma, "con": con}


# 06/12/2026 Lượt 2G: lịch đi tuyến
@app.post("/api/di-tuyen")
def tao_di_tuyen(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    if body.get("chay_thu"):
        return DT.chay_thu(s, nd, body)
    lt = DT.tao(s, nd, body)
    return {"id": lt.id, "so_viec": lt.so_viec}


@app.get("/api/di-tuyen")
def ds_di_tuyen(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DT.danh_sach(s, nd)


@app.get("/api/di-tuyen/{lid}")
def xem_di_tuyen(lid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DT.lt_dict(s, nd, DT.lay(s, nd, lid))


@app.post("/api/di-tuyen/{lid}/huy")
def huy_di_tuyen(lid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return {"so_huy": DT.huy(s, nd, DT.lay(s, nd, lid))}


# 06/12/2026 Lượt 2H: luật nhắc chăm sóc
@app.get("/api/luat-nhac")
def xem_luat_nhac(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return LN.xem(s, nd)


@app.post("/api/luat-nhac")
def tao_luat_nhac(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return LN._luat_dict(LN.luu(s, nd, body))


@app.put("/api/luat-nhac/{lid}")
def sua_luat_nhac(lid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    l = LN.lay(s, nd, lid)
    if set(body) == {"bat"}:  # công tắc bật / tắt ở danh sách
        return LN._luat_dict(LN.bat_tat(s, nd, l, bool(body["bat"])))
    return LN._luat_dict(LN.luu(s, nd, body, l))


@app.delete("/api/luat-nhac/{lid}")
def xoa_luat_nhac(lid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    LN.xoa(s, nd, LN.lay(s, nd, lid))
    return {"ok": True}


@app.post("/api/luat-nhac/chay")
def chay_luat_nhac(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """chay_thu mặc định BẬT (chỉ xem trước); phải gửi chay_thu=false mới tạo việc thật."""
    try:
        lid = int(body["luat_id"]) if body.get("luat_id") else None
    except (TypeError, ValueError):
        raise HTTPException(400, "Luật không hợp lệ.")
    return LN.chay_bang_tay(s, nd, body.get("chay_thu", True) is not False, lid)


# 07/12/2026 Lượt 3A: chiến dịch
@app.get("/api/chien-dich")
def ds_chien_dich(q: str = "", tao_boi_id: int | None = None, da_xoa: bool = False, tg: str = "", tu: str = "", den: str = "",
                  sap_xep: str = "moi", gon: bool = False, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CD.ds_gon(s, nd) if gon else CD.danh_sach(s, nd, q, tao_boi_id, da_xoa, tg, tu, den, sap_xep)


@app.post("/api/tu-them/chay-thu")
def chay_thu_tu_them(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3F: đếm + liệt kê khách sẽ được tự thêm (không ghi gì)."""
    return TT.chay_thu(s, nd, body)


@app.post("/api/chien-dich/{cid}/tu-them/chay")
def chay_ngay_tu_them(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TT.chay_ngay(s, nd, CD.lay(s, nd, cid))


@app.get("/api/luat-mqh")
def xem_luat_mqh(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TT.doc_luat_mqh(s, nd)


@app.put("/api/luat-mqh")
def luu_luat_mqh(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TT.luu_luat_mqh(s, nd, body)


@app.post("/api/chien-dich/{cid}/sao-chep")
def sao_chep_chien_dich(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3E: chép cài đặt + các bước (+ cơ hội đang mở nếu tích "Lấy cơ hội")."""
    cd, so = CHL.sao_chep(s, nd, CD.lay(s, nd, cid, ca_da_xoa=True), body)
    return dict(CD.cd_dict(s, nd, cd, day_du=True), so_co_hoi_chep=so)


@app.get("/api/chien-dich/{cid}/khach")
def khach_chien_dich(cid: int, request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3E: tab Khách hàng của chiến dịch."""
    return CHL.ds_khach(s, nd, CD.lay(s, nd, cid, ca_da_xoa=True), dict(request.query_params))


@app.post("/api/co-hoi/hang-loat-viec")
def viec_co_hoi_hang_loat(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3E: chuyển người phụ trách / đổi bước / sao chép / xoá / thêm công việc cho nhiều cơ hội."""
    return CHL.lam(s, nd, body)


@app.post("/api/chien-dich")
def tao_chien_dich(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CD.cd_dict(s, nd, CD.tao(s, nd, body), day_du=True)


@app.get("/api/chien-dich/{cid}")
def xem_chien_dich(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CD.cd_dict(s, nd, CD.lay(s, nd, cid, ca_da_xoa=True), day_du=True)


@app.put("/api/chien-dich/{cid}")
def sua_chien_dich(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CD.cd_dict(s, nd, CD.sua(s, nd, CD.lay(s, nd, cid), body), day_du=True)


@app.delete("/api/chien-dich/{cid}")
def xoa_chien_dich(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CD.xoa(s, nd, CD.lay(s, nd, cid))
    return {"ok": True}


@app.post("/api/chien-dich/{cid}/khoi-phuc")
def khoi_phuc_chien_dich(cid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CD.khoi_phuc(s, nd, CD.lay(s, nd, cid, ca_da_xoa=True))
    return {"ok": True}


# 07/12/2026 Lượt 3B: cơ hội
@app.get("/api/chien-dich/{cid}/kanban")
def kanban_chien_dich(cid: int, request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CH.kanban(s, nd, CD.lay(s, nd, cid, ca_da_xoa=True), dict(request.query_params))


@app.get("/api/co-hoi")
def ds_co_hoi(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CH.danh_sach(s, nd, dict(request.query_params))


@app.post("/api/co-hoi")
def tao_co_hoi(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    ch = CH.tao(s, nd, body)
    return CH.ch_dict(nd, ch, s.get(CD.ChienDich, ch.chien_dich_id), day_du=True)


def _ch_day_du(s, nd, ch):
    cd = s.get(CD.ChienDich, ch.chien_dich_id)
    d = CH.ch_dict(nd, ch, cd, CH._khach_gon(s, {ch.khach_id}).get(ch.khach_id), day_du=True)
    d["chien_dich"] = {"id": cd.id, "ma": cd.ma, "ten": cd.ten, "buoc": cd.buoc, "da_xoa": cd.xoa_luc is not None}
    d["ly_do"] = [{"id": x.id, "ten": x.ten} for x in CH.ly_do_dung(s, cd)]
    d["tham_gia"] = CD.nguoi_tham_gia(s, cd)
    d["lien_he"] = khach.lien_he_cua(s, ch.khach_id) if not d["an"] else []
    d["tep"] = CH.ds_tep(s, ch)  # 08/12/2026 Lượt 3G
    return d


@app.post("/api/co-hoi/{hid}/tep")
def them_tep_co_hoi(hid: int, tep: UploadFile = File(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t = CH.them_tep(s, nd, CH.lay(s, nd, hid), tep.filename or "", tep.file.read(CVT.TOI_DA_BYTE + 1))
    return {"id": t.id, "ten": t.ten}


@app.get("/api/co-hoi/{hid}/tep/{tid}")
def tai_tep_co_hoi(hid: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    t, duong = CH.lay_tep(s, CH.lay(s, nd, hid), tid)
    return FileResponse(duong, media_type="application/octet-stream", filename=t.ten,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


@app.delete("/api/co-hoi/{hid}/tep/{tid}")
def xoa_tep_co_hoi(hid: int, tid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CH.xoa_tep(s, nd, CH.lay(s, nd, hid), tid)
    return {"ok": True}


@app.post("/api/co-hoi/khach-ids")
def khach_cua_co_hoi(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """08/12/2026 Lượt 3G: khách của các cơ hội đã chọn (để tải Excel / chỉ định nhóm khách hàng loạt)."""
    return {"khach_ids": CH.khach_cua(s, nd, body.get("ids"))}


@app.get("/api/co-hoi/{hid}")
def xem_co_hoi(hid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _ch_day_du(s, nd, CH.lay(s, nd, hid))


@app.put("/api/co-hoi/{hid}")
def sua_co_hoi(hid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _ch_day_du(s, nd, CH.sua(s, nd, CH.lay(s, nd, hid), body))


@app.post("/api/co-hoi/{hid}/ket-qua")
def ket_qua_co_hoi(hid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _ch_day_du(s, nd, CH.ket_qua(s, nd, CH.lay(s, nd, hid), body))


@app.post("/api/co-hoi/hang-loat")
def them_co_hoi_hang_loat(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3D: thêm cơ hội cho nhiều khách đã chọn ở danh sách khách."""
    return CH.hang_loat(s, nd, body)


@app.post("/api/co-hoi/{hid}/nhan")
def nhan_co_hoi(hid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3C: tự nhận cơ hội ở "Chưa có" (có thời gian chờ của chiến dịch)."""
    return _ch_day_du(s, nd, chia.nhan(s, nd, CH.lay(s, nd, hid)))


@app.post("/api/chien-dich/{cid}/tron")
def tron_co_hoi(cid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    """07/12/2026 Lượt 3C: quản lý chia đều cơ hội "Chưa có" cho người được chọn (chay_thu=true: chỉ tính, không ghi)."""
    return chia.tron(s, nd, CD.lay(s, nd, cid), body)


@app.delete("/api/co-hoi/{hid}")
def xoa_co_hoi(hid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    CH.xoa(s, nd, CH.lay(s, nd, hid))
    return {"ok": True}


@app.get("/api/co-hoi/{hid}/trao-doi")
def ds_trao_doi_co_hoi(hid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CH.ds_trao_doi(s, CH.lay(s, nd, hid))


@app.post("/api/co-hoi/{hid}/trao-doi")
def them_trao_doi_co_hoi(hid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return {"id": CH.them_trao_doi(s, nd, CH.lay(s, nd, hid), body.get("noi_dung", "")).id}


@app.get("/api/co-hoi/{hid}/nhat-ky")
def nhat_ky_co_hoi(hid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CH.nhat_ky(s, CH.lay(s, nd, hid))


@app.get("/api/suc-khoe")
def suc_khoe():
    return {"ok": True, "version": config.VERSION, "luc": datetime.now(timezone.utc).isoformat()}


# ================================================================ 08/12/2026 Lượt 4A: sản phẩm
@app.get("/api/san-pham")
def ds_san_pham(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return SP.danh_sach(s, nd, dict(request.query_params))


@app.post("/api/san-pham")
def tao_san_pham(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return SP.sp_dict(nd, SP.tao(s, nd, body))


@app.get("/api/san-pham/mau-nhap")
def mau_nhap_san_pham(nd=Depends(nguoi)):
    nd.can("san_pham", Q.TH, "Nhóm quyền của bạn không được thêm sản phẩm.")
    return _tep_tai(SP.tep_mau(nd), "mau_nhap_san_pham.xlsx")


@app.post("/api/san-pham/nhap")
def nhap_san_pham(tep: UploadFile = File(...), chay_thu: bool = Form(True), them_danh_muc: bool = Form(False), cap_nhat: bool = Form(False),
                  nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return SP.nhap(s, nd, _doc_upload(tep), tep.filename or "", chay_thu, them_danh_muc, cap_nhat)


@app.get("/api/san-pham/xuat")
def xuat_san_pham(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    noi_dung, _ = SP.xuat(s, nd, dict(request.query_params))
    return _tep_tai(noi_dung, f"san_pham_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx")


@app.get("/api/san-pham/{sid}")
def xem_san_pham(sid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return SP.sp_dict(nd, SP.lay(s, nd, sid, ca_da_xoa=True))


@app.put("/api/san-pham/{sid}")
def sua_san_pham(sid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return SP.sp_dict(nd, SP.sua(s, nd, SP.lay(s, nd, sid), body))


@app.delete("/api/san-pham/{sid}")
def xoa_san_pham(sid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    SP.xoa(s, nd, SP.lay(s, nd, sid))
    return {"ok": True}


@app.post("/api/san-pham/{sid}/khoi-phuc")
def khoi_phuc_san_pham(sid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    sp = SP.lay(s, nd, sid, ca_da_xoa=True)
    SP.khoi_phuc(s, nd, sp)
    return SP.sp_dict(nd, sp)


@app.post("/api/san-pham/{sid}/anh")
def anh_san_pham(sid: int, tep: UploadFile = File(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    sp = SP.lay(s, nd, sid)
    SP.them_anh(s, nd, sp, tep.filename or "", tep.file.read(CVT.TOI_DA_BYTE + 1))
    return SP.sp_dict(nd, sp)


@app.get("/api/san-pham/{sid}/anh")
def xem_anh_san_pham(sid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    sp = SP.lay(s, nd, sid, ca_da_xoa=True)
    duong, loai = SP.duong_anh(sp)
    return FileResponse(duong, media_type=loai, headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=300"})


@app.delete("/api/san-pham/{sid}/anh")
def xoa_anh_san_pham(sid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    sp = SP.lay(s, nd, sid)
    SP.xoa_anh(s, nd, sp)
    return SP.sp_dict(nd, sp)


# ================================================================ 08/12/2026 Lượt 4B: đơn hàng bán + quy trình duyệt
def _dh_day_du(s: Session, nd, dh) -> dict:
    d = DH.dh_dict(s, nd, dh, DH._khach_gon(s, {dh.khach_id}).get(dh.khach_id), day_du=True)
    d["trao_doi"] = DH.ds_trao_doi(s, dh.cong_ty_id, "don", dh.id)
    d["nhat_ky"] = DH.nhat_ky(s, dh.cong_ty_id, "don_hang", dh.id)
    return d


@app.get("/api/quy-trinh-ban")
def xem_quy_trinh_ban(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DH.quy_trinh(s, nd.cong_ty_id)


@app.put("/api/quy-trinh-ban")
def luu_quy_trinh_ban(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DH.luu_quy_trinh(s, nd, body)


# ---------------- 08/12/2026 Lượt 4F: thông tin công ty / pháp nhân (mẫu in)
# ================================================================ 09/12/2026 Lượt 6A: cổng nối sẵn (tổng đài, tin nhắn)
TOI_DA_NHAN = 256 * 1024


@app.post("/api/noi/{loai}/{ma}")
async def noi_nhan(loai: str, ma: str, request: Request):
    """Phần mềm ngoài gửi tới (webhook). Không cần đăng nhập — mã bí mật trong địa chỉ. Sai mã / cổng tắt -> 404."""
    ip = bao_mat.ip_khach(request)
    if bao_mat.noi_bi_khoa(ip):  # KT-13: chặn đoán mã
        raise HTTPException(429, "Quá nhiều lần sai — thử lại sau.")
    than = await request.body()
    if len(than) > TOI_DA_NHAN:
        raise HTTPException(413, "Dữ liệu quá lớn.")
    try:
        raw = json.loads(than or b"{}")
    except ValueError:
        try:
            raw = dict((await request.form()).items())
        except Exception:
            raw = {"_chu": than[:4000].decode("utf-8", "replace")}

    def _lam():
        with db.phien() as s:
            return CN.nhan(s, loai, ma, raw)
    try:
        return await asyncio.to_thread(_lam)
    except HTTPException as e:
        if e.status_code == 404:
            bao_mat.noi_ghi_sai(ip)
        raise


@app.get("/api/cong-noi")
def ds_cong_noi(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CN.danh_sach(s, nd)


@app.put("/api/cong-noi/{loai}")
def luu_cong_noi(loai: str, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CN.luu(s, nd, loai, body)


@app.post("/api/cong-noi/{loai}/ma-moi")
def ma_cong_noi(loai: str, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CN.tao_ma(s, nd, loai)


@app.post("/api/cong-noi/{loai}/thu")
def thu_cong_noi(loai: str, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return CN.gui_thu(s, nd, loai, body)


@app.get("/api/phap-nhan")
def ds_phap_nhan(ca_an: bool = False, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return PN.ds(s, nd, ca_an)


@app.post("/api/phap-nhan")
def them_phap_nhan(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return PN.pn_dict(PN.luu(s, nd, body))


@app.put("/api/phap-nhan/{pid}")
def sua_phap_nhan(pid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return PN.pn_dict(PN.luu(s, nd, body, PN.lay(s, nd, pid)))


# ---------------- 08/12/2026 Lượt 4D: báo giá
def _bg_day_du(s: Session, nd, bg) -> dict:
    d = BGIA.bg_dict(s, nd, bg, DH._khach_gon(s, {bg.khach_id}).get(bg.khach_id), day_du=True)
    d["trao_doi"] = DH.ds_trao_doi(s, bg.cong_ty_id, "bao_gia", bg.id)
    d["nhat_ky"] = DH.nhat_ky(s, bg.cong_ty_id, "bao_gia", bg.id)
    return d


@app.get("/api/bao-gia")
def ds_bao_gia(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return BGIA.danh_sach(s, nd, dict(request.query_params))


@app.post("/api/bao-gia")
def tao_bao_gia(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _bg_day_du(s, nd, BGIA.tao(s, nd, body))


@app.get("/api/bao-gia/{bid}")
def xem_bao_gia(bid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _bg_day_du(s, nd, BGIA.lay(s, nd, bid, ca_da_xoa=True))


@app.put("/api/bao-gia/{bid}")
def sua_bao_gia(bid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _bg_day_du(s, nd, BGIA.sua(s, nd, BGIA.lay(s, nd, bid, ca_da_xoa=True), body))


@app.delete("/api/bao-gia/{bid}")
def xoa_bao_gia(bid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    BGIA.xoa(s, nd, BGIA.lay(s, nd, bid))
    return {"ok": True}


@app.post("/api/bao-gia/{bid}/khoi-phuc")
def khoi_phuc_bao_gia(bid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    bg = BGIA.lay(s, nd, bid, ca_da_xoa=True)
    BGIA.khoi_phuc(s, nd, bg)
    return _bg_day_du(s, nd, bg)


@app.post("/api/bao-gia/{bid}/duyet")
def duyet_bao_gia(bid: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _bg_day_du(s, nd, BGIA.duyet(s, nd, BGIA.lay(s, nd, bid)))


@app.post("/api/bao-gia/{bid}/trao-doi")
def trao_doi_bao_gia(bid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    bg = BGIA.lay(s, nd, bid, ca_da_xoa=True)
    DH.them_trao_doi(s, nd, bg, str(body.get("noi_dung") or ""), "bao_gia")
    return {"trao_doi": DH.ds_trao_doi(s, bg.cong_ty_id, "bao_gia", bg.id)}


@app.get("/api/don-hang")
def ds_don_hang(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return DH.danh_sach(s, nd, dict(request.query_params))


@app.post("/api/don-hang")
def tao_don_hang(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.tao(s, nd, body))


@app.get("/api/don-hang/{did}")
def xem_don_hang(did: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.lay(s, nd, did))


@app.put("/api/don-hang/{did}")
def sua_don_hang(did: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.sua(s, nd, DH.lay(s, nd, did), body))


@app.post("/api/don-hang/{did}/duyet")
def duyet_don_hang(did: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.duyet(s, nd, DH.lay(s, nd, did)))


@app.post("/api/don-hang/{did}/hoan-thanh")
def hoan_thanh_don_hang(did: int, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.hoan_thanh(s, nd, DH.lay(s, nd, did)))


@app.post("/api/don-hang/{did}/huy")
def huy_don_hang(did: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _dh_day_du(s, nd, DH.huy(s, nd, DH.lay(s, nd, did), str(body.get("ly_do") or "")))


@app.post("/api/don-hang/{did}/thu")
def thu_tien_don_hang(did: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    dh = DH.lay(s, nd, did)
    TTOAN.thu(s, nd, dh, body)
    return _dh_day_du(s, nd, dh)


@app.post("/api/don-hang/{did}/phieu-thu/{pid}/huy")
def huy_phieu_thu(did: int, pid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    dh = DH.lay(s, nd, did)
    TTOAN.huy_phieu(s, nd, dh, pid, str(body.get("ly_do") or ""))
    return _dh_day_du(s, nd, dh)


@app.get("/api/phieu-thu")
def ds_phieu_thu(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TTOAN.ds_da_thu(s, nd, dict(request.query_params))


@app.get("/api/ky-thanh-toan")
def ds_ky_thanh_toan(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TTOAN.ds_ky(s, nd, dict(request.query_params))


@app.post("/api/don-hang/{did}/trao-doi")
def trao_doi_don_hang(did: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    dh = DH.lay(s, nd, did)
    DH.them_trao_doi(s, nd, dh, str(body.get("noi_dung") or ""))
    return {"trao_doi": DH.ds_trao_doi(s, dh.cong_ty_id, "don", dh.id)}


# ================================================================ 08/12/2026 Lượt 5: báo cáo
# loại -> (số liệu, danh sách sau 1 ô số, tệp Excel). Phần sau (5B–5D) thêm loại vào đây.
BAO_CAO = {"telesales": (BC.telesales, BC.telesales_chi_tiet, BC.telesales_excel),
           "khach-hang": (BCK.bao_cao, BCK.chi_tiet, BCK.xuat),
           "phong-ban": (BCN.phong_ban, None, BCN.phong_ban_excel), "nhan-vien": (BCN.nhan_vien, None, BCN.nhan_vien_excel),
           # 08/12/2026 Lượt 5D
           "cong-viec": (BCX.cong_viec, None, BCX.cong_viec_excel), "san-pham": (BCX.san_pham, None, BCX.san_pham_excel),
           "chien-dich": (BCX.chien_dich, None, BCX.chien_dich_excel)}


def _bao_cao(loai: str):
    if loai not in BAO_CAO:
        raise HTTPException(404, "Không có báo cáo này.")
    return BAO_CAO[loai]


@app.get("/api/bao-cao/{loai}")
def bao_cao(loai: str, request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _bao_cao(loai)[0](s, nd, dict(request.query_params))


@app.get("/api/bao-cao/{loai}/chi-tiet")
def bao_cao_chi_tiet(loai: str, request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    fn = _bao_cao(loai)[1]
    if not fn:
        raise HTTPException(404, "Báo cáo này không có danh sách chi tiết.")
    return fn(s, nd, dict(request.query_params))


@app.get("/api/bao-cao/{loai}/xuat")
def bao_cao_xuat(loai: str, request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return _tep_tai(_bao_cao(loai)[2](s, nd, dict(request.query_params)), f"bao_cao_{loai}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx")


# 08/12/2026 Lượt 5F: thông báo (chuông)
@app.get("/api/thong-bao")
def api_thong_bao(tab: str = "tat_ca", chua_doc: bool = False, trang: int = 1, so_dong: int = 50, nd=Depends(nguoi),
                  s: Session = Depends(phien_db, scope="function")):
    return TB.danh_sach(s, nd, tab, chua_doc, trang, so_dong)


@app.get("/api/thong-bao/dem")
def api_thong_bao_dem(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return {"chua_doc": TB.so_chua_doc(s, nd)}


@app.post("/api/thong-bao/doc")
def api_thong_bao_doc(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return {"da_doc": TB.doc(s, nd, body.get("ids"), body.get("tab"))}


@app.get("/api/thong-bao/cai-dat")
def api_thong_bao_cai_dat(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TB.cai_dat(s, nd)


@app.put("/api/thong-bao/cai-dat")
def api_luu_thong_bao_cai_dat(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TB.luu_cai_dat(s, nd, body)


# 08/12/2026 Lượt 5E: Trang chủ + Người bán hàng xuất sắc
@app.get("/api/trang-chu")
def api_trang_chu(nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TC.trang_chu(s, nd)


@app.get("/api/ban-hang/xep-hang")
def api_xep_hang(request: Request, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return TC.xep_hang(s, nd, dict(request.query_params))


@app.get("/api/muc-tieu")
def ds_muc_tieu(nam: int | None = None, nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return BC.ds_muc_tieu(s, nd, nam)


@app.put("/api/muc-tieu")
def luu_muc_tieu(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db, scope="function")):
    return BC.luu_muc_tieu(s, nd, body)


# ================================================================ giao diện
app.mount("/static", StaticFiles(directory=TINH), name="static")


@app.get("/")
def trang_chu():
    return FileResponse(TINH / "index.html", headers={"Cache-Control": "no-cache"})
