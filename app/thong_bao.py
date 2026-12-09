"""Thông báo (chuông) — 08/12/2026 Lượt 5F, khảo sát lượt 5 mục 5.9.

Sinh ra từ:
- nhật ký (khach.ghi_nhat_ky gọi tu_nhat_ky): được giao / chia khách, khách bị thu hồi, được giao việc (cả việc do luật nhắc tạo),
  được chia cơ hội, đơn / báo giá chờ duyệt (cho người có quyền Duyệt), đơn được duyệt / bị huỷ (cho người thực hiện);
- @nhắc tên ở trao đổi khách / công việc (nhac_ten);
- quét định kỳ (quet_han): việc sắp đến hạn (trước 1 giờ) / vừa quá hạn.

GOM (phần mềm cũ để dồn 10.000+ thông báo chưa đọc):
- cùng người nhận + cùng loại + cùng đối tượng còn chưa đọc -> cập nhật dòng cũ (đưa lên đầu), không thêm dòng;
- cùng người nhận + cùng loại, khác đối tượng, dòng cũ chưa đọc và mới tạo trong GOM_PHUT phút (luật / thao tác hàng loạt)
  -> gộp thành 1 dòng "N việc mới" / "N khách mới được giao"... mở ra danh sách.
Không gửi cho chính người làm. Người dùng tắt được từng loại (Cài đặt thông báo). Thông báo đã đọc quá 90 ngày tự xoá.
Lỗi ở đây KHÔNG được làm hỏng việc chính: mọi chỗ gọi từ ngoài đều bọc try / ghi log.
"""
import logging
import os
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from . import quyen as Q
from .bao_mat import NguoiDangDung
from .models import (BaoGia, CaiDatNguoi, CoHoi, CongViec, DonHang, KhachHang, NhomQuyen, ThanhVien, ThongBao, bay_gio)

log = logging.getLogger("crm.thong_bao")

GOM_PHUT = 5
GIU_NGAY = 90
TOI_DA = 50
KHOA_CAI_DAT = "thong_bao_tat"
CHU_KY_GIAY = 300

# mã loại -> (tên trong Cài đặt thông báo, nhóm tab, quan trọng, chữ gộp "N ...")
LOAI = {
    "nhac_ten": ("Có người nhắc tên tôi (@) trong trao đổi", None, True, "lần được nhắc tên"),
    "giao_viec": ("Được giao công việc", "cong_viec", False, "việc mới được giao"),
    "luat_nhac": ("Việc do luật nhắc chăm sóc tạo", "cong_viec", False, "việc mới từ luật nhắc chăm sóc"),
    "viec_sap_han": ("Việc sắp đến hạn (trước 1 giờ)", "cong_viec", False, "việc sắp đến hạn"),
    "viec_qua_han": ("Việc quá hạn", "cong_viec", True, "việc quá hạn"),
    "chia_khach": ("Được giao / chia khách hàng", "khach", False, "khách mới được giao"),
    "thu_hoi": ("Khách của tôi bị thu hồi", "khach", True, "khách bị thu hồi"),
    "chia_co_hoi": ("Được chia cơ hội", "khach", False, "cơ hội mới được chia"),
    "cho_duyet": ("Đơn hàng / báo giá chờ duyệt (người có quyền Duyệt)", "ban_hang", True, "đơn / báo giá chờ duyệt"),
    "don_duyet": ("Đơn hàng của tôi được duyệt", "ban_hang", False, "đơn được duyệt"),
    "don_huy": ("Đơn hàng của tôi bị huỷ", "ban_hang", True, "đơn bị huỷ"),
    # 09/12/2026 Lượt 6A: từ cổng nối (chỉ chạy khi Quản trị bật cổng)
    "goi_nho": ("Khách tôi phụ trách gọi tới bị nhỡ (tổng đài)", "khach", True, "cuộc gọi nhỡ"),
    "tin_nhan": ("Khách tôi phụ trách nhắn tin (Chatwoot)", "khach", False, "khách nhắn tin"),
}
TAB = ("quan_trong", "khach", "cong_viec", "ban_hang", "tat_ca")
LINK_DS = {"cong_viec": "#/cong-viec", "khach": "#/khach", "co_hoi": "#/co-hoi", "don_hang": "#/don-hang", "bao_gia": "#/bao-gia"}


def bat_tu_dong() -> bool:
    return os.environ.get("CRM_THONG_BAO_TU_DONG", "1") != "0"


