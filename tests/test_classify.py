"""Tests for classify_export (classifier -> prediction archive)."""

from pathlib import Path

import numpy as np
import pytest

from diplo_lib.eval import (
    EcoTaxaWriteRecord,
    classify_export,
    compare,
    load_ecotaxa_export,
    write_ecotaxa_export,
)


def _make_crops(dirpath):
    """A small export of crops with validated ground-truth categories."""
    records = [
        EcoTaxaWriteRecord(
            object_id=f"o{i}",
            image=np.full((4, 4, 3), 10 * i + 10, dtype=np.uint8),
            category=("A" if i % 2 == 0 else "B"),
            status="validated",
        )
        for i in range(4)
    ]
    write_ecotaxa_export(records, dirpath)
    return dirpath


def test_classify_export_fills_predictions_and_keeps_truth(tmp_path):
    src = _make_crops(tmp_path / "gt")

    def always_a(paths):
        return ["A"] * len(paths)

    classify_export(src, always_a, tmp_path / "pred")
    exp = load_ecotaxa_export(tmp_path / "pred")

    assert all(o.prediction == "A" for o in exp.objects)  # predictions in object_prediction
    assert {o.label for o in exp.objects} == {"A", "B"}    # validated category preserved


def test_classify_export_dict_predictions_record_score(tmp_path):
    src = _make_crops(tmp_path / "gt")

    def with_score(paths):
        return [{"label": "A", "probability": 0.87} for _ in paths]

    classify_export(src, with_score, tmp_path / "pred")
    exp = load_ecotaxa_export(tmp_path / "pred")
    assert all(o.prediction == "A" for o in exp.objects)
    assert all(o.raw.get("object_prediction_score") for o in exp.objects)


def test_classify_export_length_mismatch_raises(tmp_path):
    src = _make_crops(tmp_path / "gt")
    with pytest.raises(ValueError, match="predictions for"):
        classify_export(src, lambda paths: ["A"], tmp_path / "pred")


def test_classify_then_compare_scores_perfectly(tmp_path):
    src = _make_crops(tmp_path / "gt")
    label_by_id = {o.object_id: o.label for o in load_ecotaxa_export(src).objects}

    def perfect(paths):
        # crop filename stem is the object_id, so we can return the true label
        return [label_by_id[Path(p).stem] for p in paths]

    classify_export(src, perfect, tmp_path / "pred")
    result = compare(src, {"perfect": tmp_path / "pred"}, metrics=["classification_accuracy"])
    assert result.scores_table()["perfect"]["classification_accuracy.accuracy"] == pytest.approx(1.0)
