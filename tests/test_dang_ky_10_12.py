"""10/12/2026 — Tự đăng ký ở trang đăng nhập (chọn VENTEK / TAHICO), chờ Quản trị duyệt. Xem app/dang_ky.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kiem_thu"))
from khung import *  # noqa: E402
from sqlalchemy import func  # noqa: E402

from app import bao_mat, config  # noqa: E402
from app.models import NguoiDung, YeuCauDangKy  # noqa: E402

chuan_bi()
qt, tq, nv1 = vao("qt"), vao("tahq"), vao("nv1")
khach = lambda: TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"})  # noqa: E731
ch = qt.get("/api/cau-hinh").json()
nhom, bp = next(x["id"] for x in ch["nhom_quyen"] if x["ten"] == "Chỉ xem"), ch["bo_phan"][0]["id"]
nhom_admin = next(x["id"] for x in ch["nhom_quyen"] if x["khoa"])


def dem_nguoi():
    with db.phien() as s:
        return s.scalar(select(func.count()).select_from(NguoiDung))


def mau(**kw):
    return {"cong_ty_id": ct["ventek"], "ten_dang_nhap": "moi.a", "ho_dem": "Nguyễn Văn", "ten": "A", "gioi_tinh": "nam", "email": "a@x.vn", "di_dong": "0911222333",
            "mat_khau": "matkhau123", "nhap_lai_mat_khau": "matkhau123", **kw}


print("== Chọn công ty (không cần đăng nhập)")
r = khach().get("/api/dang-ky/cong-ty")
kiem(r.status_code == 200 and r.json()["bat"] and {c["ma"] for c in r.json()["cong_ty"]} == {"ventek", "tahico"}, "trang đăng ký thấy 2 công ty để chọn", r.text[:100])
ct = {c["ma"]: c["id"] for c in r.json()["cong_ty"]}

print("== Gửi đăng ký")
bao_mat._dk.clear()
n0 = dem_nguoi()
c = khach()
r = c.post("/api/dang-ky", json=mau())
kiem(r.status_code == 200 and r.json()["ok"], "gửi đăng ký vào VENTEK -> 200", r.text[:100])
kiem(dem_nguoi() == n0, "chưa tạo tài khoản nào")
kiem(khach().post("/api/dang-nhap", json={"ten_dang_nhap": "moi.a", "mat_khau": "matkhau123"}).status_code == 401, "chưa đăng nhập được khi chưa duyệt")
with db.phien() as s:
    y = s.scalar(select(YeuCauDangKy).where(YeuCauDangKy.ten_dang_nhap == "moi.a"))
    kiem(y is not None and y.trang_thai == "cho" and y.mat_khau.startswith("scrypt$") and "matkhau123" not in y.mat_khau, "yêu cầu chờ duyệt, mật khẩu lưu dạng băm")
r1 = khach().post("/api/dang-ky", json=mau(ten_dang_nhap="nv1"))  # đã có tài khoản
r2 = khach().post("/api/dang-ky", json=mau(ten_dang_nhap="ten.chua.co"))
kiem(r1.status_code == r2.status_code == 200 and r1.json() == r2.json(), "tên đã có / chưa có trả lời GIỐNG HỆT (không dò được tên)", f"{r1.text[:80]} | {r2.text[:80]}")
with db.phien() as s:
    kiem(s.scalar(select(func.count()).select_from(YeuCauDangKy).where(YeuCauDangKy.ten_dang_nhap == "nv1")) == 0, "tên đã có tài khoản thì không lưu yêu cầu")
khach().post("/api/dang-ky", json=mau(ho_dem="Sửa", ten="Lại"))
with db.phien() as s:
    kt = s.scalars(select(YeuCauDangKy).where(YeuCauDangKy.ten_dang_nhap == "moi.a")).all()
    kiem(len(kt) == 1 and kt[0].ho_dem == "Sửa", "gửi lại cùng tên từ đúng máy cũ: chỉ còn 1 yêu cầu (bản mới)")
# 10/12/2026 vòng kiểm thử 2: người ở địa chỉ KHÁC không ghi đè được yêu cầu đang chờ (chống chiếm tên + đặt mật khẩu của kẻ lạ)
la = TestClient(app, raise_server_exceptions=False, headers={"X-CRM": "1"}, client=("203.0.113.9", 5000))
bao_mat._dk.clear()
r = la.post("/api/dang-ky", json=mau(ho_dem="KẺ LẠ", ten="Chiếm", mat_khau="matkhaulalung", nhap_lai_mat_khau="matkhaulalung"))
with db.phien() as s:
    y = s.scalar(select(YeuCauDangKy).where(YeuCauDangKy.ten_dang_nhap == "moi.a"))
    kiem(r.status_code == 200 and y.ho_dem == "Sửa" and bao_mat.kiem_mat_khau("matkhau123", y.mat_khau), "người ở địa chỉ khác gửi cùng tên đang chờ -> không ghi đè, mật khẩu cũ giữ nguyên (trả lời vẫn như bình thường)")
for ten, body in (("mật khẩu ngắn", mau(mat_khau="123", nhap_lai_mat_khau="123")), ("mật khẩu là số", mau(mat_khau=12345678)), ("nhập lại không khớp", mau(nhap_lai_mat_khau="khac")),
                  ("tên đăng nhập có dấu", mau(ten_dang_nhap="Nguyễn A")), ("không chọn công ty", mau(cong_ty_id=None)), ("công ty không có", mau(cong_ty_id=999)),
                  ("công ty là chữ", mau(cong_ty_id="1")), ("thiếu họ tên", mau(ho_dem="", ten="")), ("giới tính lạ", mau(gioi_tinh="xyz"))):
    bao_mat._dk.clear()
    r = khach().post("/api/dang-ky", json=body)
    kiem(r.status_code == 400, f"không nhận: {ten}", f"{r.status_code} {r.text[:80]}")
bao_mat._dk.clear()
kq = [khach().post("/api/dang-ky", json=mau(ten_dang_nhap=f"spam{i}")).status_code for i in range(7)]
kiem(kq[:5] == [200] * 5 and kq[5:] == [429, 429], "quá 5 lần / giờ từ 1 địa chỉ -> 429", f"{kq}")
bao_mat._dk.clear()

print("== Quản trị công ty duyệt")
ds = qt.get("/api/dang-ky").json()
kiem(any(x["ten_dang_nhap"] == "moi.a" for x in ds), "Admin VENTEK thấy yêu cầu", f"{ds[:1]}")
kiem(all("mat_khau" not in x for x in ds), "danh sách không lộ mật khẩu")
kiem(not any(x["ten_dang_nhap"] == "moi.a" for x in tq.get("/api/dang-ky").json()), "Admin TAHICO KHÔNG thấy yêu cầu của VENTEK")
kiem(nv1.get("/api/dang-ky").status_code == 403, "nhân viên thường không xem được (403)")
yid = next(x["id"] for x in ds if x["ten_dang_nhap"] == "moi.a")
kiem(tq.post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "NV"}).status_code in (400, 404), "Admin TAHICO không duyệt được yêu cầu của VENTEK")
kiem(nv1.post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "NV"}).status_code == 403, "nhân viên thường không duyệt được")
kiem(qt.post(f"/api/dang-ky/{yid}/duyet", json={"bo_phan_id": bp, "chuc_vu": "NV"}).status_code == 400, "duyệt phải chọn nhóm quyền")
kiem(qt.post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp}).status_code == 400, "duyệt phải chọn chức vụ")
r = qt.post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "Nhân viên"})
kiem(r.status_code == 200, "Admin VENTEK duyệt -> 200", f"{r.status_code} {r.text[:100]}")
moi = khach()
r = moi.post("/api/dang-nhap", json={"ten_dang_nhap": "moi.a", "mat_khau": "matkhau123"})
kiem(r.status_code == 200, "sau khi duyệt đăng nhập được bằng mật khẩu đã đặt", f"{r.status_code}")
t = moi.get("/api/toi").json()
kiem([x["ma"] for x in t["cong_ty"]] == ["ventek"] and t["nhom_quyen"] == "Chỉ xem", "chỉ vào VENTEK, đúng nhóm quyền Quản trị đã chọn", f"{t.get('cong_ty')} {t.get('nhom_quyen')}")
with db.phien() as s:
    kiem(s.scalar(select(YeuCauDangKy.mat_khau).where(YeuCauDangKy.id == yid)) == "", "xử lý xong thì xoá bản băm mật khẩu khỏi yêu cầu")
kiem(qt.post(f"/api/dang-ky/{yid}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "NV"}).status_code == 404, "duyệt lần 2 -> 404")
kiem(not any(x["ten_dang_nhap"] == "moi.a" for x in qt.get("/api/dang-ky").json()), "đã duyệt thì hết trong danh sách chờ")

print("== Từ chối + trùng tên")
khach().post("/api/dang-ky", json=mau(ten_dang_nhap="tu.choi"))
khach().post("/api/dang-ky", json=mau(ten_dang_nhap="trung.sau", cong_ty_id=ct["tahico"]))
ds = {x["ten_dang_nhap"]: x["id"] for x in qt.get("/api/dang-ky").json()}
kiem(qt.post(f"/api/dang-ky/{ds['tu.choi']}/tu-choi", json={"ly_do": "không quen"}).status_code == 200, "từ chối -> 200")
kiem(khach().post("/api/dang-nhap", json={"ten_dang_nhap": "tu.choi", "mat_khau": "matkhau123"}).status_code == 401, "bị từ chối thì không đăng nhập được")
kiem("trung.sau" not in ds, "yêu cầu vào TAHICO không hiện ở VENTEK")
khach().post("/api/dang-ky", json=mau(ten_dang_nhap="trung.nhau"))
yid2 = next(x["id"] for x in qt.get("/api/dang-ky").json() if x["ten_dang_nhap"] == "trung.nhau")
with db.phien() as s:
    s.add(NguoiDung(ten_dang_nhap="trung.nhau", ho_ten="Người khác", mat_khau="x"))
r = qt.post(f"/api/dang-ky/{yid2}/duyet", json={"nhom_quyen_id": nhom, "bo_phan_id": bp, "chuc_vu": "NV"})
kiem(r.status_code == 409, "lúc duyệt tên đã bị người khác dùng -> 409, không ghi đè", f"{r.status_code} {r.text[:80]}")
sa = vao("sa")
r = sa.post(f"/api/dang-ky/{yid2}/duyet", json={"nhom_quyen_id": nhom_admin, "bo_phan_id": bp, "chuc_vu": "NV"})
kiem(r.status_code in (400, 403, 404, 409), "người không phải Admin không gán được nhóm Admin khi duyệt", f"{r.status_code} {r.text[:80]}")

print("== Tắt tính năng")
config.DANG_KY_BAT = False
kiem(khach().get("/api/dang-ky/cong-ty").json() == {"bat": False, "cong_ty": []}, "tắt: không hiện công ty để chọn")
kiem(khach().post("/api/dang-ky", json=mau(ten_dang_nhap="khi.tat")).status_code == 404, "tắt: gửi đăng ký -> 404")
config.DANG_KY_BAT = True
tong_ket()
sys.exit(1 if any(not ok for ok, _ in KET_QUA) else 0)
