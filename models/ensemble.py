"""ensemble.py — CLI cua P8 (buoc 7): ensemble + risk score.

    conda activate tf-gpu
    cd E:\\VIN_SOC\\Tasks\\phase2-ueba

    python models/ensemble.py --dang-ky            # ghi cau hinh + MOC NGAY, khoa bang chuoi bam
    python models/ensemble.py --phep backtest      # P8a — nguong ONLINE (~50 phut GPU)
    python models/ensemble.py --phep chinh         # P8b+c — cau hinh da dong bang
    python models/ensemble.py --phep rui_ro        # P8d — hai score + hang doi theo NGAY
    python models/ensemble.py                      # tat ca, theo thu tu

⚠️ ⚠️ `--dang-ky` PHAI chay TRUOC lan chay dau tien va truoc khi nhin bat ky ket qua nao.
   `dang_ky_p8.json` mot minh chua du: thay ket qua roi van sua JSON va bam lai duoc. Nen moi
   lan dang ky con duoc noi them vao `dang_ky_lich_su.jsonl` — moi dong mang `hash_truoc`
   tao thanh CHUOI BAM. Sua mot dong cu se lam DUT chuoi va bi phat hien.

⚠️ Cau hinh chinh la XAC NHAN; moi thu khac la sensitivity va KHONG duoc thay no sau khi
   thay nhan. Ly do o §P8c: goi ba phep gop la "khong giam sat" chi dung o tang CONG THUC —
   viec CHON giua chung bang `p@k`/onset la dung nhan, va chon tren toan bo 42 insider roi
   chay OOF tren CUNG 42 insider thi OOF mat tinh doc lap o tang meta.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                            # pragma: no cover
        pass

from ueba import danh_gia, hop_nhat, phan_chung, store        # noqa: E402
from ueba.config import CFG                                    # noqa: E402
from ueba.metrics import (bootstrap_cap_theo_user,  # noqa: E402
                          bootstrap_theo_user, khoang_wilson,
                          nhan_ngay_khoi_phat, precision_at_k,
                          precision_ngay_khoi_phat)
from ueba.models.co_ban import dau_van_tay, thu_hang_giua      # noqa: E402
from ueba.preprocess import TienXuLy                           # noqa: E402

RA = Path(__file__).resolve().parent / "ket_qua"
DANG_KY = RA / "dang_ky_p8.json"
LICH_SU = RA / "dang_ky_lich_su.jsonl"
OUT = RA / "ensemble.json"
CK = RA / "diem" / "p8__oof_ensemble.npz"   # checkpoint 3 vector OOF (62 phut GPU)

# ------------------------------------------------------ CAU HINH CHINH, DONG BANG
CHINH = {
    "thanh_phan": ["copula", "vae"],
    "vae_seed": [1, 2, 3, 4, 5],
    "vae_epochs": 1000,
    "nhanh": ["g3", "g5"],
    "ma_tran": "nghiem_ngat",
    "gop": "F1",
    "rui_ro": {"dang": "R3", "W": 7, "gamma": 0.8, "phan_vi_q": 0.90},
    "pre_roll_ngay": 14,
    "backtest": {"f0": 0.45, "n_calib": 60, "n_test": 40, "cooldown_ngay": 7},
    "ngan_sach_chinh_alert_moi_ngay": 5,
    "oof": {"n_fold": 5, "n_lap": 1},
    "guardrail": {
        "onset_toi_thieu_tren_42": 8, "incident_toi_thieu_tren_42": 41,
        "macro_toi_thieu": 0.650, "kb_giam_toi_da_diem": 10.0,
        "top5_toi_da": 0.12, "lift_role_toi_da": 2.0,
    },
    "sensitivity_khong_duoc_thay_chinh": [
        "F2", "F3", "R1", "R2", "R4", "W=14", "cooldown", "greedy_8_mo_hinh",
        "ngan_sach 2/10/20",
    ],
}


# ══════════════════════════════════════ PHU LUC DANG KY P8b — VONG THAM DO
#
# ⚠️ Day la mot DANG KY MOI noi vao chuoi bam, KHONG phai ban sua cua `dang_ky_p8.json`.
#    Sua nguoc dang ky cu roi coi la cung mot thi nghiem la cach xoa dau vet cua viec doi
#    gia thuyet sau khi thay ket qua.
#
# Sau quyet dinh duoi day duoc khoa BANG SO truoc khi chay, vi moi cai deu tung la mot
# "khoang tu do" ma nguoi lam co the vo tinh dung de tim mot con so dep.

DANG_KY_P8B = {
    "ly_do": "P8 cho ket qua AM (CI chenh lech chua 0). Kiem mot gia thuyet cau truc: "
             "ensemble ghep copula+vae CUNG tren ma tran `goc`, bo qua truc `rank` ma "
             "MODEL-PLAN §3.4 do duoc la 'doi LOAI tin hieu'. Day la GIA THUYET, khong "
             "phai nguyen nhan da chung minh — xem ENSEMBLE-PLAN §6.8 cho 4 cach giai "
             "thich khac chua loai tru.",

    # ── 1.7 khong gian ung vien ────────────────────────────────────────────
    "ung_vien": {
        "dinh_danh": ["mo_hinh", "ma_tran", "nhanh", "bien_doi_diem", "contamination"],
        "mo_hinh": ["copula", "ecod", "hbos", "pca", "knn", "lof", "iforest"],
        "ma_tran": ["goc", "rank"],
        "nhanh": ["ca_nhan", "day_du"],
        "bien_doi_diem": ["tho", "khoi_phat"],
        "contamination": [1],
        "n_cau_hinh_logic": 7 * 2 * 2 * 2,
        # tho va khoi_phat DUNG CHUNG mot lan fit -> so lan fit that it hon nhieu
        "n_cau_hinh_fit": (6 + 5) * 2 * 2,      # 6 tat dinh + iforest 5 seed
        "iforest_n_seed": 5,
        "vae_mien_cong_1": True,
        "vae_ly_do_mien": "do on dinh cua VAE da do bang 5 SEED o §6.7 — phep manh hon "
                          "cong ①. Khong phai de tiet kiem thoi gian.",
        "iforest_ly_do_dua_lai": "loai IForest vi 'ngau nhien' la ly do KHONG dung duoc "
                                 "khi ensemble hien tai dang dung VAE cung ngau nhien; "
                                 "va IForest chi ton ~1,9s/luot. Cong se tu quyet.",
    },

    # ── 1.4 thu tu phep bien doi — nam chieu dinh danh CHUA DU ─────────────
    "thu_tu_bien_doi": [
        "TienXuLy.fit(FIT) / .ap_dung(.)",
        "MaTranThuHang.fit(FIT) / .ap_dung(.)   [chi khi ma_tran = rank]",
        "detector.fit(FIT) / .diem(.)           [raw score]",
        "diem_khoi_phat(.)                      [chi khi bien_doi_diem = khoi_phat]",
        "thu_hang_giua(., moc = tham chieu QUA KHU)",
        "trung binh PHAN VI qua cac seed        [mo hinh ngau nhien]",
        "gop F1",
    ],
    "thu_tu_ghi_chu": {
        "trung_khit_P7": "bon buoc dau trung khit `models/train.py` cua P7 nen moi cau "
                         "hinh P7 van tai lap duoc; hai buoc cuoi la phan them cua P8.",
        "gop_seed": "phan vi TUNG seed roi moi trung binh — KHONG trung binh raw score. "
                    "`hop_nhat.gop_seed` da lam dung; IForest dung lai y het.",
        "rolling_median_khoi_phat": "KHONG can dong bang trong FIT: no nhan qua theo cau "
                                    "tao (shift(1) trong tung user) nen duoc dung moi ngay "
                                    "DA XAY RA truoc t, ke ca CALIB hay TEST truoc do. "
                                    "CHI `nen_dan_so` moi phai dong bang tu FIT.",
    },

    # ── 1.x nguong CONG ① — phai nam trong dang ky, khong phai default cua ham ─
    # ⚠️ De trong code thi sua duoc ma hash dang ky KHONG doi — tuc mot khoang tu do
    #    khong bi ghi lai. Truyen tu JSON vao ham.
    "cong_hop_le_on_dinh": {
        "spearman_bootstrap_min": 0.90,
        "jaccard_thoi_gian_min": 0.30,
        "ty_le_phan_biet_min": 0.01,
        "top5_max": 0.25,
    },

    # ── 1.6 thuat toan chon doi tac — tat dinh, khong con khoang tu do ─────
    "chon_doi_tac": {
        "bao_hoa_loai_bo": {"spearman_lon_hon": 0.95, "jaccard_lon_hon": 0.60,
                            "o_ca_ba_ngan_sach": [2, 5, 10]},
        "bao_hoa_ghi_chu": "`rho > 0,95` MOT MINH khong du — hai mo hinh rho = 0,97 van co "
                           "the bat dong o 1% diem cao nhat, dung co che da tao ra "
                           "0,9258 (toan bo) vs 0,3010 (ngay duong) o §6.8.",
        "thu_tu_chon": [
            "J_k tai ngan sach 5 alert/ngay voi copula THAP NHAT",
            "hoa -> worst-case J_k qua 2/5/10 thap nhat",
            "hoa -> Spearman toan bo thap nhat",
            "hoa -> thu tu chu cai cua candidate_id (de tai lap)",
        ],
        "X2_phai_khac_ho_thuat_toan_X1": True,
        "do_bo_sung_bo_ba": "D(X) = max( J_k(X, copula), J_k(X, vae) ) — X khac copula "
                            "nhung gan trung vae thi them vao bo ba khong mua duoc gi.",
    },

    # ── 1.2 ung vien chinh chot TRUOC, khong phu thuoc ket qua ────────────
    "ung_vien_chinh": "copula + X1",
    "ung_vien_chinh_ly_do": "quy tac CO DINH thay vi dieu kien: GD3 la phep do CO NHAN, "
                            "de no quyet dinh ung vien chinh se dua label-dependence vao "
                            "chinh thiet ke. `copula + X` cung la ban DON GIAN hon.",
    "sensitivity": ["copula + vae + X1", "copula + X2", "4 dong ablation"],

    # ── 1.3 ablation la chan doan, khong phai bang lua chon ───────────────
    "ablation_chi_de_chan_doan": True,
    "ablation_ghi_chu": "Ablation rows are diagnostic-only and cannot become the promoted "
                        "candidate. Chi dung `candidate_id` da khoa o GD4 duoc cham 7 "
                        "guardrail. Thieu dieu nay, bang ablation lai thanh mot vong tim "
                        "cau hinh bang nhan.",
    "ablation_bon_dong": [
        "X · goc  · ca_nhan · tho        (doi chung)",
        "X · rank · ca_nhan · tho        (rieng tac dong MA TRAN)",
        "X · rank · day_du  · tho        (them tac dong NHANH)",
        "X · rank · day_du  · khoi_phat  (them tac dong BIEN DOI DIEM)",
    ],

    # ── 1.1 dinh nghia SO HOC cua "OOF sup" ───────────────────────────────
    "oof_sup": {
        # 🔴 PHAI TACH HAI BO GUARDRAIL — neu khong thi ket luan da duoc dinh san.
        #    Ensemble hien tai dat 8/42 in-sample. Neu GD3 cham no bang nguong THANG CAP
        #    (>= 11/42) thi no "sup" NGAY CA TRUOC KHI CHAY OOF — mot ket luan biet truoc
        #    khong phai mot phep do.
        "guardrail_dung_o_GD3": "doc tu dang_ky_p8.json (onset >= 8/42)",
        "guardrail_thang_cap_chi_dung_o_GD5_GD6": "onset >= 11/42, xem guardrail_thang_cap",
        "dinh_nghia": "truot >= 1 trong 7 guardrail CUA dang_ky_p8.json tren so OOF "
                      "(khong phai in-sample, va KHONG phai nguong thang cap P8b)",
        "canh_bao_quy_nguyen_nhan": "KHONG duoc ket luan 'VAE la nguyen nhan' chi vi VAE/F1 "
                                    "truot mot trong bay guardrail — VAE von manh precision "
                                    "va yeu onset. Bao rieng ba mo hinh, nhung chi ket luan "
                                    "hai dieu: F1 co TONG QUAT khong, va F1 co HON copula "
                                    "khong. Quy nguyen nhan doi phan tich delta TUNG metric, "
                                    "khong phai pass/fail.",
        "do_rieng_ba_doi_tuong_cung_fold": ["copula", "vae_5seed", "copula_vae_F1"],
        "bang_quyet_dinh": [
            {"khi": "copula on · vae va F1 sup",
             "ket_luan": "van de o VAE", "he_qua": "bo nhanh copula+vae+X"},
            {"khi": "copula VA F1 cung sup",
             "ket_luan": "co the la tien xu ly / cach chia / persona shift — CHUA quy duoc cho VAE",
             "he_qua": "dung, sua pipeline"},
            {"khi": "F1 ~ copula, khong hon",
             "ket_luan": "tong quat nhung ensemble khong tao gia tri",
             "he_qua": "tiep tuc tham do, giu ket luan am"},
            {"khi": "F1 vuot copula",
             "ket_luan": "co co so giu nhanh ba mo hinh",
             "he_qua": "copula+vae+X thanh sensitivity hop le"},
        ],
    },

    # ── 7 guardrail thang cap, DAY DU (ban truoc bo im lang 3 cai) ────────
    "guardrail_thang_cap": {
        "onset_toi_thieu_tren_42": 11,
        "onset_ly_do": "moi ca la 2,381 diem; 10/42 chi hon copula MOT ca — nam trong "
                       "nhieu +-1 ca ma §6.4 da do giua cac cach dung ma tran. 11/42 doi "
                       "hon HAI ca.",
        "p_at_k_toi_thieu": 0.2537,
        "incident_toi_thieu_tren_42": 41,
        "macro_toi_thieu": 0.650,
        "kb_giam_toi_da_diem": 10.0,
        "top5_toi_da": 0.12,
        "lift_role_toi_da": 2.0,
        "k_danh_gia": 1230,
        "canh_bao_hai_thang_k": "bang xep hang onset o MODEL-PLAN §5.1 dung k = 581; MOI "
                                "nguong o day dung k = 1.230. Cung copula cho 24,96% va "
                                "25,37%. KHONG doc lan.",
    },

    # ── 1.5 tach VAT LY nhanh khong nhan ─────────────────────────────────
    "tach_vat_ly_khong_nhan": {
        "cot_cam_trong_tham_do": ["y_event", "la_insider", "kich_ban"],
        "quy_tac": "`--phep tham_do` chi nhan bang DA BO nhan; khong load tep nhan trong "
                   "tien trinh do. Nhan chi duoc join o `--phep cheo_ma_tran` (GD5).",
        "probe": "tach theo THOI GIAN: FIT-som | FIT-muon | HISTORY | PROBE.",
        "probe_split": {
            "fit_som_den_ty_le": 0.40,
            "fit_muon_den_ty_le": 0.70,
            "history_ngay_lam_viec": 30,
            "probe_sau_history": True,
            "ly_do_history": "`diem_khoi_phat` can trung vi diem cua 30 ngay TRUOC. Neu "
                             "lich su do lay tu FIT-muon thi model fit tren FIT-muon dang "
                             "dung chinh diem IN-SAMPLE lam baseline, con model fit tren "
                             "FIT-som lai dung FIT-muon nhu out-of-sample — hai model "
                             "KHONG con duoc do trong dieu kien tuong duong. HISTORY nam "
                             "ngoai ca hai vung fit, ca hai model cung cham no.",
            "quy_tac": "khong model nao duoc fit tren HISTORY hay PROBE; ca hai cung cham "
                       "HISTORY + PROBE; HISTORY lam reference percentile va pre-roll; "
                       "on dinh/da dang CHI tinh tren PROBE.",
        },
        "assert_probe": "set(user,day)_FIT ∩ set(user,day)_PROBE = ∅ — assert TRUC TIEP. "
                        "`hash_fit != hash_probe` KHONG chung minh hai tap roi nhau: hai "
                        "tap trung 99% dong van khac hash.",
    },

    # ── y nghia cua "thang cap" ──────────────────────────────────────────
    "y_nghia_thang_cap": "Vuot 7 nguong = DU DIEU KIEN TRO THANH UNG VIEN CHO P9. "
                         "KHONG co nghia 'da tot hon copula'. Paired bootstrap tren chinh "
                         "development khong xoa duoc selection bias — no chi do bat dinh "
                         "tren tap da dung de TAO va CHON gia thuyet. Xac nhan cuoi chi "
                         "den tu locked test P9 hoac r5.2/holdout moi.",
    "neu_khong_vuot": "GIU copula don + top-N/ngay, dong P8 voi ket luan am, sang P9. "
                      "KHONG mo them mo hinh vo han.",
}


def _bam(o) -> str:
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def dang_ky() -> dict:
    """Sinh cau hinh + MOC NGAY va noi vao chuoi bam. Moc do CODE tinh, khong go tay."""
    dev = store.nap(CHINH["nhanh"], "dev")
    bt = CHINH["backtest"]
    cs = phan_chung.cua_so_backtest(dev, bt["f0"], bt["n_calib"], bt["n_test"])
    moc = [{"fit_den": str(pd.Timestamp(c["fit_den"]).date()),
            "calib_tu": str(pd.Timestamp(c["calib"][0]).date()),
            "calib_den": str(pd.Timestamp(c["calib"][-1]).date()),
            "test_tu": str(pd.Timestamp(c["test"][0]).date()),
            "test_den": str(pd.Timestamp(c["test"][-1]).date())} for c in cs]

    noi_dung = dict(CHINH)
    noi_dung["moc_backtest"] = moc
    noi_dung["n_horizon"] = len(moc)
    noi_dung["n_o_dev"] = CFG.n_o("dev")
    noi_dung["k_ngan_sach_dev"] = CFG.k_ngan_sach(CHINH["ngan_sach_chinh_alert_moi_ngay"], "dev")
    h = _bam(noi_dung)

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    ban_ghi = {"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
               "hash_truoc": truoc, "python": platform.python_version()}
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ban_ghi, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n  DANG KY P8 — hash {h[:16]}…  (noi tiep {str(truoc)[:16] if truoc else 'GOC'})")
    print(f"  thanh phan : {' + '.join(CHINH['thanh_phan'])} (VAE {len(CHINH['vae_seed'])} seed)")
    print(f"  gop        : {CHINH['gop']}   risk: {CHINH['rui_ro']}")
    print(f"  backtest   : {len(moc)} horizon, CALIB {bt['n_calib']} · TEST {bt['n_test']} ngay")
    for m in moc:
        print(f"     fit≤{m['fit_den']} · calib {m['calib_tu']}..{m['calib_den']}"
              f" · test {m['test_tu']}..{m['test_den']}")
    print(f"  da ghi {DANG_KY.name} + {LICH_SU.name}\n")
    return noi_dung


DANG_KY_B = RA / "dang_ky_p8b.json"


def dang_ky_p8b(chi_xem: bool = False) -> dict:
    """Ghi phu luc dang ky cua VONG THAM DO, noi tiep chuoi bam cua `dang_ky_p8.json`.

    ⚠️ `chi_xem=True` chi IN ra de user duyet, KHONG ghi va KHONG noi chuoi bam — de xem
    truoc noi dung ma khong tao ra mot ban ghi dang ky moi.
    """
    noi_dung = dict(DANG_KY_P8B)
    noi_dung["dang_ky_p8_goc"] = _doc_dang_ky()["hash_dang_ky"]
    h = _bam(noi_dung)

    print(f"\n  ══ PHU LUC DANG KY P8b — VONG THAM DO ══   hash {h[:16]}…")
    print(f"  noi tiep dang ky P8 goc: {noi_dung['dang_ky_p8_goc'][:16]}…\n")
    uv = noi_dung["ung_vien"]
    print(f"  Ung vien : {uv['n_cau_hinh_logic']} cau hinh logic, nhung chi "
          f"{uv['n_cau_hinh_fit']} lan fit (tho/khoi_phat dung chung mot fit)")
    print(f"             {len(uv['mo_hinh'])} mo hinh × {len(uv['ma_tran'])} ma tran × "
          f"{len(uv['nhanh'])} nhanh × {len(uv['bien_doi_diem'])} bien doi diem")
    print(f"  Ung vien chinh : {noi_dung['ung_vien_chinh']}   "
          f"(sensitivity: {', '.join(noi_dung['sensitivity'])})")
    g = noi_dung["guardrail_thang_cap"]
    print(f"\n  7 GUARDRAIL THANG CAP (o k = {g['k_danh_gia']:,}):")
    for ten, gt in (("onset", f"≥ {g['onset_toi_thieu_tren_42']}/42"),
                    ("p@k", f"≥ {g['p_at_k_toi_thieu']*100:.2f}%"),
                    ("incident", f"≥ {g['incident_toi_thieu_tren_42']}/42"),
                    ("macro recall", f"≥ {g['macro_toi_thieu']*100:.1f}%"),
                    ("giam moi kich ban", f"≤ {g['kb_giam_toi_da_diem']:.0f} diem"),
                    ("top5 user", f"≤ {g['top5_toi_da']*100:.0f}%"),
                    ("lift_role", f"≤ {g['lift_role_toi_da']}×")):
        print(f"     {ten:<20}{gt}")
    c = noi_dung["chon_doi_tac"]["bao_hoa_loai_bo"]
    print(f"\n  Bao hoa (loai): rho > {c['spearman_lon_hon']} VA "
          f"J_k > {c['jaccard_lon_hon']} o ca ba ngan sach {c['o_ca_ba_ngan_sach']}")
    print(f"  Chon: " + " → ".join(noi_dung["chon_doi_tac"]["thu_tu_chon"]))
    print(f"\n  ⚠️ {noi_dung['y_nghia_thang_cap']}")
    print(f"  ⚠️ Neu khong vuot: {noi_dung['neu_khong_vuot']}\n")

    if chi_xem:
        print("  (--xem: KHONG ghi, KHONG noi chuoi bam)\n")
        return noi_dung

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
                            "hash_truoc": truoc, "loai": "p8b_tham_do",
                            "python": platform.python_version()}, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY_B.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  da ghi {DANG_KY_B.name} + noi vao {LICH_SU.name}\n")
    return noi_dung


DANG_KY_C = RA / "dang_ky_p8c.json"

# ══════════════════════════════ PHU LUC DANG KY P8c — HE QUA CUA GD3
#
# ⚠️ ⚠️ VI SAO PHAI CO PHU LUC THU BA thay vi sua `dang_ky_p8b.json`. Ba trong bon muc duoi
#    day duoc viet SAU khi da thay so co nhan cua GD3. Sua nguoc vao p8b roi coi la "van la
#    thi nghiem cu" se xoa mat dung dieu quan trong nhat: rang chung la HE QUA cua mot phep
#    do, chu khong phai gia dinh ban dau. Chuoi bam chi noi them, khong bao gio sua lui.
#
# ⚠️ Va muc 3 (doi GD5 sang OOF) PHAI duoc bam TRUOC khi `--phep tham_do` chay. Neu chot
#    giao thuc sau khi da thay shortlist thi khong ai — ke ca chinh nguoi viet — phan biet
#    duoc "doi giao thuc vi bai hoc phuong phap" voi "doi giao thuc vi so khong dep".
DANG_KY_P8C = {
    "ly_do": ("He qua cua GD3 (phan chung ngoai mau). Noi tiep p8b, KHONG sua nguoc p8b."),
    "can_cu": {
        "nguon": "phan_chung.oof_ensemble — 5 fold user-OOF, cung o, nen = copula_OOF",
        "F1_truot": ["top5", "lift_role"],
        "vae_truot": ["onset", "top5", "lift_role"],
        "copula_dat_moi_nguong_tuyet_doi": True,
        "quy_tac_ap_dung": "dang_ky_p8b §1.1 dong 1 — copula on, VAE va F1 sup ⇒ van de o VAE",
    },

    # ── 1 ────────────────────────────────────────────────────────────────
    "nhanh_bi_loai": ["copula + vae + X"],
    "nhanh_bi_loai_ly_do": (
        "He qua DA DANG KY TRUOC o §1.1 dong 1, ap theo so OOF cua GD3. VAE khong lam tang "
        "phat hien (p@k +0,16 diem, onset 9/42 = 9/42) ma keo tap trung `role` len 4,88x "
        "(tran 2,00). Day KHONG phai quyet dinh moi — no la viec thi hanh mot quy tac viet "
        "ra truoc khi thay so."),
    "sensitivity": ["copula + X2", "4 dong ablation"],

    # ── 2 ────────────────────────────────────────────────────────────────
    "rut_lai_quy_tac": {
        "quy_tac": "D(X) = max( J_k(X, copula), J_k(X, vae) )",
        "ly_do_rut": "nhanh ba mo hinh da chet (muc 1) — do bo sung so voi VAE khong con mua gi",
        "ghi_chu_quan_trong": (
            "⚠️ Quy tac nay CHUA TUNG DUOC CAI. `chon_thanh_phan` greedy khoi tu hat giong "
            "`copula` va VAE khong nam trong tap ung vien (`vae_mien_cong_1 = true`), nen "
            "`J_k(X, vae)` khong bao gio duoc tinh. No la dieu khoan tren giay suot tu p8b. "
            "Ghi lai o day de lan sau doi chieu dang ky <-> code truoc khi chay, khong phai "
            "sau — cung ho loi voi §7 muc 14 va 18."),
    },

    # ── 3 ────────────────────────────────────────────────────────────────
    "gd5_giao_thuc": {
        "truoc": "in-sample — fit toan dev, cham toan dev, nen = copula in-sample",
        "sau": "user-OOF 5 fold, cung o, nen = copula_OOF",
        "n_fold": 5,
        "ly_do": (
            "GD3 do duoc: muc lac quan in-sample KHAC NHAU tuy mo hinh — copula +0,65 diem, "
            "VAE +2,76 diem, tuc gap 4,2 lan. Nen HIEU cua hai so in-sample khong co nghia. "
            "Rui ro cu the o GD5: X1 co the la `knn` hoac `lof`, hai mo hinh LUU THANG hang "
            "huan luyen — cham in-sample thi lang gieng gan nhat cua mot diem la CHINH NO, "
            "nen muc lac quan co the lon hon VAE rat nhieu."),
        "day_la_doi_gi": (
            "Doi GIAO THUC DO, khong phai noi rao. Quy tac 'phai hon copula' KHONG doi; chi "
            "gia tri tham chieu di theo giao thuc. Bam TRUOC khi tham_do chay."),
        "p_at_k_tham_chieu_moi": 0.2472,
        "p_at_k_tham_chieu_cu": 0.2537,
    },

    # ── 4 ────────────────────────────────────────────────────────────────
    "dinh_chinh_p8b": {
        "truong": "guardrail_thang_cap.p_at_k_toi_thieu",
        "gia_tri": 0.2537,
        "trang_thai": "khong_duoc_cuong_che",
        "ghi_chu": (
            "⚠️ `_cham_7_guardrail` CHUA TUNG doc truong nay — rao `p@k` hoan toan tuong doi "
            "so voi `nen`. He qua tot: doi giao thuc sang OOF lam nguong tu di theo "
            "(24,72%) ma KHONG can sua mot dong code nao. He qua xau: dang ky chua mot con "
            "so ma khong ai cuong che, va no da nam do tu p8b. Giu truong lai (khong xoa) "
            "de doi chieu duoc, nhung danh dau ro."),
    },

    "khong_doi": [
        "ung_vien_chinh = copula + X1 (khoa o §1.2, KHONG phu thuoc ket qua)",
        "thu_tu_chon X1/X2 (§1.6)",
        "cong_hop_le_on_dinh — 4 nguong",
        "ablation 4 dong, eligible_for_promotion = false",
        "neu_khong_vuot — giu copula don + top-N/ngay, dong P8",
        "GD4 KHONG doc nhan",
    ],
}


def dang_ky_p8c(chi_xem: bool = False) -> dict:
    """Phu luc thu ba — he qua cua GD3. Noi tiep chuoi bam cua p8b."""
    noi_dung = dict(DANG_KY_P8C)
    if not DANG_KY_B.exists():
        raise SystemExit("⛔ Chua co dang_ky_p8b.json — chay `--dang-ky-p8b` TRUOC.")
    noi_dung["dang_ky_p8b_goc"] = json.loads(
        DANG_KY_B.read_text(encoding="utf-8"))["hash_dang_ky"]
    h = _bam(noi_dung)

    print(f"\n  ══ PHU LUC DANG KY P8c — HE QUA CUA GD3 ══   hash {h[:16]}…")
    print(f"  noi tiep p8b: {noi_dung['dang_ky_p8b_goc'][:16]}…\n")
    cc = noi_dung["can_cu"]
    print(f"  Can cu : {cc['quy_tac_ap_dung']}")
    print(f"           VAE truot {cc['vae_truot']} · F1 truot {cc['F1_truot']}\n")
    print(f"  ① LOAI nhanh   : {', '.join(noi_dung['nhanh_bi_loai'])}")
    print(f"     con sensitivity: {', '.join(noi_dung['sensitivity'])}")
    r = noi_dung["rut_lai_quy_tac"]
    print(f"  ② RUT quy tac  : {r['quy_tac']}")
    print(f"     ⚠️ quy tac nay CHUA TUNG DUOC CAI — xem ghi_chu_quan_trong")
    g5 = noi_dung["gd5_giao_thuc"]
    print(f"  ③ GD5 giao thuc: {g5['truoc']}")
    print(f"                 → {g5['sau']}")
    print(f"     nguong p@k tham chieu: {g5['p_at_k_tham_chieu_cu']*100:.2f}% "
          f"→ {g5['p_at_k_tham_chieu_moi']*100:.2f}%  (copula OOF)")
    print(f"     ⚠️ {g5['day_la_doi_gi']}")
    d4 = noi_dung["dinh_chinh_p8b"]
    print(f"  ④ DINH CHINH   : `{d4['truong']}` = {d4['gia_tri']} → {d4['trang_thai']}")
    print(f"\n  KHONG doi: {' · '.join(noi_dung['khong_doi'])}\n")

    if chi_xem:
        print("  (--xem: KHONG ghi, KHONG noi chuoi bam)\n")
        return noi_dung

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
                            "hash_truoc": truoc, "loai": "p8c_he_qua_gd3",
                            "python": platform.python_version()}, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY_C.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  da ghi {DANG_KY_C.name} + noi vao {LICH_SU.name}\n")
    return noi_dung


DANG_KY_D = RA / "dang_ky_p8d.json"

# ══════════════════════════ PHU LUC DANG KY P8d — DOI HAT GIONG CUA GD4
#
# ⚠️ ⚠️ DAY LA THAY DOI NHAY CAM NHAT CUA CA BUOC 7, va no phai chiu duoc mot cau hoi:
#    *"co phai ban doi hat giong vi hat giong cu cho ket qua xau khong?"*
#
#    Tra loi: phep do dan toi thay doi nay **khong nhin nhan**. `tap_trung_khong_nhan`
#    `assert` khong co `y_event`/`la_insider`/`kich_ban`, va ca tien trinh chay qua
#    `nap_khong_nhan` (doc `khoa_risk_set.parquet`, khong cham `panel_full.parquet`).
#    Khong co con so co nhan nao ton tai trong tien trinh do. Nen day KHONG phai chon
#    theo ket qua — R3 khong bi vi pham.
#
# ⚠️ Nhung mot dieu KHAC thi phai noi thang: hat giong cu la **cau hinh san xuat da chot
#    o buoc 6**, va no **truot cong on dinh khong-nhan cua chinh du an nay**. Doi hat
#    giong KHONG xoa dieu do. No van la mot ket luan ve buoc 6 va phai duoc bao cao.
DANG_KY_P8D = {
    "ly_do": ("Hat giong cua greedy GD4 truot cong ① tang 4A. Doi sang bien the "
              "`khoi_phat`. Can cu KHONG NHAN. Noi tiep p8c, KHONG sua nguoc."),

    "hat_giong_cu": "copula/goc/ca_nhan/tho/c1",
    "hat_giong_moi": "copula/goc/ca_nhan/khoi_phat/c1",
    "chi_doi_mot_truc": "bien_doi_diem: tho → khoi_phat (4 truc con lai giu nguyen)",

    "can_cu": {
        "khong_nhan": True,
        "nguon": ("models/ket_qua/chan_doan/gd4_top5_4A.csv — 4A tren 48 ung vien chay "
                  "duoc, tien trinh nap qua `nap_khong_nhan`"),
        "lat_do": {"fit": 99802, "history": 12311, "probe": 32303, "k_B5": 275},
        "hat_giong_cu_truot": {
            "muc": "khong_don_canh_bao (top5_ty_le)",
            "gia_tri": 0.28, "nguong": 0.25,
            "tai_lap": True, "co_nan": False, "ty_le_phan_biet": 0.2738,
            "ghi_chu": "chi truot DUNG mot muc; ba muc con lai cua 4A deu qua"},
        "hat_giong_moi_dat": {"top5_ty_le": 0.2036, "nguong": 0.25},
        "nguong_khong_sai_hieu_chuan": {
            "n_qua_tren_tong": [30, 48], "trung_vi": 0.2055,
            "hat_giong_cu_xep_thu": [34, 48],
            "ket_luan": ("nguong 0,25 nam TREN trung vi va 62,5% ung vien qua duoc, nen "
                         "no khong sai hieu chuan cho lat probe nay. Hat giong cu nam o "
                         "nua te hon — no truot THAT.")},
        "mau_hinh_he_thong": {
            "khoi_phat": {"trung_vi_top5": 0.1418, "qua": [24, 24]},
            "tho": {"trung_vi_top5": 0.3400, "qua": [6, 24]},
            "co_che": ("`diem_khoi_phat` chuan hoa moi user so voi trung vi truot cua "
                       "CHINH HO, nen mot nguoi von luon cao thoi khong con chiem bang. "
                       "Phan tan canh bao la he qua CAU TAO, khong phai may man.")},
    },

    "dieu_KHONG_duoc_ket_luan": [
        "KHONG duoc noi `khoi_phat` phat hien TOT HON — phep do nay khong nhin nhan.",
        "KHONG duoc noi buoc 6 chon sai — buoc 6 chon theo p@k/onset CO NHAN, day la mot "
        "truc khac va mot cong khac.",
        "KHONG duoc coi viec doi hat giong la da xu ly xong viec cau hinh san xuat truot "
        "cong on dinh. Do van la mot ket luan ve buoc 6, phai bao cao mentor.",
    ],

    # ── LOF: loai vi ly do CAU TRUC, khong phai vi diem ──────────────────
    "lof_loai_cau_truc": {
        "n_cau_hinh": 8,
        "ly_do": ("LOF (transductive) chi cham duoc CHINH tap da fit. Giao thuc cong ① la "
                  "fit tren FIT roi cham PROBE — hai tap ROI NHAU theo thiet ke. LOF "
                  "khong the tham gia, va do la tinh chat cua thuat toan chu khong phai "
                  "ket qua cua no."),
        "he_qua_so_dem": "56 cau hinh logic → 48 chay duoc (44 → 40 cau hinh fit)",
        "ghi_chu": ("Dang ky p8b dem 56 khi gia dinh ca 7 mo hinh deu chay duoc giao thuc "
                    "nay. Do la mot gia dinh SAI ma khong ai kiem truoc khi chay."),
    },

    "khong_doi": [
        "ung_vien_chinh = copula + X1 (khoa o §1.2)",
        "thu_tu_chon X1/X2 (§1.6) — J_k@5 → worst-case J_k → rho → chu cai",
        "4 nguong cua cong ① (0,90 · 0,30 · 0,01 · 0,25)",
        "GD5 cham bang OOF, nen copula_OOF (p8c muc 3)",
        "GD4 KHONG doc nhan",
        "neu_khong_vuot — giu copula don + top-N/ngay, dong P8",
    ],
}


def dang_ky_p8d(chi_xem: bool = False) -> dict:
    """Phu luc thu tu — doi hat giong GD4. Noi tiep chuoi bam cua p8c."""
    noi_dung = dict(DANG_KY_P8D)
    if not DANG_KY_C.exists():
        raise SystemExit("⛔ Chua co dang_ky_p8c.json — chay `--dang-ky-p8c` TRUOC.")
    noi_dung["dang_ky_p8c_goc"] = json.loads(
        DANG_KY_C.read_text(encoding="utf-8"))["hash_dang_ky"]
    h = _bam(noi_dung)

    print(f"\n  ══ PHU LUC DANG KY P8d — DOI HAT GIONG GD4 ══   hash {h[:16]}…")
    print(f"  noi tiep p8c: {noi_dung['dang_ky_p8c_goc'][:16]}…\n")
    print(f"  hat giong : {noi_dung['hat_giong_cu']}")
    print(f"           →  {noi_dung['hat_giong_moi']}")
    print(f"              ({noi_dung['chi_doi_mot_truc']})\n")
    cc = noi_dung["can_cu"]
    t = cc["hat_giong_cu_truot"]
    print(f"  Can cu (KHONG NHAN — {cc['nguon'].split(' — ')[0]}):")
    print(f"     hat giong cu truot `{t['muc']}`: {t['gia_tri']:.4f} > {t['nguong']}")
    print(f"     hat giong moi     : {cc['hat_giong_moi_dat']['top5_ty_le']:.4f} <= "
          f"{cc['hat_giong_moi_dat']['nguong']}")
    nk = cc["nguong_khong_sai_hieu_chuan"]
    print(f"     nguong co sai hieu chuan khong? KHONG — {nk['n_qua_tren_tong'][0]}/"
          f"{nk['n_qua_tren_tong'][1]} ung vien qua, trung vi {nk['trung_vi']:.4f}; "
          f"hat giong cu xep thu {nk['hat_giong_cu_xep_thu'][0]}/"
          f"{nk['hat_giong_cu_xep_thu'][1]}")
    mh = cc["mau_hinh_he_thong"]
    print(f"     mau hinh: khoi_phat trung vi {mh['khoi_phat']['trung_vi_top5']:.4f} "
          f"(qua {mh['khoi_phat']['qua'][0]}/{mh['khoi_phat']['qua'][1]})  ·  "
          f"tho {mh['tho']['trung_vi_top5']:.4f} "
          f"(qua {mh['tho']['qua'][0]}/{mh['tho']['qua'][1]})")
    print(f"\n  ⚠️ KHONG duoc ket luan:")
    for x in noi_dung["dieu_KHONG_duoc_ket_luan"]:
        print(f"     · {x}")
    lf = noi_dung["lof_loai_cau_truc"]
    print(f"\n  LOF loai vi CAU TRUC ({lf['n_cau_hinh']} cau hinh): {lf['he_qua_so_dem']}")
    print(f"\n  KHONG doi: {' · '.join(noi_dung['khong_doi'])}\n")

    if chi_xem:
        print("  (--xem: KHONG ghi, KHONG noi chuoi bam)\n")
        return noi_dung

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
                            "hash_truoc": truoc, "loai": "p8d_doi_hat_giong",
                            "python": platform.python_version()}, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY_D.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  da ghi {DANG_KY_D.name} + noi vao {LICH_SU.name}\n")
    return noi_dung


DANG_KY_E = RA / "dang_ky_p8e.json"

# ══════════════════════════ PHU LUC DANG KY P8e — HOP DONG VAN HANH + PHAM VI P8-v2
#
# ⚠️ ⚠️ DAY LA DANG KY CUA MOT BUOC DA TUNG DONG. Buoc 7 dong 2026-08-11 voi ket luan
#    AM da dang ky truoc. Mo lai vi *"ket qua te"* la dung hinh dang ma chuoi bam sinh
#    ra de chan — nen p8e phai mang theo NAM CAN CU doc lap voi viec ket qua dep hay xau,
#    va ca nam deu duoc phat hien SAU khi P8 dong.
#
# ⚠️ Moi con so o §"da_bi_nhin" DA BI NHIN truoc khi dang ky nay ton tai. Khai ra la bat
#    buoc: khong duoc gia vo bat dau tu so khong. Do la ly do p8e KHONG the tuyen bo minh
#    la mot phep kiem xac nhan — no la EXPLORATORY, va locked test P9 moi la xac nhan.
DANG_KY_P8E = {
    "ly_do": ("Hop dong van hanh (top-N/ngay) + pham vi P8-v2. Noi tiep p8d, KHONG sua "
              "nguoc. P8-v2 la EXPLORATORY; xac nhan duy nhat la locked test o P9."),

    "nam_can_cu_mo_lai": [
        "Tang rui ro P8d do tren `s_tt` = ensemble F1 — diem so ma chinh GD5 da loai (khuyet tat)",
        "`CHINH['ma_tran']` la tham so dang ky khong dong nao doc (khuyet tat)",
        "`copula/rank` == `copula/goc` (Spearman 0,9946-0,9991) => dong ablation +0,73 do "
        "mot QUY UOC PHA HOA, khong do mot cai thien (ket luan sai da ghi)",
        "`vae/rank` chua bao gio duoc do — GD4 quet 7 mo hinh KHONG co `vae` (lo hong thiet ke)",
        "`F2` (max phan vi) DA dang ky truoc lam gia thuyet P10' tu 2026-08-06 (co tu truoc)",
    ],

    # ── 1. HOP DONG DO LUONG HAI TANG ────────────────────────────────────
    "hop_dong_hai_tang": {
        "k_toan_cuc": {
            "vai_tro": "benchmark xep hang LICH SU, de doi chieu voi cac buoc truoc",
            "7_rao_cu": "GIU NGUYEN va CHI co hieu luc o tang nay",
            "ket_qua_cu": "KHONG xoa, KHONG sua",
        },
        "top_n_moi_ngay": {
            "vai_tro": "HOP DONG VAN HANH CHINH — can cu chon chinh sach mang sang P9",
            "B": 5, "tran_ngay": 3,
        },
        "backtest_cuon": {
            "vai_tro": "phep kiem DO BEN theo thoi gian cua top-N/ngay",
            "KHONG_phai": "hop dong thu ba",
            "cam": "khong dung de chon lai sau khi mo locked test",
        },
    },

    # ── 2. DOI TEN DUT KHOAT HAI DAI LUONG `onset` ───────────────────────
    #    ⚠️ Day la lop loi DA MAC MOT LAN (§7 muc 37): bang guardrail sinh ra in 42/42
    #       thay vi 9/42 va TRONG HOAN TOAN HOP LY. Khoa artefact giu nguyen de khong pha
    #       check_doc; chi TEN HIEN THI doi — cung cach da lam voi F1/F2.
    "doi_ten_onset": {
        "onset_head_precision_at_42": {
            "khoa_artefact": "onset_n", "tang": "k_toan_cuc",
            "dinh_nghia": "lay top-42 o, dem bao nhieu o la ngay khoi phat",
            "copula": "9/42"},
        "onset_operational_recall": {
            "khoa_artefact": "onset_recall_n", "tang": "top_n_moi_ngay",
            "dinh_nghia": "trong 42 ngay khoi phat, bao nhieu ngay lot danh sach",
            "copula": "35/42"},
        "cam": "KHONG dung chu `onset` tran o bat cu dau",
    },

    # ── 3. HOP DONG VAN HANH — NAM muc, KHONG phai bo 7 rao thu hai ──────
    #    ⚠️ Vi sao khong mang bo 7 rao sang: duoi top-N/ngay chinh `copula` — NEN, cau hinh
    #       dang giu lai — truot `top5` 12,21% (tran cu 12%) va `macro` 63,08% (san cu 65%).
    #       Mot bo rao danh truot chinh nen cua no thi khong cham duoc ai. Tran 12% von duoc
    #       dat khi copula = 8,54% o `k` toan cuc, KHONG co suy dan van hanh nao.
    "hop_dong_van_hanh": {
        "1_primary": {"chi_so": "precision duoi top-N/ngay", "luat": "> copula",
                      "loai": "cong"},
        "2_incident_recall": {"nen_copula": "42/42", "bien_suy_giam_toi_da": 0,
                              "luat": "khong duoc mat incident nao", "loai": "cong",
                              "ly_do_bien": ("42/42 da kich tran. Mat 1 incident tren dev la "
                                             "2,4% recall, nhung o muc THUC THE do la mot "
                                             "nguoi bi bo sot HOAN TOAN.")},
        "3_onset_operational_recall": {"nen_copula": "35/42", "bien_suy_giam_toi_da": 1,
                                       "luat": ">= 34/42", "loai": "cong",
                                       "ly_do_bien": ("Phat hien SOM la truc duy nhat chua "
                                                      "cai thien duoc suot ca P8 — bien chat.")},
        "4_bao_cao_bat_buoc": {"chi_so": ["macro", "recall kb1", "recall kb2", "recall kb3"],
                               "loai": "bao cao, KHONG phai cong"},
        "5_chi_so_an_toan": {"chi_so": ["top5", "persona_excess"],
                             "loai": "bao cao/an toan",
                             "ghi_chu": ("CHUA dat nguong tuyet doi moi khi chua co can cu "
                                         "van hanh. Bao cao de doc, khong de tu dong loai.")},
    },

    # ── 4. PHAM VI — DUNG HAI CAU HINH, ABLATION MOT BIEN ────────────────
    "pham_vi": {
        "A": {"policy_id": "max(copula_goc, vae_goc) + top-N/ngay", "trang_thai": "da_do",
              "eligible_for_promotion": True},
        "B": {"policy_id": "max(copula_goc, vae_rank) + top-N/ngay", "trang_thai": "chua_chay",
              "eligible_for_promotion": True},
        "bien_duy_nhat_thay_doi": "ma tran dau vao cua VAE: goc -> rank",
        "giu_nguyen": ["dac trung", "fold theo user", "5 seed", "epoch",
                       "hieu chinh output ve phan vi", "ngan sach", "cach danh gia"],
        "KHONG_mo": ["E1 hai hang doi", "E2 ba lan", "E3 gating", "Deep SVDD", "RRCF",
                     "min_percentile", "product"],
        "n_chinh_sach_promotable": 2,
        "hieu_chinh_boi": ("Ho 2 phan tu. Bao ca hai ket qua; khong chon `k` hay chi so sau "
                           "khi nhin. P8-v2 la EXPLORATORY nen Holm chi kiem soat noi bo."),
        "can_cu_khong_nhan_cua_B": {
            "nguon": "models/ket_qua/truc_rank.json",
            "spearman_goc_rank": 0.911036, "trung_top_k": "153/275",
            "top5": "0,2691 -> 0,1964", "ket_cuc_cong": "truot -> DAT",
            "ghi_chu": "Do o tien trinh KHONG NHAN. Day la gia thuyet DUY NHAT P8-v2 mo them."},
    },

    # ── 5. KHUYEN NGHI HIEN TAI ──────────────────────────────────────────
    "khuyen_nghi_hien_tai": {
        "baseline_an_toan": "copula + top-N/ngay",
        "bo_tang_risk_score": ("Tren `copula` no lam precision GIAM 0,49 diem "
                               "(20,10% -> 19,61%). `+3,01` cu do tren ensemble F1 — cau "
                               "hinh GD5 da loai."),
        "max_copula_vae": "UNG VIEN TREN DEVELOPMENT — chua phai khuyen nghi san xuat",
    },

    # ── 6. P9 — AMENDMENT CO KIEM SOAT CHO BUOC 4 ────────────────────────
    "p9_amendment_buoc_4": {
        "loai": "amendment CO KIEM SOAT, KHONG phai viet lai buoc 4",
        "khong_doi": ["split dev/test", "benchmark k=385 toan cuc",
                      "khong mo nhan truoc", "khong sua du lieu locked test",
                      "khong mo lai dac trung", "khong mo lai ho mo hinh", "khong mo lai du lieu"],
        "bo_sung": "top-N/ngay lam HOP DONG VAN HANH, dang ky TRUOC khi mo test",
        "dang_ky_truoc_khi_mo_test": [
            "MOT chinh sach thang duy nhat tu A/B",
            "top-N/ngay la ket qua van hanh CHINH",
            "k=385 toan cuc VAN tinh, nhung la benchmark PHU",
            "backtest KHONG dung de chon lai sau khi mo test",
            "moi metric tinh trong CUNG MOT lan mo locked test; sau do KHONG chinh model, "
            "nguong hay luat thang",
        ],
        "hop_dong_cu": "LUU NGUYEN, phan bo sung ghi ro la bo sung",
    },

    # ── 7. BON CAVEAT BAT BUOC NOI KEM MOI CON SO ────────────────────────
    "caveat_bat_buoc": [
        ("42/42 incident KHONG co nghia 'da phat hien toan bo tan cong'. No co nghia: tren "
         "development, voi ngan sach hien tai, moi insider co IT NHAT MOT ngay doc hai lot "
         "danh sach. Mot hit trong cua so dai cung tinh. => Chi so nay DA BAO HOA va khong "
         "con phan biet duoc cac mo hinh. Van phai do TTFA, onset_operational_recall, tung "
         "kich ban."),
        ("42/42 co nguy co duoc LAM DE boi cau truc CERT r4.2: du lieu mo phong, ti le "
         "insider cao, kb2 dai nen nhieu co hoi bi bat. Caveat phai nam CA trong ho so ky "
         "thuat LAN bao cao ngan cho mentor."),
        ("max(copula,vae) la ensemble that ve mat ky thuat, nhung CHI duoc trinh bay la "
         "ensemble cai thien XEP HANG NGAY DOC HAI / precision. CHUA duoc noi no phat hien "
         "them incident hoac phat hien som hon."),
        ("Khong bo ket qua tong, nhung BAT BUOC dat canh bang kb1/kb2/kb3 va macro. Phai noi "
         "ro 83/86 TP bo sung thuoc kb2; chi dua precision tong thi kb2 se chi phoi con so."),
    ],

    # ── 8. SO PHOI NHIEM — DA BI NHIN TRUOC KHI DANG KY NAY TON TAI ──────
    "da_bi_nhin": {
        "dinh_bang.json": ["duong p@k 9 moc k", "paired bootstrap 1.000 luot o tung moc",
                           "do on dinh dau", "6 toan tu hop nhat voi du 7 rao",
                           "phan ra 4 lan kem alert/FP/precision",
                           "lift_role va role modal theo k", "attack lift theo role",
                           "3 con so contamination"],
        "truc_rank.json": ["copula 4 to hop", "vae 2 to hop", "truc goc|rank", "KHONG NHAN"],
        "tang12_max.json": ["4 toan tu duoi top-N/ngay", "bootstrap 1.000 luot",
                            "quy TP them", "TTFA", "4 lan duoi chinh sach",
                            "backtest 4 chan troi cho max VA copula"],
        "da_dang_ky_truoc": ("`max`/`F2` dang ky 2026-08-06 lam gia thuyet P10' — KHONG phai "
                            "lua chon moi"),
        "KHONG_dang_ky_truoc": ("`min_percentile` va `product` — chan doan, "
                                "eligible_for_promotion: false, KHONG duoc thang cap"),
    },

    "dieu_KHONG_duoc_ket_luan": [
        "KHONG duoc goi P8-v2 la mot phep kiem XAC NHAN. No la EXPLORATORY; locked test P9 "
        "moi la xac nhan.",
        "KHONG duoc noi `max` phat hien them incident hay phat hien som hon — do duoc la "
        "KHONG (0 insider moi, TTFA khong cai thien).",
        "KHONG duoc mang 7 rao cua `k` toan cuc sang cham o top-N/ngay.",
        "KHONG duoc coi 42/42 incident la bang chung ve nang luc phat hien.",
    ],

    "khong_doi": [
        "split_users.csv dong bang",
        "locked test mo DUNG MOT LAN o P9",
        "features/tien_xu_ly.json va feature_manifest.csv",
        "dang_ky_p8 / p8b / p8c / p8d — KHONG sua nguoc",
        "§11b nhanh onset-only van chay o P10",
    ],
}


def dang_ky_p8e(chi_xem: bool = False) -> dict:
    """Phu luc thu nam — hop dong van hanh + pham vi P8-v2. Noi tiep chuoi bam cua p8d."""
    noi_dung = dict(DANG_KY_P8E)
    if not DANG_KY_D.exists():
        raise SystemExit("⛔ Chua co dang_ky_p8d.json — chay `--dang-ky-p8d` TRUOC.")
    noi_dung["dang_ky_p8d_goc"] = json.loads(
        DANG_KY_D.read_text(encoding="utf-8"))["hash_dang_ky"]
    h = _bam(noi_dung)

    hv = noi_dung["hop_dong_van_hanh"]
    pv = noi_dung["pham_vi"]
    print(f"\n  ══ PHU LUC DANG KY P8e — HOP DONG VAN HANH + PHAM VI P8-v2 ══   hash {h[:16]}…")
    print(f"  noi tiep p8d: {noi_dung['dang_ky_p8d_goc'][:16]}…\n")
    print("  HOP DONG HAI TANG:")
    print("     k toan cuc     -> benchmark lich su, 7 rao cu CHI hieu luc o day")
    print("     top-N/ngay     -> HOP DONG VAN HANH CHINH")
    print("     backtest cuon  -> phep kiem DO BEN, khong phai hop dong thu ba\n")
    print("  DOI TEN `onset` (khong dung chu `onset` tran nua):")
    for t, d in noi_dung["doi_ten_onset"].items():
        if isinstance(d, dict):
            print(f"     {t:<32} {d['copula']:>6}  [{d['khoa_artefact']}]  tang {d['tang']}")
    print("\n  HOP DONG VAN HANH — 5 muc:")
    print(f"     1 primary      precision > copula")
    print(f"     2 incident     nen {hv['2_incident_recall']['nen_copula']}, "
          f"bien suy giam toi da = {hv['2_incident_recall']['bien_suy_giam_toi_da']}")
    print(f"     3 onset_op     nen {hv['3_onset_operational_recall']['nen_copula']}, "
          f"bien = {hv['3_onset_operational_recall']['bien_suy_giam_toi_da']} "
          f"=> {hv['3_onset_operational_recall']['luat']}")
    print(f"     4 bao cao      {', '.join(hv['4_bao_cao_bat_buoc']['chi_so'])}")
    print(f"     5 an toan      {', '.join(hv['5_chi_so_an_toan']['chi_so'])} "
          f"(KHONG dat nguong tuyet doi moi)")
    print(f"\n  PHAM VI — {pv['n_chinh_sach_promotable']} chinh sach, ablation MOT bien "
          f"({pv['bien_duy_nhat_thay_doi']}):")
    for k2 in ("A", "B"):
        print(f"     {k2}  {pv[k2]['policy_id']:<44} {pv[k2]['trang_thai']}")
    print(f"     KHONG mo: {' · '.join(pv['KHONG_mo'])}")
    print(f"\n  ⚠️ KHONG duoc ket luan:")
    for x in noi_dung["dieu_KHONG_duoc_ket_luan"]:
        print(f"     · {x}")
    print()

    if chi_xem:
        print("  (--xem: KHONG ghi, KHONG noi chuoi bam)\n")
        return noi_dung

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
                            "hash_truoc": truoc, "loai": "p8e_hop_dong_van_hanh",
                            "python": platform.python_version()}, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY_E.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  da ghi {DANG_KY_E.name} + noi vao {LICH_SU.name}\n")
    return noi_dung



DANG_KY_P9 = RA / "dang_ky_p9.json"

# ── Duong THUC THI THAT cua chinh sach A. Sua bat ky tep nao trong day sau khi dang ky
#    => dang ky HET HIEU LUC, phai tao mat moi truoc khi mo nhan.
#    ⚠️ KHONG bam toan du an: bam thua thi moi lan sua mot tep khong lien quan cung lam
#       dang ky het han, va nguoi ta se bat dau bo qua canh bao do. Bam THIEU thi nguy
#       hiem hon — ket qua doi ma dang ky van "hop le".
TEP_DUONG_THUC_THI = [
    "models/p9_cham.py", "models/p9_cham_diem.py",
    "ueba/hop_nhat.py", "ueba/store.py", "ueba/preprocess.py", "ueba/metrics.py",
    "ueba/danh_gia.py", "ueba/phan_chung.py", "ueba/config.py", "ueba/panel.py",
    "ueba/models/co_ban.py", "ueba/models/cdf.py", "ueba/models/tai_tao.py",
    "features/feature_manifest.csv", "features/tien_xu_ly.json",
]


def _bam_nguon() -> dict:
    """md5 tung tep tren duong thuc thi cua A. Tep chua co (p9_cham...) -> `None`."""
    goc = Path(__file__).resolve().parent.parent
    ra = {}
    for t in TEP_DUONG_THUC_THI:
        p = goc / t
        ra[t] = (hashlib.md5(p.read_bytes()).hexdigest()[:16] if p.exists() else None)
    return ra


def _so_lieu_p9_khong_nhan() -> dict:
    """`N_test`, `hash_hang` va co mau — tinh o TIEN TRINH KHONG NHAN.

    ⚠️ ⚠️ `N_test` phai suy tu NGAN SACH TREN MOT O nhan so O MOI NGAY, khong phai tu so
    USER. `5 * n_user/1000` tinh co ra dung so cho ca dev (3) va test (2) — nhung do la
    MAY: risk set loai burn-in va ngay khong lam viec **khac nhau theo tung user**, nen
    khong phai moi user gop mot o moi ngay. Dung cong thuc user se sai o bat ky tap nao
    co phan bo tenure khac.
    ⚠️ Ca ham dung `nap_khong_nhan` -> khoa duoc `N_test` va `hash_hang` cua TEST **truoc
    khi mo nhan**.
    """
    dk = _doc_dang_ky()
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    ra = {}
    for tap in ("dev", "test"):
        d = store.nap_khong_nhan(dk["nhanh"], tap)
        ra[tap] = {"n_o": len(d), "n_ngay": int(d["day"].nunique()),
                   "n_user": int(d["user"].nunique()),
                   "tran_ngay": hop_nhat.tran_ngay_cho_tap(d, B),
                   "hash_hang": hop_nhat.hash_hang(d)}
    return ra


DANG_KY_P9_ND = {
    "ly_do": ("P9 — mo locked test DUNG MOT LAN cho chinh sach A da thang o P8-v2. "
              "Noi tiep p8e, KHONG sua nguoc."),

    "chinh_sach_duy_nhat": {
        "ma": "A",
        "cong_thuc": "max_percentile(copula_goc, vae_goc) -> top-N/ngay",
        "copula": {"ma_tran": "goc", "contamination": 1},
        "vae": {"ma_tran": "goc", "seed": [1, 2, 3, 4, 5], "epochs": 1000,
                "patience": 20, "validation": "10% theo USER, ben trong FIT"},
        "nhanh": ["g3", "g5"],
        "tien_xu_ly": "TienXuLy.fit tren DEV",
        "hieu_chinh_phan_vi": "moc = diem tren CHINH tap FIT (dev)",
        "gop": "max_percentile",
        "risk_score": "KHONG dung",
        "chinh_sach_phat": "top-N/ngay",
        "burn_in_danh_gia": 90,
    },

    # ── PHA HOA: giu nguyen quy tac lich su ──────────────────────────────
    # ⚠️ ⚠️ A duoc do tren development bang `kind="stable"` — dong diem thi GIU THU TU
    #    DONG. Doi sang "user tang dan theo chu cai" se lam chinh sach mang sang P9
    #    KHONG CON LA chinh sach da thang, va muon doi thi phai chay lai A, B, bootstrap
    #    va toan bo so P8-v2. => KHONG DOI.
    #    Da kiem: `nap` va `nap_khong_nhan` cho CUNG thu tu dong o ca dev lan test, nen
    #    `p9_cham` dung loader khong-nhan ma van giu dung pha hoa.
    "pha_hoa": {
        "quy_tac": "giu THU TU DONG cua risk set chuan (kind='stable')",
        "khong_doi_vi": ("Doi tie rule sau khi A da duoc chon = chinh sach P9 khac chinh "
                         "sach da thang tren development."),
        "khoa_bang": "hash_hang cua dev va test, ghi o `so_lieu`",
    },

    "khong_con_lua_chon_model_sau_P9": True,
    "ket_qua_chinh": "top-N/ngay",
    "benchmark_phu": {"k": 385, "ghi_chu": "giu so sanh voi hop dong cu; KHONG phai ket qua chinh"},

    # ── TOLERANCE TAI LAP — dang ky TRUOC khi do ────────────────────────
    "tolerance_tai_lap": {
        "chay_tren": "dev, hai tien trinh sach, qua `_diem_toan_dev`",
        "spearman_toi_thieu": 0.9999,
        "overlap_top_n_toi_thieu": 0.995,
        "dinh_nghia_overlap": "|I1 giao I2| / |I1|  (hai luot cung ngan sach)",
        "ty_le_ngay_khac_toi_da": 0.01,
        "max_lech_phan_vi": 0.005,
        "ly_do_nguong": ("Phep kiem chay tren DEV (~1.229 alert). 0,5% x 1.229 ~ 6 o. "
                         "Hieu ung can do la +4,31 diem ~ 53 o tren dev => 6 o ~ 0,5 diem, "
                         "du nho so voi hieu ung."),
        "luat": {
            "bit_exact": "dat, chay P9",
            "dat_toan_bo_tolerance": "chay P9 VA bao do lech do duoc trong docs/P9.md",
            "khong_dat": ("CHAN P9. Sua tinh tat dinh, tao MAT DANG KY MOI voi hash code "
                          "moi, chay lai phep khong nhan. KHONG sua dang_ky_p9 cu."),
        },
    },

    "bootstrap": {"n_lan": 10000, "don_vi": "user", "seed": 7,
                  "ghi_chu": "chinh sach top-N/ngay AP LAI ben trong tung luot tai lay mau"},

    # ── STOP RULE — khai TRUOC ba ket cuc ───────────────────────────────
    "stop_rule": {
        "chenh_duong_va_CI_loai_0": "XAC NHAN ngoai mau. Giao A.",
        "chenh_duong_nhung_CI_chua_0": "KHONG du bang chung. Giao `copula` don. Bao ca hai so.",
        "chenh_am_hoac_bang_0": "KHONG xac nhan. Giao `copula` don. Ket qua am.",
        "moi_ket_cuc": ("KHONG chon lai model, KHONG doi nguong, KHONG mo test lan hai. "
                        "Khong can Holm moi — P9 chi co MOT chinh sach so voi baseline."),
    },

    "chi_so_bao_cao_bat_buoc": [
        "precision top-N/ngay", "chenh vs copula + CI95 bootstrap 10.000",
        "incident recall", "onset_operational_recall", "TTFA",
        "macro", "recall kb1/kb2/kb3", "top5", "persona_excess",
        "benchmark phu k=385 toan cuc",
    ],

    "quy_trinh": {
        "hai_tien_trinh": ("p9_cham.py KHONG NHAN (chay lai duoc) -> p9_cham_diem.py CO "
                           "NHAN (dung mot lan). Cung mot tien trinh thi loi hua 'khong "
                           "nhin truoc' chi la QUY UOC, khong cuong che duoc."),
        "marker": ("p9_da_mo.json tao EXCLUSIVE (O_EXCL) voi status='started' TRUOC khi nap "
                   "nhan; doi 'completed' sau khi ghi p9.json. Check-then-write khong du: "
                   "hai tien trinh co the cung kiem 'chua ton tai' roi cung ghi."),
        "khong_co_mo_lai": ("Mo lai that su => TOAN BO P9 mang co VI PHAM GIAO THUC trong "
                            "artefact va trong docs/P9.md. `--resume` chi dung khi TOAN BO "
                            "hash cu khop."),
        "join_nhan": "theo (user, day), assert one-to-one, khong thieu, khong thua, hash_hang khop",
    },

    "mon_no_ghi_lai": {
        "cong_1_khong_tai_lap_giua_hai_tien_trinh": (
            "KHONG nam tren duong di cua A (cong cu sang GD4). §7 muc 45 da khoanh vung: "
            "duong ong chung tai lap bit-chinh-xac; cho hong khu tru o NhomDuongOng/iforest."),
        "test_p6_tuong_lai_g2_flake": (
            "`g2` KHONG thuoc ca_nhan = g3+g5. Quarantine bang xfail + BA test duong chung "
            "minh A doc lap voi g2 (tests/test_p9.py). Giai toa do KIEM CHUNG."),
    },

    "khong_doi": [
        "split_users.csv dong bang",
        "features/tien_xu_ly.json va feature_manifest.csv",
        "dang_ky_p8 / p8b / p8c / p8d / p8e — KHONG sua nguoc",
        "§11b nhanh onset-only van chay o P10",
        "KHONG mo lai dac trung, ho mo hinh hay du lieu",
    ],
}


def dang_ky_p9(chi_xem: bool = False) -> dict:
    """Phu luc thu sau — P9. Noi tiep chuoi bam cua p8e."""
    if not DANG_KY_E.exists():
        raise SystemExit("⛔ Chua co dang_ky_p8e.json — chay `--dang-ky-p8e` TRUOC.")
    noi_dung = dict(DANG_KY_P9_ND)
    noi_dung["dang_ky_p8e_goc"] = json.loads(
        DANG_KY_E.read_text(encoding="utf-8"))["hash_dang_ky"]
    noi_dung["so_lieu"] = _so_lieu_p9_khong_nhan()
    noi_dung["source_hashes"] = _bam_nguon()
    noi_dung["N_test"] = noi_dung["so_lieu"]["test"]["tran_ngay"]
    h = _bam(noi_dung)

    sl, cs = noi_dung["so_lieu"], noi_dung["chinh_sach_duy_nhat"]
    print(f"\n  ══ PHU LUC DANG KY P9 — MO LOCKED TEST MOT LAN ══   hash {h[:16]}…")
    print(f"  noi tiep p8e: {noi_dung['dang_ky_p8e_goc'][:16]}…\n")
    print(f"  CHINH SACH DUY NHAT: {cs['cong_thuc']}")
    print(f"     copula {cs['copula']['ma_tran']}/c{cs['copula']['contamination']}  ·  "
          f"vae {cs['vae']['ma_tran']} {len(cs['vae']['seed'])} seed × {cs['vae']['epochs']} epoch  ·  "
          f"nhanh {'+'.join(cs['nhanh'])}  ·  risk score: {cs['risk_score']}")
    print(f"     pha hoa: {noi_dung['pha_hoa']['quy_tac']}\n")
    print(f"  {'tap':<6}{'n_o':>9}{'n_ngay':>8}{'n_user':>8}{'tran/ngay':>11}   hash_hang")
    for tap in ("dev", "test"):
        s = sl[tap]
        print(f"  {tap:<6}{s['n_o']:>9,}{s['n_ngay']:>8}{s['n_user']:>8}"
              f"{s['tran_ngay']:>11}   {s['hash_hang']}")
    print(f"\n  N_test = {noi_dung['N_test']}   (suy tu ngan sach tren MOT O × so O moi ngay, "
          f"KHONG tu so user)")
    tl = noi_dung["tolerance_tai_lap"]
    print(f"\n  TOLERANCE TAI LAP (khoa TRUOC khi do):")
    print(f"     Spearman >= {tl['spearman_toi_thieu']}  ·  overlap top-N >= "
          f"{tl['overlap_top_n_toi_thieu']*100:.1f}%  ·  ngay khac <= "
          f"{tl['ty_le_ngay_khac_toi_da']*100:.0f}%  ·  max|Δ| <= {tl['max_lech_phan_vi']}")
    print(f"\n  STOP RULE:")
    for k2, v in noi_dung["stop_rule"].items():
        if k2 != "moi_ket_cuc":
            print(f"     {k2:<32} -> {v}")
    print(f"     >>> {noi_dung['stop_rule']['moi_ket_cuc']}")
    thieu = [t for t, v in noi_dung["source_hashes"].items() if v is None]
    print(f"\n  source_hashes: {len(noi_dung['source_hashes'])} tep tren duong thuc thi cua A")
    if thieu:
        print(f"     ⚠️ CHUA CO: {', '.join(thieu)}  -> phai viet xong TRUOC khi ghi dang ky")
    print()

    if chi_xem:
        print("  (--xem: KHONG ghi, KHONG noi chuoi bam)\n")
        return noi_dung
    if thieu:
        raise SystemExit(
            f"⛔ {len(thieu)} tep tren duong thuc thi chua ton tai: {', '.join(thieu)}.\n"
            "   Dang ky phai bam DUNG doan code se chay. Viet xong roi ghi dang ky.")

    RA.mkdir(parents=True, exist_ok=True)
    truoc = None
    if LICH_SU.exists():
        dong = [x for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
        truoc = json.loads(dong[-1])["hash"] if dong else None
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"), "hash": h,
                            "hash_truoc": truoc, "loai": "p9_mo_locked_test",
                            "python": platform.python_version()}, ensure_ascii=False) + "\n")
    noi_dung["hash_dang_ky"] = h
    DANG_KY_P9.write_text(json.dumps(noi_dung, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  da ghi {DANG_KY_P9.name} + noi vao {LICH_SU.name}\n")
    return noi_dung



def _doc_dang_ky() -> dict:
    if not DANG_KY.exists():
        raise SystemExit(
            "⛔ Chua co dang_ky_p8.json. Chay `python models/ensemble.py --dang-ky` TRUOC — "
            "cau hinh phai ton tai truoc khi nhin bat ky ket qua nao (§P8-0)."
        )
    return json.loads(DANG_KY.read_text(encoding="utf-8"))


def _kiem_chuoi_bam() -> bool:
    """Chuoi bam con nguyen ven khong. Sua mot dong cu -> DUT chuoi."""
    if not LICH_SU.exists():
        return False
    dong = [json.loads(x) for x in LICH_SU.read_text(encoding="utf-8").splitlines() if x.strip()]
    for i in range(1, len(dong)):
        if dong[i]["hash_truoc"] != dong[i - 1]["hash"]:
            return False
    return bool(dong)


def _hash_khoa_risk_set() -> str | None:
    """MD5 cua `khoa_risk_set.parquet` — `None` neu artefact chua duoc dung."""
    from ueba.store import KHOA_RISK_SET
    if not KHOA_RISK_SET.exists():
        return None
    return hashlib.md5(KHOA_RISK_SET.read_bytes()).hexdigest()


def _ghi(khoa: str, gt) -> None:
    """GOP vao JSON, khong ghi de — chay le tung phep khong duoc xoa ket qua cu (§7 muc)."""
    RA.mkdir(parents=True, exist_ok=True)
    S = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    S[khoa] = gt
    S["hash_dang_ky"] = _doc_dang_ky()["hash_dang_ky"]
    S["chuoi_bam_nguyen_ven"] = _kiem_chuoi_bam()
    # ⚠️ Xuat xu cua DU LIEU, khong chi cua dang ky. Hai lan chay cung `hash_dang_ky` van
    #    co the doc hai `khoa_risk_set.parquet` khac nhau (dung lai burn-in, doi split…) va
    #    khong gi trong artefact chi ra dieu do. Bam chinh tep khoa thi mot bo khoa lac cho
    #    bi phat hien thay vi duoc dung nham (§7 muc 21, cung ly do voi sidecar cua cache).
    S["hash_khoa_risk_set"] = _hash_khoa_risk_set()
    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ P8a
def chay_backtest(dev, cot, dk) -> None:
    bt = dk["backtest"]
    print("\n  P8a — BACKTEST NGUONG ONLINE (FIT → CALIB → TEST, horizon roi nhau)", flush=True)
    print("     ⚠️ refit CA tien xu ly, copula VA 5 seed VAE trong TUNG horizon —"
          " cache toan dev khong dung duoc o day", flush=True)
    t0 = time.time()
    tao_bo = hop_nhat.tao_bo_cham_ensemble(cot, seeds=tuple(dk["vae_seed"]),
                                           epochs=dk["vae_epochs"], cach=dk["gop"])
    r = phan_chung.backtest_van_hanh(
        dev, cot, tao_bo, B=dk["ngan_sach_chinh_alert_moi_ngay"],
        f0=bt["f0"], n_calib=bt["n_calib"], n_test=bt["n_test"],
        cooldown_ngay=bt["cooldown_ngay"])
    _ghi("backtest", r)
    for h in r["horizon"]:
        print(f"\n   moc {h['moc']}  test {h['n_o_test']:,} o · {h['n_user_test']} user"
              f" · duong {h['n_duong_test']} · muc tieu {h['muc_tieu_alert_moi_ngay']:.2f}"
              f" alert/ngay · tran {h['tran_ngay']} · du_mau {h['du_mau']}")
        for ten, c in h["co_che"].items():
            t, s = c["truoc_tran"], c["sau_tran"]
            p = (f"{c['precision']*100:5.2f}% ({c['n_bat']}/{s['n_canh_bao']})"
                 if c["du_mau"] else "  n/a  ")
            print(f"     {ten:<20} truoc tran {t['alert_moi_ngay']:5.2f}/ngay"
                  f" (P95 {t['p95']:.0f}, max {t['max']:2})"
                  f" · do_troi {c['do_troi']:.2f} · tran cat {c['n_bi_tran_cat']:3}"
                  f" · sau tran {s['alert_moi_ngay']:4.2f} · p {p}")
    print(f"\n  P8a xong trong {time.time()-t0:.0f}s", flush=True)


# ------------------------------------------------------------- P8b + P8c
def chay_chinh(dev, cot, dk) -> None:
    print("\n  P8b+c — CAU HINH CHINH (da dong bang, khong chon lai)", flush=True)
    t0 = time.time()
    p_cop, p_vae, ens = _diem_toan_dev(dev, cot, dk)

    k = CFG.k_ngan_sach(dk["ngan_sach_chinh_alert_moi_ngay"], "dev")
    ra = {"k_ngan_sach": k, "n_o": len(dev), "diem_md5": {}}
    for ten, diem in (("copula", p_cop), ("ensemble_F1", ens)):
        b = danh_gia.bang_day_du(dev, diem, k=k, boot=False)
        lo, hi = bootstrap_theo_user(dev, diem, k)
        kp = b["precision_khoi_phat"]
        n_on = int(round(kp["ky_vong"] * kp["k_phay"]))
        wlo, whi = khoang_wilson(n_on, kp["k_phay"])
        ra[ten] = {
            "p_at_k": b["precision_at_k"]["ky_vong"], "p_at_k_ci95_user": [lo, hi],
            "onset_n": n_on, "onset_k": kp["k_phay"], "onset": kp["ky_vong"],
            "onset_ci95_wilson": [wlo, whi],
            "incident": [b["incident_recall"]["bat"], b["incident_recall"]["tong"]],
            "macro_recall": b["macro_recall"], "recall_kich_ban": b["recall_theo_kich_ban"],
            "top5_ty_le": b["tap_trung_canh_bao"]["top5_user_chiem_ty_le"],
            "lift_role": b["tap_trung_canh_bao"]["role_tap_trung_nhat_lift"],
        }
        ra["diem_md5"][ten] = dau_van_tay(diem)
    # ★ Phat bieu (b): CO bang chung thong ke rang ensemble hon copula khong?
    #   ⚠️ KHONG duoc suy tu viec hai CI BIEN chong nhau — do la loi doc CI kinh dien.
    #   Phai bootstrap CO CAP tren CUNG mau tai lay, va lay CI cua CHENH LECH.
    ra["chenh_lech_cap"] = bootstrap_cap_theo_user(dev, p_cop, ens, k)
    cl = ra["chenh_lech_cap"]
    print(f"\n  paired bootstrap (theo user, {cl['n_lan']} lan): chenh lech p@k"
          f" {cl['trung_binh']*100:+.3f} diem, CI95 [{cl['ci95'][0]*100:+.3f} .."
          f" {cl['ci95'][1]*100:+.3f}]  -> co bang chung: {cl['co_bang_chung']}")

    # sensitivity — bao cao de doc, KHONG duoc thay cau hinh chinh (§P8c)
    ra["sensitivity_gop"] = {}
    for cach in ("F2",):                 # F3 can >= 3 tin hieu; nhanh chinh chi co 2
        g = hop_nhat.gop({"copula": p_cop, "vae": p_vae}, cach)
        kp = precision_ngay_khoi_phat(dev, g)
        ra["sensitivity_gop"][cach] = {
            "p_at_k": precision_at_k(g, dev["y_event"], k).ky_vong,
            "onset_n": int(round(kp.ky_vong * kp.k)), "onset_k": kp.k}
    ra["dat_guardrail"] = _cham_guardrail(ra, dk["guardrail"])
    _ghi("chinh", ra)

    print(f"\n{'':>16}{'copula':>12}{'ensemble F1':>14}   nguong")
    g = dk["guardrail"]
    dong = [("p@k", "p_at_k", "%", f"≥ {ra['copula']['p_at_k']*100:.2f}%"),
            ("onset", "onset_n", "/42", f"≥ {g['onset_toi_thieu_tren_42']}/42"),
            ("incident", "incident", "", f"≥ {g['incident_toi_thieu_tren_42']}/42"),
            ("macro", "macro_recall", "%", f"≥ {g['macro_toi_thieu']*100:.1f}%"),
            ("top5", "top5_ty_le", "%", f"≤ {g['top5_toi_da']*100:.0f}%"),
            ("lift_role", "lift_role", "×", f"≤ {g['lift_role_toi_da']}×")]
    for ten, kh, dv_, ng in dong:
        def f(x):
            v = x[kh]
            if kh == "incident":
                return f"{v[0]}/{v[1]}"
            if kh == "onset_n":
                return f"{v}/{x['onset_k']}"
            return f"{v*100:.2f}%" if dv_ == "%" else (f"{v:.2f}×" if dv_ == "×" else str(v))
        print(f"  {ten:<14}{f(ra['copula']):>12}{f(ra['ensemble_F1']):>14}   {ng}")
    print(f"\n  >>> DAT GUARDRAIL: {ra['dat_guardrail']['dat']}"
          f"   (truot: {ra['dat_guardrail']['truot'] or 'khong'})")
    print(f"  P8b+c xong trong {time.time()-t0:.0f}s", flush=True)


def _cham_guardrail(ra: dict, g: dict) -> dict:
    c, e = ra["copula"], ra["ensemble_F1"]
    truot = []
    if e["p_at_k"] < c["p_at_k"]:
        truot.append("p@k")
    if e["onset_n"] < g["onset_toi_thieu_tren_42"]:
        truot.append("onset")
    if e["incident"][0] < g["incident_toi_thieu_tren_42"]:
        truot.append("incident")
    if e["macro_recall"] < g["macro_toi_thieu"]:
        truot.append("macro")
    for kb, v in e["recall_kich_ban"].items():
        if (c["recall_kich_ban"][kb] - v) * 100 > g["kb_giam_toi_da_diem"]:
            truot.append(f"kb{kb}")
    if e["top5_ty_le"] > g["top5_toi_da"]:
        truot.append("top5")
    if e["lift_role"] > g["lift_role_toi_da"]:
        truot.append("lift_role")
    return {"dat": not truot, "truot": truot}


def _diem_toan_dev(dev, cot, dk) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Phan vi copula · VAE-5-seed · ensemble tren TOAN dev — co CACHE kem sidecar.

    ⚠️ Pham vi = `toan_dev`, ghi thang vao sidecar. Cache nay **chi** dung cho so in-sample;
    backtest va OOF phai refit trong tung horizon/fold (`tao_bo_cham_ensemble`). `diem_md5`
    bam KET QUA, no khong chung minh NGUON GOC — nen sidecar phai mang du hash de mot bo
    cache lac cho bi phat hien thay vi duoc dung nham (§7 muc 21).
    """
    from ueba.models import tao

    thu_muc = RA / "diem"
    thu_muc.mkdir(parents=True, exist_ok=True)
    van_tay = {
        "pham_vi": "toan_dev", "nhanh": dk["nhanh"], "gop": dk["gop"],
        "vae_seed": dk["vae_seed"], "vae_epochs": dk["vae_epochs"],
        "n_o": len(dev), "hash_dang_ky": dk["hash_dang_ky"],
        "hang_md5": hashlib.md5(
            ",".join(f"{u}|{pd.Timestamp(d).date()}"
                     for u, d in zip(dev["user"], dev["day"])).encode()).hexdigest()[:12],
    }
    p_npy = thu_muc / "p8_copula__toan_dev.npy"
    v_npy = thu_muc / "p8_vae5__toan_dev.npy"
    s_npy = thu_muc / "p8_ensemble__toan_dev.npy"
    side = thu_muc / "p8__toan_dev.json"
    if side.exists() and all(p.exists() for p in (p_npy, v_npy, s_npy)):
        cu = json.loads(side.read_text(encoding="utf-8"))
        if all(cu.get(k) == v for k, v in van_tay.items()):
            print("     dung lai diem da cache (sidecar KHOP)", flush=True)
            return np.load(p_npy), np.load(v_npy), np.load(s_npy)
        print("     ⚠️ sidecar KHONG khop -> tinh lai (khong duoc dung cache lac cho)",
              flush=True)

    s = TienXuLy.fit(dev, cot)
    X = s.ap_dung(dev).to_numpy(np.float64)
    p_cop = thu_hang_giua(tao("copula").fit(X).diem(X))
    dv = {}
    for sd in dk["vae_seed"]:
        m = tao("vae", epochs=dk["vae_epochs"], seed=sd)
        m.ghi_log = False
        m.fit(X, user=dev["user"].to_numpy())
        dv[sd] = m.diem(X)
        print(f"     VAE seed {sd} xong", flush=True)
    p_vae = hop_nhat.gop_seed(dv)
    s_tt = hop_nhat.gop({"copula": p_cop, "vae": p_vae}, dk["gop"])
    np.save(p_npy, p_cop); np.save(v_npy, p_vae); np.save(s_npy, s_tt)
    van_tay |= {"copula_md5": dau_van_tay(p_cop), "vae5_md5": dau_van_tay(p_vae),
                "ensemble_md5": dau_van_tay(s_tt),
                "thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S")}
    side.write_text(json.dumps(van_tay, ensure_ascii=False, indent=1), encoding="utf-8")
    return p_cop, p_vae, s_tt


