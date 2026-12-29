#!/usr/bin/env python3
"""Sinh compose.yaml, scripts/inventory.yaml và web/index.html từ MSSV của nhóm.

    python3 tools/tao_cau_hinh.py <MSSV1> <MSSV2>

Thêm hoặc bớt thành viên thì K đổi, nên chạy lại lệnh trên với đủ MSSV.
Lệnh ghi đè ba file; phần logic trong scripts/*.py không phải sửa.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMPOSE = """\
# Sinh bởi tools/tao_cau_hinh.py cho nhóm K = {K} (X = {X}, Y = {Y}).
name: da3-{K}

x-router: &router
  build: ./router
  image: da3-router
  cap_add: [NET_ADMIN, NET_RAW, SYS_ADMIN]
  sysctls:
    net.ipv4.ip_forward: 1
  environment: &matkhau
    NET_PASS: ${{NET_PASS:?hay chay lenh export NET_PASS truoc}}
  # Xóa default route Docker tự thêm, rồi mới chạy FRR và SSH của image.
  command: sh -c "ip route del default; exec /start.sh"

# Link và LAN: không có tùy chọn này, Docker 28+ chặn gói đi qua router.
x-dinh-tuyen: &dinhtuyen
  com.docker.network.bridge.gateway_mode_ipv4: nat-unprotected

services:
  r1:
    <<: *router
    hostname: R1-{K}
    networks:
      mgmt: {{ipv4_address: 172.20.{Y}.11}}
      l12: {{ipv4_address: 10.{X}.{Y}.1}}
      l13: {{ipv4_address: 10.{X}.{Y}.9}}
      lan1: {{ipv4_address: 10.{LX}.{LY}.1}}

  r2:
    <<: *router
    hostname: R2-{K}
    networks:
      mgmt: {{ipv4_address: 172.20.{Y}.12}}
      l12: {{ipv4_address: 10.{X}.{Y}.2}}
      l23: {{ipv4_address: 10.{X}.{Y}.17}}
      lan2: {{ipv4_address: 10.{LX}.{LY}.65}}

  r3:
    <<: *router
    hostname: R3-{K}
    networks:
      mgmt: {{ipv4_address: 172.20.{Y}.13}}
      l13: {{ipv4_address: 10.{X}.{Y}.10}}
      l23: {{ipv4_address: 10.{X}.{Y}.18}}
      lan3: {{ipv4_address: 10.{LX}.{LY}.129}}

  h1:
    image: alpine:3.20
    init: true
    cap_add: [NET_ADMIN]
    command: sh -c "ip route replace default via 10.{LX}.{LY}.1 && exec sleep infinity"
    networks:
      lan1: {{ipv4_address: 10.{LX}.{LY}.10}}

  h2:
    image: alpine:3.20
    init: true
    cap_add: [NET_ADMIN]
    command: sh -c "ip route replace default via 10.{LX}.{LY}.65 && exec sleep infinity"
    networks:
      lan2: {{ipv4_address: 10.{LX}.{LY}.74}}

  srv3:
    image: nginx:1.27-alpine
    cap_add: [NET_ADMIN]
    command: sh -c "ip route replace default via 10.{LX}.{LY}.129 && exec nginx -g 'daemon off;'"
    volumes:
      - ./web:/usr/share/nginx/html:ro
    networks:
      lan3: {{ipv4_address: 10.{LX}.{LY}.138}}

  netauto:
    build: ./netauto
    image: da3-netauto
    init: true
    working_dir: /work
    command: sleep infinity
    environment:
      <<: *matkhau
      TZ: ICT-7   # giờ Việt Nam cho tên file backup
    volumes:
      - ./scripts:/work/scripts
    networks:
      mgmt: {{ipv4_address: 172.20.{Y}.10}}

networks:
  mgmt:
    ipam: {{config: [{{subnet: 172.20.{Y}.0/24, gateway: 172.20.{Y}.254}}]}}
  l12:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{X}.{Y}.0/29, gateway: 10.{X}.{Y}.6}}]}}
  l13:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{X}.{Y}.8/29, gateway: 10.{X}.{Y}.14}}]}}
  l23:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{X}.{Y}.16/29, gateway: 10.{X}.{Y}.22}}]}}
  lan1:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{LX}.{LY}.0/26, gateway: 10.{LX}.{LY}.62}}]}}
  lan2:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{LX}.{LY}.64/26, gateway: 10.{LX}.{LY}.126}}]}}
  lan3:
    driver_opts: *dinhtuyen
    ipam: {{config: [{{subnet: 10.{LX}.{LY}.128/26, gateway: 10.{LX}.{LY}.190}}]}}
"""

INVENTORY = """\
# Dữ liệu riêng của từng router, nhóm K = {K}. Script chỉ đọc địa chỉ từ đây.
# Hai router có cùng tên link là láng giềng OSPF của nhau.

ssh:
  device_type: cisco_ios   # như devices.py của bộ netauto-lab
  username: netadmin       # như devices.py của bộ netauto-lab

routers:
  r1:
    hostname: R1-{K}
    mgmt: 172.20.{Y}.11
    loopback: 10.{LX}.{Y}.1
    lan: 10.{LX}.{LY}.1/26
    links:
      l12: 10.{X}.{Y}.1/29
      l13: 10.{X}.{Y}.9/29

  r2:
    hostname: R2-{K}
    mgmt: 172.20.{Y}.12
    loopback: 10.{LX}.{Y}.2
    lan: 10.{LX}.{LY}.65/26
    links:
      l12: 10.{X}.{Y}.2/29
      l23: 10.{X}.{Y}.17/29

  r3:
    hostname: R3-{K}
    mgmt: 172.20.{Y}.13
    loopback: 10.{LX}.{Y}.3
    lan: 10.{LX}.{LY}.129/26
    links:
      l13: 10.{X}.{Y}.10/29
      l23: 10.{X}.{Y}.18/29
"""

INDEX = """\
<!DOCTYPE html>
<html lang="vi">
<head><meta charset="utf-8"><title>Nhóm {K}</title></head>
<body>
<h1>Nhóm {K}</h1>
<p>Web server srv3, LAN3 của R3-{K}</p>
</body>
</html>
"""


def main():
    mssv = sys.argv[1:]
    if not mssv or not all(m.isdigit() and len(m) == 8 for m in mssv):
        sys.exit("Cách dùng: python3 tools/tao_cau_hinh.py <MSSV1> <MSSV2> [MSSV3]")
    tong = sum(int(m[-4:]) for m in mssv)
    k = f"{tong % 10000:04d}"
    x, y = int(k[:2]), int(k[2:])
    v = dict(K=k, X=x, Y=y, LX=100 + x, LY=100 + y)
    for ten, mau in (("compose.yaml", COMPOSE),
                     ("scripts/inventory.yaml", INVENTORY),
                     ("web/index.html", INDEX)):
        (ROOT / ten).write_text(mau.format(**v), encoding="utf-8", newline="\n")
        print("đã ghi", ten)
    print(f"tổng = {tong}, K = {k}, X = {x}, Y = {y}")


if __name__ == "__main__":
    main()
