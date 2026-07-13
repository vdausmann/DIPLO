"""End-to-end test of the EcoTaxaExportNode (detections -> EcoTaxa archive)."""

import cv2 as cv
import numpy as np

from diplo_lib.core.custom_nodes import EcoTaxaExportNode
from diplo_lib.core.nodes import Graph
from diplo_lib.core.types import Contours, GrayScaleImage, Int, Labels, String
from diplo_lib.eval import load_ecotaxa_export


def _image_with_two_blobs():
    img = np.zeros((100, 200), dtype=np.uint8)
    cv.rectangle(img, (10, 10), (40, 40), 255, -1)
    cv.rectangle(img, (120, 50), (170, 90), 255, -1)
    return img


def _run_node(tmp_path, predictions):
    img = _image_with_two_blobs()
    contours, _ = cv.findContours(img, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)

    graph = Graph()
    node = EcoTaxaExportNode(graph)
    graph.add_node(node)
    node.external_inputs[0] = GrayScaleImage(value=img)
    node.external_inputs[1] = Contours(value=list(contours))
    node.external_inputs[2] = Labels(value=predictions) if predictions is not None else None
    node.external_inputs[3] = String(value=str(tmp_path / "out"))
    node.external_inputs[4] = String(value="frame_007.png")
    node.external_inputs[5] = Int(value=10)   # min area
    node.external_inputs[6] = Int(value=2)    # padding
    node.external_inputs[7] = Int(value=0)    # no upload
    node.external_inputs[8] = String(value="")
    node.compute()
    return node


def test_export_node_writes_predicted_archive(tmp_path):
    node = _run_node(tmp_path, predictions=["Copepoda", "Asteroidea"])
    archive_dir, count, status = node.results
    assert count.value == 2

    exp = load_ecotaxa_export(tmp_path / "out")
    assert len(exp) == 2

    # Predictions land in object_prediction; ground-truth category stays empty.
    assert sorted(o.prediction for o in exp.objects) == ["Asteroidea", "Copepoda"]
    assert all(o.label is None for o in exp.objects)

    # All zooprocess morphometrics + bbox for detection scoring are present.
    o = exp.objects[0]
    for key in ("area_exc", "major", "minor", "circ.", "bx", "by", "width", "height", "solidity"):
        assert key in o.features, key

    # Source frame recorded in sample_id.
    assert all(o.raw["sample_id"] == "frame_007.png" for o in exp.objects)
    assert all(o.image_exists for o in exp.objects)


def test_export_node_unclassified_when_no_predictions(tmp_path):
    node = _run_node(tmp_path, predictions=None)
    assert node.results[1].value == 2
    exp = load_ecotaxa_export(tmp_path / "out")
    assert all(o.prediction is None for o in exp.objects)  # OpenCV path: unclassified


def test_export_node_registered_in_node_registry():
    from diplo_lib.core.types import Serializable
    assert Serializable._registry.get("EcoTaxaExportNode") is EcoTaxaExportNode
