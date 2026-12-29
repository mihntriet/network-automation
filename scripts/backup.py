#!/usr/bin/env python3
"""Lưu show running-config của từng router vào scripts/backups/."""
import sys
from datetime import datetime

from common import HERE, SSH_ERRORS, connect, load_inventory


def main():
    inventory = load_inventory()
    folder = HERE / "backups"
    folder.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    failed = False
    for router in inventory["routers"].values():
        name = router["hostname"]
        try:
            with connect(inventory, router) as conn:
                running = conn.send_command("show running-config").replace("\r", "")
        except SSH_ERRORS as e:
            print(f"[FAIL] {name}: {type(e).__name__}")
            failed = True
            continue
        path = folder / f"{name}-{stamp}.cfg"
        path.write_text(running + "\n", encoding="utf-8")
        print(f"[OK]   scripts/backups/{path.name}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
