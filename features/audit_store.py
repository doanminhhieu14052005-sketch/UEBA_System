"""audit_store.py — do FEATURE STORE DA DUNG (P1-P5), sinh store_summary.json.

Khac `audit_r2.py` o cho: audit_r2 tra loi *"cot nao manh bat thuong"*; file nay tra loi
*"cot nao SONG, cot nao CHET, cot nao TRUNG NHAU, cot nao thieu lich su"* — tuc nhung
phep do chi lam duoc SAU khi da co store, va deu la muc §13.2 cua FEATURE-PLAN.

⚠️ Ranh gioi R3: khong phep do nao o day dung de QUYET DINH giu/bo. Do phu, tuong quan,
NaN deu khong can nhan. Rieng bang ho first-seen co nhan — no la MO TA tren risk set,
cung kieu voi bang bang chung R1 o §2, va moi quyet dinh giu/bo van phai qua cong R2
tren dev (`audit_r2.py`).

P6 se nap lai ket qua nay trong `feature_audit.ipynb` chu khong tinh lai — mot nguon.

Chay:  python features/audit_store.py
Ra:    features/store_summary.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                          # noqa: E402
from ueba.config import CFG, COUNTS, STORE             # noqa: E402
from ueba.manifest import cot_cua_nhom, manifest       # noqa: E402

OUT = Path(__file__).resolve().parent / "store_summary.json"

NHOM = ["g1", "g2", "g3", "g4", "g5"]
NGUONG_CHET = 0.001      # < 0,1% o khac 0 -> coi la dac trung chet
NGUONG_SPEARMAN = 0.95   # §12: > 0,95 thi giu mot


# ---------------------------------------------------------------- A. kiem ke
def _ho(cot: list[str]) -> dict:
    """Gom cot theo TIEN TO ho — de bang kiem ke sinh tu du lieu, khong go tay."""
    tien_to = ["rz_truot", "rz_neo", "troi_dat", "scale_zero", "chua_tung_thay",
               "lech_mode", "phan_vi", "pz", "khac_mode_peer", "n_file",
               "ngay_ke_tu_lan_cuoi", "ewma_truot", "ewma_neo", "slope_truot", "slope_neo"]
    ra: dict[str, int] = {}
    for c in cot:
        t = next((p for p in tien_to if c.startswith(p + "_")), "khac")
        ra[t] = ra.get(t, 0) + 1
    return ra


def _kiem_ke() -> dict:
    m = manifest()
    m = m[m["nhom"].isin(NHOM)]
    return {
        "theo_nhom": {n: len(cot_cua_nhom(n)) for n in NHOM},
        "tong": int(sum(len(cot_cua_nhom(n)) for n in NHOM)),
        "tong_manifest": int(len(manifest())),
        "theo_huong": {k: int(v) for k, v in m["huong_bat_thuong"].value_counts().items()},
        "ho_cot": {n: _ho(cot_cua_nhom(n)) for n in NHOM},
        # nhom 3: che do 🅐 (co tan mat -> robust z) vs 🅑 (hang so -> khong chia)
        "g3_che_do": {
            "A_dac_trung": sorted(c[len("rz_truot_"):] for c in cot_cua_nhom("g3")
                                  if c.startswith("rz_truot_")),
            "B_dac_trung": sorted(c[len("phan_vi_"):] for c in cot_cua_nhom("g3")
                                  if c.startswith("phan_vi_")),
        },
    }


# ------------------------------------------------------------ B. do phu / NaN
def _do_phu(rs: pd.DataFrame) -> dict:
    cot = [c for n in NHOM for c in cot_cua_nhom(n)]
    nhom_cua = {c: n for n in NHOM for c in cot_cua_nhom(n)}
    n = len(rs)

    hang = []
    for c in cot:
        s = rs[c]
        v = s.to_numpy(dtype="float64", na_value=np.nan)
        hang.append({
            "cot": c, "nhom": nhom_cua[c],
            "ty_le_khac_0": float(np.nansum(v != 0) / n),
            "ty_le_nan": float(np.isnan(v).mean()),
            "n_gia_tri_phan_biet": int(s.nunique(dropna=True)),
        })
    b = pd.DataFrame(hang)
    chet = b[b["ty_le_khac_0"] < NGUONG_CHET]
    hang_so = b[b["n_gia_tri_phan_biet"] <= 1]
    return {
        "n_o_risk_set": n,
        "nguong_chet": NGUONG_CHET,
        "n_cot_chet": int(len(chet)),
        "cot_chet": chet[["cot", "nhom", "ty_le_khac_0"]].to_dict("records"),
        "n_cot_hang_so": int(len(hang_so)),
        "phu_thap_nhat": b.nsmallest(8, "ty_le_khac_0")[
            ["cot", "nhom", "ty_le_khac_0"]].to_dict("records"),
        "phu_theo_nhom": {
            n: float(b.loc[b["nhom"] == n, "ty_le_khac_0"].median()) for n in NHOM},
    }


def _thieu_lich_su(rs: pd.DataFrame) -> dict:
    """NaN = "chua du lich su". Cau hoi quan trong: co MAT ngay duong nao khong.

    ⚠️ `n_o_duong_mat` cua tung nhom KHONG CONG DUOC VOI NHAU — cac tap o chong len nhau.
    Do duoc: g1 mat 2 o, g2 mat 36 o, nhung HOP chi la 36 vi ca 2 o cua g1 deu nam trong
    36 o cua g2. Ban dau toi ghi 38 vao §13.4.7 bang cach cong tay — dung loai loi ma
    nguyen tac "khong so nao go tay" sinh ra de chan. Vi vay `n_o_duong_thieu_hop` duoc
    tinh o day chu khong suy ra tu bang.
    """
    duong = rs["y_event"] == 1
    ra = {}
    for n in NHOM:
        cot = cot_cua_nhom(n)
        v = rs[cot]
        ra[n] = {
            "ty_le_nan_trung_binh": float(v.isna().to_numpy().mean()),
            "ty_le_nan_cao_nhat": float(v.isna().mean().max()),
            "cot_nan_cao_nhat": str(v.isna().mean().idxmax()),
            "n_o_duong_mat": int(v[duong].isna().any(axis=1).sum()),
        }
    moi_cot = [c for n in NHOM for c in cot_cua_nhom(n)]
    ra["hop"] = {
        "n_o_duong_thieu": int(rs.loc[duong, moi_cot].isna().any(axis=1).sum()),
        "n_o_thieu": int(rs[moi_cot].isna().any(axis=1).sum()),
        "chong_lan_g1_g2": int((rs.loc[duong, cot_cua_nhom("g1")].isna().any(axis=1)
                                & rs.loc[duong, cot_cua_nhom("g2")].isna().any(axis=1)).sum()),
    }
    return ra


# -------------------------------------------------------- C. leave-one-out P4
def _loo_theo_kich_thuoc() -> dict:
    """Cong kiem P4: LOO khac non-LOO bao nhieu, va co GIAM DAN theo kich thuoc nhom khong.

    p_LOO = (r_tb - 1)/(n - 1)   vs   p_non = r_tb/n
    """
    lv = panel.ngay_lam_viec().sort_values(["user", "day"]).copy()
    lv["role"] = lv["user"].map(panel.role_tinh())

    ra = {}
    for c in ("n_device_connect", "n_http"):
        g = lv.groupby(["role", "day"])[c]
        n = g.transform("size")
        r = g.rank(method="average")
        loo = ((r - 1) / (n - 1)).where(n > 1)
        non = r / n
        m = loo.notna()
        dai = []
        for lo, hi, lab in [(1, 4, "1-4"), (5, 9, "5-9"), (10, 49, "10-49"),
                            (50, 10 ** 9, ">=50")]:
            k = m & (n - 1 >= lo) & (n - 1 <= hi)
            dai.append({"n_dong_nghiep": lab, "n_o": int(k.sum()),
                        "lech_tuyet_doi_tb": float((loo[k] - non[k]).abs().mean())})
        ra[c] = {"ty_le_o_khac": float((loo[m] != non[m]).mean()), "theo_dai": dai}

    # ⚠️ Chenh lech LOO KHONG phu thuoc kenh — chung minh duoc:
    #   Σ|r - n| = n² - Σr = n² - n(n+1)/2 = n(n-1)/2  (Σ thu hang trung binh luon
    #   bang n(n+1)/2 du co bao nhieu o hoa), chia cho n(n-1) roi lay trung binh n o
    #   -> trung binh |p_LOO - p_non| trong mot nhom co n nguoi = 1/(2n) DUNG BANG.
    g = lv.groupby(["role", "day"])["n_http"]
    n = g.transform("size")
    loo = ((g.rank(method="average") - 1) / (n - 1)).where(n > 1)
    non = g.rank(method="average") / n
    m = loo.notna()
    tb = (loo[m] - non[m]).abs().groupby(n[m]).mean()
    ra["cong_thuc"] = {
        "phat_bieu": "trung binh |p_LOO - p_non| trong nhom n nguoi = 1/(2n)",
        "lech_toi_da_so_voi_1_tren_2n": float((tb - 1 / (2 * tb.index.to_numpy())).abs().max()),
        "giong_nhau_moi_kenh": bool(np.allclose(
            *[((lv.groupby(["role", "day"])[c].rank(method="average") - 1) / (n - 1)
               - lv.groupby(["role", "day"])[c].rank(method="average") / n)[m].abs().mean()
              for c in ("n_http", "email_bytes")], atol=1e-12)),
    }

    kt = lv.groupby(["role", "day"]).size()
    ra["kich_thuoc_nhom"] = {
        "p25": float(kt.quantile(.25)), "trung_vi": float(kt.median()),
        "p75": float(kt.quantile(.75)), "max": int(kt.max()),
        "ty_le_o_nhom_duoi_min_peer": float((kt.reindex(
            lv.set_index(["role", "day"]).index) < CFG.min_peer_size).mean()),
    }
    return ra


# --------------------------------------------------------- D. ba ho first-seen
def _ho_first_seen(rs: pd.DataFrame) -> dict:
    """Ba ho co thuc su khac nhau khong — hay ho cua so chi la ban sao cua toan doi?

    ⚠️ MO TA tren risk set (nen 0,3568%), cung kieu voi bang §2. KHONG dung de chon.
    """
    nen = float(rs["y_event"].mean())
    luat = {
        "toan doi": ["n_domain_moi", "n_pc_moi", "n_nguoi_nhan_moi"],
        "cua so 60": ["n_domain_vang_60", "n_pc_vang_60", "n_nguoi_nhan_vang_60"],
        "gio giac": ["som_hon_p05_60ngay", "muon_hon_p95_60ngay"],
    }
    bang = []
    for ho, cot in luat.items():
        for c in cot:
            f = rs[c].fillna(0) >= 1
            bang.append({
                "ho": ho, "cot": c, "n_o": int(f.sum()),
                "ty_le_o": float(f.mean()),
                "precision": float(rs.loc[f, "y_event"].mean()) if f.any() else None,
                "lift": float(rs.loc[f, "y_event"].mean()) / nen if f.any() else None,
            })

    # trung lap giua hai ho: ngay co domain moi va ngay co domain vang co trung nhau khong
    a, b = rs["n_domain_moi"] >= 1, rs["n_domain_vang_60"] >= 1
    kc = rs["ngay_ke_tu_lan_cuoi_domain"]
    return {
        "nen": nen, "bang": bang,
        "chong_lan_domain": {
            "n_moi": int(a.sum()), "n_vang": int(b.sum()),
            "n_ca_hai": int((a & b).sum()),
            "jaccard": float((a & b).sum() / (a | b).sum()),
        },
        "khoang_cach_domain": {
            "ty_le_nan": float(kc.isna().mean()),
            "trung_vi": float(kc.median()), "p95": float(kc.quantile(.95)),
            "max": float(kc.max()),
        },
    }


# ------------------------------------------------------------ E. du thua §12
def _du_thua(rs: pd.DataFrame) -> dict:
    """Spearman > 0,95 -> §12 noi giu mot. Do TRUOC de biet phai bo bao nhieu."""
    cot = [c for n in NHOM for c in cot_cua_nhom(n)]
    X = rs[cot].astype("float64").fillna(0)
    X = X.loc[:, X.nunique() > 1]
    R = X.rank().corr()          # Spearman = Pearson tren thu hang
    A = R.to_numpy()
    np.fill_diagonal(A, 0.0)
    iu = np.triu_indices(len(A), 1)
    manh = [(R.columns[i], R.columns[j], float(A[i, j]))
            for i, j in zip(*iu) if abs(A[i, j]) >= NGUONG_SPEARMAN]
    manh.sort(key=lambda t: -abs(t[2]))
    return {
        "nguong": NGUONG_SPEARMAN,
        "n_cot_do": int(len(R.columns)),
        "n_cap_vuot_nguong": len(manh),
        "cap": [{"a": a, "b": b, "r": r} for a, b, r in manh[:20]],
    }


# ------------------------------------------------- F. tom tat cong R2 theo nhom
def _r2_theo_nhom() -> dict:
    p = Path(__file__).resolve().parent / "audit_r2.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    dem = {n: 0 for n in NHOM}
    for x in d["cot_gan_co"]:
        dem[x["nhom"]] = dem.get(x["nhom"], 0) + 1
    return {
        "n_cot_da_quet": d["n_cot_da_quet"], "n_cot_gan_co": d["n_cot_gan_co"],
        "theo_nhom": {n: {"n_cot": len(cot_cua_nhom(n)), "n_gan_co": dem[n],
                          "ty_le_gan_co": dem[n] / len(cot_cua_nhom(n))} for n in NHOM},
        "manh_nhat_khong_gan_co": d["manh_nhat_khong_gan_co"],
    }


def main() -> int:
    thieu = [n for n in NHOM if not (STORE / f"{n}.parquet").exists()]
    assert not thieu, f"chua dung {thieu} — chay build_features.py truoc"

    rs = store.nap(NHOM)
    assert len(rs) == CFG.n_o("toan_bo"), (len(rs), CFG.n_o("toan_bo"))

    S = {
        "kiem_ke": _kiem_ke(),
        "do_phu": _do_phu(rs),
        "thieu_lich_su": _thieu_lich_su(rs),
        "leave_one_out": _loo_theo_kich_thuoc(),
        "first_seen": _ho_first_seen(rs),
        "du_thua": _du_thua(rs),
        "r2_theo_nhom": _r2_theo_nhom(),
    }
    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")

    k = S["kiem_ke"]
    print(f"kiem ke: {k['theo_nhom']} = {k['tong']} cot")
    print(f"do phu: {S['do_phu']['n_cot_chet']} cot chet (<{NGUONG_CHET:.1%} o khac 0), "
          f"{S['do_phu']['n_cot_hang_so']} cot hang so")
    print(f"du thua: {S['du_thua']['n_cap_vuot_nguong']} cap Spearman >= {NGUONG_SPEARMAN}")
    for n, v in S["thieu_lich_su"].items():
        if n == "hop":
            print(f"  HOP: {v['n_o_duong_thieu']} o duong thieu "
                  f"(chong lan g1/g2: {v['chong_lan_g1_g2']}) — KHONG cong tung nhom")
            continue
        print(f"  {n}: NaN tb {v['ty_le_nan_trung_binh']*100:5.2f}%  "
              f"cao nhat {v['ty_le_nan_cao_nhat']*100:5.2f}% ({v['cot_nan_cao_nhat']})  "
              f"o duong mat {v['n_o_duong_mat']}")
    print(f"da ghi {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
