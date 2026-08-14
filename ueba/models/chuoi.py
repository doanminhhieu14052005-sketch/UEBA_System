"""Detector P9 theo chuoi: LSTM-VAE va STL nhan qua.

Ca hai model cham diem *end-of-day*: cua so cua ngay ``t`` co the dung du lieu cua chinh
ngay ``t``, nhung khong bao gio dung ``t + 1`` tro di. Dau ra van tuan quy uoc chung:
diem cao = bat thuong hon.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..config import COUNTS
from .co_ban import BoPhatHien
from .ngu_canh import NguCanhNgay


def _cua_so_lien_tuc(ctx: NguCanhNgay, do_dai: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Tra ve (end_rows, row_paths, dow) cua cac cua so lich khong bi dut ngay.

    Khong suy dien ngay bi thieu thanh 0: mot gap trong luoi se lam cua so do khong hop le.
    ``paths`` dung index cua X/ngucanh goc, nen ket qua cham luon thang hang voi dau vao.
    """
    assert do_dai >= 7, "cua so phai giu it nhat mot chu ky tuan"
    base = pd.DataFrame({"user": ctx.user, "day": pd.to_datetime(ctx.day),
                         "pos": np.arange(len(ctx.user))})
    assert not base.duplicated(["user", "day"]).any(), "ngu canh co user-day trung"
    ends: list[int] = []
    paths: list[np.ndarray] = []
    dows: list[np.ndarray] = []
    for _, g in base.sort_values(["user", "day"]).groupby("user", sort=False):
        p = g["pos"].to_numpy(dtype="int64")
        d = g["day"].to_numpy(dtype="datetime64[D]").astype("int64")
        for j in range(do_dai - 1, len(g)):
            # endpoints dung cach W-1 ngay va khong co duplicate => ca cua so lien tuc.
            if d[j] - d[j - do_dai + 1] != do_dai - 1:
                continue
            path = p[j - do_dai + 1:j + 1]
            ends.append(int(path[-1]))
            paths.append(path)
            end_dow = int(pd.Timestamp(ctx.day[path[-1]]).dayofweek)
            dows.append((np.arange(do_dai, dtype="int64") + end_dow - do_dai + 1) % 7)
    if not paths:
        return (np.empty(0, dtype="int64"), np.empty((0, do_dai), dtype="int64"),
                np.empty((0, do_dai), dtype="int64"))
    return np.asarray(ends, dtype="int64"), np.stack(paths), np.stack(dows)


