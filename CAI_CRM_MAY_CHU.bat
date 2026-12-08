@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "D:\CRM"
rem 09/12/2026 (Duy: "ok dua len may chu"): cai / cap nhat CRM tren may chu. CSDL trong - CHUA nhap khach (doi VENTEK gui du lieu).
echo ===== CAI / CAP NHAT CRM LEN MAY CHU =====
echo Neu ssh bao loi / treo: mo cua so lenh, go  ssh maychu  dang nhap Cloudflare tren trinh duyet 1 lan, roi bam lai file nay.
echo May chu hoi MAT KHAU SUDO (go khong hien chu, Enter).
echo LAN DAU con hoi: ten dang nhap + ho ten + mat khau tai khoan Quan tri CRM (it nhat 8 ky tu, go 2 lan).
echo.
.venv\Scripts\python may_chu\dua_len_may_chu.py
if errorlevel 1 goto loi
echo.
echo XONG. Con 1 buoc tren trang Cloudflare (xem tin nhan Claude): them crm.tahico.vn -^> http://127.0.0.1:8095 + Access.
echo Bao Claude "xong".
pause
exit /b 0
:loi
echo.
echo CO LOI - chup man hinh gui Claude.
pause
exit /b 1
