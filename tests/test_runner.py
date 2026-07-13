"""End-to-end test of the headless dataset runner."""

import cv2 as cv
import numpy as np

from diplo_lib.core.custom_nodes import (
    EcoTaxaExportNode,
    FindContoursNode,
    SourceNode,
    ThresholdNode,
)
from diplo_lib.core.nodes import Graph
from diplo_lib.eval import (
    DirectorySource,
    EcoTaxaWriteRecord,
    get_metric,
    load_ecotaxa_export,
    run_workflow,
    write_ecotaxa_export,
)
from diplo_lib.eval.workflow import LoadedWorkflow


def _write_blob_image(path, cx):
    img = np.zeros((100, 200), dtype=np.uint8)
    cv.rectangle(img, (cx, 30), (cx + 40, 70), 255, -1)  # one ~40x40 blob
    cv.imwrite(str(path), img)


def _build_detection_workflow(source):
    graph = Graph()
    src = SourceNode(graph, source, n_frames=1, grayscale_mode=True)
    thr = ThresholdNode(graph)
    fc = FindContoursNode(graph)
    ex = EcoTaxaExportNode(graph)
    for n in (src, thr, fc, ex):
        graph.add_node(n)

    graph.connect_nodes(thr, 0, src, 0)   # threshold.Image  <- source.Image
    graph.connect_nodes(fc, 0, thr, 0)    # findcontours.Input <- threshold.Result
    graph.connect_nodes(ex, 0, src, 0)    # export.Image     <- source.Image
    graph.connect_nodes(ex, 1, fc, 2)     # export.Contours  <- findcontours.Contours
    return LoadedWorkflow(graph=graph, nodes_by_uuid={}, source_nodes=[src])


def test_run_workflow_over_directory(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    for k, cx in enumerate((10, 80, 140)):
        _write_blob_image(data / f"img_{k}.png", cx)

    source = DirectorySource(data)
    wf = _build_detection_workflow(source)

    run = run_workflow(wf, source, tmp_path / "out", name="detect")

    assert run.n_frames == 3
    assert run.n_objects == 3  # one blob per frame

    exp = load_ecotaxa_export(tmp_path / "out")
    assert len(exp) == 3
    # Every frame contributed, tagged by sample_id.
    assert {o.raw["sample_id"] for o in exp.objects} == {"img_0.png", "img_1.png", "img_2.png"}
    # Crops and morphometrics made it into the combined archive.
    assert all(o.image_exists for o in exp.objects)
    assert all("area_exc" in o.features for o in exp.objects)
    # No predictions in this OpenCV-only pipeline.
    assert all(o.prediction is None for o in exp.objects)


def test_run_workflow_respects_limit(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    for k, cx in enumerate((10, 80, 140)):
        _write_blob_image(data / f"img_{k}.png", cx)

    source = DirectorySource(data)
    wf = _build_detection_workflow(source)
    run = run_workflow(wf, source, tmp_path / "out", limit=2)
    assert run.n_frames == 2
    assert run.n_objects == 2


def test_full_build_run_measure_loop(tmp_path):
    """The paper's core mechanism, end to end: run a workflow, then score it."""
    blobs = {0: 10, 1: 80, 2: 140}
    data = tmp_path / "data"
    data.mkdir()
    for k, cx in blobs.items():
        _write_blob_image(data / f"img_{k}.png", cx)

    # Ground-truth export: one known box per frame, keyed by the same sample_id.
    gt_records = [
        EcoTaxaWriteRecord(
            object_id=f"gt_{k}",
            image=np.zeros((5, 5, 3), dtype=np.uint8),
            category="blob",
            status="validated",
            sample_id=f"img_{k}.png",
            features={"bx": cx, "by": 30, "width": 40, "height": 40},
        )
        for k, cx in blobs.items()
    ]
    write_ecotaxa_export(gt_records, tmp_path / "gt")
    ground_truth = load_ecotaxa_export(tmp_path / "gt")

    # Run the detection workflow over the dataset -> prediction export.
    source = DirectorySource(data)
    wf = _build_detection_workflow(source)
    run_workflow(wf, source, tmp_path / "pred", name="detect")
    prediction = load_ecotaxa_export(tmp_path / "pred")

    # Score detections against ground truth by IoU per source frame.
    result = get_metric("detection_prf").compute(prediction, ground_truth)
    assert result.detail["tp"] == 3
    assert result.scores["precision"] == 1.0
    assert result.scores["recall"] == 1.0
    assert result.scores["f1"] == 1.0
