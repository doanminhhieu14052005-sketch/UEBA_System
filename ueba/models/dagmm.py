"""dagmm.py — Deep Autoencoding Gaussian Mixture Model (DAGMM).

Tham chieu:
  Bo Zong et al., "Deep Autoencoding Gaussian Mixture Model for Unsupervised Anomaly Detection", ICLR 2018.
  docs/DAGMM-MODEL-PLAN.md — cau hinh dang ky truoc P9.

Kien truc:
  - Encoder/Decoder: Nen vector hanh vi x (p cot) -> z (latent 4 chieu) -> x_hat.
  - Features tai tao:
      e_euclid = ||x - x_hat||_2 / (||x||_2 + eps)
      e_cosine = (x . x_hat) / (||x||_2 * ||x_hat||_2 + eps)
  - Estimation Network: u = [z, e_euclid, e_cosine] (6 chieu) -> MLP 6 -> 16 -> 4 -> Softmax -> GMM responsibility gamma.
  - GMM Parameter Estimation & Sample Energy Scoring:
      Diem = Energy(u) = -log sum_k (phi_k * N(u; mu_k, cov_k)).
      Diem CAO = BAT THUONG HON.
"""

from __future__ import annotations

import numpy as np

from .co_ban import BoPhatHien


class DAGMM(BoPhatHien):
    """Deep Autoencoding Gaussian Mixture Model (DAGMM).

    Diem = Sample Energy duoi mo hinh Gaussian Mixture tren [z, e_euclid, e_cosine].
    Diem cao = rui ro/bat thuong hon.
    """

    ten, ho, can_rank = "dagmm", "tai_tao", True

    def __init__(
        self,
        latent: int = 4,
        n_gmm: int = 4,
        epochs: int = 80,
        batch: int = 512,
        lr: float = 1e-3,
        lambda_energy: float = 0.1,
        lambda_cov: float = 0.005,
        ridge: float = 1e-6,
        kien_nhan: int = 10,
        seed: int = 20260810,
        thiet_bi: str | None = None,
        hidden: tuple[int, int] | None = None,
        dropout_est: float = 0.0,
    ):
        self.latent = int(latent)
        self.n_gmm = int(n_gmm)
        self.epochs = int(epochs)
        self.batch = int(batch)
        self.lr = float(lr)
        self.lambda_energy = float(lambda_energy)
        self.lambda_cov = float(lambda_cov)
        self.ridge = float(ridge)
        self.kien_nhan = int(kien_nhan)
        self.seed = int(seed)
        self.thiet_bi = thiet_bi
        self.hidden = tuple(int(x) for x in hidden) if hidden is not None else None
        self.dropout_est = float(dropout_est)
        if self.hidden is not None:
            assert len(self.hidden) == 2 and min(self.hidden) >= self.latent
        assert 0.0 <= self.dropout_est < 1.0

    def sieu_tham_so(self) -> dict:
        return {
            "latent": self.latent,
            "n_gmm": self.n_gmm,
            "epochs": self.epochs,
            "batch": self.batch,
            "lr": self.lr,
            "lambda_energy": self.lambda_energy,
            "lambda_cov": self.lambda_cov,
            "ridge": self.ridge,
            "kien_nhan": self.kien_nhan,
            "seed": self.seed,
            "hidden": list(self.hidden) if self.hidden is not None else None,
            "dropout_est": self.dropout_est,
            "epoch_dung": getattr(self, "epoch_dung_", None),
            "val_loss_tot_nhat": getattr(self, "val_tot_", None),
        }

    ghi_log = True

    def _dung_mang(self, p: int):
        import torch
        import torch.nn as nn

        h1, h2 = self.hidden or (48 if p >= 48 else max(16, p), 16)
        dropout_est = self.dropout_est

        class DAGMMNet(nn.Module):
            def __init__(s, p: int, latent: int, n_gmm: int):
                super().__init__()
                s.enc = nn.Sequential(
                    nn.Linear(p, h1),
                    nn.ReLU(),
                    nn.Linear(h1, h2),
                    nn.ReLU(),
                    nn.Linear(h2, latent),
                )
                s.dec = nn.Sequential(
                    nn.Linear(latent, h2),
                    nn.ReLU(),
                    nn.Linear(h2, h1),
                    nn.ReLU(),
                    nn.Linear(h1, p),
                )
                dim_u = latent + 2
                s.est = nn.Sequential(
                    nn.Linear(dim_u, 16),
                    nn.ReLU(),
                    nn.Dropout(dropout_est),
                    nn.Linear(16, n_gmm),
                    nn.Softmax(dim=-1),
                )

            def compute_u(s, x, x_hat, z):
                eps = 1e-7
                diff = x - x_hat
                norm_diff = torch.norm(diff, p=2, dim=1, keepdim=True)
                norm_x = torch.norm(x, p=2, dim=1, keepdim=True)
                e_euclid = norm_diff / (norm_x + eps)

                dot = torch.sum(x * x_hat, dim=1, keepdim=True)
                norm_hat = torch.norm(x_hat, p=2, dim=1, keepdim=True)
                e_cosine = dot / (norm_x * norm_hat + eps)

                return torch.cat([z, e_euclid, e_cosine], dim=1)

            def forward(s, x):
                z = s.enc(x)
                x_hat = s.dec(z)
                u = s.compute_u(x, x_hat, z)
                gamma = s.est(u)
                return x_hat, z, u, gamma

        return DAGMMNet(p, self.latent, self.n_gmm)

    def _tinh_gmm_parameters(self, u, gamma):
        import torch

        N, D = u.shape
        gamma_sum = torch.sum(gamma, dim=0) + 1e-12
        phi = gamma_sum / N

        mu = torch.matmul(gamma.t(), u) / gamma_sum.unsqueeze(1)

        diff = u.unsqueeze(1) - mu.unsqueeze(0)  # (N, K, D)
        gamma_expanded = gamma.unsqueeze(-1).unsqueeze(-1)  # (N, K, 1, 1)
        cov = torch.sum(
            gamma_expanded * torch.matmul(diff.unsqueeze(-1), diff.unsqueeze(-2)),
            dim=0,
        ) / gamma_sum.unsqueeze(1).unsqueeze(2)

        eye = torch.eye(D, device=u.device).unsqueeze(0)
        cov = cov + self.ridge * eye

        return phi, mu, cov

    def _tinh_energy(self, u, phi, mu, cov):
        import torch

        N, D = u.shape

        diff = u.unsqueeze(1) - mu.unsqueeze(0)  # (N, K, D)

        sign, log_det = torch.linalg.slogdet(cov)
        if torch.any(sign <= 0) or torch.any(torch.isnan(log_det)):
            return torch.full((N,), float("nan"), device=u.device)

        cov_inv = torch.linalg.pinv(cov)

        mahalanobis = torch.sum(
            torch.matmul(diff.unsqueeze(-2), cov_inv.unsqueeze(0)).squeeze(-2) * diff,
            dim=-1,
        )

        log_phi = torch.log(phi + 1e-12)
        log_prob = (
            log_phi.unsqueeze(0)
            - 0.5 * D * np.log(2.0 * np.pi)
            - 0.5 * log_det.unsqueeze(0)
            - 0.5 * mahalanobis
        )
        energy = -torch.logsumexp(log_prob, dim=-1)
        return energy

    def fit(self, X: np.ndarray, user: np.ndarray | None = None) -> DAGMM:
        import torch

        torch.manual_seed(self.seed)
        np.random.seed(self.seed)

        dev = self.thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu")
        self.thiet_bi_ = dev

        X = np.asarray(X, dtype="float32")
        n, p = X.shape

        if user is None:
            self.tach_theo_user_ = False
            idx = np.random.default_rng(self.seed).permutation(n)
            cat = int(n * 0.9)
            i_tr, i_va = idx[:cat], idx[cat:]
        else:
            self.tach_theo_user_ = True
            uu = np.unique(user)
            rng = np.random.default_rng(self.seed)
            va_u = set(rng.choice(uu, max(1, int(len(uu) * 0.1)), replace=False).tolist())
            mask = np.array([u in va_u for u in user])
            i_tr, i_va = np.where(~mask)[0], np.where(mask)[0]

        self.net_ = self._dung_mang(p).to(dev)
        opt = torch.optim.Adam(self.net_.parameters(), lr=self.lr)

        Xtr = torch.from_numpy(X[i_tr]).to(dev)
        Xva = torch.from_numpy(X[i_va]).to(dev)

        tot, dem, trang_thai = float("inf"), 0, None

        for ep in range(1, self.epochs + 1):
            self.net_.train()
            perm = torch.randperm(len(Xtr), device=dev)
            for b in range(0, len(Xtr), self.batch):
                xb = Xtr[perm[b : b + self.batch]]
                opt.zero_grad()
                x_hat, z, u, gamma = self.net_(xb)

                rec_loss = torch.mean(torch.sum((xb - x_hat) ** 2, dim=1))
                phi, mu, cov = self._tinh_gmm_parameters(u, gamma)
                energy = self._tinh_energy(u, phi, mu, cov)

                if torch.any(torch.isnan(energy)):
                    loss = rec_loss
                else:
                    sample_energy = torch.mean(energy)
                    diag_cov = torch.diagonal(cov, dim1=-2, dim2=-1)
                    cov_penalty = torch.sum(1.0 / (diag_cov + 1e-12))
                    loss = rec_loss + self.lambda_energy * sample_energy + self.lambda_cov * cov_penalty

                loss.backward()
                opt.step()

            self.net_.eval()
            with torch.no_grad():
                x_hat_v, z_v, u_v, gamma_v = self.net_(Xva)
                rec_v = torch.mean(torch.sum((Xva - x_hat_v) ** 2, dim=1))
                phi_v, mu_v, cov_v = self._tinh_gmm_parameters(u_v, gamma_v)
                energy_v = self._tinh_energy(u_v, phi_v, mu_v, cov_v)
                if torch.any(torch.isnan(energy_v)):
                    va = float(rec_v)
                else:
                    va = float(rec_v + self.lambda_energy * torch.mean(energy_v))

            if va < tot - 1e-5:
                tot, dem = va, 0
                trang_thai = {k: v.detach().clone() for k, v in self.net_.state_dict().items()}
            else:
                dem += 1

            if self.ghi_log and (ep % 10 == 0 or ep == 1):
                print(
                    f"    epoch {ep:4}/{self.epochs}  val_loss {va:10.4f}"
                    f"   tot {tot:10.4f}   kien_nhan {dem}/{self.kien_nhan}",
                    flush=True,
                )

            if dem >= self.kien_nhan:
                break

        if trang_thai:
            self.net_.load_state_dict(trang_thai)

        self.epoch_dung_, self.val_tot_ = ep, tot

        self.net_.eval()
        with torch.no_grad():
            u_list, gamma_list = [], []
            X_tensor = torch.from_numpy(X).to(dev)
            for b in range(0, len(X_tensor), 8192):
                xb = X_tensor[b : b + 8192]
                x_hat, z, u, gamma = self.net_(xb)
                u_list.append(u)
                gamma_list.append(gamma)
            u_all = torch.cat(u_list, dim=0)
            gamma_all = torch.cat(gamma_list, dim=0)
            self.phi_, self.mu_, self.cov_ = self._tinh_gmm_parameters(u_all, gamma_all)

        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        import torch

        self.net_.eval()
        X_tensor = torch.from_numpy(np.asarray(X, dtype="float32")).to(self.thiet_bi_)
        out = []

        with torch.no_grad():
            for b in range(0, len(X_tensor), 8192):
                xb = X_tensor[b : b + 8192]
                x_hat, z, u, gamma = self.net_(xb)
                energy = self._tinh_energy(u, self.phi_, self.mu_, self.cov_)
                out.append(energy.cpu().numpy())

        diem_out = np.concatenate(out).astype("float64")
        if not np.all(np.isfinite(diem_out)):
            raise ValueError("DAGMM score chua gia tri khong huu han (NaN/Inf)")

        return diem_out


try:
    import torch  # noqa: F401
except ImportError:
    pass
