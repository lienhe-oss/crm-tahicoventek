"""Chuẩn hoá số điện thoại Việt Nam để chống trùng khách.

'+84 912.345.678', '84912345678', '0912 345 678' -> '0912345678'.
"""
import re


def chuan_hoa(sdt: str | None) -> str | None:
    if sdt is None:
        return None
    so = re.sub(r"\D", "", str(sdt))
    if not so:
        return None
    if so.startswith("84") and len(so) >= 11:
        so = "0" + so[2:]
    elif not so.startswith("0") and len(so) == 9:
        so = "0" + so
    if not (so.startswith("0") and 10 <= len(so) <= 11):
        raise ValueError(f"Số điện thoại không hợp lệ: {sdt}")
    return so
