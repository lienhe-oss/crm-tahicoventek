"""Cài đặt (chỉ Quản trị): người dùng, bộ phận, giai đoạn, nguồn, nhóm khách, trường riêng, mẫu trao đổi."""
import re

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .bao_mat import NguoiDangDung, bam_mat_khau, kiem_do_manh
from .khach import ghi_nhat_ky
from .models import (KIEU_TRUONG, QUAN_TRI, VAI_TRO, BoPhan, GiaiDoan, KhachHang, MauTraoDoi, NguoiDung, NguonKhach,
                     NhomKhach, ThanhVien, TruongRieng)

# Danh mục sửa chung 1 kiểu: bảng + các trường được sửa.
DANH_MUC = {
    "giai_doan": (GiaiDoan, ("ten", "dinh_nghia", "mau", "thu_tu", "mac_dinh", "can_ly_do", "an")),
    "nguon": (NguonKhach, ("ten", "thu_tu", "an")),
    "nhom": (NhomKhach, ("ten", "thu_tu", "an")),
    "bo_phan": (BoPhan, ("ten", "cha_id", "thu_tu")),
    "truong_rieng": (TruongRieng, ("ten", "kieu", "lua_chon", "bat_buoc", "thu_tu", "an")),
    "mau_trao_doi": (MauTraoDoi, ("ten", "noi_dung")),
}


def _dict(o) -> dict:
    return {c.name: getattr(o, c.name) for c in o.__table__.columns}


def doc_cau_hinh(s: Session, cong_ty_id: int) -> dict:
    ra = {}
    for ten, (bang, _) in DANH_MUC.items():
        q = select(bang).where(bang.cong_ty_id == cong_ty_id)
        if hasattr(bang, "thu_tu"):
            q = q.order_by(bang.thu_tu, bang.id)
        ra[ten] = [_dict(o) for o in s.scalars(q)]
    ra["nguoi_dung"] = [
        {"id": n.id, "ho_ten": n.ho_ten, "ten_dang_nhap": n.ten_dang_nhap, "vai_tro": tv.vai_tro,
         "bo_phan_id": tv.bo_phan_id, "dang_dung": tv.dang_dung and n.dang_dung}
        for tv, n in s.execute(select(ThanhVien, NguoiDung).join(NguoiDung, NguoiDung.id == ThanhVien.nguoi_dung_id)
                               .where(ThanhVien.cong_ty_id == cong_ty_id).order_by(NguoiDung.ho_ten))]
    return ra


def _kiem_gia_tri(ten: str, du_lieu: dict):
    if "ten" in du_lieu and not str(du_lieu["ten"]).strip():
        raise HTTPException(400, "Tên không được để trống.")
    if ten == "truong_rieng":
        if "kieu" in du_lieu and du_lieu["kieu"] not in KIEU_TRUONG:
            raise HTTPException(400, "Kiểu trường không hợp lệ.")
        if "lua_chon" in du_lieu and not isinstance(du_lieu["lua_chon"], list):
            raise HTTPException(400, "Danh sách chọn phải là danh sách.")
    if ten == "giai_doan" and "mau" in du_lieu and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(du_lieu["mau"])):
        raise HTTPException(400, "Màu phải dạng #RRGGBB.")


def luu_danh_muc(s: Session, nd: NguoiDangDung, ten: str, du_lieu: dict, id_: int | None = None) -> dict:
    nd.can_quan_tri()
    if ten not in DANH_MUC:
        raise HTTPException(404, "Không có danh mục này.")
    bang, truong = DANH_MUC[ten]
    _kiem_gia_tri(ten, du_lieu)
    if id_:
        o = s.get(bang, id_)
        if not o or o.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(404, "Không tìm thấy.")
        truoc = _dict(o)
    else:
        if not str(du_lieu.get("ten", "")).strip():
            raise HTTPException(400, "Chưa nhập tên.")
        o = bang(cong_ty_id=nd.cong_ty_id)
        if ten == "truong_rieng":
            # Mã trường sinh từ tên, cố định mãi (dữ liệu khách lưu theo mã) -> đổi tên không mất dữ liệu.
            o.ma = _ma_tu_ten(s, nd.cong_ty_id, du_lieu["ten"])
        s.add(o)
        truoc = {}
    for f in truong:
        if f in du_lieu:
            setattr(o, f, du_lieu[f].strip() if isinstance(du_lieu[f], str) else du_lieu[f])
    if ten == "bo_phan" and o.cha_id:
        cha = s.get(BoPhan, o.cha_id)
        if not cha or cha.cong_ty_id != nd.cong_ty_id or cha.id == o.id:
            raise HTTPException(400, "Bộ phận cha không hợp lệ.")
    s.flush()
    if ten == "giai_doan" and o.mac_dinh:
        for g in s.scalars(select(GiaiDoan).where(GiaiDoan.cong_ty_id == nd.cong_ty_id, GiaiDoan.id != o.id)):
            g.mac_dinh = False
    ghi_nhat_ky(s, nd, ten, o.id, "sua" if id_ else "tao", truoc=truoc, sau=_dict(o))
    return _dict(o)


def _ma_tu_ten(s: Session, cong_ty_id: int, ten: str) -> str:
    import unicodedata
    goc = unicodedata.normalize("NFD", ten.replace("đ", "d").replace("Đ", "D"))
    goc = re.sub(r"[^a-z0-9]+", "_", "".join(c for c in goc if unicodedata.category(c) != "Mn").lower()).strip("_")
    goc = (goc or "truong")[:40]
    ma, i = goc, 2
    while s.scalar(select(TruongRieng).where(TruongRieng.cong_ty_id == cong_ty_id, TruongRieng.ma == ma)):
        ma, i = f"{goc}_{i}", i + 1
    return ma


