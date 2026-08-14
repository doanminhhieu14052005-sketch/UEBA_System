from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from dashboard.api.service import ArtifactService


def _result(precision: float = 0.2) -> dict:
    return {"n_dong": 3, "diem_tho": {"precision_at_k": {"k": 2, "ky_vong": precision}, "macro_recall": 0.5, "incident_recall": {"bat": 1, "tong": 2, "ty_le": 0.5}, "tai_van_hanh": {"k": 2, "canh_bao_moi_ngay": 1}, "tap_trung_canh_bao": {"top5_user_chiem_ty_le": 0.5}}}


def _write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")


def test_models_expose_pending_without_fake_metrics(tmp_path: Path) -> None:
    _write_json(tmp_path / "models/ket_qua/iforest__goc__c1__day_du.json", _result())
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    iforest = service.model("iforest")
    ocsvm = service.model("ocsvm")
    assert iforest["metric"]["precision_at_k"] == 0.2
    assert iforest["score_available"] is False
    assert ocsvm["status"] == "pending"
    assert ocsvm["metric"] is None


def test_legacy_copula_and_ecod_results_appear_without_score_exports(tmp_path: Path) -> None:
    _write_json(tmp_path / "models/ket_qua/copula__goc__c1__ca_nhan.json", _result(precision=0.25))
    _write_json(tmp_path / "models/ket_qua/ecod__goc__c1__day_du.json", _result(precision=0.14))
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    copula, ecod = service.model("copula"), service.model("ecod")
    assert copula["metric"]["precision_at_k"] == 0.25
    assert ecod["metric"]["precision_at_k"] == 0.14
    assert copula["status"] == ecod["status"] == "evaluated"
    assert not copula["score_available"] and not ecod["score_available"]


def test_vgae_with_result_is_marked_review_not_recommended(tmp_path: Path) -> None:
    result_path = tmp_path / "models/ket_qua/p9/vgae__dev__danh_gia.json"
    _write_json(result_path, _result(precision=0.0034))
    score_path = tmp_path / "models/ket_qua/p9/vgae__dev.parquet"
    score_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"user": ["U1"], "day": pd.to_datetime(["2010-01-01"]),
                  "tenure": [90], "tap": ["dev"], "score": [0.1]}).to_parquet(score_path, index=False)
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    vgae = service.model("vgae")
    assert vgae["status"] == "review"
    assert vgae["status_label"] == "Đã đánh giá — không đề xuất"
    assert "0.34%" in vgae["note"]


def test_alerts_are_paginated_and_do_not_include_labels(tmp_path: Path) -> None:
    score_dir = tmp_path / "data/ueba-dashboard/scores"
    score_dir.mkdir(parents=True)
    pd.DataFrame({"user": ["U1", "U2", "U3"], "day": pd.to_datetime(["2010-01-01", "2010-01-02", "2010-01-03"]), "tenure": [90, 91, 92], "tap": ["dev"] * 3, "score": [0.1, 0.9, 0.5], "y_event": [True, False, True]}).drop(columns="y_event").to_parquet(score_dir / "iforest__dev.parquet", index=False)
    _write_json(tmp_path / "models/ket_qua/iforest__goc__c1__day_du.json", _result())
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    response = service.alerts("iforest", page=1, page_size=1, user_query="U2")
    assert response["total"] == 1
    assert response["items"][0]["user"] == "U2"
    assert "y_event" not in response["items"][0]


def test_alert_id_round_trip() -> None:
    alert_id = ArtifactService._alert_id("lstm_vae", "AAE0190", pd.Timestamp("2010-05-11"))
    assert ArtifactService.decode_alert_id(alert_id) == ("lstm_vae", "AAE0190", "2010-05-11")


def test_missing_score_is_reported(tmp_path: Path) -> None:
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    with pytest.raises(FileNotFoundError):
        service.alerts("iforest")


def test_data_sources_expose_all_seven_cert_input_families(tmp_path: Path) -> None:
    raw = tmp_path / "data/CERT-r4.2/r4.2"
    (raw / "LDAP").mkdir(parents=True)
    (raw / "logon.csv").touch()
    service = ArtifactService(root=tmp_path, data_dir=tmp_path / "data/CERT-r4.2")
    sources = service.data_sources()
    assert [source["id"] for source in sources] == ["logon", "device", "file", "email", "http", "ldap", "psychometric"]
    assert sources[0]["raw_available"] is True
    assert sources[5]["raw_available"] is True
    assert sources[1]["raw_available"] is False
