"""Kiem chung ban Parquet khong mat du lieu so voi CSV goc.

Dem lai so dong truc tiep tu CSV (khong tin so da ghi trong log) roi doi chieu
voi so dong doc duoc tu Parquet. Chay:  python verify_parquet.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

BASE = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2")
SRC, PQ = BASE / "r4.2", BASE / "parquet"


def count_csv(p: Path) -> int:
    """Dem dong (tru header). Doc theo khoi 8 MB de khong nap ca file vao RAM."""
    n = 0
    with p.open("rb") as f:
        while chunk := f.read(8 << 20):
            n += chunk.count(b"\n")
    # file khong ket thuc bang newline -> cong bu 1
    with p.open("rb") as f:
        f.seek(-1, 2)
        if f.read(1) != b"\n":
            n += 1
    return n - 1


def count_pq(path: Path) -> int:
    if path.is_dir():
        return sum(pq.ParquetFile(x).metadata.num_rows
                   for x in sorted(path.glob("month=*/part.parquet")))
    return pq.ParquetFile(path).metadata.num_rows


def main() -> int:
    checks = [
        ("logon", SRC / "logon.csv", PQ / "logon.parquet"),
        ("device", SRC / "device.csv", PQ / "device.parquet"),
        ("file", SRC / "file.csv", PQ / "file.parquet"),
        ("email", SRC / "email.csv", PQ / "email.parquet"),
        ("psychometric", SRC / "psychometric.csv", PQ / "psychometric.parquet"),
        ("http", SRC / "http.csv", PQ / "http"),
        ("http_content", SRC / "http.csv", PQ / "http_content"),
    ]

    ok = True
    print(f"{'nguon':<14} {'CSV':>12} {'Parquet':>12}   ket qua")
    print("-" * 56)
    for name, csv, parquet in checks:
        c, p = count_csv(csv), count_pq(parquet)
        good = c == p
        ok &= good
        print(f"{name:<14} {c:>12,} {p:>12,}   {'OK' if good else 'LECH ' + str(p - c)}")

    # Kiem tra bang phai co du user va khong mat ngay nao
    print("-" * 56)
    panel = pd.read_parquet(PQ / "panel.parquet")
    ldap = pd.read_parquet(PQ / "ldap.parquet")
    ins = pd.read_parquet(PQ / "insiders.parquet")

    for label, got, want in [
        ("user trong panel", panel["user"].nunique(), ldap["user_id"].nunique()),
        ("insider", len(ins), 70),
        ("thang LDAP", ldap["month"].nunique(), 18),
    ]:
        good = got == want
        ok &= good
        print(f"{label:<20} {got:>6} / {want:<6} {'OK' if good else 'SAI'}")

    # Moi insider phai co mat trong panel
    missing = set(ins["user"]) - set(panel["user"])
    ok &= not missing
    print(f"{'insider co trong panel':<20} {70 - len(missing):>6} / 70     "
          f"{'OK' if not missing else 'THIEU ' + str(sorted(missing))}")

    print("\n" + ("=== TAT CA KHOP ===" if ok else "=== CO SAI LECH ==="))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
