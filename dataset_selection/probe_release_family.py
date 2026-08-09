"""W8 — Do so insider that su cua ca ho CERT (r1 -> r6.2), khong doan tu nguon thu cap.

Khong can tai them gi: answers.tar.bz2 (1,25 MB, da tai cung r4.2) chua nhan cua
MOI ban phat hanh, khong rieng r4.2. File scenarios.txt trong do cung la mo ta
chinh thuc cua 5 kich ban.

Ket qua duoc ghi bo sung vao weakness_summary.json (khoa "W8").
"""
import json
import re
from pathlib import Path

import pandas as pd

ANS = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2\answers\answers")
SUM = Path(__file__).with_name("weakness_summary.json")

# So user cua tung ban — doc tu chinh mo ta cua CERT/SEI trong readme,
# doi chieu duoc bang so file LDAP; o day chi ghi lai de tinh ty le.
N_USER = {"2": 1000, "3.1": 1000, "3.2": 1000, "4.1": 1000, "4.2": 1000,
          "5.1": 2000, "5.2": 2000, "6.1": 4000, "6.2": 4000}


def main() -> int:
    ins = pd.read_csv(ANS / "insiders.csv", dtype=str)
    ins["dataset"] = ins["dataset"].str.strip()
    ins["scenario"] = ins["scenario"].astype(int)

    tab = ins.groupby(["dataset", "scenario"]).size().unstack(fill_value=0)
    tab["tong"] = tab.sum(axis=1)
    tab["n_user"] = [N_USER.get(d) for d in tab.index]
    tab["ty_le_insider"] = (tab["tong"] / tab["n_user"]).round(5)
    tab["kich_ban_co"] = [
        ",".join(str(c) for c in tab.columns[:-3] if tab.loc[d, c] > 0) for d in tab.index
    ]
    print(tab.to_string())

    scen = (ANS / "scenarios.txt").read_text(encoding="utf-8", errors="replace")
    mo_ta = {}
    for m in re.finditer(r"^(\d)\.\s+(.+?)(?=\n\n|\Z)", scen, re.M | re.S):
        mo_ta[int(m.group(1))] = " ".join(m.group(2).split())

    W8 = {
        "nguon": "answers/insiders.csv + answers/scenarios.txt (tu do, khong phai nguon thu cap)",
        "bang": {
            d: {
                "tong_insider": int(tab.loc[d, "tong"]),
                "n_user": int(tab.loc[d, "n_user"]),
                "ty_le_insider": float(tab.loc[d, "ty_le_insider"]),
                "kich_ban_co": tab.loc[d, "kich_ban_co"],
                "theo_kich_ban": {int(c): int(tab.loc[d, c]) for c in tab.columns[:-4]
                                  if tab.loc[d, c] > 0},
            }
            for d in tab.index
        },
        "mo_ta_kich_ban_chinh_thuc": mo_ta,
        "r4_2_tong": int(tab.loc["4.2", "tong"]),
        "r5_2_tong": int(tab.loc["5.2", "tong"]),
        "r6_2_tong": int(tab.loc["6.2", "tong"]),
        "r5_2_ty_le": float(tab.loc["5.2", "ty_le_insider"]),
        "r6_2_ty_le": float(tab.loc["6.2", "ty_le_insider"]),
        "r5_2_co_kich_ban_4": int(tab.loc["5.2", 4]),
    }

    S = json.loads(SUM.read_text(encoding="utf-8")) if SUM.exists() else {}
    S["W8"] = W8
    SUM.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nda ghi khoa W8 vao {SUM.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