def _do_hang_doi(dev, hd, kp, k_onset) -> dict:
    """Do MOT danh sach canh bao. Tach ro `recall` voi `precision` — hai thu khac nhau."""
    y = dev["y_event"].to_numpy().astype(bool)
    kb = dev["kich_ban"].to_numpy()
    u = dev["user"].to_numpy()
    idx = hd["_i"].to_numpy() if "_i" in hd else hd
    ins_bat = len(set(u[idx][y[idx]]))
    ins_tong = len(set(u[y]))
    rec = {}
    for b in np.unique(kb[y]):
        m = y & (kb == b)
        rec[int(b)] = float(np.isin(np.flatnonzero(m), idx).sum() / m.sum())
    return {"n_canh_bao": int(len(idx)), "precision": float(y[idx].mean()),
            "onset_recall_n": int(kp[idx].sum()), "onset_recall_k": int(k_onset),
            "incident": [ins_bat, ins_tong],
            "recall_kich_ban": rec,
            "macro_recall": float(np.mean(list(rec.values()))) if rec else float("nan")}


# ------------------------------------------------------------------ P8d
def chay_rui_ro(dev, cot, dk, nen_diem: str = "ensemble_F1") -> None:
    """Tang rui ro. `nen_diem` chon DIEM NEN ma tang nay chay TREN.

    ⚠️ ⚠️ TAI SAO THAM SO NAY TON TAI. Ban dau ham nay LUON chay tren `s_tt` = ensemble F1.
       Nhung GD5 da LOAI ensemble; cau hinh giu lai la `copula` don. Nghia la `+3,01` diem,
       ket luan *"cooldown co hai"*, va lua chon top-N/ngay DEU dung tren mot diem so
       KHONG CON TON TAI. Do khong phai mot so lac quan — do la mot so cua thi nghiem khac.

    ⚠️ Va viec doi nen KHONG phai "chon lai cau hinh theo ket qua": diem nen duoc quyet
       boi ket qua GD5 da dang ky truoc, khong boi con so cua chinh tang rui ro.

    ⚠️ Con mot buoc nua CHUA lam (P8-v2 §7): neu chinh sach thang cuoi cung la
       `max(copula, vae)` thi tang rui ro phai duoc dung tu CHINH diem do, khong phai tu
       `copula`. Do la ly do ham nay nhan tham so thay vi hardcode lan thu hai.
    """
    print(f"\n  P8d — HAI DIEM DAU RA + hang doi duoi TRAN NGAY   [nen = {nen_diem}]",
          flush=True)
    S = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if "chinh" not in S:
        raise SystemExit("⛔ chay `--phep chinh` truoc — P8d dung diem cua cau hinh chinh")
    t0 = time.time()
    p_cop, p_vae, s_ens = _diem_toan_dev(dev, cot, dk)
    NEN = {"ensemble_F1": s_ens, "copula": p_cop, "vae": p_vae,
           "max_percentile": np.maximum(p_cop, p_vae)}
    if nen_diem not in NEN:
        raise SystemExit(f"⛔ nen_diem khong hop le: {nen_diem} (co: {sorted(NEN)})")
    s_tt = NEN[nen_diem]

    rr = dk["rui_ro"]
    q = float(np.quantile(s_tt, rr["phan_vi_q"]))
    kp = nhan_ngay_khoi_phat(dev)
    k_on = int(kp.sum())
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    tran = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(dev) / dev["day"].nunique())))

    # ⚠️ ⚠️ DOI CHUNG BAT BUOC: hang TUC THOI MOT MINH, duoi CUNG tran ngay.
    #    Thieu no thi khong tach duoc *chi phi cua TRAN* khoi *chi phi cua hang tich luy*:
    #    ensemble xep hang toan cuc tai k=1.230 va hang doi bi ep chon top-3 MOI NGAY la hai
    #    bai toan khac nhau, so thang hai con so do la so lech.
    chi_tt = []
    for _, g in dev.assign(_i=np.arange(len(dev)), _s=s_tt).groupby("day", sort=True):
        chi_tt += g.nlargest(tran, "_s")["_i"].tolist()
    chi_tt = np.asarray(sorted(chi_tt))
    ra = {"nen_diem": nen_diem, "nen_diem_md5": dau_van_tay(s_tt),
          "q": q, "cau_hinh": rr, "tran_ngay": tran, "k_onset": k_on,
          "doi_chung_chi_tuc_thoi": _do_hang_doi(dev, chi_tt, kp, k_on), "dang": {}}
    d0 = ra["doi_chung_chi_tuc_thoi"]
    print(f"     ⭐ DOI CHUNG chi hang tuc thoi (tran {tran}/ngay): {d0['n_canh_bao']:,} canh bao"
          f" · p {d0['precision']*100:5.2f}% · onset recall {d0['onset_recall_n']}/{k_on}"
          f" · incident {d0['incident'][0]}/{d0['incident'][1]}"
          f" · macro {d0['macro_recall']*100:.2f}%", flush=True)

    for dang in ("R3", "R1", "R2", "R4"):
        r = hop_nhat.diem_tich_luy(dev, s_tt, q=q, W=rr["W"], gamma=rr["gamma"], dang=dang)
        hd = hop_nhat.hang_doi_theo_ngay(dev, s_tt, thu_hang_giua(r), B=tran)
        per = hd.groupby("day").size()
        d = _do_hang_doi(dev, hd, kp, k_on)
        d |= {"alert_moi_ngay": float(per.mean()), "max": int(per.max()),
              "theo_hang": {h: _do_hang_doi(dev, hd[hd["hang"] == h], kp, k_on)
                            for h in ("tuc_thoi", "tich_luy")}}
        ra["dang"][dang] = d
        tt, tl = d["theo_hang"]["tuc_thoi"], d["theo_hang"]["tich_luy"]
        print(f"     {dang}: {d['n_canh_bao']:,} cb · p {d['precision']*100:5.2f}%"
              f" · onset recall {d['onset_recall_n']}/{k_on}"
              f" · incident {d['incident'][0]}/{d['incident'][1]}"
              f" · macro {d['macro_recall']*100:.2f}%"
              f"  | tich_luy: p {tl['precision']*100:.2f}%"
              f" onset {tl['onset_recall_n']} incident {tl['incident'][0]}"
              f" kb2 {tl['recall_kich_ban'].get(2, float('nan'))*100:.1f}%", flush=True)
    # ⚠️ Ghi vao KHOA RIENG theo nen, khong de ban `copula` ghi de ban `ensemble_F1`:
    #    hai ban do la HAI thi nghiem khac nhau, khong phai hai lan chay cua mot thi nghiem.
    _ghi("rui_ro" if nen_diem == "ensemble_F1" else f"rui_ro__{nen_diem}", ra)
    print(f"\n  ⚠️ `onset_recall_n` la RECALL (trong so canh bao phat ra, phu duoc may ngay"
          f" khoi phat) — KHONG so duoc voi `onset` cua `--phep chinh`, cai do la"
          f" precision@42.")
    print(f"  P8d xong trong {time.time()-t0:.0f}s", flush=True)


