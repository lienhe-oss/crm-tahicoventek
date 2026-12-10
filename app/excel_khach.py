"""Nhập / xuất Excel khách hàng — 06/12/2026 Lượt 1F.

Nhập 4 bước (giao diện): chọn tệp (+ tải tệp mẫu) -> xem trước -> KIỂM TRA (= chạy thử thật từng dòng rồi bỏ hết, không ghi:
dòng lỗi, trùng khách cũ, trùng trong tệp) -> nhập thật -> kết quả. Giới hạn 2000 dòng / 5 MB, chỉ .xlsx.
- Mỗi dòng chạy trong 1 SAVEPOINT: dòng lỗi được bỏ, không làm hỏng các dòng khác.
- Trùng khách cũ (cùng SĐT hoặc Mã KH): mặc định BỎ QUA; tích "Ghi đè" thì cập nhật các ô CÓ chữ (ô trống không xoá dữ liệu cũ),
  cần quyền sửa khách đó. Trùng email / mã số thuế / SĐT người liên hệ với khách khác -> báo trùng, không nhập.
- Danh mục (nhóm, mô hình, nguồn, mối quan hệ) và người phụ trách dò theo TÊN; tên không có -> dòng lỗi (không tự tạo danh mục).
- Quyền "Import khách hàng" (+ quyền Thêm mới khách). Giao khách cho người khác cần quyền chuyển người phụ trách như form.
Xuất: quyền "Download khách hàng"; đúng cột đang hiện + bộ lọc đang áp (cùng điều kiện với danh sách); ghi nhật ký ai xuất bao nhiêu dòng.
"""
import io
import zipfile
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import khach as K
from . import quyen as Q
from . import sdt as sdt_lib
from .bao_mat import NguoiDangDung
from .models import GiaiDoan, KhachHang, MoHinhKhach, NguoiDung, NguonKhach, NhomKhach, ThanhVien, TruongRieng

TOI_DA_DONG = 2000
TOI_DA_GIAI_NEN = 40 * 1024 * 1024  # tổng cỡ các phần trong tệp .xlsx sau khi giải nén
TOI_DA_DONG_QUET = 50000  # kể cả dòng trống
TOI_DA_BYTE = 5 * 1024 * 1024
TOI_DA_COT = 80
XEM_TRUOC = 20
TOI_DA_BAO = 500  # mỗi danh sách (lỗi / trùng) trả về tối đa chừng này dòng
XUAT_TOI_DA = 20000
GIO_VN = timezone(timedelta(hours=7))
GIOI_TINH = {"nam": "nam", "nữ": "nu", "nu": "nu", "khác": "khac", "khac": "khac"}
TEN_GT = {"nam": "Nam", "nu": "Nữ", "khac": "Khác"}

# Cột nhập: (mã, tên mặc định, tên khác cũng nhận). Cột hệ thống lấy tên Quản trị đã đặt ở Định nghĩa dữ liệu nếu có.
COT_NHAP = [
    ("ma_kh", "Mã KH", ["mã khách", "mã khách hàng", "mã"]),
    ("ten", "Tên KH/DN", ["tên khách hàng", "tên", "họ tên", "tên kh"]),
    ("sdt", "Số ĐT", ["sđt", "số điện thoại", "điện thoại"]),
    ("sdt_phu", "Số ĐT khác", ["sđt khác"]),
    ("email", "Email", []),
    ("dia_chi", "Địa chỉ", []),
    ("tinh", "Tỉnh/TP", ["tỉnh", "tỉnh / tp", "tỉnh/thành phố", "tỉnh / thành phố"]),
    ("quan_huyen", "Quận/Huyện", ["quận / huyện"]),
    ("phuong_xa", "Phường/Xã", ["phường / xã"]),
    ("quoc_gia", "Quốc gia", []),
    ("ma_so_thue", "Mã số thuế", ["mst"]),
    ("gioi_tinh", "Giới tính", []),
    ("ngay_sinh", "Sinh nhật / Ngày thành lập", ["sinh nhật", "ngày sinh", "ngày thành lập"]),
    ("nhom_id", "Nhóm khách hàng", ["nhóm khách"]),
    ("mo_hinh_id", "Mô hình hoạt động", ["loại khách"]),
    ("nguon_ids", "Nguồn", ["nguồn khách"]),
    ("giai_doan_id", "Mối quan hệ", ["mqh", "giai đoạn"]),
    ("ly_do_mqh", "Lý do mối quan hệ", []),
    ("phu_trach_id", "Người phụ trách", ["sales owner", "nhân viên phụ trách", "phụ trách"]),
    ("ghi_chu", "Ghi chú", []),
    ("lh_ten", "Người liên hệ - Tên", ["tên người liên hệ"]),
    ("lh_sdt", "Người liên hệ - Số ĐT", ["sđt người liên hệ"]),
    ("lh_chuc_vu", "Người liên hệ - Chức vụ", []),
    ("lh_email", "Người liên hệ - Email", []),
]
HUONG_DAN = {
    "ma_kh": "Để trống khi thêm khách mới. Chỉ điền khi muốn GHI ĐÈ khách đã có (phải tích \"Ghi đè\" lúc nhập).",
    "ten": "Bắt buộc.",
    "sdt": "Bắt buộc. 1 số = 1 khách; số đã có khách -> bỏ qua (hoặc ghi đè nếu tích).",
    "gioi_tinh": "Nam / Nữ / Khác.",
    "ngay_sinh": "Ngày/tháng/năm, vd 25/12/1990.",
    "nhom_id": "Đúng tên nhóm trong Cài đặt.",
    "mo_hinh_id": "Đúng tên trong Cài đặt (vd Cá nhân, Đại lý).",
    "nguon_ids": "Đúng tên nguồn trong Cài đặt; nhiều nguồn cách nhau dấu phẩy.",
    "giai_doan_id": "Đúng tên mối quan hệ; trống = mối quan hệ mặc định.",
    "ly_do_mqh": "Bắt buộc khi mối quan hệ cần lý do (vd Thất bại, Ngoài tệp).",
    "phu_trach_id": "Tên đăng nhập hoặc họ tên người dùng; trống = bạn. Giao cho người khác cần quyền chuyển người phụ trách.",
    "ma_so_thue": "10 số (chi nhánh 10 số-3 số) hoặc 12 số.",
}
TRUONG_DANH_MUC = {"nhom_id": (NhomKhach, "Nhóm khách hàng"), "mo_hinh_id": (MoHinhKhach, "Mô hình hoạt động"),
                   "giai_doan_id": (GiaiDoan, "Mối quan hệ")}


