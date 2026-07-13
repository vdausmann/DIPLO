"""Tests for the EcoTaxa export loader (diplo_lib.eval.ecotaxa)."""

from pathlib import Path

import pytest

from diplo_lib.eval import load_ecotaxa_export

FIXTURE = Path(__file__).parent / "fixtures" / "ecotaxa_mini"

# Real export dropped in the project root; used for an extra schema check when present.
REAL_EXPORT = Path(__file__).parent.parent / "export__TSV_22012_20260708_0828.zip"


@pytest.fixture
def mini():
    return load_ecotaxa_export(FIXTURE)


def test_loads_all_data_rows(mini):
    # 4 data rows; the "[t]/[f]" column-type row must be skipped, not counted.
    assert len(mini) == 4


def test_labels_are_cleaned_from_name_ancestor_form(mini):
    by_id = {o.object_id: o for o in mini.objects}
    assert by_id["o1"].label == "Asteroidea"  # from "Asteroidea<Asterozoa"
    assert by_id["o2"].label == "Copepoda"
    assert by_id["o4"].label is None  # empty category -> unclassified


def test_validated_filter_keeps_only_validated_and_labeled(mini):
    validated = mini.validated()
    ids = {o.object_id for o in validated}
    # o3 is "predicted" (not validated); o4 is validated but unlabeled -> both excluded.
    assert ids == {"o1", "o2"}


def test_image_paths_resolve_and_missing_is_none(mini):
    by_id = {o.object_id: o for o in mini.objects}
    assert by_id["o1"].image_exists
    assert by_id["o1"].image_path.name == "obj1.png"
    assert by_id["o4"].image_path is None  # obj4.png does not exist on disk


def test_features_are_numeric_morphometrics_only(mini):
    o1 = {o.object_id: o for o in mini.objects}["o1"]
    assert o1.features["area"] == pytest.approx(715.0)
    assert o1.features["major"] == pytest.approx(38.68)
    # Geolocation is metadata, not a morphometric feature.
    assert "lat" not in o1.features


def test_label_counts(mini):
    counts = mini.label_counts()
    assert counts["Asteroidea"] == 2  # o1 (validated) + o3 (predicted) both labeled Asteroidea
    assert counts["Copepoda"] == 1


def test_validated_only_load_option():
    exp = load_ecotaxa_export(FIXTURE, validated_only=True)
    assert {o.object_id for o in exp.objects} == {"o1", "o2"}


@pytest.mark.skipif(not REAL_EXPORT.exists(), reason="real EcoTaxa export not present")
def test_real_export_schema(tmp_path):
    exp = load_ecotaxa_export(REAL_EXPORT, extract_to=tmp_path / "eco")
    assert len(exp) == 230
    validated = exp.validated()
    assert len(validated) == 230
    assert all(o.image_exists for o in validated)
    assert "Asteroidea" in exp.labels()
    # Every validated object carries a rich morphometric feature vector.
    assert all(len(o.features) > 40 for o in validated)
