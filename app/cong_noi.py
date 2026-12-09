"""Cổng nối sẵn: tổng đài (OmiCall) + tin nhắn (Chatwoot) — 09/12/2026 Lượt 6A.

Duy: "cứ cài vào đến lúc cần nối thì nó dễ". Mặc định TẮT. Quản trị vào Cài đặt → Kết nối: bật cổng, bấm "Tạo mã" -> được địa chỉ nhận
`https://<crm>/api/noi/<loai>/<mã>` -> dán vào phần mềm kia (webhook). CRM CHỈ NHẬN: không gọi API, không ghi gì sang OmiCall / Chatwoot
(luật OmiCall chỉ đọc).

- OmiCall (cuộc gọi kết thúc): tìm khách theo SĐT (số khách + số người liên hệ) -> thêm trao đổi "Cuộc gọi" (kết quả nghe máy / nhỡ,
  thời lượng, ghi âm) cho người có máy lẻ đó (bảng máy lẻ -> người dùng ở Cài đặt) -> báo cáo Telesales tự có số gọi điện.
  Gọi vào nhỡ -> chuông cho người phụ trách. Số chưa có khách -> chỉ ghi nhật ký cổng (không tự tạo khách).
- Chatwoot (tin nhắn khách gửi tới): tìm khách theo mã liên hệ Chatwoot (kênh "chatwoot") -> SĐT -> email; chưa có -> tạo khách
  Hộp chờ (tên + mã Chatwoot; tắt được). Mỗi cuộc hội thoại / ngày ghi 1 trao đổi (không ghi từng tin) + chuông người phụ trách.
- Không biết chắc dạng dữ liệu thật của 2 phần mềm -> đọc mềm nhiều tên ô hay gặp; mọi lần nhận lưu nguyên văn ở nhật ký cổng
  (GIU_DONG dòng / cổng) để khi nối thật xem và chỉnh. "Gửi thử" chạy y như thật nhưng không ghi gì.
Lỗi xử lý 1 lần nhận chỉ ghi nhật ký cổng + log, trả 200 cho phần mềm kia (tránh nó gửi lại dồn dập).
"""
import hashlib
import hmac
import json
import logging
import secrets
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import sdt as sdt_lib
from . import thong_bao as TB
from .bao_mat import NguoiDangDung
from .khach import _he_thong, _ma_kh_moi, ghi_nhat_ky, giai_doan_mac_dinh, tim_trung
from .loc_khach import GIO_VN
from .models import (HOP_CHO, LOAI_CONG_NOI, CongNoi, KhachHang, MaKenh, NguoiDung, NhanNoi, ThanhVien, TraoDoi, bay_gio)

log = logging.getLogger("crm.cong_noi")

