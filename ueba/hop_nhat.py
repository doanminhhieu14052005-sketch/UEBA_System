"""hop_nhat.py — TANG GOP cua P8: nhieu thuat toan -> mot danh sach canh bao dung duoc.

Day la cho de bai mentor duoc tra loi truc tiep: *"ket hop nhieu thuat toan sao cho ti le
phat hien cao nhat dong thoi FP thap nhat"*. Buoc 6 moi tra loi ve dau; ve sau nam o day.

━━ Bon thu trong tep nay, va MOI THU deu sinh ra tu mot loi da xay ra that ━━

  gop()                  gop diem DA HIEU CHINH PHAN VI. Cong thang Mahalanobis cua copula
                         voi NLL tai tao cua VAE la cong hai thang khac nghia — §5.3 cam.

  cong_hop_le_on_dinh()  cong KHONG NHAN cho nhanh tham do. ⚠️ Ten cu la "cong nang luc" va
                         ten do SAI: mot mo hinh sinh diem bang hash co dinh cua (user,ngay)
                         se tai lap hoan hao, khong suy bien, on dinh qua seed — qua sach
                         moi tieu chi ma van la nhieu. No chi loai thu HONG VE KY THUAT.

  diem_tich_luy()        cong don bang chung theo thoi gian. ⚠️ No SE lam hong onset theo
                         CAU TAO (ngay khoi phat la ngay dau, chua co gi de cong don) — vi
                         the P8 giu HAI diem dau ra chu khong ep mot diem ganh hai muc tieu.

  hang_doi_theo_ngay()   ⚠️ NGAN SACH TOAN KY KHONG PHAI CHINH SACH VAN HANH. Do la loi cua
                         chinh ban ke hoach truoc: top-581 cho trung binh 1,42 alert/ngay
                         nhung P99 = 11, max = 19, va 162/410 ngay khong co canh bao nao
                         (§6.5). Tong dung ma SOC van qua tai. Nen ham nay ap TRAN CUNG
                         trong TUNG NGAY LICH.

━━ Bat bien xuyen suot ━━

⚠️ MOI phan vi phai tham chieu QUA KHU (`thu_hang_giua(x, moc=...)`). Kiem `x in [0,1]` la
   KHONG DU: mot diem co the nam trong [0,1] ma van duoc tinh bang phan phoi cua tuong lai.
   Ham `_assert_phan_vi` chan gia tri; con viec truyen dung `moc` thi test khoa.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import CFG
from .features._chung import truot_trong_user
from .models.co_ban import thu_hang_giua

KHOA_NHAN = ("y_event", "la_insider", "kich_ban")

# --------------------------------------------------------------------- 1. gop


def _assert_phan_vi(ten: str, p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, dtype="float64")
    assert p.ndim == 1, (ten, p.shape)
    xau = ~np.isfinite(p) | (p < 0.0) | (p > 1.0)
    assert not xau.any(), (
        f"`{ten}` co {int(xau.sum())} gia tri ngoai [0,1] hoac khong huu han.\n"
        "Dau vao cua `gop` phai la PHAN VI da hieu chinh, khong phai diem tho — cong thang "
        "khoang cach Mahalanobis voi NLL tai tao la cong hai thang khac nghia (§5.3)."
    )
    return p


def gop(phan_vi: dict[str, np.ndarray], cach: str = "F1") -> np.ndarray:
    """Gop cac tin hieu DA LA PHAN VI thanh mot diem duy nhat.

        F1  trung binh          <- CAU HINH CHINH, dang ky truoc
        F2  max                 <- giu tin hieu bo sung manh nhat (sensitivity)
        F3  trung binh cat duoi <- bo min & max roi trung binh (can >= 3 tin hieu)

    ⚠️ F1 la chinh vi mot ly do PHUONG PHAP, khong phai vi no do ra dep hon: chon giua
    F1/F2/F3 bang `p@k`/onset la DUNG NHAN, va chon tren toan bo 42 insider roi chay OOF
    tren CUNG 42 insider thi OOF mat tinh doc lap o tang meta. Dang ky truoc thi khong co
    lua chon nao theo nhan ca. F2/F3 chi bao cao nhu sensitivity va KHONG duoc thay F1.
    """
    assert phan_vi, "khong co tin hieu nao de gop"
    P = np.vstack([_assert_phan_vi(t, v) for t, v in sorted(phan_vi.items())])
    if cach == "F1":
        return P.mean(axis=0)
    if cach == "F2":
        return P.max(axis=0)
    if cach == "F3":
        assert P.shape[0] >= 3, f"F3 can >= 3 tin hieu, dang co {P.shape[0]}"
        S = np.sort(P, axis=0)
        return S[1:-1].mean(axis=0)
    raise SystemExit(f"cach gop khong hop le: {cach} (co: F1, F2, F3)")


def gop_seed(diem_theo_seed: dict[int, np.ndarray], moc: np.ndarray | None = None,
             toi_thieu: int = 5) -> np.ndarray:
    """Gop nhieu seed cua CUNG mot mo hinh ngau nhien thanh MOT tin hieu.

    ⚠️ Trung binh DIEM (sau khi tung seed doi ve phan vi), KHONG phai trung binh METRIC.
    Ban dau §6.8 tinh `metric(copula + VAE_seed_i)` roi lay trung binh 5 metric — do la
    "hieu nang trung binh cua mot ensemble 2 mo hinh", khong phai ensemble cua 5 seed.
    Trung binh diem giam nhieu khoi tao; trung binh metric thi khong. Sua lai roi thi onset
    chi mat 2,38 diem chu khong phai 7,6 — tuc phan lon "cai bay" o ban cu la HIEN VAT cua
    cach ghep sai.
    """
    assert len(diem_theo_seed) >= toi_thieu, (
        f"VAE phai vao ensemble duoi dang >= {toi_thieu} seed, dang co "
        f"{len(diem_theo_seed)}. Mot lan chay don le co +-4-5 diem phuong sai `p@k` (§6.7) "
        "nen moi so sanh mot-lan-chay giua VAE va copula deu vo nghia."
    )
    P = np.vstack([thu_hang_giua(d, moc=moc) for _, d in sorted(diem_theo_seed.items())])
    return P.mean(axis=0)


# --------------------------------------- 2. cong HOP LE & ON DINH (khong nhan)


def _assert_khong_nhan(df: pd.DataFrame) -> None:
    co = [c for c in KHOA_NHAN if c in df.columns]
    assert not co, (
        f"cong hop le/on dinh KHONG duoc nhin nhan — bang dang mang {co}. "
        "Neu can nhan de danh gia thi do la viec cua nhanh XAC NHAN, khong phai cong nay."
    )


def _jaccard_topk(a: np.ndarray, b: np.ndarray, k: int) -> float:
    ta = set(np.argsort(-a, kind="stable")[:k].tolist())
    tb = set(np.argsort(-b, kind="stable")[:k].tolist())
    return len(ta & tb) / len(ta | tb)


def cong_hop_le_on_dinh(X_fit: np.ndarray, X_probe: np.ndarray, tao_mo_hinh,
                        nua_1: np.ndarray | None = None, nua_2: np.ndarray | None = None,
                        k_probe: int | None = None, seed: int = 0,
                        nguong_bootstrap: float = 0.90, nguong_jaccard: float = 0.30,
                        nguong_phan_biet: float = 0.01) -> dict:
    """★ Cong KHONG NHAN cho nhanh tham do. Tra ve tung tieu chi + `dat`.

    ⚠️ ⚠️ TEN CU LA "CONG NANG LUC" VA TEN DO SAI. Cong nay **khong** chung minh mo hinh co
    nang luc phat hien. Mot mo hinh sinh diem bang hash co dinh cua (user, ngay) se: tai lap
    hoan hao · nhieu gia tri phan biet · Spearman probe = 1 · Jaccard = 1 · khong don top-5 ·
    on dinh qua seed — QUA SACH MOI TIEU CHI ma van la nhieu thuan tuy. No chi loai nhung
    thu HONG VE KY THUAT. Muon biet mot mo hinh co nang luc thi phai nhin nhan, va do la
    viec cua nhanh xac nhan.

    ⚠️ HAI TIEU CHI DUOI DAY DA TUNG DUOC DAC TA SAI, ghi lai vi ca hai deu la loi im lang:

      (a) *"bootstrap hai lan roi so Spearman giua hai vector diem"* — SAI: hai mau bootstrap
          chua cac dong KHAC NHAU nen hai vector khong cung doi tuong, Spearman do vo nghia.
          Dung: bootstrap FIT hai lan -> hai mo hinh -> CA HAI cham CUNG mot tap probe.

      (b) *"Jaccard top-k giua hai nua thoi gian"* — SAI NANG HON: mot (user, ngay) o nua dau
          KHONG THE xuat hien o nua sau, nen Jaccard ~ 0 voi MOI mo hinh va cong se loai
          sach. Dung: fit tren hai nua -> ca hai cham CUNG tap probe -> Jaccard tren probe.

    `k_probe` mac dinh = ngan sach 5 alert/ngay quy ve co tap probe (khong dung nhan).
    """
    rng = np.random.default_rng(seed)
    n = len(X_probe)
    k = int(k_probe or max(1, round(_ty_le_ngan_sach(5) * n)))
    ra: dict = {"n_probe": n, "k_probe": k}

    # --- tai lap: hai lan fit sach tren cung du lieu phai cho cung diem
    d1 = tao_mo_hinh().fit(X_fit).diem(X_probe)
    d2 = tao_mo_hinh().fit(X_fit).diem(X_probe)
    ra["tai_lap"] = bool(np.array_equal(d1, d2))

    # --- khong suy bien
    n_pb = int(np.unique(np.round(d1, 12)).size)
    ra["n_gia_tri_phan_biet"] = n_pb
    ra["ty_le_phan_biet"] = n_pb / n
    ra["khong_suy_bien"] = bool(n_pb / n >= nguong_phan_biet)

    # --- on dinh bootstrap: HAI MO HINH, MOT TAP PROBE
    b1 = rng.choice(len(X_fit), len(X_fit), replace=True)
    b2 = rng.choice(len(X_fit), len(X_fit), replace=True)
    s1 = tao_mo_hinh().fit(X_fit[b1]).diem(X_probe)
    s2 = tao_mo_hinh().fit(X_fit[b2]).diem(X_probe)
    ra["spearman_bootstrap"] = float(pd.Series(s1).corr(pd.Series(s2), method="spearman"))
    ra["on_dinh_bootstrap"] = bool(ra["spearman_bootstrap"] >= nguong_bootstrap)

    # --- on dinh thoi gian: fit hai NUA, van cham CUNG tap probe
    if nua_1 is not None and nua_2 is not None:
        t1 = tao_mo_hinh().fit(nua_1).diem(X_probe)
        t2 = tao_mo_hinh().fit(nua_2).diem(X_probe)
        ra["jaccard_thoi_gian"] = _jaccard_topk(t1, t2, k)
        ra["on_dinh_thoi_gian"] = bool(ra["jaccard_thoi_gian"] >= nguong_jaccard)
    else:
        ra["jaccard_thoi_gian"] = None
        ra["on_dinh_thoi_gian"] = None

    ra["dat_phan_do_diem"] = bool(
        ra["tai_lap"] and ra["khong_suy_bien"] and ra["on_dinh_bootstrap"]
        and (ra["on_dinh_thoi_gian"] is not False)
    )
    return ra


def tap_trung_khong_nhan(df: pd.DataFrame, diem: np.ndarray, k: int,
                         nguong_top5: float = 0.25) -> dict:
    """Phan con lai cua cong: canh bao co don vao vai NGUOI khong. KHONG dung nhan.

    ⚠️ Day la tieu chi label-free DUY NHAT trong cong noi duoc mot dieu ve chat luong van
    hanh. `lift_role` va `incident_recall` thi KHONG — chung dung nhan, nen khong bao gio
    duoc dua vao cong nay lam bang chung.
    """
    _assert_khong_nhan(df)
    top = np.argsort(-np.asarray(diem, dtype="float64"), kind="stable")[:k]
    u = df["user"].to_numpy()[top]
    dem = pd.Series(u).value_counts()
    top5 = int(dem.head(5).sum())
    return {"k": int(k), "n_user_bi_cham": int(dem.size),
            "top5_user_chiem": top5, "top5_user_chiem_ty_le": top5 / k,
            "dat": bool(top5 / k <= nguong_top5)}


# --------------------------------------------------- 3. ngan sach & hai diem


def _ty_le_ngan_sach(B: int) -> float:
    """Ti le canh bao tren MOT O, suy tu `CFG` — dung cho pham vi bat ky (horizon...).

    ⚠️ `CFG.k_ngan_sach` DA chuan hoa theo user-day: ti le tren mot o la hang so qua ca ba
    tap (0,8515% / 0,8517% / 0,8513% o muc 5 alert/ngay). Nhung no chi biet dev/test/toan_bo,
    khong biet tung horizon — nen suy ti le roi nhan lai voi so o cua horizon.
    """
    return CFG.k_ngan_sach(B, "toan_bo") / CFG.n_o("toan_bo")


def k_cho_pham_vi(B: int, n_o: int) -> int:
    """Ngan sach XEP HANG OFFLINE cho mot pham vi bat ky. KHONG phai chinh sach van hanh."""
    return max(1, int(round(_ty_le_ngan_sach(B) * int(n_o))))


def diem_tich_luy(df: pd.DataFrame, phan_vi: np.ndarray, q: float,
                  W: int = 7, gamma: float = 0.8, dang: str = "R3") -> np.ndarray:
    """★ Cong don bang chung theo thoi gian — ve *"FP thap nhat"* cua de bai.

        R3 (CHINH)  sum_{i=0..W-1} gamma^i * max(0, p[t-i] - q)   cong don NHIEU ngay yeu
        R1          EWMA(p) span=W                                lam muot
        R2          #{i : p[t-i] >= q}                            "tuan nay bat thuong may ngay"
        R4          R_t = max(E_t, gamma * R_{t-1})               nho MOT ngay manh nhat

    ⚠️ R3 la chinh vi de bai la *"cong don nhieu tin hieu YEU"*: ban tong cong don NHIEU ngay
    yeu, ban max (R4) chi nho MOT ngay manh nhat. R4 giu lam sensitivity.

    ⚠️ CO TINH HOM NAY (`i = 0`). Day la mot diem TRANG THAI, khong phai baseline de so sanh,
    nen khong vi pham rang buoc chi-dung-qua-khu — cung ly do voi
    `g5.so_ngay_lien_tiep_tang`. Lich su lay tu ngay PRE-ROLL neu co, xem `voi_pre_roll`.

    ⚠️ KHONG dien gia tri cho ngay thieu lich su. Cach dung dung la truyen vao mot bang DA CO
    pre-roll (§P8d): rieng vung `tenure in [76, 90)` cua dev da co 8.196 o voi 0,00% NaN va
    0 ngay duong CO NHAN, nen khong can dien gi. Dien hang so hay dien trung vi deu tai dung
    lai mot lat cat `tenure` — lop loi §13.4.10 da mac HAI lan (`slope_truot_30`,
    `diem_khoi_phat`).
    """
    p = _assert_phan_vi("phan_vi", phan_vi)
    assert len(p) == len(df), (len(p), len(df))
    t = pd.DataFrame({"user": df["user"].to_numpy(), "day": df["day"].to_numpy(),
                      "p": p, "_vt": np.arange(len(df))})
    t = t.sort_values(["user", "day"], kind="mergesort")
    u = t["user"].to_numpy()
    v = t["p"].to_numpy()
    e = np.maximum(0.0, v - float(q))

    if dang == "R1":
        s = pd.Series(v, index=pd.Index(u, name="user"))
        out = s.groupby(level=0).transform(lambda x: x.ewm(span=W, min_periods=1).mean()).to_numpy()
    elif dang == "R2":
        s = pd.Series((v >= q).astype("float64"), index=pd.Index(u, name="user"))
        out = s.groupby(level=0).transform(
            lambda x: x.rolling(W, min_periods=1).sum()).to_numpy()
    elif dang == "R3":
        out = np.zeros(len(v))
        s = pd.Series(e, index=pd.Index(u, name="user"))
        for i in range(W):
            dich = s.groupby(level=0).shift(i).fillna(0.0).to_numpy()
            out += (gamma ** i) * dich
    elif dang == "R4":
        out = np.empty(len(v))
        truoc = 0.0
        u_cu = None
        for j in range(len(v)):
            if u[j] != u_cu:
                truoc, u_cu = 0.0, u[j]
            truoc = max(e[j], gamma * truoc)
            out[j] = truoc
    else:
        raise SystemExit(f"dang risk score khong hop le: {dang} (co: R1, R2, R3, R4)")

    ra = np.empty(len(df), dtype="float64")
    ra[t["_vt"].to_numpy()] = out
    return ra


def cat_pre_roll(df: pd.DataFrame, diem: np.ndarray, mask_danh_gia: np.ndarray
                 ) -> tuple[pd.DataFrame, np.ndarray]:
    """Bo phan pre-roll khoi tap DANH GIA, sau khi da dung no lam lich su.

    ⚠️ `assert` o day khong phai trang tri: pre-roll lot vao danh gia se lam moi mau so sai
    (risk set la 144.416 o cua dev, khong phai 152.612).
    """
    m = np.asarray(mask_danh_gia, dtype=bool)
    assert m.sum() < len(df), "mask danh gia trung khop toan bo — pre-roll dau?"
    return df.loc[m].reset_index(drop=True), np.asarray(diem, dtype="float64")[m]


# ------------------------------ 2b. UNG VIEN co XUAT XU + chon thanh phan


COT_CAM_THAM_DO = ("y_event", "la_insider", "kich_ban")


@dataclass(frozen=True)
class UngVien:
    """Mot ung vien cua vong tham do — mang XUAT XU, khong chi mot vector diem.

    ⚠️ ⚠️ VI SAO KHONG DUNG `dict[str, np.ndarray]` NHU BAN DAU. Khi du lieu da thanh
    `ndarray` thi TEN COT DA MAT: ham khong con cach nao biet diem phia truoc co sinh tu
    `y_event` / `la_insider` / `kich_ban` / cot metadata bi cam hay khong. Cau
    *"chon doi tac khong nhin nhan"* khi do moi la mot QUY UOC, chua phai guardrail duoc
    code cuong che. `cot_dac_trung` lam no assert duoc.

    ⚠️ Va `tao_duong_ong` phai fit CA CHUOI (`TienXuLy` -> `MaTranThuHang` neu rank ->
    detector), khong chi detector. `MaTranThuHang` la mot dataclass co `fit` — no HOC phan
    phoi tham chieu tu du lieu. Dung rank mot lan tren toan dev roi moi cat bootstrap /
    nua thoi gian nghia la mo hinh da gian tiep dung phan phoi cua ca TUONG LAI.
    """

    mo_hinh: str
    ma_tran: str                  # goc | rank
    nhanh: str                    # ca_nhan | day_du
    bien_doi_diem: str            # tho | khoi_phat
    contamination: int
    cot_dac_trung: tuple[str, ...]
    tao_duong_ong: object         # Callable[[pd.DataFrame], Callable[[pd.DataFrame], ndarray]]
    hash_hang_fit: str = ""
    hash_hang_probe: str = ""

    @property
    def ma(self) -> str:
        return (f"{self.mo_hinh}/{self.ma_tran}/{self.nhanh}/"
                f"{self.bien_doi_diem}/c{self.contamination}")

    def __post_init__(self):
        xau = set(self.cot_dac_trung) & set(COT_CAM_THAM_DO)
        assert not xau, (
            f"ung vien {self.ma} mang cot NHAN: {sorted(xau)}. Vong tham do khong duoc "
            "nhin nhan — day la guardrail, khong phai quy uoc."
        )
        # ⚠️ ⚠️ ALLOWLIST manh hon BLACKLIST. Liet ke "moi cot bi cam" la mot danh sach de
        #    TROI: du an con `tenure` · `dang_khoi_dong` · cac cot metadata cua §13.4.3, va
        #    sang r5.2 se co them cot khac. Nguyen tac dung la: **chi cho phep dung dac
        #    trung DA DUOC MANIFEST PHE DUYET** — dung lai chinh allowlist R1 cua tang dac
        #    trung thay vi dung mot danh sach cam rieng cho P8 (de troi khoi nhau).
        from .manifest import manifest

        cho_phep = set(manifest()["ten"])
        ngoai = [c for c in self.cot_dac_trung if c not in cho_phep]
        assert not ngoai, (
            f"ung vien {self.ma} dung {len(ngoai)} cot KHONG co trong "
            f"`feature_manifest.csv`: {ngoai[:5]}\n"
            "R1 la allowlist — them dong vao manifest truoc, khong noi assert nay."
        )


def hash_hang(df: pd.DataFrame) -> str:
    import hashlib

    s = ",".join(f"{u}|{pd.Timestamp(d).date()}"
                 for u, d in zip(df["user"], df["day"]))
    return hashlib.md5(s.encode()).hexdigest()[:12]


def assert_probe_roi_fit(df_fit: pd.DataFrame, df_probe: pd.DataFrame) -> None:
    """PROBE phai KHONG giao FIT — assert TRUC TIEP tren (user, day).

    ⚠️ `hash_fit != hash_probe` **KHONG** chung minh hai tap roi nhau: hai tap trung 99%
    dong van cho hai hash khac nhau. Va neu probe nam trong FIT thi do on dinh bootstrap
    PHONG len — mo hinh dang cham lai chinh nhung diem no da thay.
    """
    a = set(zip(df_fit["user"], df_fit["day"]))
    b = set(zip(df_probe["user"], df_probe["day"]))
    giao = a & b
    assert not giao, (
        f"PROBE giao FIT o {len(giao):,} o (user, ngay) — do on dinh bootstrap se phong "
        "len gia tao. Probe phai nam SAU ca hai vung fit theo thoi gian."
    )


def _jaccard_nhieu_ngan_sach(a: np.ndarray, b: np.ndarray, n_o: int,
                             muc=(2, 5, 10)) -> dict[int, float]:
    """Jaccard top-k o cac muc NGAN SACH — label-free vi `k` la ngan sach, khong phai nhan."""
    return {int(B): _jaccard_topk(a, b, k_cho_pham_vi(B, n_o)) for B in muc}


def hash_lat_du_lieu(df: pd.DataFrame, cot: list[str]) -> str:
    """Bam MOT LAT DU LIEU — khoa `(user, day)` **VA** noi dung `cot`.

    ⚠️ ⚠️ KHAC `hash_hang`, VA KHAC CO Y. `hash_hang` bam **tap hang** (`user|day`) va do
    dung voi vai tro cua no: ghi xuat xu *"lat nay gom nhung hang nao"*. Nhung dung chinh
    no lam **khoa cache** thi sai ve ban chat: hai bang cung `(user, day)` ma khac gia tri
    dac trung se **trung khoa**, va cache tra ve mot `base` da khop tren DU LIEU KHAC.

    Do la loi im lang — khong exception, khong NaN, chi la mot mo hinh sai duoc dung nhu
    mot mo hinh dung. Loai loi nguy hiem nhat cua de tai nay: **khong lam ma gay**.

    ⚠️ Bam ca `cot` (ten + thu tu) chu khong chi gia tri: doi thu tu cot la doi ma tran dua
    vao `TienXuLy`, nen no phai la mot lat khac.
    """
    import hashlib

    h = pd.util.hash_pandas_object(df[["user", "day"] + list(cot)], index=False)
    m = hashlib.md5(h.to_numpy().tobytes())
    m.update("|".join(cot).encode())
    return m.hexdigest()[:16]


class NhomDuongOng:
    """★ MOT lan fit cho ca `tho` LAN `khoi_phat` — dung nhu dang ky da cam ket.

    ⚠️ ⚠️ MOT BAN SUA TAO RA MOT MAU THUAN MOI. Khi bit lo "`bien_doi_diem` khong duoc
    doc" (§7 muc 12), moi bien the tro thanh mot closure RIENG, moi closure tu fit lay —
    nen `tho` va `khoi_phat` fit HAI lan tren cung mot lat du lieu. Nhung `dang_ky_p8b`
    ghi ro *"`tho` va `khoi_phat` dung chung mot lan fit"*, va `n_cau_hinh_fit = 44` duoc
    tinh TU cam ket do. Code khi ay lang le lam 88, tuc gap doi.

    ⚠️ Va cai `assert n_fit_that == uv["n_cau_hinh_fit"]` le ra phai bat duoc thi **dem
    nham**: no dem so UNG VIEN co `bien_doi_diem == "tho"` (= 44, dung theo dang ky) chu
    khong dem so LAN FIT THAT (= 88). No xanh trong khi thuc te da lech gap doi.

    ── BON bo dem, khong phai hai ────────────────────────────────────────────────────
    ⚠️ Ban dau lop nay chi co `n_fit_moi`/`n_dung_lai`, va chung dem **lat du lieu**, khong
    dem **loi goi `.fit()`**. Voi `iforest` 5 seed thi mot cache miss goi `.fit()` **nam**
    lan nhung bo dem chi len 1 — tuc no van khong do dung dai luong no tuyen bo do, dung
    cung mot benh voi cai `assert` no sinh ra de thay the. Bon bo dem tach hai tang:

        n_base_fit_moi / n_base_dung_lai            <- tang LAT DU LIEU (cache miss/hit)
        n_detector_fit_moi / n_detector_fit_tiet_kiem  <- tang MO HINH (so loi goi `.fit()`)

    ⚠️ Va phai kiem **theo tung nhom**, khong kiem tong toan cuc: tong `n_dung_lai >=
    n_fit_moi` co the dung nho mot nhom tai su dung nhieu bu cho mot nhom khong tai su dung
    gi. `kiem_chia_se()` kiem tren chinh nhom nay.
    """

    def __init__(self, mo_hinh: str, ma_tran: str, cot_store: list[str], n_seed: int = 1):
        self.mo_hinh, self.ma_tran = mo_hinh, ma_tran
        self.cot_store, self.n_seed = list(cot_store), n_seed
        self._cache: dict[str, tuple] = {}
        self.n_goi_fit = 0            # so lan `_base` duoc GOI (miss + hit)
        self.n_base_fit_moi = 0
        self.n_base_dung_lai = 0
        self.n_detector_fit_moi = 0
        self.n_detector_fit_tiet_kiem = 0
        self.bien_the_da_chay: set[str] = set()

    def _base(self, df_fit: pd.DataFrame):
        """`(s, R, ms, Xf)` — phan KHONG phu thuoc `bien_doi_diem`."""
        from .models import tao
        from .models.co_ban import MaTranThuHang
        from .preprocess import TienXuLy

        # ⚠️ KHOA CACHE phai bam CA NOI DUNG dac trung, khong chi `(user, day)` — xem
        #    docstring `hash_lat_du_lieu`. Dung `hash_hang` o day la mot loi im lang.
        khoa = hash_lat_du_lieu(df_fit, self.cot_store)
        self.n_goi_fit += 1
        if khoa in self._cache:
            self.n_base_dung_lai += 1
            self.n_detector_fit_tiet_kiem += self.n_seed
            return self._cache[khoa]
        s = TienXuLy.fit(df_fit, self.cot_store)
        Z = s.ap_dung(df_fit)
        R = MaTranThuHang.fit(Z) if self.ma_tran == "rank" else None
        if R is not None:
            Z = R.ap_dung(Z)
        Xf = Z.to_numpy(np.float64)
        ms = [tao(self.mo_hinh, seed=sd).fit(Xf) if self.n_seed > 1
              else tao(self.mo_hinh).fit(Xf)
              for sd in range(1, self.n_seed + 1)]
        self.n_base_fit_moi += 1
        self.n_detector_fit_moi += self.n_seed      # `.fit()` goi DUNG `n_seed` lan
        self._cache[khoa] = (s, R, ms, Xf, khoa)
        return self._cache[khoa]

    def duong_ong(self, bien_doi_diem: str):
        """Tra `fit(df_fit) -> cham(df_history, df_probe)` cho MOT bien the."""
        from .models.khoi_phat import diem_khoi_phat, nen_dan_so_tu_dev

        self.bien_the_da_chay  # noqa: B018  (ghi nhan o `fit`, khong o day)

        def fit(df_fit: pd.DataFrame):
            s, R, ms, Xf, _ = self._base(df_fit)
            self.bien_the_da_chay.add(bien_doi_diem)
            # ⚠️ `nen_dan_so` DONG BANG tu FIT — chi rieng no. Trung vi truot cua
            #    `diem_khoi_phat` nhan qua theo cau tao (`shift(1)`) nen khong can dong bang.
            nen = ([nen_dan_so_tu_dev(df_fit, m.diem(Xf)) for m in ms]
                   if bien_doi_diem == "khoi_phat" else None)

            def _raw(df):
                W = s.ap_dung(df)
                if R is not None:
                    W = R.ap_dung(W)
                Xa = W.to_numpy(np.float64)
                return [m.diem(Xa) for m in ms]

            def cham(df_history: pd.DataFrame, df_probe: pd.DataFrame) -> np.ndarray:
                gop_df = pd.concat([df_history, df_probe], ignore_index=True)
                n_h = len(df_history)
                raw = _raw(gop_df)
                if bien_doi_diem == "khoi_phat":
                    raw = [diem_khoi_phat(gop_df, x, nen_dan_so=n0)
                           for x, n0 in zip(raw, nen)]
                pv = [thu_hang_giua(x[n_h:], moc=x[:n_h]) for x in raw]
                return np.mean(pv, axis=0) if len(pv) > 1 else pv[0]

            return cham

        return fit

    # ------------------------------------------------------------------ kiem tra
    def bo_dem(self) -> dict:
        return {"mo_hinh": self.mo_hinh, "ma_tran": self.ma_tran, "n_seed": self.n_seed,
                "n_lat_du_lieu": len(self._cache), "n_goi_fit": self.n_goi_fit,
                "n_base_fit_moi": self.n_base_fit_moi,
                "n_base_dung_lai": self.n_base_dung_lai,
                "n_detector_fit_moi": self.n_detector_fit_moi,
                "n_detector_fit_tiet_kiem": self.n_detector_fit_tiet_kiem,
                "bien_the_da_chay": sorted(self.bien_the_da_chay)}

    def kiem_chia_se(self, n_bien_the: int = 2) -> dict:
        """Doi chieu bo dem voi thuc te. **KHONG raise** — tra ve ket qua de ghi vao artefact.

        ⚠️ ⚠️ BAN TRUOC CUA HAM NAY DA HUY MOT LUOT CHAY 35 PHUT. No `assert`
        `n_base_dung_lai == n_base_fit_moi * (n_bien_the - 1)`, tuc gia dinh **moi bien the
        chay cung so lat fit**. Gia dinh do SAI: cong ① thoat som — mot bien the truot 4A
        chi fit 1 lat, bien the kia di het 4B/4C nen fit 5 lat. Ti le khong con 1:1, `assert`
        no, va `_ghi()` nam SAU no nen artefact khong duoc viet.

        ★ Bai hoc, quan trong hon ban sua: **mot phep kiem khong duoc pha huy ket qua ma no
        dang kiem.** Ghi truoc, kiem sau; va kiem thi BAO CAO chu dung nem — tru khi cai no
        phat hien lam ket qua tro nen vo nghia (khong phai truong hop nay: bo dem lech chi
        anh huong con so CHI PHI, khong anh huong diem so).

        ⚠️ Loi bat bien THAT — "khong lat nao bi fit hai lan" — duoc khoa boi
        `test_nhom_duong_ong_dung_chung_mot_lan_fit`, noi so lat va so bien the deu do duoc.
        O runtime ta chi doi chieu dang thuc so hoc va BAO CAO ti le dung lai.
        """
        r = self.bo_dem()
        r["n_bien_the_da_chay"] = len(self.bien_the_da_chay)
        r["dang_thuc_so_hoc"] = (
            self.n_goi_fit == self.n_base_fit_moi + self.n_base_dung_lai
            and self.n_base_fit_moi == len(self._cache))
        r["ty_le_dung_lai"] = (self.n_base_dung_lai / self.n_goi_fit
                               if self.n_goi_fit else None)
        # ⚠️ Neu >= 2 bien the cung di HET giao thuc ma khong lat nao dung lai thi chia se
        #    da hong that. Con neu mot bien the thoat som thi ti le thap la BINH THUONG.
        r["nghi_ngo_khong_chia_se"] = bool(
            len(self.bien_the_da_chay) >= n_bien_the and self.n_base_dung_lai == 0
            and self.n_goi_fit > 1)
        return r

    def xoa_cache(self) -> None:
        """Goi SAU khi chay xong mot nhom — cache giu ca `Xf` nen khong duoc de tich."""
        self._cache.clear()


def tao_duong_ong_ung_vien(mo_hinh: str, ma_tran: str, bien_doi_diem: str,
                           cot_store: list[str], n_seed: int = 1):
    """★ Duong ong DAY DU cua mot ung vien: `fit(df_fit) -> cham(df_history, df_probe)`.

    ⚠️ ⚠️ HAI LOI CHI MANG MA HAM NAY SINH RA DE SUA:

    **(1) Ban truoc KHONG HE DOC `bien_doi_diem`.** `PCA/rank/day_du/tho` va
    `PCA/rank/day_du/khoi_phat` dung CHUNG mot closure va sinh CUNG mot diem — tuc 56 ung
    vien logic that ra chi co **28** diem phan biet, va truc `khoi_phat` (chinh thu dung de
    bien minh cho huong nghien cuu nay) **khong duoc kiem gi ca**.

    **(2) Thu tu bi dao.** Dang ky khoa `raw -> diem_khoi_phat -> phan vi theo tham chieu`,
    ban truoc lam `raw -> phan vi theo FIT` roi thoi.

    ⚠️ Ban nay uy quyen cho `NhomDuongOng` de mot nhom `(mo_hinh, ma_tran, nhanh)` chi fit
    MOT lan cho ca hai bien the. Goi truc tiep ham nay (mot ung vien roi le) van dung, chi
    la khong chia se duoc gi — dung `NhomDuongOng` khi chay ca hai bien the.

    ⚠️ VI SAO `cham` nhan HAI bang. `diem_khoi_phat` can trung vi diem cua **30 ngay truoc**.
    Neu lich su do lay tu FIT-muon thi model fit tren FIT-muon dung chinh diem IN-SAMPLE lam
    baseline, con model fit tren FIT-som lai dung no nhu out-of-sample — hai model KHONG con
    duoc do trong dieu kien tuong duong. HISTORY nam NGOAI ca hai vung fit; ca hai cung cham
    no; phan vi tham chieu cung lay tu no.
    """
    return NhomDuongOng(mo_hinh, ma_tran, cot_store, n_seed).duong_ong(bien_doi_diem)


def cong_hop_le_ung_vien(u: UngVien, df_som: pd.DataFrame, df_muon: pd.DataFrame,
                         df_history: pd.DataFrame, df_probe: pd.DataFrame, seed: int = 0,
                         nguong_bootstrap: float = 0.90, nguong_jaccard: float = 0.30,
                         nguong_phan_biet: float = 0.01, nguong_top5: float = 0.25) -> dict:
    """★ Cong ① chay tren `UngVien` — refit **CA CHUOI**, khong chi detector.

    ⚠️ ⚠️ VI SAO CAN BAN NAY CANH `cong_hop_le_on_dinh`. Ban kia nhan `X_fit`/`X_probe` DA
    BIEN DOI SAN roi chi refit detector. Nhung `MaTranThuHang` la mot dataclass co `fit` —
    **no HOC phan phoi tham chieu tu du lieu**. Dung rank mot lan tren toan dev roi moi cat
    bootstrap / nua thoi gian nghia la mo hinh da **gian tiep dung phan phoi cua ca TUONG
    LAI**. Ban nay goi `u.tao_duong_ong(df_fit)` nen ca `TienXuLy` lan `MaTranThuHang` lan
    detector deu duoc fit LAI trong tung lat.

    Bon tang, chay theo thu tu RE -> DAT de loai som (dang ky GD4):
      4A  tai lap · khong NaN · khong suy bien · khong don canh bao
      4B  on dinh bootstrap  — hai mo hinh, CUNG tap probe
      4C  on dinh thoi gian  — fit hai nua, CUNG tap probe
    """
    fit = pd.concat([df_som, df_muon], ignore_index=True)
    assert_probe_roi_fit(fit, df_probe)
    assert_probe_roi_fit(fit, df_history)      # HISTORY cung phai NGOAI ca hai vung fit
    ra: dict = {"ma": u.ma, "n_probe": len(df_probe), "n_history": len(df_history)}

    # ── 4A: re — tai lap, khong suy bien, khong don canh bao ──────────────
    # ⚠️ Mot so thuat toan KHONG THE tham gia giao thuc nay vi cau tao, khong vi diem:
    #    LOF transductive chi cham duoc CHINH tap da fit, ma cong ① fit tren FIT roi cham
    #    PROBE — hai tap ROI NHAU theo thiet ke. Truoc day no nem `AssertionError` va lam
    #    SAP ca luot chay o ung vien thu ba; ca 53 ung vien sau do khong duoc do.
    #    Ghi thanh mot dong TRUOT CO LY DO thi vua khong mat luot chay, vua khong am tham
    #    bo bot ung vien khoi bang.
    try:
        d1 = u.tao_duong_ong(fit)(df_history, df_probe)
        d2 = u.tao_duong_ong(fit)(df_history, df_probe)
    except AssertionError as e:
        ra.update({"qua_4A": False, "dat": False, "loai_cau_truc": True,
                   "ly_do_loai": f"{type(e).__name__}: {str(e)[:200]}",
                   "tai_lap": None, "co_nan": None, "khong_suy_bien": None,
                   "khong_don_canh_bao": None, "top5_ty_le": None,
                   "ty_le_phan_biet": None})
        return ra
    ra["tai_lap"] = bool(np.array_equal(d1, d2))
    ra["co_nan"] = bool(~np.isfinite(d1).all())
    n_pb = int(np.unique(np.round(d1, 12)).size)
    ra["ty_le_phan_biet"] = n_pb / len(d1)
    ra["khong_suy_bien"] = bool(n_pb / len(d1) >= nguong_phan_biet)
    tt = tap_trung_khong_nhan(df_probe, d1, k_cho_pham_vi(5, len(df_probe)), nguong_top5)
    ra["top5_ty_le"] = tt["top5_user_chiem_ty_le"]
    ra["khong_don_canh_bao"] = tt["dat"]
    ra["qua_4A"] = bool(ra["tai_lap"] and not ra["co_nan"] and ra["khong_suy_bien"]
                        and ra["khong_don_canh_bao"])
    ra["diem_probe"] = d1
    if not ra["qua_4A"]:
        ra["dat"] = False
        return ra

    # ── 4B: on dinh bootstrap — HAI mo hinh, MOT tap probe ────────────────
    rng = np.random.default_rng(seed)
    b1 = fit.iloc[rng.choice(len(fit), len(fit), replace=True)]
    b2 = fit.iloc[rng.choice(len(fit), len(fit), replace=True)]
    s1 = u.tao_duong_ong(b1)(df_history, df_probe)
    s2 = u.tao_duong_ong(b2)(df_history, df_probe)
    ra["spearman_bootstrap"] = float(pd.Series(s1).corr(pd.Series(s2), method="spearman"))
    ra["qua_4B"] = bool(ra["spearman_bootstrap"] >= nguong_bootstrap)
    if not ra["qua_4B"]:
        ra["dat"] = False
        return ra

    # ── 4C: on dinh thoi gian — fit HAI NUA, van CUNG tap probe ───────────
    t1 = u.tao_duong_ong(df_som)(df_history, df_probe)
    t2 = u.tao_duong_ong(df_muon)(df_history, df_probe)
    k = k_cho_pham_vi(5, len(df_probe))
    ra["jaccard_thoi_gian"] = _jaccard_topk(t1, t2, k)
    ra["qua_4C"] = bool(ra["jaccard_thoi_gian"] >= nguong_jaccard)
    ra["dat"] = bool(ra["qua_4C"])
    return ra


# ho thuat toan — dung de cuong che "X2 phai khac ho X1" (dang ky p8b)
HO_THUAT_TOAN = {"ecod": "cdf", "hbos": "cdf", "copula": "cdf",
                 "iforest": "cay", "pca": "tai_tao", "vae": "tai_tao",
                 "knn": "khoang_cach", "lof": "khoang_cach"}


def chon_thanh_phan(diem: dict[str, np.ndarray], hat_giong: str, n_o: int,
                    ung_vien: dict[str, UngVien] | None = None,
                    nguong_spearman: float = 0.95, nguong_jaccard: float = 0.60,
                    toi_da: int = 3, muc_ngan_sach=(2, 5, 10)) -> dict:
    """★ Greedy forward — do da dang bang HAI chi so, khong phai mot.

    ⚠️ ⚠️ VI SAO KHONG DUNG SPEARMAN TOAN CUC MOT MINH. Chinh du an nay da do:
    `rho` toan bo **0,9258** nhung `rho` tren NGAY DUONG chi **0,3010** (§6.8) — tuong quan
    toan cuc bi **99,6% dong AM** chi phoi va suyt lam ket luan nguoc. Dung lai dung chi so
    do de CHON thanh phan la lap lai chinh cai bay do.

    Nen bao **ca hai**, va quy tac dung doi **CA HAI** cung bao hoa:

        bao hoa  <=>  rho > nguong_spearman  VA  J_k > nguong_jaccard o CA BA ngan sach

    Hai mo hinh `rho = 0,97` van co the bat dong dang ke o **1% diem cao nhat** — `J_k`
    nhin thay dieu do, `rho` thi khong.

    `k` cua Jaccard lay tu NGAN SACH VAN HANH (`k_cho_pham_vi`), khong phai so ngay duong,
    nen phep chon van hoan toan **khong nhin nhan**.

    ⚠️ `toi_da = 3` chu khong phai 4 — dang ky chi doi **X1 primary** va **X2 sensitivity**,
    tinh ca hat giong la ba. Va `X2` phai thuoc **HO THUAT TOAN KHAC** `X1`: hai mo hinh
    cung ho thuong chia chung gia dinh, nen "da dang" giua chung de la da dang gia.
    `ung_vien` mang metadata de cuong che dieu do — khong suy tu ten chuoi.

    ⚠️ Nguong PHAI truyen tu `dang_ky_p8b.json`; gia tri mac dinh o day chi de test chay
    duoc, khong phai nguon su that.
    """
    assert hat_giong in diem, f"hat giong `{hat_giong}` khong co trong ung vien"
    assert toi_da >= 2, "toi_da phai >= 2 (hat giong + it nhat mot doi tac)"
    P = {t: _assert_phan_vi(t, v) for t, v in diem.items()}
    if ung_vien is not None:
        thieu = set(P) - set(ung_vien)
        assert not thieu, f"{len(thieu)} ung vien khong co metadata: {sorted(thieu)[:5]}"
    chon = [hat_giong]
    nhat_ky = []

    def _ho(ten: str) -> str | None:
        if ung_vien is None or ten not in ung_vien:
            return None
        return HO_THUAT_TOAN.get(ung_vien[ten].mo_hinh)

    while len(chon) < toi_da:
        con_lai = [t for t in sorted(P) if t not in chon]
        if not con_lai:
            nhat_ky.append({"buoc": len(chon), "ly_do_dung": "het ung vien"})
            break
        bang = []
        for t in con_lai:
            rho = max(float(pd.Series(P[t]).corr(pd.Series(P[c]), method="spearman"))
                      for c in chon)
            jk = {B: max(_jaccard_nhieu_ngan_sach(P[t], P[c], n_o, muc_ngan_sach)[B]
                         for c in chon) for B in muc_ngan_sach}
            bang.append({"ten": t, "spearman_max": rho, "jaccard_max": jk,
                         "bao_hoa": bool(rho > nguong_spearman
                                         and all(v > nguong_jaccard for v in jk.values()))})
        song = [x for x in bang if not x["bao_hoa"]]
        # ⚠️ X2 phai KHAC HO X1 — cuong che, khong phai ghi chu
        if len(chon) >= 2:
            ho_x1 = _ho(chon[1])
            if ho_x1 is not None:
                truoc = len(song)
                song = [x for x in song if _ho(x["ten"]) != ho_x1]
                if truoc and not song:
                    nhat_ky.append({"buoc": len(chon), "ly_do_dung":
                                    f"moi ung vien con lai cung ho `{ho_x1}` voi X1"})
                    break
        if not song:
            nhat_ky.append({"buoc": len(chon), "ly_do_dung": "moi ung vien BAO HOA ca hai "
                            "chi so", "bang": bang})
            break
        # thu tu chon TAT DINH — xem `dang_ky_p8b.chon_doi_tac.thu_tu_chon`
        song.sort(key=lambda x: (x["jaccard_max"][5],
                                 max(x["jaccard_max"].values()),
                                 x["spearman_max"], x["ten"]))
        chon.append(song[0]["ten"])
        nhat_ky.append({"buoc": len(chon), "ket_nap": song[0]["ten"],
                        "ho": _ho(song[0]["ten"]), "bang": bang})

    ra = {"hat_giong": hat_giong, "chon": chon, "nhat_ky": nhat_ky,
          "X1": chon[1] if len(chon) > 1 else None,
          "X2": chon[2] if len(chon) > 2 else None,
          "nguong_spearman": nguong_spearman, "nguong_jaccard": nguong_jaccard,
          "toi_da": toi_da, "muc_ngan_sach": list(muc_ngan_sach)}
    if ra["X1"] and ra["X2"]:
        assert _ho(ra["X1"]) != _ho(ra["X2"]), (
            f"X2 `{ra['X2']}` cung ho `{_ho(ra['X1'])}` voi X1 `{ra['X1']}` — "
            "dang ky doi hai ho khac nhau"
        )
    return ra


# ------------------------------------------- 3b. bo cham ENSEMBLE dung chung


def tao_bo_cham_ensemble(cot_store: list[str], seeds=(1, 2, 3, 4, 5), epochs: int = 1000,
                         cach: str = "F1", chi_copula: bool = False,
                         tra_thanh_phan: bool = False, ma_tran_vae: str = "goc"):
    """Tra ve `tao_bo_cham(dev_fit) -> cham(dev_ap) -> phan vi ensemble`.

    ⚠️ ⚠️ CHU KY NAY LA MOT GUARDRAIL, khong phai tien nghi. Ham chi nhan duoc `dev_fit`,
    nen KHONG THE lay diem da cache tren toan dev. Cache `models/ket_qua/diem/*.npy` fit
    tren TOAN BO development; cat no ra cho tung horizon backtest hay tung OOF fold nghia la
    mo hinh DA NHIN TUONG LAI. Sidecar hash tot den may cung khong cuu duoc mot quy trinh
    da sai tu goc — nen cach chan la khong dua du lieu do vao tam tay.

    ⚠️ VAE tach 10% user lam validation NGAY BEN TRONG `X` duoc truyen -> validation nam
    trong FIT. CALIB khong bao gio duoc dung de chon epoch.

    ⚠️ Phan vi luon hieu chinh theo `moc` = diem tren CHINH tap FIT (qua khu), khong bao gio
    xep hang trong tap dang cham. Kiem `x in [0,1]` khong bat duoc loi nay.
    """
    from .models import tao
    from .preprocess import TienXuLy

    # ⚠️ ⚠️ `ma_tran_vae` la BIEN DUY NHAT cua ablation P8-v2 (dang ky p8e §pham_vi).
    #    `copula` LUON chay tren ma tran `goc`; chi VAE doi sang `rank`. Ly do co that:
    #    `copula` Gauss = Phi^-1 cua THU HANG BIEN nen `rank(rank(x)) = rank(x)` — doi
    #    ma tran cho no la mot phep KHONG LAM GI (Spearman 0,9946-0,9991, §7 muc 39).
    #    Doi ca hai se lam ablation KHONG con mot bien.
    assert ma_tran_vae in ("goc", "rank"), ma_tran_vae
    from .models.co_ban import MaTranThuHang

    def _tao(dev_fit: pd.DataFrame):
        assert set(pd.unique(dev_fit["tap"])) <= {"dev"}, "chi duoc fit tren development"
        s = TienXuLy.fit(dev_fit, cot_store)
        Xdf = s.ap_dung(dev_fit)
        X = Xdf.to_numpy(np.float64)
        mc = tao("copula").fit(X)
        moc_c = mc.diem(X)
        # ⚠️ `MaTranThuHang` la mot dataclass CO `fit` — no HOC phan phoi tham chieu tu du
        #    lieu. Fit no o day nghia la fit tren CHINH lat FIT cua fold/horizon nay, dung
        #    quy tac R3. Fit mot lan tren toan dev roi cat ra la de mo hinh nhin tuong lai.
        R = MaTranThuHang.fit(Xdf) if ma_tran_vae == "rank" else None
        Xv = R.ap_dung(Xdf).to_numpy(np.float64) if R is not None else X
        mv, moc_v = {}, {}
        if not chi_copula:
            # ⚠️ ⚠️ IN TIEN DO TUNG SEED. `m.ghi_log = False` tat log cua VAE (dung — log
            #    epoch cua 25 lan fit thi khong doc duoc gi), nhung khi do CA HAM im lang
            #    ~18 phut moi fold. Mot vong 90 phut chi in 5 dong thi khong phan biet duoc
            #    "dang chay" voi "treo", va nguoi chay se giet no vi tuong hong — chinh
            #    dieu `oof_ensemble` da ghi chu va van xay ra o tang nay.
            t_s = time.time()
            for i, sd in enumerate(seeds, 1):
                m = tao("vae", epochs=epochs, seed=sd)
                m.ghi_log = False
                m.fit(Xv, user=dev_fit["user"].to_numpy())    # validation ⊂ FIT
                mv[sd] = m
                moc_v[sd] = m.diem(Xv)
                tb = (time.time() - t_s) / i
                print(f"           seed {i}/{len(seeds)} xong  ({tb / 60:.1f} phut/seed"
                      + (f"  ·  con ~{tb * (len(seeds) - i) / 60:.0f} phut)"
                         if i < len(seeds) else ")"), flush=True)

        def cham(dev_ap: pd.DataFrame):
            """⚠️ `tra_thanh_phan=True` tra ve CA copula/vae/F1 tren CUNG mot lat.

            Ly do: so `F1` **OOF** voi `copula` **IN-SAMPLE** la so hai giao thuc khac
            nhau, va ket luan *"ensemble hon copula"* rut tu do khong co gia tri. Muon so
            dung thi copula phai duoc cham tren CHINH fold do — nen `cham` phai tra ve
            thanh phan chu khong chi diem da gop.
            """
            Xadf = s.ap_dung(dev_ap)
            Xa = Xadf.to_numpy(np.float64)
            pv = {"copula": thu_hang_giua(mc.diem(Xa), moc=moc_c)}
            if mv:
                # ⚠️ Ap DUNG ban `R` da fit tren FIT — khong fit lai tren `dev_ap`.
                Xav = R.ap_dung(Xadf).to_numpy(np.float64) if R is not None else Xa
                pv["vae"] = np.mean(
                    [thu_hang_giua(mv[sd].diem(Xav), moc=moc_v[sd]) for sd in seeds], axis=0)
            f = gop(pv, cach)
            return ({**pv, "F1": f} if tra_thanh_phan else f)

        return cham

    return _tao


# ------------------------------------------------- 4. hang doi duoi TRAN NGAY


def chon_top_n_ngay(day: np.ndarray, diem: np.ndarray, n: int) -> np.ndarray:
    """★ CHINH SACH VAN HANH: moi NGAY LICH lay `n` o diem cao nhat. Tra ve chi so goc.

    ⚠️ ⚠️ QUY TAC PHA HOA LA MOT PHAN CUA CHINH SACH, KHONG PHAI CHI TIET CAI DAT.
    `kind="stable"` -> dong diem thi GIU THU TU DONG cua risk set. Do la quy tac ma
    cau hinh **A** da duoc do tren development (`tang12_max.json`), nen doi no — vi du
    sang "user tang dan theo chu cai" — se lam chinh sach mang sang P9 **khong con la**
    chinh sach da thang. Muon doi thi phai chay lai A, B, bootstrap va toan bo so P8-v2.
    ⇒ **KHONG DOI.** Thu tu dong duoc khoa bang `hash_hang` trong `dang_ky_p9.json`, va
      hai loader (`nap` / `nap_khong_nhan`) da duoc kiem la cho CUNG thu tu.

    ⚠️ Ham nay tung bi CHEP O BA NOI (`tang12_max.py` · `p8v2_B.py` · `bootstrap_10k.py`),
    trong do mot ban dung pandas con hai ban dung `argsort`. Da kiem ba ban tuong duong
    tren du lieu that VA tren diem tho dong hang hang loat, roi gom ve day. Hai ban cua
    mot giao thuc la cach chac chan de chung lech nhau — §7 da ghi loi do nhieu lan.
    """
    t = pd.DataFrame({"_i": np.arange(len(diem)), "d": day, "s": diem})
    return np.sort(t.sort_values(["d", "s"], ascending=[True, False], kind="stable")
                   .groupby("d", sort=False).head(n)["_i"].to_numpy())


def tran_ngay_cho_tap(df: pd.DataFrame, B: int) -> int:
    """`N` cua top-N/ngay cho MOT tap bat ky, suy tu ngan sach tren MOT O.

    ⚠️ ⚠️ KHONG suy theo SO USER. `5 * n_user/1000` tinh co ra dung so cho dev (3) va
    test (2), nhung do la MAY: risk set loai burn-in va ngay khong lam viec **khac nhau
    theo tung user**, nen khong phai moi user gop mot o moi ngay. Cong thuc dung la
    ti le tren MOT O nhan so O MOI NGAY cua chinh tap do.
    """
    return max(1, int(round(_ty_le_ngan_sach(B) * len(df) / df["day"].nunique())))


def hang_doi_theo_ngay(df: pd.DataFrame, s_tuc_thoi: np.ndarray, s_tich_luy: np.ndarray,
                       B: int = 5, cooldown_ngay: int = 0,
                       chia_le: tuple[int, int] | None = None) -> pd.DataFrame:
    """★ Chinh sach VAN HANH: tran cung `B` canh bao trong TUNG NGAY LICH.

    ⚠️ ⚠️ NGAN SACH TOAN KY KHONG PHAI CHINH SACH VAN HANH — day la loi cua ban ke hoach
    truoc va no co bang chung ngay trong du an: top-581 cho trung binh **1,42** alert/ngay
    nhung **P99 = 11**, **max = 19**, va **162/410** ngay khong co canh bao nao (§6.5). Tong
    dung ma SOC co nang luc 5 alert/ngay van qua tai. Nen tran phai ap THEO NGAY.

    Nam quy tac, DANG KY TRUOC (§P8d):
      1. tran ngay `B`; ngay LE chia `chia_le` = (instant, persistent), ngay CHAN dao lai
      2. dung hang INSTANT truoc (no mang cong onset), persistent bo qua o da co trong instant
      3. mot hang can ung vien -> suat du chuyen sang hang kia TRONG CUNG NGAY, khong bu cheo
      4. cooldown ap SAU khi hop nhat; suat bi xoa duoc LAP LAI tu ung vien ke tiep trong ngay
      5. voi co che nguong, so canh bao/ngay bien thien -> tran se CAT bot; so bi cat phai
         duoc bao cao (do la so ca SOC khong kip xu ly, mot chi phi that)

    Tra ve DataFrame mot dong moi canh bao: `user · day · hang · thu_hang_trong_ngay`.
    """
    a = _assert_phan_vi("s_tuc_thoi", s_tuc_thoi)
    b = _assert_phan_vi("s_tich_luy_da_chuan_hoa", s_tich_luy)
    assert len(a) == len(b) == len(df), (len(a), len(b), len(df))
    B = int(B)
    assert B >= 2, "tran ngay phai >= 2 de chia duoc hai hang doi"
    # ⚠️ Ti le chia phai SUY TU `B`, khong duoc hardcode: ban dau mac dinh (3, 2) nen
    #    `B = 2` van phat 5 canh bao/ngay — tuc tran khong he co hieu luc. Test bat duoc.
    if chia_le is None:
        chia_le = (B - B // 2, B // 2)          # B=5 -> (3,2) · B=2 -> (1,1) · B=8 -> (4,4)
    assert sum(chia_le) == B, f"chia_le {chia_le} khong cong lai thanh tran ngay {B}"

    t = df[["user", "day"]].copy()
    t["_i"] = np.arange(len(df))
    t["_a"], t["_b"] = a, b
    lan_cuoi: dict[str, pd.Timestamp] = {}
    ra = []

    for j, (ngay, g) in enumerate(t.groupby("day", sort=True)):
        n_i, n_p = (chia_le if j % 2 == 0 else (chia_le[1], chia_le[0]))
        ung_a = g.sort_values("_a", ascending=False, kind="stable")
        ung_b = g.sort_values("_b", ascending=False, kind="stable")
        da_chon: set[int] = set()
        chon: list[tuple[int, str]] = []

        def _lay(bang, n, ten):
            lay = 0
            for _i in bang["_i"].to_numpy():
                if lay >= n:
                    break
                if _i in da_chon:
                    continue                    # quy tac 2: dedup uu tien instant
                da_chon.add(int(_i)); chon.append((int(_i), ten)); lay += 1
            return n - lay                      # suat con thua

        thua = _lay(ung_a, n_i, "tuc_thoi")
        thua = _lay(ung_b, n_p + thua, "tich_luy")
        if thua:                                # quy tac 3: chuyen nguoc lai trong CUNG ngay
            _lay(ung_a, thua, "tuc_thoi")

        # quy tac 4: cooldown ap SAU hop nhat, va LAP LAI suat bi xoa
        if cooldown_ngay > 0:
            def _con_han(_i):
                tr = lan_cuoi.get(t.at[int(_i), "user"])
                return tr is not None and (ngay - tr).days < cooldown_ngay

            giu, bu = [], {"tuc_thoi": 0, "tich_luy": 0}
            for _i, ten in chon:
                if _con_han(_i):
                    bu[ten] += 1                # nho suat bi xoa thuoc HANG NAO
                else:
                    giu.append((_i, ten)); lan_cuoi[t.at[_i, "user"]] = ngay

            # ⚠️ Lap lai theo DUNG hang bi xoa truoc, chi tran sang hang kia khi hang do can
            #    ung vien. Ban dau vong lap nay bi dao nguoc — no rut TU hang instant de lap
            #    thieu hut CUA CA HAI hang, nen ti le 50/50 lech thanh 121/79 tren du lieu
            #    tong hop: cooldown khi do lang le doi ca CHINH SACH chu khong chi loc trung
            #    lap. Nhan la ten hang MA UNG VIEN DUOC RUT RA, khong phai hang bi thieu.
            nguon = {"tuc_thoi": ung_a, "tich_luy": ung_b}
            for thieu in ("tuc_thoi", "tich_luy"):
                kia = "tich_luy" if thieu == "tuc_thoi" else "tuc_thoi"
                for ten in (thieu, kia):            # uu tien dung hang, roi moi tran
                    for _i in nguon[ten]["_i"].to_numpy():
                        if bu[thieu] <= 0:
                            break
                        if int(_i) in da_chon or _con_han(_i):
                            continue
                        giu.append((int(_i), ten)); da_chon.add(int(_i))
                        lan_cuoi[t.at[int(_i), "user"]] = ngay; bu[thieu] -= 1
            chon = giu
        else:
            for _i, _ in chon:
                lan_cuoi[t.at[_i, "user"]] = ngay

        for r, (_i, ten) in enumerate(chon):
            ra.append({"_i": _i, "user": t.at[_i, "user"], "day": ngay,
                       "hang": ten, "thu_hang_trong_ngay": r})

    return pd.DataFrame(ra, columns=["_i", "user", "day", "hang", "thu_hang_trong_ngay"])
