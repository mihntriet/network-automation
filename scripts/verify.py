#!/usr/bin/env python3
"""So trạng thái thật của ba router với inventory.

    python3 scripts/verify.py          chỉ kiểm tra
    python3 scripts/verify.py --save   kiểm tra, PASS thì lưu cấu hình

Mã thoát: 0 khi PASS, 1 khi FAIL.
"""
import argparse
import json
import re
import sys
import time

from common import SSH_ERRORS, connect, load_inventory, subnet


def expected_neighbors(routers, key):
    """{router ID: tập địa chỉ link} của các router có chung link với key."""
    result = {}
    for other, router in routers.items():
        if other == key:
            continue
        for link, cidr in router["links"].items():
            if link in routers[key]["links"]:
                result.setdefault(router["loopback"], set()).add(cidr.split("/")[0])
    return result


def full_neighbors(conn):
    """Cùng dạng với expected_neighbors, đọc từ router, chỉ lấy trạng thái Full."""
    data = json.loads(conn.send_command("show ip ospf neighbor json") or "{}")
    result = {}
    for router_id, entries in data.get("neighbors", {}).items():
        for entry in entries:
            state = entry.get("nbrState") or entry.get("state", "")
            if state.startswith("Full"):
                address = entry.get("ifaceAddress") or entry.get("address")
                result.setdefault(router_id, set()).add(address)
    return result


def show(neighbors):
    return ", ".join(f"{rid} ({'/'.join(sorted(ips))})"
                     for rid, ips in sorted(neighbors.items())) or "không có"


def check_router(inventory, key):
    """Trả về danh sách (đạt hay không, mô tả) của một router."""
    routers = inventory["routers"]
    me = routers[key]
    results = []
    with connect(inventory, me) as conn:
        running = conn.send_command("show running-config")
        found = re.search(r"^hostname (\S+)", running, re.M)
        actual = found.group(1) if found else "không đọc được"
        results.append((actual == me["hostname"],
                        f"hostname: cần {me['hostname']}, thấy {actual}"))

        want, have = expected_neighbors(routers, key), full_neighbors(conn)
        results.append((want == have,
                        f"neighbor Full: cần {show(want)}; thấy {show(have)}"))

        routes = json.loads(conn.send_command("show ip route ospf json") or "{}")
        for other, router in routers.items():
            if other == key:
                continue
            for label, prefix in (("loopback", f"{router['loopback']}/32"),
                                  ("LAN", subnet(router["lan"]))):
                ok = any(r.get("selected") for r in routes.get(prefix, []))
                results.append((ok, f"route OSPF tới {label} của "
                                    f"{router['hostname']}: {prefix}"))
    return results


def check_all(inventory):
    report = {}
    for key, router in inventory["routers"].items():
        try:
            report[router["hostname"]] = check_router(inventory, key)
        except (*SSH_ERRORS, ValueError) as e:
            report[router["hostname"]] = [
                (False, f"không đọc được trạng thái qua SSH: {type(e).__name__}")]
    return report


def save(inventory):
    ok = True
    for router in inventory["routers"].values():
        with connect(inventory, router) as conn:
            output = conn.send_command("write memory", read_timeout=30)
        saved = "[OK]" in output
        ok = ok and saved
        print(f"{'[SAVED]' if saved else '[FAIL] '} {router['hostname']}: write memory")
        if not saved:
            print(output)
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true",
                        help="lưu cấu hình trên ba router nếu PASS")
    parser.add_argument("--timeout", type=int, default=90,
                        help="số giây chờ OSPF hội tụ (mặc định 90)")
    args = parser.parse_args()
    inventory = load_inventory()

    deadline = time.monotonic() + args.timeout
    attempt = 0
    while True:
        attempt += 1
        report = check_all(inventory)
        failures = sum(not ok for items in report.values() for ok, _ in items)
        if not failures or time.monotonic() >= deadline:
            break
        print(f"lần {attempt}: còn {failures} mục chưa đạt, thử lại sau 5 giây",
              flush=True)
        time.sleep(5)

    for name, items in report.items():
        for ok, text in items:
            print(f"[{'PASS' if ok else 'FAIL'}] {name}: {text}")
    passed = failures == 0
    print(f"RESULT: {'PASS' if passed else 'FAIL'}")
    if passed and args.save:
        passed = save(inventory)
    elif args.save:
        print("Không lưu cấu hình vì kết quả là FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
