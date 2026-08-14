"""Unit test khong can CERT store cho cach gop score DAGMM."""

from __future__ import annotations

import numpy as np

from models.aggregate_dagmm_p7 import aggregate_percentile_ranks
from models.run_dagmm_v2 import evaluate_standalone_gate, evaluate_uplift_gate


def test_dagmm_aggregate_dung_median_rank_khong_phai_trung_binh_metric():
    scores = [
        np.array([1.0, 2.0, 3.0, 4.0]),
        np.array([10.0, 20.0, 30.0, 40.0]),
        np.array([4.0, 3.0, 2.0, 1.0]),
    ]
    got = aggregate_percentile_ranks(scores)
    # Hai seed cung xep tang, mot seed dao nguoc: median giu thu tu da so.
    # Scale score goc khong duoc anh huong sau percentile-rank tung seed.
    assert np.allclose(got, [0.125, 0.375, 0.625, 0.875])


def test_dagmm_v2_standalone_gate_can_cung_dat_moi_chi_so():
    good = {"precision_at_k": .30, "incident_recall": 1.0,
            "macro_recall": .30, "onset_precision_at_k": .12}
    assert evaluate_standalone_gate(good)["passed"]
    good["onset_precision_at_k"] = .09
    assert not evaluate_standalone_gate(good)["passed"]


def test_dagmm_v2_uplift_khong_cho_doi_precision_lay_recall():
    base = {"precision_at_k": .25, "incident_recall": .95,
            "macro_recall": .30, "onset_precision_at_k": .10}
    trial = {**base, "precision_at_k": .27}
    assert evaluate_uplift_gate(base, trial)["passed"]
    trial["onset_precision_at_k"] = .09
    assert not evaluate_uplift_gate(base, trial)["passed"]
