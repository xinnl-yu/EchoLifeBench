"""Golden-value tests for aggregate metrics."""

import statistics

import pytest

from echolifebench.api import _average_metrics
from echolifebench.metrics import (
    classification_metrics,
    cluster_bootstrap,
    derive_bootstrap_seed,
)


def test_multiclass_metrics_match_hand_calculation():
    records = [
        {"reference_class": "A", "prediction_class": "A"},
        {"reference_class": "A", "prediction_class": "B"},
        {"reference_class": "B", "prediction_class": "B"},
        {"reference_class": "B", "prediction_class": None},
    ]
    result = classification_metrics(records, labels=["A", "B"])
    assert result["balanced_accuracy"] == pytest.approx(0.5)
    assert result["macro_f1"] == pytest.approx(7 / 12)
    assert result["mcc"] == pytest.approx(1 / (20**0.5))


def test_cluster_bootstrap_is_reproducible():
    records = [
        {"cluster": "a", "value": 0.0},
        {"cluster": "b", "value": 1.0},
        {"cluster": "c", "value": 2.0},
    ]

    def mean_value(sample):
        return statistics.fmean(record["value"] for record in sample)

    context = ("model-a", "task-a", "mean")
    first = cluster_bootstrap(records, mean_value, n_boot=200, seed_context=context)
    second = cluster_bootstrap(records, mean_value, n_boot=200, seed_context=context)
    assert first == second
    assert first[0] is not None and first[1] is not None and first[0] <= first[1]


def test_classification_uses_prespecified_classes_and_degenerate_mcc_is_zero():
    all_invalid = [
        {"reference_class": "A", "prediction_class": None},
        {"reference_class": "B", "prediction_class": None},
    ]
    result = classification_metrics(all_invalid, labels=["A", "B"])
    assert result["balanced_accuracy"] == 0.0
    assert result["macro_f1"] == 0.0
    assert result["mcc"] == 0.0

    missing_class = classification_metrics(all_invalid[:1], labels=["A", "B"])
    assert missing_class["balanced_accuracy"] is None
    assert missing_class["n_classes"] == 2


def test_cluster_bootstrap_requires_clusters_and_derives_child_seeds():
    with pytest.raises(ValueError, match="missing required cluster"):
        cluster_bootstrap(
            [{"value": 1.0}],
            lambda sample: sample[0]["value"],
            seed_context=("model", "task", "metric"),
        )
    assert derive_bootstrap_seed(0, "model", "task", "metric") == 7885503813437999423
    assert derive_bootstrap_seed(0, "model", "task", "metric") != derive_bootstrap_seed(
        0, "other-model", "task", "metric"
    )

    records = [
        {"cluster": "a", "value": 0.0},
        {"cluster": "b", "value": 1.0},
        {"cluster": "c", "value": 2.0},
    ]
    interval = cluster_bootstrap(
        records,
        lambda sample: statistics.fmean(record["value"] for record in sample),
        seed_context=("model", "task", "metric"),
        n_boot=10,
    )
    assert interval == pytest.approx((0.15, 1.925))


def test_family_aggregation_uses_all_metric_keys_and_sums_counts():
    result = _average_metrics(
        [
            {"n": 1, "balanced_accuracy": 1.0, "mcc": None},
            {"n": 2, "balanced_accuracy": 0.5, "mcc": 0.25},
        ]
    )
    assert result["n_scoring_groups"] == 2
    assert result["n"] == 3
    assert result["balanced_accuracy"] == pytest.approx(0.75)
    assert result["mcc"] == pytest.approx(0.25)
