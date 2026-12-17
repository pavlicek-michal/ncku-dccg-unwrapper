"""Unit tests for nester.py."""

import math

import pytest

from strip_nester.nester import Sheet, categorize_edges, find_rotation, try_place_strip
from strip_nester.shared import AABB, PlacedTriangle, Point2D, Strip


def test_edge_categorization():
    strip = Strip()

    t1 = PlacedTriangle(
        fkey=1,
        vertices_2d={0: Point2D(0, 0), 1: Point2D(1, 0), 2: Point2D(0, 1)},
        order=(0, 1, 2),
        order_2d=(0, 1, 2),
    )
    t2 = PlacedTriangle(
        fkey=2,
        vertices_2d={1: Point2D(1, 0), 3: Point2D(1, 1), 2: Point2D(0, 1)},
        order=(1, 3, 2),
        order_2d=(1, 3, 2),
    )

    strip.triangles.extend([t1, t2])
    categorize_edges(strip)

    fold_edges = [e for e in strip.edges if e.edge_type == "fold"]
    cut_edges = [e for e in strip.edges if e.edge_type == "cut"]

    assert len(fold_edges) == 1
    assert len(cut_edges) == 4


def test_rotation_square():
    strip = Strip()

    t1 = PlacedTriangle(
        fkey=1,
        vertices_2d={0: Point2D(0, 0), 1: Point2D(1, 0), 2: Point2D(0, 1)},
        order=(0, 1, 2),
        order_2d=(0, 1, 2),
    )
    t2 = PlacedTriangle(
        fkey=2,
        vertices_2d={1: Point2D(1, 0), 3: Point2D(1, 1), 2: Point2D(0, 1)},
        order=(1, 3, 2),
        order_2d=(1, 3, 2),
    )

    strip.vertices_2d = {
        0: Point2D(0, 0),
        1: Point2D(1, 0),
        2: Point2D(0, 1),
        3: Point2D(1, 1),
    }

    strip.triangles.extend([t1, t2])

    categorize_edges(strip)

    find_rotation(strip)

    viable_angles = [0.0, math.pi / 2, math.pi, 3 * math.pi / 2]
    assert any(math.isclose(strip.rotation_angle, angle) for angle in viable_angles)
    assert math.isclose(strip.aabb.area, 1.0)


def test_find_rotation_reduces_aabb():
    strip = Strip()

    verts = {
        0: Point2D(0.0, 0.0),
        1: Point2D(4.0, 4.0),
        2: Point2D(1.0, 3.0),
    }

    t1 = PlacedTriangle(
        fkey=1,
        vertices_2d=verts,
        order=(0, 1, 2),
        order_2d=(0, 1, 2),
    )

    strip.vertices_2d = dict(verts)
    strip.triangles.append(t1)

    initial_area = 4.0 * 4.0

    categorize_edges(strip)
    find_rotation(strip)

    assert strip.aabb.width * strip.aabb.height < initial_area
    assert math.isclose(strip.aabb.area, 8.0)
    assert math.isclose(strip.aabb.min_x, 0.0)
    assert math.isclose(strip.aabb.min_y, 0.0)
    assert strip.aabb.width >= strip.aabb.height
    for p in strip.vertices_2d.values():
        assert 0.0 <= p.x <= strip.aabb.width + 1e-9
        assert 0.0 <= p.y <= strip.aabb.height + 1e-9


def test_empty_sheet():
    sheet = Sheet(1200, 600)
    strip = Strip()
    strip.aabb = AABB(0, 200, 0, 200)

    assert try_place_strip(sheet, strip) == True
    assert math.isclose(strip.offset.x, 0.0)
    assert math.isclose(strip.offset.y, 0.0)


def test_strip_placement_successful_x():
    sheet = Sheet(1200, 600)
    strip1 = Strip()
    strip1.aabb = AABB(0, 200, 0, 200)

    sheet.strips.append(strip1)

    strip2 = Strip()
    strip2.aabb = AABB(0, 200, 0, 200)

    assert try_place_strip(sheet, strip2) == True
    assert math.isclose(strip2.offset.x, 200.0)
    assert math.isclose(strip2.offset.y, 0.0)


def test_strip_placement_unsuccessful_x():
    sheet = Sheet(399, 200)
    strip1 = Strip()
    strip1.aabb = AABB(0, 200, 0, 200)

    sheet.strips.append(strip1)

    strip2 = Strip()
    strip2.aabb = AABB(0, 200, 0, 200)

    assert try_place_strip(sheet, strip2) == False


def test_strip_placement_successful_y():
    sheet = Sheet(200, 600)
    strip1 = Strip()
    strip1.aabb = AABB(0, 200, 0, 200)

    sheet.strips.append(strip1)

    strip2 = Strip()
    strip2.aabb = AABB(0, 200, 0, 200)

    assert try_place_strip(sheet, strip2) == True
    assert math.isclose(strip2.offset.x, 0.0)
    assert math.isclose(strip2.offset.y, 200.0)


def test_strip_placement_unsuccessful_y():
    sheet = Sheet(200, 300)
    strip1 = Strip()
    strip1.aabb = AABB(0, 200, 0, 200)

    sheet.strips.append(strip1)

    strip2 = Strip()
    strip2.aabb = AABB(0, 200, 0, 200)

    assert try_place_strip(sheet, strip2) == False
