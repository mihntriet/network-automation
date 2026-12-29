#!/usr/bin/env python3
"""Đóng gói bài nộp, dừng lại nếu thiếu file hoặc có file chứa mật khẩu.

    python3 tools/dong_goi.py <MSSV1> <MSSV2> bao-cao.pdf
"""
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUC = ["compose.yaml", "README.md", "router", "netauto", "web", "scripts", "tools"]


def main():
    *mssv, pdf = sys.argv[1:] or [""]
    if not mssv or not pdf.endswith(".pdf"):
        sys.exit("Cách dùng: python3 tools/dong_goi.py <MSSV1> <MSSV2> [MSSV3] <báo cáo.pdf>")
    mat_khau = os.environ.get("NET_PASS")
    if not mat_khau:
        sys.exit("Cần export NET_PASS để kiểm tra không file nào chứa mật khẩu")
    k = f"{sum(int(m[-4:]) for m in mssv) % 10000:04d}"
    if f"name: da3-{k}\n" not in (ROOT / "compose.yaml").read_text(encoding="utf-8"):
        sys.exit(f"compose.yaml không khớp K = {k} tính từ MSSV")

    files = [Path(pdf).resolve()]
    for muc in MUC:
        path = ROOT / muc
        if not path.exists():
            sys.exit(f"Thiếu {muc}")
        files += [path] if path.is_file() else sorted(
            f for f in path.rglob("*")
            if f.is_file() and "__pycache__" not in f.parts)
    lo = [f for f in files if f.name == ".env" or mat_khau.encode() in f.read_bytes()]
    if lo:
        sys.exit("File chứa mật khẩu: " + ", ".join(map(str, lo)))

    ten = ROOT / f"DA3-{k}-{'-'.join(mssv)}.zip"
    with zipfile.ZipFile(ten, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(ROOT) if f.is_relative_to(ROOT) else f.name)
    print(f"đã tạo {ten.name}, {len(files)} file")


if __name__ == "__main__":
    main()
