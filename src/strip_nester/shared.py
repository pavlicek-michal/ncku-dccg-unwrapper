from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple


class Point2D(NamedTuple):
    x: float
    y: float

    def __add__(self, other: Point2D | tuple[float, float]) -> Point2D:
        if isinstance(other, Point2D):
            return Point2D(self.x + other.x, self.y + other.y)
        elif isinstance(other, tuple) and len(other) == 2:
            return Point2D(self.x + other[0], self.y + other[1])
        else:
            raise TypeError(
                f"Unsupported operand type(s) for +: 'Point2D' and '{type(other).__name__}'"
            )

    def __mul__(self, scalar: float) -> Point2D:
        return Point2D(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> Point2D:
        return self.__mul__(scalar)

    def __sub__(self, other):
        if isinstance(other, Point2D):
            return Point2D(self.x - other.x, self.y - other.y)
        elif isinstance(other, tuple) and len(other) == 2:
            return Point2D(self.x - other[0], self.y - other[1])
        else:
            raise TypeError(
                f"Unsupported operand type(s) for -: 'Point2D' and '{type(other).__name__}'"
            )

    def length(self) -> float:
        return (self.x**2 + self.y**2) ** 0.5


Point3D = list[float]


@dataclass
class PlacedTriangle:
    fkey: int
    # vkey to 2D coords
    vertices_2d: dict[int, Point2D]
    # ccw order of vertices
    order: tuple[int, int, int]

    @property
    def area(self) -> float:
        v0, v1, v2 = self.order
        p0, p1, p2 = self.vertices_2d[v0], self.vertices_2d[v1], self.vertices_2d[v2]
        return 0.5 * abs((p1.x - p0.x) * (p2.y - p0.y) - (p2.x - p0.x) * (p1.y - p0.y))


class Strip:
    def __init__(self) -> None:
        self.triangles: list[PlacedTriangle] = []