class LoiDong(Exception):
    pass


def _chuan(t) -> str:
    """Chuẩn tên cột để so: chữ thường, bỏ dấu *, gộp khoảng trắng (giữ dấu tiếng Việt)."""
    t = unicodedata.normalize("NFC", str(t or "")).replace("*", " ").replace(" ", " ")
    return re.sub(r"\s+", " ", t).strip().casefold()


def _cot_cong_ty(s: Session, ct: int) -> tuple[list[dict], list[TruongRieng]]:
    """Các cột nhập được của công ty: [{ma, ten, nhan: {tên chuẩn}, bat_buoc}] + trường tự tạo (đang dùng, không phải Nhãn)."""
    ch = K.cau_hinh_truong(s, ct)
    ra = []
    for ma, ten, khac in COT_NHAP:
        c = ch.get(ma) or {}
        if c.get("an"):
            continue
        ten_hien = c.get("ten") or ten
        ra.append({"ma": ma, "ten": ten_hien, "nhan": {_chuan(ten_hien), _chuan(ten), *map(_chuan, khac)},
                   "bat_buoc": ma in ("ten", "sdt") or bool(c.get("bat_buoc") and ma not in ("giai_doan_id", "phu_trach_id"))})
    tr = s.scalars(select(TruongRieng).where(TruongRieng.cong_ty_id == ct, TruongRieng.an.is_(False), TruongRieng.kieu != "nhan")
                   .order_by(TruongRieng.thu_tu, TruongRieng.id)).all()
    return ra, list(tr)


# ---------------------------------------------------------------- tệp mẫu
def _chu(o, v):
    """Ghi ô dạng CHỮ (không để Excel hiểu chữ bắt đầu bằng '=' là công thức)."""
    o.value = v
    if isinstance(v, str) and v:
        o.data_type = "s"


def tep_mau(s: Session, nd: NguoiDangDung) -> bytes:
    nd.can("import_khach", Q.T, "Nhóm quyền của bạn không được nhập khách từ Excel.")
    cot, tr = _cot_cong_ty(s, nd.cong_ty_id)
    wb = Workbook()
    ws = wb.active
    ws.title = "Khách hàng"
    dam, nen = Font(bold=True), PatternFill("solid", fgColor="DBEAFE")
    tieu_de = [c["ten"] + (" *" if c["bat_buoc"] else "") for c in cot] + [t.ten + (" *" if t.bat_buoc else "") for t in tr]
    for i, t in enumerate(tieu_de, 1):
        o = ws.cell(row=1, column=i)
        _chu(o, t)
        o.font, o.fill = dam, nen
        ws.column_dimensions[get_column_letter(i)].width = max(14, min(40, len(t) + 4))
        # Cột dễ mất số 0 ở đầu (SĐT, MST) để dạng chữ.
        ma = cot[i - 1]["ma"] if i <= len(cot) else ""
        if ma in ("sdt", "sdt_phu", "ma_so_thue", "lh_sdt", "ma_kh"):
            for r in range(2, TOI_DA_DONG + 2):
                ws.cell(row=r, column=i).number_format = "@"
    ws.freeze_panes = "A2"

    hd = wb.create_sheet("Hướng dẫn")
    hd.append(["Cột", "Cách điền"])
    for o in hd[1]:
        o.font = dam
    hd.append(["", "Chỉ nhập sheet ĐẦU TIÊN, dòng 1 là tên cột (giữ nguyên tên). Tối đa 2000 dòng, tệp tối đa 5 MB. Dấu * = bắt buộc."])
    hd.append(["", "Bấm \"Kiểm tra\" để chạy thử (không ghi gì): xem dòng lỗi, khách trùng — sửa tệp rồi kiểm tra lại trước khi nhập thật."])
    for c in cot:
        r = hd.max_row + 1
        _chu(hd.cell(row=r, column=1), c["ten"])
        _chu(hd.cell(row=r, column=2), HUONG_DAN.get(c["ma"], ""))
    for t in tr:
        goi_y = {"chon_1": "Chọn 1 trong: " + ", ".join(map(str, t.lua_chon or [])),
                 "chon_nhieu": "Một hoặc nhiều (cách nhau dấu phẩy): " + ", ".join(map(str, t.lua_chon or [])),
                 "hop_tich": "Có / Không", "so": "Số", "ngay": "Ngày/tháng/năm", "ngay_gio": "Ngày/tháng/năm giờ:phút",
                 "lien_ket": "Đường link bắt đầu bằng https://"}.get(t.kieu, "")
        r = hd.max_row + 1
        _chu(hd.cell(row=r, column=1), t.ten)
        _chu(hd.cell(row=r, column=2), goi_y)
    hd.column_dimensions["A"].width, hd.column_dimensions["B"].width = 32, 110
    for row in hd.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# ---------------------------------------------------------------- đọc tệp
