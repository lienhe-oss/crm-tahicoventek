"""CRM — API + giao diện. Chạy thử laptop: CHAY.bat  (mở http://127.0.0.1:8100)."""
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import bao_mat, cai_dat, config, db, khach
from .models import KENH, CongTy, KhachHang, NguoiDung, NguoiLienQuan, NhatKy, ThanhVien, TraoDoi

log = logging.getLogger("crm")
TINH = config.GOC / "static"


@asynccontextmanager
async def _vong_doi(_app):
    db.tao_bang()
    yield


app = FastAPI(title="CRM", docs_url=None, redoc_url=None, openapi_url=None, lifespan=_vong_doi)


@app.middleware("http")
async def _bao_ve(request: Request, call_next):
    # Chống trang lạ gửi lệnh thay người dùng (CSRF): mọi lệnh ghi phải có tiêu đề X-CRM do app.js tự gắn.
    if request.url.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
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
    with db.phien() as s:
        yield s


def nguoi(request: Request, s: Session = Depends(phien_db)) -> bao_mat.NguoiDangDung:
    return bao_mat.lay_nguoi(request, s)


# ================================================================ đăng nhập
@app.post("/api/dang-nhap")
def dang_nhap(response: Response, body: dict = Body(...), s: Session = Depends(phien_db)):
    ten = str(body.get("ten_dang_nhap", "")).strip().lower()
    if bao_mat.bi_khoa(ten):
        raise HTTPException(429, "Sai mật khẩu nhiều lần. Đợi 15 phút rồi thử lại.")
    n = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten))
    if not n or not n.dang_dung or not bao_mat.kiem_mat_khau(str(body.get("mat_khau", "")), n.mat_khau):
        bao_mat.ghi_sai(ten)
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu.")
    bao_mat.xoa_sai(ten)
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == n.id, ThanhVien.dang_dung.is_(True))
                  .order_by(ThanhVien.id))
    ma = bao_mat.tao_phien(s, n, tv.cong_ty_id if tv else None)
    response.set_cookie(config.TEN_COOKIE, ma, httponly=True, samesite="lax", secure=config.COOKIE_HTTPS,
                        max_age=config.PHIEN_GIO * 3600, path="/")
    khach.ghi_nhat_ky(s, None, "nguoi_dung", n.id, "dang_nhap", cong_ty_id=tv.cong_ty_id if tv else None)
    return {"ok": True}


@app.post("/api/dang-xuat")
def dang_xuat(request: Request, response: Response, s: Session = Depends(phien_db)):
    bao_mat.huy_phien(s, request.cookies.get(config.TEN_COOKIE))
    response.delete_cookie(config.TEN_COOKIE, path="/")
    return {"ok": True}


@app.get("/api/toi")
def toi(nd=Depends(nguoi), s: Session = Depends(phien_db)):
    cts = [{"id": ct.id, "ma": ct.ma, "ten": ct.ten, "vai_tro": tv.vai_tro}
           for tv, ct in s.execute(select(ThanhVien, CongTy).join(CongTy, CongTy.id == ThanhVien.cong_ty_id)
                                   .where(ThanhVien.nguoi_dung_id == nd.nguoi.id, ThanhVien.dang_dung.is_(True)))]
    return {"id": nd.nguoi.id, "ho_ten": nd.nguoi.ho_ten, "ten_dang_nhap": nd.nguoi.ten_dang_nhap,
            "cong_ty_id": nd.thanh_vien.cong_ty_id if nd.thanh_vien else None, "vai_tro": nd.vai_tro,
            "cong_ty": cts, "version": config.VERSION}


@app.post("/api/chon-cong-ty")
def chon_cong_ty(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    cid = int(body.get("cong_ty_id", 0))
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nd.nguoi.id, ThanhVien.cong_ty_id == cid,
                                          ThanhVien.dang_dung.is_(True)))
    if not tv:
        raise HTTPException(403, "Bạn không làm ở công ty này.")
    nd.phien.cong_ty_id = cid
    s.add(nd.phien)
    return {"ok": True}


