from pathlib import Path
import tempfile
import unittest
import numpy as np

from cena3D.main import _save_png

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class SavePngTests(unittest.TestCase):
    def test_writes_valid_png_regardless_of_filename_suffix(self):
        img = np.array(
            [
                [[255, 0, 0], [0, 255, 0]],
                [[0, 0, 255], [255, 255, 0]],
            ],
            dtype=np.uint8,
        )
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("capture.png", "capture_no_ext", "capture.jpg"):
                out = Path(tmp) / name
                _save_png(out, img)
                data = out.read_bytes()
                self.assertTrue(data.startswith(PNG_SIGNATURE), f"{name} deve ser PNG válido")
                self.assertIn(b"IHDR", data)
                self.assertIn(b"IEND", data)