# ══════════════════════════════════════════════════ GD4 — VONG THAM DO
def bang_khong_nhan(dev: pd.DataFrame) -> pd.DataFrame:
    """Bo VAT LY moi cot nhan truoc khi vao vong tham do.

    ⚠️ `assert cot_dac_trung ∩ COT_CAM = ∅` mot minh khong ngan duoc duong ong doc nhan o
    cho khac. Tach bang CAU TRUC: `--phep tham_do` chi bao gio nhan duoc bang DA BO nhan,
    va nhan chi duoc join lai o `--phep cheo_ma_tran` (GD5).
    """
    bo = [c for c in hop_nhat.COT_CAM_THAM_DO if c in dev.columns]
    return dev.drop(columns=bo)


def chay_tham_do(dev, cot, dk) -> None:
    """GD4 — sang ung vien KHONG NHAN, theo tang, roi greedy hai chi so.

    ⚠️ Ham nay chay tren `bang_khong_nhan(dev)`. Neu ai do lam no doc `y_event` thi
    `KeyError` chu khong phai mot ket qua sai im lang.
    """
    from ueba.models import tao
    from ueba.preprocess import TienXuLy
    from ueba.models.co_ban import MaTranThuHang

    b = json.loads(DANG_KY_B.read_text(encoding="utf-8"))
    uv = b["ung_vien"]
    NGAU_NHIEN = {"iforest", "vae"}          # mo hinh co seed -> gop 5 seed theo phan vi
    print(f"\n  GD4 — VONG THAM DO  (dang ky {b['hash_dang_ky'][:12]}…)", flush=True)
    print(f"     {uv['n_cau_hinh_logic']} cau hinh logic · {uv['n_cau_hinh_fit']} lan fit"
          f" · KHONG nhin nhan", flush=True)

    kn = bang_khong_nhan(dev)
    assert not (set(hop_nhat.COT_CAM_THAM_DO) & set(kn.columns)), "bang van con cot nhan"

    # ── BON vung theo THOI GIAN, moc doc TU DANG KY (khong hardcode) ────
    ps = b["tach_vat_ly_khong_nhan"]["probe_split"]
    ngay = np.sort(kn["day"].unique())
    c1 = ngay[int(len(ngay) * ps["fit_som_den_ty_le"])]
    c2 = ngay[int(len(ngay) * ps["fit_muon_den_ty_le"])]
    i2 = int(np.searchsorted(ngay, c2)) + 1
    c3 = ngay[min(i2 + ps["history_ngay_lam_viec"] - 1, len(ngay) - 1)]
    m_som = (kn["day"] <= c1).to_numpy()
    m_muon = ((kn["day"] > c1) & (kn["day"] <= c2)).to_numpy()
    m_hist = ((kn["day"] > c2) & (kn["day"] <= c3)).to_numpy()
    m_probe = (kn["day"] > c3).to_numpy()
    fit_df = kn[m_som | m_muon]
    hop_nhat.assert_probe_roi_fit(fit_df, kn[m_probe])
    hop_nhat.assert_probe_roi_fit(fit_df, kn[m_hist])   # HISTORY cung NGOAI vung fit
    print(f"     FIT-som {m_som.sum():,} · FIT-muon {m_muon.sum():,} · "
          f"HISTORY {m_hist.sum():,} ({ps['history_ngay_lam_viec']} ngay) · "
          f"PROBE {m_probe.sum():,} o", flush=True)
    print(f"     ⚠️ HISTORY nam NGOAI ca hai vung fit — neu lich su cua `khoi_phat` lay tu "
          f"FIT-muon thi hai model khong con do trong dieu kien tuong duong", flush=True)

    _UV: dict = {}
    _NHOM: list = []
    ket = {"hash_dang_ky": b["hash_dang_ky"], "n_probe": int(m_probe.sum()),
           "n_history": int(m_hist.sum()), "hash_probe": hop_nhat.hash_hang(kn[m_probe]),
           "hash_history": hop_nhat.hash_hang(kn[m_hist]),
           "vung": {"fit_som_den": str(pd.Timestamp(c1).date()),
                    "fit_muon_den": str(pd.Timestamp(c2).date()),
                    "history_den": str(pd.Timestamp(c3).date()),
                    "probe_tu": str(pd.Timestamp(ngay[min(int(np.searchsorted(ngay, c3)) + 1, len(ngay) - 1)]).date())},
           "ung_vien": {}, "diem": {}}

    for mo_hinh in uv["mo_hinh"]:
        for ma_tran in uv["ma_tran"]:
            for nhanh in uv["nhanh"]:
                cot_n = phan_chung.cot_cua_nhanh(["g3", "g5"] if nhanh == "ca_nhan"
                                                 else ["g1", "g2", "g3", "g4", "g5"])

                n_seed = uv["iforest_n_seed"] if mo_hinh in NGAU_NHIEN else 1
                # ⚠️ MOT nhom = MOT lan fit, dung nhu dang ky cam ket. Xem docstring
                #    `hop_nhat.NhomDuongOng`: ban sua loi "khong doc `bien_doi_diem`" da
                #    lam moi bien the tu fit lay, tuc 88 lan fit thay vi 44.
                nhom = hop_nhat.NhomDuongOng(mo_hinh, ma_tran, cot_n, n_seed)
                _NHOM.append(nhom)

                for bd in uv["bien_doi_diem"]:
                    # ⚠️ Duong ong PHAI doc `bd` — ban truoc khong doc, nen `tho` va
                    #    `khoi_phat` sinh CUNG mot diem va 56 ung vien that ra chi co 28.
                    u = hop_nhat.UngVien(
                        mo_hinh=mo_hinh, ma_tran=ma_tran, nhanh=nhanh, bien_doi_diem=bd,
                        contamination=1, cot_dac_trung=tuple(cot_n),
                        tao_duong_ong=nhom.duong_ong(bd),
                        hash_hang_fit=hop_nhat.hash_hang(kn[m_som | m_muon]),
                        hash_hang_probe=ket["hash_probe"])
                    _UV[u.ma] = u
                    ket["ung_vien"][u.ma] = {
                        "mo_hinh": u.mo_hinh, "ma_tran": u.ma_tran, "nhanh": u.nhanh,
                        "bien_doi_diem": u.bien_doi_diem, "contamination": u.contamination,
                        "n_cot": len(u.cot_dac_trung), "n_seed": n_seed,
                        "ho_thuat_toan": hop_nhat.HO_THUAT_TOAN[u.mo_hinh],
                        "hash_hang_fit": u.hash_hang_fit,
                        "hash_hang_probe": u.hash_hang_probe}
    n_fit = sum(1 for v in ket["ung_vien"].values()
                if v["bien_doi_diem"] == "tho") * 1
    n_fit_that = sum(v["n_seed"] for v in ket["ung_vien"].values()
                     if v["bien_doi_diem"] == "tho")
    ket["n_lan_fit_that"] = n_fit_that
    print(f"     da dung {len(ket['ung_vien'])} UngVien co xuat xu · "
          f"{n_fit} cau hinh fit · {n_fit_that} LAN FIT that (iforest x5 seed)", flush=True)

    # ── 4A→4C: cong HOP LE & ON DINH, chay theo TANG de loai som ─────────
    cd = b["chon_doi_tac"]["bao_hoa_loai_bo"]
    som, muon, hist, probe = kn[m_som], kn[m_muon], kn[m_hist], kn[m_probe]
    ng = {"nguong_bootstrap": b["cong_hop_le_on_dinh"]["spearman_bootstrap_min"],
          "nguong_jaccard": b["cong_hop_le_on_dinh"]["jaccard_thoi_gian_min"],
          "nguong_phan_biet": b["cong_hop_le_on_dinh"]["ty_le_phan_biet_min"],
          "nguong_top5": b["cong_hop_le_on_dinh"]["top5_max"]}
    diem, song = {}, {}
    for ma, u in _UV.items():
        r = hop_nhat.cong_hop_le_ung_vien(u, som, muon, hist, probe, **ng)
        d = r.pop("diem_probe", None)
        ket["ung_vien"][ma]["cong_1"] = r
        if r["dat"]:
            song[ma], diem[ma] = u, d
        if r.get("loai_cau_truc"):
            print(f"     ⊘ {ma:<42}LOAI-CAU-TRUC ({r['ly_do_loai'][:44]}…)", flush=True)
            continue
        print(f"     {'✓' if r['dat'] else '✗'} {ma:<42}"
              f"{'4A' if not r['qua_4A'] else ('4B' if not r.get('qua_4B', True) else ('4C' if not r.get('qua_4C', True) else 'DAT'))}",
              flush=True)
    n_cau_truc = sum(1 for v in ket["ung_vien"].values()
                     if (v.get("cong_1") or {}).get("loai_cau_truc"))
    print(f"\n     qua cong ①: {len(song)}/{len(_UV)} ung vien"
          f"   (trong do {n_cau_truc} bi loai vi CAU TRUC, khong vi diem)", flush=True)
    ket["n_qua_cong_1"] = len(song)
    ket["n_loai_cau_truc"] = n_cau_truc

    # ── 4D: da dang — HAI chi so, roi greedy ────────────────────────────
    # ⚠️ Hat giong doc TU DANG KY, khong hardcode. No da doi mot lan (p8d) va lan doi do
    #    phai truy nguoc duoc — hardcode thi lich su nam trong `git log` chu khong nam
    #    trong chuoi bam, va chuoi bam moi la thu duoc kiem.
    hat = (json.loads(DANG_KY_D.read_text(encoding="utf-8"))["hat_giong_moi"]
           if DANG_KY_D.exists() else "copula/goc/ca_nhan/tho/c1")
    ket["hat_giong"] = hat
    ket["hat_giong_nguon"] = ("dang_ky_p8d.json" if DANG_KY_D.exists()
                              else "mac dinh (chua co p8d)")
    if hat not in diem:
        print(f"     ⛔ HAT GIONG `{hat}` TRUOT cong ① — day la phat hien lon hon moi thu "
              f"khac trong vong nay. Dung.", flush=True)
        ket["hat_giong_truot_cong_1"] = True
    else:
        g = hop_nhat.chon_thanh_phan(
            diem, hat, n_o=len(probe), ung_vien=song,
            nguong_spearman=cd["spearman_lon_hon"], nguong_jaccard=cd["jaccard_lon_hon"],
            toi_da=3, muc_ngan_sach=tuple(cd["o_ca_ba_ngan_sach"]))
        ket["greedy"] = {k2: v for k2, v in g.items() if k2 != "nhat_ky"}
        ket["greedy"]["nhat_ky"] = [{k3: v3 for k3, v3 in x.items() if k3 != "bang"}
                                    for x in g["nhat_ky"]]
        ket["greedy"]["bang_day_du"] = g["nhat_ky"]
        print(f"     X1 = {g['X1']}   X2 = {g['X2']}", flush=True)
        if g["X1"] is None:
            print("     ⇒ KHONG tim thay doi tac bo sung ⇒ dong P8 voi ket luan am "
                  "(dang ky: giu copula don + top-N/ngay)", flush=True)
    # ── doi chieu dang ky <-> THUC TE, khong phai dang ky <-> giay to ────
    # ⚠️ ⚠️ Ban truoc cua khoi nay dem `sum(n_seed for uv if bien_doi_diem == "tho")`.
    #    Con so do duoc SUY RA tu chinh cau truc danh sach ung vien, nen no bang 44 du
    #    runtime co fit 44 hay 88 lan — mot phep kiem xanh vinh vien. Hai so duoi day
    #    lay tu bo dem cua `NhomDuongOng`, tuc tu dieu DA XAY RA.
    # ── GHI TRUOC, KIEM SAU ───────────────────────────────────────────────
    # ⚠️ ⚠️ Thu tu nay la co y va no da phai tra gia de hoc. Ban truoc chay `assert` doi
    #    chieu bo dem NGAY TRUOC `_ghi()`; `assert` no vi mot gia dinh sai cua chinh no,
    #    va **35 phut GPU cung toan bo diem so bi vut di** du khong con so nao trong do
    #    sai. Mot phep kiem khong duoc pha huy ket qua ma no dang kiem.
    ket["fit_runtime"] = {
        "n_cau_hinh_fit_dang_ky": uv["n_cau_hinh_fit"], "n_nhom": len(_NHOM),
        "n_goi_fit": sum(n.n_goi_fit for n in _NHOM),
        "n_base_fit_moi": sum(n.n_base_fit_moi for n in _NHOM),
        "n_base_dung_lai": sum(n.n_base_dung_lai for n in _NHOM),
        "n_detector_fit_moi": sum(n.n_detector_fit_moi for n in _NHOM),
        "n_detector_fit_tiet_kiem": sum(n.n_detector_fit_tiet_kiem for n in _NHOM),
        "theo_nhom": [n.kiem_chia_se(n_bien_the=len(uv["bien_doi_diem"]))
                      for n in _NHOM]}
    fr = ket["fit_runtime"]
    fr["moi_nhom_dang_thuc_so_hoc"] = all(x["dang_thuc_so_hoc"] for x in fr["theo_nhom"])
    fr["nhom_nghi_ngo_khong_chia_se"] = [
        f"{x['mo_hinh']}/{x['ma_tran']}" for x in fr["theo_nhom"]
        if x["nghi_ngo_khong_chia_se"]]
    _ghi("tham_do", ket)

    print(f"     fit THAT: {fr['n_goi_fit']} lan goi · {fr['n_base_fit_moi']} lat fit moi · "
          f"{fr['n_base_dung_lai']} dung lai  ⇒  {fr['n_detector_fit_moi']} loi goi "
          f"`.fit()`, tiet kiem {fr['n_detector_fit_tiet_kiem']}", flush=True)
    print(f"               ({len(_NHOM)} nhom · dang ky {uv['n_cau_hinh_fit']} cau-hinh-fit "
          f"· dang thuc so hoc: {fr['moi_nhom_dang_thuc_so_hoc']})", flush=True)
    if fr["nhom_nghi_ngo_khong_chia_se"]:
        print(f"     ⚠️ NGHI NGO khong chia se fit: {fr['nhom_nghi_ngo_khong_chia_se']}",
              flush=True)
    # ⚠️ Ti le dung lai KHONG phai 1:1 vi cong ① THOAT SOM — mot bien the truot 4A chi fit
    #    1 lat, bien the kia di het 4B/4C nen fit 5 lat. Do la hanh vi dung.
    assert sum(n.n_seed for n in _NHOM) == uv["n_cau_hinh_fit"], (
        f"so cau-hinh-fit {sum(n.n_seed for n in _NHOM)} != dang ky "
        f"{uv['n_cau_hinh_fit']} — dang ky va code dang lech nhau")
    assert fr["moi_nhom_dang_thuc_so_hoc"], "bo dem tu mau thuan — xem fit_runtime.theo_nhom"
    for n in _NHOM:
        n.xoa_cache()


