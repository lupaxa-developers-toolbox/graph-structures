"""Graph search, paths, components, and cycles."""

from __future__ import annotations

import pytest

from lupaxa.graph_structures import CycleError, EdgeNotFoundError, Graph, NegativeCycleError, NoPathError, VertexNotFoundError


def test_undirected_graph_stores_both_directions() -> None:
    graph = Graph()
    graph.add_edge("a", "b")
    graph.add_edge("a", "c", weight=4)
    graph.add_vertex("d")
    assert list(graph) == ["a", "b", "c", "d"]
    assert len(graph) == 4
    assert "b" in graph
    assert graph.neighbors("a") == ("b", "c")
    assert graph.neighbors("b") == ("a",)
    assert graph.bfs("a") == ["a", "b", "c"]
    assert graph.dfs("a") == ["a", "b", "c"]
    assert graph.shortest_path("b", "c") == ["b", "a", "c"]
    assert graph.connected_components() == [["a", "b", "c"], ["d"]]
    assert graph.has_cycle() is False
    assert graph.visualize() == "\n".join(["a -- b, c (4)", "b -- a", "c -- a (4)", "d"])
    graph.remove_edge("a", "b")
    assert graph.neighbors("a") == ("c",)
    assert graph.neighbors("b") == ()
    graph.remove_vertex("c")
    assert "c" not in graph
    assert graph.neighbors("a") == ()


def test_directed_search_path_and_order() -> None:
    graph = Graph(directed=True)
    graph.add_edge("a", "b")
    graph.add_edge("a", "c")
    graph.add_edge("b", "d")
    graph.add_edge("c", "d", weight=0.5)
    assert graph.neighbors("b") == ("d",)
    assert graph.bfs("a") == ["a", "b", "c", "d"]
    assert graph.dfs("a") == ["a", "b", "d", "c"]
    assert graph.shortest_path("a", "d") == ["a", "c", "d"]
    assert graph.shortest_path("a", "a") == ["a"]
    assert graph.topological_order() == ["a", "b", "c", "d"]
    assert graph.has_cycle() is False
    assert graph.visualize() == "\n".join(["a -> b, c", "b -> d", "c -> d (0.5)", "d"])
    with pytest.raises(NoPathError, match="No path from 'd' to 'a'."):
        graph.shortest_path("d", "a")
    with pytest.raises(ValueError, match="Connected components are for an undirected graph."):
        graph.connected_components()


def test_cycles_and_missing_pieces() -> None:
    undirected = Graph()
    undirected.add_edge("a", "b")
    undirected.add_edge("b", "c")
    undirected.add_edge("c", "a")
    assert undirected.has_cycle() is True
    with pytest.raises(ValueError, match="A topological order is for a directed graph."):
        undirected.topological_order()

    directed = Graph(directed=True)
    directed.add_edge("a", "b")
    directed.add_edge("b", "a")
    assert directed.has_cycle() is True
    with pytest.raises(CycleError, match="The graph contains a cycle."):
        directed.topological_order()

    loop = Graph(directed=True)
    loop.add_edge("a", "a")
    assert loop.has_cycle() is True

    empty = Graph()
    assert empty.visualize() == "empty"
    assert empty.connected_components() == []
    assert empty.has_cycle() is False
    with pytest.raises(VertexNotFoundError, match="Vertex 'gone' was not found.") as caught:
        empty.neighbors("gone")
    assert isinstance(caught.value, KeyError)
    assert str(caught.value) == "Vertex 'gone' was not found."
    empty.add_vertex("a")
    empty.add_vertex("b")
    with pytest.raises(EdgeNotFoundError, match="Edge 'a' to 'b' was not found."):
        empty.remove_edge("a", "b")
    empty.add_edge("a", "b", weight=-1)
    assert empty.weight("a", "b") == -1


def test_path_cost_incoming_edges_and_negative_cycles() -> None:
    graph = Graph(directed=True)
    graph.add_edge("a", "b", weight=2)
    graph.add_edge("b", "c", weight=-1)
    graph.add_edge("a", "c", weight=5)
    assert graph.predecessors("b") == ("a",)
    assert graph.shortest_path("a", "c") == ["a", "b", "c"]
    assert graph.path_weight("a", "c") == 1
    graph.add_edge("c", "b", weight=-1)
    with pytest.raises(NegativeCycleError, match="The graph contains a negative cycle."):
        graph.shortest_path("a", "c")


def test_spanning_tree_and_strong_components() -> None:
    graph = Graph()
    graph.add_edge("a", "b", weight=1)
    graph.add_edge("b", "c", weight=3)
    graph.add_edge("a", "c", weight=2)
    assert graph.minimum_spanning_tree() == [("a", "b", 1.0), ("a", "c", 2.0)]
    alone = Graph()
    alone.add_vertex("a")
    alone.add_vertex("b")
    with pytest.raises(ValueError, match="The graph is not connected."):
        alone.minimum_spanning_tree()
    with pytest.raises(ValueError, match="Strongly connected components are for a directed graph."):
        graph.strongly_connected_components()

    directed = Graph(directed=True)
    directed.add_edge("a", "b")
    directed.add_edge("b", "a")
    directed.add_vertex("c")
    groups = {frozenset(component) for component in directed.strongly_connected_components()}
    assert groups == {frozenset({"a", "b"}), frozenset({"c"})}
    with pytest.raises(ValueError, match="A minimum spanning tree is for an undirected graph."):
        directed.minimum_spanning_tree()
