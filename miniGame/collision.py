def circle_circle(center_a, radius_a, center_b, radius_b):
    dx, dy = center_a[0] - center_b[0], center_a[1] - center_b[1]
    return dx * dx + dy * dy <= (radius_a + radius_b) ** 2


def polygon_aabb(points):
    # Os vértices já vêm transformados, no mesmo sistema de coordenadas das colisões.
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def aabb_aabb(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return ax0 <= bx1 and bx0 <= ax1 and ay0 <= by1 and by0 <= ay1


def circle_aabb(center, radius, box):
    x0, y0, x1, y1 = box
    x, y = center
    dx = x - min(max(x, x0), x1)
    dy = y - min(max(y, y0), y1)
    return dx * dx + dy * dy <= radius * radius


def project(points, nx, ny):
    values = [x * nx + y * ny for x, y in points]
    return min(values), max(values)


def convex_sat(a, b):
    # SAT para polígonos convexos: basta um eixo que separe as duas projeções.
    if len(a) < 3 or len(b) < 3:
        return False
    for points in (a, b):
        for i, (x0, y0) in enumerate(points):
            x1, y1 = points[(i + 1) % len(points)]
            nx, ny = y0 - y1, x1 - x0
            if nx == 0 and ny == 0:
                continue
            a0, a1 = project(a, nx, ny)
            b0, b1 = project(b, nx, ny)
            if a1 < b0 or b1 < a0:
                return False
    return True


def circle_convex(center, radius, points):
    if len(points) < 3 or not circle_aabb(center, radius, polygon_aabb(points)):
        return False
    cx, cy = center
    # Além das normais das arestas, testa o eixo do vértice que fica mais perto do círculo.
    vx, vy = min(points, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    axes = [(vx - cx, vy - cy)]
    for i, (x0, y0) in enumerate(points):
        x1, y1 = points[(i + 1) % len(points)]
        axes.append((y0 - y1, x1 - x0))
    for nx, ny in axes:
        if nx == 0 and ny == 0:
            continue
        p0, p1 = project(points, nx, ny)
        midpoint = cx * nx + cy * ny
        reach = radius * (nx * nx + ny * ny) ** 0.5
        if midpoint + reach < p0 or p1 < midpoint - reach:
            return False
    return True
