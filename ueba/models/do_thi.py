"""Variational Graph Auto-Encoder P9 tren do thi tuong dong hanh vi theo ngay.

Do thi la k-NN cua feature hanh vi da chuan hoa, khong phai do thi user-PC/domain/recipient.
Vi vay node/edge khong giu raw identifier; no la detector end-of-day co dung peer cung ngay.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .co_ban import BoPhatHien
from .ngu_canh import NguCanhNgay


@dataclass
class _DoThi:
    nodes: np.ndarray
    edge_index: np.ndarray
    edge_weight: np.ndarray
    positive: np.ndarray
    negative: np.ndarray


class VGAE(BoPhatHien):
    """VGAE GCN 2 tang, inner-product decoder va node score tu edge BCE."""

    ten, ho, can_rank, can_ngu_canh = "vgae", "p9_do_thi", True, True

    def __init__(self, k: int = 10, hidden: int = 64, latent: int = 16, epochs: int = 80,
                 lr: float = 1e-3, kien_nhan: int = 10, seed: int = 20260810,
                 thiet_bi: str | None = None, ghi_log: bool = True):
        self.k, self.hidden, self.latent, self.epochs = int(k), int(hidden), int(latent), int(epochs)
        self.lr, self.kien_nhan, self.seed, self.thiet_bi, self.ghi_log = (
            float(lr), int(kien_nhan), int(seed), thiet_bi, bool(ghi_log))

    def sieu_tham_so(self) -> dict:
        return {"graph": "daily_symmetric_euclidean_knn", "k": self.k,
                "hidden": self.hidden, "latent": self.latent, "epochs": self.epochs,
                "lr": self.lr, "kien_nhan": self.kien_nhan, "seed": self.seed,
                "thiet_bi": getattr(self, "thiet_bi_", None),
                "epoch_dung": getattr(self, "epoch_dung_", None),
                "val_loss_tot_nhat": getattr(self, "val_tot_", None),
                "n_khong_du_peer_khi_cham": getattr(self, "n_khong_du_peer_", None),
                "score_fallback_khong_du_peer": getattr(self, "score_fallback_", None),
                "chinh_sach_khong_du_peer": "minimum_finite_score_no_alert"}

    @staticmethod
    def _sample_negative(adj: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
        ii, jj = np.triu_indices(n, k=1)
        can = np.column_stack([ii[~adj[ii, jj]], jj[~adj[ii, jj]]])
        if not len(can):
            return np.empty((0, 2), dtype="int64")
        take = min(int(adj[np.triu_indices(n, k=1)].sum()), len(can))
        return can[rng.choice(len(can), take, replace=False)].astype("int64")

    def _mot_do_thi(self, X: np.ndarray, nodes: np.ndarray, day) -> _DoThi | None:
        n = len(nodes)
        if n < 3:
            return None
        k = min(self.k, n - 1)
        xx = X[nodes]
        # Euclidean tren feature da robust-scale. Khong co self-loop trong adjacency kNN.
        dist = ((xx[:, None, :] - xx[None, :, :]) ** 2).sum(axis=2)
        np.fill_diagonal(dist, np.inf)
        nbr = np.argpartition(dist, kth=k - 1, axis=1)[:, :k]
        adj = np.zeros((n, n), dtype=bool)
        adj[np.arange(n)[:, None], nbr] = True
        adj |= adj.T
        pi, pj = np.where(np.triu(adj, k=1))
        positive = np.column_stack([pi, pj]).astype("int64")
        if not len(positive):
            return None
        stamp = int(pd.Timestamp(day).value // 86_400_000_000_000)
        negative = self._sample_negative(adj, n, np.random.default_rng(self.seed + stamp))

        # GCN normalized adjacency A+I, luu sparse edge list thay vi ma tran n*n.
        a = adj.astype("float32")
        np.fill_diagonal(a, 1.0)
        ei, ej = np.where(a > 0)
        deg = a.sum(axis=1)
        ew = 1.0 / np.sqrt(deg[ei] * deg[ej])
        return _DoThi(nodes=nodes.astype("int64"),
                      edge_index=np.vstack([ei, ej]).astype("int64"),
                      edge_weight=ew.astype("float32"), positive=positive,
                      negative=negative)

    def _do_thi_ngay(self, X: np.ndarray, ctx: NguCanhNgay,
                     cho_phep: set[str] | None = None) -> list[_DoThi]:
        ctx.kiem_tra(X)
        m = ctx.risk_mask.copy()
        if cho_phep is not None:
            m &= np.isin(ctx.user, list(cho_phep))
        base = pd.DataFrame({"day": pd.to_datetime(ctx.day), "pos": np.arange(len(ctx.user))})
        out: list[_DoThi] = []
        for day, g in base[m].groupby("day", sort=True):
            graph = self._mot_do_thi(np.asarray(X, dtype="float32"),
                                     g["pos"].to_numpy(dtype="int64"), day)
            if graph is not None:
                out.append(graph)
        return out

    def _dung_mang(self, p: int):
        import torch
        import torch.nn as nn

        class Mang(nn.Module):
            def __init__(s):
                super().__init__()
                s.g1 = nn.Linear(p, self.hidden)
                s.mu = nn.Linear(self.hidden, self.latent)
                s.logvar = nn.Linear(self.hidden, self.latent)

            @staticmethod
            def _prop(x, edge_index, edge_weight):
                a = torch.sparse_coo_tensor(edge_index, edge_weight,
                                            (len(x), len(x)), device=x.device,
                                            check_invariants=False).coalesce()
                return torch.sparse.mm(a, x)

            def forward(s, x, edge_index, edge_weight, sample: bool = True):
                h = torch.relu(s.g1(s._prop(x, edge_index, edge_weight)))
                h = s._prop(h, edge_index, edge_weight)
                mu, logvar = s.mu(h), s.logvar(h).clamp(-12, 8)
                z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar) if sample else mu
                return z, mu, logvar

        return Mang()

    @staticmethod
    def _edge_loss(z, edges, label: float):
        import torch.nn.functional as F
        if not len(edges):
            return z.new_zeros(0), z.new_zeros(0)
        i, j = edges[:, 0], edges[:, 1]
        logits = (z[i] * z[j]).sum(dim=1)
        labels = logits.new_full((len(logits),), label)
        return F.binary_cross_entropy_with_logits(logits, labels, reduction="none"), logits

    def _loss_graph(self, X: np.ndarray, g: _DoThi, sample: bool = True):
        import torch

        x = torch.from_numpy(X[g.nodes]).to(self.thiet_bi_)
        ei = torch.from_numpy(g.edge_index).to(self.thiet_bi_)
        ew = torch.from_numpy(g.edge_weight).to(self.thiet_bi_)
        z, mu, logvar = self.net_(x, ei, ew, sample=sample)
        p, _ = self._edge_loss(z, torch.from_numpy(g.positive).to(self.thiet_bi_), 1.0)
        n, _ = self._edge_loss(z, torch.from_numpy(g.negative).to(self.thiet_bi_), 0.0)
        bce = torch.cat([p, n]).mean() if len(p) + len(n) else z.new_tensor(0.0)
        kl = -0.5 * (1 + logvar - mu.square() - logvar.exp()).sum(dim=1).mean()
        return bce + kl / max(len(g.nodes), 1)

    def fit(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> "VGAE":
        import torch

        ngu_canh.kiem_tra(X)
        X = np.asarray(X, dtype="float32")
        uu = np.unique(ngu_canh.user[ngu_canh.risk_mask])
        assert len(uu) >= 2, "VGAE can it nhat hai user trong risk set"
        rng = np.random.default_rng(self.seed)
        n_val = min(max(1, int(np.ceil(len(uu) * .10))), len(uu) - 1)
        val_u = set(rng.choice(uu, n_val, replace=False).tolist())
        tr_u = set(uu) - val_u
        tr_graph = self._do_thi_ngay(X, ngu_canh, tr_u)
        va_graph = self._do_thi_ngay(X, ngu_canh, val_u)
        assert tr_graph, "khong tao duoc do thi train VGAE"
        if not va_graph:
            va_graph = tr_graph

        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(self.seed)
        self.thiet_bi_ = self.thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu")
        self.net_ = self._dung_mang(X.shape[1]).to(self.thiet_bi_)
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)
        if self.ghi_log:
            print(f"    VGAE seed={self.seed} | device={self.thiet_bi_} | "
                  f"train_graphs={len(tr_graph):,} | val_graphs={len(va_graph):,}", flush=True)
        best, wait, state = float("inf"), 0, None
        for ep in range(1, self.epochs + 1):
            self.net_.train()
            train_loss = []
            for ix in np.random.default_rng(self.seed + ep).permutation(len(tr_graph)):
                opt.zero_grad()
                loss = self._loss_graph(X, tr_graph[int(ix)], sample=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net_.parameters(), 5.0)
                opt.step()
                train_loss.append(loss.detach().item())
            self.net_.eval()
            with torch.no_grad():
                now = float(np.mean([float(self._loss_graph(X, g, sample=False)) for g in va_graph]))
            if now < best - 1e-5:
                best, wait = now, 0
                state = {k: v.detach().cpu().clone() for k, v in self.net_.state_dict().items()}
            else:
                wait += 1
            if self.ghi_log and (ep == 1 or ep % 5 == 0 or ep == self.epochs or
                                  wait >= self.kien_nhan):
                print(f"      epoch {ep:3}/{self.epochs} | train {np.mean(train_loss):.4f} "
                      f"| val {now:.4f} | best {best:.4f} | patience {wait}/{self.kien_nhan}",
                      flush=True)
            if wait >= self.kien_nhan:
                break
        assert state is not None
        self.net_.load_state_dict(state)
        self._p_, self.epoch_dung_, self.val_tot_ = X.shape[1], ep, float(best)
        return self

    def diem(self, X: np.ndarray, ngu_canh: NguCanhNgay) -> np.ndarray:
        import torch

        assert hasattr(self, "net_"), "phai fit VGAE truoc khi cham"
        ngu_canh.kiem_tra(X)
        X = np.asarray(X, dtype="float32")
        assert X.shape[1] == self._p_, "so feature khi cham khac luc fit"
        score, dem = np.full(len(X), np.nan), np.zeros(len(X), dtype="int64")
        self.net_.eval()
        with torch.no_grad():
            for g in self._do_thi_ngay(X, ngu_canh):
                x = torch.from_numpy(X[g.nodes]).to(self.thiet_bi_)
                ei = torch.from_numpy(g.edge_index).to(self.thiet_bi_)
                ew = torch.from_numpy(g.edge_weight).to(self.thiet_bi_)
                z, _, _ = self.net_(x, ei, ew, sample=False)
                local_sum = np.zeros(len(g.nodes), dtype="float64")
                local_n = np.zeros(len(g.nodes), dtype="int64")
                for edges, label in ((g.positive, 1.0), (g.negative, 0.0)):
                    loss, _ = self._edge_loss(z, torch.from_numpy(edges).to(self.thiet_bi_), label)
                    if not len(loss):
                        continue
                    value = loss.cpu().numpy()
                    for (i, j), v in zip(edges, value):
                        local_sum[i] += v; local_sum[j] += v
                        local_n[i] += 1; local_n[j] += 1
                ok = local_n > 0
                rows = g.nodes[ok]
                score[rows] = local_sum[ok] / local_n[ok]
                dem[rows] = local_n[ok]
        # A daily k-NN graph needs at least three eligible peers.  Such sparse
        # days have no graph evidence, hence must not raise an alert.  They do
        # still stay in the locked risk set for a fair evaluation: assign a
        # finite score immediately below the lowest graph-derived score instead
        # of silently dropping them or leaving NaN for the evaluator.
        risk = ngu_canh.risk_mask
        khong_du_peer = risk & ~np.isfinite(score)
        self.n_khong_du_peer_ = int(khong_du_peer.sum())
        self.score_fallback_ = None
        if self.n_khong_du_peer_:
            finite = score[np.isfinite(score)]
            assert len(finite), "VGAE khong tao duoc score graph de dat fallback"
            self.score_fallback_ = float(np.nextafter(np.min(finite), -np.inf))
            score[khong_du_peer] = self.score_fallback_
        self.so_canh_cham_ = dem
        return score.astype("float64")
