"""Cài đặt: danh mục khách, phòng ban, nhóm quyền, người dùng, cấu hình hệ thống.

05/12/2026 Lượt 0: quyền theo nhóm quyền kiểu Getfly (app/quyen.py) thay cho "chỉ Quản trị".
"""
import re
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from . import quyen as Q
from .bao_mat import NguoiDangDung, bam_mat_khau, huy_phien_cua, kiem_do_manh
from . import khach as K
from .khach import _he_thong, ghi_nhat_ky
from .models import (DonHang, DonViTinh, HinhThucTT, NguonDon, NhomSanPham, SanPham, ThuongHieu, XuatXu)
from .models import (KIEU_TRUONG, BoPhan, CoHoi, CongTy, CongViec, GiaiDoan, KhachHang, KhachNguon, LoaiCongViec, LyDoThatBai, MauTraLoiCV,
                     MauTraoDoi, MoHinhKhach, NguoiDung, NguonKhach, NhomKhach, NhomQuyen, ThanhVien, TruongRieng, bay_gio)

# Danh mục khách sửa chung 1 kiểu: bảng + các trường được sửa (quyền: Cài đặt CRM).
DANH_MUC = {
    "giai_doan": (GiaiDoan, ("ten", "dinh_nghia", "mau", "so_ngay_dung_quen", "thu_tu", "mac_dinh", "can_ly_do", "an")),
    "nguon": (NguonKhach, ("ten", "cha_id", "thu_tu", "an")),
    "nhom": (NhomKhach, ("ten", "thu_tu", "an")),
    "mo_hinh": (MoHinhKhach, ("ten", "thu_tu", "an")),  # 05/12/2026 Lượt 1
    "truong_rieng": (TruongRieng, ("ten", "kieu", "lua_chon", "bat_buoc", "an_khi_them", "do_rong", "thu_tu", "an")),
    "mau_trao_doi": (MauTraoDoi, ("ten", "noi_dung")),
    # 06/12/2026 Lượt 2A
    "loai_cong_viec": (LoaiCongViec, ("ten", "bo_phan_id", "mau", "thu_tu", "an")),
    "mau_tra_loi_cv": (MauTraLoiCV, ("ten", "noi_dung")),
    "ly_do_that_bai": (LyDoThatBai, ("ten", "thu_tu", "an")),  # 07/12/2026 Lượt 3A
    # 08/12/2026 Lượt 4A: danh mục bán hàng (tách rõ: nhóm sản phẩm dạng cây · thương hiệu · xuất xứ = quốc gia · đơn vị tính)
    "nhom_san_pham": (NhomSanPham, ("ten", "cha_id", "thu_tu", "an")),
    "thuong_hieu": (ThuongHieu, ("ten", "thu_tu", "an")),
    "xuat_xu": (XuatXu, ("ten", "thu_tu", "an")),
    "don_vi_tinh": (DonViTinh, ("ten", "thu_tu", "an")),
    "nguon_don": (NguonDon, ("ten", "thu_tu", "an")),
    "hinh_thuc_tt": (HinhThucTT, ("ten", "thu_tu", "an")),
}
GIOI_TINH = ("nam", "nu", "khac")


def _dict(o) -> dict:
    d = {c.name: getattr(o, c.name) for c in o.__table__.columns}
    for k, v in d.items():
        if isinstance(v, datetime):
            d[k] = (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).isoformat()
    return d


def _bo_phan_dict(b: BoPhan) -> dict:
    d = _dict(b)
    d["chuc_vu"] = d.get("chuc_vu") or []
    for k in ("dia_chi", "thanh_pho", "dien_thoai", "mo_ta"):
        d[k] = d.get(k) or ""
    return d


def _nguoi_dict(n: NguoiDung, tv: ThanhVien, day_du: bool) -> dict:
    d = {"id": n.id, "ho_ten": n.ho_ten, "bo_phan_id": tv.bo_phan_id, "dang_dung": bool(tv.dang_dung and n.dang_dung),
         "chuc_vu": tv.chuc_vu or ""}
    if day_du:
        d.update({"ten_dang_nhap": n.ten_dang_nhap, "ho_dem": n.ho_dem or "", "ten": n.ten or "",
                  "gioi_tinh": n.gioi_tinh or "", "email": n.email or "", "di_dong": n.di_dong or "",
                  "may_le": tv.may_le or "", "ma_tiep_thi": tv.ma_tiep_thi or "", "nhom_quyen_id": tv.nhom_quyen_id,
                  "dang_nhap_cuoi": _dict(n)["dang_nhap_cuoi"], "ip_cuoi": n.ip_cuoi or "",
                  "nghi_luc": _dict(tv)["nghi_luc"]})
    return d


