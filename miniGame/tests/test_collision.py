import math
import unittest

from miniGame.collision import aabb_aabb, circle_aabb, circle_circle, circle_convex, convex_sat, polygon_aabb
from miniGame.transform import apply, compose, rotation, translation


class CollisionTests(unittest.TestCase):
    def test_circle_circle_overlap_contact_and_gap(self):
        self.assertTrue(circle_circle((0, 0), 2, (0, 1), 1))
        self.assertTrue(circle_circle((0, 0), 2, (3, 4), 3))
        self.assertFalse(circle_circle((0, 0), 2, (3, 4), 2))

    def test_aabb_overlap_contact_and_gap(self):
        box = (0, 0, 4, 4)
        self.assertTrue(aabb_aabb(box, (1, 1, 2, 2)))
        self.assertTrue(aabb_aabb(box, (4, 4, 5, 5)))
        self.assertFalse(aabb_aabb(box, (1, 5, 2, 6)))

    def test_circle_aabb_uses_distance_to_closest_point(self):
        box = (0, 0, 4, 4)
        self.assertTrue(circle_aabb((2, 2), 1, box))
        self.assertTrue(circle_aabb((7, 8), 5, box))
        self.assertFalse(circle_aabb((7, 8), 4, box))

    def test_polygon_aabb_from_rotated_translated_vertices(self):
        polygon = [(-2, -1), (2, -1), (2, 1), (-2, 1)]
        world = apply(compose(rotation(math.pi / 2), translation(10, 20)), polygon)
        for actual, expected in zip(polygon_aabb(world), (9, 18, 11, 22)):
            self.assertAlmostEqual(actual, expected)

    def test_sat_overlap_and_contact(self):
        a = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertTrue(convex_sat(a, [(1, 1), (2, 1), (1, 2)]))
        self.assertTrue(convex_sat(a, [(4, 2), (6, 1), (6, 3)]))

    def test_sat_uses_both_polygons_axes(self):
        a = [(0, 0), (4, 0), (4, 4), (0, 4)]
        b = [(3, 6), (6, 3), (6, 6)]
        self.assertTrue(aabb_aabb(polygon_aabb(a), polygon_aabb(b)))
        self.assertFalse(convex_sat(a, b))
        self.assertFalse(convex_sat(b, a))

    def test_circle_convex_uses_polygon_edges_and_corners(self):
        hull = [(0, 2), (2, 0), (4, 2), (2, 4)]
        self.assertTrue(circle_convex((2, 2), 0.2, hull))
        self.assertTrue(circle_convex((5, 2), 1, hull))
        self.assertFalse(circle_convex((0, 0), 1, hull))
        self.assertFalse(circle_convex((4.6, 2.6), 0.6, hull))
