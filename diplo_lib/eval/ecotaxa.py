"""Ingest EcoTaxa exports as labeled datasets for DIPLO.

An EcoTaxa export is a folder (optionally zipped) containing object image ROIs
plus a tab-separated ``ecotaxa_*.tsv`` table with one row per object. The table
carries, among many fields:

* ``img_file_name``               – image path relative to the archive root
* ``object_id``                   – unique object identifier
* ``object_annotation_status``    – e.g. ``validated`` / ``predicted`` / ``dubious``
* ``object_annotation_category``  – the validated label, in ``name<ancestor`` display form
* ``object_annotation_hierarchy`` – full taxonomic lineage ``A>B>C``
* ``object_prediction``           – model prediction (custom column; empty if none)
* ``object_*``                    – morphometric features (area, major, circ., ...)

This module both **reads** such exports (:func:`load_ecotaxa_export` →
:class:`EcoTaxaObject` records with resolved image paths, a cleaned ground-truth
``label``, and numeric morphometrics) and **writes** them
(:func:`write_ecotaxa_export`), so the EcoTaxa layout is DIPLO's common
interchange format between stages: a detection step emits an export, which the
classification step and/or the benchmark then consume. It is Qt-free and light on
dependencies so it can run in CI.

The reference for the API/upload side of EcoTaxa lives in ``upload_to_ecotaxa.py``
at the project root.
"""

from __future__ import annotations

import csv
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# Columns that are identifiers/text even though they share the ``object_`` prefix,
# so they must never be treated as numeric morphometric features.
_NON_FEATURE_OBJECT_COLUMNS = {
    "object_id",
    "object_link",
    "object_date",
    "object_time",
    "object_annotation_status",
    "object_annotation_person_name",
    "object_annotation_person_email",
    "object_annotation_date",
    "object_annotation_time",
    "object_annotation_category",
    "object_annotation_hierarchy",
    "object_prediction",
    # Acquisition/geolocation metadata that is numeric but not a shape descriptor.
    "object_lat",
    "object_lon",
    "object_depth_min",
    "object_depth_max",
    "object_vig_left_position",
    "object_vig_top_position",
}

_TYPE_ROW_RE = re.compile(r"^\[[tf]\]$")


def _clean_label(category_raw: str) -> Optional[str]:
    """Turn an EcoTaxa ``object_annotation_category`` into a plain label.

    EcoTaxa displays categories as ``name<ancestor`` (e.g. ``Asteroidea<Asterozoa``);
    the leftmost token is the actual taxon. Empty categories map to ``None``.
    """
    if category_raw is None:
        return None
    category_raw = category_raw.strip()
    if not category_raw:
        return None
    return category_raw.split("<", 1)[0].strip() or None


def _maybe_float(value: str) -> Optional[float]:
    if value is None:
        return None
    value = value.strip()
    if value == "":
        return None
    try:
        return float(value)
    except ValueError:
        return None


@dataclass
class EcoTaxaObject:
    """One annotated object from an EcoTaxa export."""

    object_id: str
    img_file_name: str
    image_path: Optional[Path]  # absolute path on disk, or None if the file is missing
    label: Optional[str]  # cleaned ground-truth taxon (object_annotation_category), or None
    category_raw: str  # original ``name<ancestor`` string
    hierarchy: str  # full ``A>B>C`` lineage
    annotation_status: str  # e.g. "validated"
    prediction: Optional[str] = None  # model label (object_prediction), or None if empty
    features: dict[str, float] = field(default_factory=dict)  # numeric object_* morphometrics
    raw: dict[str, str] = field(default_factory=dict)  # every column, unparsed

    @property
    def is_validated(self) -> bool:
        return self.annotation_status.strip().lower() == "validated"

    @property
    def image_exists(self) -> bool:
        return self.image_path is not None and self.image_path.exists()


