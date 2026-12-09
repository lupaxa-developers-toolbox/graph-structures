"""Errors raised by a graph."""

from __future__ import annotations


class VertexNotFoundError(KeyError):
    """The vertex is not in the graph.

    This is a ``KeyError``. ``str(error)`` is the message without an extra pair of quotes.
    """

    def __str__(self) -> str:
        if len(self.args) == 1 and isinstance(self.args[0], str):
            return self.args[0]
        return Exception.__str__(self)


class EdgeNotFoundError(KeyError):
    """The edge is not in the graph.

    This is a ``KeyError``. ``str(error)`` is the message without an extra pair of quotes.
    """

    def __str__(self) -> str:
        if len(self.args) == 1 and isinstance(self.args[0], str):
            return self.args[0]
        return Exception.__str__(self)


class NoPathError(Exception):
    """The two vertices are not connected by a path."""


class CycleError(Exception):
    """The directed graph contains a cycle."""


class NegativeCycleError(Exception):
    """A cycle has edges whose weights add up to less than zero."""
