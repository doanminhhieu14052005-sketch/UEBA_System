"""preprocess.py — hop dong tien xu ly (FEATURE-PLAN.md §12).

IF it nhay voi thang do, nhung LOF, One-Class SVM va VAE RAT nhay. Khong chot truoc thi
so sanh 4 thuat toan se phan anh khac biet TIEN XU LY nhieu hon khac biet THUAT TOAN.

━━ Nam buoc, DUNG THU TU NAY ━━

    ① loai cot chet      cot hang so lam RobustScaler chia cho 0 va lam hiep phuong sai
                         cua VAE suy bien. Phai lam TRUOC scale, khong phai sau.
    ② log1p              duoi nang: moi dem va `email_bytes`
    ③ gia tri thieu      HAI loai, khong phai mot — xem duoi
    ④ RobustScaler       fit CHI TREN DEV; cot thu hang [0,1] va co nhi phan KHONG scale
    ⑤ loai du thua       Spearman >= 0,95 tren DEV, giu mot theo thu tu uu tien tat dinh

━━ ⚠️ Hai loai gia tri thieu, §12 cu chi xu ly mot ━━

Do duoc o §13.4.7, NaN trong store mang hai nghia khac han nhau:

    THIEU LICH SU      g3/g5 — chua du cua so de tinh. `slope_truot_30` NaN o 10,87% o.
                       Dien 0 la DUNG: "khong do duoc xu huong" ~ "xu huong bang 0".
    KHONG CO SU KIEN   g1 gio giac · g2 khoang cach. `gio_logon_dau` NaN vi hom do
                       KHONG DANG NHAP LAN NAO.

Dien 0 cho loai thu hai la SAI NGHIA VA NGUY HIEM: `gio_logon_dau = 0` doc la "dang nhap
luc 0 gio" — vua sai vua la gia tri CUC TRI o dung chieu ma mo hinh coi la bat thuong.
Ta se tu tao ra ngay duong gia co diem cao vi mot ly do hoan toan sai. Tuong tu
`ngay_ke_tu_lan_cuoi_* = 0` doc la "vua gap hom qua", nguoc han su that "chua gap lai ai".
Co 38 ngay duong dinh chuyen nay.

    -> gio giac      dien TRUNG VI CUA DEV (trung tinh) + co `khong_co_su_kien_*`
    -> khoang cach   dien HANG SO LON co dinh (nghia "rat lau roi", cung chieu bat
                     thuong da khai bao) + co rieng
    ⚠️ KHONG dung `tenure` de dien — §9 cam moi dai luong tuoi lich su.

Co duoc sinh TAI CHO tu mat na NaN, khong them dong vao `feature_manifest.csv`: manifest
quan FEATURE STORE, preprocess quan MA TRAN dua vao mo hinh. Tron hai vai tro se lam mat
dau vet vi sao mot cot tung ton tai.

━━ ⚠️ R3 ━━ Moi tham so o day (`trung_vi_`, `tam_`, `thang_`, cap bi loai) fit CHI TREN
DEVELOPMENT va dong bang. `ap_dung` chi bien doi, khong bao gio uoc luong lai.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CFG, COUNTS, FEATURES
from .manifest import KHOA, manifest

OUT = FEATURES / "tien_xu_ly.json"

NGUONG_CHET = 0.001       # do phu < 0,1% -> coi la cot chet
NGUONG_SPEARMAN = 0.95    # §12: > 0,95 thi giu mot
BIEN = 10.0               # winsorize ma tran SAU scale — cung bien voi `rz` o §5.1

# NaN o day nghia la SU KIEN KHONG XAY RA, khong phai thieu lich su
GIO_GIAC = ("gio_logon_dau", "gio_logoff_cuoi", "do_dai_ngay")
KHOANG_CACH = tuple(f"ngay_ke_tu_lan_cuoi_{h}" for h in ("domain", "pc", "nguoi_nhan"))
KHONG_CO_SU_KIEN = GIO_GIAC + KHOANG_CACH

# ⚠️ Cot METADATA — mo ta cau truc to chuc / trang thai phep tinh, KHONG mo ta hanh vi
#    cua user trong ngay. Loai khoi ma tran mo hinh theo PROVENANCE, khong theo nhan:
#
#    nhom_qua_nho              co "role co it nguoi" — thong tin nay DA duoc dung ben
#                              trong shrinkage cua `pz_*`; dua vao lan nua la ma hoa
#                              kich thuoc role hai lan
#    trong_so_shrinkage        w = n/(n+m0) — sieu du lieu cua chinh phep tinh peer
#    scale_zero_*              "baseline cua user nay co IQR = 0 khong" — mo ta chan dung
#                              baseline gan co dinh cua user, khong phai lech cua hom nay
#
#    Bang chung ho tro (do tren dev, khong dung nhan): eta² theo user 0,83-0,92 va so gia
#    tri phan biet moi user chi 1,10-1,12 — tuc gan nhu HANG SO theo user. Nhung ly do
#    QUYET DINH la provenance o tren; eta² chi de xac nhan.
#    Giu trong store va trong audit; them lai CA CUM trong mot ablation o P10.
COT_METADATA = ("nhom_qua_nho", "trong_so_shrinkage")


def _duoi_nang() -> set[str]:
    """Cot can log1p: moi dem tho + dem dan xuat. Khong ap cho thu hang/co/gio."""
    m = manifest()
    ten = set(m["ten"])
    return {c for c in ten
            if (c in COUNTS or c.startswith(("n_file_", "n_logon_ngoai", "n_device_ngoai"))
                or c in ("n_pc", "n_domain_moi", "n_pc_moi", "n_nguoi_nhan_moi",
                         "n_domain_vang_60", "n_pc_vang_60", "n_nguoi_nhan_vang_60",
                         "n_kenh_hoat_dong", "n_cap_kenh_cung_bat_thuong")
                or c.startswith("ngay_ke_tu_lan_cuoi_"))}
    # ⚠️ `ngay_ke_tu_lan_cuoi_*` LA DEM (so ngay) va duoi rat nang: trung vi 1-2 ngay
    #    nhung max toi 312. Ban dau toi khong xep chung vao nhom log1p, va hau qua khong
    #    bien mat khi bo sentinel 999: sau RobustScaler, (312-1)/1 van bang 311, va rieng
    #    `ngay_ke_tu_lan_cuoi_pc` chiem phuong sai 145 — gap 6 lan cot ke tiep.


def _nhi_phan(X: pd.DataFrame) -> set[str]:
    """Co 0/1 — giu nguyen thang, KHONG tron voi `email_bytes`."""
    return {c for c in X.columns if set(pd.unique(X[c].dropna())) <= {0, 1}}


def _thu_hang(X: pd.DataFrame) -> set[str]:
    """Da nam trong [0,1] san — khong scale lai (§12)."""
    return {c for c in X.columns
            if c.startswith(("phan_vi_", "pz_", "trong_so_shrinkage"))}


def _uu_tien(c: str, do_phu: pd.Series, nhom: dict[str, str]) -> tuple:
    """Khoa sap xep TAT DINH khi phai chon giu mot trong hai cot gan trung nhau.

    Bon tieu chi, KHAI BAO TRUOC khi nhin ket qua (§2 R2 — khong duoc chon theo nhan):

      1. NHOM NHO HON thang — g1 (dem tho) > g2 > ... > g5. Cot cang gan du lieu tho
         cang de giai thich va cang it phu thuoc lua chon mo hinh cua chinh ta.
         ⚠️ Khong dung tien to ten de doan "goc hay dan xuat": `n_kenh_hoat_dong` khong
         co tien to nao nhung la dai luong GOP cua nhom 5, va neu xet theo ten no se
         thang ca `n_device_connect` lan `n_device_disconnect` — ket qua la kenh device
         bien mat sach khoi ma tran, thay bang mot cot dem cheo kenh.
      2. ban `_truot` thang ban `_neo` — ⚠️ nguoc voi truc giac "neo manh hon". §5.2 da
         canh bao: neo sach la SU THAT TA BIET NHO NHAN, khong phai thu SOC that co.
         Khi hai ban gan trung nhau thi ban dung duoc ngoai doi phai la ban song sot.
      3. do phu cao hon
      4. ten ngan hon -> alphabet   — chi de KET QUA TAT DINH, khong mang y nghia
    """
    return (nhom.get(c, "g9"), "_neo" in c, -float(do_phu.get(c, 0.0)), len(c), c)


@dataclass
class TienXuLy:
    """Tham so da fit tren DEV. `ap_dung` khong uoc luong lai bat cu thu gi."""

    cot: list[str] = field(default_factory=list)        # cot RA — dua vao mo hinh
    cot_song: list[str] = field(default_factory=list)    # cot VAO — sau khi bo cot chet
    cot_chet: list[dict] = field(default_factory=list)
    log1p: list[str] = field(default_factory=list)
    trung_vi_dien: dict[str, float] = field(default_factory=dict)
    tam: dict[str, float] = field(default_factory=dict)      # median cua RobustScaler
    thang: dict[str, float] = field(default_factory=dict)    # IQR cua RobustScaler
    cap_bi_loai: list[dict] = field(default_factory=list)
    khong_scale: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ fit
    @classmethod
    def fit(cls, dev: pd.DataFrame, cot: list[str]) -> "TienXuLy":
        assert set(dev["tap"].unique()) <= {"dev"}, (
            "tien xu ly chi duoc fit tren development — §12 va quy tac R3"
        )
        s = cls()
        X = dev[cot]

        # ⓪ loai cot METADATA — theo provenance, truoc moi phep do ----------
        cot = [c for c in cot
               if c not in COT_METADATA and not c.startswith("scale_zero_")]
        X = dev[cot]

        # ⚠️ BAT BIEN: sau khi risk set bat dau tu `burn_in_danh_gia`, KHONG cot nao
        #    duoc thieu vi "chua du lich su" nua. Neu con, tuc ai do ha moc danh gia
        #    hoac them mot dac trung co cua so dai hon `so_ngay_neo + max_ngay_xu_huong`,
        #    va gia tri DIEN VAO se tai dung lai dai tenure do — `dang_khoi_dong` quay
        #    lai duoi ten khac. Do duoc truoc khi sua: `slope_truot_30 == 0` cho
        #    precision 98,78% / recall 100% cua dai tenure 60-89.
        #    Vi vay day la ASSERT chu khong phai mot co `thieu_lich_su`: mot co se lam
        #    van de bien mat khoi tam mat trong khi van con nguyen trong du lieu.
        thieu_ls = [c for c in cot if c not in KHONG_CO_SU_KIEN and X[c].isna().any()]
        assert not thieu_ls, (
            f"{len(thieu_ls)} cot con thieu vi CHUA DU LICH SU: {thieu_ls[:5]}\n"
            f"burn_in_danh_gia={CFG.burn_in_danh_gia} co the dang nho hon cua so dac "
            f"trung dai nhat — xem CFG.assert_bat_bien_lich_su()"
        )

        # ① cot chet ------------------------------------------------------
        do_phu = (X.fillna(0) != 0).mean()
        n_pb = X.nunique(dropna=True)
        chet = [c for c in cot if n_pb[c] <= 1 or do_phu[c] < NGUONG_CHET]
        s.cot_chet = [{"cot": c, "do_phu": float(do_phu[c]),
                       "n_gia_tri_phan_biet": int(n_pb[c]),
                       "ly_do": "hang so" if n_pb[c] <= 1 else "do phu duoi nguong"}
                      for c in chet]
        con = [c for c in cot if c not in set(chet)]
        s.cot_song = con
        X = X[con]

        # ② log1p ---------------------------------------------------------
        s.log1p = sorted(set(con) & _duoi_nang())

        # ③ gia tri thieu -------------------------------------------------
        # ⚠️ TRUNG VI cho ca gio giac LAN khoang cach. Ban dau toi dien khoang cach bang
        #    hang so 999 ("rat lau roi") — dung ve NGHIA nhung hong ve HINH HOC: 999 di
        #    qua RobustScaler thanh ~997 (median 2, IQR 1), va ba cot khoang cach chiem
        #    96,82% tong phuong sai, effective dimension tut ve 2,38. Diem "tong binh
        #    phuong" khi do cho top-581 co 98,45% dong mang co `khong_co_su_kien` trong
        #    khi co chi phu 2,13% — tuc co che THIEU bi khuech dai ~46 lan.
        #    RobustScaler dung median/IQR nhung KHONG cat outlier; sentinel lon van song.
        #    Nghia "rat lau roi" gio do CO nhi phan mang, gia tri so giu trung tinh.
        s.trung_vi_dien = {c: float(X[c].median())
                           for c in KHONG_CO_SU_KIEN if c in con}

        # ④ scaler — fit sau khi da log1p va dien thieu --------------------
        Z = s._bien_doi(X)
        s.khong_scale = sorted(_nhi_phan(Z) | _thu_hang(Z))
        for c in Z.columns:
            if c in set(s.khong_scale):
                continue
            q1, q3 = Z[c].quantile(.25), Z[c].quantile(.75)
            s.tam[c] = float(Z[c].median())
            s.thang[c] = float(q3 - q1) or 1.0     # IQR = 0 -> khong chia (khong phai eps)
        Z = s._scale(Z)

        # ⑤ du thua -------------------------------------------------------
        # ⚠️ Duyet theo THU TU UU TIEN chu khong theo tung cap. Cach "sap cap theo |r|
        #    roi bo ben thua" co mot lo hong da mac that o ban dau: mot cot vua duoc GIU
        #    o cap nay lai bi BO o cap sau — do duoc, ca `n_device_connect` lan
        #    `n_device_disconnect` cung bien mat, kenh device mat sach khoi ma tran.
        #    Loc theo uu tien khong the roi vao tinh huong do: cot da giu la giu han.
        #    Cung khong dung bao dong lien thong (transitive closure) vi chuoi
        #    n_http ~ n_email ~ email_bytes se nuot ca kenh email du n_http va
        #    email_bytes KHONG he gan nhau.
        m = manifest().set_index("ten")["nhom"].to_dict()
        R = Z.rank().corr().abs()
        giu: list[str] = []
        for c in sorted(Z.columns, key=lambda x: _uu_tien(x, do_phu, m)):
            gan = [(g, float(R.at[c, g])) for g in giu if R.at[c, g] >= NGUONG_SPEARMAN]
            if gan:
                g, r = max(gan, key=lambda t: t[1])
                s.cap_bi_loai.append({"giu": g, "loai": c, "r": r})
            else:
                giu.append(c)

        s.cot = [c for c in Z.columns if c in set(giu)]
        return s

    # -------------------------------------------------------------- ap dung
    def _bien_doi(self, X: pd.DataFrame) -> pd.DataFrame:
        """log1p + dien trung tinh + sinh MOT co. KHONG uoc luong gi.

        Chi con MOT co: `khong_co_su_kien`. Loai thieu con lai ("chua du lich su") da bi
        loai tru bang bat bien cau truc o `fit`, nen khong con co nao cho no — va do la
        co y: mot co se lam van de bien mat khoi tam mat trong khi du lieu van nguyen.
        """
        Z = X.copy()
        for c in self.log1p:
            Z[c] = np.log1p(Z[c].clip(lower=0))

        ks = [c for c in KHONG_CO_SU_KIEN if c in Z.columns]
        co = {"khong_co_su_kien": Z[ks].isna().any(axis=1).astype("int8")} if ks else {}
        for c in ks:
            Z[c] = Z[c].fillna(self.trung_vi_dien[c])
        return pd.concat([Z.fillna(0.0), pd.DataFrame(co, index=Z.index)], axis=1)

    def _scale(self, Z: pd.DataFrame) -> pd.DataFrame:
        """RobustScaler + WINSORIZE ve [-10, 10].

        ⚠️ RobustScaler dung median/IQR nhung KHONG cat outlier — tai lieu sklearn noi ro
        dieu do, va do la ly do ba cot khoang cach tung chiem 96,82% tong phuong sai.
        Voi cot co IQR nho, mot gia tri hop le o duoi van thanh hang tram lan do lech.
        §5.1 da winsorize `rz` ve dung bien nay vi dung mot ly do; ap cho ca ma tran la
        nhat quan chu khong phai them quy tac moi.

        Chi winsorize cot CO scale — cot thu hang [0,1] va co nhi phan khong dong den.
        """
        Z = Z.copy()
        for c, t in self.tam.items():
            if c in Z.columns:
                Z[c] = ((Z[c] - t) / self.thang[c]).clip(-BIEN, BIEN)
        return Z

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Bien doi mot tap bat ky bang tham so DA DONG BANG tren dev.

        ⚠️ Khong co mot phep uoc luong nao trong ham nay — do la toan bo diem cua §12.
        Ap len locked test chi la thay so.
        """
        thieu = [c for c in self.cot_song if c not in df.columns]
        assert not thieu, f"thieu cot da fit tren dev: {thieu[:5]}"
        return self._scale(self._bien_doi(df[self.cot_song]))[self.cot]

    # ------------------------------------------------------------------ IO
    def ghi(self, p: Path = OUT) -> Path:
        p.write_text(json.dumps(self.__dict__, ensure_ascii=False, indent=2),
                     encoding="utf-8")
        return p

    @classmethod
    def doc(cls, p: Path = OUT) -> "TienXuLy":
        return cls(**json.loads(p.read_text(encoding="utf-8")))


def chuan_bi(nhom: list[str] | None = None) -> TienXuLy:
    """Fit tren dev roi ghi `features/tien_xu_ly.json`. Dung o P7 truoc khi chay mo hinh."""
    from . import store
    nhom = nhom or ["g1", "g2", "g3", "g4", "g5"]
    dev = store.nap(nhom, "dev")
    s = TienXuLy.fit(dev, store.cot(nhom))
    s.ghi()
    return s
