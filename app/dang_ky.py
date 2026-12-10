"""Tự đăng ký tài khoản ở trang đăng nhập (10/12/2026, Duy: "làm phần đăng ký, chọn TAHICO hay VENTEK", chọn cách "chờ Quản trị duyệt").

Luồng: người lạ điền form (chọn công ty) -> chỉ tạo YÊU CẦU (chưa phải tài khoản, chưa thấy gì) -> Quản trị công ty đó thấy ở
Cài đặt -> Người dùng, chọn nhóm quyền + phòng ban + chức vụ rồi Duyệt (lúc đó mới tạo tài khoản) hoặc Từ chối.

An toàn (học từ kiểm thử KT-01 / KT-04):
- Trả lời GIỐNG HỆT dù tên đăng nhập đã có hay chưa (không dò được tên nào có thật) và luôn băm mật khẩu (thời gian như nhau).
- Tên đã có tài khoản thì KHÔNG lưu yêu cầu (không để ai "xin kéo" tài khoản người khác vào công ty); Quản trị dùng "Thêm người dùng".
- Giới hạn: 5 lần gửi / giờ / địa chỉ, tối đa 200 yêu cầu chờ mỗi công ty; Quản trị bật / tắt cả tính năng bằng CRM_DANG_KY (mặc định bật).
- Người duyệt không gán được nhóm quyền cao hơn mình (dùng chung kiểm tra của Thêm người dùng)."""
import re

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import bao_mat, cai_dat as CD, quyen as Q
from .bao_mat import NguoiDangDung
from .khach import ghi_nhat_ky
from .models import CongTy, NguoiDung, ThanhVien, YeuCauDangKy, bay_gio

TOI_DA_CHO = 200
THONG_DIEP = "Đã gửi yêu cầu đăng ký. Quản trị công ty đã chọn sẽ xem và duyệt — khi được duyệt bạn đăng nhập bằng tên và mật khẩu vừa đặt."


def bat() -> bool:
    from . import config
    return config.DANG_KY_BAT


def cong_ty_cho_chon(s: Session) -> dict:
    if not bat():
        return {"bat": False, "cong_ty": []}
    return {"bat": True, "cong_ty": [{"id": c.id, "ma": c.ma, "ten": c.ten} for c in s.scalars(select(CongTy).order_by(CongTy.id))]}


def gui(s: Session, ip: str, d: dict) -> dict:
    if not bat():
        raise HTTPException(404, "Không tìm thấy.")
    if bao_mat.dk_bi_khoa(ip):
        raise HTTPException(429, "Gửi đăng ký quá nhiều lần — thử lại sau 1 giờ.")
    bao_mat.dk_ghi(ip)
    ct = s.get(CongTy, d.get("cong_ty_id")) if isinstance(d.get("cong_ty_id"), int) and not isinstance(d.get("cong_ty_id"), bool) else None
    if not ct:
        raise HTTPException(400, "Chưa chọn công ty.")
    ten_dn = re.sub(r"\s+", "", str(d.get("ten_dang_nhap", "")).lower())
    if not re.fullmatch(r"[a-z0-9._-]{3,40}", ten_dn):
        raise HTTPException(400, "Tên đăng nhập 3–40 ký tự: chữ thường không dấu, số, dấu . _ -")
    ho_dem, ten = CD._chuoi(d.get("ho_dem"), 150), CD._chuoi(d.get("ten"), 60)
    if not ho_dem or not ten:
        raise HTTPException(400, "Chưa nhập Họ đệm / Tên.")
    gt = d.get("gioi_tinh") or ""
    if gt and gt not in CD.GIOI_TINH:
        raise HTTPException(400, "Giới tính không hợp lệ.")
    mk = d.get("mat_khau")
    bao_mat.kiem_do_manh(mk)
    if "nhap_lai_mat_khau" in d and d["nhap_lai_mat_khau"] != mk:
        raise HTTPException(400, "Nhập lại mật khẩu không khớp.")
    da_bam = bao_mat.bam_mat_khau(mk)  # luôn băm: thời gian trả lời như nhau dù tên có sẵn hay không
    ra = {"ok": True, "thong_diep": THONG_DIEP}
    if s.scalar(select(NguoiDung.id).where(NguoiDung.ten_dang_nhap == ten_dn)):
        return ra  # đã có tài khoản: không lưu, không báo (không lộ tên nào có thật)
    cho = s.scalars(select(YeuCauDangKy).where(YeuCauDangKy.cong_ty_id == ct.id, YeuCauDangKy.trang_thai == "cho")).all()
    cu = next((x for x in cho if x.ten_dang_nhap == ten_dn), None)
    if cu is None and len(cho) >= TOI_DA_CHO:
        return ra  # kẻ phá làm đầy danh sách chờ: bỏ qua yêu cầu mới (Quản trị dọn bớt sẽ nhận lại)
    if cu is not None and (cu.ip or "") != ip[:64]:
        # 10/12/2026 (vòng kiểm thử 2): tên đang chờ duyệt thì người ở địa chỉ khác KHÔNG ghi đè được (nếu không, kẻ lạ gửi lại cùng tên + mật khẩu của họ
        # -> Quản trị duyệt nhầm, tài khoản mang tên người thật nhưng mật khẩu của kẻ lạ). Gõ sai muốn sửa: gửi lại từ đúng máy cũ, hoặc nhờ Quản trị từ chối.
        return ra
    y = cu or YeuCauDangKy(cong_ty_id=ct.id, ten_dang_nhap=ten_dn)
    y.ho_dem, y.ten, y.gioi_tinh = ho_dem, ten, gt
    y.email, y.di_dong = CD._chuoi(d.get("email"), 200), CD._sdt_nhe(d.get("di_dong"))
    y.ghi_chu, y.mat_khau, y.ip, y.tao_luc = CD._chuoi(d.get("ghi_chu"), 300), da_bam, ip[:64], bay_gio()
    s.add(y)
    ghi_nhat_ky(s, None, "yeu_cau_dang_ky", None, "gui", sau={"ten_dang_nhap": ten_dn, "ip": ip[:64]}, cong_ty_id=ct.id)
    return ra


