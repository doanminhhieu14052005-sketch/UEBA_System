"""Build parquet CERT va ``panel_full.parquet`` ma khong sua code cu.

Script nay nam rieng trong phan P9. No nap cac ham chuyen CSV -> parquet cua
``dataset_selection/build_parquet.py`` nhung cau hinh duong dan luc chay, do do
khong can sua file da co san trong du an.

Chay tu thu muc goc:
    .\\.venv\\Scripts\\python.exe models\\build_cert_p9_data.py
    .\\.venv\\Scripts\\python.exe models\\build_cert_p9_data.py --only-panel-full

Mac dinh data nam tai ``data/CERT-r4.2`` va chap nhan ca hai cau truc nhan:
``answers/`` hoac ``answers/answers/``.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
import time
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "CERT-r4.2"
COUNTS = [
    "n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
    "n_file", "n_email", "email_bytes", "n_attachments", "n_email_external",
    "n_http", "n_domain",
]
EVENT_COUNTS = [
    "n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
    "n_file", "n_email", "n_http",
]


def _nap_builder_cu():
    """Nap file cu nhu mot module, khong sua noi dung cua file do."""
    path = ROOT / "dataset_selection" / "build_parquet.py"
    spec = importlib.util.spec_from_file_location("cert_builder_cu", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _thu_muc_answers(data: Path) -> Path:
    for candidate in (data / "answers" / "answers", data / "answers"):
        if (candidate / "insiders.csv").exists():
            return candidate
    raise FileNotFoundError(
        f"Khong tim thay insiders.csv trong {data / 'answers'} "
        "(chap nhan answers/ hoac answers/answers/)."
    )


def _cau_hinh_builder(builder, data: Path) -> tuple[Path, Path, Path]:
    data = data.expanduser().resolve()
    src, ans, out = data / "r4.2", _thu_muc_answers(data), data / "parquet"
    required = [src / f"{name}.csv" for name in builder.EXPECTED_ROWS]
    required.extend([src / "LDAP", ans / "insiders.csv"])
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Thieu data tho CERT:\n  - " + "\n  - ".join(missing))

    # Cac ham cu chi doc cac bien module nay. Gan lai luc chay giu file cu nguyen ven.
    builder.BASE, builder.SRC, builder.ANS, builder.OUT = data, src, ans, out
    return src, ans, out


def tao_panel_full(out: Path, compression: str = "zstd") -> int:
    """Sinh luoi user-ngay day du tu cac parquet trung gian vua tao.

    Quy tac trung voi notebook goc: mot o ``vang_mat`` la o khong ton tai trong
    panel thua; ngay le la ngay thuong co luu luong <20% trung vi ngay thuong.
    """
    panel_path = out / "panel.parquet"
    insiders_path = out / "insiders.parquet"
    events_path = out / "answer_events.parquet"
    missing = [str(path) for path in (panel_path, insiders_path, events_path) if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Thieu parquet trung gian:\n  - " + "\n  - ".join(missing)
            + "\nHay chay khong co --only-panel-full truoc."
        )

    panel = pd.read_parquet(panel_path).copy()
    required = {"user", "day", *COUNTS}
    missing_columns = sorted(required - set(panel.columns))
    if missing_columns:
        raise ValueError(f"panel.parquet thieu cot: {missing_columns}")
    if panel.duplicated(["user", "day"]).any():
        raise ValueError("panel.parquet trung khoa (user, day)")

    panel["n_events"] = panel[EVENT_COUNTS].sum(axis=1)
    bounds = panel.groupby("user", sort=True)["day"].agg(dau="min", cuoi="max")
    grid = pd.concat(
        [
            pd.DataFrame({"user": user, "day": pd.date_range(row.dau, row.cuoi, freq="D")})
            for user, row in bounds.iterrows()
        ],
        ignore_index=True,
    )
    full = grid.merge(panel, on=["user", "day"], how="left", validate="one_to_one")
    full["vang_mat"] = full["n_events"].isna()
    full[COUNTS + ["n_events"]] = full[COUNTS + ["n_events"]].fillna(0).astype("int64")

    daily = panel.groupby("day")["n_events"].sum()
    all_days = pd.date_range(panel["day"].min(), panel["day"].max(), freq="D")
    daily = daily.reindex(all_days, fill_value=0)
    is_weekend = daily.index.dayofweek >= 5
    weekday_median = daily[~is_weekend].median()
    holidays = set(daily.index[(~is_weekend) & (daily < 0.20 * weekday_median)])
    full["is_weekend"] = full["day"].dt.dayofweek >= 5
    full["is_holiday"] = full["day"].isin(holidays)

    answers = pd.read_parquet(events_path, columns=["user", "ts"])
    answers["day"] = answers["ts"].dt.normalize()
    events = answers.groupby(["user", "day"]).size().rename("n_malicious").reset_index()
    full = full.merge(events, on=["user", "day"], how="left", validate="one_to_one")
    full["y_event"] = full["n_malicious"].notna()

    insiders = pd.read_parquet(insiders_path, columns=["user", "scenario", "start", "end"])
    if insiders.duplicated("user").any():
        raise ValueError("mot insider xuat hien trong nhieu kich ban")
    windows = pd.concat(
        [
            pd.DataFrame({"user": row.user,
                          "day": pd.date_range(row.start.normalize(), row.end.normalize(), freq="D")})
            for row in insiders.itertuples(index=False)
        ],
        ignore_index=True,
    )
    if windows.duplicated(["user", "day"]).any():
        raise ValueError("cua so insider chong lan")
    full = full.merge(windows.assign(y_window=True), on=["user", "day"], how="left",
                      validate="one_to_one")
    full["y_window"] = full["y_window"].fillna(False).astype(bool)
    scenario = insiders.set_index("user")["scenario"]
    full["la_insider"] = full["user"].isin(scenario.index)
    full["kich_ban"] = full["user"].map(scenario).fillna(0).astype("int64")

    assert int(full["n_events"].sum()) == int(panel["n_events"].sum())
    assert int(full["y_event"].sum()) == len(events)
    assert full.loc[full["vang_mat"], COUNTS].eq(0).all(axis=None)
    dst = out / "panel_full.parquet"
    full.to_parquet(dst, compression=compression, index=False)
    print(f"  panel_full.parquet  {len(full):,} dong | {int(full['y_event'].sum()):,} ngay duong"
          f" | {int(full['vang_mat'].sum()):,} vang mat | {len(holidays)} ngay le", flush=True)
    return len(full)


def main() -> int:
    parser = argparse.ArgumentParser(description="P9: CSV CERT -> parquet + panel_full, khong sua file cu")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--only-panel-full", action="store_true")
    parser.add_argument("--force", action="store_true", help="xoa data-dir/parquet truoc khi build lai")
    args = parser.parse_args()
    if args.force and args.only_panel_full:
        parser.error("--force khong dung voi --only-panel-full")

    builder = _nap_builder_cu()
    _, _, out = _cau_hinh_builder(builder, args.data_dir)
    print(f"Data: {args.data_dir.expanduser().resolve()}", flush=True)
    if args.only_panel_full:
        tao_panel_full(out, builder.COMPRESSION)
        return 0
    if args.force and out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    started = time.time()
    print("=== Chuyen CSV CERT sang parquet ===", flush=True)
    counts: dict[str, int] = {}
    for name, extra in (("logon", None), ("device", None), ("file", builder.enrich_file),
                        ("psychometric", None)):
        counts[name] = builder.build_simple(name, extra=extra)
    builder.build_ldap()
    builder.build_labels()
    counts["email"] = builder.build_email()
    counts["http"] = builder.build_http()
    builder.build_panel()
    tao_panel_full(out, builder.COMPRESSION)

    for name, expected in builder.EXPECTED_ROWS.items():
        got = counts[name]
        if got != expected:
            raise AssertionError(f"{name}: {got:,} dong, can {expected:,}")
    print(f"=== HOAN TAT sau {(time.time() - started) / 60:.1f} phut ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
