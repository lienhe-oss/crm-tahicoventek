"""Thông tin công ty / pháp nhân bán hàng — 08/12/2026 Lượt 4F (DAC_TA_LUOT_4.md mục 4F).

1 công ty CRM (vd VENTEK) có thể xuất hoá đơn / ký hợp đồng bằng nhiều pháp nhân -> danh sách pháp nhân, 1 cái "mặc định".
Mẫu in (báo giá, đơn, phiếu thu, biên bản giao nhận, hợp đồng) lấy logo + tên + địa chỉ + MST + tài khoản + người đại diện từ đây;
hợp đồng / mọi mẫu in chọn được pháp nhân bên bán (phần mềm cũ cố định 1 pháp nhân).
- Xem: ai đăng nhập công ty đều xem được (cần để in). Thêm / sửa / ẩn: quyền Sửa ở "Cài đặt CRM".
- Không xoá hẳn (mẫu in cũ có thể đang dùng) -> "Ẩn". Pháp nhân đầu tiên tự là mặc định; chọn mặc định mới thì bỏ cái cũ.
"""
import re

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import khach as K
from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import CongTy, PhapNhan, bay_gio

TRUONG = {"ten": ("Tên pháp nhân", 255), "dia_chi": ("Địa chỉ", 500), "mst": ("Mã số thuế", 30), "dien_thoai": ("Điện thoại", 50),
          "email": ("Email", 120), "website": ("Website", 200), "so_tk": ("Số tài khoản", 50), "ngan_hang": ("Ngân hàng", 200),
          "nguoi_dai_dien": ("Người đại diện", 120), "chuc_vu": ("Chức vụ người đại diện", 120)}
LOGO_TOI_DA = 400_000  # ký tự data URL (~300 KB ảnh)
_RE_LOGO = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=\s]+$")


def pn_dict(p: PhapNhan) -> dict:
    d = {f: getattr(p, f) or "" for f in TRUONG}
    d.update({"id": p.id, "logo": p.logo or "", "mac_dinh": bool(p.mac_dinh), "an": bool(p.an)})
    return d


def ds(s: Session, nd: NguoiDangDung, ca_an: bool = False) -> dict:
    dk = [PhapNhan.cong_ty_id == nd.cong_ty_id]
    if not (ca_an and nd.co("cai_dat_crm", Q.T)):  # cái đã ẩn: chỉ người vào được Cài đặt CRM thấy
        dk.append(PhapNhan.an.is_not(True))
    ra = [pn_dict(p) for p in s.scalars(select(PhapNhan).where(*dk).order_by(PhapNhan.mac_dinh.desc(), PhapNhan.id))]
    return {"phap_nhan": ra, "sua_duoc": nd.co("cai_dat_crm", Q.S), "ten_cong_ty": s.get(CongTy, nd.cong_ty_id).ten}


def lay(s: Session, nd: NguoiDangDung, pid: int) -> PhapNhan:
    p = s.get(PhapNhan, pid)
    if not p or p.cong_ty_id != nd.cong_ty_id:
        raise HTTPException(404, "Không tìm thấy pháp nhân.")
    return p


def _chuan(d: dict) -> dict:
    o = {}
    for f, (ten, dai) in TRUONG.items():
        v = str(d.get(f) or "").strip()
        if len(v) > dai:
            raise HTTPException(400, f"{ten} tối đa {dai} ký tự.")
        o[f] = v
    if not o["ten"]:
        raise HTTPException(400, "Chưa nhập tên pháp nhân.")
    logo = str(d.get("logo") or "").strip()
    if logo:
        if len(logo) > LOGO_TOI_DA:
            raise HTTPException(400, "Logo quá lớn — chọn ảnh dưới 300 KB.")
        if not _RE_LOGO.match(logo):
            raise HTTPException(400, "Logo phải là ảnh PNG / JPG / WEBP / GIF.")
    o["logo"] = logo
    return o


def _bo_mac_dinh_khac(s: Session, p: PhapNhan):
    for x in s.scalars(select(PhapNhan).where(PhapNhan.cong_ty_id == p.cong_ty_id, PhapNhan.id != p.id, PhapNhan.mac_dinh.is_(True))):
        x.mac_dinh = False


def luu(s: Session, nd: NguoiDangDung, d: dict, p: PhapNhan | None = None) -> PhapNhan:
    nd.can("cai_dat_crm", Q.S, "Nhóm quyền của bạn không được sửa Cài đặt CRM (thông tin công ty).")
    o = _chuan(d)
    truoc = pn_dict(p) if p else None
    if p is None:
        dang_co = s.scalar(select(func.count()).select_from(PhapNhan).where(PhapNhan.cong_ty_id == nd.cong_ty_id, PhapNhan.an.is_not(True)))
        p = PhapNhan(cong_ty_id=nd.cong_ty_id, mac_dinh=not dang_co, an=False)
        s.add(p)
    for f, v in o.items():
        setattr(p, f, v)
    if d.get("mac_dinh"):
        p.mac_dinh, p.an = True, False
    if "an" in d and truoc is not None:
        p.an = bool(d.get("an"))
        if p.an:
            p.mac_dinh = False
    p.sua_luc = bay_gio()
    s.flush()
    if p.mac_dinh:
        _bo_mac_dinh_khac(s, p)
    sau = pn_dict(p)
    an_logo = lambda x: {k: (v if k != "logo" else ("(có)" if v else "")) for k, v in x.items()}  # noqa: E731 — không ghi ảnh vào nhật ký
    if truoc is None:
        K.ghi_nhat_ky(s, nd, "phap_nhan", p.id, "tao", sau=an_logo(sau))
    else:
        doi = {k for k in sau if sau[k] != truoc[k]}
        if doi:
            K.ghi_nhat_ky(s, nd, "phap_nhan", p.id, "sua", truoc={k: an_logo(truoc)[k] for k in doi}, sau={k: an_logo(sau)[k] for k in doi})
    return p