class LSTMVAE(BoPhatHien):
    """LSTM-VAE tai tao cua so 56 ngay lich cua feature hanh vi so.

    Decoder chi nhan latent vector, vi tri va thu trong tuan; no khong nhan lai feature goc
    cua tung buoc. Nhu vay reconstruction error khong bi lam de boi teacher-forcing.
    """

    ten, ho, can_rank, can_ngu_canh = "lstm_vae", "p9_chuoi", True, True

    def __init__(self, cua_so: int = 56, hidden: int = 64, latent: int = 16,
                 layers: int = 2, dropout: float = 0.15, epochs: int = 80,
                 batch: int | None = None, lr: float = 1e-3, warmup_kl: int = 20,
                 kien_nhan: int = 10, seed: int = 20260810,
                 thiet_bi: str | None = None, ghi_log: bool = True):
        self.cua_so, self.hidden, self.latent, self.layers = (
            int(cua_so), int(hidden), int(latent), int(layers))
        self.dropout, self.epochs, self.batch = float(dropout), int(epochs), batch
        self.lr, self.warmup_kl, self.kien_nhan = float(lr), int(warmup_kl), int(kien_nhan)
        self.seed, self.thiet_bi, self.ghi_log = int(seed), thiet_bi, bool(ghi_log)

    def sieu_tham_so(self) -> dict:
        return {"cua_so_lich": self.cua_so, "hidden": self.hidden, "latent": self.latent,
                "layers": self.layers, "dropout": self.dropout, "epochs": self.epochs,
                "batch": self.batch_, "lr": self.lr, "warmup_kl": self.warmup_kl,
                "kien_nhan": self.kien_nhan, "seed": self.seed,
                "thiet_bi": getattr(self, "thiet_bi_", None),
                "epoch_dung": getattr(self, "epoch_dung_", None),
                "val_loss_tot_nhat": getattr(self, "val_tot_", None)}

    def _dung_mang(self, p: int):
        import torch
        import torch.nn as nn

        class Mang(nn.Module):
            def __init__(s):
                super().__init__()
                s.proj = nn.Linear(p, self.hidden)
                s.enc = nn.LSTM(self.hidden, self.hidden, num_layers=self.layers,
                                batch_first=True,
                                dropout=self.dropout if self.layers > 1 else 0.0)
                s.mu, s.logvar = nn.Linear(self.hidden, self.latent), nn.Linear(self.hidden, self.latent)
                s.dow = nn.Embedding(7, 8)
                s.dec = nn.LSTM(self.latent + 8, self.hidden, num_layers=self.layers,
                                batch_first=True,
                                dropout=self.dropout if self.layers > 1 else 0.0)
                s.out = nn.Linear(self.hidden, p)
                s.logvar_x = nn.Parameter(torch.zeros(p))

            def forward(s, x, dow, sample: bool = True):
                h, _ = s.enc(torch.nn.functional.gelu(s.proj(x)))
                mu, logvar = s.mu(h[:, -1]), s.logvar(h[:, -1]).clamp(-12, 8)
                z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar) if sample else mu
                zt = z.unsqueeze(1).expand(-1, x.shape[1], -1)
                dec_in = torch.cat([zt, s.dow(dow)], dim=-1)
                h_dec, _ = s.dec(dec_in)
                return s.out(h_dec), mu, logvar

        return Mang()

    def _tach_cua_so(self, ctx: NguCanhNgay) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if not hasattr(self, "_cache_ctx_") or self._cache_ctx_ is not ctx:
            self._cache_ctx_ = ctx
            self._ends_, self._paths_, self._dows_ = _cua_so_lien_tuc(ctx, self.cua_so)
        return self._ends_, self._paths_, self._dows_

    @staticmethod
    def _loss(net, xb, dow, beta: float):
        import torch
        xh, mu, logvar = net(xb, dow, sample=True)
        lv = net.logvar_x.clamp(-8, 8)
        nll = 0.5 * (lv + (xb - xh).square() * torch.exp(-lv)).sum(dim=(1, 2))
        kl = -0.5 * (1 + logvar - mu.square() - logvar.exp()).sum(dim=1)
        return nll + beta * kl

    def fit(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> "LSTMVAE":
        import torch
        from torch.utils.data import DataLoader, Dataset

        ngu_canh.kiem_tra(X)
        X = np.asarray(X, dtype="float32")
        ends, paths, dows = self._tach_cua_so(ngu_canh)
        keep = ngu_canh.risk_mask[ends]
        ends, paths, dows = ends[keep], paths[keep], dows[keep]
        assert len(ends) >= 8, "khong du 8 cua so P9 hop le de fit LSTM-VAE"

        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(self.seed)
        self.thiet_bi_ = self.thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu")
        self.batch_ = int(self.batch or (128 if self.thiet_bi_ == "cuda" else 32))
        if self.ghi_log:
            print(f"    LSTM-VAE seed={self.seed} | device={self.thiet_bi_} | "
                  f"windows={len(ends):,} | batch={self.batch_}", flush=True)

        users = ngu_canh.user[ends]
        uu = np.unique(users)
        if len(uu) >= 2:
            rng = np.random.default_rng(self.seed)
            n_val = min(max(1, int(np.ceil(len(uu) * .10))), len(uu) - 1)
            val_u = set(rng.choice(uu, n_val, replace=False).tolist())
            val = np.fromiter((u in val_u for u in users), dtype=bool, count=len(users))
        else:
            val = np.zeros(len(users), dtype=bool)
        tr = ~val
        if not val.any():
            # Tap tong hop qua nho: van chay smoke-test, khong tuyen bo early stopping theo user.
            val = tr.copy()

        class CuaSoDataset(Dataset):
            """Lay mot cua so theo batch, khong vat hoa n_window * 56 * n_feature trong RAM."""
            def __init__(s, ma: np.ndarray):
                s.path = paths[ma]
                s.dow = dows[ma]

            def __len__(s):
                return len(s.path)

            def __getitem__(s, i):
                return torch.from_numpy(X[s.path[i]]), torch.from_numpy(s.dow[i])

        ds_tr = CuaSoDataset(tr)
        ds_va = CuaSoDataset(val)
        dl_tr = DataLoader(ds_tr, batch_size=self.batch_, shuffle=True, num_workers=0)
        dl_va = DataLoader(ds_va, batch_size=self.batch_, shuffle=False, num_workers=0)

        self.net_ = self._dung_mang(X.shape[1]).to(self.thiet_bi_)
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)
        best, wait, state = float("inf"), 0, None
        for ep in range(1, self.epochs + 1):
            self.net_.train()
            beta = min(1.0, ep / max(self.warmup_kl, 1))
            train_sum, train_n = 0.0, 0
            for xb, dow in dl_tr:
                xb, dow = xb.to(self.thiet_bi_), dow.to(self.thiet_bi_)
                opt.zero_grad()
                loss = self._loss(self.net_, xb, dow, beta).mean()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net_.parameters(), 5.0)
                opt.step()
                train_sum += loss.detach().item() * len(xb)
                train_n += len(xb)
            self.net_.eval()
            total, n = 0.0, 0
            with torch.no_grad():
                for xb, dow in dl_va:
                    loss = self._loss(self.net_, xb.to(self.thiet_bi_), dow.to(self.thiet_bi_), 1.0)
                    total += float(loss.sum()); n += len(loss)
            now = total / max(n, 1)
            if now < best - 1e-5:
                best, wait = now, 0
                state = {k: v.detach().cpu().clone() for k, v in self.net_.state_dict().items()}
            else:
                wait += 1
            if self.ghi_log and (ep == 1 or ep % 5 == 0 or ep == self.epochs or
                                  wait >= self.kien_nhan):
                print(f"      epoch {ep:3}/{self.epochs} | train {train_sum / max(train_n, 1):.4f} "
                      f"| val {now:.4f} | best {best:.4f} | patience {wait}/{self.kien_nhan}",
                      flush=True)
            if wait >= self.kien_nhan:
                break
        assert state is not None
        self.net_.load_state_dict(state)
        self.epoch_dung_, self.val_tot_ = ep, float(best)
        self._p_ = X.shape[1]
        return self

    def diem_chi_tiet(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> tuple[np.ndarray, np.ndarray]:
        import torch

        assert hasattr(self, "net_"), "phai fit LSTM-VAE truoc khi cham"
        ngu_canh.kiem_tra(X)
        X = np.asarray(X, dtype="float32")
        assert X.shape[1] == self._p_, "so feature khi cham khac luc fit"
        ends, paths, dows = self._tach_cua_so(ngu_canh)
        score = np.full(len(X), np.nan, dtype="float64")
        by_feature = np.full((len(X), X.shape[1]), np.nan, dtype="float64")
        self.net_.eval()
        with torch.no_grad():
            for lo in range(0, len(ends), max(self.batch_, 1)):
                hi = min(lo + max(self.batch_, 1), len(ends))
                xb = torch.from_numpy(X[paths[lo:hi]]).to(self.thiet_bi_)
                dow = torch.from_numpy(dows[lo:hi]).to(self.thiet_bi_)
                xh, _, _ = self.net_(xb, dow, sample=False)
                lv = self.net_.logvar_x.clamp(-8, 8)
                part = (0.5 * (lv + (xb[:, -1] - xh[:, -1]).square() * torch.exp(-lv)))
                a = part.cpu().numpy().astype("float64")
                score[ends[lo:hi]] = a.sum(axis=1)
                by_feature[ends[lo:hi]] = a
        return score, by_feature

    def diem(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> np.ndarray:
        return self.diem_chi_tiet(X, ngu_canh)[0]


@dataclass(frozen=True)
class _STLCauHinh:
    lich_su: int = 84
    period: int = 7
    seasonal: int = 13
    trend: int = 15
    refit: int = 14


class STLResidual(BoPhatHien):
    """STL rolling-origin, forecast block 14 ngay tu lich su 84 ngay truoc do."""

    ten, ho, can_rank, can_ngu_canh = "stl", "p9_chuoi", False, True

    def __init__(self, lich_su: int = 84, period: int = 7, seasonal: int = 13,
                 trend: int = 15, refit: int = 14, ghi_log: bool = True):
        self.cfg = _STLCauHinh(int(lich_su), int(period), int(seasonal), int(trend), int(refit))
        self.ghi_log = bool(ghi_log)

    def sieu_tham_so(self) -> dict:
        return {"lich_su_lich": self.cfg.lich_su, "period": self.cfg.period,
                "seasonal": self.cfg.seasonal, "trend": self.cfg.trend,
                "robust": True, "refit_ngay": self.cfg.refit,
                "kenh": list(COUNTS), "gop": "trung_binh_top3_robust_z"}

    def fit(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> "STLResidual":
        # STL khong hoc tham so toan cuc. Import som de loi dependency ro rang truoc khi chay lau.
        try:
            from statsmodels.tsa.seasonal import STL  # noqa: F401
        except ImportError as e:  # pragma: no cover - phu thuoc moi truong
            raise ImportError("STL P9 can `statsmodels`; cai statsmodels truoc khi chay") from e
        ngu_canh.kiem_tra(X, can_counts=True)
        thieu = set(COUNTS) - set(ngu_canh.raw_counts.columns)
        assert not thieu, f"raw_counts thieu {sorted(thieu)}"
        self._fit_ = True
        return self

    @staticmethod
    def _mad(x: np.ndarray) -> float:
        med = float(np.median(x))
        return max(1.4826 * float(np.median(np.abs(x - med))), 1e-6)

    def diem_chi_tiet(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> tuple[np.ndarray, np.ndarray]:
        from statsmodels.tsa.seasonal import STL

        assert getattr(self, "_fit_", False), "phai fit STL truoc khi cham"
        ngu_canh.kiem_tra(X, can_counts=True)
        raw = ngu_canh.raw_counts.copy().reset_index(drop=True)
        raw["user"] = ngu_canh.user
        raw["day"] = pd.to_datetime(ngu_canh.day)
        raw["_pos"] = np.arange(len(raw))
        z = np.full((len(raw), len(COUNTS)), np.nan, dtype="float64")
        c = self.cfg
        groups = raw.sort_values(["user", "day"]).groupby("user", sort=False)
        n_user = int(raw["user"].nunique())
        buoc_log = max(1, n_user // 20)
        if self.ghi_log:
            print(f"    STL | users={n_user:,} | channels={len(COUNTS)} | "
                  f"history={c.lich_su}d | refit={c.refit}d", flush=True)
        for i_user, (_, g) in enumerate(groups, start=1):
            p = g["_pos"].to_numpy(dtype="int64")
            d = g["day"].to_numpy(dtype="datetime64[D]").astype("int64")
            # Khong forecast qua mot gap ngay: luoi day du la bat bien cua P9.
            for start in range(c.lich_su, len(g), c.refit):
                if d[start - 1] - d[start - c.lich_su] != c.lich_su - 1:
                    continue
                stop = min(start + c.refit, len(g))
                if stop - start and d[stop - 1] - d[start] != stop - start - 1:
                    continue
                for j, cot in enumerate(COUNTS):
                    v = np.log1p(np.clip(g[cot].to_numpy(dtype="float64"), 0, None))
                    hist = v[start - c.lich_su:start]
                    if not np.isfinite(hist).all():
                        continue
                    res = STL(hist, period=c.period, seasonal=c.seasonal, trend=c.trend,
                              robust=True).fit()
                    last = res.trend[-min(14, len(res.trend)):]
                    slope = float(np.polyfit(np.arange(len(last)), last, 1)[0]) if len(last) > 1 else 0.0
                    scale = self._mad(np.asarray(res.resid, dtype="float64"))
                    sea = np.asarray(res.seasonal[-c.period:], dtype="float64")
                    for h, ix in enumerate(range(start, stop)):
                        expected = float(res.trend[-1] + slope * (h + 1) + sea[h % c.period])
                        z[p[ix], j] = abs(v[ix] - expected) / scale
            if self.ghi_log and (i_user == 1 or i_user % buoc_log == 0 or i_user == n_user):
                print(f"      STL user {i_user:,}/{n_user:,} ({i_user / n_user * 100:5.1f}%)",
                      flush=True)
        score = np.full(len(raw), np.nan, dtype="float64")
        ok = ngu_canh.risk_mask & np.isfinite(z).all(axis=1)
        if ok.any():
            score[ok] = np.sort(z[ok], axis=1)[:, -min(3, len(COUNTS)):].mean(axis=1)
        return score, z

    def diem(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> np.ndarray:
        return self.diem_chi_tiet(X, ngu_canh)[0]
