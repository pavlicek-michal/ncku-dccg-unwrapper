from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from compas.datastructures import Mesh

from strip_nester.nester import nester
from strip_nester.shared import PlacedTriangle, Point2D, Strip

MAX_ANGLE = math.pi / 3


@dataclass
class NeighborImportance:
    fkey: int
    importance: float


def sss_to_coords(
    len_01: float, len_12: float, len_20: float
) -> tuple[Point2D, Point2D, Point2D]:
    """
    Takes lengths of three triangle sides (SSS theorem) and returns the 2D coordinates of the triangle's vertices.
    The first vertex is placed at the origin (0, 0), the second vertex is placed on the positive x-axis, and the third vertex is placed in the first quadrant.

    :param len_01: Length of the side between the first and second vertices.
    :param len_12: Length of the side between the second and third vertices.
    :param len_20: Length of the side between the third and first vertices.
    :return: A tuple containing the 2D coordinates of the three vertices as Point2D objects.
    """
    p0_2d = Point2D(0.0, 0.0)
    p1_2d = Point2D(len_01, 0.0)

    p2_2d_x = (len_20**2 + len_01**2 - len_12**2) / (2 * len_01)
    p2_2d_y = math.sqrt(max(0.0, len_20**2 - p2_2d_x**2))

    return (p0_2d, p1_2d, Point2D(p2_2d_x, p2_2d_y))


def find_shared_edge(
    new_vertices: tuple[int, int, int], ordered_prev_vertices: tuple[int, int, int]
) -> tuple[int, int, int]:
    """
    Finds edge that is shared between two triangles and returns the shared edge in the order of the previous triangle's vertices, followed by the new vertex.

    :param new_vertices: A tuple of three vertex keys representing the new triangle.
    :param ordered_prev_vertices: A tuple of three vertex keys representing the previous triangle in counter-clockwise order.
    :return: A tuple containing the two shared vertex keys in the order of the previous triangle's vertices, followed by the new vertex key.
    """
    v0, v1, v2 = new_vertices
    u0, u1, u2 = ordered_prev_vertices
    prev_edges = [(u0, u1), (u1, u2), (u2, u0)]

    shared_vertices = {v0, v1, v2} & {u0, u1, u2}
    if len(shared_vertices) != 2:
        raise ValueError(
            f"Face {new_vertices} does not share an edge with previous triangle {ordered_prev_vertices}"
        )

    for edge in prev_edges:
        if shared_vertices.issubset(edge):
            u, v = edge
            w = ({v0, v1, v2} - shared_vertices).pop()
            return v, u, w

    raise ValueError(
        f"Face {new_vertices} does not share an edge with previous triangle {ordered_prev_vertices}"
    )


def place_first_face(mesh: Mesh, fkey: int) -> PlacedTriangle:
    """
    Places the first triangle of a mesh in 2D space based on its edge lengths.

    :param mesh: The mesh containing the triangle.
    :param fkey: The face key of the triangle to be placed.
    :return: A PlacedTriangle object representing the placed triangle.
    """
    v0, v1, v2 = mesh.face_vertices(fkey)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d, p1_2d, p2_2d = sss_to_coords(len_01, len_12, len_20)

    return PlacedTriangle(
        fkey=fkey,
        vertices_2d={v0: p0_2d, v1: p1_2d, v2: p2_2d},
        order=(v0, v1, v2),
    )


def place_face(mesh: Mesh, fkey: int, prev_tri: PlacedTriangle) -> PlacedTriangle:
    """
    Places a triangle in 2D space based on its edge lengths and the position of a previously placed triangle.

    :param mesh: The mesh containing the triangle.
    :param fkey: The face key of the triangle to be placed.
    :param prev_tri: The previously placed triangle.
    :return: A PlacedTriangle object representing the placed triangle.
    """

    v0, v1, v2 = find_shared_edge(mesh.face_vertices(fkey), prev_tri.order)

    len_01 = mesh.edge_length((v0, v1))
    len_12 = mesh.edge_length((v1, v2))
    len_20 = mesh.edge_length((v2, v0))

    p0_2d = prev_tri.vertices_2d[v0]
    p1_2d = prev_tri.vertices_2d[v1]

    # only need the local coordinates of the new vertex relative to the shared edge
    _, _, local_p2 = sss_to_coords(len_01, len_12, len_20)

    # unit vector along the shared edge and its normal
    u = Point2D((p1_2d.x - p0_2d.x) / len_01, (p1_2d.y - p0_2d.y) / len_01)
    # normal vector to the edge in 2D (perpendicular to u)
    n = Point2D(-u.y, u.x)

    # calculate the 2D coordinates of the new vertex using the local coordinates and the shared edge
    p2_2d = p0_2d + (u * local_p2.x + n * local_p2.y)

    return PlacedTriangle(
        fkey=fkey,
        vertices_2d={v0: p0_2d, v1: p1_2d, v2: p2_2d},
        order=(v0, v1, v2),
    )


