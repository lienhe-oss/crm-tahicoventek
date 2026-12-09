r"""Kiểm cú pháp tệp JS bằng Edge (máy không có node). Chạy: .venv\Scripts\python tools\kiem_cu_phap_js.py static\app.js"""
import sys
from playwright.sync_api import sync_playwright
src = open(sys.argv[1], encoding="utf-8").read()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page()
    loi = pg.evaluate("(s) => { try { new Function(s); return ''; } catch (e) { return String(e); } }", src)
    b.close()
print("LOI CU PHAP: " + loi if loi else "cu phap OK")
sys.exit(1 if loi else 0)
