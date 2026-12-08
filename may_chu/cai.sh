#!/usr/bin/env bash
# Cài / cập nhật CRM trên máy chủ — 09/12/2026 (Duy: "ok đưa lên máy chủ", "đợi bên ventek đưa dữ liệu khách trước").
# Theo mẫu may_chu_bao_cao_san. Không chạy tay: trên laptop bấm D:\CRM\CAI_CRM_MAY_CHU.bat
#   -> gửi code (đã commit) qua `ssh maychu` vào ~/crm_goi, chạy script này bằng sudo, xong xoá thư mục tạm.
# - User hệ thống riêng `crm`; code + .venv + .env + du_lieu (tệp đính kèm) + sao_luu ở /srv/kho/apps/crm (0750).
# - CSDL PostgreSQL (gói Ubuntu), vai trò + CSDL tên `crm`, đăng nhập qua socket bằng user hệ thống (peer) -> KHÔNG có mật khẩu CSDL.
# - Web CHỈ nghe 127.0.0.1:8095; ra ngoài qua Cloudflare Tunnel (crm.tahico.vn) + Cloudflare Access — cấu hình trên trang Cloudflare.
# - Sao lưu 02:30 mỗi đêm: pg_dump + tệp đính kèm; giữ 7 ngày / 4 tuần / 6 tháng; kiểm đọc lại được bản dump; lỗi -> báo Telegram.
# - Lần đầu: CSDL TRỐNG (không nhập khách), hỏi tên + mật khẩu tài khoản Quản trị đầu tiên.
# Chạy lại được nhiều lần: cập nhật code, giữ nguyên CSDL / .env / tệp đính kèm / bản sao lưu.
set -Eeuo pipefail
xanh() { printf '\033[1;32m%s\033[0m\n' "$*"; }
vang() { printf '\033[1;33m%s\033[0m\n' "$*"; }
chet() { printf '\033[1;31m[DỪNG] %s\033[0m\n' "$*" >&2; exit 1; }
trap 'chet "Lỗi ở dòng $LINENO của cai.sh (xem dòng ngay phía trên)"' ERR

[[ $EUID -eq 0 ]] || chet "Phải chạy bằng sudo:  sudo bash $0"
NGUON="$(cd "$(dirname "$0")" && pwd)"
DICH=/srv/kho/apps/crm
U=crm
CONG=8095
[[ -d /srv/kho/apps ]] || chet "Chưa có /srv/kho/apps"
[[ -f $NGUON/code/app/main.py ]] || chet "Thiếu code (trên laptop bấm CAI_CRM_MAY_CHU.bat)"