# ---------------------------------------------------------------- tạo / gom
def _tat_cua(s: Session, ct: int, nguoi: int) -> set:
    v = s.scalar(select(CaiDatNguoi.gia_tri).where(CaiDatNguoi.nguoi_dung_id == nguoi, CaiDatNguoi.cong_ty_id == ct, CaiDatNguoi.khoa == KHOA_CAI_DAT))
    return set(v) if isinstance(v, list) else set()


def _link(doi_tuong: str, oid: int | None) -> str:
    if doi_tuong == "khach":
        return f"#/khach/{oid}"
    if doi_tuong == "cong_viec":
        return f"#/cong-viec/{oid}"
    if doi_tuong == "co_hoi":
        return f"#/co-hoi/{oid}"
    if doi_tuong == "don_hang":
        return f"#/don-hang/{oid}"
    if doi_tuong == "bao_gia":
        return f"#/bao-gia/{oid}"
    return "#/thong-bao"


def gui(s: Session, ct: int, nguoi_nhan: int | None, ma_loai: str, tieu_de: str, noi_dung: str, doi_tuong: str, oid: int | None,
        tu_nguoi: int | None = None, nhom: str | None = None) -> ThongBao | None:
    """Gửi 1 thông báo (có gom). Không gửi cho chính người làm / người đã tắt loại này."""
    if not nguoi_nhan or nguoi_nhan == tu_nguoi or ma_loai not in LOAI:
        return None
    if ma_loai in _tat_cua(s, ct, nguoi_nhan):
        return None
    ten_loai, nhom_mac, quan_trong, chu_gom = LOAI[ma_loai]
    nhom = nhom or nhom_mac or ("cong_viec" if doi_tuong == "cong_viec" else "khach")
    luc = bay_gio()
    goc = [ThongBao.cong_ty_id == ct, ThongBao.nguoi_nhan_id == nguoi_nhan, ThongBao.ma_loai == ma_loai, ThongBao.da_doc_luc.is_(None)]
    # 1) cùng đối tượng còn chưa đọc -> cập nhật
    cu = s.scalar(select(ThongBao).where(*goc, ThongBao.doi_tuong == doi_tuong, ThongBao.doi_tuong_id == oid).order_by(ThongBao.id.desc()).limit(1))
    if cu is None:
        # 2) gom: dòng chưa đọc cùng loại mới tạo trong GOM_PHUT phút (đối tượng khác) -> "N ... "
        cu = s.scalar(select(ThongBao).where(*goc, ThongBao.tao_luc >= luc - timedelta(minutes=GOM_PHUT)).order_by(ThongBao.id.desc()).limit(1))
        if cu is not None:
            ids = list(cu.ids or ([cu.doi_tuong_id] if cu.doi_tuong_id else []))
            if oid not in ids:
                ids.append(oid)
            cu.ids = ids
            cu.so = len(ids)
            cu.tieu_de = f"{len(ids)} {chu_gom}"
            cu.noi_dung = f"Mới nhất: {tieu_de}" + (f" — {noi_dung}" if noi_dung else "")
            cu.doi_tuong_id = None
            cu.link = LINK_DS.get(doi_tuong, "#/thong-bao")
            cu.sua_luc = luc
            cu.tu_nguoi_id = tu_nguoi
            return cu
    else:
        cu.tieu_de, cu.noi_dung, cu.sua_luc, cu.tu_nguoi_id = tieu_de, noi_dung, luc, tu_nguoi
        cu.so = (cu.so or 1) + (1 if ma_loai == "nhac_ten" else 0)
        return cu
    tb = ThongBao(cong_ty_id=ct, nguoi_nhan_id=nguoi_nhan, ma_loai=ma_loai, nhom=nhom, quan_trong=quan_trong, tieu_de=tieu_de[:300],
                  noi_dung=(noi_dung or "")[:1000], doi_tuong=doi_tuong, doi_tuong_id=oid, ids=[oid] if oid else [], so=1,
                  link=_link(doi_tuong, oid), tu_nguoi_id=tu_nguoi, tao_luc=luc, sua_luc=luc)
    s.add(tb)
    return tb


