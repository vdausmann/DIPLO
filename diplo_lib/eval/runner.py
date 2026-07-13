"""Run a workflow over a whole dataset directory, headless, and collect its output.

This closes the benchmark loop: point the runner at a dataset directory and a
loaded workflow whose designated output is an :class:`EcoTaxaExportNode`; it feeds
each image through the graph (via a Qt-free :class:`DirectorySource` that stands in
for the GUI's source manager), and combines the per-frame archives into one
EcoTaxa export that a metric can then score.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

import cv2 as cv

from ..core.types import ColorImage, GrayScaleImage, Int, String
from .ecotaxa import EcoTaxaObject, EcoTaxaWriteRecord, load_ecotaxa_export, write_ecotaxa_export
from .workflow import LoadedWorkflow, load_workflow

_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


class DirectorySource:
    """A Qt-free image-directory source implementing the SourceNode interface.

    Provides just the two methods :class:`SourceNode` calls —
    ``get_number_of_frames`` and ``get_next_n_frames`` — so a workflow can be run
    over a folder of images without the GUI's Qt ``SourceManager``.
    """

    def __init__(self, directory: Union[str, Path]):
        self.directory = Path(directory)
        self.files = sorted(
            p for p in self.directory.iterdir()
            if p.is_file() and p.suffix.lower() in _IMAGE_EXTENSIONS
        )
        self.current_frame_idx = 0

    def get_number_of_frames(self) -> int:
        return len(self.files)

    def filename(self, idx: int) -> str:
        return self.files[idx].name

    def get_next_n_frames(self, n: int, offset: int = 0, grayscale: bool = False):
        frames = []
        for k in range(n):
            idx = self.current_frame_idx + offset + k
            if idx < 0 or idx >= len(self.files):
                frames.append(GrayScaleImage(value=None) if grayscale else ColorImage(value=None))
                continue
            flag = cv.IMREAD_GRAYSCALE if grayscale else cv.IMREAD_COLOR
            img = cv.imread(str(self.files[idx]), flag)
            frames.append(GrayScaleImage(value=img) if grayscale else ColorImage(value=img))
        return frames


@dataclass
class BenchmarkRun:
    """The result of running one workflow over a dataset."""

    workflow_name: str
    export_dir: Path  # combined EcoTaxa archive (images + ecotaxa_*.tsv)
    n_frames: int
    n_objects: int


def _object_to_record(o: EcoTaxaObject) -> EcoTaxaWriteRecord:
    """Rebuild a write record from a loaded object (for combining per-frame archives)."""
    return EcoTaxaWriteRecord(
        object_id=o.object_id,
        image_path=o.image_path,
        prediction=o.prediction,
        category=o.label,
        status=o.annotation_status,
        hierarchy=o.hierarchy,
        sample_id=o.raw.get("sample_id", "") if o.raw else "",
        features=o.features,
    )


def run_workflow(
    wf: LoadedWorkflow,
    source: DirectorySource,
    output_dir: Union[str, Path],
    name: str = "workflow",
    limit: Optional[int] = None,
) -> BenchmarkRun:
    """Run a loaded workflow across all images in ``source``, combining the output.

    The workflow must contain exactly one :class:`EcoTaxaExportNode` (its designated
    output). Each frame is written to a temporary per-frame archive; those are then
    merged into a single EcoTaxa export at ``output_dir``.
    """
    from ..core.custom_nodes import EcoTaxaExportNode  # lazy: heavy deps, registers nodes

    output_nodes = wf.nodes_of_type(EcoTaxaExportNode)
    if not output_nodes:
        raise ValueError("workflow has no EcoTaxaExportNode (the designated output node)")
    out = output_nodes[0]

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    n = source.get_number_of_frames()
    if limit is not None:
        n = min(n, limit)

    all_objects: list[EcoTaxaObject] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)
        for i in range(n):
            for src_node in wf.source_nodes:
                src_node.external_inputs[0] = Int(value=i)  # Offset -> frame i

            frame_dir = tmp_root / f"{i:06d}"
            out.external_inputs[3] = String(value=str(frame_dir))       # Output Dir
            out.external_inputs[4] = String(value=source.filename(i))   # Source Frame -> sample_id
            out.external_inputs[7] = Int(value=0)                       # Upload off (runner controls it)

            wf.graph.execute_workflow()

            if frame_dir.exists() and any(frame_dir.glob("ecotaxa*.tsv")):
                all_objects.extend(load_ecotaxa_export(frame_dir).objects)

        # Combine per-frame archives into one export while the crops still exist.
        write_ecotaxa_export([_object_to_record(o) for o in all_objects], output_dir)

    return BenchmarkRun(
        workflow_name=name,
        export_dir=output_dir,
        n_frames=n,
        n_objects=len(all_objects),
    )


def run_workflow_over_directory(
    workflow_path: Union[str, Path],
    dataset_dir: Union[str, Path],
    output_dir: Union[str, Path],
    limit: Optional[int] = None,
) -> BenchmarkRun:
    """Load a workflow JSON and run it over a dataset directory, headless."""
    source = DirectorySource(dataset_dir)
    wf = load_workflow(workflow_path, source_manager=source)
    return run_workflow(wf, source, output_dir, name=Path(workflow_path).stem, limit=limit)
