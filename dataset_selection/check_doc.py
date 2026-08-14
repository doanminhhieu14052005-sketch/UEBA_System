"""Doi chieu tung con so trong tai lieu .md voi JSON do notebook sinh ra.

Bai hoc phase 1: so trong tai lieu khong tai lap duoc (553 vs 514, 25,63% vs 25,10%).
Script nay sinh chuoi mong doi TU JSON roi kiem tra chuoi do co mat trong .md khong.

Kiem nam tai lieu:
  docs/CERT-R42.md   <- cert_r42_summary.json                (buoc 1-2)
  docs/Weaknesses.md <- weakness_summary.json                (buoc 3)
  ../../docs/REPORT.md <- ca 6 JSON cua phase 1 lan phase 2  (bao cao tong hop)
  docs/FEATURE-PLAN.md <- feature_design.json                (buoc 5)
  docs/PROBLEM-DEFINITION.md <- problem_def.json             (buoc 4)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

for _l in (sys.stdout, sys.stderr):     # console Windows mac dinh cp1252
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                    # noqa: BLE001
        pass

DOCS = Path(r"E:\VIN_SOC\Tasks\phase2-ueba\docs")
HERE = Path(r"E:\VIN_SOC\Tasks\phase2-ueba\dataset_selection")
ROOT = Path(r"E:\VIN_SOC\Tasks")
P1 = ROOT / "phase1-alert-layer" / "dataset_selection"
FEATURES = ROOT / "phase2-ueba" / "features"


def vn(n: int) -> str:
    """1234567 -> '1.234.567' (kieu Viet Nam, dung trong tai lieu)."""
    return f"{n:,}".replace(",", ".")


def pct(x: float, nd: int = 1) -> str:
    return f"{x * 100:.{nd}f}".replace(".", ",") + "%"


def so(x: float, nd: int = 2) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def num(x: float, nd: int = 1) -> str:
    """56.5 -> '56,5' nhung 7.0 -> '7' (tai lieu viet so nguyen khong co phan thap phan)."""
    return str(int(x)) if float(x).is_integer() else so(x, nd)


# --------------------------------------------------------------- CERT-R42.md

def checks_cert(S: dict) -> list[tuple[str, str]]:
    c: list[tuple[str, str]] = []
    c.append(("so user", vn(S["so_user"])))
    c.append(("so PC", vn(S["so_pc"])))
    c.append(("so ngay", str(S["thoi_gian"]["so_ngay"])))
    c.append(("tong su kien", vn(S["tong_su_kien"])))

    for f in S["files"]:
        c.append((f"so dong {f['file']}", vn(f["dong"])))

    ins = S["insiders"]
    c.append(("tong insider", str(ins["tong"])))
    c.append(("ty le nen", pct(ins["ty_le_nen"])))

    for r in S["luat_ngay_tho"]:
        c.append((f"precision [{r['luat']}]", pct(r["precision"])))
        c.append((f"chon [{r['luat']}]", vn(r["chon"])))
    for r in S["phep_thu_1"]:
        c.append((f"precision [{r['luat']}]", pct(r["precision"])))
    for r in S["phep_thu_3"]:
        c.append((f"precision@70 [{r['baseline']}]", pct(r["precision@70"])))

    gap = S["gap_tan_cong_den_ngay_cuoi"]
    c.append(("gap trong 30 ngay", f"{gap['trong_30_ngay']}/{gap['tong']}"))

    roi = S["roi_to_chuc"]
    c.append(("so nguoi roi (LDAP)", vn(roi["ldap"])))
    c.append(("insider roi", str(roi["insider_roi"])))
    c.append(("nguoi lanh roi", str(roi["lanh_roi"])))
    return c


# ------------------------------------------------------------- Weaknesses.md

def checks_weak(S: dict) -> list[tuple[str, str]]:
    c: list[tuple[str, str]] = []

    w = S["W4"]
    c += [("W4 ngay y_event", vn(w["n_ngay_y_event"])),
          ("W4 ngay y_window", vn(w["n_ngay_y_window"])),
          ("W4 ngay cua so rong", vn(w["n_ngay_cua_so_rong"])),
          ("W4 ty le cua so rong", pct(w["ty_le_ngay_cua_so_rong"])),
          ("W4 ty le duong tren panel", pct(w["ty_le_duong_tren_panel"], 3))]

    w = S["W6"]
    c += [("W6 dong luoi day du", vn(w["n_dong_luoi_day_du"])),
          ("W6 ngay vang mat", vn(w["n_ngay_vang_mat"])),
          ("W6 ty le vang mat la cuoi tuan/le", pct(w["ty_le_vang_mat_la_cuoi_tuan_hoac_le"])),
          ("W6 so ngay le phat hien", str(w["n_ngay_le_phat_hien"]))]

    w = S["W1"]
    c += [("W1 ICC trung vi", so(w["ICC_median"])),
          ("W1 so dac trung ICC>0,5", str(w["n_dac_trung_ICC_tren_0_5"])),
          ("W1 so dac trung", str(w["n_dac_trung"])),
          ("W1 so dac trung std=0", str(len(w["dac_trung_std_trong_user_0"]))),
          ("W1 so user n_http hang so", str(w["bang"]["n_http"]["n_user_std_0"]))]

    w = S["W2"]
    c += [("W2 eta2 lon nhat", so(w["eta2_max"], 3)),
          ("W2 so o eta2>=0,05", str(w["n_o_eta2_tren_0_05"])),
          ("W2 so o eta2<0,02", str(w["n_o_eta2_duoi_0_02"])),
          ("W2 k dung", vn(w["k_dung"]))]
    for lv, v in w["precision_at_k_ngay"].items():
        c.append((f"W2 precision@k [{lv}]", pct(v, 2)))

    w = S["W5"]
    c += [("W5 N cho 95%", str(w["N_toi_da_cho_95_phan_tram"])),
          ("W5 insider duoi 30 ngay", str(w["n_insider_duoi_30_ngay"])),
          ("W5 it nhat bao nhieu ngay", str(w["ngay_hoat_dong_truoc_tan_cong"]["min"]))]

    w = S["W3"]
    c += [("W3 ty le nen", pct(w["ty_le_nen"])),
          ("W3 precision@70 tot nhat", pct(w["precision_at_70_tot_nhat"])),
          ("W3 AUC tot nhat", so(w["ket_qua"]["gradient_boosting"]["auc"], 3)),
          ("W3 lift", so(w["lift_tot_nhat"], 1) + "×"),
          ("W3 precision@70 psychometric", pct(w["ket_qua"]["psychometric"]["precision_at_70"])),
          ("W3 so dac trung khac biet", str(w["n_dac_trung_khac_biet_co_y_nghia"]))]

    w = S["W7a"]
    c += [("W7a ten mien co insider", vn(w["n_ten_mien_co_insider"])),
          ("W7a so ten mien precision>80", str(w["n_ten_mien_precision_tren_80"])),
          ("W7a so cua hau", str(w["n_ten_mien_cua_hau"]))]

    w = S["W7b"]
    c += [("W7b precision keylog", pct(w["keylog_precision"])),
          ("W7b so cua hau", str(w["n_cua_hau"]))]

    w = S["W8"]
    c += [("W8 insider r4.2", str(w["r4_2_tong"])),
          ("W8 insider r5.2", str(w["r5_2_tong"])),
          ("W8 insider r6.2", str(w["r6_2_tong"])),
          ("W8 kich ban 4 cua r5.2", str(w["r5_2_co_kich_ban_4"]))]
    return c


# ------------------------------------------------------------------ REPORT.md

def checks_report(C: dict, W: dict, B: dict, E: dict, F: dict, R: dict, D: dict,
                  MS: dict, KC: dict) -> list[tuple[str, str]]:
    """C=cert_r42 W=weakness B=step4 E=eda(p1) F=findings(p1) R=rule_landscape(p1)
    D=feature_design MS=model_summary KC=kiem_chung."""
    c: list[tuple[str, str]] = []

    # --- phase 1 ---------------------------------------------------------
    c += [("P1 tong alert", vn(E["total_alerts"])),
          ("P1 wazuh", vn(E["by_source"]["wazuh"])),
          ("P1 suricata", vn(E["by_source"]["suricata"])),
          ("P1 aminer", vn(E["by_source"]["aminer"])),
          ("P1 so rule", str(E["n_rules_total"])),
          ("P1 fp proxy", so(E["fp_proxy_pct"]) + "%"),
          ("P1 dedup 60s", so(E["dedup"]["60"], 1) + "%"),
          ("P1 top10 share", so(E["top10_share_pct"]) + "%"),
          ("P1 noise cover fp", so(E["noise_cover_of_fp_pct"]) + "%"),
          ("P1 so rule nhieu", str(E["n_noise_rules"]))]

    c += [("P1 aminer volume", so(F["found"]["aminer_vol_pct"]) + "%"),
          ("P1 aminer signal", so(F["found"]["aminer_signal_pct"], 1) + "%"),
          ("P1 trung lap parse", so(F["found"]["dup_pct_in_parse"], 1) + "%"),
          ("P1 lift dnsteal", so(F["found"]["lift_dnsteal_max"], 1) + "×")]

    g = R["group_summary"]
    c += [("P1 ROC-AUC event", so(R["auc_event"][0], 4)),
          ("P1 tat dinh", so(R["deterministic_pct"]) + "%"),
          ("P1 baseline cat volume", so(R["baseline_volume_cut_pct"], 2) + "%"),
          ("P1 rule luon FP", str(g["luôn FP (≥95%)"]["so_rule"])),
          ("P1 alert luon FP", vn(g["luôn FP (≥95%)"]["so_alert"])),
          ("P1 rule luon bang chung", str(g["luôn bằng chứng (≤5%)"]["so_rule"])),
          ("P1 alert luon bang chung", vn(g["luôn bằng chứng (≤5%)"]["so_alert"])),
          ("P1 rule map mo", str(g["MẬP MỜ (5–95%)"]["so_rule"])),
          ("P1 alert map mo", vn(g["MẬP MỜ (5–95%)"]["so_alert"])),
          ("P1 ty le map mo", so(g["MẬP MỜ (5–95%)"]["%_alert"]) + "%"),
          ("P1 so rule on dinh", str(R["n_stable"])),
          ("P1 so rule >=100", str(R["n_rules_ge100"])),
          ("P1 do phu event_label", so(R["event_label_coverage_pct"]) + "%"),
          ("P1 trong pha xac nhan", so(R["in_phase_confirmed_pct"]) + "%"),
          ("P1 ngoai pha co bang chung", so(R["out_phase_has_evidence_pct"], 1) + "%"),
          ("P1 so alert ngoai pha", vn(R["out_phase_has_evidence_n"])),
          ("P1 dnsteal time", vn(R["dnsteal_time"])),
          ("P1 dnsteal event", vn(R["dnsteal_event"])),
          ("P1 mat crack_passwords", so(R["baseline_phase_loss"]["crack_passwords"], 1) + "%"),
          ("P1 mat attacker_change_user", so(R["baseline_phase_loss"]["attacker_change_user"], 1) + "%")]
    for src, k in [("Wazuh", "86,36%"), ("Suricata", "11,55%"), ("AMiner", "2,09%")]:
        c.append((f"P1 ty trong {src}", so(R["by_source"][src]["%_alert"]) + "%"))

    # --- phase 2: dataset ------------------------------------------------
    c += [("P2 tong su kien", vn(C["tong_su_kien"])),
          ("P2 so user", vn(C["so_user"])),
          ("P2 so PC", vn(C["so_pc"])),
          ("P2 so ngay", str(C["thoi_gian"]["so_ngay"])),
          ("P2 tong insider", str(C["insiders"]["tong"])),
          ("P2 ty le nen", pct(C["insiders"]["ty_le_nen"])),
          ("P2 do thua tin hieu", pct(C["do_thua_tin_hieu"]["ty_le"], 3))]
    for f in C["files"]:
        c.append((f"P2 dong {f['file']}", vn(f["dong"])))
    for p in C["peer_groups"]:
        c.append((f"P2 so nhom {p['muc']}", str(p["so_nhom"])))
    for r in C["luat_ngay_tho"][:1] + C["luat_ngay_tho"][3:4]:
        c.append((f"P2 precision [{r['luat']}]", pct(r["precision"])))
    for r in C["phep_thu_1"]:
        c.append((f"P2 precision [{r['luat']}]", pct(r["precision"])))
    for r in C["phep_thu_3"][:2]:
        c.append((f"P2 precision@70 [{r['baseline']}]", pct(r["precision@70"])))
    c += [("P2 5-fold trung binh", pct(C["phep_thu_4"]["test_trung_binh"])),
          ("P2 5-fold do lech", pct(C["phep_thu_4"]["test_do_lech_chuan"])),
          ("P2 gap 30 ngay", f"{C['gap_tan_cong_den_ngay_cuoi']['trong_30_ngay']}/"
                             f"{C['gap_tan_cong_den_ngay_cuoi']['tong']}"),
          ("P2 gap trung vi", num(C["gap_tan_cong_den_ngay_cuoi"]["trung_vi_chung"])),
          ("P2 so nguoi roi", vn(C["roi_to_chuc"]["ldap"]))]

    # --- phase 2: diem yeu ------------------------------------------------
    c += [("W4 y_event", vn(W["W4"]["n_ngay_y_event"])),
          ("W4 y_window", vn(W["W4"]["n_ngay_y_window"])),
          ("W4 ty le cua so rong", pct(W["W4"]["ty_le_ngay_cua_so_rong"])),
          ("W4 ty le duong", pct(W["W4"]["ty_le_duong_tren_panel"], 3)),
          ("W6 luoi day du", vn(W["W6"]["n_dong_luoi_day_du"])),
          ("W6 vang mat", vn(W["W6"]["n_ngay_vang_mat"])),
          ("W6 ty le cuoi tuan/le", pct(W["W6"]["ty_le_vang_mat_la_cuoi_tuan_hoac_le"])),
          ("W1 ICC", so(W["W1"]["ICC_median"])),
          ("W1 user n_http hang so", str(W["W1"]["bang"]["n_http"]["n_user_std_0"])),
          ("W2 eta2 max", so(W["W2"]["eta2_max"], 3)),
          ("W5 min ngay", str(W["W5"]["ngay_hoat_dong_truoc_tan_cong"]["min"])),
          ("W5 insider duoi 30 ngay", str(W["W5"]["n_insider_duoi_30_ngay"])),
          ("W3 precision@70", pct(W["W3"]["precision_at_70_tot_nhat"])),
          ("W3 AUC", so(W["W3"]["ket_qua"]["gradient_boosting"]["auc"], 3)),
          ("W3 lift", so(W["W3"]["lift_tot_nhat"], 1) + "×"),
          ("W3 logistic", pct(W["W3"]["ket_qua"]["logistic"]["precision_at_70"])),
          ("W3 logistic AUC", so(W["W3"]["ket_qua"]["logistic"]["auc"], 3)),
          ("W3 psychometric", pct(W["W3"]["ket_qua"]["psychometric"]["precision_at_70"])),
          ("W3 psychometric AUC", so(W["W3"]["ket_qua"]["psychometric"]["auc"], 3)),
          ("W3 so dac trung", str(W["W3"]["n_dac_trung_khac_biet_co_y_nghia"])),
          ("W7a ten mien", vn(W["W7a"]["n_ten_mien_co_insider"])),
          ("W7a precision>80", str(W["W7a"]["n_ten_mien_precision_tren_80"])),
          ("W8 r4.2", str(W["W8"]["r4_2_tong"])),
          ("W8 r5.2", str(W["W8"]["r5_2_tong"])),
          ("W8 r6.2", str(W["W8"]["r6_2_tong"])),
          ("W8 kb4 cua r5.2", str(W["W8"]["r5_2_co_kich_ban_4"]))]
    for lv in ["role", "team", "department", "functional_unit"]:
        c.append((f"W2 precision@k [{lv}]", pct(W["W2"]["precision_at_k_ngay"][lv], 2)))
    mw = {r["dac_trung"]: r for r in W["W3"]["mann_whitney"]}
    for d in ["n_device_connect", "n_file", "n_logon_logoff"]:
        c += [(f"W3 insider [{d}]", so(mw[d]["insider"])),
              (f"W3 lanh [{d}]", so(mw[d]["lanh"])),
              (f"W3 AUC don bien [{d}]", so(mw[d]["auc_don_bien"], 3))]
    for t in W["W7b"]["bang"][:3]:
        c.append((f"W7b {t['token']}", f"{t['n_insider']}/{t['n_user']}"))

    # --- phase 2: risk set chinh thuc (sau burn-in, buoc 5) ---------------
    r = D["risk_set"]
    c += [("RS o truoc", vn(r["truoc"]["n_o"])),
          ("RS o sau", vn(r["sau"]["n_o"])),
          ("RS o bo", vn(r["n_o_bo"])),
          ("RS duong bo", str(r["n_duong_bo"])),
          ("RS nen truoc", pct(r["truoc"]["ty_le_nen"], 4)),
          ("RS nen sau", pct(r["sau"]["ty_le_nen"], 4)),
          ("RS tran truoc", pct(r["truoc"]["tran_persona"], 2)),
          ("RS tran sau", pct(r["sau"]["tran_persona"], 2))]
    for row in D["do_phan_giai"]["bang"]:
        if row["dac_trung"] in ("n_domain_moi >= 1", "domain == wikileaks.org", "ext = exe"):
            c += [(f"RS n_o [{row['dac_trung']}]", vn(row["n_o"])),
                  (f"RS precision [{row['dac_trung']}]", pct(row["precision"], 2)),
                  (f"RS lift [{row['dac_trung']}]", so(row["lift"], 1) + "×")]
    z = D["iqr_zero"]["ty_le"]
    c.append(("RS IQR cao nhat", pct(max(z.values()))))

    # --- phase 2: moc buoc 4 ---------------------------------------------
    t = B["tran_persona"]
    c += [("B4 o ngay lam viec", vn(t["n_o_ngay_lam_viec"])),
          ("B4 o duong", vn(t["n_o_duong"])),
          ("B4 ty le nen ngay", pct(t["ty_le_nen_ngay"], 3)),
          ("B4 tran persona", pct(t["precision_at_k"], 2)),
          ("B4 tran persona", pct(t["precision_at_k"], 2))]
    for k, v in B["kich_ban"].items():
        c += [(f"B4 kb{k} nguoi", str(v["n_nguoi"])),
              (f"B4 kb{k} cua so min", str(v["cua_so"]["min"])),
              (f"B4 kb{k} cua so trung vi", num(v["cua_so"]["trung_vi"])),
              (f"B4 kb{k} cua so max", str(v["cua_so"]["max"])),
              (f"B4 kb{k} ngay doc hai trung vi", num(v["ngay_doc_hai"]["trung_vi"])),
              (f"B4 kb{k} o duong", str(v["n_o_duong"])),
              (f"B4 kb{k} ty trong", pct(v["ty_le_trong_tong_duong"]))]
    for d, v in B["std_trong_user_nguoi_lanh"].items():
        c += [(f"B4 std [{d}]", so(v["std_trong_user_trung_vi"], 3)),
              (f"B4 hang so [{d}]", pct(v["ty_le_user_hang_so"]))]

    c += _checks_report_buoc6(MS, KC)
    return c


def _checks_report_buoc6(M: dict, K: dict) -> list[tuple[str, str]]:
    """★ §12.3 cua REPORT.md — canh phan BUOC 6 cua bao cao trinh mentor.

    ⚠️ LY DO TON TAI (vong soat 2026-08-06). Muc `CAP` cua REPORT.md truoc day chi tro toi
    cac JSON cua buoc 1-5, nen TOAN BO phan buoc 6 cua bao cao mentor nam NGOAI cong. Hau
    qua do duoc: sau vong dinh chinh Codex #2, `MODEL-PLAN.md` da sua nhung REPORT.md van
    mang ba con so cu (OOF 28,06% - dung phai la 23,72%; hop 261,8 - dung la 279; ghep
    29,74%/13,81% - dung la 30,98%/19,05%) ma `check_doc` bao 963/963 XANH.

    Hai JSON duoc dua vao `CAP` (khong doc lut tu dia) de dong tieu de in ra khi chay LIET
    KE dung nhung nguon dang canh — pham vi phu cua cong phai NHIN THAY DUOC, vi chinh viec
    khong nhin thay no la nguyen nhan cua lop loi tren.
    """
    c: list[tuple[str, str]] = []

    if M:
        G = {(r["mo_hinh"], r["c"], r["nhanh"]): r
             for r in M["bang"] if r["ma_tran"] == "goc" and r["diem"] == "tho"}
        # bang ablation g1 <-> g4 cua §12.3, va cau hinh da chot
        for ten, nh in [("copula", "ca_nhan"), ("copula", "g1_ca_nhan"),
                        ("copula", "g4_ca_nhan")]:
            r = G.get((ten, 1, nh))
            if r:
                c += [(f"RP p@k [{ten}/{nh}]", pct(r["p_at_k"], 2)),
                      (f"RP onset [{ten}/{nh}]", pct(r["p_khoi_phat"], 2)),
                      (f"RP lift [{ten}/{nh}]", so(r["lift_role"], 2) + "×")]
        # PCA: bao cao chi trich `p@k` va onset lam vi du cho canh bao ①, khong trich lift
        r = G.get(("pca", 1, "day_du"))
        if r:
            c += [("RP p@k [pca]", pct(r["p_at_k"], 2)),
                  ("RP onset [pca]", f"{r['inc_bat_khoi_phat']}/42"
                   if "inc_bat_khoi_phat" in r else pct(r["p_khoi_phat"], 2))]

    if K:
        x = K.get("xao_ngay") or {}
        if x:
            c += [("RP xao that", pct(x["precision_that"], 2)),
                  ("RP xao tb", pct(x["precision_xao_tb"], 2)),
                  ("RP ty le tin hieu ngay", pct(x["ty_le_tin_hieu_ngay"], 1))]
        kh = K.get("khoang_cach") or {}
        for d in kh.get("theo_khoang", []):
            if d["ty_le_canh_bao"] is not None:
                c.append((f"RP khoang [{d['khoang']}]", pct(d["ty_le_canh_bao"], 3)))
        if kh:
            c.append(("RP lanh ty le", pct(kh["ty_le_canh_bao_user_lanh"], 3)))
        # ⚠️ ba con so DA TUNG SAI trong REPORT.md — chinh la ly do ham nay ton tai
        o = K.get("user_oof") or {}
        if o:
            # dai `[min - max]` viet khong kem dau % trong bao cao -> canh dang so tran
            c += [("RP oof p@k", pct(o["precision_at_k"], 2)),
                  ("RP oof min", so(o["precision_hieu_chinh_min"] * 100, 2)),
                  ("RP oof max", so(o["precision_hieu_chinh_max"] * 100, 2))]
        q = K.get("tuong_quan") or {}
        if q:
            c += [("RP spearman toan bo", so(q["spearman_toan_bo"], 4)),
                  ("RP spearman duong", so(q["spearman_tren_ngay_duong"], 4)),
                  ("RP jaccard", so(q["jaccard_topk"], 3)),
                  ("RP tp hop", str(q["tp"]["hop"])),
                  ("RP tp copula", str(q["tp"]["copula"])),
                  ("RP gop p@k", pct(q["gop"]["p_at_k"], 2)),
                  ("RP gop onset", pct(q["gop"]["onset"], 2))]
        # bao cao chi ban ve DIEM GAY 2 -> 5; hai muc 10/20 nam o MODEL-PLAN §6.5
        tv = K.get("tai_van_hanh") or {}
        for b in tv.get("duong_cong_ngan_sach", []):
            if b["alert_moi_ngay"] in (2, 5):
                c += [(f"RP ngan sach [{b['alert_moi_ngay']}] p", pct(b["precision"], 2)),
                      (f"RP ngan sach [{b['alert_moi_ngay']}] r", pct(b["recall_ngay"], 2))]
    return c


# --------------------------------------------------------- FEATURE-PLAN.md

def _checks_store(S: dict) -> list[tuple[str, str]]:
    """§13.4 — canh so do tren STORE DA DUNG, khong phai so thiet ke.

    Tach rieng vi day la nguon JSON thu ba cua FEATURE-PLAN.md (sau feature_design va
    audit_r2), va vi no chi ton tai sau khi P1-P5 xong.
    """
    c: list[tuple[str, str]] = []

    k = S["kiem_ke"]
    for n, v in k["theo_nhom"].items():
        c.append((f"ST so cot [{n}]", f"**{v}**"))
    c.append(("ST tong cot", f"**{k['tong']} cột**"))
    for h, v in k["theo_huong"].items():
        c.append((f"ST huong [{h}]", f"**{v}**"))
    c.append(("ST g3 che do A", str(len(k["g3_che_do"]["A_dac_trung"]))))
    for n, ho in k["ho_cot"].items():
        for ten, v in ho.items():
            if ten != "khac":
                c.append((f"ST ho [{n}.{ten}]", f"**{v}**"))

    p = S["do_phu"]
    c += [("ST o risk set", vn(p["n_o_risk_set"])),
          ("ST so cot chet", f"**{p['n_cot_chet']}** cột")]
    for r in p["cot_chet"]:
        c.append((f"ST do phu [{r['cot']}]", pct(r["ty_le_khac_0"], 4)))
    for n, v in p["phu_theo_nhom"].items():
        c.append((f"ST do phu trung vi [{n}]", pct(v)))

    for n, v in S["thieu_lich_su"].items():
        if n == "hop":
            # ⚠️ KHONG cong `n_o_duong_mat` cua tung nhom — cac tap chong len nhau
            c += [("ST o duong thieu (hop)", str(v["n_o_duong_thieu"])),
                  ("ST chong lan g1/g2", str(v["chong_lan_g1_g2"]))]
            continue
        c += [(f"ST NaN trung binh [{n}]", pct(v["ty_le_nan_trung_binh"], 2)),
              (f"ST NaN cao nhat [{n}]", pct(v["ty_le_nan_cao_nhat"], 2))]

    L = S["leave_one_out"]
    for r in L["n_http"]["theo_dai"]:
        c += [(f"ST LOO o [{r['n_dong_nghiep']}]", vn(r["n_o"])),
              (f"ST LOO lech [{r['n_dong_nghiep']}]", so(r["lech_tuyet_doi_tb"], 4))]
    for ten in ("n_device_connect", "n_http"):
        c.append((f"ST LOO ty le khac [{ten}]", pct(L[ten]["ty_le_o_khac"], 2)))
    c.append(("ST LOO duoi min_peer",
              pct(L["kich_thuoc_nhom"]["ty_le_o_nhom_duoi_min_peer"], 2)))

    F = S["first_seen"]
    for r in F["bang"]:
        c += [(f"ST FS o [{r['cot']}]", vn(r["n_o"])),
              (f"ST FS ty le [{r['cot']}]", pct(r["ty_le_o"], 2)),
              (f"ST FS precision [{r['cot']}]", pct(r["precision"], 2)),
              (f"ST FS lift [{r['cot']}]", so(r["lift"], 1) + "×")]
    cl = F["chong_lan_domain"]
    c += [("ST FS chong lan", vn(cl["n_ca_hai"])),
          ("ST FS jaccard", so(cl["jaccard"], 3))]
    kc = F["khoang_cach_domain"]
    c += [("ST FS khoang cach NaN", pct(kc["ty_le_nan"], 2)),
          ("ST FS khoang cach trung vi", num(kc["trung_vi"])),
          ("ST FS khoang cach p95", num(kc["p95"])),
          ("ST FS khoang cach max", num(kc["max"]))]

    F = FEATURES / "feature_summary.json"
    if F.exists():
        f = json.loads(F.read_text(encoding="utf-8"))
        d = f["dong_hang"]
        c += [("FS cot dang khoang",
               f"**{d['n_cot_phai_bao_cao_dang_khoang']}/{d['n_cot']}**")]
        for r in d["bien_do_lon_nhat"][:4]:
            c += [(f"FS o hoa [{r['cot']}]", vn(r["n_dong_hang"])),
                  (f"FS bien do [{r['cot']}]", so(r["bien_do"] * 100, 2))]
        w = f["cuc_tri_winsorize"]
        c += [("FS cham bien lon nhat", pct(w["ty_le_cham_bien_lon_nhat"], 4)),
              ("FS cot cham bien", w["cot_cham_bien_nhieu_nhat"])]
        t = f["tien_xu_ly"]
        c += [("FS cot vao mo hinh", f"= {t['n_cot_ra']} cột"),
              ("FS cap bi loai", f"**{t['n_cap_bi_loai']}** cột bị loại"),
              ("FS log1p", f"**{t['n_log1p']}** cột"),
              ("FS khong scale", f"**{t['n_khong_scale']}** cột không scale")]

        # §11b — nhanh onset-only, DANG KY TRUOC. Canh o day de dac ta khong the bi sua
        # ngam sau khi P10 chay xong: moi con so trong §11b phai truy nguoc ve JSON nay.
        o = f.get("nhanh_onset")
        if o:
            c += [("ON moc", f"= 60"),
                  ("ON cot bi bo", f"**{o['n_cot_bi_bo']}** cột"),
                  ("ON cot con lai", f"**{o['n_cot_store_con_lai']}** cột")]
            for tap, v in o["theo_tap"].items():
                c += [(f"ON o [{tap}]", f"**{vn(v['n_o'])}**"),
                      (f"ON chenh o [{tap}]", f"**+{vn(v['chenh_o_so_voi_nhanh_chinh'])}**"),
                      (f"ON k [{tap}]", f"**{vn(v['k'])}**"),
                      (f"ON nen [{tap}]", f"**{pct(v['nen'], 4)}**"),
                      (f"ON tran [{tap}]", f"**{pct(v['tran_persona'], 2)}**"),
                      (f"ON k khoi phat [{tap}]", f"**{v['k_khoi_phat']}**"),
                      (f"ON nen khoi phat [{tap}]", f"**{pct(v['nen_khoi_phat'], 4)}**")]

    T = S["du_thua"]
    c += [("ST du thua so cap", f"**{T['n_cap_vuot_nguong']}** cặp"),
          ("ST du thua so cot", f"**{T['n_cot_do']}** cột")]
    for x in T["cap"]:
        c.append((f"ST du thua r [{x['a']}|{x['b']}]", so(abs(x["r"]), 4)))

    R = S["r2_theo_nhom"]
    if R:
        for n, v in R["theo_nhom"].items():
            c.append((f"ST R2 [{n}]", f"| {v['n_cot']} | **{v['n_gan_co']}** | "
                                      f"{pct(v['ty_le_gan_co'], 1)}"))
    return c


def _checks_p8_doi_voi_dac_trung(E: dict) -> list[tuple[str, str]]:
    """§13.6 — phan hoi nguoc tu P8 GD3 ve THIET KE dac trung.

    ⚠️ Ba mo hinh o §13.6 chay tren DUNG cung 42 cot g3+g5, nen dieu duy nhat khac nhau la
    MO HINH. So `lift_role` cua chung la luan cu trung tam cua muc do — go tay mot con so o
    day la lam hong chinh phat hien.
    """
    pc = E.get("phan_chung") or {}
    m = (pc.get("oof_ensemble") or {}).get("metric") or {}
    c: list[tuple[str, str]] = []
    for ten, r in m.items():
        c += [(f"FP §13.6 p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"FP §13.6 onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
              (f"FP §13.6 lift role [{ten}]", so(r["lift_role"], 2)),
              (f"FP §13.6 top5 [{ten}]", pct(r["top5_ty_le"], 2))]
    if {"vae", "copula"} <= set(m) and m["copula"]["lift_role"]:
        c.append(("FP §13.6 ti so lift vae/copula",
                  so(m["vae"]["lift_role"] / m["copula"]["lift_role"], 1)))
    tt = pc.get("tap_trung") or {}
    if tt:
        c += [("FP §13.6 role n canh bao", str(tt["role_tap_trung_nhat_n"])),
              ("FP §13.6 role ten", str(tt["role_tap_trung_nhat"]))]
    xn = pc.get("xao_ngay") or {}
    if xn:
        c.append(("FP §13.6 tin hieu khong persona", pct(xn["ty_le_tin_hieu_ngay"], 2)))
    return c


def checks_feature(D: dict, B: dict, W: dict, A: dict | None = None,
                   S: dict | None = None, E: dict | None = None,
                   P8D: dict | None = None) -> list[tuple[str, str]]:
    """D=feature_design B=step4_baseline W=weakness A=audit_r2 S=store_summary
    E=ensemble P8D=dang_ky_p8d.

    ⚠️ Ten tham so phai KHOP THU TU cua danh sach JSON o `KIEM` — chung duoc truyen theo
    VI TRI. Doi ten `D` thanh mot nghia khac se lam ca than ham doc nham nguon, va khong
    gi bao vi kieu du lieu deu la `dict`.
    """
    c: list[tuple[str, str]] = []

    if S:
        c += _checks_store(S)
    if E:
        c += _checks_p8_doi_voi_dac_trung(E)
    if P8D:
        # §13.6 cap nhat: chieu THU BA — cach bien doi diem (P8 GD4, KHONG nhan)
        mh = P8D["can_cu"]["mau_hinh_he_thong"]
        for ten in ("khoi_phat", "tho"):
            c += [(f"FP §13.6 trung vi top5 [{ten}]", so(mh[ten]["trung_vi_top5"], 4)),
                  (f"FP §13.6 qua [{ten}]", f"{mh[ten]['qua'][0]}/{mh[ten]['qua'][1]}")]

    if A:
        c += [("R2 so cot quet", str(A["n_cot_da_quet"])),
              ("R2 so cot gan co", str(A["n_cot_gan_co"])),
              ("R2 k dev", vn(A["k"])),
              ("R2 nguong", pct(A["nguong"], 2))]
        for x in A["cot_gan_co"]:
            n = x["cot"]
            c += [(f"R2 xep hang [{n}]", pct(x["precision_xep_hang"], 2)),
                  (f"R2 luat n_o [{n}]", vn(x["luat_n_o"])),
                  (f"R2 luat precision [{n}]", pct(x["luat_precision"], 2))]
            tach = x.get("tach") or {}
            if tach.get("lift_phat_hien_ngay"):
                c += [(f"R2 lift nguoi [{n}]", so(tach["lift_phat_hien_nguoi"], 1) + "×"),
                      (f"R2 lift ngay [{n}]", so(tach["lift_phat_hien_ngay"], 1) + "×")]
            ti = x.get("tach_insider") or {}
            if ti:
                c += [(f"R2 trong insider [{n}]", pct(ti["precision_trong_insider"], 2)),
                      (f"R2 lift dinh vi ngay [{n}]", so(ti["lift_dinh_vi_ngay"], 2) + "×")]
            kp = x.get("khoi_phat") or {}
            if kp:
                c.append((f"R2 khoi phat [{n}]", pct(kp["precision_khoi_phat"], 2)))
            if "precision_bi_quan" in x and x["n_dong_hang"] > 100:
                # chi canh nhung cot co bien do dang ke — cot khong hoa thi ba so trung nhau
                c += [(f"R2 bi quan [{n}]", pct(x["precision_bi_quan"], 2)),
                      (f"R2 lac quan [{n}]", pct(x["precision_lac_quan"], 2)),
                      (f"R2 o dong hang [{n}]", vn(x["n_dong_hang"]))]
        if A["cot_gan_co"] and A["cot_gan_co"][0].get("khoi_phat"):
            c += [("R2 k khoi phat", str(A["cot_gan_co"][0]["khoi_phat"]["k_khoi_phat"])),
                  ("R2 nen khoi phat", pct(A["nen_khoi_phat"], 4))]
        ti = (A["cot_gan_co"][0].get("tach_insider") or {}) if A["cot_gan_co"] else {}
        if ti:
            c += [("R2 o insider", vn(ti["n_o_insider"])),
                  ("R2 k insider", vn(ti["k_insider"])),
                  ("R2 nen insider", pct(ti["nen_insider"], 2))]

    r = D["risk_set"]
    c += [("FP burn-in", str(r["burn_in"])),
          ("FP o truoc", vn(r["truoc"]["n_o"])),
          ("FP o sau", vn(r["sau"]["n_o"])),
          ("FP k", vn(r["sau"]["k"])),
          ("FP nen truoc", pct(r["truoc"]["ty_le_nen"], 4)),
          ("FP nen sau", pct(r["sau"]["ty_le_nen"], 4)),
          ("FP tran truoc", pct(r["truoc"]["tran_persona"], 2)),
          ("FP tran sau", pct(r["sau"]["tran_persona"], 2)),
          ("FP o bo", vn(r["n_o_bo"])),
          ("FP ty le o bo", pct(r["ty_le_o_bo"])),
          ("FP duong bo", str(r["n_duong_bo"])),
          ("FP 120 ty le o bo", pct(1 - r["doi_chung_120"]["n_o"] / r["truoc"]["n_o"])),
          ("FP 120 duong bo", str(r["doi_chung_120"]["n_duong_bo"])),
          ("FP 120 k", str(r["doi_chung_120"]["k"]))]
    td = r["tenure_ngay_duong"]
    c += [("FP tenure duong min", str(td["min"])),
          ("FP tenure duong p05", num(td["p05"])),
          ("FP tenure duong trung vi", num(td["trung_vi"])),
          ("FP tenure duong max", str(td["max"])),
          ("FP tenure duong <120", str(td["n_duoi_120"]))]

    z = D["iqr_zero"]
    c += [("FP cua so IQR", str(z["cua_so"])),
          ("FP so dac trung IQR>50%", f'{z["n_dac_trung_tren_50"]}/{z["n_dac_trung"]}')]
    for k, v in z["ty_le"].items():
        c.append((f"FP IQR=0 [{k}]", pct(v)))

    # ban CHI TREN DEV — bang chung rang phan hoach 🅐/🅑 khong phu thuoc user cua test
    zd = D.get("iqr_zero_dev")
    if zd:
        c += [("FP IQR dev n_user", vn(zd["n_user_dev"])),
              ("FP IQR dev khoang trong", so(zd["khoang_trong"] * 100, 2)),
              ("FP IQR dev tren", pct(zd["gan_nguong_nhat_tren"], 2)),
              ("FP IQR dev duoi", pct(zd["gan_nguong_nhat_duoi"], 2))]
        for k in ("n_http", "n_logon_logoff"):
            c.append((f"FP IQR dev [{k}]", pct(zd["ty_le"][k], 2)))
        # lech lon nhat giua hai cach do — con so quyet dinh cua muc nay
        lech = max(abs(zd["ty_le"][k] - z["ty_le"][k]) for k in z["ty_le"])
        c.append(("FP IQR dev lech max", so(lech * 100, 2)))

    zp = D["iqr_zero_peer"]
    c.append(("FP so dac trung IQR peer>50%", f'{zp["n_dac_trung_tren_50"]}/{zp["n_dac_trung"]}'))
    for k, v in zp["ty_le"].items():
        c.append((f"FP IQR peer=0 [{k}]", pct(v)))

    for kb, v in D["nhiem_baseline"]["theo_kich_ban"].items():
        c += [(f"FP nhiem kb{kb} trung binh", so(v["trung_binh"], 1)),
              (f"FP nhiem kb{kb} max", str(v["max"])),
              (f"FP nhiem kb{kb} ty le >=10", pct(v["ty_le_nhiem_tren_10"]))]

    for k, v in D["n_events_thanh_phan"].items():
        c.append((f"FP n_events [{k}]", pct(v)))

    rs = D["role_size"]
    c += [("FP role min", str(rs["min"])), ("FP role p25", num(rs["p25"])),
          ("FP role trung vi", num(rs["trung_vi"])), ("FP role max", str(rs["max"]))]
    for m in ("5", "10"):
        n = rs["nguong"][m]
        c += [(f"FP role <{m} so nhom", str(n["n_role"])),
              (f"FP role <{m} so user", str(n["n_user"])),
              (f"FP role <{m} ty le", pct(n["ty_le_dan_so"]))]

    dp = D["do_phan_giai"]
    c += [("FP nguong cong kiem", pct(dp["nguong_cong_kiem"], 2))]
    for r in dp["bang"]:
        t = r["dac_trung"]
        c += [(f"FP n_o [{t}]", vn(r["n_o"])),
              (f"FP precision [{t}]", pct(r["precision"], 2)),
              (f"FP lift [{t}]", so(r["lift"], 1) + "×")]

    c += [("FP so domain", vn(D["domain_phan_biet"]["n_domain"])),
          ("FP cap user-ngay-domain", vn(D["domain_phan_biet"]["n_cap_user_ngay_domain"]))]

    for r in D["novelty_theo_tenure"]:
        c += [(f"FP novelty n_ngay [{r['dai']}]", vn(r["n_ngay"])),
              (f"FP novelty trung binh [{r['dai']}]", so(r["domain_moi_trung_binh"])),
              (f"FP novelty ty le [{r['dai']}]", pct(r["ty_le_ngay_co_domain_moi"])),
              (f"FP novelty ty le duong [{r['dai']}]", pct(r["ty_le_ngay_duong"], 3))]

    p = D["pc_tap_trung"]
    c += [("FP ty le user 1 PC", pct(p["ty_le_user_chi_1_pc"])),
          ("FP n_pc max", vn(p["n_pc_max"]))]

    l = D["ldap_on_dinh"]
    c += [("FP so thang LDAP", str(l["n_thang"])),
          ("FP so role", str(l["n_role"])),
          ("FP dong/thang min", vn(l["dong_moi_thang_min"])),
          ("FP dong/thang max", vn(l["dong_moi_thang_max"])),
          ("FP user doi role", f"{l['so_user_doi']['role']}/{vn(l['n_user'])}")]

    for k, v in D["ext_phan_bo"].items():
        c.append((f"FP ext [{k}]", vn(v)))

    e = D["email_co_ban"]
    c += [("FP email tu ngoai", pct(e["ty_le_from_external"])),
          ("FP email co dinh kem", pct(e["ty_le_co_dinh_kem"]))]

    # moc muon tu cac buoc truoc
    c += [("FP tran persona", pct(B["tran_persona"]["precision_at_k"], 2)),
          ("FP luoi day du", vn(W["W6"]["n_dong_luoi_day_du"])),
          ("FP min ngay lich su", str(W["W5"]["ngay_hoat_dong_truoc_tan_cong"]["min"])),
          ("FP psychometric", pct(W["W3"]["ket_qua"]["psychometric"]["precision_at_70"])),
          ("FP ty le cua so rong", pct(W["W4"]["ty_le_ngay_cua_so_rong"]))]
    for d in ["n_device_connect", "n_file", "n_logon_logoff"]:
        c.append((f"FP hang so [{d}]", pct(B["std_trong_user_nguoi_lanh"][d]["ty_le_user_hang_so"])))
    return c


# ------------------------------------------------------- PROBLEM-DEFINITION.md

def checks_problem(P: dict, W: dict) -> list[tuple[str, str]]:
    c: list[tuple[str, str]] = []
    g = P["chung"]
    c += [("PD burn-in danh gia", str(g["burn_in_danh_gia"])),
          ("PD so ngay neo", str(g["so_ngay_neo"])),
          ("PD max ngay xu huong", str(g["max_ngay_xu_huong"])),
          ("PD so ngay lich", str(g["n_ngay_lich"])),
          ("PD user moi ngay", str(round(g["user_moi_ngay"]))),
          ("PD seed", str(g["seed_sinh_split"]))]

    for ten, d in P["lop"].items():
        for tap in ("toan_bo", "dev", "test"):
            v = d[tap]
            c += [(f"PD {ten}/{tap} n_o", vn(v["n_o"])),
                  (f"PD {ten}/{tap} k", vn(v["k"])),
                  (f"PD {ten}/{tap} nen", pct(v["ty_le_nen"], 4)),
                  (f"PD {ten}/{tap} tran", pct(v["tran_persona"], 2))]
        c.append((f"PD {ten} so user", vn(d["toan_bo"]["n_user"])))
    for tap in ("dev", "test"):
        c.append((f"PD A/{tap} so insider", str(P["lop"]["A"][tap]["n_insider"])))

    for x in P["ngan_sach"]:
        b = x["canh_bao_moi_ngay_toan_bo"]
        c.append((f"PD ngan sach {b} mat do", so(x["mat_do"], 1)))
        for ten, v in x["chuan_hoa"].items():
            c.append((f"PD ngan sach {b} k[{ten}]", vn(v["k"])))
    c.append(("PD canh bao/ngay mac dinh", so(P["ngan_sach_tai_k_mac_dinh"]["canh_bao_moi_ngay"], 2)))
    c.append(("PD mat do mac dinh", so(P["ngan_sach_tai_k_mac_dinh"]["mat_do"], 1)))
    for ten in ("dev", "test"):
        u = P["lop"]["A"][ten]
        c.append((f"PD user/ngay [{ten}]", so(P["ngan_sach"][0]["chuan_hoa"][ten]["user_moi_ngay"], 1)))

    for x in P["lop_B_lead_time"]:
        L = x["L"]
        c += [(f"PD B L={L} n_o", vn(x["n_o"])), (f"PD B L={L} k", str(x["k"])),
              (f"PD B L={L} nen", pct(x["ty_le_nen"], 4)),
              (f"PD B L={L} lift", so(x["lift_so_voi_A"], 1) + "×"),
              (f"PD B L={L} giu", pct(x["ty_le_ngay_duong_giu"]))]
    cl = P["con_lai_ngay_duong"]
    c.append(("PD con lai max", str(cl["max_toan_bo"])))
    for kb in ("1", "2", "3"):
        c.append((f"PD con lai kb{kb}", f'{cl[kb]["min"]}–{cl[kb]["max"]}'))

    for ten, v in P["doc_lap"].items():
        c += [(f"PD doc lap {ten} ngay duong", vn(v["n_ngay_duong"])),
              (f"PD doc lap {ten} insider", str(v["n_insider"])),
              (f"PD doc lap {ten} trung vi", num(v["ngay_moi_insider_trung_vi"])),
              (f"PD doc lap {ten} max", str(v["max"]))]
        for kb, n in v["theo_kich_ban"].items():
            c.append((f"PD doc lap {ten} kb{kb}", vn(n)))

    for x in P["pha_hoa"]:
        c += [(f"PD pha hoa n_o [{x['dac_trung']}]", vn(x["n_o_dong_hang"])),
              (f"PD pha hoa bi quan [{x['dac_trung']}]", pct(x["bi_quan"], 2)),
              (f"PD pha hoa lac quan [{x['dac_trung']}]", pct(x["lac_quan"], 2)),
              (f"PD pha hoa bien do [{x['dac_trung']}]", so(x["bien_do"] * 100, 2))]

    c += [("PD ty le cua so rong", pct(W["W4"]["ty_le_ngay_cua_so_rong"])),
          ("PD ngay cua so rong", vn(W["W4"]["n_ngay_cua_so_rong"])),
          ("PD y_window", vn(W["W4"]["n_ngay_y_window"])),
          ("PD persona muc user", pct(W["W3"]["precision_at_70_tot_nhat"]))]
    return c


def _checks_p8_doi_voi_mo_hinh(E: dict) -> list[tuple[str, str]]:
    """§6.11 — GD3 doi voi TANG MO HINH: §6.8 noi "ensemble dang lam", ngoai mau thi khong.

    ⚠️ Con so trung tam la KHOANG CACH in-sample ↔ OOF cua TUNG mo hinh: chung lech len
    KHONG BANG NHAU, nen hieu cua hai so in-sample (`+5,85` cua §6.8) la mot dai luong
    khong co nghia. Do la luan cu cua muc, nen no phai duoc sinh chu khong go tay.
    """
    pc = E.get("phan_chung") or {}
    m = (pc.get("oof_ensemble") or {}).get("metric") or {}
    ins = pc.get("in_sample") or {}
    kc = pc.get("khoang_cach_is_oof") or {}
    c: list[tuple[str, str]] = []
    for ten, r in m.items():
        c += [(f"MP §6.11 oof p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"MP §6.11 oof onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
              (f"MP §6.11 oof lift [{ten}]", so(r["lift_role"], 2)),
              (f"MP §6.11 oof top5 [{ten}]", pct(r["top5_ty_le"], 2))]
        if ten in ins:
            c.append((f"MP §6.11 in-sample p@k [{ten}]", pct(ins[ten]["p_at_k"], 2)))
    for ten, r in kc.items():
        c.append((f"MP §6.11 khoang cach [{ten}]",
                  f"{r['p_at_k'] * 100:+.2f}".replace(".", ",")))
    for ten, r in (pc.get("delta") or {}).items():
        c.append((f"MP §6.11 delta p@k [{ten}]",
                  f"{r['p_at_k'] * 100:+.2f}".replace(".", ",")))
    return c


def _checks_p8d_hat_giong(D: dict) -> list[tuple[str, str]]:
    """§6.12 — cau hinh da chot truot cong ① khong-nhan. So lay tu `dang_ky_p8d.json`."""
    cc = D["can_cu"]
    t, nk, mh = cc["hat_giong_cu_truot"], cc["nguong_khong_sai_hieu_chuan"], cc["mau_hinh_he_thong"]
    c = [("MP §6.12 hat giong cu top5", so(t["gia_tri"], 4)),
         ("MP §6.12 nguong top5", so(t["nguong"], 4)),
         ("MP §6.12 phan biet", so(t["ty_le_phan_biet"], 4)),
         ("MP §6.12 trung vi", so(nk["trung_vi"], 4)),
         ("MP §6.12 xep thu", f"{nk['hat_giong_cu_xep_thu'][0]}/{nk['hat_giong_cu_xep_thu'][1]}"),
         ("MP §6.12 n qua", f"{nk['n_qua_tren_tong'][0]}/{nk['n_qua_tren_tong'][1]}")]
    for ten in ("khoi_phat", "tho"):
        c += [(f"MP §6.12 trung vi [{ten}]", so(mh[ten]["trung_vi_top5"], 4)),
              (f"MP §6.12 qua [{ten}]", f"{mh[ten]['qua'][0]}/{mh[ten]['qua'][1]}")]
    return c


def checks_model(M: dict, E: dict | None = None, D: dict | None = None) -> list[tuple[str, str]]:
    """§P7 — canh so trong MODEL-PLAN.md voi `model_summary.json` (+ `ensemble.json` §6.11).

    ⚠️ CHI canh cau hinh CHINH (contamination 1, nhanh `day_du`, diem `tho`, ma tran `goc`)
    va vai o `rank` duoc trich dan dich danh. Ly do: luoi P7b van dang chay nen cac dong
    c2/c3 va cac nhanh khac con doi; canh chung se lam `check_doc` do vi tai lieu chua kip
    cap nhat, tuc bien mot cong dung thanh mot canh bao gia.
    """
    c: list[tuple[str, str]] = []
    if E:
        c += _checks_p8_doi_voi_mo_hinh(E)
    if D:
        c += _checks_p8d_hat_giong(D)
    m = M["moc"]
    c += [("MP k dev", vn(m["k_dev"])),
          ("MP nguong dev", pct(m["nguong_dev"], 2)),
          ("MP nen dev", pct(m["nen_dev"], 4))]

    K = {(r["mo_hinh"], r["ma_tran"], r["diem"]): r
         for r in M["bang"] if r["c"] == 1 and r["nhanh"] == "day_du"}

    for ten in ("ecod", "hbos", "copula", "iforest", "pca", "vae", "knn", "lof"):
        r = K.get((ten, "goc", "tho"))
        if not r:
            continue
        c += [(f"MP p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"MP onset [{ten}]", pct(r["p_khoi_phat"], 2)),
              (f"MP incident [{ten}]", f"{r['inc_bat']}/{r['inc_tong']}"),
              (f"MP lift_role [{ten}]", so(r["lift_role"], 2) + "×")]

    # cac o `rank` duoc trich dich danh trong bang §3.4
    for ten in ("knn", "pca", "ecod", "vae"):
        r = K.get((ten, "rank", "tho"))
        if r:
            c += [(f"MP rank p@k [{ten}]", pct(r["p_at_k"], 2)),
                  (f"MP rank onset [{ten}]", pct(r["p_khoi_phat"], 2))]
    r = K.get(("hbos", "rank", "tho"))
    if r:
        c.append(("MP hbos rank lift_role", so(r["lift_role"], 2) + "×"))

    # --- P7b: luoi contamination x nhanh, ma tran goc, diem tho (§4.4 - §4.6, §5.1)
    G = {(r["mo_hinh"], r["c"], r["nhanh"]): r
         for r in M["bang"] if r["ma_tran"] == "goc" and r["diem"] == "tho"}
    for ten in ("copula", "vae", "knn"):
        for nh in ("day_du", "phan_du", "ca_nhan"):
            r = G.get((ten, 1, nh))
            if not r:
                continue
            c += [(f"MP b1 p@k [{ten}/{nh}]", pct(r["p_at_k"], 2)),
                  (f"MP b1 onset [{ten}/{nh}]", pct(r["p_khoi_phat"], 2)),
                  (f"MP b1 lift [{ten}/{nh}]", so(r["lift_role"], 2) + "×")]
        # bang on dinh §4.6: onset qua 3 contamination tren nhanh ca_nhan
        for cc in (2, 3):
            r = G.get((ten, cc, "ca_nhan"))
            if r:
                c.append((f"MP c{cc} onset [{ten}/ca_nhan]", pct(r["p_khoi_phat"], 2)))
    # con so hap dan nhat ma tai lieu CAM chon — phai co mat de canh bao co nghia
    r = G.get(("vae", 2, "ca_nhan"))
    if r:
        c.append(("MP vae c2 ca_nhan p@k", pct(r["p_at_k"], 2)))

    # --- ablation g1 <-> g4 (§5.2): dinh chinh mot ket luan da phat bieu sai
    for nh in ("g1_ca_nhan", "g4_ca_nhan"):
        r = G.get(("copula", 1, nh))
        if r:
            c += [(f"MP abl p@k [{nh}]", pct(r["p_at_k"], 2)),
                  (f"MP abl onset [{nh}]", pct(r["p_khoi_phat"], 2)),
                  (f"MP abl lift [{nh}]", so(r["lift_role"], 2) + "×")]

    # --- §6 phep kiem phan chung
    kc = ROOT / "phase2-ueba" / "models" / "ket_qua" / "kiem_chung.json"
    if kc.exists():
        K2 = json.loads(kc.read_text(encoding="utf-8"))
        m = K2["ma_tran"]
        c += [("KC loc tu 88", pct(m["loc_tu_88"]["precision"], 2)),
              ("KC nghiem ngat", pct(m["nghiem_ngat"]["precision"], 2))]
        x = K2.get("xao_ngay") or {}
        if x:
            c += [("KC xao that", pct(x["precision_that"], 2)),
                  ("KC xao tb", pct(x["precision_xao_tb"], 2)),
                  ("KC xao ci lo", pct(x["precision_xao_ci95"][0], 2)),
                  ("KC xao ci hi", pct(x["precision_xao_ci95"][1], 2)),
                  ("KC ty le tin hieu ngay", pct(x["ty_le_tin_hieu_ngay"], 1))]
        kh = K2.get("khoang_cach") or {}
        for d2 in kh.get("theo_khoang", []):
            if d2["ty_le_canh_bao"] is not None:
                c += [(f"KC khoang [{d2['khoang']}] o", vn(d2["n_o"])),
                      (f"KC khoang [{d2['khoang']}] ty le", pct(d2["ty_le_canh_bao"], 3))]
        if kh:
            c += [("KC lanh o", vn(kh["n_o_user_lanh"])),
                  ("KC lanh ty le", pct(kh["ty_le_canh_bao_user_lanh"], 3))]
        o = K2.get("user_oof") or {}
        if o:
            c += [("KC oof p@k", pct(o["precision_at_k"], 2)),
                  ("KC oof min", pct(o["precision_hieu_chinh_min"], 2)),
                  ("KC oof max", pct(o["precision_hieu_chinh_max"], 2)),
                  ("KC oof tho", pct(o["precision_tho_tb"], 2)),
                  ("KC oof onset", pct(o["precision_khoi_phat"], 2)),
                  ("KC oof macro", pct(o["macro_recall"], 2))]
        for d2 in (K2.get("khoang_cach") or {}).get("theo_khoang", []):
            if d2["ty_le_canh_bao"] is not None:
                c.append((f"KC insider [{d2['khoang']}]",
                          f"{d2['n_insider_tao_ra']}/{d2['n_insider_trong_khoang']}"))
        cu = K2.get("cuon_nghiem_ngat") or {}
        for g in cu.get("goc", []):
            c += [(f"KC cuon [{g['moc']}] p@k", pct(g["precision"], 2)),
                  (f"KC cuon [{g['moc']}] onset", pct(g["onset"], 2)),
                  (f"KC cuon [{g['moc']}] train", vn(g["n_train"]))]
            # ⚠️ Ba truong nay BAT BUOC di kem ti le onset. Bao "0,00%" tran trui tren
            #    mau 5 la cach bien nhieu thanh "phat hien" — da xay ra that (§7 muc 26).
            if "k_onset" in g:
                lo, hi = g["onset_ci95"]
                c += [(f"KC cuon [{g['moc']}] onset n", f"{g['n_onset_bat']}/{g['k_onset']}"),
                      (f"KC cuon [{g['moc']}] onset ci lo", so(lo * 100, 1)),
                      (f"KC cuon [{g['moc']}] onset ci hi", so(hi * 100, 1)),
                      (f"KC cuon [{g['moc']}] k lat cat", str(g["k_onset_lat_cat"])),
                      (f"KC cuon [{g['moc']}] nhan gia", str(g["n_nhan_gia"]))]
        if cu.get("goc"):
            c.append(("KC cuon trung vi", pct(cu["trung_vi"], 2)))
        # phep kiem phan tach: cung tap onset muon, ba mo hinh bat duoc may?
        om = cu.get("onset_muon") or {}
        for x in om.get("theo_mo_hinh", []):
            c += [(f"KC onset muon [{x['mo_hinh_huan_luyen_den']}]",
                   f"{x['n_bat']}/{x['k_onset']}"),
                  (f"KC onset muon [{x['mo_hinh_huan_luyen_den']}] train", vn(x["n_train"]))]
        tv = K2.get("tai_van_hanh") or {}
        if tv:
            a2 = tv["alert_moi_ngay"]
            c += [("KC alert tb", so(a2["trung_binh"], 2)),
                  ("KC alert p99", str(int(a2["p99"]))),
                  ("KC alert max", str(a2["max"])),
                  ("KC ngay khong alert", str(tv["n_ngay_khong_alert"]))]
            for b in tv["duong_cong_ngan_sach"]:
                c += [(f"KC ngan sach [{b['alert_moi_ngay']}] k", vn(b["k"])),
                      (f"KC ngan sach [{b['alert_moi_ngay']}] p", pct(b["precision"], 2)),
                      (f"KC ngan sach [{b['alert_moi_ngay']}] r", pct(b["recall_ngay"], 2))]
        # tuong quan copula <-> VAE: cau hoi quyet dinh cua ensemble
        q = K2.get("tuong_quan") or {}
        if q:
            t2 = q["tp"]
            c += [("TQ spearman toan bo", so(q["spearman_toan_bo"], 4)),
                  ("TQ spearman duong", so(q["spearman_tren_ngay_duong"], 4)),
                  ("TQ chong lan", vn(q["chong_lan_topk"])),
                  ("TQ jaccard", so(q["jaccard_topk"], 3)),
                  ("TQ tp copula", str(t2["copula"])),
                  ("TQ tp vae", str(t2["vae"])),
                  ("TQ tp chi copula", str(t2["chi_copula"])),
                  ("TQ tp chi vae", str(t2["chi_vae"])),
                  ("TQ tp hop", str(t2["hop"])),
                  ("TQ hop n canh bao", vn(q["hop_n_canh_bao"])),
                  ("TQ hop precision", pct(q["hop_precision"], 2)),
                  ("TQ gop p@k", pct(q["gop"]["p_at_k"], 2)),
                  ("TQ gop onset", pct(q["gop"]["onset"], 2))]

        # VAE qua nhieu seed — bat buoc bao cao dang trung binh ± do lech, khong mot so
        v = K2.get("vae_seed_nghiem_ngat") or {}
        if v:
            c += [("KC seed p@k tb", pct(v["p_at_k_tb"], 2)),
                  ("KC seed p@k sd", so(v["p_at_k_sd"] * 100, 2)),
                  ("KC seed onset tb", pct(v["onset_tb"], 2)),
                  ("KC seed onset sd", so(v["onset_sd"] * 100, 2))]
        # bang §6.7 theo nhanh — truoc 2026-08-06 bon cap so nay tinh tay, khong cong nao canh
        for nh, r in (K2.get("vae_seed_theo_nhanh") or {}).items():
            c += [(f"KC seed [{nh}] p@k tb", pct(r["p_at_k_tb"], 2)),
                  (f"KC seed [{nh}] p@k sd", so(r["p_at_k_sd"] * 100, 2)),
                  (f"KC seed [{nh}] p@k min", pct(r["p_at_k_min"], 2)),
                  (f"KC seed [{nh}] p@k max", pct(r["p_at_k_max"], 2)),
                  (f"KC seed [{nh}] onset tb", pct(r["onset_tb"], 2)),
                  (f"KC seed [{nh}] onset sd", so(r["onset_sd"] * 100, 2)),
                  (f"KC seed [{nh}] onset min", pct(r["onset_min"], 2)),
                  (f"KC seed [{nh}] onset max", pct(r["onset_max"], 2))]
    return c


def checks_ensemble(E: dict, DB: dict | None = None,
                    TR: dict | None = None) -> list[tuple[str, str]]:
    """§P8 — canh so trong ENSEMBLE-PLAN.md voi `models/ket_qua/ensemble.json`.

    ⚠️ CHI canh khoa DA CO. P8 chay theo tung phep (`--phep chinh` / `rui_ro` / `backtest`)
    nen giua chung JSON thieu khoa la binh thuong — canh khoa chua chay se bien mot cong
    dung thanh mot canh bao gia, dung loi ma `checks_model` da ghi chu tu P7b.

    ⚠️ `TR` = `truc_rank.json` — nguon THU BA, them 2026-08-12. §7 muc 39 go tay dai
    Spearman va ti le trung top-k cua `copula/goc` vs `copula/rank`; day la CAN CU de bac
    cach doc *"truc rank la thu duy nhat mua duoc gi"*, nen no phai bi canh.

    ⚠️ `DB` = `dinh_bang.json` — nguon THU HAI, them 2026-08-12. §7 muc 34-38 gõ tay mot
    loat so LAY TU nguon do (duong `p@k`, cong AND, lift theo role). Khong noi vao day thi
    chung nam NGOAI cong — dung lop loi da khien toan bo phan buoc 6 cua `REPORT.md` lech
    that hoi 2026-08-06.
    """
    c: list[tuple[str, str]] = []
    ch = E.get("chinh") or {}
    if ch:
        c.append(("EP k ngan sach", vn(ch["k_ngan_sach"])))
        for ten in ("copula", "ensemble_F1"):
            r = ch.get(ten)
            if not r:
                continue
            c += [(f"EP p@k [{ten}]", pct(r["p_at_k"], 2)),
                  (f"EP onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
                  (f"EP incident [{ten}]", f"{r['incident'][0]}/{r['incident'][1]}"),
                  (f"EP macro [{ten}]", pct(r["macro_recall"], 2)),
                  (f"EP top5 [{ten}]", pct(r["top5_ty_le"], 2)),
                  (f"EP lift [{ten}]", so(r["lift_role"], 2) + "×")]
            for kb, v in sorted(r["recall_kich_ban"].items()):
                c.append((f"EP recall [{ten}/kb{kb}]", pct(v, 2)))
        # ⚠️ Phat bieu (b): CI cua CHENH LECH, khong phai hai CI bien
        cl = ch.get("chenh_lech_cap") or {}
        if cl:
            c += [("EP chenh lech quan sat", so(cl["quan_sat"] * 100, 2)),
                  ("EP chenh lech ci lo", so(cl["ci95"][0] * 100, 2)),
                  ("EP chenh lech ci hi", so(cl["ci95"][1] * 100, 2))]
    # ── GD3: so OOF (§6.10). Nen la copula_OOF — canh CA BA doi tuong ──
    pc = E.get("phan_chung") or {}
    m = (pc.get("oof_ensemble") or {}).get("metric") or {}
    for ten, r in m.items():
        c += [(f"EP oof p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"EP oof onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
              (f"EP oof incident [{ten}]", f"{r['incident'][0]}/{r['incident'][1]}"),
              (f"EP oof macro [{ten}]", pct(r["macro_recall"], 2)),
              (f"EP oof top5 [{ten}]", pct(r["top5_ty_le"], 2)),
              (f"EP oof lift [{ten}]", so(r["lift_role"], 2))]
    xn = pc.get("xao_ngay") or {}
    if xn:
        c += [("EP xao ngay that", pct(xn["precision_that"], 2)),
              ("EP xao ngay xao", pct(xn["precision_xao_tb"], 2)),
              ("EP xao ngay tin hieu", pct(xn["ty_le_tin_hieu_ngay"], 2))]
    # ② canh bao theo khoang cach toi ngay tan cong
    kk = pc.get("khoang_cach") or {}
    for r in kk.get("theo_khoang") or []:
        c += [(f"EP kc ty le [{r['khoang']}]", pct(r["ty_le_canh_bao"], 2)),
              (f"EP kc n canh bao [{r['khoang']}]", str(r["n_canh_bao"])),
              (f"EP kc insider [{r['khoang']}]",
               f"{r['n_insider_tao_ra']}/{r['n_insider_trong_khoang']}")]
    tk = kk.get("theo_khoang") or []
    if len(tk) >= 2:
        gan = tk[0]["ty_le_canh_bao"]
        xa = [r for r in tk if r["khoang"] == ">60"]
        if xa and xa[0]["ty_le_canh_bao"]:
            # ⚠️ Ti so "gan/xa" duoc VIET trong tai lieu nen phai duoc SINH, khong go tay.
            c.append(("EP kc ti so gan/xa", so(gan / xa[0]["ty_le_canh_bao"], 1)))
    # ⑤ tap trung canh bao
    tt = pc.get("tap_trung") or {}
    if tt:
        c += [("EP tt n user bi cham", str(tt["n_user_bi_cham"])),
              ("EP tt ty le user", pct(tt["ty_le_user_bi_cham"], 2)),
              ("EP tt max mot user", str(tt["canh_bao_nhieu_nhat_mot_user"])),
              ("EP tt top5 n", str(tt["top5_user_chiem"])),
              ("EP tt top5 ty le", pct(tt["top5_user_chiem_ty_le"], 2)),
              ("EP tt role n", str(tt["role_tap_trung_nhat_n"])),
              ("EP tt role lift", so(tt["role_tap_trung_nhat_lift"], 2))]
    # tai van hanh CHAN DOAN (khong phai tai that)
    cd = pc.get("tai_van_hanh_OOF_toan_cuc_chan_doan") or {}
    if cd:
        a_ = cd["alert_moi_ngay"]
        c += [("EP cd tb alert/ngay", so(a_["trung_binh"], 1)),
              ("EP cd p99", f"{a_['p99']:.0f}"), ("EP cd max", str(a_["max"])),
              ("EP cd ngay khong alert", str(cd["n_ngay_khong_alert"]))]
        for r in cd.get("duong_cong_ngan_sach") or []:
            c += [(f"EP cd p@k [B={r['alert_moi_ngay']}]", pct(r["precision"], 2)),
                  (f"EP cd recall ngay [B={r['alert_moi_ngay']}]", pct(r["recall_ngay"], 2))]

    kc = pc.get("khoang_cach_is_oof") or {}
    for ten, r in kc.items():
        # ⚠️ Khoang cach in-sample ↔ OOF viet co DAU trong tai lieu (`+0,98`) vi dau la
        #    thong tin: duong = in-sample lac quan hon, am = OOF cao hon.
        c.append((f"EP khoang cach is-oof [{ten}]", f"{r['p_at_k'] * 100:+.2f}".replace(".", ",")))
    dl = pc.get("delta") or {}
    for ten, r in dl.items():
        c.append((f"EP delta p@k [{ten}]", f"{r['p_at_k'] * 100:+.2f}".replace(".", ",")))

    # ── GD4: sang doi tac khong nhan (§6.12) ────────────────────────────
    td = E.get("tham_do") or {}
    if td.get("n_qua_cong_1") is not None:
        c += [("EP gd4 qua cong", str(td["n_qua_cong_1"])),
              ("EP gd4 loai cau truc", str(td["n_loai_cau_truc"]))]
        gg = td.get("greedy") or {}
        for ten in ("X1", "X2"):
            if gg.get(ten):
                r = (td["ung_vien"][gg[ten]] or {}).get("cong_1") or {}
                c += [(f"EP gd4 {ten} rho", so(r["spearman_bootstrap"], 4)),
                      (f"EP gd4 {ten} jaccard", so(r["jaccard_thoi_gian"], 4)),
                      (f"EP gd4 {ten} top5", so(r["top5_ty_le"], 4))]

    # ── GD5: thu cheo co nhan, OOF (§6.13) ──────────────────────────────
    cm = E.get("cheo_ma_tran") or {}
    for ten, r in (cm.get("bang") or {}).items():
        c += [(f"EP gd5 p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"EP gd5 onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
              (f"EP gd5 incident [{ten}]", f"{r['incident'][0]}/{r['incident'][1]}"),
              (f"EP gd5 macro [{ten}]", pct(r["macro_recall"], 2)),
              (f"EP gd5 top5 [{ten}]", pct(r["top5_ty_le"], 2)),
              (f"EP gd5 lift [{ten}]", so(r["lift_role"], 2))]
    cl = cm.get("chenh_lech_cap") or {}
    if cl:
        c += [("EP gd5 chenh lech", so(cl["quan_sat"] * 100, 3)),
              ("EP gd5 ci lo", so(cl["ci95"][0] * 100, 3)),
              ("EP gd5 ci hi", so(cl["ci95"][1] * 100, 3))]
    for ten, r in (cm.get("ablation") or {}).items():
        c += [(f"EP gd5 abl p@k [{ten}]", pct(r["p_at_k"], 2)),
              (f"EP gd5 abl onset [{ten}]", f"{r['onset_n']}/{r['onset_k']}"),
              (f"EP gd5 abl lift [{ten}]", so(r["lift_role"], 2))]
        dl = r.get("delta_so_voi_dong_tren")
        if dl:
            c.append((f"EP gd5 abl delta [{ten}]",
                      f"{dl['p_at_k'] * 100:+.2f}".replace(".", ",")))

    rr = E.get("rui_ro") or {}
    if "tran_ngay" in rr:                     # schema luot 2 tro di
        c.append(("EP tran ngay", str(rr["tran_ngay"])))
    d0 = rr.get("doi_chung_chi_tuc_thoi") or {}
    if d0:
        c += [("EP doi chung n", vn(d0["n_canh_bao"])),
              ("EP doi chung p", pct(d0["precision"], 2)),
              ("EP doi chung onset", f"{d0['onset_recall_n']}/{d0['onset_recall_k']}"),
              ("EP doi chung incident", f"{d0['incident'][0]}/{d0['incident'][1]}")]
    for dang, d in (rr.get("dang") or {}).items():
        if "onset_recall_n" not in d:         # ⚠️ schema luot 1 goi nham la `onset_n`
            continue                          #    (precision@42 vs recall) — bo qua, khong canh
        c += [(f"EP {dang} p", pct(d["precision"], 2)),
              (f"EP {dang} onset", f"{d['onset_recall_n']}/{d['onset_recall_k']}"),
              (f"EP {dang} incident", f"{d['incident'][0]}/{d['incident'][1]}")]
    bt = E.get("backtest") or {}
    for h in bt.get("horizon", []):
        for ten, x in h["co_che"].items():
            c.append((f"EP bt [{h['moc']}/{ten}] do troi", so(x["do_troi"], 2)))

    # ── §7 muc 34-38: so lay tu `dinh_bang.json` (chan doan duong `p@k`) ────────
    if DB:
        od = DB["on_dinh_dau"]
        for ten, kh in (("F1", "F1_tru_copula"), ("vae", "vae_tru_copula")):
            c += [(f"EP db doi dau [{ten}]", str(od[kh]["n_doi_dau"])),
                  (f"EP db bang chung [{ten}]",
                   f"{od[kh]['n_k_co_bang_chung']}/{od[kh]['n_k']}")]
        # hai moc `k` duoc trich dich danh trong muc 34
        for k in ("25", "581"):
            x = DB["bootstrap_cap"][k]["F1"]["chenh_p_at_k"] * 100
            c.append((f"EP db chenh F1 [k={k}]", so(abs(x), 2)))
        # ⚠️ Bo hai phep canh `chong_lan_top_k` (282 / 90): §7 muc 35 da duoc viet lai theo
        #    khung BON LAN, khong con phat bieu bang hai con so do. Chung van nam trong JSON
        #    de truy xuat. Canh cai tai lieu THAT SU noi, khong canh cai da het duoc dung.
        tt = DB.get("toan_tu") or {}
        for ten in ("mean_percentile", "min_percentile", "max_percentile"):
            m = (tt.get("muc") or {}).get(ten)
            if not m:
                continue
            c.append((f"EP db excess [{ten}]", so(m["persona_excess"]["excess_modal"], 2)))
            bl = m.get("bon_lan") or {}
            kb = bl.get("khong_ben_nao")
            if kb:
                c.append((f"EP db lan4 alert [{ten}]", str(kb["alert"])))
                if kb["precision"] is not None:
                    c.append((f"EP db lan4 prec [{ten}]", pct(kb["precision"], 1)))
        ct = (DB.get("contamination") or {}).get("toan_dev")
        if ct:
            c += [("EP db contam thuc the", pct(ct["1_thuc_the"], 2)),
                  ("EP db contam nhan ngay", pct(ct["2_nhan_ngay"], 3)),
                  ("EP db contam o insider", pct(ct["3_o_thuoc_insider"], 2))]
        # muc 38: lift theo role o k=100 — bang chung `ITAdmin`
        for t in ("copula", "vae"):
            d = DB["duong"]["100"][t]
            c += [(f"EP db lift k100 [{t}]", so(d["lift_role"], 2)),
                  (f"EP db role k100 [{t}]", d["role_tap_trung_nhat"])]

    # ── §7 muc 39: `copula/rank` ≡ `copula/goc` ────────────────────────────────
    if TR:
        rho = [r["spearman"] for r in TR["copula"].values()]
        tl = [r["top_k_trung_ty_le"] for r in TR["copula"].values()]
        # ⚠️ Canh DAI (min/max), vi tai lieu viet "0,9946-0,9991" chu khong liet ke 4 so.
        c += [("EP tr copula rho min", so(min(rho), 4)),
              ("EP tr copula rho max", so(max(rho), 4)),
              ("EP tr copula trung min", pct(min(tl), 1)),
              ("EP tr copula trung max", pct(max(tl), 1))]
    return c


# ══════════════════════════════════════════════════════════════════════════════════
# P9 + artefact A  ->  BAO-CAO-PHASE2.md, P9.md, P9-ERROR-ANALYSIS.md, BAN-GIAO.md
#
# ⚠️ ⚠️ VI SAO THEM CONG NAY. `report/BAO-CAO-PHASE2.md` la tai lieu TRINH MENTOR va no
#    KHONG nam trong cong cho toi 2026-08-14 — dung lo hong da bit cho `REPORT.md` hoi
#    06/08, khi toan bo phan buoc 6 nam ngoai cong VA DA LECH THAT.
#
# ⚠️ Cac tep `P9*.md` / `BAN-GIAO.md` duoc SINH TU JSON, nen cong nay khong bat duoc "go
#    tay" o do. Thu no bat la **tai lieu CU** — bo sinh doi ma tai lieu chua chay lai. Do
#    la mot che do hong that va da xay ra trong du an.
def checks_p9(P9, EA, NT, CV, G0):
    c, m = P9["muc"]["copula"], P9["muc"]["max_percentile"]
    b = P9["bootstrap"]["max_percentile"]
    tq, c3 = EA["tong_quan"], EA["cau_3_doi_lay_gi"]
    bl, g = EA["bon_lan"], EA["cau_1_giai_doan_kb2"]["phan_bo_ba_phan"]
    ck = [
        ("P9 co mau n_o", vn(P9["co_mau_test"]["n_o"])),
        ("P9 co mau n_user", str(P9["co_mau_test"]["n_user"])),
        ("P9 co mau n_o_duong", str(P9["co_mau_test"]["n_o_duong"])),
        ("P9 copula precision", pct(c["precision"], 2)),
        ("P9 A precision", pct(m["precision"], 2)),
        ("P9 copula macro", pct(c["macro_recall"], 2)),
        ("P9 A macro", pct(m["macro_recall"], 2)),
        ("P9 n_canh_bao", vn(c["n_canh_bao"])),
        ("P9 bootstrap chenh", so(b["quan_sat"] * 100)),
        ("P9 bootstrap ci lo", so(b["ci95"][0] * 100)),
        ("P9 bootstrap ci hi", so(b["ci95"][1] * 100)),
        # ── error analysis (development)
        ("EA n_alert", vn(tq["n_alert"])),
        ("EA tp_copula", str(tq["tp_copula"])),
        ("EA tp_max", str(tq["tp_max"])),
        ("EA tp_them", str(tq["tp_them"])),
        ("EA tp_mat", str(tq["tp_mat"])),
        ("EA fp_bi_loai", str(c3["fp_bi_loai"])),
        ("EA fp_moi_them", str(c3["fp_moi_them"])),
        ("EA giai doan dau", str(g["dau_0_33"])),
        ("EA giai doan giua", str(g["giua_33_67"])),
        ("EA giai doan cuoi", str(g["cuoi_67_100"])),
        ("EA lan vae precision", pct(bl["challenger_only"]["precision"], 2)),
        ("EA lan ca hai precision", pct(bl["ca_hai"]["precision"], 2)),
        ("EA kb2 them", str(EA["phan_ra"]["tp_them_theo_kich_ban"].get("2", 0))),
        # ── nghiem thu artefact
        ("NT n_alert bundle", vn(NT["danh_sach_alert"]["n_bundle"])),
        # ── CPU vs CUDA (con so PHAI co trong README bundle va bao cao)
        ("CV chong lan", pct(CV["chong_lan"], 2)),
        ("CV chi cuda", str(CV["chi_cuda"])),
        ("CV n_alert cuda", vn(CV["n_alert_cuda"])),
        # ── cong G0
        # ⚠️ Canh SO TRAN, khong canh dau `%` — tai lieu viet no trong mot DAI
        #    ("98,70-99,10%"), nen ep dau % vao se bao thieu mot gia tri DUNG.
        ("G0 alert chong lan", so(G0["phep"]["1_goi_lai_lan_2"]["alert_chong_lan"] * 100)),
    ]
    return ck




def checks_p9_ea(P9, EA, NT, CV, G0):
    """`P9-ERROR-ANALYSIS.md`: cac dai luong P9 + EA. KHONG co so CPU/CUDA va G0."""
    bo = ("CV ", "G0 ", "NT ")
    return [(l, v) for l, v in checks_p9(P9, EA, NT, CV, G0) if not l.startswith(bo)]


def checks_ban_giao(P9, EA, NT, CV, G0):
    """`BAN-GIAO.md`: so P9 + nghiem thu + CPU/CUDA + G0. KHONG co bang bon lan cua EA."""
    bo = ("EA lan", "EA fp_", "EA giai doan", "EA tp_", "EA n_alert")
    return [(l, v) for l, v in checks_p9(P9, EA, NT, CV, G0) if not l.startswith(bo)]


# ══════════════════════════════════════════════════════════════════════════════════
# demo_ca.json + p9.json + nghiem_thu_A.json + cpu_vs_cuda.json  ->  docs/DEMO.md
#
# ⚠️ `DEMO.md` sinh tu dong nen cong nay khong bat duoc "go tay" o do. Thu no bat la
#    **tai lieu CU** — bo sinh doi ma tai lieu chua chay lai. Voi mot tep se duoc DOC TO
#    TRUOC MENTOR thi do la che do hong dang canh nhat.
def checks_demo(D, P9, NT, CV, NN):
    nd, N = D["ngay_demo"], D["N"]
    m = P9["muc"]["max_percentile"]
    ck = [
        ("DEMO ngay", nd["ngay"]),
        ("DEMO n_o trong ngay", vn(nd["n_o"])),
        ("DEMO n_o_duong", str(nd["n_o_duong"])),
        ("DEMO chenh N va N+1", so(nd["chenh_hang_N_va_N+1"], 6)),
        ("DEMO tp copula don", f"{nd['tp_copula_don']}/{N}"),
        ("DEMO n_alert bundle", vn(NT["danh_sach_alert"]["n_bundle"])),
        ("DEMO cpu chong lan", pct(CV["chong_lan"], 2)),
        ("DEMO A precision", pct(m["precision"], 2)),
        ("DEMO A macro", pct(m["macro_recall"], 2)),
        # ⚠️ Thoi gian TRONG TAI LIEU phai la thoi gian DA DO, khong phai uoc luong.
        #    Ban dau §2 go tay "~7s" — cong nay bit lo do lai.
        ("DEMO n_lap nghiem thu", str(NN["n_lap"])),
        ("DEMO artefact theo doi", str(NN["artefact_theo_doi"])),
        ("DEMO tong giay truc tiep", so(NN["tong_giay_chay_truc_tiep"], 1)),
    ]
    for k, v in NN["thoi_gian_giay"].items():
        ck.append((f"DEMO thoi gian {k}", so(v["trung_vi"], 1)))
    # ⚠️ Moi o cua bang "ngay demo" phai xuat hien — day la bang se duoc chieu len man hinh.
    for x in nd["bang_top"][:3]:
        ck += [(f"DEMO hang {x['hang_trong_ngay']} user", x["user"]),
               (f"DEMO hang {x['hang_trong_ngay']} p_max", so(x["p_max"], 4))]
    for x in nd["o_duong_trong_ngay"]:
        ck += [(f"DEMO {x['user']} hang copula", str(x["hang_neu_copula_don"])),
               (f"DEMO {x['user']} hang A", str(x["hang_trong_ngay"]))]
    fp = D["chin_ca"]["FP"]["diem_cao_nhat"]
    ck += [("DEMO ca FP user", fp["user"]), ("DEMO ca FP ngay", fp["ngay"]),
           ("DEMO ca FP p_max", so(fp["p_max"], 4))]
    return ck



def checks_mentor(P9, EA, NT, CV, G0):
    """Ban rut gon — chi canh cac dai luong no THUC SU chua.

    ⚠️ Loc theo tien to thay vi ep giong `checks_p9`: ban rut gon khong co bang bon lan, khong
       co so CPU/CUDA, khong co so cong G0. Ep giong nhau se sinh CANH BAO GIA, ma canh bao
       gia lam nguoi ta quen bo qua cong.
    """
    bo = ("EA lan", "EA fp_", "EA giai doan", "EA n_alert", "CV ", "G0 ", "NT ")
    ck = [(l, v) for l, v in checks_p9(P9, EA, NT, CV, G0) if not l.startswith(bo)]
    # ── bang KB cua P9: mau so SUY DUOC tu `recall_kich_ban` (so huu ti) ──
    from fractions import Fraction
    for ten, m in (("copula", P9["muc"]["copula"]), ("A", P9["muc"]["max_percentile"])):
        for k, v in m["recall_kich_ban"].items():
            f = Fraction(v).limit_denominator(400)
            ck.append((f"MENTOR KB{k} {ten}", f"{f.numerator}/{f.denominator}"))
    for ten, m in (("copula", P9["muc"]["copula"]), ("vae", P9["muc"]["vae"]),
                   ("A", P9["muc"]["max_percentile"])):
        ck += [(f"MENTOR {ten} tp", str(m["tp"])), (f"MENTOR {ten} fp", str(m["fp"]))]
    return ck



# ══════════════════════════════════════════════════════════════════════════════════
# chan_doan_fpr.json  ->  docs/CHAN-DOAN-FPR.md
def checks_fpr(D):
    b1, b2 = D["1_duong_cong_ngan_sach"], D["2_hieu_chuan_theo_so_chieu"]
    b3, b4 = D["3_phan_vi_trong_user"], D["4_cau_truc_phu_thuoc"]
    ck = [("FPR n_o", vn(D["co_mau"]["n_o"])),
          ("FPR n_user", vn(D["co_mau"]["n_user"])),
          ("FPR rho k va diem", so(b2["rho_k_va_diem_tho"], 4)),
          ("FPR k alert", so(b2["k_trung_vi_cua_alert"], 0)),
          ("FPR tp trong-user", so(b3["tp_trung_vi"], 4)),
          ("FPR fp trong-user", so(b3["fp_trung_vi"], 4)),
          ("FPR rho tho", so(b4["rho_tho_lech_va_fp"], 4)),
          ("FPR rho lech-k", so(b4["rho_lech_va_so_cot_song"], 4)),
          ("FPR rho k-fp", so(b4["rho_so_cot_song_va_fp"], 4))]
    for x in b1["bang"]:
        ck += [(f"FPR N={x['N']} alert", vn(x["n_alert"])),
               (f"FPR N={x['N']} fp", vn(x["fp"])),
               (f"FPR N={x['N']} precision", pct(x["precision"], 2))]
    g = b1.get("diem_goi")
    if g:
        ck += [("FPR fp_giam", vn(g["fp_giam"])),
               ("FPR fp_giam_ty_le", pct(g["fp_giam_ty_le"], 1)),
               ("FPR precision_tang", so(g["precision_tang_diem"], 2))]
    return ck



CAP = [
    (DOCS / "CERT-R42.md", [HERE / "cert_r42_summary.json"], checks_cert),
    (DOCS / "Weaknesses.md", [HERE / "weakness_summary.json"], checks_weak),
    (ROOT / "docs" / "REPORT.md", [HERE / "cert_r42_summary.json",
                          HERE / "weakness_summary.json",
                          HERE / "step4_baseline.json",
                          P1 / "eda_summary.json",
                          P1 / "findings_summary.json",
                          P1 / "rule_landscape_summary.json",
                          HERE / "feature_design.json",
                          # ⚠️ hai nguon nay them 2026-08-06: truoc do TOAN BO phan buoc 6
                          #    cua bao cao mentor nam ngoai cong, va da lech that
                          ROOT / "phase2-ueba" / "models" / "ket_qua" / "model_summary.json",
                          ROOT / "phase2-ueba" / "models" / "ket_qua" / "kiem_chung.json",
                          ], checks_report),
    # ⚠️ `ensemble.json` la nguon THU SAU cua FEATURE-PLAN — §13.6 la phan hoi nguoc tu P8
    #    ve THIET KE DAC TRUNG, nen so cua no phai duoc canh o day chu khong chi o
    #    ENSEMBLE-PLAN. Cung ly do da nen `REPORT.md` vao cong hoi 2026-08-06.
    (DOCS / "FEATURE-PLAN.md", [HERE / "feature_design.json",
                                HERE / "step4_baseline.json",
                                HERE / "weakness_summary.json",
                                ROOT / "phase2-ueba" / "features" / "audit_r2.json",
                                ROOT / "phase2-ueba" / "features" / "store_summary.json",
                                ROOT / "phase2-ueba" / "models" / "ket_qua" / "ensemble.json",
                                ROOT / "phase2-ueba" / "models" / "ket_qua" / "dang_ky_p8d.json"],
     checks_feature),
    (DOCS / "PROBLEM-DEFINITION.md", [HERE / "problem_def.json",
                                      HERE / "weakness_summary.json"], checks_problem),
    # ⚠️ `ensemble.json` la nguon THU HAI cua MODEL-PLAN — §6.11 la ket qua P8 doi voi
    #    TANG MO HINH (no bac mot phan §6.8), nen so cua no phai bi canh o day.
    (DOCS / "MODEL-PLAN.md", [ROOT / "phase2-ueba" / "models" / "ket_qua"
                              / "model_summary.json",
                              ROOT / "phase2-ueba" / "models" / "ket_qua" / "ensemble.json",
                              ROOT / "phase2-ueba" / "models" / "ket_qua" / "dang_ky_p8d.json"],
     checks_model),
    (DOCS / "ENSEMBLE-PLAN.md", [ROOT / "phase2-ueba" / "models" / "ket_qua"
                                 / "ensemble.json",
                                 ROOT / "phase2-ueba" / "models" / "ket_qua"
                                 / "dinh_bang.json",
                                 ROOT / "phase2-ueba" / "models" / "ket_qua"
                                 / "truc_rank.json"], checks_ensemble),
    # ⚠️ THEM 2026-08-14. `BAO-CAO-PHASE2.md` la tai lieu trinh mentor va truoc do nam
    #    NGOAI cong — dung lo hong da bit cho `REPORT.md`. Ba tep con lai duoc sinh tu
    #    JSON; cong o day bat truong hop tai lieu CU (bo sinh doi, chua chay lai).
    (ROOT / "phase2-ueba" / "report" / "Report_1.md",
     [ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9_error_analysis.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "nghiem_thu_A.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "cpu_vs_cuda.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "g0_vae.json"], checks_p9),
    (DOCS / "P9-ERROR-ANALYSIS.md",
     [ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9_error_analysis.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "nghiem_thu_A.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "cpu_vs_cuda.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "g0_vae.json"], checks_p9_ea),
    (DOCS / "BAN-GIAO.md",
     [ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9_error_analysis.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "nghiem_thu_A.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "cpu_vs_cuda.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "g0_vae.json"], checks_ban_giao),
    # ⚠️ THEM 2026-08-14. Bao cao tach lam hai: `Report_1.md` (ky thuat day du) va
    #    `BAO-CAO-MENTOR.md` (ban rut gon de trinh bay). CA HAI deu phai nam trong cong —
    #    ban rut gon la ban se DOC TO TRUOC MENTOR nen no cang khong duoc lech.
    (ROOT / "phase2-ueba" / "report" / "Report_2.md",
     [ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9_error_analysis.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "nghiem_thu_A.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "cpu_vs_cuda.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "g0_vae.json"], checks_mentor),
    (DOCS / "CHAN-DOAN-FPR.md", [ROOT / "phase2-ueba" / "models" / "ket_qua" / "chan_doan_fpr.json"], checks_fpr),
    (DOCS / "DEMO.md",
     [ROOT / "phase2-ueba" / "models" / "ket_qua" / "demo_ca.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "p9.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "nghiem_thu_A.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "cpu_vs_cuda.json",
      ROOT / "phase2-ueba" / "models" / "ket_qua" / "demo_nghiem_thu.json"], checks_demo),
]


def kiem(doc: Path, jsns: list[Path], builder) -> tuple[int, int]:
    print(f"\n{'='*70}\n{doc.name}  <-  {', '.join(j.name for j in jsns)}\n{'='*70}")
    if not doc.exists():
        # ⚠️ ⚠️ TRUOC DAY tra (0, 0) = "bo qua, khong van de". Khi `BAO-CAO-PHASE2.md` doi ten
        #    thanh `Report_1.md`, cong IM LANG bo 29 phep kiem (1.372 -> 1.343) va van bao
        #    "TAT CA KHOP" o cac tai lieu con lai. Mot cong im lang te hon khong co cong.
        print(f"  !!! THIEU TAI LIEU: {doc}")
        print("     Tai lieu nam trong CAP ma khong ton tai — co the da doi ten hoac bi xoa.")
        print("     Sua duong dan trong CAP, DUNG de no im lang roi mat phep kiem.")
        return 0, 1
    thieu = [j for j in jsns if not j.exists()]
    if thieu:
        for j in thieu:
            print(f"  THIEU JSON: {j} — chay notebook/script truoc")
        return 0, len(thieu)

    Ss = [json.loads(j.read_text(encoding="utf-8")) for j in jsns]
    # ⚠️ Chuan hoa DAU TRU thuc (U+2212) ve gach ngang ASCII truoc khi doi chieu. Tai lieu
    #    tieng Viet dung `−1,31` cho dep con `so()` sinh `-1,31`; khong chuan hoa thi cong
    #    bao thieu mot gia tri DUNG — mot canh bao gia, va canh bao gia lam nguoi ta quen
    #    bo qua cong. Chi doi ky tu hien thi, khong doi gi ve nghia.
    txt = doc.read_text(encoding="utf-8").replace("−", "-")
    checks = builder(*Ss)
    missing = [(lab, s) for lab, s in checks if s not in txt]

    print(f"da kiem tra {len(checks)} gia tri sinh tu JSON")
    if missing:
        print(f"KHONG TIM THAY {len(missing)} gia tri:")
        for lab, s in missing:
            print(f"  - {lab:<45} mong doi '{s}'")
    else:
        print("=> moi gia tri deu xuat hien dung trong tai lieu")

    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", txt)
    bad_img = [m for m in imgs if not (doc.parent / m).resolve().exists()]
    bad_link = []
    for m in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", txt):
        if m.startswith(("http", "#", "mailto:")):
            continue
        if not (doc.parent / m.split("#")[0]).resolve().exists():
            bad_link.append(m)
    print(f"hinh nhung: {len(imgs)}, hong: {len(bad_img)} | link noi bo hong: {len(bad_link)}")
    for b in bad_img + bad_link:
        print(f"  - {b}")

    return len(checks), len(missing) + len(bad_img) + len(bad_link)


def main() -> int:
    tong = loi = 0
    for doc, jsns, builder in CAP:
        n, e = kiem(doc, jsns, builder)
        tong += n
        loi += e
    print(f"\n{'='*70}\nTONG: {tong} gia tri, {loi} van de")
    print("=== " + ("TAT CA KHOP ===" if loi == 0 else "CO VAN DE ==="))
    return 0 if loi == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