def _nguoi_co_quyen(s: Session, ct: int, dong: str, o: str) -> list[int]:
    ra = []
    for nid, nq in s.execute(select(ThanhVien.nguoi_dung_id, NhomQuyen).join(NhomQuyen, NhomQuyen.id == ThanhVien.nhom_quyen_id)
                             .where(ThanhVien.cong_ty_id == ct, ThanhVien.dang_dung.is_(True))):
        if o in (Q.quyen_cua(nq).get(dong) or []):
            ra.append(nid)
    return ra


def _ten_khach(s: Session, kid) -> str:
    return s.scalar(select(KhachHang.ten).where(KhachHang.id == kid)) or "?"


def tu_nhat_ky(s: Session, ct: int | None, tu_nguoi: int | None, doi_tuong: str, oid: int | None, hanh_dong: str, truoc: dict, sau: dict):
    """Gọi từ khach.ghi_nhat_ky (sau khi ghi nhật ký). Bọc lỗi ở nơi gọi."""
    if not ct or oid is None:
        return
    truoc, sau = truoc or {}, sau or {}
    if doi_tuong == "khach" and hanh_dong in ("doi_phu_trach", "tao", "thu_hoi"):
        ten = _ten_khach(s, oid)
        moi = sau.get("phu_trach_id")
        if hanh_dong == "thu_hoi":
            gui(s, ct, truoc.get("phu_trach_id"), "thu_hoi", f"Khách {ten} đã bị thu hồi", "Quá hạn chăm sóc theo luật thu hồi.", "khach", oid, tu_nguoi)
        if moi and moi != truoc.get("phu_trach_id"):
            gui(s, ct, moi, "chia_khach", f"Bạn được giao khách {ten}", "", "khach", oid, tu_nguoi)
    elif doi_tuong == "cong_viec" and (hanh_dong == "tao" or (hanh_dong == "sua" and "nguoi_lam_id" in sau)):
        cv = s.get(CongViec, oid)
        if cv and cv.trang_thai not in ("xong", "huy"):
            luat = sau.get("luat_nhac_id") or cv.luat_nhac_id
            gui(s, ct, sau.get("nguoi_lam_id") or cv.nguoi_lam_id, "luat_nhac" if luat and hanh_dong == "tao" else "giao_viec",
                f"Việc mới: {cv.ten}", f"{cv.ma} · hạn {cv.ket_thuc.strftime('%d/%m %H:%M') if cv.ket_thuc else ''}".strip(" ·"),
                "cong_viec", oid, None if luat and hanh_dong == "tao" else tu_nguoi)
    elif doi_tuong == "co_hoi" and hanh_dong in ("tao", "chia", "sua") and sau.get("phu_trach_id") and sau.get("phu_trach_id") != truoc.get("phu_trach_id"):
        ch = s.get(CoHoi, oid)
        if ch and ch.ket_qua == "mo":
            gui(s, ct, sau["phu_trach_id"], "chia_co_hoi", f"Bạn được chia cơ hội {ch.ten}", f"Khách {_ten_khach(s, ch.khach_id)}", "co_hoi", oid, tu_nguoi)
    elif doi_tuong in ("don_hang", "bao_gia") and hanh_dong in ("tao", "sua") and sau.get("trang_thai") == "cho_duyet":
        bang = DonHang if doi_tuong == "don_hang" else BaoGia
        x = s.get(bang, oid)
        if x is None:
            return
        chu = "Đơn hàng" if doi_tuong == "don_hang" else "Báo giá"
        for nid in _nguoi_co_quyen(s, ct, doi_tuong, Q.D):
            gui(s, ct, nid, "cho_duyet", f"{chu} {x.ma} chờ duyệt", f"Khách {_ten_khach(s, x.khach_id)} · {x.tong_cong:,} đ".replace(",", "."),
                doi_tuong, oid, tu_nguoi, "ban_hang")
    elif doi_tuong == "don_hang" and hanh_dong in ("duyet", "huy"):
        dh = s.get(DonHang, oid)
        if dh is None:
            return
        if hanh_dong == "duyet":
            gui(s, ct, dh.nguoi_thuc_hien_id, "don_duyet", f"Đơn {dh.ma} đã được duyệt", f"Khách {_ten_khach(s, dh.khach_id)}", "don_hang", oid, tu_nguoi)
        else:
            gui(s, ct, dh.nguoi_thuc_hien_id, "don_huy", f"Đơn {dh.ma} đã bị huỷ", (dh.ly_do_huy or "")[:200], "don_hang", oid, tu_nguoi)
        # đơn đã xử lý -> thông báo "chờ duyệt" của đơn này coi như đã đọc với mọi người
        s.execute(update(ThongBao).where(ThongBao.cong_ty_id == ct, ThongBao.ma_loai == "cho_duyet", ThongBao.doi_tuong == "don_hang",
                                         ThongBao.doi_tuong_id == oid, ThongBao.da_doc_luc.is_(None)).values(da_doc_luc=bay_gio()))
    elif doi_tuong == "bao_gia" and hanh_dong == "duyet":
        s.execute(update(ThongBao).where(ThongBao.cong_ty_id == ct, ThongBao.ma_loai == "cho_duyet", ThongBao.doi_tuong == "bao_gia",
                                         ThongBao.doi_tuong_id == oid, ThongBao.da_doc_luc.is_(None)).values(da_doc_luc=bay_gio()))


