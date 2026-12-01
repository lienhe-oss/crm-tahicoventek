@echo off
rem Chay thu CRM tren laptop: http://127.0.0.1:8100  (du lieu thu o thu muc du_lieu\crm.db)
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\uvicorn.exe .venv\Scripts\python -m pip install -r requirements.txt
if exist du_lieu\crm.db goto chay
echo Lan dau: tao cong ty VENTEK + TAHICO va tai khoan Quan tri.
set /p TEN=Ten dang nhap Quan tri (chu thuong, khong dau):
set /p HOTEN=Ho ten:
.venv\Scripts\python -m app.mac_dinh --cong-ty ventek VENTEK --cong-ty tahico TAHICO --quan-tri %TEN% "%HOTEN%"
:chay
start "" http://127.0.0.1:8100
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8100
