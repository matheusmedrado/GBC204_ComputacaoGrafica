"""Matrizes 4x4 para o pipeline gráfico 3D (Model, View, Projection).

Convenção: vetores coluna em espaço destro (right-handed), compatível com OpenGL.
Como as matrizes ficam em ordem row-major no NumPy, o upload para o shader usa
`transpose=GL_TRUE` em `glUniformMatrix4fv`, mantendo `P @ V @ M @ p` em Python.
"""

import math
import numpy as np


def normalize(vec):
    arr = np.asarray(vec, dtype=np.float32)
    norm = float(np.linalg.norm(arr))
    if norm < 1e-8:
        return np.zeros_like(arr, dtype=np.float32)
    return arr / norm


def identity():
    return np.eye(4, dtype=np.float32)


def translation(tx, ty, tz):
    m = np.eye(4, dtype=np.float32)
    m[0, 3] = tx
    m[1, 3] = ty
    m[2, 3] = tz
    return m


def scale(sx, sy, sz):
    return np.diag([float(sx), float(sy), float(sz), 1.0]).astype(np.float32)


def rotation_x(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, c, -s, 0.0],
            [0.0, s, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


def rotation_y(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array(
        [
            [c, 0.0, s, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [-s, 0.0, c, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


def rotation_z(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array(
        [
            [c, -s, 0.0, 0.0],
            [s, c, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


def look_at(eye, target, up=(0.0, 1.0, 0.0)):
    """Matriz View: leva coordenadas do mundo para o sistema da câmera."""
    eye_v = np.asarray(eye, dtype=np.float32)
    target_v = np.asarray(target, dtype=np.float32)
    up_v = np.asarray(up, dtype=np.float32)

    forward = normalize(target_v - eye_v)
    right = normalize(np.cross(forward, up_v))
    if float(np.linalg.norm(right)) < 1e-6:
        # Fallback caso a câmera olhe exatamente ao longo do vetor up
        right = normalize(np.cross(forward, np.array([1.0, 0.0, 0.0], dtype=np.float32)))
    cam_up = np.cross(right, forward)

    view = np.eye(4, dtype=np.float32)
    view[0, :3] = right
    view[1, :3] = cam_up
    view[2, :3] = -forward
    view[0, 3] = -float(np.dot(right, eye_v))
    view[1, 3] = -float(np.dot(cam_up, eye_v))
    view[2, 3] = float(np.dot(forward, eye_v))
    return view


def perspective(fov_y_deg, aspect, near, far):
    """Matriz de projeção perspectiva no volume NDC [-1, 1] do OpenGL."""
    if aspect <= 0.0:
        raise ValueError("aspect precisa ser positivo")
    if near <= 0.0 or far <= near:
        raise ValueError("near precisa ser > 0 e menor que far")

    f = 1.0 / math.tan(math.radians(fov_y_deg) * 0.5)
    nf = 1.0 / (near - far)
    return np.array(
        [
            [f / aspect, 0.0, 0.0, 0.0],
            [0.0, f, 0.0, 0.0],
            [0.0, 0.0, (far + near) * nf, 2.0 * far * near * nf],
            [0.0, 0.0, -1.0, 0.0],
        ],
        dtype=np.float32,
    )


def normal_matrix(model):
    """Matriz 3x3 inversa transposta para transformar normais com escala não uniforme."""
    upper = np.asarray(model[:3, :3], dtype=np.float32)
    return np.linalg.inv(upper).T.astype(np.float32)
