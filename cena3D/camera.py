"""Câmera em órbita controlável por mouse e teclado."""

import math
import numpy as np

from .math3d import look_at, normalize, perspective

MIN_PITCH = math.radians(-80.0)
MAX_PITCH = math.radians(80.0)
MIN_DISTANCE = 2.4
MAX_DISTANCE = 22.0
MIN_FOV = 20.0
MAX_FOV = 90.0

PRESETS = {
    "hero": {
        "yaw": math.radians(42.0),
        "pitch": math.radians(17.0),
        "distance": 8.6,
        "target": (0.0, 1.55, 0.10),
    },
    "proa": {
        "yaw": math.radians(12.0),
        "pitch": math.radians(12.0),
        "distance": 6.2,
        "target": (0.0, 1.30, 1.15),
    },
    "popa": {
        "yaw": math.radians(205.0),
        "pitch": math.radians(22.0),
        "distance": 6.8,
        "target": (0.0, 1.40, -0.85),
    },
    "topo": {
        "yaw": math.radians(45.0),
        "pitch": math.radians(68.0),
        "distance": 9.8,
        "target": (0.0, 1.20, 0.0),
    },
}


class OrbitCamera:
    def __init__(
        self,
        target=(0.0, 1.45, 0.15),
        distance=8.4,
        yaw=math.radians(38.0),
        pitch=math.radians(18.0),
        fov=45.0,
        near=0.1,
        far=100.0,
    ):
        self.target = np.array(target, dtype=np.float32)
        self.distance = float(distance)
        self.yaw = float(yaw)
        self.pitch = float(pitch)
        self.fov = float(fov)
        self.near = float(near)
        self.far = float(far)

    def position(self):
        cos_p = math.cos(self.pitch)
        offset = np.array(
            [
                self.distance * cos_p * math.sin(self.yaw),
                self.distance * math.sin(self.pitch),
                self.distance * cos_p * math.cos(self.yaw),
            ],
            dtype=np.float32,
        )
        return self.target + offset

    def view_matrix(self):
        return look_at(self.position(), self.target, (0.0, 1.0, 0.0))

    def projection_matrix(self, aspect):
        return perspective(self.fov, aspect, self.near, self.far)

    def orbit(self, delta_yaw, delta_pitch):
        self.yaw = (self.yaw + delta_yaw) % (2.0 * math.pi)
        self.pitch = max(MIN_PITCH, min(MAX_PITCH, self.pitch + delta_pitch))

    def zoom(self, delta):
        # delta positivo aproxima, negativo afasta
        factor = math.pow(0.90, delta)
        self.distance = max(MIN_DISTANCE, min(MAX_DISTANCE, self.distance * factor))

    def pan(self, dx, dy):
        eye = self.position()
        forward = normalize(self.target - eye)
        world_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        right = normalize(np.cross(forward, world_up))
        up = normalize(np.cross(right, forward))
        scale = self.distance * 0.0022
        self.target = self.target - right * (dx * scale) + up * (dy * scale)

    def adjust_fov(self, delta_deg):
        self.fov = max(MIN_FOV, min(MAX_FOV, self.fov + delta_deg))

    def apply_preset(self, name):
        preset = PRESETS[name]
        self.yaw = preset["yaw"]
        self.pitch = preset["pitch"]
        self.distance = preset["distance"]
        self.target = np.array(preset["target"], dtype=np.float32)

    def reset(self):
        self.apply_preset("hero")
        self.fov = 45.0
        self.near = 0.1
        self.far = 100.0