def _doc_tep(noi_dung: bytes, ten_tep: str = "") -> tuple[list[str], list[tuple[int, list]]]:
    if not noi_dung:
        raise HTTPException(400, "Tệp trống.")
    if len(noi_dung) > TOI_DA_BYTE:
        raise HTTPException(400, "Tệp quá 5 MB — chia nhỏ tệp rồi nhập từng phần.")
    if ten_tep and not ten_tep.lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(400, "Chỉ nhận tệp Excel .xlsx (tệp .xls / .csv: mở bằng Excel rồi Lưu thành .xlsx).")
    # 10/12/2026 (kiểm thử KT-10): giới hạn 5 MB chỉ tính tệp ĐÃ NÉN — tệp 419 KB giải nén ~134 MB làm máy chủ bận 18–30 giây.
    # Kiểm tổng cỡ sau giải nén (tệp thật 2000 dòng chỉ vài MB) trước khi đọc.
    try:
        with zipfile.ZipFile(io.BytesIO(noi_dung)) as z:
            ds_tep = z.infolist()
            if len(ds_tep) > 300 or sum(i.file_size for i in ds_tep) > TOI_DA_GIAI_NEN:
                raise HTTPException(400, "Tệp Excel quá lớn khi mở ra (hoặc nhiều dòng trống) — lưu lại bằng Excel với đúng dữ liệu cần nhập rồi thử lại.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Không đọc được tệp — cần tệp Excel .xlsx (dùng tệp mẫu).")
    try:
        wb = load_workbook(io.BytesIO(noi_dung), read_only=True, data_only=True)
    except Exception:
        raise HTTPException(400, "Không đọc được tệp — cần tệp Excel .xlsx (dùng tệp mẫu).")
    try:
        ws = wb.worksheets[0]
        dong = ws.iter_rows(values_only=True, max_col=TOI_DA_COT)
        tieu_de = next(dong, None)
        if not tieu_de or not any(v not in (None, "") for v in tieu_de):
            raise HTTPException(400, "Dòng 1 phải là tên cột (dùng tệp mẫu).")
        tieu_de = [str(v).strip() if v is not None else "" for v in tieu_de]
        ds = []
        for i, r in enumerate(dong, 2):
            if i > TOI_DA_DONG_QUET:
                raise HTTPException(400, "Tệp có quá nhiều dòng trống — xoá bớt dòng trống rồi thử lại.")
            r = list(r or [])
            if not any(v not in (None, "") and str(v).strip() for v in r):
                continue
            if len(ds) >= TOI_DA_DONG:
                raise HTTPException(400, f"Tệp quá {TOI_DA_DONG} dòng — chia nhỏ tệp rồi nhập từng phần.")
            ds.append((i, r + [None] * (len(tieu_de) - len(r))))
        return tieu_de, ds
    finally:
        wb.close()


def _ghep_cot(tieu_de: list[str], cot: list[dict], tr: list[TruongRieng]) -> list[dict | None]:
    """Mỗi cột trong tệp -> {"ma", "ten"} (cột hệ thống) / {"tr": TruongRieng} / None (không nhận)."""
    theo_ten = {}
    for c in cot:
        for n in c["nhan"]:
            theo_ten.setdefault(n, {"ma": c["ma"], "ten": c["ten"]})
    for t in tr:
        theo_ten.setdefault(_chuan(t.ten), {"tr": t, "ten": t.ten})
    ra, da = [], set()
    for t in tieu_de:
        g = theo_ten.get(_chuan(t)) if t else None
        khoa = g and (g.get("ma") or "tr:" + g["tr"].ma)
        if g and khoa not in da:
            da.add(khoa)
            ra.append(g)
        else:
            ra.append(None)  # cột lạ / cột lặp -> bỏ qua
    return ra


