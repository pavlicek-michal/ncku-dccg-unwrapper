from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple, Union

from compas.datastructures import Mesh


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


Point3D = list[float]


@dataclass
class PlacedTriangle:
    fkey: int
    # vkey to 2D coords
    vertices_2d: dict[int, Point2D]
    # ccw order of vertices
    order: tuple[int, int, int]


def unwrapper():
    vertices = [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.5, 0.8660254, 0.0],
        [1.5, 0.8660254, 0.5],
    ]

    faces = [
        [0, 1, 2],
        [1, 3, 2],
    ]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    place_strip(mesh)


def place_strip(mesh: Mesh):
    strip: list[PlacedTriangle] = []

    first_tri = place_first_face(mesh, 0)
    print(first_tri)

    second_tri = place_face(mesh, 1, first_tri)

    print(second_tri)


def place_first_face(mesh: Mesh, fkey: int) -> PlacedTriangle:
    v0, v1, v2 = mesh.face_vertices(fkey)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d, p1_2d, p2_2d = calculate_2d_coords(len_01, len_12, len_20)

    return PlacedTriangle(fkey, {v0: p0_2d, v1: p1_2d, v2: p2_2d}, (v0, v1, v2))


def calculate_2d_coords(len_01, len_12, len_20) -> tuple[Point2D, Point2D, Point2D]:
    p0_2d = Point2D(0.0, 0.0)
    p1_2d = Point2D(len_01, 0.0)

    p2_2d_x = (len_20**2 + len_01**2 - len_12**2) / (2 * len_01)
    p2_2d_y = math.sqrt(max(0.0, len_20**2 - p2_2d_x**2))

    p2_2d = Point2D(p2_2d_x, p2_2d_y)

    return (p0_2d, p1_2d, p2_2d)


def place_face(mesh: Mesh, fkey: int, prev_tri: PlacedTriangle) -> PlacedTriangle:
    v0, v1, v2 = find_shared_edge(mesh.face_vertices(fkey), prev_tri.order)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d = prev_tri.vertices_2d[v0]
    p1_2d = prev_tri.vertices_2d[v1]

    p2_2d_x = (len_20**2 + len_01**2 - len_12**2) / (2 * len_01)
    p2_2d_y = math.sqrt(max(0.0, len_20**2 - p2_2d_x**2))

    u = Point2D((p1_2d[0] - p0_2d[0]) / len_01, (p1_2d[1] - p0_2d[1]) / len_01)
    n = Point2D(u[1], -u[0])

    p2_2d = p0_2d + (u * p2_2d_x + n * p2_2d_y)

    return PlacedTriangle(fkey, {v0: p0_2d, v1: p1_2d, v2: p2_2d}, (v1, v0, v2))


def find_shared_edge(
    new_vertices: tuple[int, int, int], ordered_prev_vertices: tuple[int, int, int]
) -> tuple[int, int, int]:
    v0, v1, v2 = new_vertices

    u0, u1, u2 = ordered_prev_vertices

    prev_edges = [(u0, u1), (u1, u2), (u2, u0)]

    shared_vertices = {v0, v1, v2} & {u0, u1, u2}
    if len(shared_vertices) != 2:
        raise ValueError(
            f"Face {new_vertices} does not share an edge with previous triangle {ordered_prev_vertices}"
        )

    shared_edge = None
    for edge in prev_edges:
        if shared_vertices.issubset(edge):
            shared_edge = edge
            break
    else:
        raise ValueError(
            f"Face {new_vertices} does not share an edge with previous triangle {ordered_prev_vertices}"
        )

    u, v = shared_edge
    w = ({v0, v1, v2} - shared_vertices).pop()

    return u, v, w


unwrapper()
