"""Compare candidate results against a fixed ground truth — the benchmarking step.

This is where "did the change help?" gets answered. You hand :func:`compare` a
ground-truth EcoTaxa archive and any number of named candidates — each a path to
an EcoTaxa archive, a loaded export, or a run output — and it scores every
candidate against the ground truth with the chosen metrics, producing a
side-by-side table (and, optionally, a figure).

Because candidates are just EcoTaxa exports, this covers all the cases: different
iterations of a ViT workflow, an EcoTaxa-native predicted archive, or an OpenCV
detection run — each compared on the same fixed, annotated data. To compare two
candidates directly against each other, pass one as the ``ground_truth``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from .ecotaxa import EcoTaxaExport, load_ecotaxa_export
from .metrics import MetricResult, ObjectsLike, get_metric

Source = Union[str, Path, EcoTaxaExport, ObjectsLike]


def _load(source: Source) -> ObjectsLike:
    """Accept a path to an EcoTaxa archive, a loaded export, or raw objects."""
    if isinstance(source, (str, Path)):
        return load_ecotaxa_export(source)
    return source


@dataclass
class ComparisonResult:
    """Scores for every candidate against one ground truth, across metrics."""

    ground_truth_name: str
    metrics: list[str]
    # candidate name -> metric name -> MetricResult
    results: dict[str, dict[str, MetricResult]]

    def scores_table(self) -> dict[str, dict[str, float]]:
        """Flatten to candidate -> {"<metric>.<score>": value} for tabulating."""
        table: dict[str, dict[str, float]] = {}
        for candidate, by_metric in self.results.items():
            row: dict[str, float] = {}
            for metric_name, result in by_metric.items():
                for score_key, value in result.scores.items():
                    row[f"{metric_name}.{score_key}"] = value
            table[candidate] = row
        return table

    def score_columns(self) -> list[str]:
        cols: list[str] = []
        for row in self.scores_table().values():
            for k in row:
                if k not in cols:
                    cols.append(k)
        return cols

    def to_csv(self, path: Union[str, Path]) -> Path:
        path = Path(path)
        table = self.scores_table()
        columns = self.score_columns()
        with open(path, "w", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["candidate", *columns])
            for candidate, row in table.items():
                writer.writerow([candidate, *(f"{row.get(c, ''):.6g}" if c in row else "" for c in columns)])
        return path

    def __str__(self) -> str:
        columns = self.score_columns()
        table = self.scores_table()
        name_w = max([len("candidate"), *(len(c) for c in table)]) + 2
        col_w = {c: len(c) + 3 for c in columns}
        header = "candidate".ljust(name_w) + "".join(c.rjust(col_w[c]) for c in columns)
        lines = [f"vs ground truth: {self.ground_truth_name}", header]
        for candidate, row in table.items():
            cells = "".join((f"{row[c]:.4g}" if c in row else "-").rjust(col_w[c]) for c in columns)
            lines.append(candidate.ljust(name_w) + cells)
        return "\n".join(lines)


def compare(
    ground_truth: Source,
    candidates: dict[str, Source],
    metrics: list[str],
    ground_truth_name: str = "ground_truth",
    **metric_kwargs,
) -> ComparisonResult:
    """Score each named candidate against ``ground_truth`` with each metric.

    Args:
        ground_truth: EcoTaxa archive (path), loaded export, or objects.
        candidates: mapping of candidate name -> the same kinds of source.
        metrics: names of registered metrics to apply (see ``available_metrics``).
        metric_kwargs: forwarded to each metric's constructor (e.g. iou_threshold).
    """
    gt = _load(ground_truth)
    results: dict[str, dict[str, MetricResult]] = {}
    for name, source in candidates.items():
        prediction = _load(source)
        results[name] = {
            metric_name: get_metric(metric_name, **metric_kwargs).compute(prediction, gt)
            for metric_name in metrics
        }
    return ComparisonResult(ground_truth_name=ground_truth_name, metrics=metrics, results=results)


def plot_comparison(
    result: ComparisonResult,
    output_path: Union[str, Path],
    score: str | None = None,
    title: str | None = None,
) -> Path:
    """Render a bar chart comparing candidates on one score. Returns the PNG path.

    ``score`` is a flattened key like ``"classification_macro_f1.macro_f1"``;
    defaults to the first available score column.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    columns = result.score_columns()
    if not columns:
        raise ValueError("nothing to plot: no scores in comparison result")
    score = score or columns[0]

    table = result.scores_table()
    names = list(table.keys())
    values = [table[n].get(score, 0.0) for n in names]

    fig, ax = plt.subplots(figsize=(1.6 * max(len(names), 3), 4), dpi=100)
    bars = ax.bar(names, values, color="#0e7c86", edgecolor="black")
    ax.set_ylabel(score)
    ax.set_title(title or f"{score} vs {result.ground_truth_name}")
    ax.set_ylim(0, max(1.0, max(values) * 1.15) if values else 1.0)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v, f"{v:.3g}",
                ha="center", va="bottom", fontsize=9)
    fig.tight_layout()

    output_path = Path(output_path)
    fig.savefig(output_path)
    plt.close(fig)
    return output_path
