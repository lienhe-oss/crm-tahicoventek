"""Chạy mọi test_*.py (mỗi file 1 tiến trình riêng). Chạy: .venv\\Scripts\\python tests\\test_chay_tat_ca.py"""
import os
import subprocess
import sys
from pathlib import Path

# 02/12/2026: cửa sổ lệnh không phải UTF-8 (chạy qua ống / Git Bash) làm lỗi khi in chữ Việt -> ép UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

THU_MUC = Path(__file__).resolve().parent
hong = []
for f in sorted(THU_MUC.glob("test_*.py")):
    if f.name == Path(__file__).name:
        continue
    r = subprocess.run([sys.executable, "-W", "ignore", str(f)], env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                       capture_output=True, text=True, encoding="utf-8")
    print(("QUA  " if r.returncode == 0 else "HỎNG ") + f.name)
    if r.returncode:
        hong.append(f.name)
        print(r.stdout[-3000:], r.stderr[-3000:])
print("XONG — tất cả qua" if not hong else f"HỎNG: {', '.join(hong)}")
sys.exit(1 if hong else 0)
