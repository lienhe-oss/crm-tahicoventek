"""Tạo bản HTML (mở bằng trình duyệt, có ảnh) cho các tài liệu hướng dẫn tai_lieu/*.md — 07/12/2026.

Chạy:  .venv\\Scripts\\python tools\\tai_lieu_html.py      -> tai_lieu/HUONG_DAN_LUOT_x.html + tai_lieu/index.html
Sửa tài liệu thì sửa tệp .md rồi chạy lại lệnh này (HTML chỉ là bản xem, không sửa tay).
Không cần cài thư viện: chuyển đủ phần Markdown tài liệu đang dùng (tiêu đề, danh sách, bảng, trích dẫn, ảnh, chữ đậm, mã, liên kết).
"""
import html
import re
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent / "tai_lieu"

CSS = """
body{font-family:Segoe UI,Arial,sans-serif;max-width:960px;margin:0 auto;padding:24px 18px 60px;line-height:1.6;color:#1e293b;background:#f8fafc}
h1{color:#0f766e;border-bottom:3px solid #0f766e;padding-bottom:6px}h2{color:#0f766e;margin-top:36px;border-bottom:1px solid #cbd5e1;padding-bottom:4px}
h3{margin-top:24px}a{color:#0f766e}code{background:#e2e8f0;padding:1px 5px;border-radius:4px;font-size:.92em}
pre{background:#0f172a;color:#e2e8f0;padding:12px;border-radius:8px;overflow:auto}pre code{background:none;color:inherit}
blockquote{margin:12px 0;padding:8px 14px;background:#ecfdf5;border-left:4px solid #0f766e;border-radius:4px}
table{border-collapse:collapse;margin:12px 0;width:100%;background:#fff}th,td{border:1px solid #cbd5e1;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f1f5f9}img{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;margin:8px 0;box-shadow:0 1px 4px #0001;display:block}
li{margin:3px 0}.muc-luc{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:10px 18px;margin:16px 0}
.muc-luc ul{margin:4px 0;padding-left:18px}.ve{font-size:.9em}hr{border:0;border-top:1px solid #cbd5e1;margin:24px 0}
"""


def _dong(t: str) -> str:
    """Định dạng trong 1 dòng: mã, ảnh, liên kết, chữ đậm / nghiêng."""
    phan = re.split(r"(`[^`]+`)", t)
    ra = []
    for p in phan:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            ra.append("<code>" + html.escape(p[1:-1]) + "</code>")
            continue
        p = html.escape(p, quote=False)
        p = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: f'<img src="{m.group(2)}" alt="{m.group(1)}" title="{m.group(1)}" loading="lazy">', p)
        p = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{re.sub(r"[.]md$", ".html", m.group(2))}">{m.group(1)}</a>', p)
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", p)
        ra.append(p)
    return "".join(ra)


def _id(t: str) -> str:
    return "m-" + re.sub(r"[^0-9a-zA-Z]+", "-", t.split(".")[0].strip()).strip("-").lower() if re.match(r"^\d", t) else \
        "m-" + str(abs(hash(t)) % 10**8)


