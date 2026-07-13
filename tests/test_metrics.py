"""Tests for the metric registry and the starter scorecards."""

import pytest

from diplo_lib.eval import (
    EcoTaxaObject,
    Metric,
    MetricResult,
    available_metrics,
    get_metric,
)


def make_obj(object_id, label=None, features=None, raw=None):
    return EcoTaxaObject(
        object_id=object_id,
        img_file_name="",
        image_path=None,
        label=label,
        category_raw=label or "",
        hierarchy="",
        annotation_status="validated",
        features=features or {},
        raw=raw or {},
    )


# --- registry ------------------------------------------------------------- #

def test_starter_metrics_are_registered():
    names = available_metrics()
    assert {"classification_accuracy", "classification_macro_f1", "detection_prf"} <= set(names)


def test_unknown_metric_raises_helpful_error():
    with pytest.raises(KeyError, match="unknown metric"):
        get_metric("does_not_exist")


def test_custom_metric_auto_registers():
    class ConstantMetric(Metric):
        name = "constant_test_metric"

        def compute(self, prediction, ground_truth):
            return MetricResult(self.name, {"score": 1.0})

    assert "constant_test_metric" in available_metrics()
    result = get_metric("constant_test_metric").compute([], [])
    assert result.scores["score"] == 1.0


# --- classification ------------------------------------------------------- #

def test_classification_accuracy():
    gt = [make_obj("1", "A"), make_obj("2", "A"), make_obj("3", "B"), make_obj("4", "B")]
    pred = [make_obj("1", "A"), make_obj("2", "B"), make_obj("3", "B"), make_obj("4", "B")]
    result = get_metric("classification_accuracy").compute(pred, gt)
    assert result.scores["accuracy"] == pytest.approx(0.75)
    assert result.detail["n"] == 4
    assert result.detail["correct"] == 3


def test_classification_macro_f1():
    gt = [make_obj("1", "A"), make_obj("2", "A"), make_obj("3", "B"), make_obj("4", "B")]
    pred = [make_obj("1", "A"), make_obj("2", "B"), make_obj("3", "B"), make_obj("4", "B")]
    result = get_metric("classification_macro_f1").compute(pred, gt)
    # A: f1=0.6667, B: f1=0.8 -> macro 0.7333
    assert result.scores["macro_f1"] == pytest.approx(0.73333, abs=1e-4)
    assert result.detail["per_class"]["A"]["recall"] == pytest.approx(0.5)


def test_classification_coverage_bookkeeping():
    gt = [make_obj("1", "A"), make_obj("2", None), make_obj("3", "B")]  # o2 unlabeled
    pred = [make_obj("1", "A")]  # o3 has no prediction
    result = get_metric("classification_accuracy").compute(pred, gt)
    assert result.detail["unlabeled_ground_truth"] == 1
    assert result.detail["missing_prediction"] == 1
    assert result.detail["n"] == 1  # only o1 scorable


# --- detection ------------------------------------------------------------ #

def _det(object_id, x, y, w, h, frame="f1", label=None):
    return make_obj(
        object_id,
        label=label,
        features={"bx": x, "by": y, "width": w, "height": h},
        raw={"sample_id": frame},  # EcoTaxa source-frame column
    )


def test_detection_prf():
    gt = [_det("g1", 0, 0, 10, 10), _det("g2", 100, 100, 10, 10)]
    pred = [_det("p1", 1, 1, 10, 10), _det("p2", 200, 200, 10, 10)]
    #   p1 vs g1: IoU 0.68 -> TP ; p2 matches nothing -> FP ; g2 unmatched -> FN
    result = get_metric("detection_prf").compute(pred, gt)
    assert result.detail["tp"] == 1
    assert result.detail["fp"] == 1
    assert result.detail["fn"] == 1
    assert result.scores["precision"] == pytest.approx(0.5)
    assert result.scores["recall"] == pytest.approx(0.5)
    assert result.scores["f1"] == pytest.approx(0.5)


def test_detection_respects_frame_boundaries():
    # Same coordinates but different source frames must NOT match.
    gt = [_det("g1", 0, 0, 10, 10, frame="A")]
    pred = [_det("p1", 0, 0, 10, 10, frame="B")]
    result = get_metric("detection_prf").compute(pred, gt)
    assert result.detail["tp"] == 0
    assert result.detail["fp"] == 1
    assert result.detail["fn"] == 1


def test_detection_iou_threshold_is_configurable():
    gt = [_det("g1", 0, 0, 10, 10)]
    pred = [_det("p1", 5, 0, 10, 10)]  # IoU = 5*10 / (200-50) = 0.333
    assert get_metric("detection_prf", iou_threshold=0.5).compute(pred, gt).detail["tp"] == 0
    assert get_metric("detection_prf", iou_threshold=0.3).compute(pred, gt).detail["tp"] == 1