GIU_DONG = 500
TOI_DA_BYTE = 20_000
TEN = {"omicall": "Tổng đài OmiCall (cuộc gọi)", "chatwoot": "Chatwoot (tin nhắn Facebook / Instagram / Zalo...)"}
MAC_DINH = {"omicall": {"may_le": {}}, "chatwoot": {"tao_hop_cho": True, "dia_chi": ""}}
HUONG_DAN = {
    "omicall": ["Mỗi cuộc gọi KẾT THÚC, tổng đài tự gửi sang CRM: số khách, gọi ra / vào, nghe máy / nhỡ, thời lượng, ghi âm, máy lẻ.",
                "CRM tìm khách theo SĐT (cả SĐT người liên hệ) -> ghi trao đổi \"Cuộc gọi\" -> báo cáo Telesales tự có số gọi điện. "
                "Số chưa có khách: chỉ ghi nhật ký bên dưới, không tự tạo khách. Khách gọi vào bị nhỡ -> chuông cho người phụ trách.",
                "Cách nối: Tạo mã -> chép địa chỉ nhận -> người quản trị tổng đài dán vào mục gửi thông báo cuộc gọi (webhook) -> Bật. "
                "CRM CHỈ NHẬN, không có mật khẩu tổng đài, không sửa / xoá gì bên tổng đài.",
                "Gán máy lẻ -> nhân viên để cuộc gọi ghi đúng người gọi."],
    "chatwoot": ["Khách nhắn tin vào Fanpage / Instagram / Zalo (đã nối vào Chatwoot) -> Chatwoot tự gửi sang CRM.",
                 "CRM tìm khách theo mã Chatwoot, rồi SĐT / email; chưa có -> tạo khách Hộp chờ (tắt được). Mỗi cuộc hội thoại / ngày "
                 "ghi 1 trao đổi \"Khách nhắn tin\" (không ghi từng tin) + chuông cho người phụ trách.",
                 "Cách nối: Tạo mã -> chép địa chỉ nhận -> Chatwoot: Settings → Integrations → Webhooks → Add, tích \"Message created\" -> Bật."],
}
MAU = {
    "omicall": {"event": "hangup", "call_id": "thu-001", "direction": "outbound", "destination_number": "0909000001",
                "disposition": "ANSWERED", "billsec": 95, "extension": "101", "recording_url": ""},
    "chatwoot": {"event": "message_created", "message_type": "incoming", "content": "Cho em hỏi máy này còn hàng không?",
                 "account": {"id": 1}, "inbox": {"id": 1, "name": "Fanpage"}, "conversation": {"id": 1},
                 "sender": {"id": 9001, "name": "Khách thử", "phone_number": "", "type": "contact"}},
}


def _bam(ma: str) -> str:
    return hashlib.sha256(ma.encode("utf-8")).hexdigest()


def _cong(s: Session, ct: int, loai: str, tao: bool = False) -> CongNoi | None:
    if loai not in LOAI_CONG_NOI:
        raise HTTPException(404, "Không có cổng này.")
    c = s.scalar(select(CongNoi).where(CongNoi.cong_ty_id == ct, CongNoi.loai == loai))
    if c is None and tao:
        c = CongNoi(cong_ty_id=ct, loai=loai, bat=False, ma_bam="", cau_hinh=dict(MAC_DINH[loai]))
        s.add(c)
        s.flush()
    return c


# ================================================================ đọc mềm dữ liệu
def _phang(d) -> dict:
    """Gộp các khối con hay gặp (data / payload / call / cdr) lên 1 tầng; khoá viết thường."""
    if isinstance(d, list) and d and isinstance(d[0], dict):
        d = d[0]
    if not isinstance(d, dict):
        return {}
    ra = {}
    for k in ("data", "payload", "call", "cdr", "body"):
        if isinstance(d.get(k), dict):
            ra.update({str(a).lower(): b for a, b in d[k].items()})
    ra.update({str(a).lower(): b for a, b in d.items() if not isinstance(b, dict) or a not in ("data", "payload", "call", "cdr", "body")})
    return ra


def _lay(d: dict, *ten, mac=None):
    for t in ten:
        v = d.get(t)
        if v not in (None, "", [], {}):
            return v
    return mac


def _so(v) -> str | None:
    try:
        return sdt_lib.chuan_hoa(v) if v not in (None, "") else None
    except ValueError:
        return None


def _giay(v) -> int:
    try:
        return max(0, int(float(v)))
    except (TypeError, ValueError):
        return 0


def _tg(giay: int) -> str:
    return f"{giay // 60} phút {giay % 60} giây" if giay >= 60 else f"{giay} giây"


SO_RA = ("destination_number", "customer_number", "customer_phone", "phone_number", "to_number", "callee", "to", "phone")
SO_VAO = ("caller_number", "customer_number", "customer_phone", "phone_number", "source_number", "from_number", "caller", "from", "phone")
TRANG_THAI_XONG = {"answered", "answer", "success", "successful", "completed", "complete", "connected", "ok", "1", "true", "thanh_cong"}
SU_KIEN_CHUA_XONG = {"ringing", "ring", "start", "started", "calling", "dialing", "progress", "in_progress", "answered_start", "invite"}


