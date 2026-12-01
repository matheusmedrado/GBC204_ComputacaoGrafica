import math
import unittest
import numpy as np

from cena3D.math3d import (
    identity,
    look_at,
    normal_matrix,
    normalize,
    perspective,
    rotation_x,
    rotation_y,
    rotation_z,
    scale,
    translation,
)


class Math3DTests(unittest.TestCase):
    def test_translation_and_scale(self):
        p = np.array([1.0, 2.0, 3.0, 1.0], dtype=np.float32)
        m = translation(4.0, -1.0, 2.0) @ scale(2.0, 3.0, 0.5)
        out = m @ p
        np.testing.assert_allclose(out, [6.0, 5.0, 3.5, 1.0], atol=1e-5)

    def test_rotations_right_handed(self):
        px = np.array([1.0, 0.0, 0.0, 1.0], dtype=np.float32)
        py = np.array([0.0, 1.0, 0.0, 1.0], dtype=np.float32)
        np.testing.assert_allclose(rotation_z(math.pi / 2) @ px, [0.0, 1.0, 0.0, 1.0], atol=1e-5)
        np.testing.assert_allclose(rotation_x(math.pi / 2) @ py, [0.0, 0.0, 1.0, 1.0], atol=1e-5)
        np.testing.assert_allclose(rotation_y(math.pi / 2) @ px, [0.0, 0.0, -1.0, 1.0], atol=1e-5)

    def test_look_at_places_target_on_negative_z(self):
        v = look_at((0.0, 0.0, 5.0), (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        target_view = v @ np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)
        np.testing.assert_allclose(target_view, [0.0, 0.0, -5.0, 1.0], atol=1e-5)

    def test_perspective_maps_near_and_far_to_ndc(self):
        p = perspective(60.0, 16.0 / 9.0, 0.5, 50.0)
        near_clip = p @ np.array([0.0, 0.0, -0.5, 1.0], dtype=np.float32)
        far_clip = p @ np.array([0.0, 0.0, -50.0, 1.0], dtype=np.float32)
        self.assertAlmostEqual(float(near_clip[2] / near_clip[3]), -1.0, places=5)
        self.assertAlmostEqual(float(far_clip[2] / far_clip[3]), 1.0, places=5)

    def test_perspective_rejects_invalid_planes(self):
        with self.assertRaises(ValueError):
            perspective(45.0, 1.0, 0.0, 10.0)
        with self.assertRaises(ValueError):
            perspective(45.0, 1.0, 10.0, 5.0)

    def test_normal_matrix_preserves_orthogonality_under_nonuniform_scale(self):
        m = scale(2.0, 0.5, 1.0)
        n_mat = normal_matrix(m)
        tangent = m[:3, :3] @ np.array([1.0, 1.0, 0.0], dtype=np.float32)
        normal = n_mat @ normalize([1.0, -1.0, 0.0])
        self.assertAlmostEqual(float(np.dot(tangent, normal)), 0.0, places=5)

    def test_identity(self):
        np.testing.assert_allclose(identity(), np.eye(4, dtype=np.float32))
