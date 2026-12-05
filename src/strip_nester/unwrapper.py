from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from compas.datastructures import Mesh

from strip_nester.nester import nester
from strip_nester.shared import PlacedTriangle, Point2D, Strip
from strip_nester.visualizer import visualize_mesh_and_strips

MAX_ANGLE = math.pi / 3  # 60 degrees in radians


def unwrapper():
    vertices = [
        [0.0, 0.0, 1.0],
        [1.0, 0.0, 0.2],
        [0.5, 0.8660254, -1.0],
        [1.5, 0.8660254, -0.5],
        [0.0, 0.8660254, 1.0],
        [0.0, -0.3, 0.0],
    ]

    faces = [
        [0, 1, 2],
        [3, 2, 1],
        [0, 2, 4],
        [1, 0, 5],
        [4, 2, 3],
    ]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    visited: set[int] = set()
    strips: list[Strip] = []
    while len(visited) != mesh.number_of_faces():
        curr_strip = get_strip(mesh, visited, mesh.face_area)
        strips.append(curr_strip)

    # visualize_mesh_and_strips(mesh, strips)

    nester(mesh, strips)


@dataclass
class NeighborImportance:
    fkey: int
    importance: float


def calculate_2d_coords(len_01, len_12, len_20) -> tuple[Point2D, Point2D, Point2D]:
    p0_2d = Point2D(0.0, 0.0)
    p1_2d = Point2D(len_01, 0.0)

    p2_2d_x = (len_20**2 + len_01**2 - len_12**2) / (2 * len_01)
    p2_2d_y = math.sqrt(max(0.0, len_20**2 - p2_2d_x**2))

    p2_2d = Point2D(p2_2d_x, p2_2d_y)

    return (p0_2d, p1_2d, p2_2d)


# finds if three vertices share an edge and returns the edge in ccw order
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

    return v, u, w


def first_triangle(mesh: Mesh, visited: set[int], strip: Strip) -> PlacedTriangle:
    start_fkey: int | None = None
    lowest_fkey_degree = math.inf

    for fkey in mesh.faces(False):
        if not isinstance(fkey, int):
            continue

        if fkey in visited:
            continue

        if len(set(mesh.face_neighbors(fkey)) - visited) < lowest_fkey_degree:
            start_fkey = fkey
            lowest_fkey_degree = len(set(mesh.face_neighbors(fkey)) - visited)

    if start_fkey is None:
        raise ValueError("No unvisited faces found in the mesh.")

    return place_first_face(mesh, start_fkey, strip)


def get_strip(
    mesh: Mesh, visited: set[int], importance_metric: Callable[[int], float]
) -> Strip:
    strip = Strip()

    start_triangle = first_triangle(mesh, visited, strip)

    strip.triangles.append(start_triangle)
    visited.add(start_triangle.fkey)

    curr: PlacedTriangle = start_triangle

    while True:
        neighbor_list: list[NeighborImportance] = []

        neighbor: int
        for neighbor in mesh.face_neighbors(curr.fkey):
            if neighbor in visited:
                continue

            # TODO: checks for max_angle and 2D collsion
            if False:
                pass

            importance_value: float = importance_metric(neighbor)
            neighbor_list.append(NeighborImportance(neighbor, importance_value))

        if not neighbor_list:
            break

        chosen_triangle: NeighborImportance | None = max(
            neighbor_list, key=lambda x: x.importance, default=None
        )
        if chosen_triangle is None:
            break

        curr = place_face(mesh, chosen_triangle.fkey, curr, strip)
        visited.add(curr.fkey)
        strip.triangles.append(curr)

    return strip


def place_first_face(mesh: Mesh, fkey: int, strip: Strip) -> PlacedTriangle:
    v0, v1, v2 = mesh.face_vertices(fkey)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d, p1_2d, p2_2d = calculate_2d_coords(len_01, len_12, len_20)

    id0 = strip.add_vertex_2d(p0_2d)
    id1 = strip.add_vertex_2d(p1_2d)
    id2 = strip.add_vertex_2d(p2_2d)

    return PlacedTriangle(
        fkey,
        {v0: p0_2d, v1: p1_2d, v2: p2_2d},
        (v0, v1, v2),
        (id0, id1, id2),
    )


def place_face(
    mesh: Mesh, fkey: int, prev_tri: PlacedTriangle, strip: Strip
) -> PlacedTriangle:
    v0, v1, v2 = find_shared_edge(mesh.face_vertices(fkey), prev_tri.order)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d = prev_tri.vertices_2d[v0]
    p1_2d = prev_tri.vertices_2d[v1]

    p2_2d_x = (len_20**2 + len_01**2 - len_12**2) / (2 * len_01)
    p2_2d_y = math.sqrt(max(0.0, len_20**2 - p2_2d_x**2))

    u = Point2D((p1_2d.x - p0_2d.x) / len_01, (p1_2d.y - p0_2d.y) / len_01)
    n = Point2D(-u.y, u.x)

    p2_2d = p0_2d + (u * p2_2d_x + n * p2_2d_y)

    prev_v3d_to_v2d = dict(zip(prev_tri.order, prev_tri.order_2d))
    id0 = prev_v3d_to_v2d[v0]
    id1 = prev_v3d_to_v2d[v1]
    id2 = strip.add_vertex_2d(p2_2d)

    return PlacedTriangle(
        fkey,
        {v0: p0_2d, v1: p1_2d, v2: p2_2d},
        (v0, v1, v2),
        (id0, id1, id2),
    )


if __name__ == "__main__":
    unwrapper()
