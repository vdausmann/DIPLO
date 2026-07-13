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
            label="Asteroidea",
            status="predicted",
            features={"area": 715.0, "major": 38.68},
            extra={"source_frame": "frameA.png", "object_bx": "930", "object_by": "2460"},
        ),
        EcoTaxaWriteRecord(
            object_id="det1",
            image=np.full((6, 4, 3), 80, dtype=np.uint8),
            label=None,  # an unclassified detection (OpenCV path)
            status="predicted",
            features={"area": 120.0},
            extra={"source_frame": "frameA.png", "object_bx": "1258", "object_by": "2377"},
        ),
    ]


def test_write_creates_export_and_images(tmp_path):
    tsv = write_ecotaxa_export(_records(), tmp_path / "out")
    assert tsv.exists() and tsv.name == "ecotaxa_export.tsv"
    assert (tmp_path / "out" / "images" / "det0.png").exists()
    assert (tmp_path / "out" / "images" / "det1.png").exists()


def test_round_trip_through_loader(tmp_path):
    write_ecotaxa_export(_records(), tmp_path / "out")
    exp = load_ecotaxa_export(tmp_path / "out")

    by_id = {o.object_id: o for o in exp.objects}
    assert set(by_id) == {"det0", "det1"}

    det0 = by_id["det0"]
    assert det0.label == "Asteroidea"
    assert det0.image_exists
    assert det0.features["area"] == pytest.approx(715.0)
    assert det0.features["major"] == pytest.approx(38.68)

    # Unclassified detection round-trips as label=None.
    assert by_id["det1"].label is None

    # Extra columns (source frame + bbox for detection scoring) survive verbatim.
    assert det0.raw["source_frame"] == "frameA.png"
    assert det0.raw["object_bx"] == "930"


def test_numpy_float_features_serialize_cleanly(tmp_path):
    rec = EcoTaxaWriteRecord(
        object_id="n0",
        image=np.zeros((3, 3, 3), dtype=np.uint8),
        features={"area": np.float64(42.5)},  # numpy scalar, not python float
    )
    write_ecotaxa_export([rec], tmp_path / "out")
    exp = load_ecotaxa_export(tmp_path / "out")
    assert exp.objects[0].features["area"] == pytest.approx(42.5)
