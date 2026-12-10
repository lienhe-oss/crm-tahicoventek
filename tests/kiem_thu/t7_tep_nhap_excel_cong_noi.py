"""KT: tải tệp lên / xuống, nhập Excel hỏng, cổng nối /api/noi."""
import io, zipfile, time, os, json
from khung import *
import openpyxl
chuan_bi()
C = {t: vao(t) for t in ("qt", "sa", "nv1", "nv2", "nv3", "tahq")}
sa, nv2, qt = C["sa"], C["nv2"], C["qt"]
k = sa.post("/api/khach", json={"ten": "K", "sdt": "0911555001"}).json()["id"]
cv = sa.post("/api/cong-viec", json={"ten": "V", "khach": [k]}).json()["id"]
print("== A. Tệp đính kèm công việc")
def up(c, ten, b, url=None):
    return c.post(url or f"/api/cong-viec/{cv}/tep", files={"tep": (ten, b, "application/octet-stream")})
for ten in ("../../../etc/passwd", "..\\..\\evil.txt", "a.exe", "a.EXE ", "a.exe.", "a.exe::$DATA", "a.html", "a.xlsm", "a.docm", "a.jsp", "a.svg", "a.pdf", "a\x00.txt", "con", "x" * 400 + ".txt", "tệp tiếng Việt.txt", '"><img src=x onerror=1>.txt'):
    r = up(sa, ten, b"noi dung")
    print(f"   {ten[:30]!r:34} -> {r.status_code} {r.json().get('ten', r.json().get('detail'))!r:.80}")
for ten, nhan in (("a.xlsm", "macro Excel"), ("a.docm", "macro Word"), ("a.jsp", "jsp"), ("a.msi", "msi")):
    r = up(sa, ten, b"x")
    if r.status_code == 200 and nhan in ("macro Excel", "macro Word"): print(f"   * {ten} ({nhan}) được nhận")
r = up(sa, "big.bin", b"x" * (10 * 1024 * 1024 + 1)); kiem(r.status_code == 400, "tệp > 10MB bị chặn", r.status_code)
r = up(sa, "e.txt", b""); kiem(r.status_code == 400, "tệp rỗng bị chặn", r.status_code)
tid = sa.get(f"/api/cong-viec/{cv}").json()["tep"][0]["id"]
r = nv2.get(f"/api/cong-viec/{cv}/tep/{tid}"); kiem(r.status_code in (403, 404), "người không liên quan tải tệp -> 404/403", r.status_code)
r = C["tahq"].get(f"/api/cong-viec/{cv}/tep/{tid}"); kiem(r.status_code in (403, 404), "công ty khác tải tệp -> 404/403", r.status_code)
r = sa.get(f"/api/cong-viec/{cv}/tep/{tid}"); print("   tải về: ", r.status_code, r.headers.get("content-disposition"), r.headers.get("content-type"))
# lấy tệp bằng cv khác (tid của cv này qua cv khác)
cv2 = sa.post("/api/cong-viec", json={"ten": "V2"}).json()["id"]
r = sa.get(f"/api/cong-viec/{cv2}/tep/{tid}"); kiem(r.status_code == 404, "tid của việc này qua việc khác -> 404", r.status_code)
# thư mục dữ liệu: có tệp ngoài dự kiến
import pathlib
tep_ra = [str(p.relative_to(TMP)) for p in pathlib.Path(TMP).rglob("*") if p.is_file() and not p.name.endswith((".db", ".db-wal", ".db-shm"))]
print("   tệp ghi ra đĩa:", len(tep_ra), tep_ra[:3])
kiem(all(".." not in p for p in tep_ra), "không tệp nào ghi ra ngoài thư mục dữ liệu")

print("== B. Nhập Excel khách — tệp hỏng / độc")
ADM = qt
def nhap(b, ten="a.xlsx", chay_thu="true"):
    return ADM.post("/api/khach/nhap", files={"tep": (ten, b)}, data={"chay_thu": chay_thu})
r = nhap(b"khong phai excel"); print("   rác ->", r.status_code, r.text[:100])
r = nhap(b"PK\x03\x04" + b"x" * 100); print("   zip hỏng ->", r.status_code, r.text[:100])
# zip bomb nhỏ: sheet1.xml 200MB giải nén
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    z.writestr("xl/workbook.xml", '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
    z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    z.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "<row><c t=\"inlineStr\"><is><t>x</t></is></c></row>" * 3_000_000 + "</sheetData></worksheet>")
