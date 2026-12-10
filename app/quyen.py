"""Phân quyền kiểu Getfly: Nhóm quyền + bảng ô tích (dòng = chức năng, cột = Truy cập / Thêm / Sửa / Xoá / Duyệt /
Thanh toán / Xem tất cả).

05/12/2026 Lượt 0 (chú: CRM bám sát Getfly để nhân viên đổi không bỡ ngỡ). Khảo sát: _getfly/quan_tri lượt 1 mục 1.2 + xem bù A1.
Chỉ có dòng của phân hệ đã làm; lượt sau thêm dòng vào DONG (thứ tự giữ như Getfly).
"""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import BoPhan, NhomQuyen, ThanhVien

T, TH, S, X, D, TT, A = "truy_cap", "them", "sua", "xoa", "duyet", "thanh_toan", "xem_tat_ca"
COT = [(T, "Truy cập"), (TH, "Thêm mới"), (S, "Chỉnh sửa"), (X, "Xóa"), (D, "Duyệt"), (TT, "Thanh toán"), (A, "Xem tất cả")]
MA_COT = [c for c, _ in COT]

# (mã, tên, cấp thụt lề, các cột có ô, ghi chú). Dòng không có cột = tiêu đề nhóm.
DONG = [
    ("quan_ly_phong_ban", "Quản lý phòng ban", 0, [T, TH, S, X], ""),
    ("quan_ly_nguoi_dung", "Quản lý người dùng", 0, [T, TH, S, X], ""),
    ("quan_ly_quyen", "Quản lý quyền", 0, [T, TH, S, X], ""),
    ("crm", "CRM", 0, [], ""),
    ("cai_dat_crm", "Cài đặt CRM", 1, [T, S], "Danh mục khách, quy tắc sinh mã"),
    # 08/12/2026 Lượt 4A: bán hàng (thứ tự như phần mềm cũ: CRM → Bán hàng → Báo giá … ; Dùng chung → Sản phẩm)
    ("ban_hang", "Bán hàng", 1, [], ""),
    ("bao_gia", "Báo giá", 2, [T, TH, S, X, D, A], "Không tích Xem tất cả = báo giá mình thực hiện / mình tạo"),
    ("don_hang", "Đơn hàng bán", 2, [T, TH, S, X, D, TT, A], "Duyệt = duyệt đơn; Thanh toán = ghi / huỷ phiếu thu. Không tích Xem tất cả = đơn mình thực hiện / mình tạo"),
    ("download_don_hang", "Download ĐH bán", 2, [T], "Tải Excel danh sách đơn"),
    ("loi_nhuan_don", "Lợi nhuận ĐH", 2, [T], "Thấy giá mua / giá nhập và lợi nhuận (sản phẩm, đơn hàng)"),
    ("don_hang_phong_ban", "Đơn hàng bán của phòng ban trực thuộc", 2, [T, S, X], "Đơn người trong phòng mình + phòng con thực hiện"),
    ("bao_gia_phong_ban", "Báo giá của phòng ban trực thuộc", 2, [T, S, X], "Báo giá người trong phòng mình + phòng con thực hiện"),
    ("dung_chung", "Dùng chung", 1, [], ""),
    ("san_pham", "Sản phẩm", 2, [T, TH, S, X], "Mọi người có Truy cập đều xem được danh sách sản phẩm"),
    ("download_san_pham", "Download sản phẩm", 3, [T], "Tải Excel danh sách sản phẩm"),
    ("khach_hang", "Khách hàng", 2, [T, TH, S, X, A], "Không tích Xem tất cả = chỉ khách mình phụ trách / liên quan"),
    ("xoa_han_khach", "Xóa hẳn khách hàng", 3, [T], "Xem + khôi phục thùng rác"),
    ("merge_khach", "Merge khách hàng", 3, [T], "Gộp khách trùng"),
    ("chuyen_phu_trach", "Chuyển người phụ trách khách hàng", 3, [T], "Không tích = nhân viên không tự đẩy khách cho người khác"),
    ("download_khach", "Download khách hàng", 2, [T], "Xuất Excel (làm ở Lượt 1)"),
    ("import_khach", "Import khách hàng", 2, [T], "Nhập Excel (làm ở Lượt 1)"),
    ("khach_phong_ban", "Khách hàng của phòng ban trực thuộc", 2, [T, S, X], "Phòng mình + các phòng con"),
    # 06/12/2026 Lượt 2A
    ("cong_viec", "Công việc", 2, [T, TH, S, X, A], "Không tích Xem tất cả = việc mình làm / mình giao / mình liên quan"),
    ("cong_viec_phong_ban", "Công việc của phòng ban trực thuộc", 2, [T, S, X], "Việc người trong phòng mình + phòng con làm"),
    # 06/12/2026 Lượt 2E
    ("du_an", "Dự án", 2, [T, TH, S, X, A], "Truy cập = xem dự án công khai + dự án mình tham gia; Xem tất cả = thấy cả dự án riêng tư"),
    # 07/12/2026 Lượt 3A
    ("chien_dich_co_hoi", "Chiến dịch - Cơ hội", 1, [], ""),
    ("chien_dich", "Chiến dịch", 2, [T, TH, S, X, A], "Không tích Xem tất cả = chiến dịch mình quản lý / tham gia / tạo"),
    ("co_hoi", "Cơ hội", 2, [T, TH, S, X, A], "Không tích Xem tất cả = cơ hội mình phụ trách + cơ hội trong chiến dịch mình quản lý"),
    ("thong_ke", "Thống kê KPI (Báo cáo)", 0, [], ""),
    ("bao_cao_khach", "Khách hàng", 1, [T, A], "Không tích Xem tất cả = số của mình (hoặc phòng ban trực thuộc nếu tích dòng dưới)"),
    # 08/12/2026 Lượt 5A: mỗi báo cáo 1 dòng (thứ tự như phần mềm cũ) + phạm vi phòng ban + tải Excel + mục tiêu doanh số.
    ("bao_cao_nhan_vien", "Phòng ban / Nhân viên", 1, [T, A], "Mục tiêu · doanh số · doanh thu · đã thu, thống kê tổng hợp, báo cáo công việc từng người"),
    ("bao_cao_san_pham", "Sản phẩm", 1, [T, A], "Doanh số / doanh thu theo sản phẩm (không có giá mua / lợi nhuận)"),
    ("bao_cao_chien_dich", "Chiến dịch", 1, [T, A], "Cơ hội theo bước, doanh thu chiến dịch"),
    ("bao_cao_cong_viec", "Công việc", 1, [T, A], "Mức độ, chậm tiến độ, sao đánh giá"),
    ("bao_cao_telesales", "Telesales", 1, [T, A], "Khách mới -> đã gọi -> lịch hẹn -> đơn -> đã thu theo người phụ trách"),
    ("bao_cao_phong_ban", "Báo cáo của phòng ban trực thuộc", 1, [T], "Thấy số của người trong phòng mình + phòng con (không cần Xem tất cả)"),
    ("download_bao_cao", "Download báo cáo", 1, [T], "Tải Excel các bảng báo cáo"),
    ("muc_tieu", "Mục tiêu doanh số", 1, [T, S], "Truy cập = xem mục tiêu; Chỉnh sửa = đặt mục tiêu từng người theo tháng"),
]
O_CUA_DONG = {ma: cot for ma, _, _, cot, _ in DONG}
# Ô "nặng": tên nhóm có chữ "chỉ xem" mà tích các ô này -> cảnh báo đỏ (lỗi thấy ở phần mềm cũ của TAHICO, xem bù A1).
O_GHI = {TH, S, X, D, TT}
DONG_QUAN_LY = {"quan_ly_phong_ban", "quan_ly_nguoi_dung", "quan_ly_quyen", "cai_dat_crm", "xoa_han_khach",
                "merge_khach", "chuyen_phu_trach", "download_khach", "import_khach", "loi_nhuan_don", "download_don_hang",
                "download_bao_cao"}


