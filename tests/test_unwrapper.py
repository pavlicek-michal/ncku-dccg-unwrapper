"""Unit tests for 2D isometric triangle unwrapping."""

import math

import pytest
from compas.datastructures import Mesh
from compas.geometry import Box

from strip_nester.unwrapper import calculate_2d_coords, place_first_face


def test_calculate_2d_coords():
    len_01 = 3.0
    len_12 = 4.0
    len_20 = 5.0

    p0_2d, p1_2d, p2_2d = calculate_2d_coords(len_01, len_12, len_20)

    assert p0_2d == (0.0, 0.0)
    assert p1_2d == (3.0, 0.0)
    assert math.isclose(p2_2d[0], 3.0, rel_tol=1e-9)
    assert math.isclose(p2_2d[1], 4.0, rel_tol=1e-9)


def test_place_first_face():
    pass
