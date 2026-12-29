#!/usr/bin/env python3
"""Đẩy cấu hình sinh từ inventory xuống ba router. Không lưu cấu hình.

    python3 scripts/deploy.py --dry-run   chỉ in cấu hình
    python3 scripts/deploy.py             áp dụng
"""
import argparse
import re
import sys

from common import SSH_ERRORS, connect, load_inventory, ospf_networks, render


def leftovers(running, router):
    """Lệnh "no" cho địa chỉ loopback và network cũ, không còn trong inventory.

    FRR cộng dồn các dòng này chứ không thay thế, nên nếu không gỡ thì
    giá trị sai của lần deploy trước vẫn còn sau khi đã sửa inventory.
    """
    commands = []
    lo = re.search(r"^interface lo\n(.*?)^exit", running, re.M | re.S)
    for ip in re.findall(r"^ ip address (\S+)", lo.group(1) if lo else "", re.M):
        if ip != f"{router['loopback']}/32":
            commands += ["interface lo", f"no ip address {ip}", "exit"]
    ospf = re.search(r"^router ospf\n(.*?)^exit", running, re.M | re.S)
    for net, area in re.findall(r"^ network (\S+) area (\S+)",
                                ospf.group(1) if ospf else "", re.M):
        if net not in ospf_networks(router):
            commands += ["router ospf", f"no network {net} area {area}", "exit"]
    return commands


def deploy(inventory, router):
    """Trả về danh sách dòng lỗi mà router báo (bắt đầu bằng %)."""
    with connect(inventory, router) as conn:
        running = conn.send_command("show running-config").replace("\r", "")
        commands = leftovers(running, router) + render(router).splitlines()
        output = conn.send_config_set(commands)
        # FRR chưa dùng router ID mới khi còn neighbor, phải khởi động lại OSPF.
        process = conn.send_command("show ip ospf")
        current = re.search(r"Router ID: (\S+)", process)
        if current and current.group(1) != router["loopback"]:
            output += "\n" + conn.send_command("clear ip ospf process")
    return [line.strip() for line in output.splitlines()
            if line.lstrip().startswith("%")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="chỉ in cấu hình, không kết nối router")
    args = parser.parse_args()
    inventory = load_inventory()

    failed = False
    for router in inventory["routers"].values():
        name = router["hostname"]
        if args.dry_run:
            print(f"===== {name} ({router['mgmt']}) =====")
            print(render(router))
            continue
        try:
            errors = deploy(inventory, router)
        except SSH_ERRORS as e:
            errors = [f"không kết nối hoặc không gửi được lệnh: {type(e).__name__}"]
        if errors:
            failed = True
            for line in errors:
                print(f"[FAIL] {name}: {line}")
        else:
            print(f"[OK]   {name}: đã áp dụng, chưa lưu")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