def doc_cau_hinh(s: Session, nd: NguoiDangDung) -> dict:
    """Ai cũng đọc được (để hiện danh sách chọn); thông tin người dùng chi tiết chỉ người có quyền Quản lý người dùng."""
    cid = nd.cong_ty_id
    ra = {}
    for ten, (bang, _) in DANH_MUC.items():
        q = select(bang).where(bang.cong_ty_id == cid)
        if hasattr(bang, "thu_tu"):
            q = q.order_by(bang.thu_tu, bang.id)
        ra[ten] = [_dict(o) for o in s.scalars(q)]
    ra["bo_phan"] = [_bo_phan_dict(b) for b in s.scalars(select(BoPhan).where(BoPhan.cong_ty_id == cid)
                                                         .order_by(BoPhan.thu_tu, BoPhan.id))]
    day_du = nd.co("quan_ly_nguoi_dung")
    ra["nguoi_dung"] = [_nguoi_dict(n, tv, day_du) for tv, n in s.execute(
        select(ThanhVien, NguoiDung).join(NguoiDung, NguoiDung.id == ThanhVien.nguoi_dung_id)
        .where(ThanhVien.cong_ty_id == cid).order_by(NguoiDung.ho_ten))]
    ct = s.get(CongTy, cid)
    ra["cong_ty"] = {"ten": ct.ten, "tien_to_ma_kh": ct.tien_to_ma_kh,
                     "ngan_ma_kh": ct.ngan_ma_kh if ct.ngan_ma_kh is not None else "/"}
    ra["cau_hinh_truong"] = K.cau_hinh_truong(s, cid)
    from . import thu_hoi as TH
    ra["thu_hoi_bat"] = TH.co_luat_bat(s, cid)  # 06/12/2026 Lượt 1G: hiện nút "Sắp thu hồi" ở danh sách
    if nd.co("quan_ly_quyen") or nd.co("quan_ly_nguoi_dung"):
        ra["nhom_quyen"] = doc_nhom_quyen(s, cid)
    return ra


# ================================================================ danh mục khách
def _kiem_gia_tri(ten: str, du_lieu: dict):
    if "ten" in du_lieu and not str(du_lieu["ten"]).strip():
        raise HTTPException(400, "Tên không được để trống.")
    if ten == "truong_rieng":
        if "kieu" in du_lieu and du_lieu["kieu"] not in KIEU_TRUONG:
            raise HTTPException(400, "Kiểu trường không hợp lệ.")
        if "lua_chon" in du_lieu and not isinstance(du_lieu["lua_chon"], list):
            raise HTTPException(400, "Danh sách chọn phải là danh sách.")
    if ten in ("giai_doan", "loai_cong_viec") and "mau" in du_lieu and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(du_lieu["mau"])):
        raise HTTPException(400, "Màu phải dạng #RRGGBB.")
    if ten == "giai_doan" and "so_ngay_dung_quen" in du_lieu:
        v = du_lieu["so_ngay_dung_quen"]
        if v in ("", None):
            du_lieu["so_ngay_dung_quen"] = None
        else:
            try:
                du_lieu["so_ngay_dung_quen"] = int(v)
            except (TypeError, ValueError):
                raise HTTPException(400, "Số ngày đừng quên phải là số.")
            if not 0 < du_lieu["so_ngay_dung_quen"] <= 3650:
                raise HTTPException(400, "Số ngày đừng quên từ 1 đến 3650.")
    if ten == "truong_rieng":
        if "do_rong" in du_lieu:
            try:
                du_lieu["do_rong"] = max(1, min(5, int(du_lieu["do_rong"] or 1)))
            except (TypeError, ValueError):
                raise HTTPException(400, "Độ rộng cột phải là số 1–5.")
        if du_lieu.get("kieu") in ("chon_1", "chon_nhieu") and "lua_chon" in du_lieu and not du_lieu["lua_chon"]:
            raise HTTPException(400, "Kiểu chọn phải có ít nhất 1 lựa chọn.")


def luu_danh_muc(s: Session, nd: NguoiDangDung, ten: str, du_lieu: dict, id_: int | None = None) -> dict:
    if ten == "bo_phan":
        return luu_phong_ban(s, nd, du_lieu, id_)
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    if ten not in DANH_MUC:
        raise HTTPException(404, "Không có danh mục này.")
    bang, truong = DANH_MUC[ten]
    _kiem_gia_tri(ten, du_lieu)
    # 08/12/2026 Lượt 4A: danh mục bán hàng không cho 2 mục trùng tên (danh mục sạch)
    if ten in ("nhom_san_pham", "thuong_hieu", "xuat_xu", "don_vi_tinh", "nguon_don", "hinh_thuc_tt") and "ten" in du_lieu:
        bang_kt = DANH_MUC[ten][0]
        if s.scalar(select(bang_kt.id).where(bang_kt.cong_ty_id == nd.cong_ty_id, func.lower(bang_kt.ten) == str(du_lieu["ten"]).strip().lower(),
                                             bang_kt.id != (id_ or 0))):
            raise HTTPException(400, "Đã có mục trùng tên trong danh mục này.")
    if ten == "nhom_san_pham" and du_lieu.get("cha_id"):
        cha = s.get(NhomSanPham, int(du_lieu["cha_id"]))
        if not cha or cha.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(400, "Nhóm cha không hợp lệ.")
        x, da = cha, set()
        while x is not None:  # không chọn chính nó / nhóm con cháu của nó làm cha
            if x.id == id_ or x.id in da:
                raise HTTPException(400, "Nhóm cha không hợp lệ (không chọn chính nó / nhóm con của nó).")
            da.add(x.id)
            x = s.get(NhomSanPham, x.cha_id) if x.cha_id else None
        du_lieu["cha_id"] = cha.id
    elif ten == "nhom_san_pham" and "cha_id" in du_lieu:
        du_lieu["cha_id"] = None
    if ten == "nguon" and du_lieu.get("cha_id"):
        cha = s.get(NguonKhach, du_lieu["cha_id"])
        if not cha or cha.cong_ty_id != nd.cong_ty_id or cha.id == id_ or (cha.cha_id and cha.cha_id == id_):
            raise HTTPException(400, "Nguồn cha không hợp lệ (không chọn chính nó / nguồn con của nó).")
    elif ten == "nguon" and "cha_id" in du_lieu:
        du_lieu["cha_id"] = None
    if ten == "loai_cong_viec" and "bo_phan_id" in du_lieu:  # 06/12/2026 Lượt 2A: bộ phận sở hữu
        if du_lieu["bo_phan_id"]:
            bp = s.get(BoPhan, int(du_lieu["bo_phan_id"]))
            if not bp or bp.cong_ty_id != nd.cong_ty_id:
                raise HTTPException(400, "Bộ phận sở hữu không hợp lệ.")
            du_lieu["bo_phan_id"] = bp.id
        else:
            du_lieu["bo_phan_id"] = None
    if id_:
        o = s.get(bang, id_)
        if not o or o.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(404, "Không tìm thấy.")
        truoc = _dict(o)
    else:
        if not str(du_lieu.get("ten", "")).strip():
            raise HTTPException(400, "Chưa nhập tên.")
        o = bang(cong_ty_id=nd.cong_ty_id)
        if ten in ("truong_rieng", "loai_cong_viec"):
            # Mã sinh từ tên, cố định mãi (dữ liệu lưu theo mã) -> đổi tên không mất dữ liệu / không lệch nghĩa.
            o.ma = _ma_tu_ten(s, nd.cong_ty_id, du_lieu["ten"], bang)
        s.add(o)
        truoc = {}
    for f in truong:
        if f in du_lieu:
            setattr(o, f, du_lieu[f].strip() if isinstance(du_lieu[f], str) else du_lieu[f])
    s.flush()
    if ten == "giai_doan" and o.mac_dinh:
        for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == nd.cong_ty_id, GiaiDoan.id != o.id)):
            g.mac_dinh = False
    ghi_nhat_ky(s, nd, ten, o.id, "sua" if id_ else "tao", truoc=truoc, sau=_dict(o))
    return _dict(o)


