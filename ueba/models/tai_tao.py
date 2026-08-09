"""tai_tao.py — ho tai tao: PCA-recon va VAE. CAP NAY LA MOT PHEP DO.

    PCA  chieu tuyen tinh 17 chieu, sai so tai tao
    VAE  chieu PHI TUYEN 16 chieu, xac suat tai tao

  -> VAE >> PCA  : phi tuyen dang gia, dau tu tiep vao ho deep
  -> VAE ~= PCA  : phai NOI THANG trong bao cao rang VAE khong hon mot phep chieu tuyen
                   tinh 17 chieu. Khong duoc bao cao VAE mot minh roi de nguoi doc tu suy
                   rang con so do den tu suc manh cua mang neural.

Con so 17 khong phai chon bua: SVD tren ma tran dev cho **17 PC dat 90% phuong sai**, va
effective dimension `1/sum(lambda^2)` = **10,83**. Latent 16 cua VAE lay tu do.

⚠️ VAE KHONG duoc dung loss MSE tran. MSE tren ma tran nay thua huong dung benh
   98,4%/1,6%: 59 cot robust-z se ap dao gradient va VAE se hoc tai tao chung roi bo qua 29
   cot nhi phan/thu hang — trong do co `phan_vi_n_http`, cot ma audit R2 do duoc lift
   9,60x. Nen dung **Gaussian NLL voi log-variance HOC DUOC theo tung cot**: mo hinh tu hoc
   cot nao on dinh, va sai so duoc chia cho do lech chuan cua chinh cot do.
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA

from .co_ban import BoPhatHien


class PCARecon(BoPhatHien):
    """Sai so tai tao sau khi chieu xuong `n_pc` thanh phan chinh.

    Doi chung TUYEN TINH trung thuc cho VAE. Re den muc khong co ly do gi de bo qua (0,1 s).
    """

    ten, ho, can_rank = "pca", "tai_tao", True

    def __init__(self, n_pc: int = 17, seed: int = 20260805):
        self.n_pc, self.seed = int(n_pc), int(seed)

    def sieu_tham_so(self) -> dict:
        return {"n_components_yeu_cau": self.n_pc,
                "n_components_dung": getattr(self, "n_pc_", self.n_pc),
                "seed": self.seed}

    def fit(self, X: np.ndarray) -> "PCARecon":
        # 17 la con so cua ma tran 88 cot. Tren nhanh dac trung hep hon (hoac tren du lieu
        # tong hop cua test) so cot co the < 17 -> sklearn nem ValueError. Cat bot va GHI
        # LAI so thuc dung, khong im lang.
        self.n_pc_ = min(self.n_pc, *X.shape)
        self.m_ = PCA(n_components=self.n_pc_, random_state=self.seed).fit(X)
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype="float64")
        return ((X - self.m_.inverse_transform(self.m_.transform(X))) ** 2).sum(1)


class VAE(BoPhatHien):
    """Variational Autoencoder, diem = **reconstruction probability** (An & Cho 2015).

    Kien truc  88 -> 64 -> 32 -> latent 16 -> 32 -> 64 -> 88, GELU.
    Loss       Gaussian NLL, log-variance hoc duoc THEO TUNG COT (xem canh bao dau tep)
               + beta * KL. `--beta` cho beta-VAE, mac dinh 1,0.
    Diem       -E_q[log p(x|z)] uoc luong Monte-Carlo L mau. Khac voi "MSE tai tao": no
               tinh den do KHONG CHAC CHAN cua ban ma hoa, nen mot diem nam o vung ma hoa
               mo ho khong bi cham diem cao chi vi tai tao lech.

    ⚠️ Early stopping tach theo **USER**, khong theo dong. Tach theo dong se cho cac ngay
       khac nhau cua CUNG mot nguoi nam ca o train lan valid — dung loai ro ri persona ma
       ca hop dong do luong (§R3, split theo user) sinh ra de chan. Ap dung o day vi ly do
       y het, chi khac quy mo.
    """

    ten, ho, can_rank = "vae", "tai_tao", True

    def __init__(self, latent: int = 16, epochs: int = 200, batch: int = 1024,
                 lr: float = 1e-3, beta: float = 1.0, L: int = 16,
                 kien_nhan: int = 20, seed: int = 20260805, thiet_bi: str | None = None):
        self.latent, self.epochs, self.batch = int(latent), int(epochs), int(batch)
        self.lr, self.beta, self.L = float(lr), float(beta), int(L)
        self.kien_nhan, self.seed = int(kien_nhan), int(seed)
        self.thiet_bi = thiet_bi

    def sieu_tham_so(self) -> dict:
        return {"latent": self.latent, "epochs": self.epochs, "batch": self.batch,
                "lr": self.lr, "beta": self.beta, "L_monte_carlo": self.L,
                "kien_nhan": self.kien_nhan, "seed": self.seed,
                "epoch_dung": getattr(self, "epoch_dung_", None),
                "val_loss_tot_nhat": getattr(self, "val_tot_", None)}

    # ------------------------------------------------------------------ mang
    def _dung_mang(self, p: int):
        import torch.nn as nn

        class Mang(nn.Module):
            def __init__(s, p, d):
                super().__init__()
                s.enc = nn.Sequential(nn.Linear(p, 64), nn.GELU(),
                                      nn.Linear(64, 32), nn.GELU())
                s.mu, s.logvar = nn.Linear(32, d), nn.Linear(32, d)
                s.dec = nn.Sequential(nn.Linear(d, 32), nn.GELU(),
                                      nn.Linear(32, 64), nn.GELU(), nn.Linear(64, p))
                # ⚠️ log-variance RIENG TUNG COT, hoc duoc — thay cho MSE tran
                s.logvar_x = nn.Parameter(np.log(1.0) * torch.ones(p))

            def forward(s, x):
                h = s.enc(x)
                return s.mu(h), s.logvar(h)

        import torch
        return Mang(p, self.latent)

    def fit(self, X: np.ndarray, user: np.ndarray | None = None) -> "VAE":
        import torch
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        dev = self.thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu")
        self.thiet_bi_ = dev
        X = np.asarray(X, dtype="float32")
        n, p = X.shape

        # --- tach valid THEO USER (xem docstring). Khong co `user` -> canh bao va tach dong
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
                xb = Xtr[perm[b:b + self.batch]]
                opt.zero_grad()
                loss = self._elbo(xb).mean()
                loss.backward()
                opt.step()
            self.net_.eval()
            with torch.no_grad():
                va = float(self._elbo(Xva).mean())
            if va < tot - 1e-5:
                tot, dem = va, 0
                trang_thai = {k: v.detach().clone() for k, v in self.net_.state_dict().items()}
            else:
                dem += 1
            if self.ghi_log and (ep % 10 == 0 or ep == 1):
                print(f"    epoch {ep:4}/{self.epochs}  val_ELBO {va:10.4f}"
                      f"   tot {tot:10.4f}   kien_nhan {dem}/{self.kien_nhan}", flush=True)
            if dem >= self.kien_nhan:
                break
        if trang_thai:
            self.net_.load_state_dict(trang_thai)
        self.epoch_dung_, self.val_tot_ = ep, tot
        return self

    ghi_log = True

    def _elbo(self, x):
        import torch
        mu, logvar = self.net_(x)
        z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
        xh = self.net_.dec(z)
        lv = self.net_.logvar_x.clamp(-8, 8)
        nll = 0.5 * (lv + (x - xh) ** 2 / torch.exp(lv)).sum(1)
        kl = -0.5 * (1 + logvar - mu ** 2 - logvar.exp()).sum(1)
        return nll + self.beta * kl

    def diem(self, X: np.ndarray) -> np.ndarray:
        import torch
        self.net_.eval()
        X = torch.from_numpy(np.asarray(X, dtype="float32")).to(self.thiet_bi_)
        out = []
        with torch.no_grad():
            for b in range(0, len(X), 8192):
                xb = X[b:b + 8192]
                mu, logvar = self.net_(xb)
                lv = self.net_.logvar_x.clamp(-8, 8)
                acc = torch.zeros(len(xb), device=xb.device)
                for _ in range(self.L):        # Monte-Carlo reconstruction probability
                    z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
                    xh = self.net_.dec(z)
                    acc += 0.5 * (lv + (xb - xh) ** 2 / torch.exp(lv)).sum(1)
                out.append((acc / self.L).cpu().numpy())
        return np.concatenate(out).astype("float64")


# `torch` duoc nap tre trong tung ham de `--list` va cac mo hinh khac chay duoc ngay ca khi
# khong co GPU/torch; nhung `_dung_mang` tham chieu `torch` o thoi diem dinh nghia lop nen
# phai co san o pham vi module khi VAE thuc su duoc dung.
try:                                    # noqa: SIM105
    import torch                        # noqa: F401
except ImportError:                     # pragma: no cover
    pass
