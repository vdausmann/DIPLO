"""Build a runnable node graph from a workflow JSON — without the GUI.

The GUI is only one way to author a workflow (drag-and-drop, view examples); a
workflow is just a JSON file, and the benchmark needs to load and run one
headlessly. This module reconstructs a :class:`~diplo_lib.core.nodes.Graph` from
the same JSON the GUI saves, using the node registry, so a workflow can execute
over a dataset in CI or on a server with no screen.

The JSON layout (as written by the GUI's ``to_dict``)::

    {
      "nodes": {
        "<uuid>": {"node": {"node_type": ..., "params": {...},
                            "external_inputs": [...]}, "x": .., "y": ..},
        ...
      },
      "connections": {
        "<param_uuid>": [[param_idx, "<result_uuid>", result_idx], ...],
        ...
      }
    }
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union

from ..core.nodes import Graph, Node
from ..core.types import Serializable


@dataclass
class LoadedWorkflow:
    """A reconstructed workflow: the graph plus lookups the runner needs."""

    graph: Graph
    nodes_by_uuid: dict[str, Node]
    source_nodes: list[Node] = field(default_factory=list)

    def nodes_of_type(self, node_type: type) -> list[Node]:
        return [n for n in self.graph.nodes if isinstance(n, node_type)]


def build_workflow(state: dict, source_manager: Optional[object] = None) -> LoadedWorkflow:
    """Reconstruct a graph from a parsed workflow ``state`` dict.

    ``source_manager`` is required only if the workflow contains a ``SourceNode``
    (the runner injects a headless source here). Raises ``ValueError`` for unknown
    node types or a missing source manager.
    """
    # Importing custom_nodes registers all node classes in the Serializable
    # registry and gives us SourceNode for its special construction signature.
    from ..core.custom_nodes import SourceNode

    graph = Graph()
    nodes_by_uuid: dict[str, Node] = {}
    source_nodes: list[Node] = []

    for uuid, info in state["nodes"].items():
        node_info = info["node"]
        type_name = node_info["node_type"]
        node_cls = Serializable._registry.get(type_name)
        if node_cls is None or not (isinstance(node_cls, type) and issubclass(node_cls, Node)):
            raise ValueError(f"Unknown node type {type_name!r} in workflow")

        params = node_info.get("params") or {}
        if node_cls is SourceNode:
            if source_manager is None:
                raise ValueError(
                    "workflow contains a SourceNode but no source_manager was provided"
                )
            node = SourceNode(graph, source_manager, **params)
            source_nodes.append(node)
        else:
            node = node_cls(graph, **params)

        graph.add_node(node)

        # Restore externally-set parameter values (widgets in the GUI).
        ext_vals = node_info.get("external_inputs") or []
        external: list = []
        for i, (_, dtype) in enumerate(node.parameter_template):
            if i < len(ext_vals) and ext_vals[i] is not None:
                external.append(dtype(ext_vals[i]))
            else:
                external.append(None)
        node.external_inputs = external

        nodes_by_uuid[uuid] = node

    for param_uuid, conns in state.get("connections", {}).items():
        for param_idx, result_uuid, result_idx in conns:
            graph.connect_nodes(
                nodes_by_uuid[param_uuid], param_idx,
                nodes_by_uuid[result_uuid], result_idx,
            )

    return LoadedWorkflow(graph=graph, nodes_by_uuid=nodes_by_uuid, source_nodes=source_nodes)


def load_workflow(path: Union[str, Path], source_manager: Optional[object] = None) -> LoadedWorkflow:
    """Load a workflow JSON file and reconstruct its graph headlessly."""
    with open(path, "r") as fh:
        state = json.load(fh)
    return build_workflow(state, source_manager=source_manager)
