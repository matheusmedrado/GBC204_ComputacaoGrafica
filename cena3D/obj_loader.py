"""Carregador Wavefront OBJ + MTL para malhas 3D exportadas do Blender."""

from dataclasses import dataclass
from pathlib import Path
import numpy as np

DEFAULT_COLOR = (0.78, 0.78, 0.78)


@dataclass(frozen=True)
class MeshData:
    # Array float32 (N, 9): [px, py, pz, nx, ny, nz, r, g, b]
    vertices: np.ndarray
    vertex_count: int
    triangle_count: int
    bounds_min: tuple
    bounds_max: tuple
    materials: dict


def load_mtl(path):
    """Lê cores difusas (Kd) de um arquivo .mtl."""
    materials = {}
    mtl_path = Path(path)
    if not mtl_path.exists():
        return materials

    current = None
    with mtl_path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            tag = parts[0]
            if tag == "newmtl" and len(parts) >= 2:
                current = " ".join(parts[1:])
                materials.setdefault(current, DEFAULT_COLOR)
            elif tag == "Kd" and current is not None and len(parts) >= 4:
                materials[current] = (float(parts[1]), float(parts[2]), float(parts[3]))
    return materials


def _resolve_index(raw, count):
    idx = int(raw)
    return idx - 1 if idx > 0 else count + idx


def _face_normal(p0, p1, p2):
    a = np.asarray(p0, dtype=np.float32)
    b = np.asarray(p1, dtype=np.float32)
    c = np.asarray(p2, dtype=np.float32)
    n = np.cross(b - a, c - a)
    length = float(np.linalg.norm(n))
    if length < 1e-8:
        return (0.0, 1.0, 0.0)
    n = n / length
    return (float(n[0]), float(n[1]), float(n[2]))


def load_obj(path):
    """Carrega um arquivo .obj (e seu .mtl associado) em vértices triangulados."""
    obj_path = Path(path)
    positions = []
    normals = []
    materials = {}
    current_color = DEFAULT_COLOR
    rows = []

    with obj_path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            tag = parts[0]

            if tag == "mtllib" and len(parts) >= 2:
                mtl_name = " ".join(parts[1:])
                materials.update(load_mtl(obj_path.parent / mtl_name))
            elif tag == "usemtl" and len(parts) >= 2:
                mat_name = " ".join(parts[1:])
                current_color = materials.get(mat_name, DEFAULT_COLOR)
            elif tag == "v" and len(parts) >= 4:
                positions.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif tag == "vn" and len(parts) >= 4:
                normals.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif tag == "f" and len(parts) >= 4:
                face_verts = []
                for token in parts[1:]:
                    pieces = token.split("/")
                    vi = _resolve_index(pieces[0], len(positions))
                    ni = None
                    if len(pieces) >= 3 and pieces[2]:
                        ni = _resolve_index(pieces[2], len(normals))
                    face_verts.append((vi, ni))

                # Triangulação em leque para quads e polígonos maiores
                r, g, b = current_color
                for i in range(1, len(face_verts) - 1):
                    tri = (face_verts[0], face_verts[i], face_verts[i + 1])
                    p0, p1, p2 = (positions[tri[0][0]], positions[tri[1][0]], positions[tri[2][0]])
                    fallback_n = None
                    for vi, ni in tri:
                        px, py, pz = positions[vi]
                        if ni is not None:
                            nx, ny, nz = normals[ni]
                        else:
                            if fallback_n is None:
                                fallback_n = _face_normal(p0, p1, p2)
                            nx, ny, nz = fallback_n
                        rows.append((px, py, pz, nx, ny, nz, r, g, b))

    if not rows:
        raise ValueError(f"Nenhuma face encontrada em {obj_path}")

    vertices = np.asarray(rows, dtype=np.float32)
    coords = vertices[:, :3]
    bmin = tuple(float(v) for v in coords.min(axis=0))
    bmax = tuple(float(v) for v in coords.max(axis=0))
    return MeshData(
        vertices=vertices,
        vertex_count=len(vertices),
        triangle_count=len(vertices) // 3,
        bounds_min=bmin,
        bounds_max=bmax,
        materials=materials,
    )