def an_toan(ham, *a, **k):
    """Chạy 1 hàm sinh thông báo; lỗi chỉ ghi log (không làm hỏng việc chính)."""
    try:
        ham(*a, **k)
    except Exception:
        log.exception("Sinh thông báo lỗi (bỏ qua)")


def nhac_ten(s: Session, nd: NguoiDangDung, ids: list[int], doi_tuong: str, oid: int, ten: str, noi_dung: str):
    """@nhắc tên trong trao đổi khách / công việc."""
    for nid in ids or []:
        gui(s, nd.cong_ty_id, nid, "nhac_ten", f"{nd.nguoi.ho_ten} nhắc bạn ở {ten}", noi_dung[:300], doi_tuong, oid, nd.nguoi.id,
            "khach" if doi_tuong == "khach" else "cong_viec")


def quet_han(s: Session, luc=None) -> int:
    """Việc sắp đến hạn (trong 1 giờ tới) / vừa quá hạn (trong 24 giờ qua — việc quá hạn lâu rồi không báo lại khi mới bật)."""
    luc = luc or bay_gio()
    n = 0
    mo = [CongViec.xoa_luc.is_(None), CongViec.trang_thai.not_in(("xong", "huy"))]
    for ma, dk in (("viec_sap_han", [CongViec.ket_thuc > luc, CongViec.ket_thuc <= luc + timedelta(hours=1)]),
                   ("viec_qua_han", [CongViec.ket_thuc <= luc, CongViec.ket_thuc > luc - timedelta(hours=24)])):
        ds = s.scalars(select(CongViec).where(*mo, *dk)).all()
        if not ds:
            continue
        # đã báo: dòng riêng (doi_tuong_id) hoặc đã nằm trong dòng gộp (ids) — xét các dòng loại này 3 ngày gần đây
        da = set()
        for oid, ids, nhan in s.execute(select(ThongBao.doi_tuong_id, ThongBao.ids, ThongBao.nguoi_nhan_id).where(
                ThongBao.ma_loai == ma, ThongBao.doi_tuong == "cong_viec", ThongBao.tao_luc >= luc - timedelta(days=3),
                ThongBao.nguoi_nhan_id.in_({c.nguoi_lam_id for c in ds}))):
            for x in set(ids or []) | ({oid} if oid else set()):
                da.add((x, nhan))
        for c in ds:
            if (c.id, c.nguoi_lam_id) in da:
                continue  # đã báo 1 lần
            chu = "sắp đến hạn" if ma == "viec_sap_han" else "đã quá hạn"
            if gui(s, c.cong_ty_id, c.nguoi_lam_id, ma, f"Việc {chu}: {c.ten}", f"{c.ma} · hạn {c.ket_thuc.strftime('%d/%m %H:%M')}", "cong_viec", c.id):
                n += 1
    return n


def tu_chay():
    from . import db
    with db.phien() as s:
        quet_han(s)


# ---------------------------------------------------------------- xem / đọc / cài đặt
def _dk_tab(tab: str) -> list:
    if tab == "quan_trong":
        return [ThongBao.quan_trong.is_(True)]
    if tab in ("khach", "cong_viec", "ban_hang"):
        return [ThongBao.nhom == tab]
    return []


def _dict(t: ThongBao, ten: dict) -> dict:
    from .cong_viec import _iso
    return {"id": t.id, "ma_loai": t.ma_loai, "loai": LOAI.get(t.ma_loai, ("",))[0], "nhom": t.nhom, "quan_trong": bool(t.quan_trong),
            "tieu_de": t.tieu_de, "noi_dung": t.noi_dung, "link": t.link, "so": t.so or 1, "luc": _iso(t.sua_luc), "da_doc": t.da_doc_luc is not None,
            "tu": ten.get(t.tu_nguoi_id) if t.tu_nguoi_id else None}


