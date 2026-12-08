"""Đưa CRM lên máy chủ — 1 lệnh trên laptop (09/12/2026, Duy: "ok đưa lên máy chủ"). Theo mẫu may_chu_bao_cao_san.
KHÔNG qua GitHub. KHÔNG gửi khoá / mật khẩu nào (CSDL máy chủ đăng nhập bằng socket, không mật khẩu). Lệnh này tự:
  1. gói code ĐÃ COMMIT (git archive HEAD: app/ static/ may_chu/ VERSION requirements.txt) + cai.sh -> `ssh maychu` vào ~/crm_goi
     (còn sửa chưa commit ở các thư mục đó -> dừng, để máy chủ luôn chạy đúng bản đã test + commit)
  2. `ssh -t maychu sudo bash ~/crm_goi/cai.sh` (máy chủ hỏi mật khẩu sudo; lần đầu hỏi thêm tên + mật khẩu Quản trị CRM)
  3. xoá ~/crm_goi
Sửa code + commit xong chạy lại đúng lệnh này là máy chủ có bản mới (dữ liệu giữ nguyên).
Chạy:  python D:\\CRM\\may_chu\\dua_len_may_chu.py   (hoặc bấm D:\\CRM\\CAI_CRM_MAY_CHU.bat)
"""
import io
import subprocess
import sys
import tarfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
THU_MUC = "crm_goi"
GUI = ["app", "static", "may_chu", "VERSION", "requirements.txt"]


def goi() -> bytes:
    """tar: code/<tệp> lấy từ commit HEAD + cai.sh ở gốc. Tệp .sh đổi xuống dòng về kiểu Linux."""
    ra = subprocess.run(["git", "-C", str(GOC), "archive", "--format=tar", "HEAD", *GUI], capture_output=True, check=True).stdout
    b = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(ra)) as vao, tarfile.open(fileobj=b, mode="w") as tar:
        for ti in vao.getmembers():
            if not ti.isfile():
                continue
            du = vao.extractfile(ti).read()
            if ti.name.endswith(".sh"):
                du = du.replace(b"\r\n", b"\n")
            for ten in (f"code/{ti.name}",) + (("cai.sh",) if ti.name == "may_chu/cai.sh" else ()):
                moi = tarfile.TarInfo(ten)
                moi.size, moi.mode = len(du), 0o640
                tar.addfile(moi, io.BytesIO(du))
    return b.getvalue()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sua = subprocess.run(["git", "-C", str(GOC), "status", "--porcelain", "--", *GUI], capture_output=True, text=True).stdout.strip()
    if sua:
        sys.exit("Còn sửa CHƯA commit — commit (sau khi chạy test) rồi bấm lại:\n" + sua)
    ban = subprocess.run(["git", "-C", str(GOC), "show", "HEAD:VERSION"], capture_output=True, text=True).stdout.strip()
    du = goi()
    print(f"1/3 Gửi CRM bản {ban} ({len(du) // 1024} KB, không có khoá / dữ liệu khách) lên máy chủ...", flush=True)
    r = subprocess.run(["ssh", "maychu", f"umask 077; rm -rf ~/{THU_MUC} && mkdir ~/{THU_MUC} && tar -xf - -C ~/{THU_MUC}"], input=du)
    if r.returncode:
        sys.exit("Không gửi được (ssh maychu lỗi) — chạy  ssh maychu  1 lần (đăng nhập Cloudflare trên trình duyệt) rồi bấm lại.")
    print("2/3 Cài trên máy chủ (máy chủ hỏi mật khẩu sudo — gõ không hiện chữ, Enter)...", flush=True)
    r = subprocess.run(["ssh", "-t", "maychu", f"sudo bash ~/{THU_MUC}/cai.sh; kq=$?; rm -rf ~/{THU_MUC}; exit $kq"])
    print("3/3 Đã xoá thư mục tạm trên máy chủ.")
    if r.returncode:
        sys.exit("Cài LỖI — xem dòng [DỪNG] ở trên.")
