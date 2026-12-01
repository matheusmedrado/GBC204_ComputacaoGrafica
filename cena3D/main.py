"""Aplicação principal: visualizador OpenGL 3D do Going Merry."""

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import struct
import sys
import zlib

import glfw
import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "cena3D"

from .camera import OrbitCamera
from .controls import Controls
from .obj_loader import load_obj
from .renderer import SceneRenderer, read_framebuffer_rgb

WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 720
DEFAULT_MODEL = Path(__file__).resolve().parent / "assets" / "going_merry.obj"


@dataclass
class SceneState:
    animate: bool = True
    wireframe: bool = False
    orbit_light: bool = False
    anim_time: float = 0.0
    light_angle: float = math.radians(52.0)

    def update(self, dt):
        if self.animate:
            self.anim_time += dt
        if self.orbit_light:
            self.light_angle = (self.light_angle + 0.55 * dt) % (2.0 * math.pi)

    def reset(self):
        self.animate = True
        self.wireframe = False
        self.orbit_light = False
        self.anim_time = 0.0
        self.light_angle = math.radians(52.0)


def _format_title(camera, scene, mesh):
    anim = "ON" if scene.animate else "OFF"
    wire = "ON" if scene.wireframe else "OFF"
    return (
        f"Going Merry 3D ({mesh.triangle_count} tris) | "
        f"FOV {camera.fov:.0f}° | Dist {camera.distance:.1f} | "
        f"Anim: {anim} | Wireframe: {wire}"
    )


def _png_chunk(chunk_type, data):
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _save_png(path, rgb_array):
    """Grava um array RGB uint8 (H, W, 3) em PNG usando apenas a biblioteca padrão."""
    arr = np.ascontiguousarray(rgb_array, dtype=np.uint8)
    height, width, channels = arr.shape
    if channels != 3:
        raise ValueError("Esperado array RGB de 3 canais")

    # Cada linha começa com o byte de filtro 0 (None)
    raw = b"".join(b"\x00" + arr[row].tobytes() for row in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(raw, level=6))
        + _png_chunk(b"IEND", b"")
    )

    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(png_bytes)


def run(model_path=DEFAULT_MODEL, screenshot_path=None, preset="hero"):
    mesh = load_obj(model_path)

    if not glfw.init():
        raise RuntimeError("Não deu pra iniciar o GLFW")

    try:
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
        glfw.window_hint(glfw.DEPTH_BITS, 24)
        glfw.window_hint(glfw.SAMPLES, 4)

        window = glfw.create_window(WINDOW_WIDTH, WINDOW_HEIGHT, "Going Merry 3D", None, None)
        if not window:
            raise RuntimeError("Não deu pra criar a janela OpenGL 3.3")

        glfw.make_context_current(window)
        glfw.swap_interval(1)

        camera = OrbitCamera()
        camera.apply_preset(preset)
        scene = SceneState()
        controls = Controls(window, camera, scene)
        renderer = SceneRenderer(mesh)

        if screenshot_path is not None:
            fb_w, fb_h = glfw.get_framebuffer_size(window)
            scene.anim_time = 0.4
            renderer.render(fb_w, fb_h, camera, scene)
            glfw.swap_buffers(window)
            renderer.render(fb_w, fb_h, camera, scene)
            _save_png(screenshot_path, read_framebuffer_rgb(fb_w, fb_h))
            renderer.destroy()
            return

        previous = glfw.get_time()
        last_title = ""

        try:
            while not glfw.window_should_close(window):
                glfw.poll_events()
                if glfw.window_should_close(window):
                    break

                now = glfw.get_time()
                dt = min(now - previous, 0.1)
                previous = now

                controls.apply_continuous(dt)
                scene.update(dt)

                fb_w, fb_h = glfw.get_framebuffer_size(window)
                renderer.render(fb_w, fb_h, camera, scene)

                title = _format_title(camera, scene, mesh)
                if title != last_title:
                    glfw.set_window_title(window, title)
                    last_title = title

                glfw.swap_buffers(window)
        finally:
            renderer.destroy()
    finally:
        glfw.terminate()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Visualizador 3D do Going Merry em OpenGL")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help="Caminho para o arquivo .obj")
    parser.add_argument("--screenshot", type=Path, default=None, help="Salva um PNG da cena e encerra")
    parser.add_argument(
        "--preset",
        choices=("hero", "proa", "popa", "topo"),
        default="hero",
        help="Ângulo inicial da câmera",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    run(model_path=args.model, screenshot_path=args.screenshot, preset=args.preset)