def _ma_tu_ten(s: Session, cong_ty_id: int, ten: str, bang=None) -> str:
    bang = bang or TruongRieng
    import unicodedata
    goc = unicodedata.normalize("NFD", ten.replace("đ", "d").replace("Đ", "D"))
    goc = re.sub(r"[^a-z0-9]+", "_", "".join(c for c in goc if unicodedata.category(c) != "Mn").lower()).strip("_")
    goc = (goc or "truong")[:40]
    ma, i = goc, 2
    while s.scalar(select(bang).where(bang.cong_ty_id == cong_ty_id, bang.ma == ma)):
        ma, i = f"{goc}_{i}", i + 1
    return ma


def xoa_danh_muc(s: Session, nd: NguoiDangDung, ten: str, id_: int):
    """Không xoá hẳn danh mục đang có khách dùng — ẩn đi (giữ dữ liệu cũ)."""
    if ten == "bo_phan":
        return xoa_phong_ban(s, nd, id_)
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    if ten not in DANH_MUC:
        raise HTTPException(404, "Không có danh mục này.")
    bang, truong = DANH_MUC[ten]
    o = s.get(bang, id_)
    if not o or o.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy.")
    cot = {"giai_doan": KhachHang.giai_doan_id, "nguon": KhachHang.nguon_id, "nhom": KhachHang.nhom_id,
           "mo_hinh": KhachHang.mo_hinh_id, "loai_cong_viec": CongViec.loai_id, "ly_do_that_bai": CoHoi.ly_do_id,
           "nhom_san_pham": SanPham.nhom_id, "thuong_hieu": SanPham.thuong_hieu_id, "xuat_xu": SanPham.xuat_xu_id,
           "don_vi_tinh": SanPham.don_vi_id, "nguon_don": DonHang.nguon_don_id, "hinh_thuc_tt": DonHang.hinh_thuc_tt_id}.get(ten)  # 4B: đơn hàng
    dang_dung = cot is not None and s.scalar(select(func.count()).where(cot == id_)) > 0
    if ten == "nhom_san_pham":
        dang_dung = dang_dung or s.scalar(select(func.count()).select_from(NhomSanPham).where(NhomSanPham.cha_id == id_)) > 0
    if ten == "nguon":
        dang_dung = dang_dung or s.scalar(select(func.count()).select_from(KhachNguon).where(KhachNguon.nguon_id == id_)) > 0
    if ten == "truong_rieng" or dang_dung:
        if "an" not in truong:
            raise HTTPException(409, "Đang có dữ liệu dùng mục này, không xoá được.")
        o.an = True
        ghi_nhat_ky(s, nd, ten, o.id, "an")
        return {"an": True}
    if ten == "giai_doan" and o.mac_dinh:
        raise HTTPException(409, "Đây là mối quan hệ mặc định cho khách mới — chọn mặc định khác trước.")
    s.delete(o)
    ghi_nhat_ky(s, nd, ten, id_, "xoa", truoc=_dict(o))
    return {"xoa": True}


# ================================================================ phòng ban (cây)
def _chuoi(v, dai: int) -> str:
    return str(v or "").strip()[:dai]