def doc_cuoc_goi(raw) -> dict:
    """Dữ liệu tổng đài -> {so, huong, duoc, giay, ghi_am, may_le, ma, chua_xong}. Không đoán được số -> so=None."""
    d = _phang(raw)
    huong_goc = str(_lay(d, "direction", "call_direction", "call_type", "type", mac="")).lower()
    ra_ngoai = any(x in huong_goc for x in ("out", "ra", "goi_di"))
    so = None
    for ten in (SO_RA if ra_ngoai else SO_VAO):
        so = _so(d.get(ten))
        if so:
            break
    tt = str(_lay(d, "disposition", "call_status", "status", "state", "result", mac="")).lower()
    giay = _giay(_lay(d, "billsec", "bill_sec", "talk_time", "talk_duration", "duration", mac=0))
    duoc = tt in TRANG_THAI_XONG or (not tt and giay > 0)
    su_kien = str(_lay(d, "event", "event_type", "call_state", mac="")).lower()
    return {"so": so, "huong": "ra" if ra_ngoai else "vao", "duoc": duoc, "giay": giay,
            "ghi_am": str(_lay(d, "recording_file", "recording_url", "record_url", "recording", "record_file", mac=""))[:500],
            "may_le": str(_lay(d, "extension", "sip_user", "agent_extension", "user_extension", "sip_number", "agent", "ext", mac="")).strip()[:40],
            "ma": str(_lay(d, "call_id", "callid", "uuid", "call_uuid", "transaction_id", "id", mac=""))[:150],
            "chua_xong": su_kien in SU_KIEN_CHUA_XONG}


def doc_tin_nhan(raw) -> dict:
    """Dữ liệu Chatwoot (webhook message_created) -> {bo_qua, lien_he, ten, so, email, hoi_thoai, tai_khoan, hop, noi_dung}."""
    d = raw if isinstance(raw, dict) else {}
    su_kien = str(d.get("event") or "")
    loai_tin = d.get("message_type")
    hoi = d.get("conversation") if isinstance(d.get("conversation"), dict) else {}
    nguoi = d.get("sender") if isinstance(d.get("sender"), dict) else {}
    if not nguoi.get("id") or str(nguoi.get("type", "contact")).lower() not in ("contact", ""):
        meta = hoi.get("meta") if isinstance(hoi.get("meta"), dict) else {}
        nguoi = meta.get("sender") if isinstance(meta.get("sender"), dict) else nguoi
    hop = d.get("inbox") if isinstance(d.get("inbox"), dict) else {}
    bo_qua = ""
    if su_kien and su_kien != "message_created":
        bo_qua = f"sự kiện {su_kien} (chỉ nhận tin mới)"
    elif loai_tin not in ("incoming", 0, "0"):
        bo_qua = "tin do nhân viên / máy gửi (chỉ nhận tin khách gửi tới)"
    elif d.get("private"):
        bo_qua = "ghi chú nội bộ"
    return {"bo_qua": bo_qua, "lien_he": str(nguoi.get("id") or "")[:100], "ten": str(nguoi.get("name") or "").strip()[:250],
            "so": _so(nguoi.get("phone_number")), "email": str(nguoi.get("email") or "").strip()[:250],
            "hoi_thoai": str(hoi.get("id") or d.get("conversation_id") or "")[:50],
            "tai_khoan": str((d.get("account") if isinstance(d.get("account"), dict) else {}).get("id") or hoi.get("account_id") or "")[:50],
            "hop": str(hop.get("name") or "").strip()[:100], "noi_dung": str(d.get("content") or "").strip()}


