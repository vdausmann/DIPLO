"""Unit tests for DIPLO's core IO-type system (``diplo_lib/core/types.py``).

These tests deliberately load ``types.py`` directly by file path so the suite
stays lightweight — it needs only NumPy and OpenCV, not the PySide6 GUI stack —
and therefore runs in a headless CI environment.
"""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

# --- Load diplo_lib.core.types in isolation (no Qt import) -------------------
_TYPES_PATH = Path(__file__).resolve().parents[1] / "diplo_lib" / "core" / "types.py"
_spec = importlib.util.spec_from_file_location("diplo_core_types", _TYPES_PATH)
types = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(types)


# --- Image type compatibility (the rules that gate node connections) --------

def test_grayscale_accepts_2d_and_none():
    gray = types.GrayScaleImage(np.zeros((8, 8), np.uint8))
    assert gray.value_okay(types.GrayScaleImage(np.zeros((8, 8), np.uint8))) is True
    assert gray.value_okay(types.GrayScaleImage(None)) is True


def test_grayscale_rejects_color_and_wrong_type():
    gray = types.GrayScaleImage(np.zeros((8, 8), np.uint8))
    assert gray.value_okay(types.GrayScaleImage(np.zeros((8, 8, 3), np.uint8))) is False
    assert gray.value_okay(types.ColorImage(None)) is False


def test_color_accepts_3channel_and_none():
    col = types.ColorImage(np.zeros((8, 8, 3), np.uint8))
    assert col.value_okay(types.ColorImage(np.zeros((8, 8, 3), np.uint8))) is True
    assert col.value_okay(types.ColorImage(None)) is True


def test_color_rejects_grayscale_shape_and_wrong_type():
    col = types.ColorImage(np.zeros((8, 8, 3), np.uint8))
    assert col.value_okay(types.ColorImage(np.zeros((8, 8), np.uint8))) is False
    assert col.value_okay(types.GrayScaleImage(None)) is False


def test_contours_accepts_contours_only():
    c = types.Contours([])
    assert c.value_okay(types.Contours(None)) is True
    assert c.value_okay(types.GrayScaleImage(None)) is False


def test_base_iotype_requires_exact_type_match():
    assert types.Int(3).value_okay(types.Int(5)) is True
    assert types.Int(3).value_okay(types.Float(5.0)) is False


# --- Deterministic color assignment -----------------------------------------

def test_color_registry_is_stable_per_key():
    a = types.ColorRegistry.get_color("plankton")
    b = types.ColorRegistry.get_color("plankton")
    assert a == b


def test_color_registry_returns_valid_rgb():
    rgb = types.ColorRegistry.get_color("detritus")
    assert len(rgb) == 3
    assert all(0 <= channel <= 255 for channel in rgb)


def test_color_registry_separates_distinct_keys():
    first = types.ColorRegistry.get_color("class_a_unique")
    second = types.ColorRegistry.get_color("class_b_unique")
    assert first != second


# --- Serializable auto-registration -----------------------------------------

def test_serializable_registers_subclasses():
    class _Widget(types.Serializable):
        pass

    assert types.Serializable._registry.get("_Widget") is _Widget


# --- Option enumerations expose their expected choices -----------------------

@pytest.mark.parametrize(
    "option_cls, expected_keys",
    [
        (types.ThresholdType, {"Binary", "Triangle", "Otsu"}),
        (types.MorphologyTypes, {"Close", "Open"}),
        (types.AxisChoice, {"Probability", "Contour Area"}),
    ],
)
def test_option_maps_expose_expected_choices(option_cls, expected_keys):
    assert expected_keys <= set(option_cls.options.keys())