def pick_start_face(mesh: Mesh, visited: set[int]) -> int:
    """
    Finds the best face of the mesh to be the first face. Does this based on
    the the number of unvisited neighbors.

    :param mesh: The mesh to be unwrapped.
    :param visited: A set of face keys that have already been visited.
    :return: The face key of the best face to be the first face.
    """

    start_fkey: int | None = None
    lowest_degree = math.inf

    for fkey in mesh.faces():
        if not isinstance(fkey, int) or fkey in visited:
            continue

        unvisited_degree = len(set(mesh.face_neighbors(fkey)) - visited)
        if unvisited_degree < lowest_degree:
            start_fkey = fkey
            lowest_degree = unvisited_degree

    if start_fkey is None:
        raise ValueError("No unvisited faces found in the mesh.")

    return start_fkey


def commit_triangle_to_strip(
    tri: PlacedTriangle, strip: Strip, prev_tri: PlacedTriangle | None = None
) -> PlacedTriangle:
    """
    Commits a placed triangle to a strip by adding its vertices and updating the order of 2D vertex IDs.

    :param tri: The placed triangle to be committed.
    :param strip: The strip to which the triangle will be added.
    :param prev_tri: The previously committed triangle in the strip, if any.
    :return: The committed PlacedTriangle object with updated order_2d.
    """
    v0, v1, v2 = tri.order

    # if this is first triangle in the strip, add all three vertices to the strip
    if prev_tri is None:
        id0 = strip.add_vertex_2d(tri.vertices_2d[v0])
        id1 = strip.add_vertex_2d(tri.vertices_2d[v1])
        id2 = strip.add_vertex_2d(tri.vertices_2d[v2])
    # if it is not first triangle, we need to reuse existing vertices by looking them up in the previous triangle's order_2d
    else:
        if prev_tri.order_2d is None:
            raise ValueError("Previous triangle must be committed to strip first.")
        prev_v3d_to_v2d = dict(zip(prev_tri.order, prev_tri.order_2d))
        id0 = prev_v3d_to_v2d[v0]
        id1 = prev_v3d_to_v2d[v1]
        id2 = strip.add_vertex_2d(tri.vertices_2d[v2])

    tri.order_2d = (id0, id1, id2)
    strip.triangles.append(tri)
    return tri


def get_strip(
    mesh: Mesh,
    visited: set[int],
    importance_metric: Callable[[int], float],
    max_angle: float = MAX_ANGLE,
) -> Strip:
    """
    Instantiates a singular strip containing triangles that are placed in 2D space based on their edge lengths and the position of previously placed triangles.

    :param mesh: The mesh containing the triangles to be placed.
    :param visited: A set of face keys that have already been visited.
    :param importance_metric: A callable that takes a face key and returns a float representing the importance of that face.
    :param max_angle: The maximum angle allowed between adjacent triangles in the strip. Defaults to MAX_ANGLE.
    :return: A Strip object containing the placed triangles.
    """
    strip = Strip()

    start_fkey = pick_start_face(mesh, visited)
    curr = commit_triangle_to_strip(place_first_face(mesh, start_fkey), strip)
    visited.add(curr.fkey)

    while True:
        neighbor_list: list[NeighborImportance] = []

        for neighbor in mesh.face_neighbors(curr.fkey):
            if neighbor in visited:
                continue

            # TODO: check max_angle and 2D self-collision using candidate = place_face(mesh, neighbor, curr)
            neighbor_list.append(
                NeighborImportance(neighbor, importance_metric(neighbor))
            )

        if not neighbor_list:
            break

        chosen = max(neighbor_list, key=lambda x: x.importance)
        candidate = place_face(mesh, chosen.fkey, curr)
        curr = commit_triangle_to_strip(candidate, strip, curr)
        visited.add(curr.fkey)

    return strip


def unwrap_mesh(
    mesh: Mesh,
    max_angle: float = MAX_ANGLE,
    importance_metric: Callable[[int], float] | None = None,
) -> list[Strip]:
    """
    Unwraps a mesh into strips of triangles based on their edge lengths and the position of previously placed triangles.

    :param mesh: The mesh to be unwrapped.
    :param max_angle: The maximum angle allowed between adjacent triangles in the strip. Defaults to MAX_ANGLE.
    :param importance_metric: A callable that takes a face key and returns a
    """
    metric = importance_metric or mesh.face_area
    visited: set[int] = set()
    strips: list[Strip] = []

    while len(visited) < mesh.number_of_faces():
        strips.append(get_strip(mesh, visited, metric, max_angle=max_angle))

    return strips


def demo() -> None:
    """
    Demo with sample data.
    """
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
    strips = unwrap_mesh(mesh)
    nester(mesh, strips)


if __name__ == "__main__":
    demo()
