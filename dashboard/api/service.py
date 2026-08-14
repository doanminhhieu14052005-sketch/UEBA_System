from __future__ import annotations

import base64
import json
import math
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .catalog import (
    DATA_SOURCE_SPECS,
    MODEL_BY_KEY,
    MODEL_SPECS,
    ModelSpec,
    p7_result_path,
    p9_result_path,
    p9_score_path,
)


ROOT = Path(__file__).resolve().parents[2]
COUNT_LABELS = {
    "n_logon_logon": "Số lần đăng nhập",
    "n_logon_logoff": "Số lần đăng xuất",
    "n_device_connect": "Kết nối thiết bị",
    "n_device_disconnect": "Ngắt thiết bị",
    "n_file": "Thao tác tệp",
    "n_email": "Email gửi/nhận",
    "email_bytes": "Dung lượng email",
    "n_attachments": "Tệp đính kèm",
    "n_email_external": "Email ngoài tổ chức",
    "n_http": "Sự kiện web",
    "n_domain": "Domain truy cập",
}


def _clean(value: Any) -> Any:
    """Turn pandas/numpy values into JSON values, including NaN -> null."""
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, (np.floating, float)):
        return float(value) if math.isfinite(float(value)) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()
    if pd.isna(value):
        return None
    return value


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _metric_payload(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not raw:
        return None
    score = raw.get("diem_tho", raw)
    precision = score.get("precision_at_k", {})
    incidents = score.get("incident_recall", {})
    concentration = score.get("tap_trung_canh_bao", {})
    load = score.get("tai_van_hanh", {})
    return _clean({
        "precision_at_k": precision.get("ky_vong"),
        "k": precision.get("k", load.get("k")),
        "macro_recall": score.get("macro_recall"),
        "incident_found": incidents.get("bat"),
        "incident_total": incidents.get("tong"),
        "incident_recall": incidents.get("ty_le"),
        "alerts_per_day": load.get("canh_bao_moi_ngay"),
        "top5_share": concentration.get("top5_user_chiem_ty_le"),
        "concentrated_role": concentration.get("role_tap_trung_nhat"),
        "role_lift": concentration.get("role_tap_trung_nhat_lift"),
        "n_observations": raw.get("n_o", raw.get("n_dong")),
        "updated_at": raw.get("created_at"),
    })


class ArtifactService:
    """Reads dashboard data without mutating research code or its result files."""

    def __init__(self, root: Path | None = None, data_dir: Path | None = None) -> None:
        self.root = Path(root or os.getenv("UEBA_DASHBOARD_ROOT", ROOT)).resolve()
        self.data_dir = Path(data_dir or os.getenv("UEBA_DATA_DIR", self.root / "data" / "CERT-r4.2")).resolve()
        # Keep dashboard-generated data beside the local CERT folder, not inside
        # it. This matches `data/ueba-dashboard/` and remains covered by `/data/`.
        dashboard_dir = os.getenv("UEBA_DASHBOARD_DATA")
        self.dashboard_data = Path(dashboard_dir).resolve() if dashboard_dir else self.root / "data" / "ueba-dashboard"
        self._panel_cache: pd.DataFrame | None = None
        self._panel_stats: dict[str, tuple[float, float]] | None = None

    @property
    def panel_path(self) -> Path:
        return self.data_dir / "parquet" / "panel_full.parquet"

    def export_score_path(self, model: str) -> Path:
        return self.dashboard_data / "scores" / f"{model}__dev.parquet"

    def evaluation_path(self, model: str) -> Path:
        return self.dashboard_data / "evaluations" / f"{model}__dev__danh_gia.json"

    def data_sources(self) -> list[dict[str, Any]]:
        """Describe the seven original CERT input families and local artefacts.

        The dashboard reads a small, pre-existing selection summary when it is
        present.  It never scans or loads the large raw HTTP CSV just to render
        this report table.
        """
        summary = _load_json(self.root / "dataset_selection" / "cert_r42_summary.json") or {}
        rows_by_file = {
            str(row.get("file", "")).split("/")[0]: row
            for row in summary.get("files", [])
            if isinstance(row, dict)
        }
        raw_root = self.data_dir / "r4.2"
        sources = []
        for spec in DATA_SOURCE_SPECS:
            summary_key = "LDAP" if spec.key == "ldap" else spec.raw_relative
            row = rows_by_file.get(summary_key, {})
            parquet_available = (self.data_dir / "parquet" / spec.parquet_relative).exists()
            sources.append({
                "id": spec.key,
                "name": spec.name,
                "raw_label": spec.raw_label,
                "description": spec.description,
                "usage": spec.usage,
                "raw_available": (raw_root / spec.raw_relative).exists(),
                "parquet_available": parquet_available,
                "rows": row.get("dong"),
                "size_mb": row.get("MB"),
            })
        return _clean(sources)

    def _raw_result(self, spec: ModelSpec) -> tuple[dict[str, Any] | None, str | None]:
        override = self.evaluation_path(spec.key)
        if override.exists():
            return _load_json(override), str(override.relative_to(self.root))
        source = p7_result_path(self.root, spec) if spec.p7_result else p9_result_path(self.root, spec)
        return (_load_json(source), str(source.relative_to(self.root))) if source else (None, None)

    def _score_path(self, spec: ModelSpec) -> Path | None:
        if spec.p7_result:
            return self.export_score_path(spec.key)
        return p9_score_path(self.root, spec)

    def model(self, model: str) -> dict[str, Any]:
        if model not in MODEL_BY_KEY:
            raise KeyError(model)
        spec = MODEL_BY_KEY[model]
        raw, result_source = self._raw_result(spec)
        score_path = self._score_path(spec)
        score_available = bool(score_path and score_path.exists())
        metric = _metric_payload(raw)
        if spec.key == "dagmm" and raw is None:
            status, status_label = "pending", "Đã train từng seed — chờ aggregate"
            note = ("Đã có các lần chạy P7 riêng lẻ; dashboard chỉ hiển thị metric sau khi "
                    "aggregate percentile-rank của đủ 5 seed để tránh dùng kết quả một seed.")
        elif raw is None:
            status, status_label, note = "pending", "Chờ train", "Chưa có artefact train/evaluate nên không hiển thị metric."
        elif spec.key == "vgae" and metric:
            k = metric.get("k") or "K"
            precision = (metric.get("precision_at_k") or 0) * 100
            status, status_label = "review", "Đã đánh giá — không đề xuất"
            note = f"Precision@{k} development là {precision:.2f}%; giữ để so sánh, không đề xuất vận hành."
        elif spec.key == "stl" and metric and (metric.get("precision_at_k") or 0) < 0.02:
            status, status_label, note = "review", "Đã đánh giá — không đề xuất", "Kết quả development hiện thấp; giữ lại như baseline mùa vụ."
        elif not score_available:
            status, status_label, note = "evaluated", "Đã đánh giá — cần export score", "Metric có thật, nhưng chưa export danh sách alert cho dashboard."
        else:
            status, status_label, note = "ready", "Đã đánh giá", "Có metric và score thật trên development."
        return _clean({
            "id": spec.key,
            "name": spec.name,
            "family": spec.family,
            "phase": spec.phase,
            "description": spec.description,
            "signal": spec.signal,
            "recommendation": spec.recommendation,
            "status": status,
            "status_label": status_label,
            "note": note,
            "metric": metric,
            "score_available": score_available,
            "can_evaluate": bool(raw and score_available),
            "result_source": result_source,
        })

    def models(self) -> list[dict[str, Any]]:
        return [self.model(spec.key) for spec in MODEL_SPECS]

    def _read_scores(self, model: str) -> pd.DataFrame:
        spec = MODEL_BY_KEY[model]
        path = self._score_path(spec)
        if not path or not path.exists():
            raise FileNotFoundError(f"Chưa có score artifact cho {model}.")
        frame = pd.read_parquet(path, columns=["user", "day", "tenure", "tap", "score"])
        frame["day"] = pd.to_datetime(frame["day"])
        frame["score"] = pd.to_numeric(frame["score"], errors="coerce")
        frame = frame.dropna(subset=["score"]).copy()
        frame["score_norm"] = frame["score"].rank(method="average", pct=True)
        return frame

    @staticmethod
    def _alert_id(model: str, user: str, day: pd.Timestamp) -> str:
        text = f"{model}|{user}|{day.date().isoformat()}".encode("utf-8")
        return base64.urlsafe_b64encode(text).decode("ascii").rstrip("=")

    @staticmethod
    def decode_alert_id(alert_id: str) -> tuple[str, str, str]:
        padded = alert_id + "=" * (-len(alert_id) % 4)
        model, user, day = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8").split("|", 2)
        if model not in MODEL_BY_KEY:
            raise ValueError("Model không hợp lệ")
        return model, user, day

    def _alert_frame(self, model: str) -> pd.DataFrame:
        frame = self._read_scores(model).sort_values("score", ascending=False, kind="stable")
        metric = self.model(model).get("metric") or {}
        k = int(metric.get("k") or 581)
        alerts = frame.head(k).copy()
        alerts["severity"] = np.select(
            [alerts["score_norm"] >= 0.999, alerts["score_norm"] >= 0.99, alerts["score_norm"] >= 0.97],
            ["Nghiêm trọng", "Cao", "Trung bình"], default="Thấp",
        )
        alerts["model"] = model
        alerts["id"] = [self._alert_id(model, user, day) for user, day in zip(alerts["user"], alerts["day"])]
        return alerts

    def alerts(self, model: str, page: int = 1, page_size: int = 20, user_query: str | None = None,
               severity: str | None = None, start: str | None = None, end: str | None = None) -> dict[str, Any]:
        if model not in MODEL_BY_KEY:
            raise KeyError(model)
        page = max(1, int(page))
        page_size = min(max(1, int(page_size)), 100)
        frame = self._alert_frame(model)
        if user_query:
            frame = frame[frame["user"].astype(str).str.contains(user_query.strip(), case=False, regex=False)]
        if severity:
            frame = frame[frame["severity"] == severity]
        if start:
            frame = frame[frame["day"] >= pd.Timestamp(start)]
        if end:
            frame = frame[frame["day"] <= pd.Timestamp(end)]
        total = len(frame)
        chunk = frame.iloc[(page - 1) * page_size: page * page_size]
        items = [{
            "id": row.id, "model": row.model, "user": row.user, "day": row.day,
            "score": row.score, "score_norm": row.score_norm, "severity": row.severity,
        } for row in chunk.itertuples(index=False)]
        return _clean({"items": items, "total": total, "page": page, "page_size": page_size, "model": model})

    def _panel(self) -> pd.DataFrame:
        if self._panel_cache is None:
            columns = ["user", "day", *COUNT_LABELS]
            if not self.panel_path.exists():
                raise FileNotFoundError(f"Thiếu {self.panel_path}")
            self._panel_cache = pd.read_parquet(self.panel_path, columns=columns)
            self._panel_cache["day"] = pd.to_datetime(self._panel_cache["day"])
        return self._panel_cache

    def _deviation_features(self, user: str, day: str) -> list[dict[str, Any]]:
        panel = self._panel()
        row = panel[(panel["user"] == user) & (panel["day"] == pd.Timestamp(day))]
        if row.empty:
            return []
        if self._panel_stats is None:
            self._panel_stats = {}
            for column in COUNT_LABELS:
                values = pd.to_numeric(panel[column], errors="coerce").fillna(0.0)
                median = float(values.median())
                iqr = max(float(values.quantile(0.75) - values.quantile(0.25)), 1.0)
                self._panel_stats[column] = (median, iqr)
        current = row.iloc[0]
        result = []
        for column, label in COUNT_LABELS.items():
            value = float(current[column] if pd.notna(current[column]) else 0.0)
            median, iqr = self._panel_stats[column]
            z = (value - median) / iqr
            result.append({"feature": label, "value": value, "median": median, "deviation": z})
        return _clean(sorted(result, key=lambda item: abs(item["deviation"]), reverse=True)[:5])

    def alert_detail(self, alert_id: str) -> dict[str, Any]:
        model, user, day = self.decode_alert_id(alert_id)
        frame = self._alert_frame(model)
        row = frame[(frame["user"] == user) & (frame["day"] == pd.Timestamp(day))]
        if row.empty:
            raise KeyError(alert_id)
        alert = row.iloc[0]
        return _clean({
            "id": alert_id, "model": model, "model_name": MODEL_BY_KEY[model].name,
            "user": user, "day": alert.day, "score": alert.score, "score_norm": alert.score_norm,
            "severity": alert.severity, "top_deviations": self._deviation_features(user, day),
            "note": "Các dấu hiệu là độ lệch so với phân bố CERT development, không phải kết luận điều tra.",
        })

    def overview(self) -> dict[str, Any]:
        models = self.models()
        ready = [model for model in models if model["metric"]]
        featured = next((model for model in models if model["id"] == "lstm_vae"), ready[0] if ready else None)
        timeline: list[dict[str, Any]] = []
        top_alert = None
        if featured and featured["score_available"]:
            try:
                alerts = self._alert_frame(featured["id"])
                timeline = [{"day": day, "alerts": int(count)} for day, count in alerts.groupby(alerts["day"].dt.date).size().items()]
                timeline.sort(key=lambda item: item["day"])
                if not alerts.empty:
                    row = alerts.iloc[0]
                    top_alert = {"id": row.id, "user": row.user, "day": row.day, "score_norm": row.score_norm, "severity": row.severity}
            except FileNotFoundError:
                pass
        metric = featured.get("metric") if featured else None
        return _clean({
            "environment": "Development / CERT r4.2",
            "total_algorithms": len(models),
            "evaluated_algorithms": len(ready),
            "pending_algorithms": len([model for model in models if model["status"] == "pending"]),
            "alert_budget": metric.get("k") if metric else None,
            "featured_model": featured,
            "top_alert": top_alert,
            "timeline": timeline,
            "pipeline": [
                {"label": "Log CERT", "state": "Sẵn sàng"},
                {"label": "Feature user-ngày", "state": "Sẵn sàng"},
                {"label": "Chấm điểm", "state": "Development"},
                {"label": "Analyst triage", "state": "Demo"},
            ],
        })

    def evaluate_p7(self, model: str) -> dict[str, Any]:
        """Re-evaluate exported scores without invoking the P7 training CLI."""
        if model not in {"iforest", "lof", "vae", "copula", "ecod"}:
            raise ValueError("Chỉ model P7 đã export score mới có thể đánh giá lại.")
        scores = self._read_scores(model)
        from models.evaluate_p9 import cau_hinh_ldap_local, risk_set_tu_panel
        from ueba.danh_gia import bang_day_du
        from ueba.models.co_ban import dau_van_tay

        full = risk_set_tu_panel(self.panel_path, "dev")
        cau_hinh_ldap_local(self.data_dir)
        merged = full.merge(scores[["user", "day", "score"]], on=["user", "day"], how="inner", validate="one_to_one")
        result = {
            "phase": "DASHBOARD", "model": model, "tap": "dev", "n_o": int(len(merged)),
            "diem_md5": dau_van_tay(merged["score"].to_numpy()),
            "diem_tho": bang_day_du(merged, merged["score"].to_numpy(), boot=True),
            "created_at": datetime.now().astimezone().isoformat(),
            "ghi_chu": "Danh gia lai tu score P7 export cho dashboard; khong goi train.py.",
        }
        target = self.evaluation_path(model)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(_clean(result), ensure_ascii=False, indent=2), encoding="utf-8")
        return _clean(result)
