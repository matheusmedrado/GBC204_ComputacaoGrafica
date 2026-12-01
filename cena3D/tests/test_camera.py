import math
import unittest
import numpy as np

from cena3D.camera import MAX_DISTANCE, MAX_FOV, MAX_PITCH, MIN_DISTANCE, MIN_FOV, MIN_PITCH, OrbitCamera


class CameraTests(unittest.TestCase):
    def test_orbit_clamps_pitch(self):
        cam = OrbitCamera()
        cam.orbit(0.0, 10.0)
        self.assertAlmostEqual(cam.pitch, MAX_PITCH)
        cam.orbit(0.0, -20.0)
        self.assertAlmostEqual(cam.pitch, MIN_PITCH)

    def test_zoom_respects_bounds(self):
        cam = OrbitCamera(distance=8.0)
        cam.zoom(100.0)
        self.assertAlmostEqual(cam.distance, MIN_DISTANCE)
        cam.zoom(-100.0)
        self.assertAlmostEqual(cam.distance, MAX_DISTANCE)

    def test_fov_adjustment_clamps(self):
        cam = OrbitCamera(fov=45.0)
        cam.adjust_fov(100.0)
        self.assertEqual(cam.fov, MAX_FOV)
        cam.adjust_fov(-200.0)
        self.assertEqual(cam.fov, MIN_FOV)

    def test_position_distance_matches_radius(self):
        cam = OrbitCamera(target=(1.0, 2.0, -1.0), distance=7.5, yaw=math.radians(30), pitch=math.radians(25))
        dist = float(np.linalg.norm(cam.position() - cam.target))
        self.assertAlmostEqual(dist, 7.5, places=5)

    def test_presets_and_reset(self):
        cam = OrbitCamera()
        cam.apply_preset("popa")
        cam.adjust_fov(20.0)
        cam.reset()
        self.assertEqual(cam.fov, 45.0)
        self.assertAlmostEqual(cam.yaw, math.radians(42.0))
