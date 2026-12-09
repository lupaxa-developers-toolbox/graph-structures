<p align="center">
  <a href="https://github.com/lupaxa-developers-toolbox">
    <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/organisations/developers-toolbox/readme-logo.png" alt="Developers Toolbox" />
  </a>
</p>

<h1 align="center">Graph Structures</h1>

Graph Structures provides one graph for directed and undirected edges.
It can search, weigh a path, find a spanning tree, list strongly connected components, and draw itself as text.

The PyPI name is `lupaxa-graph-structures`. The import path is `lupaxa.graph_structures`.

A vertex can be any hashable value. `len(graph)` is the number of vertices.
Iteration follows the order the vertices were added. `vertex in graph` reports whether that vertex is present.

## Install

```bash
pip install lupaxa-graph-structures
```

Requires Python 3.11 or newer.

From a checkout of this repository:

```bash
pip install -e .
```

## Edges

`Graph()` stores an undirected edge in both directions. `Graph(directed=True)` stores the edge once, from source to target.
`add_edge` adds any vertex it has not seen yet. `add_vertex` adds a vertex with no edges.
The default weight is `1`, and a later call with the same ends replaces that weight.
`neighbors(vertex)` lists the outgoing edges in the order they were added.
`predecessors(vertex)` lists the edges that arrive there. On an undirected graph that is the same list as `neighbors`.
`weight(source, target)` reads one edge back.

```python
from lupaxa.graph_structures import Graph

graph = Graph()
graph.add_edge("a", "b")
graph.add_edge("a", "c", weight=4)
graph.add_vertex("d")
print(list(graph))
print(len(graph))
print(graph.neighbors("a"))
print(graph.weight("a", "c"))
print(graph.predecessors("b"))
print(graph.visualize())
```

```text
['a', 'b', 'c', 'd']
4
('b', 'c')
4.0
('a',)
a -- b, c (4)
b -- a
c -- a (4)
d
```

A weight of `1` is left off the drawing. An undirected edge is listed from both ends.
`remove_edge` drops one edge, or both directions when the graph is undirected. `remove_vertex` drops the vertex and every edge that touches it.

```python
graph.remove_edge("a", "b")
print(graph.neighbors("a"))
print(graph.neighbors("b"))
graph.remove_vertex("c")
print("c" in graph)
```

```text
('c',)
()
False
```

A directed graph uses `->` and lists each edge once:

```python
route = Graph(directed=True)
route.add_edge("a", "b")
route.add_edge("a", "c")
route.add_edge("b", "d")
route.add_edge("c", "d", weight=0.5)
print(route.neighbors("b"))
print(route.predecessors("d"))
print(route.visualize())
```

```text
('d',)
('b', 'c')
a -> b, c
b -> d
c -> d (0.5)
d
```

An empty graph draws `empty`.

## Search and Paths

`bfs` and `dfs` walk outward from a start vertex and return the vertices they reach.
`shortest_path` returns one path whose weights add up to the smallest total. `path_weight` returns that total.
A vertex is a path to itself, and that path weighs `0`. Weights of zero or more use Dijkstra. A negative weight switches the search to Bellman-Ford.

```python
print(route.bfs("a"))
print(route.dfs("a"))
print(route.shortest_path("a", "d"))
print(route.path_weight("a", "d"))
print(route.shortest_path("a", "a"))
```

```text
['a', 'b', 'c', 'd']
['a', 'b', 'd', 'c']
['a', 'c', 'd']
1.5
['a']
```

The direct edges from `a` weigh `1`. The path through `c` weighs `1.5`, so that is the path to `d`.

## Negative Weights

A negative weight is allowed. The path is still the one with the smallest total.

```python
costs = Graph(directed=True)
costs.add_edge("a", "b", weight=2)
costs.add_edge("b", "c", weight=-1)
costs.add_edge("a", "c", weight=5)
print(costs.shortest_path("a", "c"))
print(costs.path_weight("a", "c"))
```

```text
['a', 'b', 'c']
1.0
```

`a -> b -> c` totals `1`. The direct edge totals `5`.