def chuyen(md: str) -> tuple[str, str, list]:
    dong = md.splitlines()
    ra, muc, tieu_de = [], [], ""
    i = 0
    danh_sach = []  # ngăn xếp (thẻ, mức thụt)

    def dong_ds(den=-1):
        while danh_sach and danh_sach[-1][1] > den:
            ra.append(f"</li></{danh_sach.pop()[0]}>")

    doan = []

    def xong_doan():
        if doan:
            ra.append("<p>" + " ".join(_dong(x) for x in doan) + "</p>")
            doan.clear()

    while i < len(dong):
        d = dong[i]
        s = d.strip()
        if s.startswith("```"):
            xong_doan(); dong_ds()
            j = i + 1
            khoi = []
            while j < len(dong) and not dong[j].strip().startswith("```"):
                khoi.append(dong[j]); j += 1
            ra.append("<pre><code>" + html.escape("\n".join(khoi)) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            xong_doan(); dong_ds()
            cap, t = len(m.group(1)), m.group(2)
            if cap == 1 and not tieu_de:
                tieu_de = t
            ma = _id(t)
            if cap == 2:
                muc.append((ma, t))
            ra.append(f'<h{cap} id="{ma}">{_dong(t)}</h{cap}>')
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(dong) and re.match(r"^\|?\s*:?-{2,}", dong[i + 1].strip()):
            xong_doan(); dong_ds()
            o = lambda x: [c.strip() for c in x.strip().strip("|").split("|")]  # noqa: E731
            bang = ["<table><thead><tr>" + "".join(f"<th>{_dong(c)}</th>" for c in o(d)) + "</tr></thead><tbody>"]
            j = i + 2
            while j < len(dong) and dong[j].strip().startswith("|"):
                bang.append("<tr>" + "".join(f"<td>{_dong(c)}</td>" for c in o(dong[j])) + "</tr>"); j += 1
            ra.append("".join(bang) + "</tbody></table>")
            i = j
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):  # đường kẻ ngang
            xong_doan(); dong_ds()
            ra.append("<hr>")
            i += 1
            continue
        if s.startswith(">"):
            xong_doan(); dong_ds()
            khoi = []
            while i < len(dong) and dong[i].strip().startswith(">"):
                khoi.append(dong[i].strip()[1:].strip()); i += 1
            ra.append("<blockquote>" + "<br>".join(_dong(x) for x in khoi) + "</blockquote>")
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", d)
        if m:
            xong_doan()
            thut, the = len(m.group(1)), ("ol" if m.group(2)[0].isdigit() else "ul")
            if danh_sach and thut < danh_sach[-1][1]:
                dong_ds(thut)
            if danh_sach and danh_sach[-1][1] == thut and danh_sach[-1][0] != the:
                ra.append(f"</li></{danh_sach.pop()[0]}>")
            if not danh_sach or thut > danh_sach[-1][1]:
                ra.append(f"<{the}><li>"); danh_sach.append((the, thut))
            else:
                ra.append("</li><li>")
            ra.append(_dong(m.group(3)))
            i += 1
            continue
        if not s:
            xong_doan()
            # dòng trống giữa các mục danh sách: giữ danh sách nếu dòng sau vẫn là mục / dòng thụt
            sau = dong[i + 1] if i + 1 < len(dong) else ""
            if danh_sach and not (re.match(r"^\s*([-*]|\d+\.)\s+", sau) or (sau.startswith(" ") and sau.strip())):
                dong_ds()
            i += 1
            continue
        if danh_sach and d.startswith(" "):  # dòng nối tiếp của mục danh sách
            ra.append(" " + _dong(s))
            i += 1
            continue
        dong_ds()
        doan.append(s)
        i += 1
    xong_doan(); dong_ds()
    return tieu_de, "\n".join(ra), muc


def trang(tieu_de: str, than: str, muc: list) -> str:
    ml = ('<nav class="muc-luc"><b>Mục lục</b><ul>' + "".join(f'<li><a href="#{a}">{_dong(t)}</a></li>' for a, t in muc) + "</ul></nav>") if len(muc) > 2 else ""
    if ml and "</blockquote>" in than:  # mục lục ngay sau dòng "Bản x · cập nhật"
        than = than.replace("</blockquote>", "</blockquote>" + ml, 1)
    elif ml:
        than = ml + than
    return (f'<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(tieu_de)}</title><style>{CSS}</style></head><body>"
            f'<p class="ve"><a href="index.html">‹ Tất cả tài liệu</a></p>{than}</body></html>')


def main():
    ds = []
    for p in sorted(GOC.glob("HUONG_DAN_*.md")):
        tieu_de, than, muc = chuyen(p.read_text(encoding="utf-8"))
        ra = p.with_suffix(".html")
        ra.write_text(trang(tieu_de or p.stem, than, muc), encoding="utf-8")
        ds.append((ra.name, tieu_de or p.stem))
        print("Đã tạo", ra)
    chi_muc = ("<h1>Tài liệu hướng dẫn CRM</h1><p>Mở từng phần:</p><ul>" + "".join(f'<li><a href="{f}">{html.escape(t)}</a></li>' for f, t in ds)
               + "</ul><p class=\"ve\">Bản HTML tạo từ tệp .md cùng thư mục (tools/tai_lieu_html.py).</p>")
    (GOC / "index.html").write_text(trang("Tài liệu hướng dẫn CRM", chi_muc, []).replace('<p class="ve"><a href="index.html">‹ Tất cả tài liệu</a></p>', "", 1),
                                    encoding="utf-8")
    print("Đã tạo", GOC / "index.html")


if __name__ == "__main__":
    main()