def luu_phong_ban(s: Session, nd: NguoiDangDung, du_lieu: dict, id_: int | None = None) -> dict:
    nd.can("quan_ly_phong_ban", Q.S if id_ else Q.TH, "Nhóm quyền của bạn không được sửa phòng ban.")
    cid = nd.cong_ty_id
    if id_:
        b = s.get(BoPhan, id_)
        if not b or b.cong_ty_id != cid:
            raise HTTPException(404, "Không tìm thấy phòng ban.")
        truoc = _bo_phan_dict(b)
    else:
        b = BoPhan(cong_ty_id=cid, chuc_vu=["Trưởng phòng", "Nhân viên"])
        truoc = {}
    if "ten" in du_lieu or not id_:
        ten = _chuoi(du_lieu.get("ten"), 200)
        if not ten:
            raise HTTPException(400, "Chưa nhập tên phòng ban.")
        b.ten = ten
    if "cha_id" in du_lieu:
        cha = du_lieu.get("cha_id") or None
        if cha:
            o = s.get(BoPhan, cha)
            if not o or o.cong_ty_id != cid:
                raise HTTPException(400, "Phòng ban trực thuộc không hợp lệ.")
            if id_ and cha in Q.phong_con(s, cid, id_):
                raise HTTPException(400, "Không chọn chính phòng này hoặc phòng con của nó làm phòng trực thuộc.")
        b.cha_id = cha
    for f, dai in (("dia_chi", 400), ("thanh_pho", 100), ("dien_thoai", 50), ("mo_ta", 5000)):
        if f in du_lieu:
            setattr(b, f, _chuoi(du_lieu[f], dai))
    if "thu_tu" in du_lieu:
        b.thu_tu = int(du_lieu.get("thu_tu") or 0)
    if "chuc_vu" in du_lieu:
        ds = du_lieu["chuc_vu"]
        if not isinstance(ds, list):
            raise HTTPException(400, "Chức vụ phải là danh sách.")
        b.chuc_vu = list(dict.fromkeys(_chuoi(x, 120) for x in ds if _chuoi(x, 120)))
    if "truong_phong_id" in du_lieu:
        tp = du_lieu.get("truong_phong_id") or None
        if tp and not s.scalar(select(ThanhVien).where(ThanhVien.cong_ty_id == cid, ThanhVien.nguoi_dung_id == tp)):
            raise HTTPException(400, "Trưởng phòng phải là người trong công ty.")
        b.truong_phong_id = tp
    if not id_:
        s.add(b)
    s.flush()
    ghi_nhat_ky(s, nd, "bo_phan", b.id, "sua" if id_ else "tao", truoc=truoc, sau=_bo_phan_dict(b))
    return _bo_phan_dict(b)


def xoa_phong_ban(s: Session, nd: NguoiDangDung, id_: int):
    nd.can("quan_ly_phong_ban", Q.X, "Nhóm quyền của bạn không được xoá phòng ban.")
    b = s.get(BoPhan, id_)
    if not b or b.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy phòng ban.")
    if s.scalar(select(func.count()).select_from(ThanhVien).where(ThanhVien.bo_phan_id == id_)):
        raise HTTPException(409, "Phòng ban còn người (kể cả người đã nghỉ) — chuyển người sang phòng khác trước.")
    if s.scalar(select(func.count()).select_from(BoPhan).where(BoPhan.cha_id == id_)):
        raise HTTPException(409, "Phòng ban còn phòng con — chuyển hoặc xoá phòng con trước.")
    s.delete(b)
    ghi_nhat_ky(s, nd, "bo_phan", id_, "xoa", truoc=_bo_phan_dict(b))
    return {"xoa": True}


# ================================================================ nhóm quyền
def doc_nhom_quyen(s: Session, cong_ty_id: int) -> list[dict]:
    dem = dict(s.execute(select(ThanhVien.nhom_quyen_id, func.count()).where(
        ThanhVien.cong_ty_id == cong_ty_id, ThanhVien.dang_dung.is_(True)).group_by(ThanhVien.nhom_quyen_id)).all())
    ra = []
    for n in s.scalars(select(NhomQuyen).where(NhomQuyen.cong_ty_id == cong_ty_id).order_by(NhomQuyen.thu_tu, NhomQuyen.id)):
        q = Q.quyen_cua(n)
        ra.append({"id": n.id, "ten": n.ten, "cha_id": n.cha_id, "mo_ta": n.mo_ta or "", "khoa": n.khoa, "quyen": q,
                   "so_nguoi": dem.get(n.id, 0), "canh_bao": "" if n.khoa else Q.canh_bao(n.ten, q)})
    return ra


def bang_quyen() -> dict:
    return {"cot": [{"ma": m, "ten": t} for m, t in Q.COT],
            "dong": [{"ma": m, "ten": t, "cap": c, "cot": o, "ghi_chu": g} for m, t, c, o, g in Q.DONG]}


