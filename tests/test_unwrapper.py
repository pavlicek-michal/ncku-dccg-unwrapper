"""Unit tests for 2D isometric triangle unwrapping."""

import math

import pytest
from compas.datastructures import Mesh
from compas.geometry import Box

from strip_nester.unwrapper import (
    calculate_2d_coords,
    find_shared_edge,
    get_strip,
    place_face,
    place_first_face,
)


def test_calculate_2d_coords():
    len_01 = 3.0
    len_12 = 4.0
    len_20 = 5.0

    p0_2d, p1_2d, p2_2d = calculate_2d_coords(len_01, len_12, len_20)

    assert p0_2d == (0.0, 0.0)
    assert p1_2d == (3.0, 0.0)
    assert math.isclose(p2_2d[0], 3.0, rel_tol=1e-9)
    assert math.isclose(p2_2d[1], 4.0, rel_tol=1e-9)


def test_area_equals_first_2d():
    vertices = [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [1.0, 1.0, 0.0],
    ]

    faces = [[0, 1, 2]]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    fkey = 0
    placed_triangle = place_first_face(mesh, fkey)

    area_3d = mesh.face_area(fkey)
    area_2d = placed_triangle.area

    assert math.isclose(area_3d, area_2d, rel_tol=1e-9)


def test_area_equals_first_3d():
    vertices = [
        [67.57, -38.23, 98.12],
        [123.45, 67.89, -12.34],
        [-45.67, 89.01, 23.45],
    ]

    faces = [[0, 1, 2]]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    fkey = 0
    placed_triangle = place_first_face(mesh, fkey)

    area_3d = mesh.face_area(fkey)
    area_2d = placed_triangle.area

    assert math.isclose(area_3d, area_2d, rel_tol=1e-9)


def test_area_equals_next_2d():
    vertices = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]]

    faces = [[0, 1, 2], [0, 2, 3]]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    fkey = 0
    first_triangle = place_first_face(mesh, fkey)

    fkey_next = 1
    next_triangle = place_face(mesh, fkey_next, first_triangle)

    area_3d = mesh.face_area(fkey_next)
    area_2d = next_triangle.area

    assert math.isclose(area_3d, area_2d, rel_tol=1e-9)


def test_area_equals_next_3d():
    vertices = [
        [67.57, -38.23, 98.12],
        [123.45, 67.89, -12.34],
        [-45.67, 89.01, 23.45],
        [-12.34, -56.78, 90.12],
    ]

    faces = [[0, 1, 2], [0, 2, 3]]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    fkey = 0
    first_triangle = place_first_face(mesh, fkey)

    fkey_next = 1
    next_triangle = place_face(mesh, fkey_next, first_triangle)

    area_3d = mesh.face_area(fkey_next)
    area_2d = next_triangle.area

    assert math.isclose(area_3d, area_2d, rel_tol=1e-9)


def test_lenghts_same():
    vertices = [
        [67.57, -38.23, 98.12],
        [123.45, 67.89, -12.34],
        [-45.67, 89.01, 23.45],
    ]

    faces = [[0, 1, 2]]
    mesh = Mesh.from_vertices_and_faces(vertices, faces)

    fkey = 0
    first_triangle = place_first_face(mesh, fkey)

    for i in range(3):
        edge_3d = (first_triangle.order[i], first_triangle.order[(i + 1) % 3])
        length_3d = mesh.edge_length(edge_3d)
        length_2d = (
            first_triangle.vertices_2d[edge_3d[0]]
            - first_triangle.vertices_2d[edge_3d[1]]
        ).length()

        assert math.isclose(length_3d, length_2d, rel_tol=1e-9)


def test_no_shared_vertex():
    vertices_1 = (0, 1, 2)
    vertices_2 = (3, 4, 5)

    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge(vertices_1, vertices_2)


def test_one_shared_vertex():
    vertices_1 = (0, 1, 2)
    vertices_2 = (2, 4, 5)

    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge(vertices_1, vertices_2)


def test_three_shared_vertex():
    vertices_1 = (0, 1, 2)
    vertices_2 = (0, 1, 2)

    with pytest.raises(ValueError, match="does not share an edge"):
        find_shared_edge(vertices_1, vertices_2)


def test_shared_vertex():
    vertices_1 = (0, 1, 2)
    vertices_2 = (1, 2, 3)

    shared_edge = find_shared_edge(vertices_1, vertices_2)

    assert shared_edge != (1, 2, 0)
    assert shared_edge == (2, 1, 0)


def test_get_strip_covers_all_faces():
    mesh = Box(1.0).to_mesh()
    mesh.quads_to_triangles()

    visited: set[int] = set()
    strips = []
    while len(visited) != mesh.number_of_faces():
        strips.append(get_strip(mesh, visited, mesh.face_area))

    all_fkeys = [tri.fkey for strip in strips for tri in strip]
    assert len(all_fkeys) == mesh.number_of_faces()
    assert len(set(all_fkeys)) == mesh.number_of_faces()
