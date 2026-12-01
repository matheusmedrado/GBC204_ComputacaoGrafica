import math


def bresenham_line(x0, y0, x1, y1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x1 >= x0 else -1
    sy = 1 if y1 >= y0 else -1

    if dx >= dy:
        main_step, side_step, long, short = (sx, 0), (0, sy), dx, dy
    else:
        main_step, side_step, long, short = (0, sy), (sx, 0), dy, dx

    x, y = x0, y0
    p = 2 * short - long
    yield x, y
    for _ in range(long):
        x += main_step[0]
        y += main_step[1]
        if p >= 0:
            x += side_step[0]
            y += side_step[1]
            p -= 2 * long
        p += 2 * short
        yield x, y


def draw_line(fb, x0, y0, x1, y1, color):
    for x, y in bresenham_line(round(x0), round(y0), round(x1), round(y1)):
        fb.put_pixel(x, y, color)


def circle_octant(r):
    x, y, d = 0, r, 1 - r
    while x <= y:
        yield x, y
        if d < 0:
            d += 2 * x + 3
        else:
            d += 2 * (x - y) + 5
            y -= 1
        x += 1


def draw_circle(fb, cx, cy, r, color):
    cx, cy, r = round(cx), round(cy), round(r)
    for x, y in circle_octant(r):
        for dx, dy in ((x, y), (x, -y), (-x, y), (-x, -y),
                       (y, x), (y, -x), (-y, x), (-y, -x)):
            fb.put_pixel(cx + dx, cy + dy, color)


def fill_circle(fb, cx, cy, r, color):
    cx, cy, r = round(cx), round(cy), round(r)
    for x, y in circle_octant(r):
        fb.put_span(cx - x, cx + x, cy + y, color)
        fb.put_span(cx - x, cx + x, cy - y, color)
        fb.put_span(cx - y, cx + y, cy + x, color)
        fb.put_span(cx - y, cx + y, cy - x, color)


def draw_polygon(fb, points, color):
    for i, point in enumerate(points):
        draw_line(fb, *point, *points[(i + 1) % len(points)], color)


def fill_polygon(fb, points, color, edge=None):
    points = [(round(x), round(y)) for x, y in points]
    if not points:
        return
    ys = [y for _, y in points]
    edges = list(zip(points, points[1:] + points[:1]))
    for y in range(max(min(ys), 0), min(max(ys), fb.height - 1) + 1):
        crossings = []
        for (x0, y0), (x1, y1) in edges:
            # Conta a ponta de cima e não a de baixo, pra um vértice não valer por dois.
            if min(y0, y1) <= y < max(y0, y1):
                crossings.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        crossings.sort()
        for a, b in zip(crossings[::2], crossings[1::2]):
            left, right = math.ceil(a), math.floor(b)
            if left <= right:
                fb.put_span(left, right, y, color)
    draw_polygon(fb, points, color if edge is None else edge)