def _hien(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M") if (v.hour or v.minute) else v.strftime("%d/%m/%Y")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def xem_truoc(s: Session, nd: NguoiDangDung, noi_dung: bytes, ten_tep: str) -> dict:
    nd.can("import_khach", Q.T, "Nhóm quyền của bạn không được nhập khách từ Excel.")
    tieu_de, ds = _doc_tep(noi_dung, ten_tep)
    cot, tr = _cot_cong_ty(s, nd.cong_ty_id)
    ghep = _ghep_cot(tieu_de, cot, tr)
    nhan = {g.get("ma") or "tr:" + g["tr"].ma for g in ghep if g}
    thieu = [c["ten"] for c in cot if c["ma"] in ("ten", "sdt") and c["ma"] not in nhan]
    return {"ten_tep": ten_tep, "so_dong": len(ds),
            "cot": [{"tieu_de": t, "nhan": g["ten"] if g else None} for t, g in zip(tieu_de, ghep) if t],
            "thieu_cot": thieu,
            "dong": [{"dong": i, "o": [_hien(v) for t, v in zip(tieu_de, r) if t]} for i, r in ds[:XEM_TRUOC]]}


# ---------------------------------------------------------------- chuyển 1 dòng -> dữ liệu khách
def _ngay(v, ten: str) -> str:
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    t = _hien(v)
    for mau in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, mau).date().isoformat()
        except ValueError:
            pass
    raise LoiDong(f"{ten}: '{t}' không phải ngày (ngày/tháng/năm).")


