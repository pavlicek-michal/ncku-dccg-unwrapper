"""Unit tests for 2D isometric triangle unwrapping."""

import math

import pytest
from compas.datastructures import Mesh
from compas.geometry import Box

from strip_nester.shared import Point2D
from strip_nester.unwrapper import (
    sss_to_coords,
    find_shared_edge,
    place_face,
    place_first_face,
    unwrap_mesh,
)


def test_calculate_2d_coords():
    p0_2d, p1_2d, p2_2d = sss_to_coords(3.0, 4.0, 5.0)

    assert p0_2d == Point2D(0.0, 0.0)
    assert p1_2d == Point2D(3.0, 0.0)
    assert math.isclose(p2_2d.x, 3.0, rel_tol=1e-9)
    assert math.isclose(p2_2d.y, 4.0, rel_tol=1e-9)


def test_area_equals_first_2d():
    mesh = Mesh.from_vertices_and_faces(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0]],
        [[0, 1, 2]],
    )
    placed_triangle = place_first_face(mesh, 0)

    assert math.isclose(mesh.face_area(0), placed_triangle.area, rel_tol=1e-9)


def test_area_equals_first_3d():
    mesh = Mesh.from_vertices_and_faces(
        [
            [67.57, -38.23, 98.12],
            [123.45, 67.89, -12.34],
            [-45.67, 89.01, 23.45],
        ],
        [[0, 1, 2]],
    )
    placed_triangle = place_first_face(mesh, 0)

    assert math.isclose(mesh.face_area(0), placed_triangle.area, rel_tol=1e-9)


def test_area_equals_next_2d():
    mesh = Mesh.from_vertices_and_faces(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]],
        [[0, 1, 2], [0, 2, 3]],
    )
    first_triangle = place_first_face(mesh, 0)
    next_triangle = place_face(mesh, 1, first_triangle)

    assert math.isclose(mesh.face_area(1), next_triangle.area, rel_tol=1e-9)


def test_area_equals_next_3d():
    mesh = Mesh.from_vertices_and_faces(
        [
            [67.57, -38.23, 98.12],
            [123.45, 67.89, -12.34],
            [-45.67, 89.01, 23.45],
            [-12.34, -56.78, 90.12],
        ],
        [[0, 1, 2], [0, 2, 3]],
    )
    first_triangle = place_first_face(mesh, 0)
    next_triangle = place_face(mesh, 1, first_triangle)

    assert math.isclose(mesh.face_area(1), next_triangle.area, rel_tol=1e-9)


def test_lengths_same():
    mesh = Mesh.from_vertices_and_faces(
        [
            [67.57, -38.23, 98.12],
            [123.45, 67.89, -12.34],
            [-45.67, 89.01, 23.45],
        ],
        [[0, 1, 2]],
    )
    first_triangle = place_first_face(mesh, 0)

    for i in range(3):
        edge_3d = (first_triangle.order[i], first_triangle.order[(i + 1) % 3])
        length_3d = mesh.edge_length(edge_3d)
        length_2d = (
            first_triangle.vertices_2d[edge_3d[0]]
            - first_triangle.vertices_2d[edge_3d[1]]
        ).length()

        assert math.isclose(length_3d, length_2d, rel_tol=1e-9)


def test_no_shared_vertex():
    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge((0, 1, 2), (3, 4, 5))


def test_one_shared_vertex():
    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge((0, 1, 2), (2, 4, 5))


def test_three_shared_vertex():
    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge((0, 1, 2), (0, 1, 2))


def test_shared_vertex():
    shared_edge = find_shared_edge((0, 1, 2), (1, 2, 3))

    assert shared_edge != (1, 2, 0)
    assert shared_edge == (2, 1, 0)


def test_unwrap_mesh_covers_all_faces():
    mesh = Box(1.0).to_mesh()
    mesh.quads_to_triangles()

    strips = unwrap_mesh(mesh)

    all_fkeys = [tri.fkey for strip in strips for tri in strip.triangles]
    assert len(all_fkeys) == mesh.number_of_faces()
    assert len(set(all_fkeys)) == mesh.number_of_faces()


def test_strip_deduplicates_shared_vertices():
    mesh = Mesh.from_vertices_and_faces(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]],
        [[0, 1, 2], [0, 2, 3]],
    )
    strips = unwrap_mesh(mesh)

    assert len(strips) == 1
    assert len(strips[0].triangles) == 2
    assert len(strips[0].vertices_2d) == 4