bomb = buf.getvalue(); print("   zip bomb: nén", len(bomb) // 1024, "KB, giải nén ~", 3_000_000 * 47 // 2**20, "MB")
t0 = time.time(); r = nhap(bomb, "bomb.xlsx"); print("   -> ", r.status_code, r.text[:100], f"{time.time()-t0:.1f}s")
kiem(r.status_code in (400, 413) and time.time() - t0 < 20, "tệp Excel nén cao (giải nén rất lớn) bị chặn nhanh", f"{r.status_code} mất {time.time()-t0:.1f}s")
# XXE
xx = io.BytesIO()
with zipfile.ZipFile(xx, "w") as z:
    for n in zipfile.ZipFile(io.BytesIO(bomb)).namelist():
        if n != "xl/worksheets/sheet1.xml": z.writestr(n, zipfile.ZipFile(io.BytesIO(bomb)).read(n))
    z.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///C:/Windows/win.ini">]><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c t="inlineStr"><is><t>&e;</t></is></c></row></sheetData></worksheet>')
r = nhap(xx.getvalue(), "xxe.xlsx"); print("   XXE ->", r.status_code, r.text[:160])
kiem("[fonts]" not in r.text.lower() and "for 16-bit" not in r.text.lower(), "XXE không đọc được tệp máy chủ")
# xlsx hợp lệ nhưng cực nhiều dòng
wb = openpyxl.Workbook(); ws = wb.active
ws.append(["Tên khách hàng (*)", "Số điện thoại (*)"])
for i in range(20000): ws.append([f"K{i}", f"09{i:08d}"])
b = io.BytesIO(); wb.save(b); print("   20.000 dòng: kích thước", len(b.getvalue()) // 1024, "KB")
t0 = time.time(); r = nhap(b.getvalue()); print("   ->", r.status_code, r.text[:140], f"{time.time()-t0:.1f}s")
# chạy thật có chay_thu=false đòi quyền
r = C["nv1"].post("/api/khach/nhap", files={"tep": ("a.xlsx", b.getvalue())}, data={"chay_thu": "false"}); kiem(r.status_code == 403, "nhân viên không nhập thật", r.status_code)

print("== C. Cổng nối /api/noi (không đăng nhập)")
anon = TestClient(app, raise_server_exceptions=False)  # KHÔNG X-CRM, KHÔNG cookie
for loai in ("omicall", "chatwoot", "x", "../etc", "OMICALL"):
    for ma in ("abc", "0", "a" * 5000, "%00", ""):
        r = anon.post(f"/api/noi/{loai}/{ma}", json={"a": 1})
        if r.status_code not in (404, 405): kiem(False, f"/api/noi/{loai}/{ma[:10]} -> {r.status_code}", r.text[:80])
# đoán mã: tốc độ không hạn chế?
t0 = time.time(); n = 0
for i in range(300):
    r = anon.post(f"/api/noi/omicall/guess{i}", json={}); n += r.status_code == 404
print(f"   300 lần đoán mã sai: {n} trả 404 trong {time.time()-t0:.1f}s (không có giới hạn tốc độ / khoá)")
# bật cổng, lấy mã
r = qt.post("/api/cong-noi/omicall/ma-moi"); print("   tạo mã ->", r.status_code, list(r.json().keys()) if r.status_code == 200 else r.text[:100])
ma = r.json().get("ma") or r.json().get("ma_bi_mat")
r2 = qt.put("/api/cong-noi/omicall", json={"bat": True}); print("   bật ->", r2.status_code, r2.text[:100])
if ma:
    ok = anon.post(f"/api/noi/omicall/{ma}", json={"event": "call_end", "from": "0911555001"}); print("   mã đúng ->", ok.status_code, ok.text[:100])
    for body, nhan in ((b"x" * (300 * 1024), "300KB"), (b"{" * 10, "JSON hỏng"), (b'{"a":' * 5000, "lồng sâu"), (b"\xff\xfe\x00", "byte lạ")):
        r = anon.post(f"/api/noi/omicall/{ma}", content=body, headers={"content-type": "application/json"}); print(f"   {nhan:10} -> {r.status_code} {r.text[:60]}")
    # body lớn trước khi bị từ chối
    big = b"A" * (60 * 1024 * 1024)
    t0 = time.time(); r = anon.post(f"/api/noi/omicall/{ma}", content=big); print(f"   60MB ->", r.status_code, f"{time.time()-t0:.1f}s")
    kiem(r.status_code == 413 and time.time() - t0 < 3, "gửi 60MB tới cổng nối bị từ chối sớm (không đọc hết vào bộ nhớ)", f"{r.status_code} sau {time.time()-t0:.1f}s")
    # trùng lặp
    for i in range(3): anon.post(f"/api/noi/omicall/{ma}", json={"call_id": "same1", "event": "call_end", "from": "0911555001", "duration": 5, "direction": "inbound", "status": "answered"})
    from app import db as _db
    from app.models import TraoDoi
    from sqlalchemy import select as sel, func
    with _db.phien() as s: print("   trao đổi sau khi gửi lặp 3 lần cùng call_id:", s.scalar(sel(func.count()).select_from(TraoDoi).where(TraoDoi.loai == "cuoc_goi")))
    # tên người gọi chứa script
    anon.post(f"/api/noi/omicall/{ma}", json={"call_id": "x2", "event": "call_end", "from": "0911555001", "note": "<script>alert(1)</script>", "recording": "javascript:alert(1)"})
tong_ket()