def day_du() -> dict:
    return {ma: list(cot) for ma, cot in O_CUA_DONG.items() if cot}


def lam_sach(q: dict | None) -> dict:
    """Chỉ giữ dòng / ô có thật, theo đúng thứ tự cột."""
    ra = {}
    for ma, cot in (q or {}).items():
        if ma in O_CUA_DONG and isinstance(cot, list):
            giu = [c for c in MA_COT if c in cot and c in O_CUA_DONG[ma]]
            if giu:
                ra[ma] = giu
    return ra


def la_tap_con(con: dict, cha: dict) -> bool:
    return all(set(cot) <= set(cha.get(ma, [])) for ma, cot in con.items())


def canh_bao(ten: str, q: dict) -> str:
    import unicodedata
    goc = "".join(c for c in unicodedata.normalize("NFD", (ten or "").lower().replace("đ", "d"))
                  if unicodedata.category(c) != "Mn")
    if "chi xem" not in goc:
        return ""
    nang = [ma for ma, cot in q.items() if set(cot) & O_GHI or ma in DONG_QUAN_LY]
    if not nang:
        return ""
    ten_dong = {m: t for m, t, *_ in DONG}
    return ("Tên nhóm là \"chỉ xem\" nhưng đang có quyền ghi / quản lý: " + ", ".join(ten_dong[m] for m in nang)
            + ". Kiểm lại (phần mềm cũ từng có nhóm \"Chỉ xem\" mà quyền rộng).")


