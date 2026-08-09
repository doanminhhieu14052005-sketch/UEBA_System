"""feature_summary.py — gop moi phep do cua buoc 5 thanh MOT tep, dung cho §13.2.

FEATURE-PLAN §13.2 doi sau chi so. Bon chi so dau da co san o cac JSON truoc do; hai chi
so cuoi chua ai do, nen tinh o day:

    do phu (% o khac 0)                 -> store_summary.json      §13.4.3
    % o IQR = 0 ca nhan VA peer         -> feature_design.json     §5.1 · §6.2
    tuong quan Spearman                 -> store_summary.json      §13.4.6
    precision@581 hai huong tren dev    -> audit_r2.json           §2
    ★ so o dong hang o bien top-k       -> TINH O DAY
    ★ phan vi cuc tri sau winsorize     -> TINH O DAY

Hai chi so moi tra loi hai cau khac nhau:

  DONG HANG   Voi dac trung roi rac, hang nghin o co the cung diem o dung bien top-k, va
              thu tu giua chung la TUY TIEN. Da do o P0: `n_device_connect` co 5.749 o hoa
              tranh cac suat cuoi -> bien do precision 0,41 diem. Cot nao hoa nhieu thi
              con so precision cua no phai doc dang KHOANG, khong duoc lam tron thanh mot
              so (`metrics.PrecisionK.mot_so_duy_nhat`).

  CUC TRI     `rz_*` bi winsorize ve [-10, 10]. Neu mot ti le lon o nam DUNG o bien thi
              phep winsorize dang che mat thong tin — hoac te hon, dang bien mot phep chia
              gan-0 thanh "tin hieu manh" o dung 10,0. Do la ly do §5.1 chia hai che do.

Chay:  python features/feature_summary.py
Ra:    features/feature_summary.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import store                              # noqa: E402
from ueba.config import CFG, DS, FEATURES           # noqa: E402
from ueba.manifest import huong, manifest           # noqa: E402
from ueba.metrics import precision_at_k             # noqa: E402
from ueba.preprocess import TienXuLy                # noqa: E402

OUT = FEATURES / "feature_summary.json"
NHOM = ["g1", "g2", "g3", "g4", "g5"]
BIEN_WINSORIZE = 10.0


def _dong_hang(dev: pd.DataFrame, cot: list[str]) -> dict:
    """So o dong hang o bien top-k va bien do precision keo theo (§13.2, quy tac pha hoa)."""
    k = CFG.k("dev")
    hang = []
    for c in cot:
        h = huong(c)
        if h == "-":
            continue
        x = dev[c].astype(float).fillna(0).to_numpy()
        diem = {"cao": x, "thap": -x, "hai_phia": np.abs(x - np.nanmedian(x))}[h]
        p = precision_at_k(diem, dev["y_event"].to_numpy(), k)
        hang.append({"cot": c, "n_dong_hang": p.n_dong_hang, "bien_do": p.bien_do,
                     "mot_so_duy_nhat": p.mot_so_duy_nhat})
    b = pd.DataFrame(hang)
    return {
        "k": k,
        "n_cot_phai_bao_cao_dang_khoang": int((~b["mot_so_duy_nhat"]).sum()),
        "n_cot": int(len(b)),
        "bien_do_lon_nhat": b.nlargest(8, "bien_do")[
            ["cot", "n_dong_hang", "bien_do"]].to_dict("records"),
    }


def _cuc_tri(rs: pd.DataFrame) -> dict:
    """Ti le o nam DUNG o bien winsorize [-10, 10] cua cac cot `rz_*`."""
    rz = [c for c in store.cot(NHOM) if c.startswith(("rz_truot_", "rz_neo_"))]
    hang = []
    for c in rz:
        v = rs[c].to_numpy(dtype="float64")
        v = v[~np.isnan(v)]
        hang.append({
            "cot": c,
            "ty_le_cham_bien": float((np.abs(v) >= BIEN_WINSORIZE - 1e-9).mean()),
            "ty_le_bang_0": float((v == 0).mean()),
            "p999": float(np.percentile(np.abs(v), 99.9)),
        })
    b = pd.DataFrame(hang)
    return {
        "bien": BIEN_WINSORIZE, "n_cot_rz": len(rz),
        "ty_le_cham_bien_lon_nhat": float(b["ty_le_cham_bien"].max()),
        "cot_cham_bien_nhieu_nhat": str(b.loc[b["ty_le_cham_bien"].idxmax(), "cot"]),
        "bang": b.to_dict("records"),
    }


def _nhanh_onset(cot: list[str]) -> dict:
    """★ ĐĂNG KÝ TRƯỚC nhánh onset-only — mẫu số đóng băng NGAY, chạy ở P10 (§11b).

    Nhanh nay ton tai vi mot ly do duy nhat: moc danh gia 90 duoc chon theo CAU TRUC
    (`so_ngay_neo 60 + max_ngay_xu_huong 30`), va cau truc do bi dat ra boi chinh cac cot
    xu huong. Bo cac cot do di thi rang buoc bien mat va moc lui ve 60 — them **29.444** o
    danh gia, trong do co the co ngay khoi phat som ma nhanh chinh khong bao gio thay.

    ⚠️ Do o day, TRUOC khi chay, chinh la de con so khong the duoc chon sau khi nhin ket
    qua. Moi mau so cua nhanh nay (n_o, k, nen, tran persona) deu la ham cua panel + split
    + moc 60 — khong ham nao trong so do can den diem mo hinh.
    """
    from ueba import panel
    from ueba.metrics import nhan_ngay_khoi_phat, precision_at_k
    from ueba.split import gan_tap

    moc = CFG.so_ngay_neo
    lv = panel.ngay_lam_viec()
    rs = gan_tap(lv[lv["tenure"] >= moc].copy())

    bo = sorted(c for c in cot if c.startswith(("ewma_", "slope_")))
    ra: dict = {
        "moc_danh_gia": moc, "moc_nhanh_chinh": CFG.burn_in_danh_gia,
        "cot_bi_bo": bo, "n_cot_bi_bo": len(bo),
        "n_cot_store_con_lai": len(cot) - len(bo),
        "theo_tap": {},
    }
    for tap in ("toan_bo", "dev", "test"):
        t = rs if tap == "toan_bo" else rs[rs["tap"] == tap]
        y = t["y_event"].to_numpy()
        k = int(y.sum())
        kp = nhan_ngay_khoi_phat(t)
        ra["theo_tap"][tap] = {
            "n_o": len(t), "k": k, "nen": float(y.mean()),
            "tran_persona": float(precision_at_k(
                t["la_insider"].astype(float).to_numpy(), y, k).ky_vong),
            "k_khoi_phat": int(kp.sum()), "nen_khoi_phat": float(kp.mean()),
            "chenh_o_so_voi_nhanh_chinh": len(t) - CFG.n_o(tap),
            "chenh_k_so_voi_nhanh_chinh": k - CFG.k(tap),
        }
    return ra


def main() -> int:
    dev = store.nap(NHOM, "dev")
    rs = store.nap(NHOM)
    cot = store.cot(NHOM)

    def doc(p: Path) -> dict:
        assert p.exists(), f"thieu {p} — chay script sinh ra no truoc"
        return json.loads(p.read_text(encoding="utf-8"))

    tk = doc(DS / "feature_design.json")
    txl = TienXuLy.doc()

    S = {
        "nguon": {
            "thiet_ke": "dataset_selection/feature_design.json",
            "cong_r2": "features/audit_r2.json",
            "kiem_ke_store": "features/store_summary.json",
            "tien_xu_ly": "features/tien_xu_ly.json",
        },
        "mau_so": {"feature_store": 464_687, "ngay_lam_viec": 330_452,
                   "risk_set": CFG.n_o("toan_bo"), "dev": CFG.n_o("dev"),
                   "test": CFG.n_o("test")},
        "kiem_ke": doc(FEATURES / "store_summary.json")["kiem_ke"],
        "do_phu": doc(FEATURES / "store_summary.json")["do_phu"],
        "iqr_zero_ca_nhan": tk["iqr_zero"],
        "iqr_zero_peer": tk["iqr_zero_peer"],
        "du_thua": doc(FEATURES / "store_summary.json")["du_thua"],
        "cong_r2": {k: doc(FEATURES / "audit_r2.json")[k]
                    for k in ("n_cot_da_quet", "n_cot_gan_co", "k", "nguong", "nen",
                              "nen_khoi_phat", "manh_nhat_khong_gan_co")},
        "dong_hang": _dong_hang(dev, cot),
        "cuc_tri_winsorize": _cuc_tri(rs),
        "tien_xu_ly": {
            "n_cot_vao": len(cot), "n_cot_ra": len(txl.cot),
            "n_cot_chet": len(txl.cot_chet), "n_cap_bi_loai": len(txl.cap_bi_loai),
            "n_log1p": len(txl.log1p), "n_khong_scale": len(txl.khong_scale),
        },
        "nhanh_onset": _nhanh_onset(cot),
    }
    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")

    d = S["dong_hang"]
    print(f"dong hang: {d['n_cot_phai_bao_cao_dang_khoang']}/{d['n_cot']} cot phai bao cao "
          f"precision DANG KHOANG (bien do >= 0,1 diem)")
    c = S["cuc_tri_winsorize"]
    print(f"cuc tri: cham bien +-{c['bien']:.0f} nhieu nhat o {c['cot_cham_bien_nhieu_nhat']} "
          f"({c['ty_le_cham_bien_lon_nhat']*100:.4f}%)")
    t = S["tien_xu_ly"]
    print(f"tien xu ly: {t['n_cot_vao']} -> {t['n_cot_ra']} cot")
    print(f"da ghi {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