# ══════════════════════════════════ GD3 — PHAN CHUNG cho ensemble HIEN TAI
def _cham_7_guardrail(r: dict, g: dict, nen: dict | None = None) -> dict:
    """Cham mot ket qua voi DU 7 guardrail. `nen` = mot ket qua khac de so tuong doi."""
    truot = []
    if nen is not None and r["p_at_k"] < nen["p_at_k"]:
        truot.append("p@k")
    if r["onset_n"] < g["onset_toi_thieu_tren_42"]:
        truot.append("onset")
    if r["incident"][0] < g["incident_toi_thieu_tren_42"]:
        truot.append("incident")
    if r["macro_recall"] < g["macro_toi_thieu"]:
        truot.append("macro")
    if nen is not None:
        for kb, v in r["recall_kich_ban"].items():
            if (nen["recall_kich_ban"][kb] - v) * 100 > g["kb_giam_toi_da_diem"]:
                truot.append(f"kb{kb}")
    if r["top5_ty_le"] > g["top5_toi_da"]:
        truot.append("top5")
    if r["lift_role"] > g["lift_role_toi_da"]:
        truot.append("lift_role")
    return {"dat": not truot, "truot": truot}


def _tom_tat(dev, diem, k) -> dict:
    b = danh_gia.bang_day_du(dev, diem, k=k, boot=False)
    kp = b["precision_khoi_phat"]
    return {"p_at_k": b["precision_at_k"]["ky_vong"],
            "onset_n": int(round(kp["ky_vong"] * kp["k_phay"])), "onset_k": kp["k_phay"],
            "incident": [b["incident_recall"]["bat"], b["incident_recall"]["tong"]],
            "macro_recall": b["macro_recall"], "recall_kich_ban": b["recall_theo_kich_ban"],
            "top5_ty_le": b["tap_trung_canh_bao"]["top5_user_chiem_ty_le"],
            "lift_role": b["tap_trung_canh_bao"]["role_tap_trung_nhat_lift"]}


