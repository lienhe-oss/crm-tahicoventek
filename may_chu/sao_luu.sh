#!/usr/bin/env bash
# Sao lưu CRM mỗi đêm 02:30 (crm-sao-luu.timer) — 09/12/2026.
# - CSDL: pg_dump định dạng nén (-Fc) qua socket (user crm, không mật khẩu); tệp đính kèm (du_lieu/): tar.gz.
# - Giữ: 7 bản ngày, 4 bản tuần (Chủ nhật), 6 bản tháng (ngày 1). Thư mục /srv/kho/apps còn được chụp btrfs hằng ngày.
# - Kiểm: đọc lại được mục lục bản dump (pg_restore -l) + tar đọc được; lỗi -> thoát mã lỗi -> crm-loi.service báo Telegram.
# Khôi phục (Quản trị máy chủ làm tay):  sudo -u crm pg_restore -d crm --clean --if-exists <tệp .dump>
set -Eeuo pipefail
GOC=/srv/kho/apps/crm
SL=$GOC/sao_luu
d=$(date +%F)
tam=$(mktemp -d "$SL/.tam.XXXXXX")
trap 'rm -rf "$tam"' EXIT

pg_dump -Fc -d crm -f "$tam/crm-$d.dump"
pg_restore -l "$tam/crm-$d.dump" >/dev/null
so_bang=$(pg_restore -l "$tam/crm-$d.dump" | grep -c ' TABLE DATA ' || true)
(( so_bang >= 10 )) || { echo "Bản dump chỉ có $so_bang bảng — bất thường" >&2; exit 1; }
tar -C "$GOC" -czf "$tam/tep-$d.tar.gz" du_lieu
tar -tzf "$tam/tep-$d.tar.gz" >/dev/null

mv -f "$tam/crm-$d.dump" "$tam/tep-$d.tar.gz" "$SL/ngay/"
if [[ $(date +%u) == 7 ]]; then cp -f "$SL/ngay/crm-$d.dump" "$SL/ngay/tep-$d.tar.gz" "$SL/tuan/"; fi
if [[ $(date +%d) == 01 ]]; then cp -f "$SL/ngay/crm-$d.dump" "$SL/ngay/tep-$d.tar.gz" "$SL/thang/"; fi

giu() {  # giu THU_MUC SO_BAN — xoá bản cũ, giữ SO_BAN bản mới nhất (mỗi loại tệp)
  for loai in crm tep; do
    { ls -1 "$1"/"$loai"-* 2>/dev/null || true; } | sort | head -n -"$2" | while read -r f; do rm -f "$f"; done
  done
}
giu "$SL/ngay" 7
giu "$SL/tuan" 4
giu "$SL/thang" 6
echo "Sao lưu xong: crm-$d.dump ($(du -h "$SL/ngay/crm-$d.dump" | cut -f1)), $so_bang bảng; tệp đính kèm $(du -h "$SL/ngay/tep-$d.tar.gz" | cut -f1)"
