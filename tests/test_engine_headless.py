"""The node engine runs headless — no Qt application, no screen.

This is the guarantee that lets workflows run in CI, on a server, and inside the
benchmark runner: constructing and executing a graph must not require a GUI.
"""

from diplo_lib.core.nodes import Node, Graph
from diplo_lib.core.signals import Signal
from diplo_lib.core.types import Int


class ConstNode(Node):
    """A source node that always outputs a fixed integer."""

    def __init__(self, graph: Graph, value: int = 0):
        super().__init__(graph, [], [("out", Int)])
        self._value = value

    def compute_function(self, inputs):
        return [Int(value=self._value)]


class AddNode(Node):
    """Adds a constant to its single integer input."""

    def __init__(self, graph: Graph, base: int = 0):
        super().__init__(graph, [("in", Int)], [("out", Int)])
        self.base = base

    def compute_function(self, inputs):
        value = inputs[0].value if inputs[0] is not None else 0
        return [Int(value=value + self.base)]


def test_graph_executes_without_qt_application():
    graph = Graph()
    const = ConstNode(graph, value=5)
    add = AddNode(graph, base=3)
    graph.add_node(const)
    graph.add_node(add)
    graph.connect_nodes(add, 0, const, 0)  # add.in <- const.out

    graph.execute_workflow()

    assert add.results[0].value == 8

    # We must not have spun up a GUI application to get here.
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        return
    assert QApplication.instance() is None


def test_node_result_signal_fires_on_compute():
    graph = Graph()
    node = ConstNode(graph, value=42)
    graph.add_node(node)

    fired = []
    node.new_results.connect(lambda: fired.append(node.results[0].value))
    node.compute()

    assert fired == [42]


def test_signal_connect_disconnect_emit():
    sig = Signal()
    calls = []

    def slot(*args):
        calls.append(args)

    sig.connect(slot)
    sig.connect(slot)  # duplicate ignored
    sig.emit(1, 2)
    assert calls == [(1, 2)]

    sig.disconnect(slot)
    sig.emit(3)
    assert calls == [(1, 2)]  # no further calls after disconnect

    sig.disconnect(slot)  # disconnecting a missing slot is a no-op, not an error