@dataclass
class EcoTaxaExport:
    """A loaded EcoTaxa export: its root directory, the TSV, and the objects."""

    root: Path
    tsv_path: Path
    objects: list[EcoTaxaObject]

    def __len__(self) -> int:
        return len(self.objects)

    def validated(self) -> list[EcoTaxaObject]:
        """Objects with a human-validated label — the trustworthy ground truth."""
        return [o for o in self.objects if o.is_validated and o.label is not None]

    def with_images(self) -> list[EcoTaxaObject]:
        """Objects whose image file actually exists on disk."""
        return [o for o in self.objects if o.image_exists]

    def labels(self) -> list[str]:
        return sorted({o.label for o in self.objects if o.label is not None})

    def label_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for o in self.objects:
            if o.label is not None:
                counts[o.label] = counts.get(o.label, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def _find_tsv(root: Path) -> Path:
    """Locate the ``ecotaxa*.tsv`` table within an export directory."""
    candidates = sorted(root.rglob("ecotaxa*.tsv"))
    if not candidates:
        # Fall back to any single .tsv in the tree.
        candidates = sorted(root.rglob("*.tsv"))
    if not candidates:
        raise FileNotFoundError(f"No ecotaxa*.tsv table found under {root}")
    return candidates[0]


def _resolve_root(path: Path, extract_to: Optional[Path]) -> Path:
    """Return a directory root for the export, extracting the zip if needed."""
    if path.is_dir():
        return path
    if zipfile.is_zipfile(path):
        dest = Path(extract_to) if extract_to is not None else path.with_name(path.stem + "_data")
        # Only extract if we have not already done so (idempotent, cheap on reruns).
        already = dest.exists() and any(dest.rglob("ecotaxa*.tsv"))
        if not already:
            dest.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(path) as zf:
                zf.extractall(dest)
        return dest
    raise ValueError(f"{path} is neither a directory nor a zip archive")


def load_ecotaxa_export(
    path: str | Path,
    extract_to: Optional[str | Path] = None,
    validated_only: bool = False,
) -> EcoTaxaExport:
    """Load an EcoTaxa export from a directory or a ``.zip`` archive.

    Args:
        path: Path to the export directory or zip file.
        extract_to: Where to unpack a zip. Defaults to ``<zip>_data`` next to it.
            Ignored when ``path`` is already a directory.
        validated_only: If True, keep only human-validated, labeled objects.

    Returns:
        An :class:`EcoTaxaExport` with resolved image paths and parsed features.
    """
    path = Path(path)
    root = _resolve_root(path, Path(extract_to) if extract_to is not None else None)
    tsv_path = _find_tsv(root)
    base_dir = tsv_path.parent  # img_file_name is relative to the table's location

    objects: list[EcoTaxaObject] = []
    with open(tsv_path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        fieldnames = reader.fieldnames or []
        feature_columns = [
            c
            for c in fieldnames
            if c.startswith("object_") and c not in _NON_FEATURE_OBJECT_COLUMNS
        ]

        for row in reader:
            # Skip an optional EcoTaxa "[t]/[f]" column-type row if present.
            non_empty = [v for v in row.values() if v not in (None, "")]
            if non_empty and all(_TYPE_ROW_RE.match(v.strip()) for v in non_empty):
                continue

            img_file_name = (row.get("img_file_name") or "").strip()
            image_path = (base_dir / img_file_name) if img_file_name else None
            if image_path is not None:
                image_path = image_path if image_path.exists() else None

            category_raw = (row.get("object_annotation_category") or "").strip()
            label = _clean_label(category_raw)

            features: dict[str, float] = {}
            for col in feature_columns:
                val = _maybe_float(row.get(col, ""))
                if val is not None:
                    features[col[len("object_"):]] = val

            obj = EcoTaxaObject(
                object_id=(row.get("object_id") or "").strip(),
                img_file_name=img_file_name,
                image_path=image_path,
                label=label,
                category_raw=category_raw,
                hierarchy=(row.get("object_annotation_hierarchy") or "").strip(),
                annotation_status=(row.get("object_annotation_status") or "").strip(),
                prediction=_clean_label(row.get("object_prediction") or ""),
                features=features,
                raw=dict(row),
            )
            objects.append(obj)

    export = EcoTaxaExport(root=root, tsv_path=tsv_path, objects=objects)

    if validated_only:
        export.objects = export.validated()

    return export


# Base columns and their EcoTaxa type codes ("[t]" text, "[f]" float), in order.
# Every column is level-prefixed (img_/object_/sample_) per the EcoTaxa convention.
# Model predictions go in the custom `object_prediction` column so they never
# overwrite `object_annotation_category`, which is reserved for validated truth.
_WRITE_BASE_COLUMNS: list[tuple[str, str]] = [
    ("img_file_name", "[t]"),
    ("img_rank", "[f]"),
    ("object_id", "[t]"),
    ("object_annotation_category", "[t]"),
    ("object_annotation_status", "[t]"),
    ("object_annotation_hierarchy", "[t]"),
    ("object_prediction", "[t]"),
    ("sample_id", "[t]"),
]


@dataclass
class EcoTaxaWriteRecord:
    """One object to write into an EcoTaxa export.

    Provide the crop either as an in-memory array (``image``, saved as PNG) or as
    an existing file to copy (``image_path``). ``prediction`` is the model label
    (``object_prediction`` — empty when there is none yet); ``category`` is the
    validated ground-truth label (``object_annotation_category``). ``sample_id``
    identifies the source frame, which the detection benchmark groups crops by.
    ``features`` are morphometrics written as ``object_<name>`` columns (put a
    bounding box here as ``bx``/``by``/``width``/``height`` for detection scoring).
    """

    object_id: str
    image: Optional["object"] = None  # np.ndarray crop, or None if image_path is given
    image_path: Optional[Path] = None
    prediction: Optional[str] = None  # -> object_prediction (empty if no prediction)
    category: Optional[str] = None  # -> object_annotation_category (validated ground truth)
    status: str = ""  # -> object_annotation_status (e.g. "predicted", "validated", "")
    hierarchy: str = ""  # -> object_annotation_hierarchy
    sample_id: str = ""  # -> sample_id (source frame)
    features: dict[str, float] = field(default_factory=dict)  # -> object_<name> columns
    extra: dict[str, str] = field(default_factory=dict)  # any additional columns verbatim


def write_ecotaxa_export(
    records: list[EcoTaxaWriteRecord],
    dest: str | Path,
    tsv_name: str = "ecotaxa_export.tsv",
    images_subdir: str = "images",
    image_ext: str = "png",
    include_type_row: bool = True,
) -> Path:
    """Write records to an EcoTaxa-format export (image folder + ``ecotaxa_*.tsv``).

    Follows the EcoTaxa TSV convention: level-prefixed columns, the mandatory
    ``img_file_name`` and ``object_id``, and (by default) the ``[t]``/``[f]`` type
    row on line 2 for a clean import. This is the inverse of
    :func:`load_ecotaxa_export`; an export written here loads back with matching
    ids, predictions, categories, and features. Returns the path to the TSV.
    """
    dest = Path(dest)
    img_dir = dest / images_subdir
    img_dir.mkdir(parents=True, exist_ok=True)

    # Stable column order: base, then the union of feature columns, then extras.
    feature_names: list[str] = []
    extra_names: list[str] = []
    for r in records:
        for k in r.features:
            if k not in feature_names:
                feature_names.append(k)
        for k in r.extra:
            if k not in extra_names:
                extra_names.append(k)
    feature_names.sort()

    base_columns = [c for c, _ in _WRITE_BASE_COLUMNS]
    feature_columns = [f"object_{n}" for n in feature_names]
    header = base_columns + feature_columns + extra_names

    # EcoTaxa type row: features are numeric, everything else defaults to text.
    types = {c: t for c, t in _WRITE_BASE_COLUMNS}
    for c in feature_columns:
        types[c] = "[f]"
    for c in extra_names:
        types[c] = "[t]"

    rows: list[dict[str, str]] = []
    for r in records:
        rel_img = f"{images_subdir}/{r.object_id}.{image_ext}"
        if r.image is not None:
            import cv2 as cv  # local import keeps module import light

            cv.imwrite(str(dest / rel_img), r.image)
        elif r.image_path is not None:
            import shutil

            src = Path(r.image_path)
            rel_img = f"{images_subdir}/{r.object_id}{src.suffix or '.' + image_ext}"
            shutil.copyfile(src, dest / rel_img)
        else:
            raise ValueError(f"record {r.object_id!r} has neither image nor image_path")

        row = {
            "img_file_name": rel_img,
            "img_rank": "1",
            "object_id": r.object_id,
            "object_annotation_category": r.category or "",
            "object_annotation_status": r.status,
            "object_annotation_hierarchy": r.hierarchy,
            "object_prediction": r.prediction or "",
            "sample_id": r.sample_id,
        }
        for name in feature_names:
            # str(float(...)) avoids numpy scalar reprs like "np.float64(7.0)"
            row[f"object_{name}"] = "" if name not in r.features else str(float(r.features[name]))
        for name in extra_names:
            row[name] = r.extra.get(name, "")
        rows.append(row)

    tsv_path = dest / tsv_name
    with open(tsv_path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=header, delimiter="\t")
        writer.writeheader()
        if include_type_row:
            writer.writerow(types)
        writer.writerows(rows)

    return tsv_path