def _q(*cap) -> dict:
    """_q(("khach_hang", "T Th S"), ...) -> {"khach_hang": [...]} cho dễ đọc."""
    ky = {"T": T, "Th": TH, "S": S, "X": X, "D": D, "TT": TT, "A": A}
    return lam_sach({ma: [ky[x] for x in o.split()] for ma, o in cap})


# Nhóm mặc định — quyền khách lấy theo Getfly TAHICO (xem bù A1). Tạm; Quản trị tự sửa trong Cài đặt → Phân quyền.
NHOM_ADMIN = "Nhóm Admin"
NHOM_MAC_DINH = [
    (NHOM_ADMIN, None, "Đủ mọi quyền, không sửa / xoá được.", True, {}),
    ("Ban Giám Đốc", NHOM_ADMIN, "Xem + sửa mọi khách, xoá, gộp, xuất; xem người dùng / phòng ban.", False,
     _q(("quan_ly_phong_ban", "T"), ("quan_ly_nguoi_dung", "T"), ("cai_dat_crm", "T"), ("khach_hang", "T Th S X A"),
        ("xoa_han_khach", "T"), ("merge_khach", "T"), ("chuyen_phu_trach", "T"), ("download_khach", "T"),
        ("import_khach", "T"), ("khach_phong_ban", "T S X"), ("bao_cao_khach", "T A"), ("bao_cao_nhan_vien", "T A"), ("bao_cao_san_pham", "T A"), ("bao_cao_chien_dich", "T A"),
        ("bao_cao_cong_viec", "T A"), ("bao_cao_telesales", "T A"), ("download_bao_cao", "T"), ("muc_tieu", "T S"), ("cong_viec", "T Th S X A"), ("du_an", "T Th S X A"),
        ("chien_dich", "T Th S X A"), ("co_hoi", "T Th S X A"),
        ("san_pham", "T Th S X"), ("download_san_pham", "T"), ("bao_gia", "T Th S X D A"), ("don_hang", "T Th S X D TT A"),
        ("download_don_hang", "T"), ("loi_nhuan_don", "T"))),
    ("Sales Admin", NHOM_ADMIN, "Quản lý data khách toàn công ty, chia / chuyển khách, gộp trùng, danh mục khách.", False,
     _q(("quan_ly_nguoi_dung", "T"), ("cai_dat_crm", "T S"), ("khach_hang", "T Th S X A"), ("xoa_han_khach", "T"),
        ("merge_khach", "T"), ("chuyen_phu_trach", "T"), ("download_khach", "T"), ("import_khach", "T"),
        ("khach_phong_ban", "T S X"), ("bao_cao_khach", "T A"), ("bao_cao_nhan_vien", "T A"), ("bao_cao_san_pham", "T A"), ("bao_cao_chien_dich", "T A"),
        ("bao_cao_cong_viec", "T A"), ("bao_cao_telesales", "T A"), ("download_bao_cao", "T"), ("muc_tieu", "T S"), ("cong_viec", "T Th S X A"), ("du_an", "T Th S X A"),
        ("chien_dich", "T Th S X A"), ("co_hoi", "T Th S X A"),
        ("san_pham", "T Th S X"), ("download_san_pham", "T"), ("bao_gia", "T Th S X D A"), ("don_hang", "T Th S X D TT A"),
        ("download_don_hang", "T"))),
    ("Trưởng nhóm kinh doanh", None, "Thấy + sửa khách của phòng mình và phòng con, chuyển khách trong phòng.", False,
     _q(("khach_hang", "T Th S"), ("merge_khach", "T"), ("chuyen_phu_trach", "T"), ("khach_phong_ban", "T S X"),
        ("bao_cao_khach", "T"), ("bao_cao_nhan_vien", "T"), ("bao_cao_san_pham", "T"), ("bao_cao_chien_dich", "T"),
        ("bao_cao_cong_viec", "T"), ("bao_cao_telesales", "T"), ("bao_cao_phong_ban", "T"), ("muc_tieu", "T"), ("cong_viec", "T Th S X"), ("cong_viec_phong_ban", "T S X"), ("du_an", "T Th S X"),
        ("chien_dich", "T Th S"), ("co_hoi", "T Th S X"),
        ("san_pham", "T"), ("bao_gia", "T Th S X D"), ("don_hang", "T Th S D TT"), ("don_hang_phong_ban", "T S"), ("bao_gia_phong_ban", "T S"))),
    ("Nhân viên kinh doanh", "Trưởng nhóm kinh doanh", "Chỉ khách mình phụ trách / được thêm làm người liên quan.", False,
     _q(("khach_hang", "T Th S"), ("cong_viec", "T Th S"), ("du_an", "T"), ("chien_dich", "T"), ("co_hoi", "T Th S"),
        ("san_pham", "T"), ("bao_gia", "T Th S X"), ("don_hang", "T Th S"),
        ("bao_cao_nhan_vien", "T"), ("bao_cao_cong_viec", "T"), ("bao_cao_telesales", "T"), ("muc_tieu", "T"))),
    ("Kế toán", None, "Xem tất cả khách (chỉ đọc) như phần mềm cũ.", False,
     _q(("khach_hang", "T A"), ("bao_cao_khach", "T A"), ("bao_cao_nhan_vien", "T A"), ("bao_cao_san_pham", "T A"), ("download_bao_cao", "T"), ("muc_tieu", "T"), ("cong_viec", "T Th S"), ("du_an", "T"),
        ("chien_dich", "T A"), ("co_hoi", "T A"),
        ("san_pham", "T Th S"), ("download_san_pham", "T"), ("bao_gia", "T A"), ("don_hang", "T S D TT A"), ("download_don_hang", "T"),
        ("loi_nhuan_don", "T"))),
    ("Kho", None, "Xem đơn hàng để xuất / giao (không thấy giá mua).", False, _q(("khach_hang", "T"), ("cong_viec", "T Th S"), ("du_an", "T"),
                                                                                ("san_pham", "T"), ("don_hang", "T A"))),
    ("Kỹ thuật", None, "Xem tất cả khách (chỉ đọc) để đi lắp / sửa.", False, _q(("khach_hang", "T A"), ("cong_viec", "T Th S"), ("du_an", "T"),
                                                                              ("san_pham", "T"), ("don_hang", "T A"))),
    ("Marketing", None, "Chưa vào khách (như phần mềm cũ: nhóm truyền thông không có quyền khách).", False, _q(("cong_viec", "T Th S"), ("du_an", "T Th S"),
                                                                                             ("chien_dich", "T Th S X"), ("co_hoi", "T Th S"),
                                                                                             ("san_pham", "T"))),
    ("Chỉ xem", None, "Chỉ xem; được ghi chú / bình luận, không thêm / sửa / xoá dữ liệu khác.", False, _q(("khach_hang", "T A"), ("cong_viec", "T A"), ("du_an", "T"),
                                                                     ("chien_dich", "T A"), ("co_hoi", "T A"),
                                                                     ("san_pham", "T"), ("bao_gia", "T A"), ("don_hang", "T A"))),
]