def luu_nhom_quyen(s: Session, nd: NguoiDangDung, du_lieu: dict, id_: int | None = None) -> dict:
    nd.can("quan_ly_quyen", Q.S if id_ else Q.TH, "Nhóm quyền của bạn không được sửa phân quyền.")
    cid = nd.cong_ty_id
    if id_:
        n = s.get(NhomQuyen, id_)
        if not n or n.cong_ty_id != cid:
            raise HTTPException(404, "Không tìm thấy nhóm quyền.")
        if n.khoa:
            raise HTTPException(400, "Nhóm Admin không sửa được.")
        if not nd.la_admin():
            # Không đụng tới nhóm đang có quyền lớn hơn mình (đổi tên / hạ quyền Ban Giám Đốc...).
            Q.kiem_khong_leo_quyen(False, nd.quyen, Q.quyen_cua(n))
        truoc = {"ten": n.ten, "cha_id": n.cha_id, "quyen": Q.quyen_cua(n)}
    else:
        n = NhomQuyen(cong_ty_id=cid, quyen={}, khoa=False,
                      thu_tu=(s.scalar(select(func.max(NhomQuyen.thu_tu)).where(NhomQuyen.cong_ty_id == cid)) or 0) + 1)
        truoc = {}
    if "ten" in du_lieu or not id_:
        ten = _chuoi(du_lieu.get("ten"), 150)
        if not ten:
            raise HTTPException(400, "Chưa nhập tên nhóm quyền.")
        if s.scalar(select(NhomQuyen).where(NhomQuyen.cong_ty_id == cid, NhomQuyen.ten == ten, NhomQuyen.id != (id_ or 0))):
            raise HTTPException(409, "Đã có nhóm quyền tên này.")
        n.ten = ten
    if "mo_ta" in du_lieu:
        n.mo_ta = _chuoi(du_lieu["mo_ta"], 2000)
    if "cha_id" in du_lieu:
        cha = du_lieu.get("cha_id") or None
        if cha:
            o = s.get(NhomQuyen, cha)
            if not o or o.cong_ty_id != cid or cha == id_:
                raise HTTPException(400, "Nhóm cha không hợp lệ.")
            p, da = o, set()
            while p and p.cha_id and p.id not in da:  # không cho vòng lặp
                da.add(p.id)
                if p.cha_id == id_:
                    raise HTTPException(400, "Không chọn nhóm con làm nhóm cha.")
                p = s.get(NhomQuyen, p.cha_id)
        n.cha_id = cha
    if "quyen" in du_lieu:
        if n.khoa:
            raise HTTPException(400, "Nhóm Admin luôn đủ quyền, không sửa ô quyền được.")
        moi = Q.lam_sach(du_lieu["quyen"] if isinstance(du_lieu["quyen"], dict) else {})
        Q.kiem_khong_leo_quyen(nd.la_admin(), nd.quyen, moi)
        if id_ and nd.thanh_vien and nd.thanh_vien.nhom_quyen_id == id_ and not nd.la_admin():
            raise HTTPException(400, "Không tự sửa quyền nhóm của chính mình (nhờ người trong Nhóm Admin).")
        n.quyen = moi
    if not id_:
        s.add(n)
    s.flush()
    sau = {"ten": n.ten, "cha_id": n.cha_id, "quyen": Q.quyen_cua(n)}
    doi = _doi_quyen(truoc.get("quyen", {}), sau["quyen"])
    ghi_nhat_ky(s, nd, "nhom_quyen", n.id, "sua" if id_ else "tao", truoc=truoc, sau=dict(sau, thay_doi=doi))
    return next(x for x in doc_nhom_quyen(s, cid) if x["id"] == n.id)


def _doi_quyen(cu: dict, moi: dict) -> list[str]:
    """Danh sách ô bật / tắt để ghi nhật ký dễ đọc: '+khach_hang.xoa', '-merge_khach.truy_cap'."""
    ra = []
    for ma in sorted(set(cu) | set(moi)):
        a, b = set(cu.get(ma, [])), set(moi.get(ma, []))
        ra += [f"+{ma}.{c}" for c in sorted(b - a)] + [f"-{ma}.{c}" for c in sorted(a - b)]
    return ra


def xoa_nhom_quyen(s: Session, nd: NguoiDangDung, id_: int):
    nd.can("quan_ly_quyen", Q.X, "Nhóm quyền của bạn không được xoá nhóm quyền.")
    n = s.get(NhomQuyen, id_)
    if not n or n.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy nhóm quyền.")
    if n.khoa:
        raise HTTPException(400, "Không xoá Nhóm Admin.")
    if not nd.la_admin():
        Q.kiem_khong_leo_quyen(False, nd.quyen, Q.quyen_cua(n))
    if s.scalar(select(func.count()).select_from(ThanhVien).where(ThanhVien.nhom_quyen_id == id_)):
        raise HTTPException(409, "Nhóm còn người dùng (kể cả người đã nghỉ) — chuyển họ sang nhóm khác trước.")
    s.execute(update(NhomQuyen).where(NhomQuyen.cha_id == id_).values(cha_id=n.cha_id))
    s.delete(n)
    ghi_nhat_ky(s, nd, "nhom_quyen", id_, "xoa", truoc={"ten": n.ten, "quyen": Q.quyen_cua(n)})
    return {"xoa": True}


# ================================================================ người dùng
def _kiem_nhom_gan(s: Session, nd: NguoiDangDung, nhom_id) -> NhomQuyen:
    n = s.get(NhomQuyen, nhom_id) if nhom_id else None
    if not n or n.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(400, "Chưa chọn nhóm quyền (hoặc nhóm không hợp lệ).")
    Q.kiem_khong_leo_quyen(nd.la_admin(), nd.quyen, Q.quyen_cua(n), n.khoa)
    return n


def _kiem_phong(s: Session, nd: NguoiDangDung, bp) -> BoPhan:
    b = s.get(BoPhan, bp) if bp else None
    if not b or b.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(400, "Chưa chọn phòng ban (hoặc phòng ban không hợp lệ).")
    return b


def _con_admin_khac(s: Session, cong_ty_id: int, tru_nguoi_id: int) -> bool:
    return bool(s.scalar(select(func.count()).select_from(ThanhVien).join(NhomQuyen, NhomQuyen.id == ThanhVien.nhom_quyen_id)
                         .where(ThanhVien.cong_ty_id == cong_ty_id, ThanhVien.dang_dung.is_(True), NhomQuyen.khoa.is_(True),
                                ThanhVien.nguoi_dung_id != tru_nguoi_id)))


