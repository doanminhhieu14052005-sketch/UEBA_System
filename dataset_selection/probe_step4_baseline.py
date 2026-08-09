"""Sinh cac moc baseline cho buoc 4 (dinh nghia bai toan + metric).

Ba nhom so, deu doc tu panel_full.parquet + answers/insiders.csv:

  1. TRAN PERSONA — mot "nha tien tri" chi dung ca 70 insider nhung khong biet
     ngay nao thi dat precision@966 bao nhieu o muc ngay. Day la moc that ma
     mo hinh phai vuot, KHONG phai ti le nen 0,292%.
  2. DO DAI TAN CONG theo kich ban — de tra loi "vi sao khong the dung mot
     nguong duy nhat cho ca ba kich ban".
  3. STD TRONG-USER cua nguoi lanh tren cac dac trung ro ri manh nhat (W3) —
     bang chung cho lap luan "tin hieu manh vi mau so bi triet tieu".

Chay:  python probe_step4_baseline.py
Ra:    step4_baseline.json
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

DATA = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2")
PANEL = DATA / "parquet" / "panel_full.parquet"
INSIDERS = DATA / "answers" / "answers" / "insiders.csv"
OUT = Path(__file__).with_name("step4_baseline.json")

# Ba dac trung ro ri manh nhat o W3 + n_email lam doi chung (dac trung duy nhat
# co nhieu that trong nhom nay).
DAC_TRUNG = ["n_device_connect", "n_file", "n_logon_logoff", "n_email"]


def main() -> int:
    p = pd.read_parquet(PANEL)
    lv = p[p["vang_mat"] == 0]                    # chi ngay lam viec
    ins = lv[lv["la_insider"] == 1]
    lanh = lv[lv["la_insider"] == 0]

    S: dict = {}

    # ---------------------------------------------------------- 1. tran persona
    S["tran_persona"] = {
        "n_o_ngay_lam_viec": int(len(lv)),
        "n_o_duong": int(lv["y_event"].sum()),
        "ty_le_nen_ngay": float(lv["y_event"].mean()),
        "n_o_insider": int(len(ins)),
        "n_o_insider_duong": int(ins["y_event"].sum()),
        "precision_at_k": float(ins["y_event"].mean()),
        "lift_so_voi_nen": float(ins["y_event"].mean() / lv["y_event"].mean()),
    }

    # ------------------------------------------------------- 2. do dai tan cong
    d = pd.read_csv(INSIDERS)
    d = d[d["dataset"].astype(str).str.strip() == "4.2"].copy()
    d["start"] = pd.to_datetime(d["start"])
    d["end"] = pd.to_datetime(d["end"])
    d["cua_so"] = (d["end"] - d["start"]).dt.days + 1

    duong = lv[lv["y_event"] == 1]
    ngay_doc_hai = duong.groupby(["kich_ban", "user"]).size()
    tong_duong = int(duong.shape[0])

    kb: dict = {}
    for k in sorted(d["scenario"].unique()):
        cs = d.loc[d["scenario"] == k, "cua_so"]
        nd = ngay_doc_hai.loc[k]
        n_duong = int(duong[duong["kich_ban"] == k].shape[0])
        kb[str(int(k))] = {
            "n_nguoi": int(len(cs)),
            "cua_so": {"min": int(cs.min()), "trung_vi": float(cs.median()),
                       "max": int(cs.max())},
            "ngay_doc_hai": {"min": int(nd.min()), "trung_vi": float(nd.median()),
                             "max": int(nd.max())},
            "n_o_duong": n_duong,
            "ty_le_trong_tong_duong": n_duong / tong_duong,
        }
    S["kich_ban"] = kb

    # -------------------------------------------------- 3. std trong-user nguoi lanh
    bang: dict = {}
    for c in DAC_TRUNG:
        g = lanh.groupby("user")[c]
        bang[c] = {
            "std_trong_user_trung_vi": float(g.std().median()),
            "ty_le_user_hang_so": float((g.nunique() == 1).mean()),
        }
    S["std_trong_user_nguoi_lanh"] = bang

    S["meta"] = {
        "nguon_panel": str(PANEL),
        "nguon_nhan": str(INSIDERS),
        "pandas": pd.__version__,
    }

    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"da ghi {OUT}")
    t = S["tran_persona"]
    print(f"  tran persona precision@{t['n_o_duong']} = {t['precision_at_k']*100:.2f}% "
          f"(nen {t['ty_le_nen_ngay']*100:.3f}%, lift {t['lift_so_voi_nen']:.1f}x)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
