"""Tests for the EcoTaxa writer, including a round-trip through the loader."""

import numpy as np
import pytest

from diplo_lib.eval import (
    EcoTaxaWriteRecord,
    load_ecotaxa_export,
    write_ecotaxa_export,
)


def _records():
    return [
        EcoTaxaWriteRecord(
            object_id="det0",
            image=np.full((5, 5, 3), 40, dtype=np.uint8),
            prediction="Asteroidea",  # YOLO-style: detection already classified
            status="predicted",
            sample_id="frameA.png",
            features={"area": 715.0, "major": 38.68, "bx": 930, "by": 2460, "width": 12, "height": 20},
        ),
        EcoTaxaWriteRecord(
            object_id="det1",
            image=np.full((6, 4, 3), 80, dtype=np.uint8),
            prediction=None,  # OpenCV-style: unclassified detection
            sample_id="frameA.png",
            features={"area": 120.0, "bx": 1258, "by": 2377, "width": 20, "height": 46},
        ),
    ]


def test_write_creates_export_and_images(tmp_path):
    tsv = write_ecotaxa_export(_records(), tmp_path / "out")
    assert tsv.exists() and tsv.name == "ecotaxa_export.tsv"
    assert (tmp_path / "out" / "images" / "det0.png").exists()
    assert (tmp_path / "out" / "images" / "det1.png").exists()


def test_type_row_is_written_and_skipped_on_load(tmp_path):
    tsv = write_ecotaxa_export(_records(), tmp_path / "out")
    lines = tsv.read_text(encoding="utf-8-sig").splitlines()
    # Line 2 is the EcoTaxa [t]/[f] type row.
    assert all(cell in ("[t]", "[f]") for cell in lines[1].split("\t"))
    # The loader skips it: exactly the two data rows come back.
    exp = load_ecotaxa_export(tmp_path / "out")
    assert len(exp) == 2


def test_round_trip_through_loader(tmp_path):
    write_ecotaxa_export(_records(), tmp_path / "out")
    exp = load_ecotaxa_export(tmp_path / "out")

    by_id = {o.object_id: o for o in exp.objects}
    assert set(by_id) == {"det0", "det1"}

    det0 = by_id["det0"]
    assert det0.prediction == "Asteroidea"  # model label from object_prediction
    assert det0.label is None  # object_annotation_category left empty (no validated truth)
    assert det0.image_exists
    assert det0.features["area"] == pytest.approx(715.0)
    assert det0.raw["sample_id"] == "frameA.png"  # source frame for detection grouping

    assert by_id["det1"].prediction is None  # unclassified detection round-trips as None


def test_validated_category_round_trips(tmp_path):
    rec = EcoTaxaWriteRecord(
        object_id="v0",
        image=np.zeros((3, 3, 3), dtype=np.uint8),
        category="Copepoda",  # validated ground truth
        status="validated",
    )
    write_ecotaxa_export([rec], tmp_path / "out")
    obj = load_ecotaxa_export(tmp_path / "out").objects[0]
    assert obj.label == "Copepoda"
    assert obj.is_validated


def test_numpy_float_features_serialize_cleanly(tmp_path):
    rec = EcoTaxaWriteRecord(
        object_id="n0",
        image=np.zeros((3, 3, 3), dtype=np.uint8),
        features={"area": np.float64(42.5)},  # numpy scalar, not python float
    )
    write_ecotaxa_export([rec], tmp_path / "out")
    exp = load_ecotaxa_export(tmp_path / "out")
    assert exp.objects[0].features["area"] == pytest.approx(42.5)
