#!/usr/bin/env bash
# In giờ laptop và bảng neighbor OSPF của R1 mỗi giây. Dừng bằng Ctrl+C.
# Dùng: bash tools/theo_doi_ospf.sh | tee d1-neighbor.log
while true; do
  echo "== $(date +%T)"
  docker compose exec -T r1 vtysh -c "show ip ospf neighbor" </dev/null | grep -E "^[0-9]" || echo "(không có neighbor)"
  sleep 1
done
