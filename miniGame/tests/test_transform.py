import math
import unittest

from miniGame.transform import apply, compose, rotation, scale, translation


class TransformTests(unittest.TestCase):
    def test_translation_of_multiple_points(self):
        points = [(0, 0), (3, -1)]
        self.assertEqual(apply(translation(5, -2), points), [(5, -2), (8, -3)])
        self.assertEqual(points, [(0, 0), (3, -1)])

    def test_nonuniform_scale(self):
        self.assertEqual(apply(scale(2, 3), [(4, -2)]), [(8, -6)])

    def test_rotation_in_radians(self):
        [(x, y)] = apply(rotation(math.pi / 6), [(6, 1)])
        self.assertAlmostEqual(x, 3 * math.sqrt(3) - 0.5)
        self.assertAlmostEqual(y, 3 + math.sqrt(3) / 2)

    def test_compose_applies_transformations_left_to_right(self):
        matrix = compose(scale(2, 3), rotation(math.pi / 2), translation(10, 20))
        [(x, y)] = apply(matrix, [(2, 1)])
        self.assertAlmostEqual(x, 7)
        self.assertAlmostEqual(y, 24)

    def test_compose_without_transforms_is_identity(self):
        self.assertEqual(apply(compose(), [(3, -1)]), [(3, -1)])