def danh_sach(s: Session, nd: NguoiDangDung, tab: str = "tat_ca", chua_doc: bool = False, trang: int = 1, so_dong: int = TOI_DA) -> dict:
    if tab not in TAB:
        raise HTTPException(400, "Tab thông báo không hợp lệ.")
    ct, toi = nd.cong_ty_id, nd.nguoi.id
    # dọn: đã đọc quá 90 ngày
    s.execute(delete(ThongBao).where(ThongBao.cong_ty_id == ct, ThongBao.nguoi_nhan_id == toi, ThongBao.da_doc_luc.is_not(None),
                                     ThongBao.da_doc_luc < bay_gio() - timedelta(days=GIU_NGAY)))
    goc = [ThongBao.cong_ty_id == ct, ThongBao.nguoi_nhan_id == toi]
    dk = [*goc, *_dk_tab(tab)] + ([ThongBao.da_doc_luc.is_(None)] if chua_doc else [])
    so_dong = max(1, min(200, int(so_dong or TOI_DA)))
    trang = max(1, int(trang or 1))
    tong = s.scalar(select(func.count()).select_from(ThongBao).where(*dk)) or 0
    ds = s.scalars(select(ThongBao).where(*dk).order_by(ThongBao.sua_luc.desc(), ThongBao.id.desc()).offset((trang - 1) * so_dong).limit(so_dong)).all()
    from .bao_cao import ten_nguoi
    ten = ten_nguoi(s, ct)
    chua = {t: 0 for t in TAB}
    for nhom, qt, n in s.execute(select(ThongBao.nhom, ThongBao.quan_trong, func.count()).where(*goc, ThongBao.da_doc_luc.is_(None))
                                 .group_by(ThongBao.nhom, ThongBao.quan_trong)):
        chua["tat_ca"] += n
        if nhom in chua:
            chua[nhom] += n
        if qt:
            chua["quan_trong"] += n
    return {"tab": tab, "tong": tong, "trang": trang, "so_dong": so_dong, "chua_doc": chua, "ds": [_dict(t, ten) for t in ds]}


def so_chua_doc(s: Session, nd: NguoiDangDung) -> int:
    return s.scalar(select(func.count()).select_from(ThongBao).where(ThongBao.cong_ty_id == nd.cong_ty_id, ThongBao.nguoi_nhan_id == nd.nguoi.id,
                                                                      ThongBao.da_doc_luc.is_(None))) or 0


def doc(s: Session, nd: NguoiDangDung, ids: list | None, tab: str | None = None) -> int:
    """Đánh dấu đã đọc: ids cụ thể, hoặc cả tab (ids=None)."""
    dk = [ThongBao.cong_ty_id == nd.cong_ty_id, ThongBao.nguoi_nhan_id == nd.nguoi.id, ThongBao.da_doc_luc.is_(None)]
    if ids is not None:
        try:
            ids = [int(x) for x in ids][:500]
        except (TypeError, ValueError):
            raise HTTPException(400, "Danh sách thông báo không hợp lệ.")
        dk.append(ThongBao.id.in_(ids or [-1]))
    else:
        if (tab or "tat_ca") not in TAB:
            raise HTTPException(400, "Tab thông báo không hợp lệ.")
        dk += _dk_tab(tab or "tat_ca")
    return s.execute(update(ThongBao).where(*dk).values(da_doc_luc=bay_gio())).rowcount or 0


def cai_dat(s: Session, nd: NguoiDangDung) -> dict:
    tat = _tat_cua(s, nd.cong_ty_id, nd.nguoi.id)
    return {"loai": [{"ma": k, "ten": v[0], "bat": k not in tat} for k, v in LOAI.items()]}


def luu_cai_dat(s: Session, nd: NguoiDangDung, d: dict) -> dict:
    tat = d.get("tat")
    if not isinstance(tat, list) or any(x not in LOAI for x in tat):
        raise HTTPException(400, "Loại thông báo không hợp lệ.")
    from .loc_khach import luu_cai_dat as luu
    luu(s, nd, KHOA_CAI_DAT, sorted(set(tat)))
    return cai_dat(s, nd)
