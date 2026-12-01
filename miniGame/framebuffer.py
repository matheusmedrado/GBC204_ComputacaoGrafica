import numpy as np


class Framebuffer:
    def __init__(self, width, height, background=(0, 0, 0)):
        self.width = width
        self.height = height
        self.background = background
        self.pixels = np.empty((height, width, 3), dtype=np.uint8)
        self.clear()

    def inside(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def put_pixel(self, x, y, color):
        if self.inside(x, y):
            self.pixels[y, x] = color

    def get_pixel(self, x, y):
        if not self.inside(x, y):
            return None
        return tuple(self.pixels[y, x].tolist())

    def put_span(self, x0, x1, y, color):
        x0, x1 = max(min(x0, x1), 0), min(max(x0, x1), self.width - 1)
        if 0 <= y < self.height and x0 <= x1:
            self.pixels[y, x0:x1 + 1] = color

    def clear(self, color=None):
        self.pixels[:] = self.background if color is None else color