def _ngay_gio(v, ten: str) -> str:
    if isinstance(v, datetime):
        return v.isoformat(timespec="minutes")
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day).isoformat(timespec="minutes")
    t = _hien(v)
    for mau in ("%d/%m/%Y %H:%M", "%d/%m/%Y", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(t, mau).isoformat(timespec="minutes")
        except ValueError:
            pass
    raise LoiDong(f"{ten}: '{t}' không phải ngày giờ (ngày/tháng/năm giờ:phút).")


def _so_chu(v) -> str:
    """Ô số -> chữ (SĐT 912345678 kiểu số mất số 0 ở đầu: sdt.chuan_hoa tự thêm lại)."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip() if v is not None else ""


def _tu_dien(s: Session, ct: int) -> dict:
    """Bảng dò tên -> id cho danh mục + người dùng của công ty."""
    td = {}
    for ma, (bang, _) in TRUONG_DANH_MUC.items():
        td[ma] = {_chuan(x.ten): x for x in s.scalars(select(bang).where(bang.cong_ty_id == ct).order_by(bang.id))}
    td["nguon"] = {_chuan(x.ten): x for x in s.scalars(select(NguonKhach).where(NguonKhach.cong_ty_id == ct).order_by(NguonKhach.id))}
    nguoi = s.execute(select(NguoiDung).join(ThanhVien, ThanhVien.nguoi_dung_id == NguoiDung.id)
                      .where(ThanhVien.cong_ty_id == ct, ThanhVien.dang_dung.is_(True))).scalars().all()
    td["ten_dn"] = {_chuan(n.ten_dang_nhap): n.id for n in nguoi}
    ho_ten = {}
    for n in nguoi:
        ho_ten.setdefault(_chuan(n.ho_ten), []).append(n.id)
    td["ho_ten"] = ho_ten
    return td


def _chuyen_dong(r: list, ghep: list, td: dict) -> dict:
    """1 dòng tệp -> {"du_lieu": dict cho khach.tao_khach / sua_khach, "ma_kh", "giai_doan", "ly_do", "lien_he"}."""
    du, tr_rieng, lh = {}, {}, {}
    ma_kh = giai_doan = None
    ly_do = ""
    for g, v in zip(ghep, r):
        if not g or v is None or (isinstance(v, str) and not v.strip()):
            continue
        if "tr" in g:
            t = g["tr"]
            if t.kieu == "ngay":
                tr_rieng[t.ma] = _ngay(v, t.ten)
            elif t.kieu == "ngay_gio":
                tr_rieng[t.ma] = _ngay_gio(v, t.ten)
            elif t.kieu == "so":
                tr_rieng[t.ma] = v if isinstance(v, (int, float)) else _hien(v).replace(",", ".")
            elif t.kieu == "hop_tich":
                tr_rieng[t.ma] = v is True or _chuan(v) in ("có", "co", "x", "1", "true", "yes", "✓")
            elif t.kieu == "chon_nhieu":
                theo = {_chuan(x): x for x in t.lua_chon or []}
                tr_rieng[t.ma] = [theo.get(_chuan(x), x.strip()) for x in re.split(r"[,;]", _hien(v)) if x.strip()]
            elif t.kieu == "chon_1":
                theo = {_chuan(x): x for x in t.lua_chon or []}
                tr_rieng[t.ma] = theo.get(_chuan(v), _hien(v))
            else:
                tr_rieng[t.ma] = _hien(v)
            continue
        ma = g["ma"]
        if ma == "ma_kh":
            ma_kh = _hien(v)
        elif ma in ("sdt", "lh_sdt"):
            try:
                so = sdt_lib.chuan_hoa(_so_chu(v))
            except ValueError as e:
                raise LoiDong(f"{g['ten']}: {e}")
            if ma == "sdt":
                du["sdt"] = so
            else:
                lh["sdt"] = so
        elif ma == "ma_so_thue":
            t = _so_chu(v)
            du["ma_so_thue"] = t.zfill(10) if t.isdigit() and len(t) < 10 else t
        elif ma == "gioi_tinh":
            gt = GIOI_TINH.get(_chuan(v))
            if not gt:
                raise LoiDong(f"{g['ten']}: '{_hien(v)}' — chỉ nhận Nam / Nữ / Khác.")
            du["gioi_tinh"] = gt
        elif ma == "ngay_sinh":
            du["ngay_sinh"] = _ngay(v, g["ten"])
        elif ma in ("nhom_id", "mo_hinh_id", "giai_doan_id"):
            x = td[ma].get(_chuan(v))
            if not x:
                raise LoiDong(f"{g['ten']}: không có '{_hien(v)}' trong Cài đặt.")
            if ma == "giai_doan_id":
                giai_doan = x
            else:
                du[ma] = x.id
        elif ma == "nguon_ids":
            ids = []
            for ten in re.split(r"[,;]", _hien(v)):
                if not ten.strip():
                    continue
                x = td["nguon"].get(_chuan(ten))
                if not x:
                    raise LoiDong(f"{g['ten']}: không có nguồn '{ten.strip()}' trong Cài đặt.")
                ids.append(x.id)
            du["nguon_ids"] = ids
        elif ma == "phu_trach_id":
            t = _chuan(v)
            nid = td["ten_dn"].get(t)
            if nid is None:
                ds = td["ho_ten"].get(t) or []
                if len(ds) > 1:
                    raise LoiDong(f"{g['ten']}: có {len(ds)} người tên '{_hien(v)}' — ghi tên đăng nhập.")
                if not ds:
                    raise LoiDong(f"{g['ten']}: không có người dùng '{_hien(v)}' (hoặc đã nghỉ).")
                nid = ds[0]
            du["phu_trach_id"] = nid
        elif ma == "ly_do_mqh":
            ly_do = _hien(v)
        elif ma.startswith("lh_"):
            lh[ma[3:]] = _hien(v)
        else:
            du[ma] = _hien(v)
    if tr_rieng:
        du["truong_rieng"] = tr_rieng
    if lh:
        du["lien_he"] = [{"ten": lh.get("ten", ""), "sdt": lh.get("sdt"), "chuc_vu": lh.get("chuc_vu", ""),
                          "email": lh.get("email", ""), "chinh": True}]
    return {"du_lieu": du, "ma_kh": ma_kh, "giai_doan": giai_doan, "ly_do": ly_do}


def _dat_mqh(s: Session, nd: NguoiDangDung, k: KhachHang, g: GiaiDoan, ly_do: str):
    """Đặt mối quan hệ từ tệp. Khác đổi tay: KHÔNG tính là đã liên hệ (không đổi 'Liên hệ cuối')."""
    if g.id == k.giai_doan_id:
        return
    if g.can_ly_do and not ly_do:
        raise HTTPException(400, f"Mối quan hệ '{g.ten}' bắt buộc ghi lý do (cột Lý do mối quan hệ).")
    if g.an:
        raise HTTPException(400, f"Mối quan hệ '{g.ten}' đã ẩn, không dùng được.")
    K.ghi_nhat_ky(s, nd, "khach", k.id, "doi_giai_doan", {"giai_doan_id": k.giai_doan_id}, {"giai_doan_id": g.id})
    k.giai_doan_id, k.ly_do_giai_doan = g.id, ly_do[:500]
    K._he_thong(s, k, nd, f"Mối quan hệ: {g.ten} (nhập từ Excel)" + (f". Lý do: {ly_do}" if ly_do else ""))


def _ghi_de(s: Session, nd: NguoiDangDung, k: KhachHang, d: dict):
    """Cập nhật khách đã có bằng các ô CÓ chữ trong dòng; nguồn + người liên hệ được THÊM vào, không thay."""
    du = dict(d["du_lieu"])
    phu_trach = du.pop("phu_trach_id", None)
    if "nguon_ids" in du:
        du["nguon_ids"] = list(dict.fromkeys(K.nguon_cua(s, k.id) + du["nguon_ids"]))
    if "lien_he" in du:
        cu = K.lien_he_cua(s, k.id)
        moi = du["lien_he"][0]
        if any((moi["sdt"] and x["sdt"] == moi["sdt"]) or (moi["ten"] and _chuan(x["ten"]) == _chuan(moi["ten"])) for x in cu):
            du.pop("lien_he")  # người liên hệ này đã có
        else:
            du["lien_he"] = [{f: x[f] for f in x if f != "id"} for x in cu] + [dict(moi, chinh=not cu)]
    if du:
        K.sua_khach(s, nd, k, du)
    if phu_trach and phu_trach != k.phu_trach_id:
        K.doi_phu_trach(s, nd, k, phu_trach)
    if d["giai_doan"]:
        K.can_sua(s, nd, k)
        _dat_mqh(s, nd, k, d["giai_doan"], d["ly_do"])


def _thong_tin_trung(s: Session, nd: NguoiDangDung, k: KhachHang) -> dict:
    ng = s.get(NguoiDung, k.phu_trach_id) if k.phu_trach_id else None
    xem = K._co_the_xem(s, nd, k)
    return {"ma_kh": k.ma_kh, "ten": k.ten if xem else None, "phu_trach": ng.ho_ten if ng else None}


def nhap(s: Session, nd: NguoiDangDung, noi_dung: bytes, ten_tep: str, ghi_de: bool = False, chay_thu: bool = True) -> dict:
    """chay_thu=True: làm thật từng dòng trong SAVEPOINT rồi bỏ hết (không ghi gì) — kết quả y như nhập thật."""
    nd.can("import_khach", Q.T, "Nhóm quyền của bạn không được nhập khách từ Excel.")
    nd.can("khach_hang", Q.TH, "Nhóm quyền của bạn không được thêm khách.")
    tieu_de, ds = _doc_tep(noi_dung, ten_tep)
    ct = nd.cong_ty_id
    cot, tr = _cot_cong_ty(s, ct)
    ghep = _ghep_cot(tieu_de, cot, tr)
    nhan = {g.get("ma") for g in ghep if g}
    thieu = [c["ten"] for c in cot if c["ma"] in ("ten", "sdt") and c["ma"] not in nhan]
    if thieu:
        raise HTTPException(400, "Tệp thiếu cột bắt buộc: " + ", ".join(thieu) + " (dùng tệp mẫu).")
    td = _tu_dien(s, ct)
    kq = {"chay_thu": chay_thu, "ghi_de": ghi_de, "tong": len(ds), "so_them": 0, "so_ghi_de": 0,
          "them": [], "cap_nhat": [], "loi": [], "trung_cu": [], "trung_tep": []}

    dem = {"loi": 0, "trung_cu": 0, "trung_tep": 0}

    def bao(ds_, muc):
        for ten in dem:
            if ds_ is kq[ten]:
                dem[ten] += 1
        if len(ds_) < TOI_DA_BAO:
            ds_.append(muc)

    da_gap: dict[tuple, int] = {}
    ngoai = s.begin_nested() if chay_thu else None
    for dong, r in ds:
        try:
            d = _chuyen_dong(r, ghep, td)
        except LoiDong as e:
            bao(kq["loi"], {"dong": dong, "loi": str(e)})
            continue
        du = d["du_lieu"]
        # Trùng trong tệp: cùng SĐT / email / MST / Mã KH với 1 dòng phía trên -> bỏ dòng sau.
        khoa = [("Số ĐT", du.get("sdt")), ("Email", (du.get("email") or "").lower()), ("Mã số thuế", du.get("ma_so_thue")),
                ("Mã KH", d["ma_kh"])]
        trung = next(((ten, v) for ten, v in khoa if v and (ten, v) in da_gap), None)
        if trung:
            bao(kq["trung_tep"], {"dong": dong, "dong_dau": da_gap[trung], "theo": f"{trung[0]} {trung[1]}"})
            continue
        for ten, v in khoa:
            if v:
                da_gap[(ten, v)] = dong
        if not du.get("ten") and not d["ma_kh"]:
            bao(kq["loi"], {"dong": dong, "loi": "Chưa có tên khách."})
            continue
        if not du.get("sdt") and not d["ma_kh"]:
            bao(kq["loi"], {"dong": dong, "loi": "Chưa có số điện thoại (nhập Excel chỉ tạo khách có SĐT)."})
            continue
        # Khách cũ: theo Mã KH (nếu có) hoặc SĐT.
        cu = None
        if d["ma_kh"]:
            cu = s.scalar(select(KhachHang).where(KhachHang.cong_ty_id == ct, KhachHang.ma_kh == d["ma_kh"],
                                                  KhachHang.xoa_luc.is_(None)))
            if not cu:
                bao(kq["loi"], {"dong": dong, "loi": f"Không có khách mã {d['ma_kh']} (khách mới thì để trống Mã KH)."})
                continue
        elif du.get("sdt"):
            cu = K.tim_theo_sdt(s, ct, du["sdt"])
        if cu:
            # 2 dòng trỏ cùng 1 khách (1 dòng theo SĐT, 1 dòng theo Mã KH) -> dòng sau là trùng trong tệp.
            if ("khach", cu.id) in da_gap:
                bao(kq["trung_tep"], {"dong": dong, "dong_dau": da_gap[("khach", cu.id)], "theo": f"cùng khách {cu.ma_kh}"})
                continue
            da_gap[("khach", cu.id)] = dong
        if cu and not ghi_de:
            bao(kq["trung_cu"], {"dong": dong, "theo": "Mã KH" if d["ma_kh"] else f"Số ĐT {du['sdt']}", **_thong_tin_trung(s, nd, cu)})
            continue
        sp = s.begin_nested()
        try:
            if cu:
                _ghi_de(s, nd, cu, d)
                s.flush()
                sp.commit()
                kq["so_ghi_de"] += 1
                bao(kq["cap_nhat"], {"dong": dong, "ma_kh": cu.ma_kh, "khach_id": None if chay_thu else cu.id})
            else:
                k = K.tao_khach(s, nd, du, nhan=" (nhập từ Excel)")
                if d["giai_doan"]:
                    _dat_mqh(s, nd, k, d["giai_doan"], d["ly_do"])
                s.flush()
                sp.commit()
                kq["so_them"] += 1
                bao(kq["them"], {"dong": dong, "ma_kh": None if chay_thu else k.ma_kh, "khach_id": None if chay_thu else k.id})
        except K.TrungKhach as e:
            sp.rollback()
            ct_ = e.detail if isinstance(e.detail, dict) else {}
            kc = s.scalar(select(KhachHang).where(KhachHang.cong_ty_id == ct, KhachHang.ma_kh == ct_.get("ma_kh")))
            bao(kq["trung_cu"], {"dong": dong, "theo": ct_.get("loi", "Trùng khách khác"), "khong_ghi_de": True,
                                 **(_thong_tin_trung(s, nd, kc) if kc else {"ma_kh": ct_.get("ma_kh")})})
        except HTTPException as e:
            sp.rollback()
            bao(kq["loi"], {"dong": dong, "loi": e.detail if isinstance(e.detail, str) else str(e.detail)})
    if ngoai is not None:
        ngoai.rollback()  # chạy thử: bỏ hết, không ghi gì
    else:
        K.ghi_nhat_ky(s, nd, "khach", None, "nhap_excel", sau={
            "ten_tep": ten_tep[:200], "tong": kq["tong"], "them": kq["so_them"], "ghi_de": kq["so_ghi_de"],
            "loi": dem["loi"], "trung_cu": dem["trung_cu"], "trung_tep": dem["trung_tep"], "co_ghi_de": ghi_de})
    kq["so_loi"], kq["so_trung_cu"], kq["so_trung_tep"] = dem["loi"], dem["trung_cu"], dem["trung_tep"]
    return kq


# ---------------------------------------------------------------- xuất
COT_XUAT_MAC_DINH = ["ma_kh", "ten", "sdt", "giai_doan_id", "phu_trach_id", "nguon_id", "lien_he_cuoi", "tao_luc"]
# mã cột (khớp cotKhach() ở app.js) -> tên mặc định; tên trường hệ thống theo Định nghĩa dữ liệu nếu Quản trị đã đổi.
TEN_COT_XUAT = {
    "ma_kh": "Mã", "ten": "Tên khách hàng", "sdt": "SĐT", "sdt_phu": "Số ĐT khác", "email": "Email", "dia_chi": "Địa chỉ",
    "tinh": "Tỉnh/TP", "quan_huyen": "Quận/Huyện", "phuong_xa": "Phường/Xã", "quoc_gia": "Quốc gia", "ma_so_thue": "Mã số thuế",
    "gioi_tinh": "Giới tính", "ngay_sinh": "Sinh nhật", "giai_doan_id": "Mối quan hệ", "phu_trach_id": "Người phụ trách",
    "nguon_id": "Nguồn đầu tiên", "nhom_id": "Nhóm khách hàng", "mo_hinh_id": "Mô hình hoạt động", "lien_he_cuoi": "Liên hệ cuối",
    "so_tuong_tac": "Tương tác", "tao_luc": "Ngày tạo", "sua_luc": "Ngày cập nhật", "tao_boi_id": "Người tạo",
}
DOI_TEN = {"ten", "sdt", "sdt_phu", "email", "dia_chi", "tinh", "quan_huyen", "phuong_xa", "quoc_gia", "ma_so_thue", "gioi_tinh", "ngay_sinh"}


def _gio_vn(d: datetime | None, co_gio: bool = True) -> str:
    if not d:
        return ""
    d = K._utc(d).astimezone(GIO_VN)
    return d.strftime("%d/%m/%Y %H:%M") if co_gio else d.strftime("%d/%m/%Y")


def xuat(s: Session, nd: NguoiDangDung, cot: list[str], loc: dict) -> tuple[bytes, int]:
    nd.can("download_khach", Q.T, "Nhóm quyền của bạn không được tải danh sách khách (Download khách hàng).")
    from . import loc_khach as LK
    ct = nd.cong_ty_id
    ch = K.cau_hinh_truong(s, ct)
    tr = {t.ma: t for t in s.scalars(select(TruongRieng).where(TruongRieng.cong_ty_id == ct, TruongRieng.an.is_(False),
                                                               TruongRieng.kieu != "nhan"))}
    hop_le = []
    for m in cot or COT_XUAT_MAC_DINH:
        if m.startswith("tr:") and m[3:] in tr:
            hop_le.append(m)
        elif m in TEN_COT_XUAT and not (ch.get(m) or {}).get("an"):
            hop_le.append(m)
    hop_le = list(dict.fromkeys(hop_le)) or COT_XUAT_MAC_DINH
    dk, sap_xep = K.dieu_kien_ds(s, nd, loc.get("q", ""), loc.get("phu_trach_id"), loc.get("nguon_id"), loc.get("nhom_id"),
                                 loc.get("hop_cho", False), loc.get("cua_toi", False), loc.get("sap_xep") or "moi", loc)
    if loc.get("giai_doan_id"):
        dk.append(KhachHang.giai_doan_id == loc["giai_doan_id"])
    if loc.get("ids"):  # 08/12/2026 Lượt 3G: tải đúng các khách đã chọn (vd khách của cơ hội đã tích)
        try:
            dk.append(KhachHang.id.in_([int(i) for i in str(loc["ids"]).split(",") if i.strip()]))
        except ValueError:
            raise HTTPException(400, "Danh sách khách không hợp lệ.")
    tong = s.scalar(select(func.count()).select_from(KhachHang).where(*dk))
    if tong > XUAT_TOI_DA:
        raise HTTPException(400, f"Có {tong:,} khách — tối đa {XUAT_TOI_DA:,} khách mỗi lần tải. Lọc bớt rồi tải từng phần.".replace(",", "."))
    ten = {}
    for bang, khoa in ((GiaiDoan, "gd"), (NguonKhach, "nguon"), (NhomKhach, "nhom"), (MoHinhKhach, "mo_hinh")):
        ten[khoa] = dict(s.execute(select(bang.id, bang.ten).where(bang.cong_ty_id == ct)).all())
    ten["nguoi"] = dict(s.execute(select(NguoiDung.id, NguoiDung.ho_ten)).all())

    def gia_tri(k: KhachHang, m: str):
        if m.startswith("tr:"):
            v = (k.truong_rieng or {}).get(m[3:])
            if v is None or v == "":
                return ""
            if tr[m[3:]].kieu == "hop_tich":
                return "Có" if v else ""
            return ", ".join(map(str, v)) if isinstance(v, list) else v
        if m == "giai_doan_id":
            return ten["gd"].get(k.giai_doan_id, "")
        if m in ("phu_trach_id", "tao_boi_id"):
            return ten["nguoi"].get(getattr(k, m), "")
        if m == "nguon_id":
            return ten["nguon"].get(k.nguon_id, "")
        if m == "nhom_id":
            return ten["nhom"].get(k.nhom_id, "")
        if m == "mo_hinh_id":
            return ten["mo_hinh"].get(k.mo_hinh_id, "")
        if m == "gioi_tinh":
            return TEN_GT.get(k.gioi_tinh or "", "")
        if m == "ngay_sinh":
            return "/".join(reversed(k.ngay_sinh.split("-"))) if k.ngay_sinh else ""
        if m in ("lien_he_cuoi", "sua_luc"):
            return _gio_vn(getattr(k, m))
        if m == "tao_luc":
            return _gio_vn(k.tao_luc, co_gio=False)
        if m == "so_tuong_tac":
            return k.so_tuong_tac or 0
        return getattr(k, m) or ""

    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Khách hàng")
    tieu = []
    for m in hop_le:
        if m.startswith("tr:"):
            tieu.append(tr[m[3:]].ten)
        elif m in DOI_TEN:
            tieu.append((ch.get(m) or {}).get("ten") or TEN_COT_XUAT[m])
        else:
            tieu.append(TEN_COT_XUAT[m])
    for i, t in enumerate(tieu, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(12, min(40, len(t) + 6))
    ws.append(tieu)
    so = 0
    for k in s.scalars(select(KhachHang).where(*dk).order_by(LK.thu_tu(sap_xep), KhachHang.id.desc())
                       .execution_options(yield_per=500)):
        dong = []
        for m in hop_le:
            v = gia_tri(k, m)
            # Chữ bắt đầu bằng = + - @ : thêm ' để Excel không hiểu thành công thức (chống chèn công thức độc).
            if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") and m not in ("sdt", "sdt_phu"):
                v = "'" + v
            dong.append(v)
        ws.append(dong)
        so += 1
    b = io.BytesIO()
    wb.save(b)
    K.ghi_nhat_ky(s, nd, "khach", None, "xuat_excel", sau={
        "so_dong": so, "cot": hop_le, "loc": {k: v for k, v in loc.items() if v not in (None, "", False, [])}})
    return b.getvalue(), so


def ten_tep_xuat() -> str:
    return "khach_hang_" + datetime.now(GIO_VN).strftime("%Y%m%d_%H%M") + ".xlsx"

