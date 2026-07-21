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
from .metrics import (
    Metric,
    MetricResult,
    available_metrics,
    get_metric,
    register_metric,
)
from .workflow import LoadedWorkflow, build_workflow, load_workflow
from .runner import BenchmarkRun, DirectorySource, run_workflow, run_workflow_over_directory
from .compare import ComparisonResult, compare, plot_comparison
from .classify import classify_export, vit_classifier
from .dataset import (
    DatasetStats,
    ImageStats,
    analyse_directory,
    analyse_ecotaxa_export,
    plot_stat,
)

__all__ = [
    "LoadedWorkflow",
    "build_workflow",
    "load_workflow",
    "BenchmarkRun",
    "DirectorySource",
    "run_workflow",
    "run_workflow_over_directory",
    "ComparisonResult",
    "compare",
    "plot_comparison",
    "classify_export",
    "vit_classifier",
    "DatasetStats",
    "ImageStats",
    "analyse_directory",
    "analyse_ecotaxa_export",
    "plot_stat",
    "EcoTaxaObject",
    "EcoTaxaExport",
    "EcoTaxaWriteRecord",
    "load_ecotaxa_export",
    "write_ecotaxa_export",
    "Metric",
    "MetricResult",
    "available_metrics",
    "get_metric",
    "register_metric",
]
