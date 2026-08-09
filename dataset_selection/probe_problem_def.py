"""Chot buoc 4 — dinh nghia bai toan + metric. Sinh so lieu cho PROBLEM-DEFINITION.md.

Bon thu duoc chot o day va KHONG doi ve sau:

  1. SPLIT dev/test chia theo USER (60/40, phan tang theo kich ban).
     Chia theo THOI GIAN khong bao ve duoc: cung mot user o ca hai ben thi
     ro ri persona (75,7%) chuyen thang sang test.
     ⚠️ Split duoc GHI RA FILE `split_users.csv`, khong dua vao seed —
     seed khong on dinh giua cac phien ban numpy/pandas.
  2. RISK SET cua ba lop A / B / C, kem tran persona cua TUNG tap.
  3. BANG NGAN SACH: k tuong ung 2 / 5 / 10 / 20 canh bao moi ngay.
  4. QUY TAC PHA HOA: precision@k bao cao dang khoang [bi quan, lac quan].

Chay:  python probe_problem_def.py
Ra:    problem_def.json  +  split_users.csv (chi tao mot lan, sau do doc lai)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

PQ = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2\parquet")
HERE = Path(__file__).parent
OUT = HERE / "problem_def.json"
SPLIT = HERE / "split_users.csv"

# ⚠️ BON tham so lich su, TACH BACH — truoc P6 chi co MOT ten `burn_in` lam hai viec
#    khac nhau (loc danh gia o `panel.risk_set` VA vung neo o g3/g5), nen doi mot cai la
#    vo tinh doi cai kia. Ten `burn_in` da bi bo han de khong ai con hieu theo hai nghia.
#
#    BURN_IN_DANH_GIA   tu ngay nao mot dong DU LICH SU de duoc cham diem
#    SO_NGAY_NEO        doan hanh vi dau lam chan dung tham chieu co dinh
#    CUA_SO_TRUOT       do dai cua so baseline truot
#    MAX_NGAY_XU_HUONG  cua so xu huong dai nhat (slope_30)
#
#    Bat bien cau truc — day la LY DO chon 90, khong phai vi "mat 0 ngay duong":
#        BURN_IN_DANH_GIA >= SO_NGAY_NEO + MAX_NGAY_XU_HUONG
#    Mot dac trung xu huong 30 ngay can 60 ngay de dung baseline roi 30 ngay nua de quan
#    sat xu huong. Neu cham diem tu ngay 60 thi 30 ngay dau khong tinh duoc, va gia tri
#    DIEN VAO tai dung lai dai tenure 60-89 (do duoc: luat `slope_truot_30 == 0` cho
#    precision 98,78% / recall 100%).
#
# ⚠️ `tenure` danh so TU 0. `tenure >= 90` nghia la da co du 90 ngay lam viec truoc do,
#    tuc bat dau cham tu quan sat lam viec THU 91.
SO_NGAY_NEO = 60
CUA_SO_TRUOT = 60
MAX_NGAY_XU_HUONG = 30
BURN_IN_DANH_GIA = 90
assert BURN_IN_DANH_GIA >= SO_NGAY_NEO + MAX_NGAY_XU_HUONG, (
    "bat bien cau truc bi vi pham — se sinh lai dau van tay tenure"
)
TY_LE_DEV = 0.60
SEED = 20260731          # chi dung LAN DAU de sinh split_users.csv
NGAN_SACH = (2, 5, 10, 20)   # canh bao moi ngay tren toan to chuc


def lay_split(users: pd.Series, kich_ban: pd.Series) -> pd.DataFrame:
    """Doc split da dong bang; neu chua co thi sinh mot lan roi ghi ra file."""
    if SPLIT.exists():
        return pd.read_csv(SPLIT)
    rng = np.random.default_rng(SEED)
    tap: dict[str, str] = {}
    # phan tang theo kich ban (0 = nguoi lanh) de ca hai ben du 3 kich ban
    for kb in sorted(kich_ban.unique()):
        u = sorted(kich_ban.index[kich_ban == kb])
        rng.shuffle(u)
        n = int(round(TY_LE_DEV * len(u)))
        tap.update({x: "dev" for x in u[:n]})
        tap.update({x: "test" for x in u[n:]})
    df = pd.DataFrame({"user": sorted(tap), "tap": [tap[u] for u in sorted(tap)]})
    df["kich_ban"] = df["user"].map(kich_ban)
    df.to_csv(SPLIT, index=False)
    print(f"  da SINH va DONG BANG {SPLIT.name} (seed {SEED}) — tu nay chi doc lai")
    return df


def mo_ta(t: pd.DataFrame) -> dict:
    ins = t[t["la_insider"] == 1]
    return {
        "n_o": int(len(t)), "k": int(t["y_event"].sum()),
        "n_user": int(t["user"].nunique()),
        "ty_le_nen": float(t["y_event"].mean()),
        "n_insider": int(ins.loc[ins["y_event"] == 1, "user"].nunique()),
        "tran_persona": float(ins["y_event"].mean()) if len(ins) else 0.0,
    }


def khoang_precision(diem: pd.Series, y: pd.Series, k: int) -> tuple[float, float, int]:
    """precision@k dang khoang [bi quan, lac quan] khi co o dong hang o bien."""
    nguong = diem.nlargest(k).iloc[-1]
    tren = diem > nguong
    bang = diem == nguong
    con = k - int(tren.sum())
    d_tren, d_bang = int(y[tren].sum()), int(y[bang].sum())
    am_bang = int(bang.sum()) - d_bang
    lac = (d_tren + min(con, d_bang)) / k
    bi = (d_tren + max(0, con - am_bang)) / k
    return bi, lac, int(bang.sum())


def main() -> int:
    S: dict = {}
    p = pd.read_parquet(PQ / "panel_full.parquet")
    lv = p[p["vang_mat"] == 0].sort_values(["user", "day"]).copy()
    lv["tenure"] = lv.groupby("user").cumcount()
    rs = lv[lv["tenure"] >= BURN_IN_DANH_GIA].copy()          # risk set chinh thuc

    kb = lv.groupby("user")["kich_ban"].first()
    sp = lay_split(rs["user"].drop_duplicates(), kb)
    tap = dict(zip(sp["user"], sp["tap"]))
    rs["tap"] = rs["user"].map(tap)

    n_ngay = int(rs["day"].nunique())
    S["chung"] = {"burn_in_danh_gia": BURN_IN_DANH_GIA,
                  "so_ngay_neo": SO_NGAY_NEO,
                  "cua_so_truot": CUA_SO_TRUOT,
                  "max_ngay_xu_huong": MAX_NGAY_XU_HUONG,
                  "tenure_danh_so_tu": 0,
                  "n_ngay_lich": n_ngay,
                  "user_moi_ngay": float(len(rs) / n_ngay),
                  "ty_le_dev": TY_LE_DEV, "seed_sinh_split": SEED}

    # ---- nguoi roi to chuc (lop B) -----------------------------------------
    ld = pd.read_parquet(PQ / "ldap.parquet", columns=["month", "user_id"])
    cuoi = ld["month"].max()
    roi = set(ld.groupby("user_id")["month"].max().pipe(lambda s: s[s < cuoi]).index)

    # ---- ba lop x ba tap ----------------------------------------------------
    lop = {"A": rs, "B": rs[rs["user"].isin(roi)]}
    lop["C"] = lop["A"]      # cung dan so voi A, chi khac o QUYEN dung dac trung nghi viec
    S["lop"] = {}
    for ten, t in lop.items():
        S["lop"][ten] = {
            "toan_bo": mo_ta(t),
            "dev": mo_ta(t[t["tap"] == "dev"]),
            "test": mo_ta(t[t["tap"] == "test"]),
        }
    S["lop"]["B"]["ghi_chu"] = "chi 138 nguoi roi to chuc con trong risk set sau burn-in"
    S["lop"]["C"]["ghi_chu"] = "cung dan so lop A; khac o cho duoc dung days_until_termination"

    # ---- lop B: bien "oracle HR" thanh GIA DINH CO THAM SO -----------------
    # ldap.parquet chi co (month, user_id) — KHONG co truong ghi ngay HR nhan don
    # nghi viec. Nen "nguoi roi to chuc" chi suy duoc tu viec bien mat o snapshot
    # thang sau => tai ngay t do la THONG TIN TUONG LAI.
    # Cach trung thuc: tham so hoa bang L = so ngay HR bao truoc.
    cuoi_lv = lv.groupby("user")["day"].max()
    rs["con_lai"] = (rs["user"].map(cuoi_lv) - rs["day"]).dt.days
    Bfull = rs[rs["user"].isin(roi)]
    K_all = int(rs["y_event"].sum())
    S["lop_B_lead_time"] = []
    for L in (14, 30, 60, 90, None):
        t = Bfull if L is None else Bfull[Bfull["con_lai"] <= L]
        k = int(t["y_event"].sum())
        S["lop_B_lead_time"].append({
            "L": "oracle" if L is None else L, "n_o": int(len(t)), "k": k,
            "ty_le_nen": float(t["y_event"].mean()),
            "ty_le_ngay_duong_giu": k / K_all,
            "lift_so_voi_A": float(t["y_event"].mean() / (K_all / len(rs))),
        })
    d_pos = rs[rs["y_event"] == 1]
    S["con_lai_ngay_duong"] = {
        str(int(kb)): {"min": int(g.min()), "trung_vi": float(g.median()), "max": int(g.max())}
        for kb, g in d_pos.groupby("kich_ban")["con_lai"]
    }
    S["con_lai_ngay_duong"]["max_toan_bo"] = int(d_pos["con_lai"].max())

    # ---- ngan sach analyst, CHUAN HOA theo dan so ------------------------
    # Be nguyen ngan sach toan to chuc vao test se phong dai, vi test chi co
    # ~40% user. Don vi dung chung: canh bao / 1.000 user hoat dong / ngay.
    S["ngan_sach"] = []
    for b in NGAN_SACH:
        row = {"canh_bao_moi_ngay_toan_bo": b, "chuan_hoa": {}}
        for ten, t in (("toan_bo", rs), ("dev", rs[rs["tap"] == "dev"]),
                       ("test", rs[rs["tap"] == "test"])):
            nd, upd = t["day"].nunique(), len(t) / t["day"].nunique()
            # giu NGUYEN mat do canh bao (per 1.000 user/ngay) chu khong giu nguyen k
            mat_do = 1000 * b / (len(rs) / n_ngay)
            row["chuan_hoa"][ten] = {"user_moi_ngay": float(upd),
                                     "k": int(round(mat_do * upd / 1000 * nd)),
                                     "canh_bao_moi_ngay": float(mat_do * upd / 1000)}
            row["mat_do"] = float(mat_do)
        S["ngan_sach"].append(row)
    S["ngan_sach_tai_k_mac_dinh"] = {
        "k": K_all, "canh_bao_moi_ngay": float(K_all / n_ngay),
        "mat_do": float(1000 * K_all / n_ngay / (len(rs) / n_ngay)),
    }

    # ---- do doc lap cua ngay duong (cho bootstrap) -------------------------
    S["doc_lap"] = {}
    for ten, t in (("dev", rs[rs["tap"] == "dev"]), ("test", rs[rs["tap"] == "test"])):
        g = t[t["y_event"] == 1].groupby("user").size()
        S["doc_lap"][ten] = {
            "n_ngay_duong": int(g.sum()), "n_insider": int(len(g)),
            "ngay_moi_insider_trung_vi": float(g.median()), "max": int(g.max()),
            "theo_kich_ban": {str(int(k)): int(v) for k, v in
                              t[t["y_event"] == 1].groupby("kich_ban").size().items()},
        }

    # ---- vi du pha hoa ------------------------------------------------------
    vd = []
    for c in ("n_device_connect", "n_http"):
        bi, lac, n_bang = khoang_precision(rs[c].astype(float), rs["y_event"], 966)
        vd.append({"dac_trung": c, "n_o_dong_hang": n_bang,
                   "bi_quan": bi, "lac_quan": lac, "bien_do": lac - bi})
    S["pha_hoa"] = vd

    S["meta"] = {"nguon": str(PQ), "pandas": pd.__version__, "numpy": np.__version__}
    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"da ghi {OUT}")
    for ten in ("A", "B", "C"):
        d = S["lop"][ten]
        print(f"  lop {ten}: toan bo {d['toan_bo']['n_o']:>8,} o k={d['toan_bo']['k']:<4} "
              f"nen={d['toan_bo']['ty_le_nen']*100:.4f}% tran={d['toan_bo']['tran_persona']*100:.2f}%")
        for x in ("dev", "test"):
            print(f"     {x:<5} {d[x]['n_o']:>8,} o k={d[x]['k']:<4} "
                  f"nen={d[x]['ty_le_nen']*100:.4f}% tran={d[x]['tran_persona']*100:.2f}% "
                  f"({d[x]['n_insider']} insider)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
