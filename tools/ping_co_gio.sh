#!/usr/bin/env bash
# Ping liên tục từ h1, ghi giờ laptop trước mỗi dòng. Dừng bằng Ctrl+C.
# Dùng: bash tools/ping_co_gio.sh <IP đích> | tee d1-ping.log
docker compose exec -T h1 ping "$1" </dev/null | while IFS= read -r dong; do
  echo "$(date +%T) $dong"
done