def xoa_danh_muc(s: Session, nd: NguoiDangDung, ten: str, id_: int):
    """Không xoá hẳn danh mục đang có khách dùng — ẩn đi (giữ dữ liệu cũ)."""
    nd.can_quan_tri()
    if ten not in DANH_MUC:
        raise HTTPException(404, "Không có danh mục này.")
    bang, truong = DANH_MUC[ten]
    o = s.get(bang, id_)
    if not o or o.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy.")
    cot = {"giai_doan": KhachHang.giai_doan_id, "nguon": KhachHang.nguon_id, "nhom": KhachHang.nhom_id}.get(ten)
    dang_dung = cot is not None and s.scalar(select(func.count()).where(cot == id_)) > 0
    if ten == "truong_rieng" or dang_dung:
        if "an" not in truong:
            raise HTTPException(409, "Đang có dữ liệu dùng mục này, không xoá được.")
        o.an = True
        ghi_nhat_ky(s, nd, ten, o.id, "an")
        return {"an": True}
    if ten == "bo_phan" and s.scalar(select(func.count()).select_from(ThanhVien).where(ThanhVien.bo_phan_id == id_)):
        raise HTTPException(409, "Bộ phận còn người, chuyển người sang bộ phận khác trước.")
    if ten == "giai_doan" and o.mac_dinh:
        raise HTTPException(409, "Đây là giai đoạn mặc định cho khách mới — chọn giai đoạn mặc định khác trước.")
    s.delete(o)
    ghi_nhat_ky(s, nd, ten, id_, "xoa", truoc=_dict(o))
    return {"xoa": True}


# ---------------------------------------------------------------- người dùng
def luu_nguoi_dung(s: Session, nd: NguoiDangDung, du_lieu: dict, nguoi_id: int | None = None) -> dict:
    nd.can_quan_tri()
    vai_tro = du_lieu.get("vai_tro")
    if vai_tro is not None and vai_tro not in VAI_TRO:
        raise HTTPException(400, "Vai trò không hợp lệ.")
    bp = du_lieu.get("bo_phan_id")
    if bp:
        o = s.get(BoPhan, bp)
        if not o or o.cong_ty_id != nd.cong_ty_id:
            raise HTTPException(400, "Bộ phận không hợp lệ.")
    if nguoi_id is None:
        ten = re.sub(r"\s+", "", str(du_lieu.get("ten_dang_nhap", "")).lower())
        if not re.fullmatch(r"[a-z0-9._-]{3,40}", ten):
            raise HTTPException(400, "Tên đăng nhập 3–40 ký tự: chữ thường không dấu, số, dấu . _ -")
        n = s.scalar(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten))
        if n and s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == n.id,
                                                  ThanhVien.cong_ty_id == nd.cong_ty_id)):
            raise HTTPException(409, "Tên đăng nhập đã có trong công ty này.")
        if not n:
            # Người mới hoàn toàn. Người đã có ở công ty kia thì chỉ thêm vào công ty này, giữ mật khẩu cũ.
            if not str(du_lieu.get("ho_ten", "")).strip():
                raise HTTPException(400, "Chưa nhập họ tên.")
            kiem_do_manh(du_lieu.get("mat_khau", ""))
            n = NguoiDung(ten_dang_nhap=ten, ho_ten=du_lieu["ho_ten"].strip(), mat_khau=bam_mat_khau(du_lieu["mat_khau"]))
            s.add(n)
            s.flush()
        tv = ThanhVien(nguoi_dung_id=n.id, cong_ty_id=nd.cong_ty_id, vai_tro=vai_tro or "nhan_vien", bo_phan_id=bp)
        s.add(tv)
        s.flush()
        ghi_nhat_ky(s, nd, "nguoi_dung", n.id, "tao", sau={"ten_dang_nhap": n.ten_dang_nhap, "vai_tro": tv.vai_tro})
        return {"id": n.id}

    tv = s.scalar(select(ThanhVien).where(ThanhVien.nguoi_dung_id == nguoi_id, ThanhVien.cong_ty_id == nd.cong_ty_id))
    n = s.get(NguoiDung, nguoi_id)
    if not tv or not n:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    truoc = {"vai_tro": tv.vai_tro, "bo_phan_id": tv.bo_phan_id, "dang_dung": tv.dang_dung}
    tu_ha_quyen = nguoi_id == nd.nguoi.id and (
        (vai_tro and vai_tro != QUAN_TRI) or du_lieu.get("dang_dung") is False)
    if tu_ha_quyen:
        raise HTTPException(400, "Không tự bỏ quyền Quản trị / tự khoá chính mình (nhờ Quản trị khác).")
    if vai_tro:
        tv.vai_tro = vai_tro
    if "bo_phan_id" in du_lieu:
        tv.bo_phan_id = bp
    if "dang_dung" in du_lieu:
        tv.dang_dung = bool(du_lieu["dang_dung"])
    if du_lieu.get("ho_ten", "").strip():
        n.ho_ten = du_lieu["ho_ten"].strip()
    if du_lieu.get("mat_khau"):
        kiem_do_manh(du_lieu["mat_khau"])
        n.mat_khau = bam_mat_khau(du_lieu["mat_khau"])
    ghi_nhat_ky(s, nd, "nguoi_dung", n.id, "sua", truoc=truoc,
                sau={"vai_tro": tv.vai_tro, "bo_phan_id": tv.bo_phan_id, "dang_dung": tv.dang_dung,
                     "doi_mat_khau": bool(du_lieu.get("mat_khau"))})
    return {"id": n.id}