def chay_phan_chung(dev, cot, dk) -> None:
    """GD3 — §6 phan chung tren ensemble HIEN TAI. Mon no cu, chua chay lan nao.

    ⚠️ ⚠️ DUNG GUARDRAIL CUA `dang_ky_p8.json` (onset >= 8/42), **KHONG** dung nguong thang
    cap cua P8b (>= 11/42). Ensemble hien tai dat 8/42 in-sample; cham no bang 11/42 thi no
    "sup" NGAY CA TRUOC KHI CHAY OOF — mot ket luan biet truoc, khong phai mot phep do.

    ⚠️ Do RIENG ba doi tuong tren CUNG fold (copula · vae-5seed · F1) va bao **delta tung
    metric**, khong chi pass/fail. Khong duoc ket luan *"VAE la nguyen nhan"* chi vi VAE/F1
    truot mot trong bay — VAE von manh precision va yeu onset. Chi ket luan hai dieu:
    F1 co TONG QUAT khong, va F1 co HON copula khong.
    """
    print("\n  GD3 — PHAN CHUNG tren ensemble HIEN TAI (copula + vae F1)", flush=True)
    t0 = time.time()
    g = dk["guardrail"]
    k = CFG.k_ngan_sach(dk["ngan_sach_chinh_alert_moi_ngay"], "dev")
    ra = {"k": k, "guardrail_nguon": "dang_ky_p8.json",
          "nen_guardrail": "copula_OOF", "in_sample": {}, "delta": {}}

    # ── ④ OOF TRUOC — vi no la nguon cua MOI so duoc cham ────────────────
    #    ⚠️ Thu tu nay la co y. Ban truoc chay phan chung ①②③⑤ tren diem IN-SAMPLE
    #    roi moi tinh OOF, nen bon phep phan chung do "ensemble co hoc dung thu khong"
    #    tren mot bo diem ma mo hinh DA THAY khi fit. Mot mo hinh nho du lieu se qua ca
    #    bon phep ma khong tong quat chut nao.
    print(f"     ④ user-OOF {dk['oof']['n_fold']} fold — refit copula + 5 seed VAE MOI "
          f"fold, tra CA BA vector cung fold (~62 phut)", flush=True)
    tao_bo = hop_nhat.tao_bo_cham_ensemble(cot, seeds=tuple(dk["vae_seed"]),
                                           epochs=dk["vae_epochs"], cach=dk["gop"],
                                           tra_thanh_phan=True)
    ra["oof_ensemble"] = phan_chung.oof_ensemble(dev, cot, tao_bo, k=k,
                                                 n_fold=dk["oof"]["n_fold"])
    oof_m = ra["oof_ensemble"]["metric"]
    _diem_oof = ra["oof_ensemble"].pop("diem")
    ens = _diem_oof["F1"]                              # ← diem dung cho ①②⑤

    # ── CHECKPOINT NGAY, truoc khi lam bat cu gi khac ────────────────────
    #    ⚠️ 62 phut GPU vua sinh ra ba vector nay. Neu mot buoc SAU do loi — mot KeyError
    #    trong bang in ra, mot metric thieu khoa — thi ca 62 phut mat sach va phai chay
    #    lai tu dau. Ghi truoc, dung sau.
    #    ⚠️ Kem DU xuat xu de mot checkpoint lac cho bi phat hien thay vi duoc dung nham:
    #    bam HANG (o nao), bam FOLD (chia the nao), bam DANG KY (giao thuc nao).
    CK.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CK, **{t: v for t, v in _diem_oof.items()})
    CK.with_suffix(".json").write_text(json.dumps({
        "pham_vi": "oof_ensemble/dev", "n_o": int(len(dev)), "n_fold": dk["oof"]["n_fold"],
        "hash_hang": hop_nhat.hash_hang(dev),
        "hash_fold": hashlib.md5(
            phan_chung._chia_fold_phan_tang(dev, dk["oof"]["n_fold"], 20260805)
            .tobytes()).hexdigest()[:16],
        "hash_dang_ky": _doc_dang_ky()["hash_dang_ky"],
        "hash_khoa_risk_set": _hash_khoa_risk_set(),
        "diem_md5": {t: dau_van_tay(v) for t, v in _diem_oof.items()},
        "ghi_chu": ("Diem OOF da hieu chinh theo train cua TUNG fold. KHONG duoc xep hang "
                    "toan cuc lai (§7 muc 15), KHONG duoc cat ra cho horizon khac."),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"        ✔ checkpoint 3 vector OOF → {CK.name} (+ sidecar xuat xu)", flush=True)

    # ⚠️ ⚠️ NEN LA `copula` **OOF**, khong phai `copula` in-sample.
    #    So Metric(F1_OOF) − Metric(Copula_IN-SAMPLE) la so hai GIAO THUC khac nhau:
    #    copula in-sample duoc fit tren chinh nhung user dang cham nen lac quan mot cach
    #    co he thong, va ket luan rut tu phep so do khong co gia tri — du no ra duong hay am.
    nen = oof_m["copula"]
    print(f"\n     [OOF — cung fold, cung o]{'p@k':>12}{'onset':>9}{'incident':>10}"
          f"{'macro':>9}{'top5':>8}")
    for ten, r in oof_m.items():
        print(f"       {ten:<12}{r['p_at_k']*100:>18.2f}%{r['onset_n']:>6}/{r['onset_k']}"
              f"{r['incident'][0]:>7}/{r['incident'][1]}{r['macro_recall']*100:>8.2f}%"
              f"{r['top5_ty_le']*100:>7.2f}%")
    for ten in ("vae", "F1"):
        r = oof_m[ten]
        oof_m[ten]["guardrail"] = _cham_7_guardrail(r, g, nen)
        ra["delta"][ten] = {m: r[m] - nen[m] for m in ("p_at_k", "macro_recall",
                                                       "top5_ty_le", "lift_role")}
        ra["delta"][ten]["onset_n"] = r["onset_n"] - nen["onset_n"]
        print(f"       ⇒ {ten:<10} dat guardrail (nen = copula_OOF): "
              f"{r['guardrail']['dat']}   truot: {r['guardrail']['truot'] or 'khong'}")
    ra["oof_guardrail"] = oof_m["F1"]["guardrail"]     # giu ten cu cho check_doc

    # ── bang in-sample: CHAN DOAN, khong duoc cham guardrail ─────────────
    #    Giu lai de do KHOANG CACH in-sample ↔ OOF (dau hieu nho du lieu), nhung khong
    #    dinh khoa `guardrail` vao no de khong ai trich nham thanh ket qua.
    p_cop, p_vae, ens_is = _diem_toan_dev(dev, cot, dk)
    for ten, d in (("copula", p_cop), ("vae", p_vae), ("F1", ens_is)):
        ra["in_sample"][ten] = _tom_tat(dev, d, k)
    ra["in_sample"]["_ghi_chu"] = ("CHAN DOAN — khong duoc cham guardrail. Guardrail lay "
                                   "tu `oof_ensemble.metric`, nen = copula_OOF.")
    ra["khoang_cach_is_oof"] = {
        ten: {"p_at_k": ra["in_sample"][ten]["p_at_k"] - oof_m[ten]["p_at_k"],
              "onset_n": ra["in_sample"][ten]["onset_n"] - oof_m[ten]["onset_n"]}
        for ten in ("copula", "vae", "F1")}

    # ── phan chung ①②⑤ tren diem OOF · ③ tu backtest CUON ───────────────
    print("\n     ① xao ngay trong user (200 lan) — tren diem OOF", flush=True)
    ra["xao_ngay"] = phan_chung.xao_ngay_trong_user(dev, ens, k=k)
    print(f"        that {ra['xao_ngay']['precision_that']*100:.2f}% → xao "
          f"{ra['xao_ngay']['precision_xao_tb']*100:.2f}%  ⇒ "
          f"{ra['xao_ngay']['ty_le_tin_hieu_ngay']*100:.1f}% khong giai thich bang persona")

    print("     ② canh bao theo khoang cach toi ngay tan cong — tren diem OOF", flush=True)
    ra["khoang_cach"] = phan_chung.canh_bao_theo_khoang_cach(dev, ens, k=k)

    # ⚠️ TAI VAN HANH phai den tu BACKTEST CUON, khong tu diem toan-dev.
    #    `tai_van_hanh_chi_tiet` tren toan dev xep hang CA 410 ngay roi lay top-k — tuc
    #    nguong duoc chon SAU KHI da thay diem cua tuong lai. Con so tai (alert/ngay, P99,
    #    so ngay tran) sinh ra tu do la tai cua mot he thong KHONG TON TAI duoc (§6.5).
    #
    # ⚠️ ⚠️ VA KHONG CHAY LAI. P8a (`--phep backtest`) da do dung con so nay, tren dung
    #    cau hinh nay, mat ~50 phut GPU. Chay lai la tra tien hai lan cho cung mot phep do
    #    — va neu tham so lech mot chut thi bao cao se co HAI con so tai khac nhau ma
    #    khong ai biet cai nao dung. Doc lai artefact, va DOI CHIEU cau hinh truoc khi dung.
    print("     ③ tai van hanh — doc tu P8a (backtest cuon, nguong khop tren qua khu)",
          flush=True)
    S_cu = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    bt_cu, bt = S_cu.get("backtest"), dk["backtest"]
    can = {"B": dk["ngan_sach_chinh_alert_moi_ngay"], "f0": bt["f0"],
           "n_calib": bt["n_calib"], "n_test": bt["n_test"],
           "cooldown_ngay": bt["cooldown_ngay"]}
    lech = ({k2: (bt_cu.get(k2), v) for k2, v in can.items() if bt_cu.get(k2) != v}
            if bt_cu else None)
    if bt_cu and not lech:
        ra["tai_van_hanh"] = {"nguon": "backtest_van_hanh (P8a, dung lai — cung cau hinh)",
                              "cau_hinh": can, "n_horizon": bt_cu["n_horizon"],
                              "horizon": bt_cu["horizon"]}
    else:
        print(f"        ⚠️ P8a {'lech cau hinh ' + str(lech) if lech else 'chua chay'}"
              f" ⇒ chay lai backtest (~50 phut GPU)", flush=True)
        r_bt = phan_chung.backtest_van_hanh(
            dev, cot, hop_nhat.tao_bo_cham_ensemble(cot, seeds=tuple(dk["vae_seed"]),
                                                    epochs=dk["vae_epochs"], cach=dk["gop"]),
            B=can["B"], f0=can["f0"], n_calib=can["n_calib"], n_test=can["n_test"],
            cooldown_ngay=can["cooldown_ngay"])
        r_bt["nguon"] = "backtest_van_hanh (chay trong GD3 vi P8a khong dung duoc)"
        r_bt["ly_do_chay_lai"] = lech or "P8a chua chay"
        ra["tai_van_hanh"] = r_bt
    # ⚠️ TEN CU LA `tai_van_hanh_in_sample` — SAI. `ens` la diem **OOF**; cai in-sample o
    #    day khong phai diem ma la **cach chon nguong** (xep hang toan cuc 410 ngay roi lay
    #    top-k, tuc dung ca tuong lai). Ten cu goi nham chieu, va nguoi doc bao cao se tuong
    #    day la doi chung in-sample cua bang tren.
    ra["tai_van_hanh_OOF_toan_cuc_chan_doan"] = phan_chung.tai_van_hanh_chi_tiet(dev, ens, k=k)
    ra["tai_van_hanh_OOF_toan_cuc_chan_doan"]["nguon"] = (
        "diem OOF + top-k xep hang TOAN CUC tren 410 ngay — CHAN DOAN. Nguong duoc chon "
        "sau khi thay diem cua tuong lai, nen day KHONG phai tai van hanh that.")

    print("     ⑤ tap trung canh bao — tren diem OOF", flush=True)
    ra["tap_trung"] = danh_gia.tap_trung_canh_bao(dev, ens, k)

    _ghi("phan_chung", ra)
    print(f"\n  GD3 xong trong {time.time()-t0:.0f}s", flush=True)


def _tao_bo_cham_copula_X(cot: list[str], ma_X: str, b: dict, cach: str = "F1"):
    """`tao_bo_cham` cho GD5: fit `copula` VA `X1` tren lat FIT, tra ve BA vector.

    ⚠️ Dung `NhomDuongOng` chu khong `_diem_ung_vien`: ham kia fit tren TOAN dev nen khong
    dung duoc duoi OOF. Day la cung mot lop da phuc vu GD4, nen hai giai doan chac chan
    chay cung mot duong ong — khong co ban song song de lech nhau.
    """
    mo_hinh, ma_tran, nhanh, bien_doi, _ = ma_X.split("/")
    cot_X = phan_chung.cot_cua_nhanh(["g3", "g5"] if nhanh == "ca_nhan"
                                     else ["g1", "g2", "g3", "g4", "g5"])
    n_seed = b["ung_vien"]["iforest_n_seed"] if mo_hinh == "iforest" else 1
    nhom_c = hop_nhat.NhomDuongOng("copula", "goc", cot, 1)
    nhom_x = hop_nhat.NhomDuongOng(mo_hinh, ma_tran, cot_X, n_seed)

    def tao(df_fit):
        f_c = nhom_c.duong_ong("tho")(df_fit)
        f_x = nhom_x.duong_ong(bien_doi)(df_fit)

        def cham(df_ap):
            # ⚠️ `cham` cua `NhomDuongOng` nhan (history, probe) va tra PHAN VI cua probe
            #    theo tham chieu HISTORY. O OOF, history = chinh lat FIT: no nam ngoai fold
            #    dang cham va da xay ra truoc, nen dung lam moc phan vi la hop le.
            p_c = f_c(df_fit, df_ap)
            p_x = f_x(df_fit, df_ap)
            return {"copula": p_c, "X1": p_x,
                    "copula+X1": hop_nhat.gop({"copula": p_c, "X1": p_x}, cach)}

        return cham

    return tao


# ══════════════════════════════════ GD5 — ENSEMBLE CHEO MA TRAN (exploratory)
def chay_cheo_ma_tran(dev, cot, dk) -> None:
    """GD5 — thu CO NHAN, **chi exploratory**, va cham bang **OOF** (dang ky p8c muc 3).

    ⚠️ ⚠️ VI SAO OOF CHU KHONG IN-SAMPLE. Ban truoc fit `copula` va `X1` tren TOAN dev roi
    cham cung tren toan dev, so voi `copula` cung in-sample. Noi bo nhat quan — nhung GD3 do
    duoc rang muc lac quan in-sample **khac nhau tuy mo hinh**: `copula` +0,65 diem, `VAE`
    +2,76 diem, tuc gap 4,2 lan. Nen HIEU cua hai so in-sample la mot dai luong khong co
    nghia; do la cach `+5,85` cua §6.8 co lai con `+0,16`.

    ⚠️ Va rui ro o day LON HON o §6.8: `X1` co the la `knn` hoac `lof` — hai mo hinh **luu
    thang hang huan luyen**. Cham chung tren chinh tap da fit thi lang gieng gan nhat cua
    mot diem la **chinh no**, nen muc lac quan co the lon hon VAE rat nhieu. Mot cai thien
    rat dep va hoan toan ao la ket cuc hoan toan co the xay ra.

    ⚠️ Chi `candidate_id` da khoa o GD4 duoc cham 7 guardrail. Bon dong ablation la
    **chan doan** va **KHONG duoc thay ung vien** ke ca khi so dep hon.

    ⚠️ Vuot 7 nguong = **du dieu kien tro thanh ung vien cho P9**, KHONG phai *"da tot hon
    copula"*. Paired bootstrap tren chinh development khong xoa duoc selection bias.
    """
    S = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    td = S.get("tham_do") or {}
    gr = td.get("greedy") or {}
    if not gr.get("X1"):
        raise SystemExit(
            "⛔ Chua co shortlist. Chay `--phep tham_do` truoc.\n"
            "   Neu tham_do da chay ma X1 = None thi ket luan la KHONG tim thay doi tac "
            "bo sung ⇒ dong P8 voi ket qua am, KHONG chay tiep phep nay."
        )
    b = json.loads(DANG_KY_B.read_text(encoding="utf-8"))
    if not DANG_KY_C.exists():
        raise SystemExit(
            "⛔ Chua co dang_ky_p8c.json. Chay `--dang-ky-p8c` TRUOC.\n"
            "   Phu luc do khoa GIAO THUC cua chinh phep nay (OOF thay vi in-sample) va no "
            "phai duoc bam TRUOC khi thay shortlist — neu khong thi 'doi giao thuc vi bai "
            "hoc phuong phap' khong phan biet duoc voi 'doi giao thuc vi so khong dep'."
        )
    c8 = json.loads(DANG_KY_C.read_text(encoding="utf-8"))
    g = b["guardrail_thang_cap"]
    k = g["k_danh_gia"]
    n_fold = c8["gd5_giao_thuc"]["n_fold"]
    print(f"\n  GD5 — ENSEMBLE CHEO MA TRAN (exploratory, **OOF** {n_fold} fold)   "
          f"X1 = {gr['X1']}", flush=True)
    print(f"     ung vien CHINH da khoa truoc: {b['ung_vien_chinh']}", flush=True)
    print(f"     giao thuc: {c8['gd5_giao_thuc']['sau']}", flush=True)
    t0 = time.time()

    ra = {"X1": gr["X1"], "X2": gr.get("X2"), "k": k, "n_fold": n_fold,
          "hash_dang_ky_p8c": c8["hash_dang_ky"],
          "nen_guardrail": "copula_OOF", "bang": {}}

    # ── OOF: ba vector cung fold cung o ──────────────────────────────────
    ra["oof"] = phan_chung.oof_ensemble(
        dev, cot, _tao_bo_cham_copula_X(cot, gr["X1"], b, dk["gop"]), k=k, n_fold=n_fold)
    diem_oof = ra["oof"].pop("diem")
    ra["bang"] = {t: dict(r) for t, r in ra["oof"]["metric"].items()}

    nen = ra["bang"]["copula"]
    chinh = ra["bang"]["copula+X1"]
    ra["guardrail"] = _cham_7_guardrail(chinh, g, nen)
    ra["chenh_lech_cap"] = bootstrap_cap_theo_user(
        dev, diem_oof["copula"], diem_oof["copula+X1"], k)
    ra["y_nghia"] = b["y_nghia_thang_cap"]

    # ── nhanh DA BI LOAI — ghi ly do canh cho, khong tinh ────────────────
    #    ⚠️ Khoa nam CUNG CHO voi so, khong o mot co rieng: bat ky ai doc bang tren deu
    #       thay ngay vi sao khong co dong `copula+vae+X1`.
    ra["nhanh_da_loai"] = {
        "copula+vae+X1": (
            f"LOAI theo dang_ky_p8c muc 1 (hash {c8['hash_dang_ky'][:12]}…). Can cu: GD3 do "
            f"duoc VAE truot {c8['can_cu']['vae_truot']} va F1 truot "
            f"{c8['can_cu']['F1_truot']} tren so OOF; VAE khong lam tang phat hien (p@k "
            f"+0,16 diem, onset 9/42 = 9/42) ma keo tap trung `role` len 4,88x (tran 2,00). "
            f"Ap dung §1.1 dong 1 — mot quy tac viet TRUOC khi thay so.")}

    # ── in-sample: CHAN DOAN, do khoang cach hai giao thuc ───────────────
    #    ★ Day chinh la bang chung thu hai cho §6.11: neu `X1` lac quan hon `copula` nhieu
    #      hon, ta thay no ngay o day thay vi doan.
    p_cop_is, _, _ = _diem_toan_dev(dev, cot, dk)
    d_x_is = _diem_ung_vien(dev, gr["X1"], b)
    ra["in_sample_chan_doan"] = {
        "copula": _tom_tat(dev, p_cop_is, k),
        "X1": _tom_tat(dev, d_x_is, k),
        "copula+X1": _tom_tat(dev, hop_nhat.gop({"copula": p_cop_is, "X1": d_x_is},
                                                dk["gop"]), k),
        "_ghi_chu": "CHAN DOAN — khong duoc cham guardrail. Guardrail lay tu `oof.metric`."}
    ra["khoang_cach_is_oof"] = {
        t: {"p_at_k": ra["in_sample_chan_doan"][t]["p_at_k"] - ra["bang"][t]["p_at_k"],
            "onset_n": ra["in_sample_chan_doan"][t]["onset_n"] - ra["bang"][t]["onset_n"]}
        for t in ("copula", "X1", "copula+X1")}

    print(f"\n{'':<16}{'p@k':>9}{'onset':>9}{'incident':>10}{'macro':>9}"
          f"{'top5':>8}{'lift':>7}")
    for ten, r in ra["bang"].items():
        print(f"  {ten:<14}{r['p_at_k']*100:>8.2f}%{r['onset_n']:>6}/{r['onset_k']}"
              f"{r['incident'][0]:>7}/{r['incident'][1]}{r['macro_recall']*100:>8.2f}%"
              f"{r['top5_ty_le']*100:>7.2f}%{r['lift_role']:>7.2f}")
    print("\n  khoang cach in-sample ↔ OOF (dau + = in-sample lac quan hon):")
    for t, r in ra["khoang_cach_is_oof"].items():
        print(f"     {t:<14}{r['p_at_k']*100:>+7.2f} diem   onset {r['onset_n']:>+3d}")

    # ── BON DONG ABLATION — chan doan, KHONG duoc thang cap ──────────────
    # ⚠️ ⚠️ Dang ky §1.3 khoa bon dong nay, nhung ban truoc cua ham chi ghi mot co
    #    `ablation_chi_de_chan_doan = True` roi khong tinh dong nao. Mot co bao "toi
    #    khong lam sai" trong khi khong lam gi ca thi khong chan duoc gi — no chi lam
    #    nguoi doc tin rang co mot bang ablation da duoc kiem soat.
    #
    # ⚠️ Bon dong duoc doc theo CHIEU TICH LUY: moi dong THEM dung mot phep bien doi so
    #    voi dong tren, nen chenh lech giua hai dong lien tiep quy duoc cho phep do —
    #    va **chi** cho phep do. Doc nhay coc (dong 1 vs dong 4) thi khong quy duoc gi.
    ABLATION = [("goc/ca_nhan/tho", "copula/goc/ca_nhan/tho/c1", "moc"),
                ("→ rank", "copula/rank/ca_nhan/tho/c1", "doi ma tran"),
                ("→ + day_du", "copula/rank/day_du/tho/c1", "doi nhanh dac trung"),
                ("→ + khoi_phat", "copula/rank/day_du/khoi_phat/c1", "doi bien doi diem")]
    # ⚠️ Ablation cung phai chay OOF. Neu dong chinh la OOF ma bon dong nay in-sample thi
    #    cau "cai thien den TU DAU" duoc tra loi bang mot bang KHONG so duoc voi dong chinh
    #    — dung loi tron giao thuc ma ca vong nay sinh ra de bit.
    ra["ablation"] = {}
    truoc = None
    for ten, ma_uv, doi in ABLATION:
        print(f"     ablation {ten} ({ma_uv})", flush=True)
        o_abl = phan_chung.oof_ensemble(
            dev, cot, _tao_bo_cham_copula_X(cot, ma_uv, b, dk["gop"]), k=k, n_fold=n_fold)
        o_abl.pop("diem", None)
        r = dict(o_abl["metric"]["copula+X1"])
        # ★ Khoa CUNG DONG voi con so, khong phai mot co dung rieng o cho khac: bat ky ai
        #   doc mot dong ablation deu thay ngay no khong duoc thang cap.
        r["eligible_for_promotion"] = False
        r["ly_do_khong_thang_cap"] = (
            "dong ablation — chi giai thich cai thien den TU DAU; ung vien chinh da khoa "
            f"o GD4 la `{b['ung_vien_chinh']}` va KHONG duoc thay ke ca khi dong nay dep hon")
        r["candidate_id"] = ma_uv
        r["phep_them_so_voi_dong_tren"] = doi
        r["giao_thuc"] = f"OOF {n_fold} fold — cung giao thuc voi dong chinh"
        if truoc is not None:
            r["delta_so_voi_dong_tren"] = {
                m: r[m] - truoc[m] for m in ("p_at_k", "macro_recall", "top5_ty_le")}
            r["delta_so_voi_dong_tren"]["onset_n"] = r["onset_n"] - truoc["onset_n"]
        ra["ablation"][ten] = r
        truoc = r
    assert all(not v["eligible_for_promotion"] for v in ra["ablation"].values())
    # ⚠️ Va ung vien duoc cham guardrail phai la ung vien DA KHOA, khong phai dong nao
    #    trong bang tren — ke ca khi mot dong ablation co `p@k` cao hon.
    assert ra["X1"] == gr["X1"], "ung vien chinh bi thay sau khi thay so ablation"

    print(f"\n  --- ablation (CHAN DOAN, khong thang cap) ---")
    for ten, r in ra["ablation"].items():
        dl = r.get("delta_so_voi_dong_tren", {})
        print(f"  {ten:<16}{r['p_at_k']*100:>8.2f}%{r['onset_n']:>6}/42   "
              f"{r['phep_them_so_voi_dong_tren']:<22}"
              + (f"Δp@k {dl['p_at_k']*100:+.2f}  Δonset {dl['onset_n']:+d}" if dl else ""))


    cl = ra["chenh_lech_cap"]
    print(f"\n  paired bootstrap: {cl['quan_sat']*100:+.3f} diem  CI95 "
          f"[{cl['ci95'][0]*100:+.3f} .. {cl['ci95'][1]*100:+.3f}]  "
          f"co bang chung: {cl['co_bang_chung']}")
    print(f"  >>> DAT 7 GUARDRAIL: {ra['guardrail']['dat']}   "
          f"truot: {ra['guardrail']['truot'] or 'khong'}")
    print(f"  ⚠️ {b['y_nghia_thang_cap'][:120]}…")
    print(f"  ⚠️ nhanh DA LOAI: {', '.join(ra['nhanh_da_loai'])} "
          f"(dang_ky_p8c muc 1 — quy tac viet TRUOC khi thay so)")
    _ghi("cheo_ma_tran", ra)
    print(f"\n  GD5 xong trong {time.time()-t0:.0f}s", flush=True)


def _diem_ung_vien(dev, ma: str, b: dict) -> np.ndarray:
    """Dung lai dung `candidate_id` da khoa, fit tren TOAN dev de cham in-sample o GD5."""
    from ueba.models import tao
    from ueba.models.co_ban import MaTranThuHang
    from ueba.preprocess import TienXuLy

    mo_hinh, ma_tran, nhanh, bien_doi, _ = ma.split("/")
    cot_n = phan_chung.cot_cua_nhanh(["g3", "g5"] if nhanh == "ca_nhan"
                                     else ["g1", "g2", "g3", "g4", "g5"])
    s = TienXuLy.fit(dev, cot_n)
    Z = s.ap_dung(dev)
    if ma_tran == "rank":
        Z = MaTranThuHang.fit(Z).ap_dung(Z)
    X = Z.to_numpy(np.float64)
    n_seed = b["ung_vien"]["iforest_n_seed"] if mo_hinh == "iforest" else 1
    ms = [tao(mo_hinh, seed=sd).fit(X) if n_seed > 1 else tao(mo_hinh).fit(X)
          for sd in range(1, n_seed + 1)]
    d = [m.diem(X) for m in ms]
    if bien_doi == "khoi_phat":
        from ueba.models.khoi_phat import diem_khoi_phat, nen_dan_so_tu_dev
        d = [diem_khoi_phat(dev, x, nen_dan_so=nen_dan_so_tu_dev(dev, x)) for x in d]
    return np.mean([thu_hang_giua(x) for x in d], axis=0)


# ══════════════════════════════ BANG DIEU PHOI — nguon su that duy nhat
#
# ⚠️ ⚠️ VI SAO LA MOT `dict` CHU KHONG PHAI MOT CHUOI `if`. Ban truoc dieu phoi bang
#    `if "x" in phep:` va test kiem bang cach TIM CHUOI trong ma nguon — trong do co mot
#    dong `assert ... or True` **khong bao gio that bai duoc**. Mot test khong the do la
#    NGUY HIEM HON khong co test: no tao niem tin gia.
#
#    Voi mot mapping that, test chi can kiem `PHEP` — khong doc ma nguon, khong hardcode
#    danh sach, va mot phep moi them vao ma quen handler se lam test do NGAY.

PHEP = {
    "backtest": chay_backtest,          # P8a — nguong online
    "chinh": chay_chinh,                # P8b+c — cau hinh da dong bang
    "rui_ro": chay_rui_ro,              # P8d — hai score + hang doi theo ngay
    "tham_do": chay_tham_do,            # GD4 — sang ung vien, KHONG NHAN
    "phan_chung": chay_phan_chung,      # GD3 — §6 phan chung tren ensemble hien tai
    "cheo_ma_tran": chay_cheo_ma_tran,  # GD5 — thu co nhan, exploratory
}
# phep KHONG duoc nhin nhan — chay rieng tien trinh, xem `dang_ky_p8b.tach_vat_ly_khong_nhan`
PHEP_KHONG_NHAN = {"tham_do"}
# thu tu chay theo GIAI DOAN: no cu truoc (phan_chung), roi sang ung vien, roi thu co nhan
THU_TU = ["backtest", "chinh", "rui_ro", "phan_chung", "tham_do", "cheo_ma_tran"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dang-ky", action="store_true", help="ghi cau hinh + moc ngay, khoa bang chuoi bam")
    ap.add_argument("--dang-ky-p8c", action="store_true",
                    help="ghi phu luc dang ky P8c (he qua cua GD3) — noi tiep p8b")
    ap.add_argument("--dang-ky-p8d", action="store_true",
                    help="ghi phu luc dang ky P8d (doi hat giong GD4) — noi tiep p8c")
    ap.add_argument("--dang-ky-p8e", action="store_true",
                    help="ghi phu luc dang ky P8e (hop dong van hanh + pham vi P8-v2) — noi tiep p8d")
    ap.add_argument("--dang-ky-p9", action="store_true",
                    help="ghi phu luc dang ky P9 (mo locked test MOT LAN) — noi tiep p8e")
    ap.add_argument("--dang-ky-p8b", action="store_true",
                    help="phu luc dang ky VONG THAM DO (6 quyet dinh khoa bang so)")
    ap.add_argument("--xem", action="store_true", help="chi in, KHONG ghi va khong noi chuoi bam")
    ap.add_argument("--dung-khoa-risk-set", action="store_true",
                    help="dung artefact khoa risk set (user/day/tenure/tap) — CHAY MOT LAN, "
                         "tien trinh RIENG, vi no CO cham nhan")
    # ⚠️ KHONG con default "all": `all` gom ca `tham_do` (khong nhan) lan cac phep co nhan,
    #    ma CLI cam tron -> chay khong tham so se LUON that bai. Bat buoc chi ro.
    ap.add_argument("--phep", default=None,
                    help=f"mot hoac nhieu trong {sorted(PHEP)}; "
                         "`all_co_nhan` = moi phep TRU tham_do")
    # ⚠️ Mac dinh GIU `ensemble_F1` de khong lang le doi y nghia cua artefact cu. Ban
    #    `copula` phai duoc goi RO RANG va ghi vao khoa rieng `rui_ro__copula`.
    ap.add_argument("--nen-diem", default="ensemble_F1",
                    choices=["ensemble_F1", "copula", "vae", "max_percentile"],
                    help="diem NEN ma tang rui ro chay tren (chi anh huong --phep rui_ro)")
    a = ap.parse_args()

    if a.dang_ky:
        dang_ky()
        return 0
    if a.dang_ky_p8c:
        dang_ky_p8c(chi_xem=a.xem)
        return
    if a.dang_ky_p8d:
        dang_ky_p8d(chi_xem=a.xem)
        return
    if a.dang_ky_p8e:
        dang_ky_p8e(chi_xem=a.xem)
        return
    if a.dang_ky_p9:
        dang_ky_p9(chi_xem=a.xem)
        return
    if a.dung_khoa_risk_set:
        p = store.dung_khoa_risk_set()
        print(f"\n  da dung {p}  (chi user · day · tenure · tap)\n")
        return 0
    if a.dang_ky_p8b:
        dang_ky_p8b(chi_xem=a.xem)
        return 0

    dk = _doc_dang_ky()
    if not _kiem_chuoi_bam():
        print("  ⚠️  CHUOI BAM DANG KY BI DUT hoac trong — ket qua se ghi co canh bao\n")
    if not a.phep:
        raise SystemExit(
            f"⛔ Phai chi ro --phep. Co: {sorted(PHEP)}\n"
            "   `--phep all_co_nhan` = moi phep TRU `tham_do`.\n"
            "   `tham_do` chay RIENG vi no khong duoc nhin nhan."
        )
    phep = ((set(PHEP) - PHEP_KHONG_NHAN) if a.phep == "all_co_nhan"
            else {x.strip() for x in a.phep.split(",")})
    xau = phep - set(PHEP)
    assert not xau, f"khong co phep {sorted(xau)} — co: {sorted(PHEP)}"

    # ⚠️ CAM tron phep KHONG NHAN voi phep CO NHAN trong cung mot tien trinh.
    #    `dang_ky_p8b` tuyen bo *"tham_do khong load tep nhan trong tien trinh do"*; neu
    #    `--phep all` chay chung thi tuyen bo do sai ngay trong chinh cai lenh thuc thi no.
    if (phep & PHEP_KHONG_NHAN) and (phep - PHEP_KHONG_NHAN):
        raise SystemExit(
            f"⛔ Khong duoc tron phep KHONG NHAN {sorted(phep & PHEP_KHONG_NHAN)} voi phep "
            f"CO NHAN {sorted(phep - PHEP_KHONG_NHAN)} trong cung tien trinh.\n"
            "   Chay rieng:  python models/ensemble.py --phep tham_do"
        )

    # ⚠️ TACH VAT LY: neu chi chay phep KHONG NHAN thi bang nhan KHONG BAO GIO duoc nap
    #    vao tien trinh nay. Ban truoc `store.nap()` (co nhan) roi moi `drop` — do la tach
    #    o ranh gioi HAM, khong phai o ranh gioi TIEN TRINH nhu dang ky tuyen bo.
    chi_khong_nhan = phep <= PHEP_KHONG_NHAN
    # ⚠️ ⚠️ `tham_do` can CA NAM NHOM, khong chi `dk["nhanh"]`. Mot nua so ung vien dung
    #    nhanh `day_du` (g1..g5); nap theo `dk["nhanh"] = ["g3","g5"]` thi cac cot g1/g2/g4
    #    khong ton tai va `NhomDuongOng` no giua chung — dung nhu da xay ra o luot chay
    #    2026-08-11 (KeyError 56 cot, sau ung vien thu ba).
    #    ⚠️ Nap them nhom KHONG lam ro ri gi: `nap_khong_nhan` doc `khoa_risk_set.parquet`
    #    + feature store, ca hai deu khong mang nhan. Pham vi cot rong hon != nhin nhan.
    # ⚠️ ⚠️ CA `tham_do` LAN `cheo_ma_tran` deu can NAM nhom, khong chi `dk["nhanh"]`:
    #    `tham_do` vi mot nua ung vien dung nhanh `day_du`; `cheo_ma_tran` vi `X1` do
    #    `tham_do` chon co the thuoc nhanh `day_du` — va lan nay no THUC SU thuoc
    #    (`hbos/rank/day_du/khoi_phat/c1`). Ban truoc chi mo cho `tham_do`, nen GD5 se no
    #    KeyError y het cach GD4 da no.
    #    ⚠️ Nap them nhom KHONG lam ro ri gi: pham vi cot rong hon != nhin nhan.
    nhom_can = (["g1", "g2", "g3", "g4", "g5"]
                if phep & {"tham_do", "cheo_ma_tran"} else dk["nhanh"])
    dev = (store.nap_khong_nhan(nhom_can, "dev") if chi_khong_nhan
           else store.nap(nhom_can, "dev"))
    cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
    if chi_khong_nhan:
        assert not (set(hop_nhat.COT_CAM_THAM_DO) & set(dev.columns)),             "bang nap cho phep KHONG NHAN van con cot nhan"
    print(f"\n  P8 — ensemble {' + '.join(dk['thanh_phan'])} · nhanh {'+'.join(dk['nhanh'])}"
          f" · gop {dk['gop']}\n  dev {len(dev):,} o · {dev['user'].nunique()} user"
          f" · dang ky {dk['hash_dang_ky'][:16]}…")

    for ten in sorted(phep, key=lambda x: THU_TU.index(x)):
        if ten == "rui_ro":
            PHEP[ten](dev, cot, dk, nen_diem=a.nen_diem)
        else:
            PHEP[ten](dev, cot, dk)
    print(f"\n  da ghi {OUT.name}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
