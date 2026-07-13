"""Tests for headless workflow loading (diplo_lib.eval.workflow)."""

import json
from pathlib import Path

import pytest

from diplo_lib.core.nodes import Graph, Node
from diplo_lib.core.types import Int
from diplo_lib.eval import build_workflow, load_workflow

WORKFLOWS = Path(__file__).parent.parent / "Workflows"


# Node classes for a self-contained synthetic workflow (register on definition).
class WFConstNode(Node):  # unique names avoid registry clashes with other test nodes
    def __init__(self, graph: Graph, value: int = 0):
        super().__init__(graph, [], [("out", Int)])
        self._value = value

    def compute_function(self, inputs):
        return [Int(value=self._value)]


class WFAddNode(Node):
    def __init__(self, graph: Graph, base: int = 0):
        super().__init__(graph, [("in", Int)], [("out", Int)])
        self.base = base

    def compute_function(self, inputs):
        value = inputs[0].value if inputs[0] is not None else 0
        return [Int(value=value + self.base)]


def test_build_and_execute_synthetic_workflow_headless():
    state = {
        "nodes": {
            "u1": {"node": {"node_type": "WFConstNode", "params": {"value": 5},
                            "external_inputs": []}, "x": 0, "y": 0},
            "u2": {"node": {"node_type": "WFAddNode", "params": {"base": 3},
                            "external_inputs": [None]}, "x": 0, "y": 0},
        },
        "connections": {"u2": [[0, "u1", 0]]},
    }
    wf = build_workflow(state)
    wf.graph.execute_workflow()

    add = wf.nodes_by_uuid["u2"]
    assert add.results[0].value == 8
    assert wf.nodes_of_type(Node)  # helper works


def test_unknown_node_type_raises():
    state = {"nodes": {"u1": {"node": {"node_type": "NoSuchNode", "params": {},
                                       "external_inputs": []}, "x": 0, "y": 0}},
             "connections": {}}
    with pytest.raises(ValueError, match="Unknown node type"):
        build_workflow(state)


def test_source_node_requires_source_manager():
    state = {"nodes": {"u1": {"node": {"node_type": "SourceNode",
                                       "params": {"n_frames": 1, "grayscale_mode": False},
                                       "external_inputs": [None]}, "x": 0, "y": 0}},
             "connections": {}}
    with pytest.raises(ValueError, match="SourceNode"):
        build_workflow(state)


def test_real_workflow_reconstructs_types_and_connections():
    class StubSource:
        def get_number_of_frames(self):
            return 0

    wf_path = WORKFLOWS / "bloodcells.json"
    if not wf_path.exists():
        pytest.skip("bloodcells.json not present")

    wf = load_workflow(wf_path, source_manager=StubSource())
    state = json.loads(wf_path.read_text())

    # Same number of nodes, reconstructed with the right registered classes.
    assert len(wf.nodes_by_uuid) == len(state["nodes"])
    type_names = sorted(type(n).__name__ for n in wf.graph.nodes)
    expected = sorted(v["node"]["node_type"] for v in state["nodes"].values())
    assert type_names == expected

    # The one SourceNode was routed through the source_manager path.
    assert len(wf.source_nodes) == 1

    # Connections were wired: total edges match the JSON.
    edges_json = sum(len(v) for v in state["connections"].values())
    edges_built = sum(1 for targets in wf.graph.connections.values() for t in targets if t is not None)
    assert edges_built == edges_json