# ================================================================ xử lý
def _nhat_ky(s: Session, c: CongNoi, ket_qua: str, tom_tat: str, raw, ma: str = "", khach_id: int | None = None) -> NhanNoi:
    try:
        chu = json.dumps(raw, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        chu = str(raw)
    du = raw if len(chu.encode("utf-8")) <= TOI_DA_BYTE and isinstance(raw, (dict, list)) else {"_cat_bot": chu[:TOI_DA_BYTE // 2]}
    n = NhanNoi(cong_noi_id=c.id, ket_qua=ket_qua, ma_su_kien=ma, khach_id=khach_id, tom_tat=tom_tat[:500],
                du_lieu=du if isinstance(du, dict) else {"_ds": du})
    s.add(n)
    return n


def _nguoi_may_le(s: Session, c: CongNoi, may_le: str) -> int | None:
    nid = (c.cau_hinh or {}).get("may_le", {}).get(may_le) if may_le else None
    if not nid:
        return None
    ok = s.scalar(select(ThanhVien.id).where(ThanhVien.cong_ty_id == c.cong_ty_id, ThanhVien.nguoi_dung_id == int(nid),
                                             ThanhVien.dang_dung.is_(True)))
    return int(nid) if ok else None


def _da_nhan(s: Session, c: CongNoi, ma: str) -> bool:
    return bool(ma) and s.scalar(select(NhanNoi.id).where(NhanNoi.cong_noi_id == c.id, NhanNoi.ma_su_kien == ma,
                                                         NhanNoi.ket_qua.in_(("ghi_khach", "hop_cho", "khong_khop")))) is not None


def _xu_ly_goi(s: Session, c: CongNoi, raw) -> tuple[str, str, int | None, str]:
    g = doc_cuoc_goi(raw)
    ma = f"goi:{g['ma']}" if g["ma"] else ""
    if g["chua_xong"]:
        return "bo_qua", "cuộc gọi chưa kết thúc (chỉ ghi lúc kết thúc)", None, ""
    if _da_nhan(s, c, ma):
        return "trung", f"cuộc gọi {g['ma']} đã ghi rồi", None, ""
    if not g["so"]:
        return "khong_khop", "không đọc được số khách trong dữ liệu", None, ma
    t = tim_trung(s, c.cong_ty_id, g["so"])
    if not t:
        return "khong_khop", f"số {g['so']} chưa có khách", None, ma
    k = t[0]
    nguoi = _nguoi_may_le(s, c, g["may_le"])
    chu = (f"📞 Gọi {'ra' if g['huong'] == 'ra' else 'vào'} · " + (f"nghe máy, {_tg(g['giay'])}" if g["duoc"] else "không nghe máy / nhỡ")
           + (f" · máy lẻ {g['may_le']}" if g["may_le"] else "") + " (tổng đài tự ghi)" + (f"\nGhi âm: {g['ghi_am']}" if g["ghi_am"] else ""))
    s.add(TraoDoi(cong_ty_id=k.cong_ty_id, khach_id=k.id, nguoi_dung_id=nguoi, loai="cuoc_goi", noi_dung=chu,
                  ket_qua_goi="duoc" if g["duoc"] else "nho"))
    if g["huong"] == "ra" or g["duoc"]:
        k.lien_he_cuoi = bay_gio()
    k.so_tuong_tac = (k.so_tuong_tac or 0) + 1
    if g["huong"] == "vao" and not g["duoc"] and k.phu_trach_id:
        TB.an_toan(TB.gui, s, k.cong_ty_id, k.phu_trach_id, "goi_nho", f"Cuộc gọi nhỡ: {k.ten}", f"Số {g['so']}", "khach", k.id)
    return "ghi_khach", f"{k.ten} ({g['so']}) — " + ("nghe máy" if g["duoc"] else "nhỡ") + (f", máy lẻ {g['may_le']}" if g["may_le"] else ""), k.id, ma


def _tim_khach_tin(s: Session, ct: int, t: dict) -> KhachHang | None:
    if t["lien_he"]:
        k = s.scalar(select(KhachHang).join(MaKenh, MaKenh.khach_id == KhachHang.id).where(
            MaKenh.cong_ty_id == ct, MaKenh.kenh == "chatwoot", MaKenh.ma == t["lien_he"], KhachHang.xoa_luc.is_(None)))
        if k:
            return k
    tr = tim_trung(s, ct, t["so"], t["email"]) if (t["so"] or t["email"]) else None
    return tr[0] if tr else None


def _xu_ly_tin(s: Session, c: CongNoi, raw) -> tuple[str, str, int | None, str]:
    t = doc_tin_nhan(raw)
    if t["bo_qua"]:
        return "bo_qua", t["bo_qua"], None, ""
    if not t["lien_he"] and not t["so"] and not t["email"]:
        return "khong_khop", "không đọc được người gửi trong dữ liệu", None, ""
    ct = c.cong_ty_id
    ngay = bay_gio().astimezone(GIO_VN).date().isoformat()
    ma = f"tin:{t['hoi_thoai'] or t['lien_he']}:{ngay}"
    k = _tim_khach_tin(s, ct, t)
    ket = "ghi_khach"
    if k is None:
        if not (c.cau_hinh or {}).get("tao_hop_cho", True):
            return "khong_khop", f"{t['ten'] or 'người gửi'} chưa có khách (tạo Hộp chờ đang tắt)", None, ma
        k = KhachHang(cong_ty_id=ct, ma_kh=_ma_kh_moi(s, ct), trang_thai=HOP_CHO, ten=t["ten"] or f"Khách Chatwoot {t['lien_he']}",
                      sdt=None, email="", giai_doan_id=giai_doan_mac_dinh(s, ct), truong_rieng={},
                      ghi_chu=(f"Số tự khai trong Chatwoot: {t['so']}" if t["so"] else ""))
        s.add(k)
        s.flush()
        _he_thong(s, k, None, "Tạo mới khách hàng (Hộp chờ — từ tin nhắn Chatwoot" + (f", {t['hop']}" if t["hop"] else "") + ")")
        ghi_nhat_ky(s, None, "khach", k.id, "tao", sau={"ten": k.ten, "nguon": "chatwoot"}, cong_ty_id=ct)
        ket = "hop_cho"
    if t["lien_he"] and not s.scalar(select(MaKenh.id).where(MaKenh.cong_ty_id == ct, MaKenh.kenh == "chatwoot", MaKenh.ma == t["lien_he"])):
        s.add(MaKenh(cong_ty_id=ct, khach_id=k.id, kenh="chatwoot", ma=t["lien_he"], ten_hien_thi=t["ten"]))
    if _da_nhan(s, c, ma):
        return "trung", f"{k.ten}: thêm tin trong cùng hội thoại hôm nay (đã ghi 1 lần)", k.id, ""
    dia = str((c.cau_hinh or {}).get("dia_chi") or "").rstrip("/")
    link = f"\nMở hội thoại: {dia}/app/accounts/{t['tai_khoan']}/conversations/{t['hoi_thoai']}" if dia and t["tai_khoan"] and t["hoi_thoai"] else ""
    s.add(TraoDoi(cong_ty_id=ct, khach_id=k.id, nguoi_dung_id=None, loai="ghi_chu",
                  noi_dung="💬 Khách nhắn tin" + (f" qua {t['hop']}" if t["hop"] else "") + f": «{t['noi_dung'][:300] or '(tệp / ảnh)'}»" + link))
    if k.phu_trach_id:
        TB.an_toan(TB.gui, s, ct, k.phu_trach_id, "tin_nhan", f"Khách nhắn tin: {k.ten}", t["noi_dung"][:150], "khach", k.id)
    return ket, f"{k.ten}" + (" (khách mới — Hộp chờ)" if ket == "hop_cho" else "") + f": {t['noi_dung'][:80]}", k.id, ma


XU_LY = {"omicall": _xu_ly_goi, "chatwoot": _xu_ly_tin}


def nhan(s: Session, loai: str, ma: str, raw) -> dict:
    """Phần mềm ngoài gửi tới. Mã sai / cổng tắt -> 404 (không lộ cổng nào có)."""
    if loai not in LOAI_CONG_NOI or not ma or len(ma) > 200:
        raise HTTPException(404, "Không tìm thấy.")
    bam = _bam(ma)
    c = s.scalar(select(CongNoi).where(CongNoi.loai == loai, CongNoi.ma_bam == bam, CongNoi.bat.is_(True)))
    if c is None or not hmac.compare_digest(c.ma_bam, bam):
        raise HTTPException(404, "Không tìm thấy.")
    c.so_lan = (c.so_lan or 0) + 1
    c.nhan_cuoi_luc = bay_gio()
    try:
        with s.begin_nested():
            ket, tom, kid, ma_sk = XU_LY[loai](s, c, raw)
    except Exception as e:  # không làm phần mềm kia gửi lại dồn dập; Quản trị xem ở nhật ký cổng
        log.exception("Cổng %s xử lý lỗi", loai)
        ket, tom, kid, ma_sk = "loi", f"Lỗi xử lý: {type(e).__name__}: {str(e)[:200]}", None, ""
        c.loi_cuoi = f"{bay_gio().astimezone(GIO_VN):%d/%m %H:%M} {tom}"
    _nhat_ky(s, c, ket, tom, raw, ma_sk, kid)
    s.flush()
    _don(s, c)
    return {"ok": True, "ket_qua": ket}


def _don(s: Session, c: CongNoi):
    moc = s.scalar(select(NhanNoi.id).where(NhanNoi.cong_noi_id == c.id).order_by(NhanNoi.id.desc()).offset(GIU_DONG).limit(1))
    if moc:
        s.execute(delete(NhanNoi).where(NhanNoi.cong_noi_id == c.id, NhanNoi.id <= moc))


# ================================================================ Quản trị
def _can_admin(nd: NguoiDangDung):
    if not nd.la_admin():
        raise HTTPException(403, "Chỉ Nhóm Admin cài đặt kết nối.")


def _ra(s: Session, c: CongNoi | None, loai: str, so_dong: int = 30) -> dict:
    them = {"huong_dan": HUONG_DAN[loai], "mau": MAU[loai]}
    if c is None:
        return {**them, "loai": loai, "ten": TEN[loai], "bat": False, "co_ma": False, "cau_hinh": dict(MAC_DINH[loai]), "so_lan": 0,
                "nhan_cuoi_luc": None, "loi_cuoi": "", "nhat_ky": [], "dem": {}}
    from .cong_viec import _iso
    dem = dict(s.execute(select(NhanNoi.ket_qua, func.count()).where(NhanNoi.cong_noi_id == c.id, NhanNoi.luc >= bay_gio() - timedelta(days=7))
                         .group_by(NhanNoi.ket_qua)).all())
    nk = s.scalars(select(NhanNoi).where(NhanNoi.cong_noi_id == c.id).order_by(NhanNoi.id.desc()).limit(so_dong)).all()
    return {**them, "loai": loai, "ten": TEN[loai], "bat": c.bat, "co_ma": bool(c.ma_bam), "cau_hinh": {**MAC_DINH[loai], **(c.cau_hinh or {})},
            "so_lan": c.so_lan or 0, "nhan_cuoi_luc": _iso(c.nhan_cuoi_luc), "loi_cuoi": c.loi_cuoi or "", "dem": dem,
            "nhat_ky": [{"id": n.id, "luc": _iso(n.luc), "ket_qua": n.ket_qua, "tom_tat": n.tom_tat, "khach_id": n.khach_id, "du_lieu": n.du_lieu}
                        for n in nk]}


def danh_sach(s: Session, nd: NguoiDangDung) -> dict:
    _can_admin(nd)
    ct = nd.cong_ty_id
    nguoi = s.execute(select(NguoiDung.id, NguoiDung.ho_ten).join(ThanhVien, ThanhVien.nguoi_dung_id == NguoiDung.id).where(
        ThanhVien.cong_ty_id == ct, ThanhVien.dang_dung.is_(True)).order_by(NguoiDung.ho_ten)).all()
    return {"cong": [_ra(s, _cong(s, ct, l), l) for l in LOAI_CONG_NOI], "nguoi": [{"id": i, "ten": t} for i, t in nguoi]}


def luu(s: Session, nd: NguoiDangDung, loai: str, body: dict) -> dict:
    _can_admin(nd)
    c = _cong(s, nd.cong_ty_id, loai, tao=True)
    trc = {"bat": c.bat, "cau_hinh": c.cau_hinh}
    if "bat" in body:
        bat = bool(body["bat"])
        if bat and not c.ma_bam:
            raise HTTPException(400, "Bấm \"Tạo mã\" trước rồi mới bật.")
        c.bat = bat
    if isinstance(body.get("cau_hinh"), dict):
        ch = {**MAC_DINH[loai], **(c.cau_hinh or {})}
        moi = body["cau_hinh"]
        if loai == "omicall" and isinstance(moi.get("may_le"), dict):
            ml = {}
            hop_le = set(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == nd.cong_ty_id)))
            for k, v in list(moi["may_le"].items())[:500]:
                k = str(k).strip()[:40]
                if not k:
                    continue
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    raise HTTPException(400, f"Máy lẻ {k}: người dùng không hợp lệ.")
                if v not in hop_le:
                    raise HTTPException(400, f"Máy lẻ {k}: người dùng không thuộc công ty này.")
                ml[k] = v
            ch["may_le"] = ml
        if loai == "chatwoot":
            if "tao_hop_cho" in moi:
                ch["tao_hop_cho"] = bool(moi["tao_hop_cho"])
            if "dia_chi" in moi:
                dc = str(moi["dia_chi"] or "").strip().rstrip("/")[:200]
                if dc and not dc.startswith(("https://", "http://")):
                    raise HTTPException(400, "Địa chỉ Chatwoot phải bắt đầu bằng https://")
                ch["dia_chi"] = dc
        c.cau_hinh = ch
    c.sua_boi_id, c.sua_luc = nd.nguoi.id, bay_gio()
    ghi_nhat_ky(s, nd, "cong_noi", c.id, "sua", truoc=trc, sau={"bat": c.bat, "cau_hinh": c.cau_hinh})
    return _ra(s, c, loai)


def tao_ma(s: Session, nd: NguoiDangDung, loai: str) -> dict:
    """Mã mới (mã cũ hết dùng ngay). Mã gốc chỉ trả về 1 lần này."""
    _can_admin(nd)
    c = _cong(s, nd.cong_ty_id, loai, tao=True)
    ma = secrets.token_urlsafe(24)
    c.ma_bam = _bam(ma)
    c.sua_boi_id, c.sua_luc = nd.nguoi.id, bay_gio()
    ghi_nhat_ky(s, nd, "cong_noi", c.id, "tao_ma", sau={"loai": loai})
    return {"duong_dan": f"/api/noi/{loai}/{ma}", "bat": c.bat}


def gui_thu(s: Session, nd: NguoiDangDung, loai: str, raw) -> dict:
    """Chạy y như nhận thật trên dữ liệu mẫu rồi HUỶ (không ghi gì) — để Quản trị kiểm trước khi nối."""
    _can_admin(nd)
    c = _cong(s, nd.cong_ty_id, loai)
    if c is None:
        c = CongNoi(id=0, cong_ty_id=nd.cong_ty_id, loai=loai, cau_hinh=dict(MAC_DINH[loai]))
    sp = s.begin_nested()
    try:
        ket, tom, kid, _ = XU_LY[loai](s, c, raw)
    except Exception as e:
        ket, tom, kid = "loi", f"Lỗi xử lý: {type(e).__name__}: {str(e)[:200]}", None
    finally:
        sp.rollback()
    return {"ket_qua": ket, "tom_tat": tom, "khach_id": kid,
            "doc_duoc": doc_cuoc_goi(raw) if loai == "omicall" else doc_tin_nhan(raw)}
