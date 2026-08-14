"""Dong bang chinh sach **A** thanh mot artefact chay duoc -> `artefacts/policy_A/`.

    python models/dong_bang_A.py            # ~20 phut GPU

★ A = `max_percentile(copula_goc, vae_goc)` -> top-N/ngay, da duoc P9 xac nhan ngoai mau.

⚠️ ⚠️ GOI DUNG TEN THU NAY LA GI. Cac object model cua lan chay P9 **khong duoc luu** va
   **khong lay lai duoc** — du an chua bao gio co `torch.save` hay `joblib`. Bundle nay vi the
   KHONG phai *"model goc cua P9"*. No la:

     **ban tai dung tu cong thuc da dang ky, da chung minh cho diem BIT-EXACT voi
     `p9__test.npz`.**

   Do la khac biet giua *"chung toi giu lai mo hinh"* va *"chung toi dung lai duoc mo hinh"*.
   Thu hai moi la thu ta co, va no van du manh — nhung phai noi dung.

⚠️ ⚠️ VI SAO PHAI LUU TRANG THAI RNG (cong G0). `VAE.diem()` rut `randn_like` L=16 lan moi
   dong tu RNG toan cuc, va `manual_seed` chi goi trong `fit`. Nap `state_dict` roi cham se
   cho diem KHAC. Bundle vi the luu **trang thai RNG bat ngay truoc tung `diem`**, de
   `locked-replay` tai dung duoc dung chuoi mau cua P9.

⚠️ `TienXuLy` phai la object cua CHINH lan tai dung nay, khong duoc chep tu tep cu — neu
   khong se co nguy co model fit bang preprocessing A ma bundle chua preprocessing B.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, phan_chung, store                      # noqa: E402
from ueba.models import tao                                       # noqa: E402
from ueba.models.co_ban import thu_hang_giua                      # noqa: E402
from ueba.preprocess import TienXuLy                              # noqa: E402

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
PHIEN_BAN = "1.0.0"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=GOC, capture_output=True,
                              text=True, timeout=20).stdout.strip() or "(khong phai git repo)"
    except Exception:                                             # noqa: BLE001
        return "(khong lay duoc)"


def main() -> int:
    import torch

    t0 = time.time()
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    cs = dk9["chinh_sach_duy_nhat"]
    seeds = tuple(cs["vae"]["seed"])
    BUNDLE.mkdir(parents=True, exist_ok=True)
    (BUNDLE / "vi_du").mkdir(exist_ok=True)

    print(f"\n  DONG BANG chinh sach A -> {BUNDLE.relative_to(GOC)}")
    print(f"  dang ky p9 {dk9['hash_dang_ky'][:16]}…\n", flush=True)

    # ── 1. FIT tren DEV, dung DUNG chuoi cua `tao_bo_cham_ensemble` ──────
    fit = store.nap_khong_nhan(cs["nhanh"], "dev")
    assert hop_nhat.hash_hang(fit) == dk9["so_lieu"]["dev"]["hash_hang"], "hash_hang dev lech"
    cot = phan_chung.cot_cua_nhanh(cs["nhanh"])

    s = TienXuLy.fit(fit, cot)                     # ⚠️ object cua CHINH lan nay
    Xdf = s.ap_dung(fit)
    X = Xdf.to_numpy(np.float64)
    mc = tao("copula").fit(X)
    moc_c = mc.diem(X)
    print(f"  copula fit xong ({time.time()-t0:.0f}s)", flush=True)

    mv, moc_v, rng_cpu, rng_cuda, epoch_dung = {}, {}, {}, {}, {}
    cuda = torch.cuda.is_available()
    for i, sd in enumerate(seeds, 1):
        m = tao("vae", epochs=cs["vae"]["epochs"], seed=sd)
        m.ghi_log = False
        m.fit(X, user=fit["user"].to_numpy())
        mv[sd] = m
        moc_v[sd] = m.diem(X)                      # ⚠️ consume RNG — dung nhu `_tao`
        epoch_dung[sd] = int(getattr(m, "epoch_dung_", -1))
        print(f"     seed {i}/{len(seeds)} xong ({time.time()-t0:.0f}s)", flush=True)

    # ⚠️ ⚠️ BAT TRANG THAI RNG **NGAY SAU** toan bo chuoi fit — day chinh la trang thai ma
    #    `cham()` cua P9 nhin thay khi no bat dau cham. Khoi phuc dung trang thai nay roi
    #    cham voi CUNG thu tu dong + CUNG co lo se cho BIT-EXACT.
    rng_cpu["truoc_cham"] = torch.get_rng_state().numpy()
    if cuda:
        rng_cuda["truoc_cham"] = np.stack([x.numpy() for x in torch.cuda.get_rng_state_all()])

    # ── 2. GHI BUNDLE ────────────────────────────────────────────────────
    # ⚠️ Dung `TienXuLy.ghi` / `.doc` co san — KHONG tu tuan tu hoa. Mot ban tuan tu hoa
    #    thu hai cua cung mot object la cach chac chan de hai ban lech nhau.
    #    ⚠️ Va day la object CUA CHINH LAN TAI DUNG NAY (`s`), khong phai ban chep tu
    #    `features/tien_xu_ly.json` — neu chep thi co nguy co model fit bang preprocessing A
    #    ma bundle lai chua preprocessing B.
    s.ghi(BUNDLE / "tien_xu_ly.json")
    np.savez_compressed(BUNDLE / "copula.npz", moc_=mc.moc_, tam_=mc.tam_, prec_=mc.prec_)
    for sd in seeds:
        torch.save({"state_dict": mv[sd].net_.state_dict(),
                    "kien_truc": {"n_cot": X.shape[1], "latent": mv[sd].latent,
                                  "L": mv[sd].L, "beta": mv[sd].beta,
                                  "batch_cham": 8192},
                    "seed": sd, "epochs_toi_da": mv[sd].epochs,
                    "epoch_dung_thuc_te": epoch_dung[sd]},
                   BUNDLE / f"vae_seed{sd}.pt")
    np.savez_compressed(BUNDLE / "moc_diem.npz", copula=moc_c,
                        **{f"vae{sd}": moc_v[sd] for sd in seeds})
    np.savez_compressed(BUNDLE / "rng_state.npz", cpu_truoc_cham=rng_cpu["truoc_cham"],
                        **({"cuda_truoc_cham": rng_cuda["truoc_cham"]} if cuda else {}))

    (BUNDLE / "schema_vao.json").write_text(json.dumps({
        "cot": list(cot), "n_cot": len(cot), "dtype": "float64",
        "khoa": ["user", "day"],
        "quy_tac": {
            "cot_thieu": "TU CHOI", "cot_thua": "TU CHOI",
            "cot_nhan": "TU CHOI neu thay y_event/kich_ban/la_insider/y_window/n_malicious "
                        "— KHONG drop, vi du an da mac loi loader sach dau ra ma van doc "
                        "panel co nhan",
            "trung_khoa": "TU CHOI neu (user, day) trung",
            "nan_inf": "TU CHOI neu con NaN/Inf SAU tien xu ly",
        }}, ensure_ascii=False, indent=1), encoding="utf-8")

    (BUNDLE / "moi_truong.json").write_text(json.dumps({
        "python": platform.python_version(), "torch": torch.__version__,
        "cuda": torch.version.cuda if cuda else None,
        "gpu": torch.cuda.get_device_name(0) if cuda else None,
        "numpy": np.__version__, "pandas": pd.__version__,
        "git_commit": _git(), "source_hashes": dk9["source_hashes"],
        "he_dieu_hanh": platform.platform(),
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    (BUNDLE / "cau_hinh.json").write_text(json.dumps({
        "phien_ban_bundle": PHIEN_BAN,
        "chinh_sach": cs, "hash_dang_ky_p9": dk9["hash_dang_ky"],
        "N_locked_replay": dk9["N_test"],
        "hash_hang": {k: dk9["so_lieu"][k]["hash_hang"] for k in ("dev", "test")},
        "pha_hoa": dk9["pha_hoa"],
        "che_do_ngan_sach": {
            "locked-replay": f"N = {dk9['N_test']} (doc tu day), assert hash_hang khop. CHI "
                             "de tai dung P9. CAN CUDA.",
            "alerts-moi-ngay": "N = hang so nguoi van hanh dat. Che do van hanh trung thuc nhat.",
            "ty-le-ngay": "N_d = max(1, round(r x so o cua NGAY d)). Bat bien lo. "
                          "⚠️ PHAN MO RONG — P9 KHONG xac nhan.",
        },
        "ty_le_ngan_sach_tren_mot_o": hop_nhat._ty_le_ngan_sach(
            dk["ngan_sach_chinh_alert_moi_ngay"]),
        "rng": {"vi_sao": "VAE.diem() rut randn_like L=16/dong tu RNG toan cuc; manual_seed "
                          "chi goi trong fit. Nap state_dict roi cham se cho diem KHAC.",
                "locked_replay": "khoi phuc cpu_truoc_cham (+ cuda_truoc_cham) roi cham voi "
                                 "CUNG thu tu dong va CUNG co lo 8192",
                "van_hanh": "manual_seed theo NGAY + sap user trong ngay -> bat bien lo, "
                            "nhung la chuoi mau KHAC nen P9 KHONG xac nhan"},
        "epoch_dung_thuc_te": epoch_dung,
        "canh_bao_du_lieu": ("copula.npz chua `moc_` = toan bo ma tran dev sau tien xu ly "
                             f"({X.shape[0]:,} x {X.shape[1]}). Day la BIEU DIEN DAN XUAT tu "
                             "du lieu huan luyen, khong phai tham so nho. Xem README."),
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    # ── 3. SHA256SUMS — tep RIENG, khong tu tham chieu ───────────────────
    # ⚠️ `cau_hinh.json` KHONG the chua hash cua chinh no: thay doi hash lai doi noi dung,
    #    doi noi dung lai doi hash. Vong tu tham chieu khong bao gio on dinh.
    tep = sorted(p for p in BUNDLE.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (BUNDLE / "SHA256SUMS").write_text(
        "".join(f"{_sha(p)}  {p.relative_to(BUNDLE).as_posix()}\n" for p in tep),
        encoding="utf-8")

    tong = sum(p.stat().st_size for p in BUNDLE.rglob("*") if p.is_file())
    print(f"\n  bundle: {len(tep) + 1} tep · {tong/1e6:.1f} MB")
    for p in tep:
        print(f"     {p.relative_to(BUNDLE).as_posix():<24} {p.stat().st_size/1e6:8.2f} MB")
    print(f"\n  epoch dung thuc te theo seed: {epoch_dung}")
    print(f"  -> {BUNDLE.relative_to(GOC)}   ({time.time()-t0:.0f}s)")
    print(f"  ⚠️ CHUA nghiem thu. Buoc sau: `python models/nghiem_thu_A.py`\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