def _ma_tiep_thi_moi(s: Session, cong_ty_id: int) -> str:
    s.execute(update(CongTy).where(CongTy.id == cong_ty_id)
              .values(so_dem_tiep_thi=func.coalesce(CongTy.so_dem_tiep_thi, 0) + 1))
    ct = s.get(CongTy, cong_ty_id)
    s.refresh(ct)
    return f"UC{ct.so_dem_tiep_thi:04d}"


def _sdt_nhe(v) -> str:
    v = re.sub(r"[^\d+]", "", str(v or ""))[:20]
    return v


def luu_nguoi_dung(s: Session, nd: NguoiDangDung, du_lieu: dict, nguoi_id: int | None = None) -> dict:
    cid = nd.cong_ty_id
    if nguoi_id is None:
        nd.can("quan_ly_nguoi_dung", Q.TH, "Nhóm quyền của bạn không được thêm người dùng.")
        ten_dn = re.sub(r"\s+", "", str(du_lieu.get("ten_dang_nhap", "")).lower())
        if not re.fullmatch(r"[a-z0-9._-]{3,40}", ten_dn):
            raise HTTPException(400, "Tên đăng nhập 3–40 ký tự: chữ thường không dấu, số, dấu . _ -")
        nhom = _kiem_nhom_gan(s, nd, du_lieu.get("nhom_quyen_id"))
        bp = _kiem_phong(s, nd, du_lieu.get("bo_phan_id"))
        n = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten_dn))
        if n and s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == n.id, ThanhVien.cong_ty_id == cid)):
            raise HTTPException(409, "Tên đăng nhập đã có trong công ty này.")
        if not n:
            # Người mới hoàn toàn. Người đã có ở công ty kia thì chỉ thêm vào công ty này, giữ mật khẩu cũ.
            ho_dem, ten = _chuoi(du_lieu.get("ho_dem"), 150), _chuoi(du_lieu.get("ten"), 60)
            if not ho_dem or not ten:
                raise HTTPException(400, "Chưa nhập Họ đệm / Tên.")
            if du_lieu.get("gioi_tinh") not in GIOI_TINH:
                raise HTTPException(400, "Chưa chọn giới tính.")
            mk = str(du_lieu.get("mat_khau", ""))
            kiem_do_manh(mk)
            if "nhap_lai_mat_khau" in du_lieu and du_lieu["nhap_lai_mat_khau"] != mk:
                raise HTTPException(400, "Nhập lại mật khẩu không khớp.")
            n = NguoiDung(ten_dang_nhap=ten_dn, ho_ten=f"{ho_dem} {ten}", ho_dem=ho_dem, ten=ten,
                          gioi_tinh=du_lieu["gioi_tinh"], email=_chuoi(du_lieu.get("email"), 200),
                          di_dong=_sdt_nhe(du_lieu.get("di_dong")), mat_khau=bam_mat_khau(mk))
            s.add(n)
            s.flush()
        chuc_vu = _chuoi(du_lieu.get("chuc_vu"), 120)
        if not chuc_vu:
            raise HTTPException(400, "Chưa chọn chức vụ.")
        tv = ThanhVien(nguoi_dung_id=n.id, cong_ty_id=cid, nhom_quyen_id=nhom.id, bo_phan_id=bp.id, chuc_vu=chuc_vu,
                       may_le=_chuoi(du_lieu.get("may_le"), 20), ma_tiep_thi=_ma_tiep_thi_moi(s, cid))
        s.add(tv)
        s.flush()
        ghi_nhat_ky(s, nd, "nguoi_dung", n.id, "tao", sau={"ten_dang_nhap": n.ten_dang_nhap, "nhom_quyen": nhom.ten,
                                                         "bo_phan_id": bp.id})
        return {"id": n.id}

    nd.can("quan_ly_nguoi_dung", Q.S, "Nhóm quyền của bạn không được sửa người dùng.")
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == cid))
    n = s.get(NguoiDung, nguoi_id)
    if not tv or not n:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    cu_nhom = s.get(NhomQuyen, tv.nhom_quyen_id) if tv.nhom_quyen_id else None
    if cu_nhom and not nd.la_admin():
        # Không sửa người đang có quyền lớn hơn mình (vd đổi mật khẩu của Admin để chiếm tài khoản).
        Q.kiem_khong_leo_quyen(False, nd.quyen, Q.quyen_cua(cu_nhom), cu_nhom.khoa)
    truoc = {"nhom_quyen_id": tv.nhom_quyen_id, "bo_phan_id": tv.bo_phan_id, "chuc_vu": tv.chuc_vu,
             "dang_dung": tv.dang_dung}
    la_minh = nguoi_id == nd.nguoi.id
    # 10/12/2026 (kiểm thử KT-01): 1 người làm ở cả 2 công ty vẫn là MỘT tài khoản. Họ tên / email / số điện thoại / mật khẩu là của
    # chính người đó (comment lúc thêm: "người đã có ở công ty kia thì chỉ thêm vào, giữ mật khẩu cũ") — Quản trị công ty này chỉ được sửa
    # phần của công ty mình (nhóm quyền, phòng ban, chức vụ, máy lẻ, nghỉ việc). Không thì Quản trị VENTEK "thêm" tên 1 Admin TAHICO rồi đổi
    # mật khẩu là chiếm được tài khoản đó bên TAHICO. Giá trị giữ nguyên (giao diện gửi cả form) thì vẫn cho qua.
    if not la_minh and s.scalar(select(ThanhVien.id).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id != cid).limit(1)):
        doi = []
        if du_lieu.get("mat_khau"):
            doi.append("mật khẩu")
        for truong, ten_truong, chuan in (("ho_dem", "họ đệm", lambda v: _chuoi(v, 150)), ("ten", "tên", lambda v: _chuoi(v, 60)),
                                          ("gioi_tinh", "giới tính", lambda v: v), ("email", "email", lambda v: _chuoi(v, 200)),
                                          ("di_dong", "số điện thoại", _sdt_nhe)):
            if truong in du_lieu and (chuan(du_lieu[truong]) or "") != (getattr(n, truong) or ""):
                doi.append(ten_truong)
        if "ho_ten" in du_lieu and "ho_dem" not in du_lieu and "ten" not in du_lieu and _chuoi(du_lieu["ho_ten"], 200) not in ("", n.ho_ten):
            doi.append("họ tên")
        if doi:
            raise HTTPException(403, "Người này còn làm ở công ty khác nên " + ", ".join(doi) + " là của chính họ — bạn chỉ sửa được nhóm quyền, "
                                "phòng ban, chức vụ. Nhờ họ tự đổi (menu Đổi mật khẩu).")
    if "nhom_quyen_id" in du_lieu and du_lieu["nhom_quyen_id"] != tv.nhom_quyen_id:
        if la_minh:
            raise HTTPException(400, "Không tự đổi nhóm quyền của chính mình (nhờ người khác có quyền).")
        moi = _kiem_nhom_gan(s, nd, du_lieu["nhom_quyen_id"])
        if cu_nhom and cu_nhom.khoa and not moi.khoa and not _con_admin_khac(s, cid, nguoi_id):
            raise HTTPException(400, "Đây là người cuối cùng trong Nhóm Admin — thêm Admin khác trước.")
        tv.nhom_quyen_id = moi.id
    if "dang_dung" in du_lieu and bool(du_lieu["dang_dung"]) != tv.dang_dung:
        if la_minh:
            raise HTTPException(400, "Không tự khoá chính mình.")
        if du_lieu["dang_dung"]:
            tv.dang_dung, tv.nghi_luc = True, None
        else:
            if cu_nhom and cu_nhom.khoa and not _con_admin_khac(s, cid, nguoi_id):
                raise HTTPException(400, "Đây là người cuối cùng trong Nhóm Admin — thêm Admin khác trước.")
            tv.dang_dung, tv.nghi_luc = False, bay_gio()
    if "bo_phan_id" in du_lieu:
        tv.bo_phan_id = _kiem_phong(s, nd, du_lieu["bo_phan_id"]).id
    if "chuc_vu" in du_lieu:
        if not _chuoi(du_lieu["chuc_vu"], 120):
            raise HTTPException(400, "Chưa chọn chức vụ.")
        tv.chuc_vu = _chuoi(du_lieu["chuc_vu"], 120)
    if "may_le" in du_lieu:
        tv.may_le = _chuoi(du_lieu["may_le"], 20)
    if "ho_dem" in du_lieu or "ten" in du_lieu:
        ho_dem = _chuoi(du_lieu.get("ho_dem", n.ho_dem), 150)
        ten = _chuoi(du_lieu.get("ten", n.ten), 60)
        if not ho_dem or not ten:
            raise HTTPException(400, "Họ đệm / Tên không được để trống.")
        n.ho_dem, n.ten, n.ho_ten = ho_dem, ten, f"{ho_dem} {ten}"
    elif _chuoi(du_lieu.get("ho_ten"), 200):
        n.ho_ten = _chuoi(du_lieu["ho_ten"], 200)
    if "gioi_tinh" in du_lieu:
        if du_lieu["gioi_tinh"] not in GIOI_TINH:
            raise HTTPException(400, "Giới tính không hợp lệ.")
        n.gioi_tinh = du_lieu["gioi_tinh"]
    if "email" in du_lieu:
        n.email = _chuoi(du_lieu["email"], 200)
    if "di_dong" in du_lieu:
        n.di_dong = _sdt_nhe(du_lieu["di_dong"])
    if du_lieu.get("mat_khau"):
        kiem_do_manh(du_lieu["mat_khau"])
        if "nhap_lai_mat_khau" in du_lieu and du_lieu["nhap_lai_mat_khau"] != du_lieu["mat_khau"]:
            raise HTTPException(400, "Nhập lại mật khẩu không khớp.")
        n.mat_khau = bam_mat_khau(du_lieu["mat_khau"])
        huy_phien_cua(s, n.id, nd.phien.id if (la_minh and nd.phien) else None)  # KT-03: đặt lại mật khẩu thì đá phiên đang mở
    ghi_nhat_ky(s, nd, "nguoi_dung", n.id, "sua", truoc=truoc,
                sau={"nhom_quyen_id": tv.nhom_quyen_id, "bo_phan_id": tv.bo_phan_id, "chuc_vu": tv.chuc_vu,
                     "dang_dung": tv.dang_dung, "doi_mat_khau": bool(du_lieu.get("mat_khau"))})
    return {"id": n.id}