def tao_nhom_mac_dinh(s: Session, cong_ty_id: int) -> dict[str, NhomQuyen]:
    co = {n.ten: n for n in s.scalars(select(NhomQuyen).where(NhomQuyen.cong_ty_id == cong_ty_id))}
    for i, (ten, cha, mo_ta, khoa, q) in enumerate(NHOM_MAC_DINH):
        if ten not in co:
            n = NhomQuyen(cong_ty_id=cong_ty_id, ten=ten, mo_ta=mo_ta, khoa=khoa, quyen=q, thu_tu=i)
            s.add(n)
            s.flush()
            co[ten] = n
    for ten, cha, *_ in NHOM_MAC_DINH:
        if cha and co[ten].cha_id is None and cha in co:
            co[ten].cha_id = co[cha].id
    s.flush()
    return co


def quyen_cua(nhom: NhomQuyen | None) -> dict:
    if not nhom:
        return {}
    return day_du() if nhom.khoa else lam_sach(nhom.quyen)


# ---------------------------------------------------------------- phòng ban trực thuộc
def phong_con(s: Session, cong_ty_id: int, goc_id: int | None) -> set[int]:
    """Phòng goc_id + mọi phòng con cháu."""
    if not goc_id:
        return set()
    con: dict[int, list[int]] = {}
    for b in s.scalars(select(BoPhan).where(BoPhan.cong_ty_id == cong_ty_id)):
        if b.cha_id:
            con.setdefault(b.cha_id, []).append(b.id)
    ra, hang = set(), [goc_id]
    while hang:
        x = hang.pop()
        if x in ra:
            continue
        ra.add(x)
        hang.extend(con.get(x, []))
    return ra


def nguoi_phong_truc_thuoc(s: Session, tv: ThanhVien) -> list[int]:
    """Người (cả đã nghỉ — khách cũ của họ vẫn thuộc phòng) trong phòng của tv + phòng con."""
    phong = phong_con(s, tv.cong_ty_id, tv.bo_phan_id)
    if not phong:
        return [tv.nguoi_dung_id]
    return list(s.scalars(select(ThanhVien.nguoi_dung_id).where(ThanhVien.cong_ty_id == tv.cong_ty_id,
                                                                ThanhVien.bo_phan_id.in_(phong))))


def kiem_khong_leo_quyen(nguoi_lam_khoa: bool, quyen_nguoi_lam: dict, quyen_moi: dict, khoa_moi: bool = False):
    if nguoi_lam_khoa:
        return
    if khoa_moi or not la_tap_con(quyen_moi, quyen_nguoi_lam):
        raise HTTPException(403, "Không được gán / đặt quyền lớn hơn quyền của chính bạn (nhờ người trong Nhóm Admin).")
