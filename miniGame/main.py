import sys
from pathlib import Path

import glfw
from OpenGL.GL import (GL_COLOR_BUFFER_BIT, GL_RGB, GL_UNPACK_ALIGNMENT, GL_UNSIGNED_BYTE,
                       glClear, glDrawPixels, glPixelStorei, glPixelZoom, glViewport, glWindowPos2i)

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "miniGame"

from .controls import Controls
from .framebuffer import Framebuffer
from .game import HEIGHT, WIDTH, Game
from .render import draw_game

STEP = 1 / 60
MAX_DELTA = 0.1


def show(window, fb):
    width, height = glfw.get_framebuffer_size(window)
    if width <= 0 or height <= 0:
        return
    glViewport(0, 0, width, height)
    glClear(GL_COLOR_BUFFER_BIT)
    # O framebuffer começa no topo; a janela pode ter mais pixels que pontos (Retina).
    glWindowPos2i(0, height)
    glPixelZoom(width / fb.width, -height / fb.height)
    glDrawPixels(fb.width, fb.height, GL_RGB, GL_UNSIGNED_BYTE, fb.pixels)


def run(update=None, render=None):
    if not glfw.init():
        raise RuntimeError("Não deu pra iniciar o GLFW")
    try:
        glfw.window_hint(glfw.RESIZABLE, glfw.FALSE)
        window = glfw.create_window(WIDTH, HEIGHT, "Thousand Sunny: Defesa do Convés", None, None)
        if not window:
            raise RuntimeError("Não deu pra criar a janela")

        glfw.make_context_current(window)
        glfw.swap_interval(1)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        fb = Framebuffer(WIDTH, HEIGHT)
        controls = Controls(window)
        previous = glfw.get_time()
        accumulator = 0.0

        while not glfw.window_should_close(window):
            glfw.poll_events()
            if glfw.window_should_close(window):
                break
            now = glfw.get_time()
            accumulator += min(now - previous, MAX_DELTA)
            previous = now

            while accumulator >= STEP:
                inputs = controls.next_step()
                if update is not None:
                    update(STEP, inputs)
                accumulator -= STEP

            fb.clear()
            if render is not None:
                render(fb)
            show(window, fb)
            glfw.swap_buffers(window)
    finally:
        glfw.terminate()


if __name__ == "__main__":
    game = Game()
    run(game.update, lambda fb: draw_game(fb, game))