xanh "1/7 Gói hệ thống (PostgreSQL, python3-venv)"
can=()
command -v psql >/dev/null || can+=(postgresql)
python3 -c 'import venv, ensurepip' 2>/dev/null || can+=(python3-venv)
command -v setfacl >/dev/null || can+=(acl)
if ((${#can[@]})); then
  DEBIAN_FRONTEND=noninteractive apt-get update -q >/dev/null
  DEBIAN_FRONTEND=noninteractive apt-get install -y -q "${can[@]}" >/dev/null
  echo "  đã cài: ${can[*]}"
fi
systemctl enable --now postgresql >/dev/null 2>&1
# Cổng 8095 phải trống (hoặc đang là CRM của chính mình)
if ss -ltnH "sport = :$CONG" | grep -q . && ! systemctl is-active -q crm-web.service; then
  chet "Cổng $CONG đang bị chương trình khác dùng — báo Claude đổi cổng"
fi

xanh "2/7 Người dùng + thư mục"
id "$U" >/dev/null 2>&1 || useradd --system --home-dir "$DICH" --shell /usr/sbin/nologin "$U"
for d in "" du_lieu sao_luu sao_luu/ngay sao_luu/tuan sao_luu/thang; do
  install -d -m 0750 -o "$U" -g "$U" "$DICH/$d"
done
setfacl -m "u:$U:--x" /srv/kho/apps   # chỉ cho ĐI QUA thư mục chung

xanh "3/7 CSDL PostgreSQL"
sudo -u postgres psql -qAtc "SELECT 1 FROM pg_roles WHERE rolname='$U'" | grep -q 1 \
  || sudo -u postgres psql -qc "CREATE ROLE $U LOGIN"
sudo -u postgres psql -qAtc "SELECT 1 FROM pg_database WHERE datname='$U'" | grep -q 1 \
  || sudo -u postgres psql -qc "CREATE DATABASE $U OWNER $U ENCODING 'UTF8' TEMPLATE template0"
echo "  CSDL '$U' sẵn sàng (đăng nhập qua socket, không mật khẩu)"

xanh "4/7 Code (thay bản cũ, giữ CSDL / du_lieu / sao_luu / .env)"
rm -rf "$DICH/app" "$DICH/static" "$DICH/may_chu"
( cd "$NGUON/code" && find . -type f -print0 ) | while IFS= read -r -d '' f; do
  install -D -m 0640 -o "$U" -g "$U" "$NGUON/code/$f" "$DICH/$f"
done
find "$DICH/app" "$DICH/static" "$DICH/may_chu" -type d -exec chown "$U:$U" {} + -exec chmod 0750 {} +
chmod 0750 "$DICH/may_chu/sao_luu.sh"
[[ -f $DICH/.env ]] || install -m 0600 -o "$U" -g "$U" /dev/null "$DICH/.env"
dat() {  # dat KHOA GIA_TRI — ghi / thay 1 dòng trong .env (không in giá trị)
  if grep -q "^$1=" "$DICH/.env"; then sed -i "s|^$1=.*|$1=$2|" "$DICH/.env"; else printf '%s=%s\n' "$1" "$2" >> "$DICH/.env"; fi
}
dat CRM_DB "postgresql+psycopg://$U@/$U?host=/var/run/postgresql"
dat CRM_DATA "$DICH/du_lieu"
dat CRM_HTTPS 1
dat TZ Asia/Ho_Chi_Minh
chown "$U:$U" "$DICH/.env"; chmod 600 "$DICH/.env"
echo "  bản: $(cat "$DICH/VERSION")"

xanh "5/7 Thư viện Python"
sudo -u "$U" bash -c "cd '$DICH' && { [[ -x .venv/bin/python ]] || python3 -m venv .venv; } \
  && .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt"

chay_py() {  # chạy python của CRM bằng user crm, nạp .env
  sudo -u "$U" bash -c "cd '$DICH' && set -a && . ./.env && set +a && .venv/bin/python $*"
}
chay_py -c "'from app import db; db.tao_bang()'"
so_nguoi=$(sudo -u "$U" psql -d "$U" -qAtc "SELECT count(*) FROM nguoi_dung")
if [[ $so_nguoi == 0 ]]; then
  xanh "  Lần đầu: tạo công ty VENTEK + TAHICO và tài khoản Quản trị (CSDL trống, KHÔNG nhập khách)"
  while :; do
    read -rp "  Tên đăng nhập Quản trị (chữ thường, không dấu, vd duy): " TEN
    [[ $TEN =~ ^[a-z0-9._-]{3,40}$ ]] && break
    vang "  Chỉ dùng chữ thường không dấu / số / . _ - (3–40 ký tự)"
  done
  read -rp "  Họ tên: " HOTEN
  [[ -n $HOTEN ]] || HOTEN=$TEN
  HOTEN=${HOTEN//\'/}
  until chay_py "-m app.mac_dinh --cong-ty ventek VENTEK --cong-ty tahico TAHICO --quan-tri '$TEN' '$HOTEN'"; do
    vang "  Chưa tạo được (mật khẩu yếu?) — nhập lại"
  done
else
  echo "  đã có $so_nguoi tài khoản — giữ nguyên dữ liệu"
fi

xanh "6/7 Dịch vụ web (127.0.0.1:$CONG) + sao lưu 02:30"
cat > /etc/systemd/system/crm-web.service <<EOF2
[Unit]
Description=CRM VENTEK / TAHICO (chỉ 127.0.0.1:$CONG, ra ngoài qua Cloudflare Tunnel + Access)
After=network.target postgresql.service
Requires=postgresql.service
OnFailure=crm-loi.service

[Service]
User=$U
Group=$U
WorkingDirectory=$DICH
EnvironmentFile=$DICH/.env
Environment=PYTHONUTF8=1
ExecStart=$DICH/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port $CONG --proxy-headers --forwarded-allow-ips 127.0.0.1 --no-server-header
Restart=always
RestartSec=5
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictSUIDSGID=true
LockPersonality=true
ReadOnlyPaths=$DICH
ReadWritePaths=$DICH/du_lieu
InaccessiblePaths=$DICH/sao_luu
UMask=0027

[Install]
WantedBy=multi-user.target
EOF2
cat > /etc/systemd/system/crm-sao-luu.service <<EOF2
[Unit]
Description=Sao lưu CRM (CSDL + tệp đính kèm), giữ 7 ngày / 4 tuần / 6 tháng
After=postgresql.service
Requires=postgresql.service
OnFailure=crm-loi.service

[Service]
Type=oneshot
User=$U
Group=$U
WorkingDirectory=$DICH
Environment=TZ=Asia/Ho_Chi_Minh
ExecStart=$DICH/may_chu/sao_luu.sh
Nice=10
IOSchedulingClass=idle
EOF2
cat > /etc/systemd/system/crm-sao-luu.timer <<'EOF2'
[Unit]
Description=Sao lưu CRM lúc 02:30 mỗi đêm (máy tắt thì bật lên chạy bù)

[Timer]
OnCalendar=*-*-* 02:30:00 Asia/Ho_Chi_Minh
Persistent=true

[Install]
WantedBy=timers.target
EOF2
cat > /etc/systemd/system/crm-loi.service <<'EOF2'
[Unit]
Description=Báo khi CRM / sao lưu CRM lỗi

[Service]
Type=oneshot
ExecStart=/bin/sh -c '[ -x /usr/local/bin/hethong-canh-bao ] && /usr/local/bin/hethong-canh-bao "CRM LỖI (web hoặc sao lưu) — xem: journalctl -u crm-web -u crm-sao-luu -n 50" || true'
EOF2
systemctl daemon-reload
systemctl enable crm-web.service >/dev/null 2>&1
systemctl restart crm-web.service
systemctl enable --now crm-sao-luu.timer >/dev/null 2>&1

xanh "7/7 Kiểm tra"
ok=0
for i in $(seq 1 20); do
  if curl -fsS -o /dev/null "http://127.0.0.1:$CONG/api/suc-khoe" 2>/dev/null; then ok=1; break; fi
  sleep 1
done
((ok)) || chet "CRM CHƯA chạy — xem: journalctl -u crm-web -n 30"
echo "  web chạy ở 127.0.0.1:$CONG"
systemctl start crm-sao-luu.service || chet "Sao lưu thử LỖI — xem: journalctl -u crm-sao-luu -n 30"
echo "  sao lưu thử: $(ls -1 "$DICH/sao_luu/ngay" | tail -1)"
xanh "XONG. Bản $(cat "$DICH/VERSION"). Sao lưu tới: $(systemctl list-timers crm-sao-luu.timer --no-legend | awk '{print $1, $2, $3}')"
