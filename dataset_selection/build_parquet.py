"""
Chuyen CERT r4.2 tu CSV sang Parquet/zstd.

Ly do: mot luot quet http.csv (14,5 GB) bang awk mat 23 phut. Sau khi chuyen,
moi truy van tinh bang giay.

Chay:  python build_parquet.py            (bo qua phan da co)
       python build_parquet.py --force    (lam lai tu dau)

Dau ra tai data/CERT-r4.2/parquet/:
    logon.parquet  device.parquet  file.parquet  email.parquet
    psychometric.parquet  ldap.parquet  insiders.parquet  answer_events.parquet
    http/          <- phan vung theo thang, KHONG kem cot content
    http_content/  <- phan vung theo thang, chi (id, content)
    panel.parquet  <- bang (user, ngay), nen cho toan bo buoc 4-7

Ghi chu ve dinh dang nguon (da kiem chung 2026-07-30):
  - Khong co dau nhay kep o bat ky file nao.
  - So truong on dinh tuyet doi: logon/device 5, file 6, email 11, http 6,
    psychometric 7. Da quet DAY DU cac file nho va 2 trieu dong dau cua http.
    => doc bang engine C cua pandas la an toan; van bat loi neu co dong hong.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

BASE = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2")
SRC = BASE / "r4.2"
ANS = BASE / "answers" / "answers"
OUT = BASE / "parquet"

TS_FMT = "%m/%d/%Y %H:%M:%S"
CHUNK = 500_000
COMPRESSION = "zstd"

# So dong mong doi (da dem truc tiep tu CSV) - dung de kiem chung.
EXPECTED_ROWS = {
    "logon": 854_859,
    "device": 405_380,
    "file": 445_581,
    "email": 2_629_979,
    "http": 28_434_423,
    "psychometric": 1_000,
}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def parse_ts(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, format=TS_FMT, errors="raise")


# --------------------------------------------------------------------------
# Cac nguon nho: doc mot lan
# --------------------------------------------------------------------------

def build_simple(name: str, extra=None) -> int:
    dst = OUT / f"{name}.parquet"
    df = pd.read_csv(SRC / f"{name}.csv")
    df = df.rename(columns={"date": "ts"})
    if "ts" in df.columns:
        df["ts"] = parse_ts(df["ts"])
    if extra is not None:
        df = extra(df)
    df.to_parquet(dst, compression=COMPRESSION, index=False)
    log(f"  {name}.parquet  {len(df):,} dong  {dst.stat().st_size / 1e6:.1f} MB")
    return len(df)


def enrich_file(df: pd.DataFrame) -> pd.DataFrame:
    """Tach duoi file va header hex (16 byte dau cua truong content)."""
    df["ext"] = df["filename"].str.rsplit(".", n=1).str[-1].str.lower()
    df["hex_header"] = df["content"].str.split(" ", n=1).str[0]
    return df


def enrich_email(df: pd.DataFrame) -> pd.DataFrame:
    """Dem nguoi nhan; tach noi bo (dtaa.com) vs ben ngoai.

    Dem theo so dau '@' chu khong theo dau ';' - ben vung hon voi truong rong
    va voi dau ';' thua. Vector hoa vi email.csv co 2,63 trieu dong; dung
    df.apply(axis=1) o day cham hon vai bac.
    """
    for col in ("to", "cc", "bcc"):
        df[f"n_{col}"] = df[col].fillna("").str.count("@")

    rec = (df["to"].fillna("") + ";" + df["cc"].fillna("") + ";"
           + df["bcc"].fillna("")).str.lower()
    df["n_external"] = rec.str.count("@") - rec.str.count(r"@dtaa\.com")
    df["from_external"] = ~df["from"].fillna("").str.lower().str.contains("@dtaa.com")
    return df


# --------------------------------------------------------------------------
# Nguon lon: doc theo chunk, ghi phan vung theo thang
# --------------------------------------------------------------------------

def build_http() -> int:
    main_dir, cont_dir = OUT / "http", OUT / "http_content"
    main_dir.mkdir(parents=True, exist_ok=True)
    cont_dir.mkdir(parents=True, exist_ok=True)

    writers: dict[str, pq.ParquetWriter] = {}
    cwriters: dict[str, pq.ParquetWriter] = {}
    total = 0
    t0 = time.time()

    reader = pd.read_csv(SRC / "http.csv", chunksize=CHUNK)
    for i, ch in enumerate(reader):
        ch = ch.rename(columns={"date": "ts"})
        ch["ts"] = parse_ts(ch["ts"])
        # Domain: http://<domain>/... -> lay phan giua dau // thu hai va / ke tiep
        ch["domain"] = ch["url"].str.split("/", n=3).str[2]
        ch["month"] = ch["ts"].dt.strftime("%Y-%m")

        for month, g in ch.groupby("month", sort=False):
            main = g[["id", "ts", "user", "pc", "url", "domain"]]
            cont = g[["id", "content"]]

            for d, w, part in ((main_dir, writers, main), (cont_dir, cwriters, cont)):
                tbl = pa.Table.from_pandas(part, preserve_index=False)
                if month not in w:
                    (d / f"month={month}").mkdir(parents=True, exist_ok=True)
                    w[month] = pq.ParquetWriter(
                        d / f"month={month}" / "part.parquet",
                        tbl.schema,
                        compression=COMPRESSION,
                    )
                w[month].write_table(tbl)

        total += len(ch)
        if (i + 1) % 10 == 0:
            rate = total / max(time.time() - t0, 1e-9)
            eta = (EXPECTED_ROWS["http"] - total) / max(rate, 1e-9) / 60
            log(f"    http {total:>11,} / {EXPECTED_ROWS['http']:,}  "
                f"({total / EXPECTED_ROWS['http']:5.1%})  con ~{eta:.1f} phut")

    for w in list(writers.values()) + list(cwriters.values()):
        w.close()

    log(f"  http/          {total:,} dong, {len(writers)} thang")
    return total


def build_email() -> int:
    dst = OUT / "email.parquet"
    writer = None
    total = 0
    for ch in pd.read_csv(SRC / "email.csv", chunksize=CHUNK):
        ch = ch.rename(columns={"date": "ts"})
        ch["ts"] = parse_ts(ch["ts"])
        ch = enrich_email(ch)
        tbl = pa.Table.from_pandas(ch, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(dst, tbl.schema, compression=COMPRESSION)
        writer.write_table(tbl)
        total += len(ch)
    if writer:
        writer.close()
    log(f"  email.parquet  {total:,} dong  {dst.stat().st_size / 1e6:.1f} MB")
    return total


# --------------------------------------------------------------------------
# LDAP + nhan
# --------------------------------------------------------------------------

def build_ldap() -> int:
    parts = []
    for f in sorted((SRC / "LDAP").glob("*.csv")):
        d = pd.read_csv(f)
        d.insert(0, "month", f.stem)  # 'YYYY-MM'
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df.to_parquet(OUT / "ldap.parquet", compression=COMPRESSION, index=False)
    log(f"  ldap.parquet   {len(df):,} dong ({df['month'].nunique()} thang, "
        f"{df['user_id'].nunique()} user)")
    return len(df)


def build_labels() -> tuple[int, int]:
    # Cot 'dataset' co ca '2' lan '4.2' nen pandas suy ra float64; so sanh bang
    # chuoi de khong phu thuoc vao kieu suy ra.
    ins = pd.read_csv(ANS / "insiders.csv")
    ins = ins[ins["dataset"].astype(str).str.strip() == "4.2"].copy()
    ins["scenario"] = ins["scenario"].astype(int)
    ins["start"] = pd.to_datetime(ins["start"], format=TS_FMT)
    ins["end"] = pd.to_datetime(ins["end"], format=TS_FMT)
    ins = ins[["user", "scenario", "start", "end", "details"]]
    ins.to_parquet(OUT / "insiders.parquet", compression=COMPRESSION, index=False)

    rows = []
    for _, r in ins.iterrows():
        p = ANS / f"r4.2-{r['scenario']}" / r["details"]
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            f = line.split(",", 5)
            if len(f) < 5:
                continue
            rows.append({
                "user": r["user"], "scenario": r["scenario"],
                "source": f[0], "event_id": f[1], "ts": f[2],
                "event_user": f[3], "pc": f[4],
                "rest": f[5] if len(f) > 5 else "",
            })
    ev = pd.DataFrame(rows)
    ev["ts"] = pd.to_datetime(ev["ts"], format=TS_FMT)
    ev.to_parquet(OUT / "answer_events.parquet", compression=COMPRESSION, index=False)

    log(f"  insiders.parquet       {len(ins)} insider "
        f"(kb1 {(ins.scenario == 1).sum()}, kb2 {(ins.scenario == 2).sum()}, "
        f"kb3 {(ins.scenario == 3).sum()})")
    log(f"  answer_events.parquet  {len(ev):,} su kien doc hai")
    return len(ins), len(ev)


# --------------------------------------------------------------------------
# Bang panel (user, ngay) - dem THO, chua phai dac trung
# --------------------------------------------------------------------------

def build_panel() -> int:
    """Dem so su kien moi nguon theo (user, ngay). Chi dem tho, khong suy dien."""
    frames = []

    for name in ("logon", "device", "file"):
        d = pd.read_parquet(OUT / f"{name}.parquet", columns=["ts", "user", "activity"]
                            if name in ("logon", "device") else ["ts", "user"])
        d["day"] = d["ts"].dt.normalize()
        if name == "logon":
            g = d.assign(one=1).pivot_table(index=["user", "day"], columns="activity",
                                            values="one", aggfunc="sum", fill_value=0)
            g.columns = [f"n_logon_{c.lower()}" for c in g.columns]
        elif name == "device":
            g = d.assign(one=1).pivot_table(index=["user", "day"], columns="activity",
                                            values="one", aggfunc="sum", fill_value=0)
            g.columns = [f"n_device_{c.lower()}" for c in g.columns]
        else:
            g = d.groupby(["user", "day"]).size().to_frame("n_file")
        frames.append(g)

    d = pd.read_parquet(OUT / "email.parquet",
                        columns=["ts", "user", "size", "attachments", "n_external"])
    d["day"] = d["ts"].dt.normalize()
    frames.append(d.groupby(["user", "day"]).agg(
        n_email=("size", "size"),
        email_bytes=("size", "sum"),
        n_attachments=("attachments", "sum"),
        n_email_external=("n_external", "sum"),
    ))

    http_days = []
    for part in sorted((OUT / "http").glob("month=*/part.parquet")):
        d = pd.read_parquet(part, columns=["ts", "user", "domain"])
        d["day"] = d["ts"].dt.normalize()
        http_days.append(d.groupby(["user", "day"]).agg(
            n_http=("domain", "size"),
            n_domain=("domain", "nunique"),
        ))
    frames.append(pd.concat(http_days).groupby(level=[0, 1]).sum())

    panel = frames[0]
    for f in frames[1:]:
        panel = panel.join(f, how="outer")
    panel = panel.fillna(0).astype("int64").reset_index()

    # Moc thoi gian trong ngay (dung cho dac trung "ngoai gio" o buoc sau)
    lg = pd.read_parquet(OUT / "logon.parquet", columns=["ts", "user", "activity"])
    lg = lg[lg["activity"] == "Logon"]
    lg["day"] = lg["ts"].dt.normalize()
    tm = lg.groupby(["user", "day"])["ts"].agg(first_logon="min", last_logon="max").reset_index()
    panel = panel.merge(tm, on=["user", "day"], how="left")

    panel.to_parquet(OUT / "panel.parquet", compression=COMPRESSION, index=False)
    log(f"  panel.parquet  {len(panel):,} dong (user x ngay), "
        f"{panel['user'].nunique()} user, {panel['day'].nunique()} ngay")
    return len(panel)


# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="xoa parquet cu, lam lai tu dau")
    args = ap.parse_args()

    if args.force and OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    counts: dict[str, int] = {}

    log("=== nguon nho ===")
    counts["logon"] = build_simple("logon")
    counts["device"] = build_simple("device")
    counts["file"] = build_simple("file", extra=enrich_file)
    counts["psychometric"] = build_simple("psychometric")

    log("=== LDAP + nhan ===")
    build_ldap()
    build_labels()

    log("=== email (theo chunk) ===")
    counts["email"] = build_email()

    log("=== http (theo chunk, phan vung theo thang) ===")
    counts["http"] = build_http()

    log("=== bang panel (user, ngay) ===")
    build_panel()

    log("=== KIEM CHUNG so dong ===")
    ok = True
    for k, expected in EXPECTED_ROWS.items():
        got = counts.get(k)
        if got is None:
            continue
        mark = "OK " if got == expected else "SAI"
        if got != expected:
            ok = False
        log(f"  {mark} {k:<14} {got:>12,} / {expected:,}")

    log(f"=== {'HOAN TAT' if ok else 'CO SAI LECH'} sau {(time.time() - t0) / 60:.1f} phut ===")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
