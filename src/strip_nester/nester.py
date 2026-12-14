import math

from compas.datastructures import Mesh

from strip_nester.shared import Edge, Point2D, Strip
from strip_nester.visualizer import visualize_mesh_and_strips


def categorize_edges(strip: Strip) -> None:
    edge_counts: dict[tuple[int, int], Edge] = {}

    for triangle in strip.triangles:
        for idx in range(3):
            curr_edge = Edge(triangle.order_2d[idx], triangle.order_2d[(idx + 1) % 3])
            edge_key = (curr_edge.start, curr_edge.end)

            existing_edge = edge_counts.get(edge_key)
            if existing_edge is not None:
                existing_edge.times_used += 1
                existing_edge.edge_type = "fold"
            else:
                curr_edge.times_used = 1
                edge_counts[edge_key] = curr_edge

    strip.edges = list(edge_counts.values())


# for every cut edge in strip try to rotate all vertices and choose the lowest area of AABB
def find_rotation(strip: Strip) -> None:
    min_aabb_area = math.inf

    for edge in strip.edges:
        if edge.edge_type != "cut":
            continue

        p_start: Point2D = strip.vertices_2d[edge.start]
        p_end: Point2D = strip.vertices_2d[edge.end]
        dx = p_end.x - p_start.x
        dy = p_end.y - p_start.y
        angle = math.atan2(dy, dx)
        s = math.sin(-angle)
        c = math.cos(-angle)

        min_x, max_x, min_y, max_y = math.inf, -math.inf, math.inf, -math.inf
        for p in strip.vertices_2d.values():
            rot_x = p.x * c - p.y * s
            rot_y = p.x * s + p.y * c

            min_x = min(min_x, rot_x)
            max_x = max(max_x, rot_x)
            min_y = min(min_y, rot_y)
            max_y = max(max_y, rot_y)

        w = max_x - min_x
        h = max_y - min_y

        if w * h < min_aabb_area:
            min_aabb_area = w * h
            strip.aabb.min_x = min_x
            strip.aabb.max_x = max_x
            strip.aabb.min_y = min_y
            strip.aabb.max_y = max_y
            strip.rotation_angle = angle

    if strip.aabb.height > strip.aabb.width:
        strip.rotation_angle -= math.pi / 2

    c = math.cos(-strip.rotation_angle)
    s = math.sin(-strip.rotation_angle)
    rotated_pts: dict[int, Point2D] = {}
    for vkey, p in strip.vertices_2d.items():
        rot_x = p.x * c - p.y * s
        rot_y = p.x * s + p.y * c
        rotated_pts[vkey] = Point2D(rot_x, rot_y)

    min_x = min(p.x for p in rotated_pts.values())
    max_x = max(p.x for p in rotated_pts.values())
    min_y = min(p.y for p in rotated_pts.values())
    max_y = max(p.y for p in rotated_pts.values())

    for vkey, p in rotated_pts.items():
        strip.vertices_2d[vkey] = Point2D(p.x - min_x, p.y - min_y)

    strip.aabb.min_x = 0.0
    strip.aabb.max_x = max_x - min_x
    strip.aabb.min_y = 0.0
    strip.aabb.max_y = max_y - min_y

    print(
        f"Strip rotation angle: {math.degrees(strip.rotation_angle)} degrees, AABB area: {min_aabb_area}"
    )


def nester(mesh: Mesh, strips: list[Strip]) -> None:
    for strip in strips:
        categorize_edges(strip)

        find_rotation(strip)

    visualize_mesh_and_strips(mesh, strips)
