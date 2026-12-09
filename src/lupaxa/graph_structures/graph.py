"""One graph for directed and undirected edges."""

from __future__ import annotations

import heapq
from collections.abc import Hashable, Iterator

from lupaxa.graph_structures.exceptions import CycleError, EdgeNotFoundError, NegativeCycleError, NoPathError, VertexNotFoundError


def _weight_text(weight: float) -> str:
    if weight.is_integer():
        return str(int(weight))
    return str(weight)


class Graph:
    """Vertices joined by edges. An undirected edge is stored in both directions."""

    def __init__(self, *, directed: bool = False) -> None:
        self.directed = directed
        self._vertices: dict[Hashable, dict[Hashable, float]] = {}

    def __len__(self) -> int:
        return len(self._vertices)

    def __iter__(self) -> Iterator[Hashable]:
        return iter(self._vertices)

    def __contains__(self, vertex: object) -> bool:
        return vertex in self._vertices

    def add_vertex(self, vertex: Hashable) -> None:
        """Add ``vertex`` when it is not already present."""
        if vertex not in self._vertices:
            self._vertices[vertex] = {}

    def add_edge(self, source: Hashable, target: Hashable, *, weight: float = 1) -> None:
        """Join ``source`` to ``target``. Missing vertices are added. A later call replaces the weight."""
        self.add_vertex(source)
        self.add_vertex(target)
        stored = float(weight)
        self._vertices[source][target] = stored
        if not self.directed and source != target:
            self._vertices[target][source] = stored

    def remove_vertex(self, vertex: Hashable) -> None:
        """Remove ``vertex`` and every edge that touches it."""
        self._require(vertex)
        del self._vertices[vertex]
        for edges in self._vertices.values():
            edges.pop(vertex, None)

    def remove_edge(self, source: Hashable, target: Hashable) -> None:
        """Remove the edge from ``source`` to ``target``."""
        self._require(source)
        self._require(target)
        if target not in self._vertices[source]:
            raise EdgeNotFoundError(f"Edge {source!r} to {target!r} was not found.")
        del self._vertices[source][target]
        if not self.directed and source != target:
            self._vertices[target].pop(source, None)

    def neighbors(self, vertex: Hashable) -> tuple[Hashable, ...]:
        """Return the vertices reached by an edge from ``vertex``, in the order they were added."""
        self._require(vertex)
        return tuple(self._vertices[vertex])

    def predecessors(self, vertex: Hashable) -> tuple[Hashable, ...]:
        """Return the vertices with an edge to ``vertex``. An undirected graph returns ``neighbors``."""
        self._require(vertex)
        if not self.directed:
            return self.neighbors(vertex)
        return tuple(source for source, edges in self._vertices.items() if vertex in edges)

    def weight(self, source: Hashable, target: Hashable) -> float:
        """Return the weight of the edge from ``source`` to ``target``."""
        self._require(source)
        self._require(target)
        if target not in self._vertices[source]:
            raise EdgeNotFoundError(f"Edge {source!r} to {target!r} was not found.")
        return self._vertices[source][target]

    def bfs(self, start: Hashable) -> list[Hashable]:
        """Return vertices in breadth-first order, starting at ``start``."""
        self._require(start)
        seen = {start}
        order = [start]
        pending = [start]
        index = 0
        while index < len(pending):
            current = pending[index]
            index += 1
            for nxt in self._vertices[current]:
                if nxt not in seen:
                    seen.add(nxt)
                    order.append(nxt)
                    pending.append(nxt)
        return order

    def dfs(self, start: Hashable) -> list[Hashable]:
        """Return vertices in depth-first order, starting at ``start``."""
        self._require(start)
        seen: set[Hashable] = set()
        order: list[Hashable] = []
        stack = [start]
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            order.append(current)
            for nxt in reversed(tuple(self._vertices[current])):
                if nxt not in seen:
                    stack.append(nxt)
        return order

    def shortest_path(self, source: Hashable, target: Hashable) -> list[Hashable]:
        """Return one lowest-weight path from ``source`` to ``target``."""
        previous, _distances = self._search(source, target)
        if source == target:
            return [source]
        return self._rebuild(source, target, previous)

    def path_weight(self, source: Hashable, target: Hashable) -> float:
        """Return the total weight of one lowest-weight path from ``source`` to ``target``."""
        _previous, distances = self._search(source, target)
        return distances[target]

    def connected_components(self) -> list[list[Hashable]]:
        """Return each undirected component in vertex insertion order."""
        if self.directed:
            raise ValueError("Connected components are for an undirected graph.")
        seen: set[Hashable] = set()
        components: list[list[Hashable]] = []
        for vertex in self._vertices:
            if vertex in seen:
                continue
            component = self.bfs(vertex)
            seen.update(component)
            components.append(component)
        return components

    def has_cycle(self) -> bool:
        """Return whether any edge walks back to a vertex already on the walk."""
        if self.directed:
            return self._directed_cycle()
        return self._undirected_cycle()

    def minimum_spanning_tree(self) -> list[tuple[Hashable, Hashable, float]]:
        """Return the edges of a lowest-weight tree that joins every vertex."""
        if self.directed:
            raise ValueError("A minimum spanning tree is for an undirected graph.")
        parent = {vertex: vertex for vertex in self._vertices}

        def find(vertex: Hashable) -> Hashable:
            while parent[vertex] is not vertex:
                parent[vertex] = parent[parent[vertex]]
                vertex = parent[vertex]
            return vertex

        if self._vertices and self._component_count() != 1:
            raise ValueError("The graph is not connected.")
        seen: set[tuple[int, int]] = set()
        weighted: list[tuple[float, int, Hashable, Hashable]] = []
        for source, edges in self._vertices.items():
            for target, edge_weight in edges.items():
                if source == target:
                    continue
                marker = (id(source), id(target))
                if marker in seen or (id(target), id(source)) in seen:
                    continue
                seen.add(marker)
                weighted.append((edge_weight, len(weighted), source, target))
        chosen: list[tuple[Hashable, Hashable, float]] = []
        for edge_weight, _index, source, target in sorted(weighted):
            left = find(source)
            right = find(target)
            if left is right:
                continue
            parent[left] = right
            chosen.append((source, target, edge_weight))
        return chosen

    def strongly_connected_components(self) -> list[list[Hashable]]:
        """Return each directed component whose vertices can all reach one another."""
        if not self.directed:
            raise ValueError("Strongly connected components are for a directed graph.")
        seen: set[Hashable] = set()
        finished: list[Hashable] = []

        def finish(start: Hashable) -> None:
            stack: list[tuple[Hashable, Iterator[Hashable]]] = [(start, iter(self._vertices[start]))]
            seen.add(start)
            while stack:
                current, children = stack[-1]
                try:
                    nxt = next(children)
                except StopIteration:
                    finished.append(current)
                    stack.pop()
                    continue
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append((nxt, iter(self._vertices[nxt])))

        for vertex in self._vertices:
            if vertex not in seen:
                finish(vertex)
        incoming: dict[Hashable, list[Hashable]] = {vertex: [] for vertex in self._vertices}
        for source, edges in self._vertices.items():
            for target in edges:
                incoming[target].append(source)
        seen.clear()
        components: list[list[Hashable]] = []
        for start in reversed(finished):
            if start in seen:
                continue
            stack = [start]
            seen.add(start)
            component: list[Hashable] = []
            while stack:
                current = stack.pop()
                component.append(current)
                for nxt in incoming[current]:
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            components.append(component)
        return components

    def topological_order(self) -> list[Hashable]:
        """Return the vertices so every edge points forward."""
        if not self.directed:
            raise ValueError("A topological order is for a directed graph.")
        indegree = {vertex: 0 for vertex in self._vertices}
        for edges in self._vertices.values():
            for target in edges:
                indegree[target] += 1
        ready = [vertex for vertex, degree in indegree.items() if degree == 0]
        order: list[Hashable] = []
        index = 0
        while index < len(ready):
            current = ready[index]
            index += 1
            order.append(current)
            for nxt in self._vertices[current]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    ready.append(nxt)
        if len(order) != len(self._vertices):
            raise CycleError("The graph contains a cycle.")
        return order

    def visualize(self) -> str:
        """Return each vertex and the vertices it points to."""
        if not self._vertices:
            return "empty"
        arrow = "->" if self.directed else "--"
        lines: list[str] = []
        for vertex, edges in self._vertices.items():
            if not edges:
                lines.append(str(vertex))
                continue
            parts = [str(target) if weight == 1 else f"{target} ({_weight_text(weight)})" for target, weight in edges.items()]
            lines.append(f"{vertex} {arrow} {', '.join(parts)}")
        return "\n".join(lines)

    def _component_count(self) -> int:
        return len(self.connected_components()) if not self.directed else 0

    def _search(self, source: Hashable, target: Hashable) -> tuple[dict[Hashable, Hashable], dict[Hashable, float]]:
        self._require(source)
        self._require(target)
        if source == target:
            return {}, {source: 0.0}
        if any(edge_weight < 0 for edges in self._vertices.values() for edge_weight in edges.values()):
            return self._bellman_ford(source, target)
        return self._dijkstra(source, target)

    def _dijkstra(self, source: Hashable, target: Hashable) -> tuple[dict[Hashable, Hashable], dict[Hashable, float]]:
        distances = {source: 0.0}
        previous: dict[Hashable, Hashable] = {}
        counter = 0
        heap: list[tuple[float, int, Hashable]] = [(0.0, counter, source)]
        finished: set[Hashable] = set()
        while heap:
            distance, _, current = heapq.heappop(heap)
            if current in finished:
                continue
            finished.add(current)
            if current == target:
                break
            for nxt, edge_weight in self._vertices[current].items():
                candidate = distance + edge_weight
                if nxt not in distances or candidate < distances[nxt]:
                    distances[nxt] = candidate
                    previous[nxt] = current
                    counter += 1
                    heapq.heappush(heap, (candidate, counter, nxt))
        if target not in previous:
            raise NoPathError(f"No path from {source!r} to {target!r}.")
        return previous, distances

    def _bellman_ford(self, source: Hashable, target: Hashable) -> tuple[dict[Hashable, Hashable], dict[Hashable, float]]:
        distances = {vertex: float("inf") for vertex in self._vertices}
        distances[source] = 0.0
        previous: dict[Hashable, Hashable] = {}
        edges = [(src, dst, edge_weight) for src, neighbours in self._vertices.items() for dst, edge_weight in neighbours.items()]
        for _ in range(max(len(self._vertices) - 1, 0)):
            changed = False
            for src, dst, edge_weight in edges:
                candidate = distances[src] + edge_weight
                if candidate < distances[dst]:
                    distances[dst] = candidate
                    previous[dst] = src
                    changed = True
            if not changed:
                break
        for src, dst, edge_weight in edges:
            if distances[src] + edge_weight < distances[dst]:
                raise NegativeCycleError("The graph contains a negative cycle.")
        if target not in previous:
            raise NoPathError(f"No path from {source!r} to {target!r}.")
        return previous, distances

    def _rebuild(self, source: Hashable, target: Hashable, previous: dict[Hashable, Hashable]) -> list[Hashable]:
        path = [target]
        while path[-1] != source:
            path.append(previous[path[-1]])
        path.reverse()
        return path

    def _require(self, vertex: Hashable) -> None:
        if vertex not in self._vertices:
            raise VertexNotFoundError(f"Vertex {vertex!r} was not found.")

    def _undirected_cycle(self) -> bool:
        seen: set[Hashable] = set()
        parent: dict[Hashable, Hashable | None] = {}
        for start in self._vertices:
            if start in seen:
                continue
            parent[start] = None
            stack = [start]
            seen.add(start)
            while stack:
                current = stack.pop()
                for nxt in self._vertices[current]:
                    if nxt == current:
                        return True
                    if parent[current] == nxt:
                        continue
                    if nxt in seen:
                        return True
                    seen.add(nxt)
                    parent[nxt] = current
                    stack.append(nxt)
        return False

    def _directed_cycle(self) -> bool:
        white, gray, black = 0, 1, 2
        color = {vertex: white for vertex in self._vertices}
        for start in list(self._vertices):
            if color[start] != white:
                continue
            stack: list[tuple[Hashable, Iterator[Hashable]]] = [(start, iter(self._vertices[start]))]
            color[start] = gray
            while stack:
                current, children = stack[-1]
                try:
                    nxt = next(children)
                except StopIteration:
                    color[current] = black
                    stack.pop()
                    continue
                if nxt == current or color.get(nxt) == gray:
                    return True
                if color.get(nxt, white) == white:
                    color[nxt] = gray
                    stack.append((nxt, iter(self._vertices[nxt])))
        return False
