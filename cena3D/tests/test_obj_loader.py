from pathlib import Path
import tempfile
import unittest
import numpy as np

from cena3D.obj_loader import load_obj

MODEL_OBJ = Path(__file__).resolve().parent.parent / "assets" / "going_merry.obj"
MODEL_BLEND = Path(__file__).resolve().parent.parent / "assets" / "going_merry.blend"


class ObjLoaderTests(unittest.TestCase):
    def test_loads_going_merry_asset_and_blend_exists(self):
        self.assertTrue(MODEL_BLEND.exists(), "Arquivo fonte .blend do Blender precisa existir")
        self.assertTrue(MODEL_OBJ.exists(), "Arquivo exportado .obj precisa existir")

        mesh = load_obj(MODEL_OBJ)
        self.assertGreater(mesh.triangle_count, 500)
        self.assertEqual(mesh.vertices.shape, (mesh.vertex_count, 9))
        self.assertGreaterEqual(len(mesh.materials), 10)
        self.assertIn("WoodHull", mesh.materials)
        self.assertIn("SheepWool", mesh.materials)

    def test_triangulates_quad_and_computes_fallback_normals(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            (tmp_dir / "mat.mtl").write_text("newmtl Red\nKd 1.0 0.0 0.0\n", encoding="utf-8")
            obj = tmp_dir / "quad.obj"
            obj.write_text(
                "mtllib mat.mtl\n"
                "usemtl Red\n"
                "v 0 0 0\n"
                "v 1 0 0\n"
                "v 1 0 1\n"
                "v 0 0 1\n"
                "f 1 2 3 4\n",
                encoding="utf-8",
            )
            mesh = load_obj(obj)
            self.assertEqual(mesh.triangle_count, 2)
            self.assertEqual(mesh.vertex_count, 6)
            # Cor difusa do material Red aplicada a todos os vértices
            np.testing.assert_allclose(mesh.vertices[:, 6:9], np.tile([1.0, 0.0, 0.0], (6, 1)))
            # Normal calculada automaticamente ao longo do eixo Y
            np.testing.assert_allclose(np.abs(mesh.vertices[:, 4]), np.ones(6), atol=1e-5)
