"""KT: lộ giá mua / lợi nhuận / SĐT, danh sách + tìm kiếm + xuất Excel."""
import io, json
from khung import *
chuan_bi()
C = {t: vao(t) for t in ("qt", "sa", "tn", "nv1", "nv2", "nv3", "kt", "kho", "cx", "mk", "tahq", "bgd")}
sa = C["sa"]
ch = sa.get("/api/cau-hinh").json()
k = sa.post("/api/khach", json={"ten": "Khách bí mật SA", "sdt": "0911223344", "email": "bi.mat@example.com"}).json()["id"]
sp = sa.post("/api/san-pham", json={"ma": "SPA", "ten": "Sản phẩm A", "gia_le": 100000, "gia_mua": 61234}).json()
print("sp keys:", [x for x in sp if "mua" in x or "loi" in x])
dh = sa.post("/api/don-hang", json={"khach_id": k, "nguon_don_id": ch["nguon_don"][0]["id"], "hinh_thuc_tt_id": ch["hinh_thuc_tt"][0]["id"],
        "dong": [{"san_pham_id": sp["id"], "ten": "A", "so_luong": 2, "don_gia": 100000}]})
print("đơn:", dh.status_code, dh.text[:150])
dh = dh.json()
cd = sa.post("/api/chien-dich", json={"ten": "CD mật"}).json()
co = sa.post("/api/co-hoi", json={"chien_dich_id": cd["id"], "khach_id": k}).json()

def tim(obj, kw, path=""):
    out = []
    if isinstance(obj, dict):
        for a, b in obj.items():
            if any(x in a.lower() for x in kw): out.append((path + "/" + a, b))
            out += tim(b, kw, path + "/" + a)
    elif isinstance(obj, list):
        for i, b in enumerate(obj[:5]): out += tim(b, kw, path + f"[{i}]")
    return out

print("== Giá mua / lợi nhuận trong phản hồi cho người KHÔNG có quyền Lợi nhuận ĐH")
for who in ("nv2", "cx", "kho", "tn"):
    c = C[who]
    for url in (f"/api/san-pham/{sp['id']}", "/api/san-pham", f"/api/don-hang/{dh['id']}", "/api/don-hang"):
        r = c.get(url)
        if r.status_code == 200:
            rs = tim(r.json(), ("gia_mua", "loi_nhuan", "gia_von", "gia_nhap"))
            rs = [(p, v) for p, v in rs if v not in (None, 0, "", False)]
            kiem(not rs, f"{who} GET {url}: không lộ giá mua / lợi nhuận", str(rs[:3]))
r = C["nv2"].get("/api/bao-cao/san-pham"); 
if r.status_code == 200: kiem(not [1 for p, v in tim(r.json(), ("gia_mua", "loi_nhuan", "gia_von")) if v], "báo cáo sản phẩm (nv2) không có lợi nhuận")
r = C["sa"].get(f"/api/don-hang/{dh['id']}")
print("   (Sales Admin KHÔNG có loi_nhuan_don) lộ:", [(p, v) for p, v in tim(r.json(), ("gia_mua", "loi_nhuan")) if v][:4])
r = C["sa"].get("/api/san-pham/xuat"); print("   xuất sản phẩm sa", r.status_code)
if r.status_code == 200:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(r.content)); ws = wb.active
    print("   cột xuất SP (sa):", [c.value for c in ws[1]])
    kiem(not any("mua" in str(c.value).lower() or "lợi" in str(c.value).lower() for c in ws[1]), "Excel sản phẩm của người không có quyền Lợi nhuận không có cột giá mua / lợi nhuận")

print("== SĐT / email trong cơ hội cho người không phụ trách")
for who in ("nv2", "cx", "kt"):
    r = C[who].get(f"/api/co-hoi/{co['id']}")
    print("  ", who, r.status_code, json.dumps(r.json(), ensure_ascii=False)[:0])
    if r.status_code == 200:
        j = json.dumps(r.json(), ensure_ascii=False)
        print("     chứa SĐT thật:", "0911223344" in j or "911223344" in j, "| email:", "bi.mat@example.com" in j)
        kiem("0911223344" not in j and "bi.mat@example.com" not in j, f"{who} xem cơ hội của người khác không thấy SĐT/email", "")
    r = C[who].get("/api/co-hoi")
    if r.status_code == 200:
        j = json.dumps(r.json(), ensure_ascii=False); print("     danh sách chứa SĐT:", "0911223344" in j)

print("== Danh sách khách: tìm kiếm không lộ khách người khác")
for who in ("nv2", "nv3", "mk", "kho"):
    r = C[who].get("/api/khach?q=0911223344")
    if r.status_code == 200:
        kiem(r.json().get("tong", 0) == 0 if isinstance(r.json(), dict) else True, f"{who} tìm theo SĐT khách của SA -> 0 kết quả", r.text[:100])
    # kiem-sdt & kiem-trung: tiết lộ tên / người phụ trách?
    r = C[who].get("/api/khach/kiem-sdt?sdt=0911223344")
    print(f"   {who} kiem-sdt ->", r.status_code, r.text[:150])
    r = C[who].get("/api/khach/kiem-trung?email=bi.mat@example.com")
    print(f"   {who} kiem-trung email ->", r.status_code, r.text[:150])
print("== Xuất Excel khách: ids của người khác / cột tuỳ ý")
r = C["sa"].get(f"/api/khach/xuat?ids={k}"); print("   sa xuất", r.status_code)
for who in ("tn", "bgd"):
    r = C[who].get(f"/api/khach/xuat?ids={k}"); print("  ", who, r.status_code, len(r.content))
    if r.status_code == 200:
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        print("     số dòng:", ws.max_row)
r = C["sa"].get("/api/khach/xuat?cot=mat_khau,ten_dang_nhap,ip_cuoi,phu_trach"); print("   cột lạ:", r.status_code, len(r.content))
r = C["kt"].get("/api/khach/xuat"); print("   kt (không có Download khách):", r.status_code)
tong_ket()
