"""Dataset-level diagnostics: what does this data actually look like?

Before benchmarking a pipeline it is worth knowing whether the dataset itself
drifts — illumination changing over a deployment, exposure shifting with depth, a
fogged lens. This module computes per-image intensity statistics (mean, median,
std, min, max) and attaches acquisition metadata, so a statistic can be plotted
against time or depth.

Metadata comes from either:

* an **EcoTaxa export** — ``object_date`` / ``object_time`` and
  ``object_depth_min`` are read straight from the table, or
* an **image directory** — a filename regex with named groups pulls out e.g. a
  timestamp or a pressure stamp (:data:`DEFAULT_FILENAME_PATTERN` recognises the
  common ``YYYYMMDD-HHMMSS-mmm`` stamp).
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

import cv2 as cv
import numpy as np

from .ecotaxa import EcoTaxaExport, load_ecotaxa_export

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

#: Recognises stamps like "20260421-230106-074" (date-time-milliseconds).
DEFAULT_FILENAME_PATTERN = r"(?P<timestamp>\d{8}-\d{6}(?:-\d{1,6})?)"

_TIMESTAMP_FORMATS = ("%Y%m%d-%H%M%S-%f", "%Y%m%d-%H%M%S", "%Y-%m-%d %H:%M:%S")


def parse_timestamp(text: str) -> Optional[datetime]:
    """Parse a timestamp stamp; returns None if nothing matches."""
    text = (text or "").strip()
    if not text:
        return None
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _to_float(text: str) -> Optional[float]:
    try:
        return float(str(text).strip())
    except (TypeError, ValueError):
        return None


@dataclass
class ImageStats:
    """Intensity statistics and acquisition metadata for one image."""

    name: str
    path: Optional[Path]
    width: int
    height: int
    mean: float
    median: float
    std: float
    min: float
    max: float
    timestamp: Optional[datetime] = None
    depth: Optional[float] = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class DatasetStats:
    """Per-image statistics for a whole dataset, plus dataset-level summaries."""

    rows: list[ImageStats]
    source: str = ""

    def __len__(self) -> int:
        return len(self.rows)

    def summary(self) -> dict[str, float]:
        """Dataset-level aggregates. ``std_of_means`` is the illumination drift."""
        if not self.rows:
            return {"n_images": 0}
        means = [r.mean for r in self.rows]
        return {
            "n_images": len(self.rows),
            "mean_of_means": float(np.mean(means)),
            "median_of_means": float(np.median(means)),
            "std_of_means": float(np.std(means)),  # drift across the dataset
            "mean_within_image_std": float(np.mean([r.std for r in self.rows])),
            "min": float(min(r.min for r in self.rows)),
            "max": float(max(r.max for r in self.rows)),
        }

    def to_csv(self, path: Union[str, Path]) -> Path:
        path = Path(path)
        extra_keys: list[str] = []
        for r in self.rows:
            for k in r.metadata:
                if k not in extra_keys:
                    extra_keys.append(k)
        columns = ["name", "width", "height", "mean", "median", "std", "min", "max",
                   "timestamp", "depth", *extra_keys]
        with open(path, "w", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(columns)
            for r in self.rows:
                writer.writerow([
                    r.name, r.width, r.height,
                    f"{r.mean:.6g}", f"{r.median:.6g}", f"{r.std:.6g}",
                    f"{r.min:.6g}", f"{r.max:.6g}",
                    r.timestamp.isoformat() if r.timestamp else "",
                    "" if r.depth is None else f"{r.depth:.6g}",
                    *(r.metadata.get(k, "") for k in extra_keys),
                ])
        return path


def _stats_for_image(img: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(np.mean(img)),
        "median": float(np.median(img)),
        "std": float(np.std(img)),
        "min": float(np.min(img)),
        "max": float(np.max(img)),
    }


def _read_grayscale(path: Path) -> Optional[np.ndarray]:
    return cv.imread(str(path), cv.IMREAD_GRAYSCALE)


def analyse_directory(
    directory: Union[str, Path],
    filename_pattern: Optional[str] = DEFAULT_FILENAME_PATTERN,
    limit: Optional[int] = None,
) -> DatasetStats:
    """Compute per-image statistics for every image in ``directory``.

    ``filename_pattern`` is a regex whose **named groups** become metadata; a
    group called ``timestamp`` is parsed into a datetime and one called ``depth``
    (or ``pressure``) into a float.
    """
    directory = Path(directory)
    files = sorted(
        p for p in directory.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    if limit is not None:
        files = files[:limit]

    regex = re.compile(filename_pattern) if filename_pattern else None
    rows: list[ImageStats] = []
    for path in files:
        img = _read_grayscale(path)
        if img is None:
            continue
        meta: dict[str, str] = {}
        if regex is not None:
            match = regex.search(path.name)
            if match:
                meta = {k: v for k, v in match.groupdict().items() if v is not None}
        rows.append(ImageStats(
            name=path.name,
            path=path,
            height=img.shape[0],
            width=img.shape[1],
            timestamp=parse_timestamp(meta.get("timestamp", "")),
            depth=_to_float(meta.get("depth") or meta.get("pressure") or ""),
            metadata=meta,
            **_stats_for_image(img),
        ))
    return DatasetStats(rows=rows, source=str(directory))


def analyse_ecotaxa_export(
    source: Union[str, Path, EcoTaxaExport],
    limit: Optional[int] = None,
) -> DatasetStats:
    """Compute per-object statistics for an EcoTaxa export, using its own metadata.

    Reads ``object_date``/``object_time`` and ``object_depth_min`` from the table,
    so time- and depth-resolved plots work without touching filenames.
    """
    export = source if isinstance(source, EcoTaxaExport) else load_ecotaxa_export(source)
    objects = export.objects[:limit] if limit is not None else export.objects

    rows: list[ImageStats] = []
    for o in objects:
        if not o.image_exists:
            continue
        img = _read_grayscale(o.image_path)
        if img is None:
            continue
        raw = o.raw or {}
        date, time = raw.get("object_date", ""), raw.get("object_time", "")
        stamp = parse_timestamp(f"{date} {time}".strip()) if date else None
        depth = _to_float(raw.get("object_depth_min", ""))
        rows.append(ImageStats(
            name=o.object_id,
            path=o.image_path,
            height=img.shape[0],
            width=img.shape[1],
            timestamp=stamp,
            depth=depth,
            metadata={"sample_id": raw.get("sample_id", "")},
            **_stats_for_image(img),
        ))
    return DatasetStats(rows=rows, source=str(export.root))


def plot_stat(
    stats: DatasetStats,
    output_path: Union[str, Path],
    y: str = "mean",
    x: str = "index",
    title: Optional[str] = None,
) -> Path:
    """Plot a statistic against acquisition order, time, or depth.

    ``x`` is one of ``"index"``, ``"timestamp"``, ``"depth"``; ``y`` is any of
    ``mean``/``median``/``std``/``min``/``max``. Depth plots invert the y axis so
    deeper is lower.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = stats.rows
    if not rows:
        raise ValueError("no images to plot")

    if x == "index":
        xs, xlabel = list(range(len(rows))), "image index"
    elif x == "timestamp":
        rows = [r for r in rows if r.timestamp is not None]
        if not rows:
            raise ValueError("no timestamps available; check the filename pattern or metadata")
        rows = sorted(rows, key=lambda r: r.timestamp)
        xs, xlabel = [r.timestamp for r in rows], "time"
    elif x == "depth":
        rows = [r for r in rows if r.depth is not None]
        if not rows:
            raise ValueError("no depths available; check the filename pattern or metadata")
        rows = sorted(rows, key=lambda r: r.depth)
        xs, xlabel = [r.depth for r in rows], "depth"
    else:
        raise ValueError(f"unknown x axis {x!r}; use 'index', 'timestamp' or 'depth'")

    ys = [getattr(r, y) for r in rows]

    fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
    if x == "depth":
        ax.plot(ys, xs, marker="o", ms=3, lw=1, color="#0e7c86")
        ax.set_xlabel(f"image {y}")
        ax.set_ylabel("depth")
        ax.invert_yaxis()
    else:
        ax.plot(xs, ys, marker="o", ms=3, lw=1, color="#0e7c86")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(f"image {y}")
    ax.set_title(title or f"{y} vs {xlabel}")
    ax.grid(alpha=0.3)
    fig.autofmt_xdate() if x == "timestamp" else None
    fig.tight_layout()

    output_path = Path(output_path)
    fig.savefig(output_path)
    plt.close(fig)
    return output_path
