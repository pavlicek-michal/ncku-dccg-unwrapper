from __future__ import annotations

import math
from collections.abc import Callable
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


MAX_ANGLE = math.pi / 3  # 60 degrees in radians

import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def visualize_mesh_and_strips(mesh: Mesh, strips: list[list[PlacedTriangle]]) -> None:
    fig = plt.figure(figsize=(13, 6))
    ax_3d = fig.add_subplot(1, 2, 1, projection="3d")
    ax_2d = fig.add_subplot(1, 2, 2)

    palette = ["#cfe2ff", "#d1e7dd", "#fff3cd", "#f8d7da", "#e2d9f3", "#cff4fc"]
    face_colors: dict[int, str] = {}
    for s_idx, strip in enumerate(strips):
        for t_idx, tri in enumerate(strip):
            face_colors[tri.fkey] = palette[(s_idx + t_idx) % len(palette)]

    # 1. Vykreslení původní 3D meshe
    polys_3d = []
    colors_3d = []
    all_pts_3d = []

    for fkey in mesh.faces():
        if not isinstance(fkey, int):
            continue
        pts = [mesh.vertex_coordinates(v) for v in mesh.face_vertices(fkey)]
        polys_3d.append(pts)
        colors_3d.append(face_colors.get(fkey, "#eeeeee"))
        all_pts_3d.extend(pts)

        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        cz = sum(p[2] for p in pts) / 3
        ax_3d.text(cx, cy, cz, f"f{fkey}", fontsize=9, fontweight="bold", ha="center")

    collection = Poly3DCollection(
        polys_3d, facecolors=colors_3d, edgecolors="black", linewidths=1.2, alpha=0.9
    )
    ax_3d.add_collection3d(collection)

    # Sjednocení měřítka os ve 3D, aby se trojúhelníky nedeformovaly
    xs, ys, zs = zip(*all_pts_3d)
    mid_x, mid_y, mid_z = (
        (min(xs) + max(xs)) / 2,
        (min(ys) + max(ys)) / 2,
        (min(zs) + max(zs)) / 2,
    )
    half_range = (
        max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 0.1) * 0.65
    )
    ax_3d.set_xlim(mid_x - half_range, mid_x + half_range)
    ax_3d.set_ylim(mid_y - half_range, mid_y + half_range)
    ax_3d.set_zlim(mid_z - half_range, mid_z + half_range)
    ax_3d.set_box_aspect((1, 1, 1))
    ax_3d.set_title("3D Mesh")

    # 2. Vykreslení rozbalených 2D stripů vedle sebe
    x_offset = 0.0
    for strip in strips:
        pts_all = [pt for tri in strip for pt in tri.vertices_2d.values()]
        min_x = min(p.x for p in pts_all)
        max_x = max(p.x for p in pts_all)
        min_y = min(p.y for p in pts_all)

        for tri in strip:
            pts = [
                (x_offset + tri.vertices_2d[v].x - min_x, tri.vertices_2d[v].y - min_y)
                for v in tri.order
            ]
            patch = Polygon(
                pts,
                closed=True,
                facecolor=face_colors[tri.fkey],
                edgecolor="black",
                linewidth=1.5,
            )
            ax_2d.add_patch(patch)

            gx = sum(p[0] for p in pts) / 3
            gy = sum(p[1] for p in pts) / 3
            ax_2d.text(
                gx,
                gy,
                f"f{tri.fkey}",
                fontsize=9,
                fontweight="bold",
                ha="center",
                va="center",
            )

            for v, (vx, vy) in zip(tri.order, pts):
                ax_2d.text(vx, vy, str(v), fontsize=8, color="darkred")

        x_offset += (max_x - min_x) + 0.5

    ax_2d.autoscale_view()
    ax_2d.set_aspect("equal", adjustable="box")
    ax_2d.set_title("Unwrapped 2D Strips")

    plt.tight_layout()
    plt.show()


@dataclass
class PlacedTriangle:
    fkey: int
    # vkey to 2D coords
    vertices_2d: dict[int, Point2D]
    # ccw order of vertices
    order: tuple[int, int, int]


def unwrapper():
    vertices = [
        [0.0, 0.0, 1.0],
        [1.0, 0.0, 0.2],
        [0.5, 0.8660254, -1.0],
        [1.5, 0.8660254, -0.5],
        [0.0, 0.8660254, 1.0],
    ]

    faces = [
        [0, 1, 2],
        [1, 3, 2],
        [0, 2, 4],
    ]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    visited: set[int] = set()
    strips = []
    while len(visited) != mesh.number_of_faces():
        curr_strip = get_strip(mesh, visited, mesh.face_area)
        strips.append(curr_strip)

    visualize_mesh_and_strips(mesh, strips)


@dataclass
class NeighborImportance:
    fkey: int
    importance: float


def first_triangle(mesh: Mesh, visited: set[int]) -> PlacedTriangle:
    start_fkey: int | None = None
    lowest_fkey_degree = math.inf

    for fkey in mesh.faces(False):
        if not isinstance(fkey, int):
            continue

        if fkey in visited:
            continue

        if len(set(mesh.face_neighbors(fkey)) - visited) < lowest_fkey_degree:
            start_fkey = fkey
            lowest_fkey_degree = len(mesh.face_neighbors(fkey))

    if start_fkey is None:
        raise ValueError("No unvisited faces found in the mesh.")

    start_triangle = place_first_face(mesh, start_fkey)

    return start_triangle


def get_strip(mesh: Mesh, visited: set[int], importance_metric: Callable[[int], float]):
    strip: list[PlacedTriangle] = []

    start_triangle = first_triangle(mesh, visited)

    strip.append(start_triangle)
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

        curr = place_face(mesh, chosen_triangle.fkey, curr)
        visited.add(curr.fkey)
        strip.append(curr)

    return strip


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
