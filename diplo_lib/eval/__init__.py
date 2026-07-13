"""Headless evaluation and comparison layer for DIPLO.

This package contains the non-GUI machinery that makes pipeline and model
changes *measurable*: dataset ingestion (with ground-truth labels), a metric
registry, and side-by-side comparison of workflow variants on fixed data.

It is deliberately Qt-free so it can run in CI, in scripts, and headless on a
server, and so its outputs are reproducible for the paper.
"""

from .ecotaxa import (
    EcoTaxaObject,
    EcoTaxaExport,
    EcoTaxaWriteRecord,
    load_ecotaxa_export,
    write_ecotaxa_export,
)

__all__ = [
    "EcoTaxaObject",
    "EcoTaxaExport",
    "EcoTaxaWriteRecord",
    "load_ecotaxa_export",
    "write_ecotaxa_export",
]