def _dict(y: YeuCauDangKy) -> dict:
    return {"id": y.id, "ten_dang_nhap": y.ten_dang_nhap, "ho_dem": y.ho_dem, "ten": y.ten, "ho_ten": f"{y.ho_dem} {y.ten}".strip(), "gioi_tinh": y.gioi_tinh or "",
            "email": y.email or "", "di_dong": y.di_dong or "", "ghi_chu": y.ghi_chu or "", "ip": y.ip or "", "tao_luc": CD._dict(y)["tao_luc"]}


def danh_sach(s: Session, nd: NguoiDangDung) -> list[dict]:
    nd.can("quan_ly_nguoi_dung", Q.TH, "Nhóm quyền của bạn không được duyệt đăng ký.")
    return [_dict(y) for y in s.scalars(select(YeuCauDangKy).where(YeuCauDangKy.cong_ty_id == nd.cong_ty_id, YeuCauDangKy.trang_thai == "cho")
                                         .order_by(YeuCauDangKy.id))]


def _lay(s: Session, nd: NguoiDangDung, yid: int) -> YeuCauDangKy:
    nd.can("quan_ly_nguoi_dung", Q.TH, "Nhóm quyền của bạn không được duyệt đăng ký.")
    y = s.get(YeuCauDangKy, yid)
    if y:
        s.refresh(y, with_for_update=True)  # 10/12/2026: 2 Quản trị bấm Duyệt cùng lúc -> chỉ 1 người thắng (trước đây người thứ 2 gặp lỗi 500)
    if not y or y.cong_ty_id != nd.cong_ty_id or y.trang_thai != "cho":
        raise HTTPException(404, "Không tìm thấy yêu cầu (đã được xử lý?).")
    return y


def duyet(s: Session, nd: NguoiDangDung, yid: int, d: dict) -> dict:
    y = _lay(s, nd, yid)
    nhom = CD._kiem_nhom_gan(s, nd, d.get("nhom_quyen_id"))
    bp = CD._kiem_phong(s, nd, d.get("bo_phan_id"))
    chuc_vu = CD._chuoi(d.get("chuc_vu"), 120)
    if not chuc_vu:
        raise HTTPException(400, "Chưa chọn chức vụ.")
    if s.scalar(select(NguoiDung.id).where(NguoiDung.ten_dang_nhap == y.ten_dang_nhap)):
        raise HTTPException(409, "Tên đăng nhập này đã có tài khoản (có thể do người khác vừa tạo). Từ chối yêu cầu rồi dùng \"Thêm mới\" nếu cần.")
    n = NguoiDung(ten_dang_nhap=y.ten_dang_nhap, ho_ten=f"{y.ho_dem} {y.ten}", ho_dem=y.ho_dem, ten=y.ten, gioi_tinh=y.gioi_tinh or "",
                  email=y.email or "", di_dong=y.di_dong or "", mat_khau=y.mat_khau)
    s.add(n)
    s.flush()
    s.add(ThanhVien(nguoi_dung_id=n.id, cong_ty_id=nd.cong_ty_id, nhom_quyen_id=nhom.id, bo_phan_id=bp.id, chuc_vu=chuc_vu,
                    may_le=CD._chuoi(d.get("may_le"), 20), ma_tiep_thi=CD._ma_tiep_thi_moi(s, nd.cong_ty_id)))
    y.trang_thai, y.xu_ly_boi_id, y.xu_ly_luc, y.mat_khau = "da_duyet", nd.nguoi.id, bay_gio(), ""
    ghi_nhat_ky(s, nd, "yeu_cau_dang_ky", y.id, "duyet", sau={"ten_dang_nhap": n.ten_dang_nhap, "nhom_quyen": nhom.ten, "bo_phan_id": bp.id})
    return {"id": n.id}


def tu_choi(s: Session, nd: NguoiDangDung, yid: int, d: dict) -> dict:
    y = _lay(s, nd, yid)
    y.trang_thai, y.xu_ly_boi_id, y.xu_ly_luc, y.mat_khau = "tu_choi", nd.nguoi.id, bay_gio(), ""
    y.ghi_chu = CD._chuoi(d.get("ly_do"), 300)
    ghi_nhat_ky(s, nd, "yeu_cau_dang_ky", y.id, "tu_choi", sau={"ten_dang_nhap": y.ten_dang_nhap})
    return {"ok": True}
