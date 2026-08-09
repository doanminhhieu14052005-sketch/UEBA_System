"""audit_r2.py — chay cong dieu tra R2 tren MOI nhom da dung, sinh audit_r2.json.

Cong R2 KHONG phai may phat hien ro ri. Mot dac trung hanh vi that hoan toan co the
vuot nguong — va do co the chinh la thu ta muon tim. Cot nao vuot thi vao dien DIEU TRA,
tra loi 5 cau hoi audit (FEATURE-PLAN.md §2), roi ghi ket qua vao tai lieu.

Moi phep do o day chay TREN DEVELOPMENT (k = 581, nguong = tran persona dev 7,76%) —
quy tac R3: moi quyet dinh dua tren nhan chi duoc dung dev.

Chay:  python features/audit_r2.py
Ra:    features/audit_r2.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                    # noqa: E402
from ueba.config import CFG, FEATURES, STORE     # noqa: E402
from ueba.leakage import quet_r2                 # noqa: E402
from ueba.metrics import (nhan_ngay_khoi_phat,   # noqa: E402
                          precision_at_k, precision_ngay_khoi_phat)

OUT = FEATURES / "audit_r2.json"


def _tach_nguoi_va_ngay(cot: str, dieu_kien) -> dict:
    """Tach "phat hien NGUOI" khoi "phat hien NGAY" cho mot dac trung bi gan co.

    Mot dac trung co the manh vi hai ly do rat khac nhau:
      - no chi ra dung NGUOI dang ngo   -> do la ro ri persona tra hinh
      - no chi ra dung NGAY xay ra      -> do la phat hien that

    Cach tach: gioi han vao nhom user co DAO DONG o kenh goc, roi do lift TRONG nhom do.
    """
    lv = panel.ngay_lam_viec()
    goc = cot.split("_", 2)[-1] if cot.startswith(("lech_mode_", "phan_vi_")) else \
        cot.replace("chua_tung_thay_", "")
    if goc not in lv.columns:
        return {}
    nu = lv.groupby("user")[goc].nunique()
    dao_dong = set(nu[nu > 1].index)

    dev = store.nap(["g1", "g3"], "dev")
    dev = dev[dev["user"].isin(dao_dong)]
    if not len(dev):
        return {}
    f = dieu_kien(dev[cot])
    nen_nhom = float(dev["y_event"].mean())
    return {
        "kenh_goc": goc,
        "n_user_dao_dong": int(dev["user"].nunique()),
        "nen_trong_nhom": nen_nhom,
        "lift_phat_hien_nguoi": nen_nhom / CFG.nen("dev"),
        "n_o_kich_hoat": int(f.sum()),
        "precision_trong_nhom": float(dev.loc[f, "y_event"].mean()) if f.any() else None,
        "lift_phat_hien_ngay": (float(dev.loc[f, "y_event"].mean()) / nen_nhom)
        if f.any() and nen_nhom else None,
    }


def _tach_trong_insider(dev: pd.DataFrame, cot: str) -> dict:
    """Tach NGUOI khoi NGAY theo cach dung duoc cho MOI cot, ke ca cot lien tuc.

    `_tach_nguoi_va_ngay` chi chay duoc voi cot co ten mang kenh goc (nhom 3). Nhom 5
    gop 7 kenh nen khong co "kenh goc" — can mot phep tach tong quat hon.

    Cach: chi giu ngay cua NHUNG NGUOI LA INSIDER. Trong tap do, danh tinh nguoi khong
    con phan biet duoc gi — moi user deu la insider. Nen precision con lai do dung mot
    thu: dac trung co chi ra DUNG NGAY hay khong.

        lift ~ 1   -> dac trung chi biet AI, khong biet KHI NAO  (ro ri persona tra hinh)
        lift >> 1  -> dac trung dinh vi duoc NGAY                (phat hien that)

    Day chinh la logic "tran persona" cua PROBLEM-DEFINITION §3 ap cho tung dac trung.
    """
    trong = dev[dev["la_insider"] == 1]
    k = int(trong["y_event"].sum())
    if k == 0 or len(trong) < k:
        return {}
    diem = trong[cot].astype(float).fillna(0).to_numpy()
    p = precision_at_k(diem, trong["y_event"].to_numpy(), k)
    nen = k / len(trong)
    return {
        "n_o_insider": int(len(trong)), "k_insider": k, "nen_insider": nen,
        "precision_trong_insider": p.ky_vong,
        "lift_dinh_vi_ngay": p.ky_vong / nen,
    }


def _khoi_phat(dev: pd.DataFrame, cot: str, huong_: str) -> dict:
    """Cot nay dinh vi duoc NGAY KHOI PHAT, hay chi an theo chuoi ngay dai cua kb2?

    Xem `metrics.precision_ngay_khoi_phat`. Ti so `precision / nen` doc thang duoc:
    lift ~ 1 nghia la cot chi bat duoc tan cong DANG DIEN RA.
    """
    x = dev[cot].astype(float).fillna(0).to_numpy()
    diem = {"cao": x, "thap": -x, "hai_phia": abs(x - float(pd.Series(x).median())),
            "-": x}[huong_]
    y = nhan_ngay_khoi_phat(dev)
    k = int(y.sum())
    p = precision_ngay_khoi_phat(dev, diem, k)
    nen = k / len(dev)
    return {"k_khoi_phat": k, "precision_khoi_phat": p.ky_vong,
            "lift_khoi_phat": p.ky_vong / nen}


def main() -> int:
    nhom = [p.stem for p in sorted(STORE.glob("g*.parquet"))]
    assert nhom, "chua dung nhom nao — chay build_features.py truoc"
    dev = store.nap(nhom, "dev")

    bang = quet_r2(dev, store.cot(nhom))
    gan_co = bang[bang["dieu_tra"]].copy()

    chi_tiet = []
    for _, r in gan_co.iterrows():
        c = r["cot"]
        dk = (lambda s: s == 1) if c.startswith("chua_tung_thay_") else \
             (lambda s: s.fillna(0) != 0)
        # precision cua chinh LUAT (khong phai xep hang) — dung hon cho dac trung nhi phan
        f = dk(dev[c])
        chi_tiet.append({
            "cot": c,
            "nhom": next(n for n in nhom if c in store.cot(n)),
            "precision_xep_hang": float(r["precision_ky_vong"]),
            # ⚠️ Khoang [bi quan, lac quan] KHONG phai trang tri. Do duoc o P6:
            #    `chua_tung_thay_n_device_connect` co 161.602 o dong hang o bien top-k,
            #    bien do 29,78 diem — tuc con so "14,38%" thuc chat la mot khoang rat rong.
            #    PROBLEM-DEFINITION §6 chot: so CHINH THUC la ban bi quan.
            "precision_bi_quan": float(r["precision_bi_quan"]),
            "precision_lac_quan": float(r["precision_lac_quan"]),
            "n_dong_hang": int(r["n_dong_hang"]),
            "lift_xep_hang": float(r["lift"]),
            "luat_n_o": int(f.sum()),
            "luat_precision": float(dev.loc[f, "y_event"].mean()) if f.any() else None,
            "tach": _tach_nguoi_va_ngay(c, dk),
            "tach_insider": _tach_trong_insider(dev, c),
            "khoi_phat": _khoi_phat(dev, c, r["huong"]),
        })

    S = {
        "tap": "dev", "k": CFG.k("dev"), "nguong": CFG.nguong_r2, "nen": CFG.nen("dev"),
        "n_cot_da_quet": int(len(bang)),
        "n_cot_gan_co": int(len(gan_co)),
        "cot_gan_co": chi_tiet,
        "manh_nhat_khong_gan_co": bang[~bang["dieu_tra"]].head(5)[
            ["cot", "precision_ky_vong", "lift"]].to_dict("records"),
        "nen_khoi_phat": float(nhan_ngay_khoi_phat(dev).sum() / len(dev)),
    }
    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"da quet {len(bang)} cot tren dev (k={CFG.k('dev')}, nguong={CFG.nguong_r2*100:.2f}%)")
    print(f"bi gan co DIEU TRA: {len(gan_co)}")
    for x in chi_tiet:
        t = x["tach"]
        ti = x["tach_insider"]
        print(f"  {x['cot']:<36} xep hang {x['precision_xep_hang']*100:6.2f}%"
              + (f"  | trong insider {ti['precision_trong_insider']*100:6.2f}%"
                 f"  lift ngay {ti['lift_dinh_vi_ngay']:5.2f}x" if ti else "")
              + f"  | khoi phat {x['khoi_phat']['precision_khoi_phat']*100:5.2f}%"
                f"  lift {x['khoi_phat']['lift_khoi_phat']:5.2f}x")
    print(f"da ghi {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