def cho_nghi_viec(s: Session, nd: NguoiDangDung, nguoi_id: int, nhan_id: int | None) -> dict:
    """Nghỉ việc: chuyển hết khách đang phụ trách cho người nhận (ghi nhật ký từng khách) rồi khoá ở công ty này.

    Getfly không có luồng này (TAHICO đang chuyển tay / qua chiến dịch "Chuyển data của A qua B").
    """
    nd.can("quan_ly_nguoi_dung", Q.S, "Nhóm quyền của bạn không được sửa người dùng.")
    cid = nd.cong_ty_id
    if nguoi_id == nd.nguoi.id:
        raise HTTPException(400, "Không tự cho mình nghỉ.")
    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == cid))
    if not tv:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    cu_nhom = s.get(NhomQuyen, tv.nhom_quyen_id) if tv.nhom_quyen_id else None
    if cu_nhom and not nd.la_admin():
        Q.kiem_khong_leo_quyen(False, nd.quyen, Q.quyen_cua(cu_nhom), cu_nhom.khoa)
    if cu_nhom and cu_nhom.khoa and not _con_admin_khac(s, cid, nguoi_id):
        raise HTTPException(400, "Đây là người cuối cùng trong Nhóm Admin — thêm Admin khác trước.")
    khach = s.scalars(select(KhachHang).where(KhachHang.cong_ty_id == cid, KhachHang.phu_trach_id == nguoi_id,
                                              KhachHang.xoa_luc.is_(None))).all()
    if khach:
        if not nhan_id or nhan_id == nguoi_id:
            raise HTTPException(400, f"Người này đang phụ trách {len(khach)} khách — chọn người nhận.")
        nhan = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nhan_id, ThanhVien.cong_ty_id == cid,
                                                ThanhVien.dang_dung.is_(True)))
        if not nhan:
            raise HTTPException(400, "Người nhận không thuộc công ty hoặc đã nghỉ.")
        ten_cu = s.get(NguoiDung, nguoi_id).ho_ten
        ten_moi = s.get(NguoiDung, nhan_id).ho_ten
        for k in khach:
            ghi_nhat_ky(s, nd, "khach", k.id, "doi_phu_trach", {"phu_trach_id": nguoi_id}, {"phu_trach_id": nhan_id})
            k.phu_trach_id, k.sua_luc = nhan_id, bay_gio()
            _he_thong(s, k, nd, f"Đổi người phụ trách: {ten_cu} -> {ten_moi} (người cũ nghỉ việc)")
    tv.dang_dung, tv.nghi_luc = False, bay_gio()
    s.execute(update(BoPhan).where(BoPhan.cong_ty_id == cid, BoPhan.truong_phong_id == nguoi_id).values(truong_phong_id=None))
    ghi_nhat_ky(s, nd, "nguoi_dung", nguoi_id, "nghi_viec", sau={"nhan_id": nhan_id, "so_khach": len(khach)})
    return {"so_khach_chuyen": len(khach)}