@app.post("/api/doi-mat-khau")
def doi_mat_khau(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    if not bao_mat.kiem_mat_khau(str(body.get("mat_khau_cu", "")), nd.nguoi.mat_khau):
        raise HTTPException(400, "Mật khẩu cũ không đúng.")
    bao_mat.kiem_do_manh(str(body.get("mat_khau_moi", "")))
    nd.nguoi.mat_khau = bao_mat.bam_mat_khau(body["mat_khau_moi"])
    s.add(nd.nguoi)
    khach.ghi_nhat_ky(s, nd, "nguoi_dung", nd.nguoi.id, "doi_mat_khau")
    return {"ok": True}


# ================================================================ cấu hình (ai cũng đọc được để hiện danh sách chọn)
@app.get("/api/cau-hinh")
def cau_hinh(nd=Depends(nguoi), s: Session = Depends(phien_db)):
    ch = cai_dat.doc_cau_hinh(s, nd.cong_ty_id)
    if not nd.la_quan_tri():
        ch["nguoi_dung"] = [{k: u[k] for k in ("id", "ho_ten", "bo_phan_id", "dang_dung")} for u in ch["nguoi_dung"]]
    ch["kenh"] = list(KENH)
    return ch


@app.post("/api/cai-dat/{ten}")
def tao_danh_muc(ten: str, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return cai_dat.luu_danh_muc(s, nd, ten, body)


@app.put("/api/cai-dat/{ten}/{id_}")
def sua_danh_muc(ten: str, id_: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return cai_dat.luu_danh_muc(s, nd, ten, body, id_)


@app.delete("/api/cai-dat/{ten}/{id_}")
def xoa_danh_muc(ten: str, id_: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return cai_dat.xoa_danh_muc(s, nd, ten, id_)


@app.post("/api/nguoi-dung")
def tao_nguoi_dung(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return cai_dat.luu_nguoi_dung(s, nd, body)


@app.put("/api/nguoi-dung/{nguoi_id}")
def sua_nguoi_dung(nguoi_id: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return cai_dat.luu_nguoi_dung(s, nd, body, nguoi_id)


# ================================================================ khách hàng
@app.get("/api/khach")
def ds_khach(q: str = "", giai_doan_id: int | None = None, phu_trach_id: int | None = None,
             nguon_id: int | None = None, nhom_id: int | None = None, hop_cho: bool = False, cua_toi: bool = False,
             trang: int = 1, so_dong: int = 50, sap_xep: str = "moi", nd=Depends(nguoi),
             s: Session = Depends(phien_db)):
    return khach.danh_sach(s, nd, q, giai_doan_id, phu_trach_id, nguon_id, nhom_id, hop_cho, cua_toi, trang,
                           so_dong, sap_xep)


@app.post("/api/khach")
def tao_khach(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.tao_khach(s, nd, body)
    return khach.khach_dict(k, day_du=True)


@app.get("/api/khach/kiem-sdt")
def kiem_sdt(sdt: str, nd=Depends(nguoi), s: Session = Depends(phien_db)):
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


def _chi_tiet(s: Session, nd, k: KhachHang) -> dict:
    d = khach.khach_dict(k, day_du=True)
    d["lien_quan"] = list(s.scalars(select(NguoiLienQuan.nguoi_dung_id).where(NguoiLienQuan.khach_id == k.id)))
    d["sua_duoc"] = khach._sua_duoc(s, nd, k)
    return d


@app.get("/api/khach/{kid}")
def xem_khach(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return _chi_tiet(s, nd, khach.lay_khach(s, nd, kid))


@app.put("/api/khach/{kid}")
def sua_khach(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    ra = khach.sua_khach(s, nd, k, body)
    if ra.id != k.id:
        # Hộp chờ đã gộp vào khách cũ có cùng SĐT; người này có thể không được xem khách đó.
        s.flush()
        return {"gop_vao": ra.id if khach._co_the_xem(s, nd, ra) else None, "ma_kh": ra.ma_kh}
    return _chi_tiet(s, nd, ra)


@app.post("/api/khach/{kid}/giai-doan")
def doi_giai_doan(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.doi_giai_doan(s, nd, khach.lay_khach(s, nd, kid), int(body.get("giai_doan_id", 0)), body.get("ly_do", ""))
    return _chi_tiet(s, nd, k)


@app.post("/api/khach/{kid}/phu-trach")
def doi_phu_trach(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.doi_phu_trach(s, nd, khach.lay_khach(s, nd, kid), int(body.get("nguoi_dung_id", 0)))
    s.flush()
    return _chi_tiet(s, nd, k) if khach._co_the_xem(s, nd, k) else {"ok": True}


@app.post("/api/khach/{kid}/lien-quan")
def lien_quan(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    khach.them_lien_quan(s, nd, k, int(body.get("nguoi_dung_id", 0)), bo=bool(body.get("bo")))
    s.flush()
    return _chi_tiet(s, nd, k)


@app.post("/api/khach/{kid}/kenh")
def them_kenh(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    khach.can_sua(s, nd, k)
    khach.them_ma_kenh(s, nd, k, body.get("kenh"), body.get("ma"), body.get("ten_hien_thi", ""))
    s.flush()
    s.refresh(k)
    return _chi_tiet(s, nd, k)


@app.delete("/api/khach/{kid}")
def xoa_khach(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    khach.xoa_khach(s, nd, khach.lay_khach(s, nd, kid))
    return {"ok": True}


@app.post("/api/khach/{kid}/khoi-phuc")
def khoi_phuc(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    khach.khoi_phuc_khach(s, nd, khach.lay_khach(s, nd, kid, ca_thung_rac=True))
    return {"ok": True}


@app.get("/api/thung-rac")
def thung_rac(nd=Depends(nguoi), s: Session = Depends(phien_db)):
    nd.can_quan_tri()
    ds = s.scalars(select(KhachHang).where(KhachHang.cong_ty_id == nd.cong_ty_id, KhachHang.xoa_luc.is_not(None))
                   .order_by(KhachHang.xoa_luc.desc()).limit(500)).all()
    return [khach.khach_dict(k, day_du=True) for k in ds]


@app.post("/api/khach/{kid}/gop")
def gop(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    giu = khach.lay_khach(s, nd, kid)
    bo = khach.lay_khach(s, nd, int(body.get("bo_id", 0)))
    khach.gop_khach(s, nd, giu, bo)
    s.flush()
    s.refresh(giu)
    return _chi_tiet(s, nd, giu)


@app.post("/api/khach/hang-loat")
def hang_loat(body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    return khach.hang_loat(s, nd, [int(i) for i in body.get("ids", [])], body.get("hanh_dong", ""), body.get("gia_tri"))


@app.get("/api/khach/{kid}/trao-doi")
def ds_trao_doi(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"id": t.id, "loai": t.loai, "noi_dung": t.noi_dung, "nguoi": ten.get(t.nguoi_dung_id, "Hệ thống"),
             "nguoi_dung_id": t.nguoi_dung_id, "tao_luc": khach._iso(t.tao_luc)}
            for t in s.scalars(select(TraoDoi).where(TraoDoi.khach_id == k.id, TraoDoi.xoa_luc.is_(None))
                               .order_by(TraoDoi.tao_luc.desc(), TraoDoi.id.desc()).limit(500))]


@app.post("/api/khach/{kid}/trao-doi")
def them_trao_doi(kid: int, body: dict = Body(...), nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    t = khach.them_trao_doi(s, nd, k, body.get("noi_dung", ""), body.get("loai", "ghi_chu"))
    s.flush()
    return {"id": t.id}


@app.get("/api/khach/{kid}/nhat-ky")
def nhat_ky(kid: int, nd=Depends(nguoi), s: Session = Depends(phien_db)):
    k = khach.lay_khach(s, nd, kid)
    ten = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())
    return [{"hanh_dong": n.hanh_dong, "truoc": n.truoc, "sau": n.sau, "nguoi": ten.get(n.nguoi_dung_id, "Hệ thống"),
             "luc": khach._iso(n.luc)}
            for n in s.scalars(select(NhatKy).where(NhatKy.doi_tuong == "khach", NhatKy.doi_tuong_id == k.id,
                                                    NhatKy.cong_ty_id == k.cong_ty_id)
                               .order_by(NhatKy.luc.desc()).limit(300))]


@app.get("/api/suc-khoe")
def suc_khoe():
    return {"ok": True, "version": config.VERSION, "luc": datetime.now(timezone.utc).isoformat()}


# ================================================================ giao diện
app.mount("/static", StaticFiles(directory=TINH), name="static")


@app.get("/")
def trang_chu():
    return FileResponse(TINH / "index.html", headers={"Cache-Control": "no-cache"})
