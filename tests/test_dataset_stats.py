"""Tests for the dataset analyser."""

from datetime import datetime

import cv2 as cv
import numpy as np
import pytest

from diplo_lib.eval import (
    EcoTaxaWriteRecord,
    analyse_directory,
    analyse_ecotaxa_export,
    plot_stat,
    write_ecotaxa_export,
)
from diplo_lib.eval.dataset import parse_timestamp


def _write_flat_image(path, value):
    cv.imwrite(str(path), np.full((10, 20), value, dtype=np.uint8))


def test_stats_are_correct_for_known_images(tmp_path):
    _write_flat_image(tmp_path / "a.png", 100)
    _write_flat_image(tmp_path / "b.png", 200)

    stats = analyse_directory(tmp_path)
    assert len(stats) == 2

    by_name = {r.name: r for r in stats.rows}
    a = by_name["a.png"]
    assert a.mean == pytest.approx(100)
    assert a.median == pytest.approx(100)
    assert a.std == pytest.approx(0)
    assert (a.width, a.height) == (20, 10)


def test_summary_reports_drift(tmp_path):
    _write_flat_image(tmp_path / "a.png", 100)
    _write_flat_image(tmp_path / "b.png", 200)

    summary = analyse_directory(tmp_path).summary()
    assert summary["n_images"] == 2
    assert summary["mean_of_means"] == pytest.approx(150)
    assert summary["std_of_means"] == pytest.approx(50)  # illumination drift
    assert summary["max"] == pytest.approx(200)


def test_timestamp_parsed_from_filename(tmp_path):
    _write_flat_image(tmp_path / "20260421-230106-074.png", 120)
    stats = analyse_directory(tmp_path)
    row = stats.rows[0]
    assert row.timestamp == datetime(2026, 4, 21, 23, 1, 6, 74000)


def test_custom_filename_pattern_extracts_depth(tmp_path):
    _write_flat_image(tmp_path / "frame_0007_d125.5.png", 90)
    stats = analyse_directory(tmp_path, filename_pattern=r"_d(?P<depth>\d+(?:\.\d+)?)")
    assert stats.rows[0].depth == pytest.approx(125.5)


def test_parse_timestamp_returns_none_for_junk():
    assert parse_timestamp("not-a-stamp") is None
    assert parse_timestamp("") is None


def test_analyse_ecotaxa_export_uses_table_metadata(tmp_path):
    records = [
        EcoTaxaWriteRecord(
            object_id="o1",
            image=np.full((6, 6, 3), 80, dtype=np.uint8),
            sample_id="frame_a.png",
            extra={"object_date": "2026-04-21", "object_time": "23:01:06",
                   "object_depth_min": "6.72"},
        ),
    ]
    write_ecotaxa_export(records, tmp_path / "arch")

    stats = analyse_ecotaxa_export(tmp_path / "arch")
    assert len(stats) == 1
    row = stats.rows[0]
    assert row.mean == pytest.approx(80)
    assert row.timestamp == datetime(2026, 4, 21, 23, 1, 6)
    assert row.depth == pytest.approx(6.72)
    assert row.metadata["sample_id"] == "frame_a.png"


def test_to_csv_and_plots(tmp_path):
    for i, v in enumerate((100, 140, 180)):
        _write_flat_image(tmp_path / f"2026042{i}-230106-000.png", v)
    stats = analyse_directory(tmp_path)

    csv_path = stats.to_csv(tmp_path / "stats.csv")
    text = csv_path.read_text()
    assert "mean" in text and "timestamp" in text

    assert plot_stat(stats, tmp_path / "by_index.png", y="mean", x="index").exists()
    assert plot_stat(stats, tmp_path / "by_time.png", y="mean", x="timestamp").exists()


def test_plot_raises_when_axis_unavailable(tmp_path):
    _write_flat_image(tmp_path / "plain.png", 100)
    stats = analyse_directory(tmp_path)
    with pytest.raises(ValueError, match="no depths available"):
        plot_stat(stats, tmp_path / "x.png", x="depth")