# ================================================================ cấu hình hệ thống
def luu_quy_tac_ma(s: Session, nd: NguoiDangDung, du_lieu: dict) -> dict:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    ct = s.get(CongTy, nd.cong_ty_id)
    tien_to = _chuoi(du_lieu.get("tien_to_ma_kh", ct.tien_to_ma_kh), 10)
    ngan = str(du_lieu.get("ngan_ma_kh", ct.ngan_ma_kh if ct.ngan_ma_kh is not None else "/"))
    if not re.fullmatch(r"[A-Za-z0-9]{1,10}", tien_to):
        raise HTTPException(400, "Tiền tố chỉ gồm chữ không dấu / số, 1–10 ký tự.")
    if ngan not in ("/", "-", ".", ""):
        raise HTTPException(400, "Dấu ngăn chỉ chọn / - . hoặc không có.")
    truoc = {"tien_to_ma_kh": ct.tien_to_ma_kh, "ngan_ma_kh": ct.ngan_ma_kh}
    ct.tien_to_ma_kh, ct.ngan_ma_kh = tien_to.upper(), ngan
    ghi_nhat_ky(s, nd, "cong_ty", ct.id, "quy_tac_ma", truoc=truoc, sau={"tien_to_ma_kh": ct.tien_to_ma_kh, "ngan_ma_kh": ngan})
    return {"tien_to_ma_kh": ct.tien_to_ma_kh, "ngan_ma_kh": ngan}


def luu_cau_hinh_truong(s: Session, nd: NguoiDangDung, du_lieu: dict) -> dict:
    """Định nghĩa dữ liệu -> trường hệ thống: đổi tên hiển thị / bắt buộc / ẩn (05/12/2026 Lượt 1)."""
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM.")
    ct = s.get(CongTy, nd.cong_ty_id)
    cu = dict(ct.cau_hinh_truong or {})
    doi = {m: d for m, _, d in K.TRUONG_HE_THONG}
    for ma, c in (du_lieu or {}).items():
        if ma not in doi or not isinstance(c, dict):
            raise HTTPException(400, f"Không có trường hệ thống '{ma}'.")
        moi = dict(cu.get(ma) or {})
        if "ten" in c:
            moi["ten"] = _chuoi(c["ten"], 120)
        if doi[ma]:
            if "bat_buoc" in c:
                moi["bat_buoc"] = bool(c["bat_buoc"])
            if "an" in c:
                moi["an"] = bool(c["an"])
            if moi.get("an") and moi.get("bat_buoc"):
                raise HTTPException(400, "Trường đã ẩn thì không bắt buộc được.")
        cu[ma] = moi
    truoc = ct.cau_hinh_truong or {}
    ct.cau_hinh_truong = cu
    ghi_nhat_ky(s, nd, "cong_ty", ct.id, "cau_hinh_truong", truoc=truoc, sau=cu)
    return K.cau_hinh_truong(s, ct.id)
