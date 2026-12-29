#!/usr/bin/env python3
"""Đếm gói ping bị mất từ các số seq bị thiếu trong log của ping_co_gio.sh.

    python3 tools/dem_goi_mat.py d1-ping.log
"""
import re
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    goi = [(m[1], int(m[2])) for m in
           (re.match(r"(\S+) .*seq=(\d+)", dong) for dong in f) if m]
mat = 0
for (gio_truoc, truoc), (gio_sau, sau) in zip(goi, goi[1:]):
    if sau - truoc > 1:
        mat += sau - truoc - 1
        print(f"mất seq {truoc + 1} đến {sau - 1} ({sau - truoc - 1} gói): "
              f"gói cuối nhận lúc {gio_truoc}, thông lại lúc {gio_sau}")
print(f"nhận {len(goi)} gói, mất {mat} gói")
