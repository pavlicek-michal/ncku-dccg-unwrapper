from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Point2D:
    x: float
    y: float

    def __add__(self, other: Point2D | tuple[float, float]) -> Point2D:
        if isinstance(other, Point2D):
            return Point2D(self.x + other.x, self.y + other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point2D(self.x + other[0], self.y + other[1])
        raise TypeError(
            f"Unsupported operand type(s) for +: 'Point2D' and '{type(other).__name__}'"
        )

    def __sub__(self, other: Point2D | tuple[float, float]) -> Point2D:
        if isinstance(other, Point2D):
            return Point2D(self.x - other.x, self.y - other.y)
        if isinstance(other, tuple) and len(other) == 2:
            return Point2D(self.x - other[0], self.y - other[1])
        raise TypeError(
            f"Unsupported operand type(s) for -: 'Point2D' and '{type(other).__name__}'"
        )

    def __mul__(self, scalar: float) -> Point2D:
        return Point2D(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> Point2D:
        return self.__mul__(scalar)

    def length(self) -> float:
        return math.hypot(self.x, self.y)


import math

Point3D = list[float]


@dataclass
class PlacedTriangle:
    fkey: int
    # vkey to 2D coords
    vertices_2d: dict[int, Point2D]
    # ccw order of 3D vertex keys
    order: tuple[int, int, int]
    # ccw order of unique 2D vertex IDs in strip.vertices_2d (assigned on strip commit)
    order_2d: tuple[int, int, int] | None = None

    @property
    def area(self) -> float:
        v0, v1, v2 = self.order
        p0, p1, p2 = self.vertices_2d[v0], self.vertices_2d[v1], self.vertices_2d[v2]
        return 0.5 * abs((p1.x - p0.x) * (p2.y - p0.y) - (p2.x - p0.x) * (p1.y - p0.y))


EdgeType = Literal["cut", "fold"]


class Edge:
    def __init__(self, start: int, end: int) -> None:
        if end < start:
            start, end = end, start

        self.start = start
        self.end = end
        self.edge_type: EdgeType = "cut"
        self.times_used = 0


class AABB:
    def __init__(self, min_x: float, max_x: float, min_y: float, max_y: float) -> None:
        self.min_x = min_x
        self.max_x = max_x
        self.min_y = min_y
        self.max_y = max_y

    @property
    def width(self) -> float:
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        return self.max_y - self.min_y

    @property
    def area(self) -> float:
        return self.width * self.height


class Strip:
    def __init__(self) -> None:
        self.triangles: list[PlacedTriangle] = []
        self.edges: list[Edge] = []
        self.vertices_2d: dict[int, Point2D] = {}
        self.aabb = AABB(0, 0, 0, 0)
        self.rotation_angle = 0.0
        self.offset = Point2D(0.0, 0.0)

    def add_vertex_2d(self, point: Point2D) -> int:
        v2d_id = len(self.vertices_2d)
        self.vertices_2d[v2d_id] = point
        return v2d_id

    def add_edge(self, start: int, end: int, edge_type: EdgeType) -> None:
        edge = Edge(start, end)
        edge.edge_type = edge_type
        self.edges.append(edge)
