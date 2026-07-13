"""Tests for the benchmarking/compare step."""

import numpy as np
import pytest

from diplo_lib.eval import (
    EcoTaxaWriteRecord,
    compare,
    load_ecotaxa_export,
    plot_comparison,
    write_ecotaxa_export,
)


def _make_archive(dirpath, labels, field):
    """Write an archive where each object gets `labels[id]` in the chosen field.

    field="prediction" -> object_prediction (a DIPLO run / ViT workflow output)
    field="category"   -> object_annotation_category, validated (ground truth)
    field="native"     -> object_annotation_category, predicted (EcoTaxa-native)
    """
    records = []
    for oid, lab in labels.items():
        kw = dict(object_id=oid, image=np.zeros((3, 3, 3), dtype=np.uint8))
        if field == "prediction":
            kw.update(prediction=lab, status="predicted")
        elif field == "category":
            kw.update(category=lab, status="validated")
        else:  # native predictions live in the category column
            kw.update(category=lab, status="predicted")
        records.append(EcoTaxaWriteRecord(**kw))
    write_ecotaxa_export(records, dirpath)
    return dirpath


@pytest.fixture
def bench(tmp_path):
    truth = {"o1": "A", "o2": "A", "o3": "B", "o4": "B"}
    gt = _make_archive(tmp_path / "gt", truth, field="category")
    v1 = _make_archive(tmp_path / "v1", {"o1": "A", "o2": "A", "o3": "B", "o4": "A"}, "prediction")  # 3/4
    v2 = _make_archive(tmp_path / "v2", {"o1": "A", "o2": "A", "o3": "A", "o4": "A"}, "prediction")  # 2/4
    native = _make_archive(tmp_path / "nat", truth, field="native")  # 4/4, labels in category
    return gt, v1, v2, native


def test_compare_ranks_candidates_against_ground_truth(bench):
    gt, v1, v2, native = bench
    result = compare(
        gt,
        {"vit_v1": v1, "vit_v2": v2, "ecotaxa_native": native},
        metrics=["classification_accuracy"],
    )
    table = result.scores_table()
    assert table["vit_v1"]["classification_accuracy.accuracy"] == pytest.approx(0.75)
    assert table["vit_v2"]["classification_accuracy.accuracy"] == pytest.approx(0.5)
    # EcoTaxa-native predictions (in the category column) are read correctly.
    assert table["ecotaxa_native"]["classification_accuracy.accuracy"] == pytest.approx(1.0)


def test_compare_accepts_loaded_exports_and_paths(bench):
    gt, v1, _, _ = bench
    result = compare(load_ecotaxa_export(gt), {"vit_v1": load_ecotaxa_export(v1)},
                     metrics=["classification_accuracy", "classification_macro_f1"])
    row = result.scores_table()["vit_v1"]
    assert "classification_accuracy.accuracy" in row
    assert "classification_macro_f1.macro_f1" in row


def test_compare_to_csv(bench, tmp_path):
    gt, v1, v2, native = bench
    result = compare(gt, {"vit_v1": v1, "vit_v2": v2}, metrics=["classification_accuracy"])
    csv_path = result.to_csv(tmp_path / "compare.csv")
    text = csv_path.read_text()
    assert "candidate" in text
    assert "classification_accuracy.accuracy" in text
    assert "vit_v1" in text and "vit_v2" in text


def test_plot_comparison_writes_png(bench, tmp_path):
    gt, v1, v2, native = bench
    result = compare(gt, {"vit_v1": v1, "vit_v2": v2, "ecotaxa_native": native},
                     metrics=["classification_accuracy"])
    png = plot_comparison(result, tmp_path / "fig.png")
    assert png.exists() and png.stat().st_size > 0
