"""Produce prediction archives: classify an EcoTaxa export's crops.

For classification benchmarking, a *candidate* is an EcoTaxa archive whose
``object_prediction`` column holds a model's labels. This module makes such
candidates: :func:`classify_export` runs a classifier over the crops of an
existing export and writes a new export with predictions filled in, preserving
object ids, the validated ``object_annotation_category`` (ground truth), sample
ids, and morphometrics. The result feeds straight into
:func:`diplo_lib.eval.compare`.

The classifier is a **plug-in** — any callable ``paths -> predictions`` — so you
can benchmark your own models, and so the plumbing is testable without heavy
dependencies. :func:`vit_classifier` builds one from the fine-tuned ViT, reusing
``ClassificationNode``'s training-matched preprocessing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional, Sequence, Union

from .ecotaxa import EcoTaxaExport, EcoTaxaWriteRecord, load_ecotaxa_export, write_ecotaxa_export

# A classifier maps a batch of image paths to a batch of predictions. Each
# prediction is a label string, a dict with at least {"label": ...} (optionally
# "probability"), or None if the crop could not be classified.
Prediction = Union[str, dict, None]
Classifier = Callable[[Sequence[Path]], Sequence[Prediction]]


def _label_and_score(pred: Prediction) -> tuple[Optional[str], Optional[float]]:
    if pred is None:
        return None, None
    if isinstance(pred, dict):
        label = pred.get("label")
        score = pred.get("probability")
        return (str(label) if label is not None else None,
                float(score) if score is not None else None)
    return str(pred), None


def classify_export(
    source: Union[str, Path, EcoTaxaExport],
    classifier: Classifier,
    output_dir: Union[str, Path],
    keep_category: bool = True,
) -> Path:
    """Classify the crops of an EcoTaxa export into a new prediction archive.

    Args:
        source: an EcoTaxa export (path/zip) or loaded export of object crops.
        classifier: callable mapping a list of image paths to predictions.
        output_dir: where to write the prediction archive.
        keep_category: keep the validated ``object_annotation_category`` (ground
            truth) in the output, so it is self-contained for comparison.

    Returns:
        Path to the written ``ecotaxa_*.tsv``.
    """
    export = source if isinstance(source, EcoTaxaExport) else load_ecotaxa_export(source)
    objects = [o for o in export.objects if o.image_exists]

    predictions = list(classifier([o.image_path for o in objects]))
    if len(predictions) != len(objects):
        raise ValueError(
            f"classifier returned {len(predictions)} predictions for {len(objects)} crops"
        )

    records = []
    for o, pred in zip(objects, predictions):
        label, score = _label_and_score(pred)
        extra = {"object_prediction_score": f"{score:.6g}"} if score is not None else {}
        records.append(EcoTaxaWriteRecord(
            object_id=o.object_id,
            image_path=o.image_path,
            prediction=label,
            category=o.label if keep_category else None,
            status=o.annotation_status,
            hierarchy=o.hierarchy,
            sample_id=o.raw.get("sample_id", "") if o.raw else "",
            features=o.features,
            extra=extra,
        ))
    return write_ecotaxa_export(records, output_dir)


def vit_classifier(
    model_id: str = "Veit/diplo-vit-plankton",
    temperature: float = 1.0,
    batch_size: int = 64,
    device: Optional[str] = None,
) -> Classifier:
    """Build a classifier callable from a fine-tuned ViT (loaded lazily, once).

    Reuses ``ClassificationNode``'s preprocessing so predictions match the model's
    training routine. torch/transformers are imported only when the returned
    callable is first used, keeping module import light.
    """
    state: dict = {}

    def _ensure_loaded():
        if "model" in state:
            return
        import torch
        try:
            from transformers import ViTForImageClassification
        except ImportError:
            from transformers.models.vit import ViTForImageClassification
        from ..core.nodes import Graph
        from ..core.custom_nodes import ClassificationNode

        model = ViTForImageClassification.from_pretrained(model_id)
        if device is not None:
            dev = torch.device(device)
        elif torch.cuda.is_available():
            dev = torch.device("cuda")
        elif torch.backends.mps.is_available():
            dev = torch.device("mps")
        else:
            dev = torch.device("cpu")
        model.to(dev)
        model.eval()
        state["model"] = model
        state["device"] = dev
        state["preprocess"] = ClassificationNode(Graph()).custom_image_processor

    def classify(paths: Sequence[Path]) -> list[Prediction]:
        import torch
        from PIL import Image

        _ensure_loaded()
        model, dev, preprocess = state["model"], state["device"], state["preprocess"]

        results: list[Prediction] = [None] * len(paths)
        prepared = []  # (original index, tensor)
        for i, p in enumerate(paths):
            tensor = preprocess(Image.open(p))
            if tensor is not None:
                prepared.append((i, tensor))

        for start in range(0, len(prepared), batch_size):
            chunk = prepared[start:start + batch_size]
            batch = torch.stack([t for _, t in chunk]).to(dev)
            with torch.no_grad():
                logits = model(pixel_values=batch).logits / temperature
            probs = torch.softmax(logits, dim=-1)
            top_p, top_i = torch.max(probs, dim=-1)
            for (idx, _), label_idx, prob in zip(chunk, top_i.tolist(), top_p.tolist()):
                results[idx] = {"label": model.config.id2label[label_idx], "probability": prob}
        return results

    return classify
