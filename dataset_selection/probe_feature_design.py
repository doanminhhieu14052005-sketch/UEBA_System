"""Sinh so lieu nen cho FEATURE-PLAN.md (buoc 5 — thiet ke dac trung).

Sau phep kiem diem yeu (buoc 3), cau hoi con lai truoc khi lam dac trung la:
"kenh nao dung duoc, va dung o DO PHAN GIAI nao thi khong ro ri?"

Script do sau nhom:

  1. DO PHAN GIAI  — bang chung trung tam. Cung mot kenh http, dac trung DEM GOP
     vo hai (lift ~1x) nhung dac trung PHAN GIAI TOI DANH TINH lo ngay
     (wikileaks.org precision 100%). Doi ten thanh placeholder KHONG cuu duoc:
     mo hinh khong doc chu, no chi can mot cot rieng cho pham tru do.
  2. RISK SET   — ★ burn-in doi mau so. 60 ngay lam viec dau cua moi user KHONG
     chua mot ngay duong nao, nen co "dang khoi dong" tuong duong nhan y=0.
     Bo han chung khoi tap danh gia => phai tinh lai nen VA tran persona.
  3. NOVELTY SUY GIAM — "ten mien moi" hiem dan theo tenure => can burn-in.
     Tinh theo TENURE NGAY LAM VIEC (bien thong nhat voi W5 va risk set).
  4. IQR = 0    — ★ do robust scaling co kha thi khong. Neu IQR = 0 thi
     (x - median)/(IQR + eps) bien mot don vi lech thanh diem cuc lon.
  5. ROLE SIZE  — quyet dinh min_peer_size va co can shrinkage khong.
  6. PC TAP TRUNG — 68% user chi dung dung 1 may => "PC moi" la su kien hiem.
  7. LDAP ON DINH — khong ai doi role/team/... => anh xa TINH la no-op an toan.
  9. EXT PHAN BO / EMAIL CO BAN — mat do cac kenh phu.

Chay:  python probe_feature_design.py     (~3 phut, phan IQR nang nhat)
Ra:    feature_design.json
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

import pandas as pd

PQ = Path(r"E:\VIN_SOC\Tasks\data\CERT-r4.2\parquet")
OUT = Path(__file__).with_name("feature_design.json")

CAM_DOMAIN = {"wikileaks.org", "www.refog.com"}
NGUONG_HIEM = 0.05        # domain duoc coi la "hiem trong role" neu <5% nguoi trong role tung ghe
BUCKET = [(0, 30), (30, 60), (60, 120), (120, 10**9)]
# ⚠️ PHAI khop `problem_def.json::chung.burn_in_danh_gia`. Doi mot ben ma quen ben kia
#    thi bang bang chung R1 o §2 se tinh tren MOT risk set khac voi risk set that.
BURN_IN = 90              # moc DANH GIA (= so_ngay_neo 60 + max_ngay_xu_huong 30)
SO_NGAY_NEO = 60          # vung neo tham chieu — KHONG tang theo BURN_IN
CUA_SO = 60               # cua so truot cho robust scaling (ngay lam viec)

COUNTS = ["n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
          "n_file", "n_email", "email_bytes", "n_attachments", "n_email_external",
          "n_http", "n_domain"]


def _http_user_day_domain() -> pd.DataFrame:
    """Cap (user, ngay, domain) phan biet — 9,0 trieu dong, vua du bo nho."""
    fr = []
    for p in sorted(glob.glob(str(PQ / "http" / "month=*" / "part.parquet"))):
        d = pd.read_parquet(p, columns=["ts", "user", "domain"])
        d["day"] = d["ts"].dt.normalize()
        fr.append(d[["user", "day", "domain"]].drop_duplicates())
    return pd.concat(fr, ignore_index=True)


def main() -> int:
    S: dict = {}

    pan_full = pd.read_parquet(PQ / "panel_full.parquet")
    lv = pan_full[pan_full["vang_mat"] == 0].sort_values(["user", "day"]).copy()
    lv["tenure"] = lv.groupby("user").cumcount()     # ★ BIEN THONG NHAT: so ngay LAM VIEC da qua

    # ---- 2. RISK SET: truoc va sau khi bo burn-in --------------------------
    def mo_ta(t: pd.DataFrame) -> dict:
        ins = t[t["la_insider"] == 1]
        return {"n_o": int(len(t)), "k": int(t["y_event"].sum()),
                "ty_le_nen": float(t["y_event"].mean()),
                "n_o_insider": int(len(ins)),
                "tran_persona": float(ins["y_event"].mean())}

    sau = lv[lv["tenure"] >= BURN_IN]
    sau120 = lv[lv["tenure"] >= 120]
    duong = lv[lv["y_event"] == 1]
    S["risk_set"] = {
        "burn_in": BURN_IN,
        "truoc": mo_ta(lv),
        "sau": mo_ta(sau),
        "n_o_bo": int(len(lv) - len(sau)),
        "ty_le_o_bo": float((len(lv) - len(sau)) / len(lv)),
        "n_duong_bo": int(lv["y_event"].sum() - sau["y_event"].sum()),
        "doi_chung_120": {**mo_ta(sau120),
                          "n_duong_bo": int(lv["y_event"].sum() - sau120["y_event"].sum())},
        "tenure_ngay_duong": {
            "min": int(duong["tenure"].min()), "p05": float(duong["tenure"].quantile(.05)),
            "trung_vi": float(duong["tenure"].median()), "max": int(duong["tenure"].max()),
            "n_duoi_120": int((duong["tenure"] < 120).sum())},
    }

    # tap danh gia CHINH THUC ke tu day = sau burn-in
    pan = sau[["user", "day", "y_event"]]
    K, N = int(pan["y_event"].sum()), len(pan)
    base = K / N

    d = _http_user_day_domain()
    S["domain_phan_biet"] = {
        "n_domain": int(d["domain"].nunique()),
        "n_cap_user_ngay_domain": int(len(d)),
    }

    # ---- lan dau moi user gap moi domain -> n_domain_moi theo ngay ----------
    first = (d.groupby(["user", "domain"], as_index=False)["day"].min()
               .rename(columns={"day": "lan_dau"}))
    m = d.merge(first, on=["user", "domain"])
    moi = (m[m["day"] == m["lan_dau"]].groupby(["user", "day"]).size()
             .rename("n_domain_moi").reset_index())

    # ---- 3. novelty suy giam theo TENURE NGAY LAM VIEC (bien thong nhat) ----
    nv = lv[["user", "day", "tenure", "y_event"]].merge(moi, on=["user", "day"], how="left")
    nv["n_domain_moi"] = nv["n_domain_moi"].fillna(0)
    S["novelty_theo_tenure"] = [
        {"dai": f"{lo+1}-{hi}" if hi < 10**8 else f">{lo}",
         "n_ngay": int(len(s)),
         "domain_moi_trung_binh": float(s["n_domain_moi"].mean()),
         "ty_le_ngay_co_domain_moi": float((s["n_domain_moi"] > 0).mean()),
         "ty_le_ngay_duong": float(s["y_event"].mean())}
        for lo, hi in BUCKET
        for s in [nv[(nv["tenure"] >= lo) & (nv["tenure"] < hi)]]
    ]

    # ---- 4a. IQR = 0 tren cua so truot CA NHAN -----------------------------
    # ⚠️ shift(1) PHAI lam theo tung user. Neu shift sau grouped-rolling thi gia tri
    #    cuoi cua user A tran sang o dau tien cua user B (995 o bi sai).
    g = lv.set_index(["user", "day"])
    _dev_user = set(pd.read_csv(Path(__file__).with_name("split_users.csv"))
                    .query("tap == 'dev'")["user"])
    iqr0, iqr0_dev = {}, {}
    for c in COUNTS:
        s = g[c].astype(float).groupby(level=0)
        q75 = s.rolling(CUA_SO, min_periods=30).quantile(.75).droplevel(0)
        q25 = s.rolling(CUA_SO, min_periods=30).quantile(.25).droplevel(0)
        q = (q75 - q25).groupby(level=0).shift(1)      # <- shift TRONG tung user
        q = q[q.notna()]
        iqr0[c] = float((q == 0).mean())
        qd = q[q.index.get_level_values(0).isin(_dev_user)]
        iqr0_dev[c] = float((qd == 0).mean())
    S["iqr_zero"] = {"cua_so": CUA_SO, "ty_le": iqr0,
                     "n_dac_trung_tren_50": int(sum(v > 0.5 for v in iqr0.values())),
                     "n_dac_trung": len(iqr0)}

    # ---- 4a-ter. CUNG PHEP DO NHUNG CHI TREN 600 USER DEV -------------------
    # ⚠️ Ly do ton tai (vong soat ro ri 2026-08-06). `iqr_zero` o tren tinh tren CA
    #    1.000 user, tuc ke ca 40% user cua locked test — trong khi `eps` ngay duoi da
    #    duoc loc ve dev tu P6 voi ly do ghi ro trong `g3_personal._eps`: *"eps fit tren
    #    ca 40% user cua test, dung dieu §12 cam"*. Cung lap luan do ap thang vao day.
    #
    #    `iqr_zero` KHONG di thang vao dac trung nao — no la can cu de con nguoi chia
    #    `CHE_DO_A` (4 cot robust-z) / `CHE_DO_B` (7 cot khong chia), va phan hoach do
    #    duoc HARDCODE trong `g3_personal.py`. Nen cau hoi dung khong phai "gia tri co
    #    doi khong" ma la "**PHAN HOACH co doi khong**".
    #
    #    Do luon ca hai va ghi ca hai — de lan soat sau khong phai tin vao mot lap luan.
    phan_hoach_giong = sorted(c for c, v in iqr0.items() if v > 0.5) == \
        sorted(c for c, v in iqr0_dev.items() if v > 0.5)
    _tren = min((v for v in iqr0_dev.values() if v > 0.5), default=float("nan"))
    _duoi = max((v for v in iqr0_dev.values() if v <= 0.5), default=float("nan"))
    S["iqr_zero_dev"] = {
        "cua_so": CUA_SO, "n_user_dev": len(_dev_user), "ty_le": iqr0_dev,
        "n_dac_trung_tren_50": int(sum(v > 0.5 for v in iqr0_dev.values())),
        "phan_hoach_giong_toan_bo": bool(phan_hoach_giong),
        "gan_nguong_nhat_tren": float(_tren), "gan_nguong_nhat_duoi": float(_duoi),
        "khoang_trong": float(_tren - _duoi),
    }

    # ---- 4a-bis. eps cua che do 🅐 — THAM SO DONG BANG, FIT CHI TREN DEV ----
    # ⚠️ Truoc P6, `g3_personal._eps` tinh eps NGAY TRONG `build()` bang phan vi 1% cua
    #    IQR khac 0 tren TOAN BO du lieu. Hai vi pham cung luc:
    #      (1) ro ri thoi gian — eps phu thuoc ca ngay > t; phep kiem cat/xao o P6 bat
    #          duoc qua `email_bytes` (rz doi o 19.490 o).
    #      (2) ro ri locked test — eps fit tren ca 40% user cua test, dung dieu §12 cam
    #          ("moi transform chi fit tren development") va la quy tac R3.
    #    Ba dac trung con lai KHONG lo ra vi eps cua chung roi dung vao 1,0 / 1,0 / 0,25
    #    — lo hong van y het, chi la khong nhin thay.
    # => Tinh mot lan o day tren DEV, dong bang vao JSON, `build()` chi doc.
    dev_user = set(pd.read_csv(Path(__file__).with_name("split_users.csv"))
                   .query("tap == 'dev'")["user"])
    che_do_a = ["email_bytes", "n_domain", "n_email_external", "n_attachments"]
    eps = {}
    for c in che_do_a:
        s = g[c].astype(float).groupby(level=0)
        q = ((s.rolling(CUA_SO, min_periods=30).quantile(.75).droplevel(0)
              - s.rolling(CUA_SO, min_periods=30).quantile(.25).droplevel(0))
             .groupby(level=0).shift(1))
        q = q[q.index.get_level_values(0).isin(dev_user) & q.notna()]
        khac0 = q[q > 0]
        eps[c] = float(khac0.quantile(.01)) if len(khac0) else 1.0
    S["eps_che_do_a"] = {
        "mo_ta": "phan vi 1% cua IQR khac 0, FIT CHI TREN DEVELOPMENT, dong bang",
        "n_user_dev": len(dev_user), "gia_tri": eps,
    }

    # ---- 4b. IQR = 0 cua NHOM DONG CAP (role, ngay) ------------------------
    ld_role = pd.read_parquet(PQ / "ldap.parquet", columns=["user_id", "role"]) \
                .drop_duplicates("user_id")
    lv["role"] = lv["user"].map(dict(zip(ld_role["user_id"], ld_role["role"])))
    rs = lv[lv["tenure"] >= BURN_IN]
    iqr0p = {}
    for c in COUNTS:
        gb = rs.groupby(["role", "day"])[c]
        n = gb.transform("size")
        q = gb.transform(lambda s: s.quantile(.75) - s.quantile(.25))
        ok = n >= 5                                    # chi xet nhom du 5 nguoi
        iqr0p[c] = float((q[ok] == 0).mean())
    # ⚠️ `m0` la SIEU THAM SO cua shrinkage (§6.3), khong phai so do. De o day vi
    #    `config.py` khong duoc hardcode so nao — va vi doi `m0` thi phai DUNG LAI ca
    #    nhom 4 (no vao `w = n/(n + m0)` cua ca 11 cot `pz_` + `trong_so_shrinkage`),
    #    khac han `min_peer_size` von chi doi mot cot `nhom_qua_nho`.
    S["shrinkage"] = {"m0": 5, "mo_ta": "w = n/(n + m0); chon tren DEV o P7, ablation {2,5,10}"}
    S["iqr_zero_peer"] = {"min_peer_size": 5, "ty_le": iqr0p,
                          "n_dac_trung_tren_50": int(sum(v > 0.5 for v in iqr0p.values())),
                          "n_dac_trung": len(iqr0p)}

    # ---- 4c. cua so baseline co nuot phai chinh cuoc tan cong khong? -------
    nhiem = {}
    for kb in (1, 2, 3):
        rows = []
        for u in lv.loc[(lv["kich_ban"] == kb) & (lv["y_event"] == 1), "user"].unique():
            h = lv[lv["user"] == u].reset_index(drop=True)
            pos = set(h.index[h["y_event"] == 1])
            rows += [len(pos & set(range(max(0, i - CUA_SO), i))) for i in sorted(pos)]
        r = pd.Series(rows)
        nhiem[str(kb)] = {"trung_binh": float(r.mean()), "trung_vi": float(r.median()),
                          "max": int(r.max()), "ty_le_nhiem_tren_10": float((r >= 10).mean())}
    S["nhiem_baseline"] = {"cua_so": CUA_SO, "theo_kich_ban": nhiem}

    # ---- 4d. n_events do kenh nao chi phoi? --------------------------------
    ev = ["n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
          "n_file", "n_email", "n_http"]
    tong = lv[ev].sum()
    S["n_events_thanh_phan"] = {k: float(v / tong.sum()) for k, v in tong.items()}

    # ---- 5. kich thuoc nhom role -------------------------------------------
    ld0 = pd.read_parquet(PQ / "ldap.parquet", columns=["user_id", "role"]).drop_duplicates("user_id")
    sz = ld0["role"].value_counts()
    S["role_size"] = {
        "n_role": int(len(sz)), "min": int(sz.min()), "p25": float(sz.quantile(.25)),
        "trung_vi": float(sz.median()), "p75": float(sz.quantile(.75)), "max": int(sz.max()),
        "nguong": {str(m): {"n_role": int((sz < m).sum()),
                            "n_user": int(sz[sz < m].sum()),
                            "ty_le_dan_so": float(sz[sz < m].sum() / sz.sum())}
                   for m in (2, 3, 5, 10)},
    }

    # ---- domain hiem trong nhom role ---------------------------------------
    ld = pd.read_parquet(PQ / "ldap.parquet",
                         columns=["user_id", "role", "team", "department",
                                  "functional_unit", "supervisor", "month"])
    role = dict(zip(ld["user_id"], ld["role"]))
    d["role"] = d["user"].map(role)
    n_role = pd.Series(role).value_counts()
    seen = d.groupby(["role", "domain"])["user"].nunique().rename("n_user").reset_index()
    seen["ty_le"] = seen["n_user"] / seen["role"].map(n_role)
    hiem = set(map(tuple, seen.loc[seen["ty_le"] < NGUONG_HIEM, ["role", "domain"]].values))
    d["hiem"] = [(r, dm) in hiem for r, dm in zip(d["role"], d["domain"])]
    n_hiem = (d[d["hiem"]].groupby(["user", "day"]).size()
                .rename("n_domain_hiem").reset_index())

    # ---- cac kenh khac ------------------------------------------------------
    f = pd.read_parquet(PQ / "file.parquet", columns=["ts", "user", "ext"])
    f["day"] = f["ts"].dt.normalize()
    S["ext_phan_bo"] = {k: int(v) for k, v in f["ext"].value_counts().items()}

    lg = pd.read_parquet(PQ / "logon.parquet", columns=["ts", "user", "pc", "activity"])
    lg = lg[lg["activity"] == "Logon"].copy()
    lg["day"] = lg["ts"].dt.normalize()
    dem_pc = lg.groupby(["user", "pc"]).size().rename("n").reset_index()
    pc_chinh = (dem_pc.sort_values("n", ascending=False).groupby("user").head(1)
                      .set_index("user")["pc"])
    lg["la_may_minh"] = lg["pc"] == lg["user"].map(pc_chinh)
    may_la = (lg[~lg["la_may_minh"]].groupby(["user", "day"]).size()
                .rename("n_logon_may_la").reset_index())

    # ---- 1. BANG DO PHAN GIAI ----------------------------------------------
    def cham(nhan: str, dang: str, g: pd.DataFrame, col: str) -> dict:
        t = pan.merge(g, on=["user", "day"], how="left")
        t[col] = t[col].fillna(0)
        ban = t[t[col] >= 1]
        p = float(ban["y_event"].mean()) if len(ban) else 0.0
        return {"dac_trung": nhan, "dang": dang, "n_o": int(len(ban)),
                "precision": p, "lift": p / base}

    wl = (d[d["domain"] == "wikileaks.org"].groupby(["user", "day"]).size()
            .rename("n").reset_index())
    bang = [
        cham("n_domain_moi >= 1", "dem gop", moi, "n_domain_moi"),
        cham(f"n_domain_hiem >= 1 (<{int(NGUONG_HIEM*100)}% nhom role)", "dem gop",
             n_hiem, "n_domain_hiem"),
        cham("domain == wikileaks.org", "phan giai danh tinh", wl, "n"),
    ]
    for e in ["doc", "exe"]:
        g = f[f["ext"] == e].groupby(["user", "day"]).size().rename("n").reset_index()
        bang.append(cham(f"ext = {e}", "phan giai danh tinh", g, "n"))
    bang.append(cham("logon vao may khong phai may chinh", "dem gop",
                     may_la, "n_logon_may_la"))
    S["do_phan_giai"] = {
        "k": K, "n_o_ngay_lam_viec": N, "ty_le_nen": base,
        # nguong cong R2 = tran persona TREN RISK SET CHINH THUC (sau burn-in)
        "nguong_cong_kiem": S["risk_set"]["sau"]["tran_persona"],
        "bang": bang,
    }

    # ---- 3. PC tap trung ----------------------------------------------------
    n_pc = lg.groupby("user")["pc"].nunique()
    ti_trong = dem_pc.sort_values("n", ascending=False).groupby("user").head(1) \
                     .set_index("user")["n"] / lg.groupby("user").size()
    S["pc_tap_trung"] = {
        "ty_le_user_chi_1_pc": float((n_pc == 1).mean()),
        "n_pc_min": int(n_pc.min()), "n_pc_trung_vi": float(n_pc.median()),
        "n_pc_max": int(n_pc.max()),
        "ti_trong_pc_chinh_trung_vi": float(ti_trong.median()),
        "ti_trong_pc_chinh_min": float(ti_trong.min()),
    }

    # ---- 4. LDAP on dinh ----------------------------------------------------
    nun = ld.groupby("user_id")[["role", "team", "department",
                                 "functional_unit", "supervisor"]].nunique()
    theo_thang = ld.groupby("month").size()
    S["ldap_on_dinh"] = {
        "n_user": int(ld["user_id"].nunique()),
        "n_thang": int(ld["month"].nunique()),
        "so_user_doi": {c: int((nun[c] > 1).sum()) for c in nun.columns},
        "dong_moi_thang_min": int(theo_thang.min()),
        "dong_moi_thang_max": int(theo_thang.max()),
        "n_role": int(ld["role"].nunique()),
    }

    # ---- 6. email co ban ----------------------------------------------------
    em = pd.read_parquet(PQ / "email.parquet", columns=["from_external", "attachments"])
    S["email_co_ban"] = {
        "ty_le_from_external": float(em["from_external"].mean()),
        "ty_le_co_dinh_kem": float((em["attachments"] > 0).mean()),
    }

    S["meta"] = {"nguon": str(PQ), "pandas": pd.__version__,
                 "nguong_hiem_role": NGUONG_HIEM}

    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"da ghi {OUT}")
    print(f"  k={K}, nen={base*100:.3f}%")
    for r in bang:
        print(f"  {r['dac_trung']:<45} {r['dang']:<20} "
              f"{r['n_o']:>7,} o  {r['precision']*100:6.2f}%  {r['lift']:6.1f}x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