A cycle whose weights add up to less than zero raises `NegativeCycleError` when the search can reach that cycle.
An undirected negative edge is stored in both directions, so those two directions are a negative cycle.

## Components and Order

An undirected graph can list `connected_components()` and answer `has_cycle()`.
Each component is the vertices reachable from one another, in the order they were added.
A directed graph can answer `has_cycle()`, return `topological_order()`, and list `strongly_connected_components()`.
A topological order lists every vertex so each edge points toward a vertex later in the list.

```python
pieces = Graph()
pieces.add_vertex("a")
pieces.add_vertex("b")
pieces.add_edge("c", "d")
print(pieces.connected_components())
print(pieces.has_cycle())

order = Graph(directed=True)
order.add_edge("a", "b")
order.add_edge("a", "c")
order.add_edge("b", "d")
order.add_edge("c", "d")
print(order.topological_order())
print(order.has_cycle())
```

```text
[['a'], ['b'], ['c', 'd']]
False
['a', 'b', 'c', 'd']
False
```

`a` and `b` are alone. `c` and `d` share a component. In the directed graph every edge points forward, so `a` comes first and `d` comes last.

A triangle has a cycle:

```python
triangle = Graph()
triangle.add_edge("a", "b")
triangle.add_edge("b", "c")
triangle.add_edge("c", "a")
print(triangle.has_cycle())
```

```text
True
```

## Spanning Tree

`minimum_spanning_tree()` is for an undirected graph that is connected.
It returns the edges of a lowest-weight tree that still joins every vertex. Each edge is `(source, target, weight)`, and the weight is a float.
A self-loop is skipped. When several edges share a weight, the one added earlier is kept.

```python
roads = Graph()
roads.add_edge("a", "b", weight=1)
roads.add_edge("b", "c", weight=3)
roads.add_edge("a", "c", weight=2)
print(roads.minimum_spanning_tree())
```

```text
[('a', 'b', 1.0), ('a', 'c', 2.0)]
```

`b -- c` weighs `3` and is left out. The two lighter edges already join `a`, `b`, and `c`.

## Strongly Connected Components

`strongly_connected_components()` is for a directed graph.
Each component is a group of vertices that can all reach one another. A vertex with no way back is a component by itself.

```python
links = Graph(directed=True)
links.add_edge("a", "b")
links.add_edge("b", "a")
links.add_vertex("c")
print(links.strongly_connected_components())
```

```text
[['c'], ['a', 'b']]
```

`a` and `b` reach each other. `c` does not.

## Errors

A missing vertex raises `VertexNotFoundError`, which is a `KeyError`. Printing it shows the message once:

```text
Vertex 'gone' was not found.
```

A missing edge raises `EdgeNotFoundError`, which is a `KeyError`:

```text
Edge 'a' to 'b' was not found.
```

A path that does not exist raises `NoPathError`:

```python
route = Graph(directed=True)
route.add_edge("a", "b")
route.add_edge("b", "d")
route.shortest_path("d", "a")
```

```text
No path from 'd' to 'a'.
```

A negative cycle raises `NegativeCycleError`:

```text
The graph contains a negative cycle.
```

A directed graph raises `ValueError` from `connected_components()` and from `minimum_spanning_tree()`.
An undirected graph raises `ValueError` from `topological_order()` and from `strongly_connected_components()`:

```text
A topological order is for a directed graph.
Connected components are for an undirected graph.
A minimum spanning tree is for an undirected graph.
Strongly connected components are for a directed graph.
```

A disconnected undirected graph has no spanning tree:

```text
The graph is not connected.
```

A directed cycle raises `CycleError` from `topological_order()`:

```python
from lupaxa.graph_structures import CycleError

cycle = Graph(directed=True)
cycle.add_edge("a", "b")
cycle.add_edge("b", "a")
try:
    cycle.topological_order()
except CycleError as err:
    print(err)
```

```text
The graph contains a cycle.
```

<a href="https://github.com/the-lupaxa-project">
  <img src="https://raw.githubusercontent.com/the-lupaxa-project/brand-assets/master/logos/components/footer-for-child-orgs.svg" alt="The Lupaxa Project Footer" width="100%" />
</a>
