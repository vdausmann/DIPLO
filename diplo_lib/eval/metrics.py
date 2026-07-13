"""Scorecards for benchmarking — an extensible metric registry.

A *metric* grades a prediction against ground truth and returns numeric scores.
Both prediction and ground truth are EcoTaxa objects (see :mod:`.ecotaxa`), so a
metric decides how to align them: classification metrics match by ``object_id``
(same crops, compared labels); detection metrics match by spatial overlap within
a source frame.

The registry is deliberately open, mirroring how DIPLO's nodes auto-register:
subclass :class:`Metric`, give it a ``name``, and it becomes available to the
benchmark automatically — users add their own scorecards without touching core
code. The classes below (detection P/R/F1, classification accuracy and macro-F1)
are starter examples, not the whole set.

Usage::

    from diplo_lib.eval import get_metric, available_metrics
    result = get_metric("detection_prf").compute(prediction, ground_truth)
    print(result.scores)          # {"precision": .., "recall": .., "f1": ..}
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, Iterable, Optional, Union

from .ecotaxa import EcoTaxaExport, EcoTaxaObject

# name -> Metric subclass
METRIC_REGISTRY: dict[str, type["Metric"]] = {}

ObjectsLike = Union["EcoTaxaExport", Iterable[EcoTaxaObject]]


def _as_objects(data: ObjectsLike) -> list[EcoTaxaObject]:
    """Accept an EcoTaxaExport or any iterable of objects; return a list."""
    if isinstance(data, EcoTaxaExport):
        return list(data.objects)
    return list(data)


@dataclass
class MetricResult:
    """The outcome of scoring one prediction set against ground truth."""

    metric: str
    scores: dict[str, float]  # the headline numbers (used for ranking)
    detail: dict = field(default_factory=dict)  # confusion, per-class, counts, etc.

    def __str__(self) -> str:
        body = ", ".join(f"{k}={v:.4g}" for k, v in self.scores.items())
        return f"{self.metric}: {body}"


class Metric:
    """Base class for a scorecard. Subclass, set ``name``, implement ``compute``.

    Defining a subclass with a non-empty ``name`` registers it automatically.
    """

    name: ClassVar[str] = ""

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if cls.name:
            register_metric(cls)

    def compute(self, prediction: ObjectsLike, ground_truth: ObjectsLike) -> MetricResult:
        raise NotImplementedError


def register_metric(metric_cls: type[Metric]) -> type[Metric]:
    """Register a metric class by its ``name`` (last registration wins)."""
    if not metric_cls.name:
        raise ValueError(f"{metric_cls.__name__} needs a non-empty 'name' to register")
    METRIC_REGISTRY[metric_cls.name] = metric_cls
    return metric_cls


def available_metrics() -> list[str]:
    """Names of all registered metrics, sorted."""
    return sorted(METRIC_REGISTRY)


def get_metric(name: str, **kwargs) -> Metric:
    """Instantiate a registered metric by name (kwargs go to its constructor)."""
    try:
        return METRIC_REGISTRY[name](**kwargs)
    except KeyError:
        raise KeyError(
            f"unknown metric {name!r}; available: {', '.join(available_metrics()) or '(none)'}"
        )


# --------------------------------------------------------------------------- #
# Classification metrics — align by object_id, compare labels.
# --------------------------------------------------------------------------- #

def predicted_label(o: EcoTaxaObject) -> Optional[str]:
    """The label a candidate assigns to an object.

    Reads ``object_prediction`` (how DIPLO runs record model output) if present,
    otherwise ``object_annotation_category`` (how an EcoTaxa-native predicted
    archive records it). This lets the same metric score both kinds of candidate.
    """
    return o.prediction if o.prediction is not None else o.label


def _label_pairs(
    prediction: list[EcoTaxaObject], ground_truth: list[EcoTaxaObject]
) -> tuple[list[tuple[str, str]], int, int]:
    """Return (true_label, pred_label) pairs for objects present and labeled in both.

    Truth is the validated ``object_annotation_category``; the candidate's label is
    taken via :func:`predicted_label`. Also returns how many ground-truth objects
    were skipped for missing a predicted or a truth label (coverage bookkeeping).
    """
    pred_by_id = {o.object_id: o for o in prediction}
    pairs: list[tuple[str, str]] = []
    missing_pred = 0
    unlabeled_gt = 0
    for gt in ground_truth:
        if gt.label is None:
            unlabeled_gt += 1
            continue
        pred = pred_by_id.get(gt.object_id)
        pred_lbl = predicted_label(pred) if pred is not None else None
        if pred_lbl is None:
            missing_pred += 1
            continue
        pairs.append((gt.label, pred_lbl))
    return pairs, missing_pred, unlabeled_gt


def _per_class_f1(pairs: list[tuple[str, str]]) -> dict[str, dict[str, float]]:
    labels = sorted({t for t, _ in pairs} | {p for _, p in pairs})
    out: dict[str, dict[str, float]] = {}
    for lbl in labels:
        tp = sum(1 for t, p in pairs if t == lbl and p == lbl)
        fp = sum(1 for t, p in pairs if t != lbl and p == lbl)
        fn = sum(1 for t, p in pairs if t == lbl and p != lbl)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        out[lbl] = {"precision": precision, "recall": recall, "f1": f1, "support": tp + fn}
    return out


class ClassificationAccuracy(Metric):
    name = "classification_accuracy"

    def compute(self, prediction: ObjectsLike, ground_truth: ObjectsLike) -> MetricResult:
        pairs, missing_pred, unlabeled_gt = _label_pairs(
            _as_objects(prediction), _as_objects(ground_truth)
        )
        correct = sum(1 for t, p in pairs if t == p)
        total = len(pairs)
        accuracy = correct / total if total else 0.0
        return MetricResult(
            metric=self.name,
            scores={"accuracy": accuracy},
            detail={"n": total, "correct": correct,
                    "missing_prediction": missing_pred, "unlabeled_ground_truth": unlabeled_gt},
        )


class ClassificationMacroF1(Metric):
    name = "classification_macro_f1"

    def compute(self, prediction: ObjectsLike, ground_truth: ObjectsLike) -> MetricResult:
        pairs, missing_pred, unlabeled_gt = _label_pairs(
            _as_objects(prediction), _as_objects(ground_truth)
        )
        per_class = _per_class_f1(pairs)
        macro_f1 = sum(c["f1"] for c in per_class.values()) / len(per_class) if per_class else 0.0
        return MetricResult(
            metric=self.name,
            scores={"macro_f1": macro_f1},
            detail={"per_class": per_class, "n": len(pairs),
                    "missing_prediction": missing_pred, "unlabeled_ground_truth": unlabeled_gt},
        )


# --------------------------------------------------------------------------- #
# Detection metric — align by spatial overlap (IoU) within a source frame.
# --------------------------------------------------------------------------- #

def _bbox(obj: EcoTaxaObject) -> Optional[tuple[float, float, float, float]]:
    """Extract (x, y, w, h) from an object's morphometric features.

    Uses EcoTaxa's bounding-box columns (``bx``/``by`` top-left, ``width``/
    ``height``), falling back to ``x``/``y``. Returns None if unavailable.
    """
    f = obj.features
    w = f.get("width")
    h = f.get("height")
    if w is None or h is None:
        return None
    if "bx" in f and "by" in f:
        x, y = f["bx"], f["by"]
    elif "x" in f and "y" in f:
        x, y = f["x"], f["y"]
    else:
        return None
    return (float(x), float(y), float(w), float(h))


def _iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix1, iy1 = max(ax, bx), max(ay, by)
    ix2, iy2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


class DetectionPRF(Metric):
    """Detection precision / recall / F1 by greedy IoU matching per source frame.

    The source frame is read from a configurable raw column (default ``sample_id``,
    the EcoTaxa convention for grouping objects by source frame); objects without
    one are pooled into a single frame.
    """

    name = "detection_prf"

    def __init__(self, iou_threshold: float = 0.5, frame_column: str = "sample_id"):
        self.iou_threshold = iou_threshold
        self.frame_column = frame_column

    def _by_frame(self, objs: list[EcoTaxaObject]) -> dict[str, list[EcoTaxaObject]]:
        frames: dict[str, list[EcoTaxaObject]] = {}
        for o in objs:
            frame = o.raw.get(self.frame_column, "") if o.raw else ""
            frames.setdefault(frame, []).append(o)
        return frames

    def compute(self, prediction: ObjectsLike, ground_truth: ObjectsLike) -> MetricResult:
        pred_frames = self._by_frame(_as_objects(prediction))
        gt_frames = self._by_frame(_as_objects(ground_truth))

        tp = fp = fn = 0
        for frame in set(pred_frames) | set(gt_frames):
            preds = pred_frames.get(frame, [])
            gts = gt_frames.get(frame, [])
            pred_boxes = [(_bbox(p), p) for p in preds]
            gt_boxes = [(_bbox(g), g) for g in gts]

            # Candidate matches above threshold, best IoU first (greedy).
            candidates = []
            for pi, (pb, _) in enumerate(pred_boxes):
                if pb is None:
                    continue
                for gi, (gb, _) in enumerate(gt_boxes):
                    if gb is None:
                        continue
                    iou = _iou(pb, gb)
                    if iou >= self.iou_threshold:
                        candidates.append((iou, pi, gi))
            candidates.sort(reverse=True)

            used_pred: set[int] = set()
            used_gt: set[int] = set()
            for _, pi, gi in candidates:
                if pi in used_pred or gi in used_gt:
                    continue
                used_pred.add(pi)
                used_gt.add(gi)
                tp += 1
            fp += len(preds) - len(used_pred)
            fn += len(gts) - len(used_gt)

        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        return MetricResult(
            metric=self.name,
            scores={"precision": precision, "recall": recall, "f1": f1},
            detail={"tp": tp, "fp": fp, "fn": fn, "iou_threshold": self.iou_threshold},
        )
