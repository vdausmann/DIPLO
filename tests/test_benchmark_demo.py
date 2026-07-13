"""Smoke test: the benchmark demo script runs end to end in --demo mode."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "benchmark_demo.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("benchmark_demo", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_demo_mode_produces_table_and_figures(tmp_path):
    mod = _load_script()
    rc = mod.main(["--demo", "--out", str(tmp_path)])
    assert rc == 0
    assert (tmp_path / "comparison.csv").exists()
    assert list(tmp_path.glob("*.png"))  # a figure per score column
