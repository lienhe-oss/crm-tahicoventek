"""Chống chèn công thức vào Excel xuất ra (10/12/2026, kiểm thử KT-11).

Ô chữ bắt đầu bằng = + - @ (hoặc Tab / xuống dòng) bị Excel hiểu là CÔNG THỨC -> ai đó đặt tên sản phẩm / khách là `=HYPERLINK(...)`
thì người tải Excel bị dính. Thêm dấu ' đầu ô để thành chữ thường. Xuất khách đã làm riêng từ trước (excel_khach.xuat);
xuất sản phẩm và các báo cáo dùng hàm này."""


def an_toan(v):
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") and v.strip() not in ("-", "—", "--"):
        return "'" + v
    return v
