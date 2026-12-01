import math

import numpy as np

from .font import draw_text, text_width
from .game import (HEIGHT, MARINE_HULL, MAX_HP, PLAYER_COOLDOWN, SEA_BOTTOM, SEA_TOP, SUNNY, SUNNY_HULL,
                   WIDTH, ship_matrix)
from .raster import bresenham_line, draw_circle, draw_line, fill_circle, fill_polygon
from .transform import apply, translation

NAVY = (10, 24, 44)
INK = (15, 35, 58)
PANEL = (16, 40, 65)
LINE = (45, 87, 112)
FOAM = (121, 218, 216)
PALE = (236, 244, 230)
MUTED = (151, 191, 196)
GOLD = (255, 200, 86)
RED = (243, 110, 91)
CREAM = (255, 228, 155)


def sea_background():
    top, bottom = np.array((25, 96, 121)), np.array((13, 57, 93))
    gradient = np.linspace(top, bottom, SEA_BOTTOM - SEA_TOP).astype(np.uint8)
    return gradient[:, None, :]


SEA = sea_background()
RIPPLES = np.array([(x, y, row * 0.9 + col * 1.6, (row + col) % 3 == 0)
                    for row, y in enumerate(range(100, SEA_BOTTOM - 8, 23))
                    for col, x in enumerate(range(6 + (row % 2) * 26, WIDTH - 28, 58))])
RIPPLE_STROKES = [(np.array(list(bresenham_line(*coords))), color, subset)
                  for coords, color, subset in (((0, 0, 9, -2), (42, 125, 145), slice(None)),
                                                ((9, -2, 22, -2), (61, 149, 160), slice(None)),
                                                ((14, 3, 28, 3), (31, 107, 133), RIPPLES[:, 3].astype(bool)))]


def rect(fb, x0, y0, x1, y1, color):
    fb.pixels[y0:y1 + 1, x0:x1 + 1] = color


def poly(fb, matrix, points, fill, edge=INK):
    fill_polygon(fb, apply(matrix, points), fill, edge)


def line(fb, matrix, a, b, color):
    start, end = apply(matrix, [a, b])
    draw_line(fb, *start, *end, color)


def centered(fb, x, y, value, color, size=1):
    draw_text(fb, x - text_width(value, size) // 2, y, value, color, size)


def sea(fb, elapsed):
    fb.pixels[SEA_TOP:SEA_BOTTOM] = SEA
    # Rasteriza o traço de cada onda uma vez e desloca os seus pixels a cada quadro.
    swing = np.sin(elapsed * 1.8 + RIPPLES[:, 2:3])
    anchors = (RIPPLES[:, :2] + np.rint(swing * (9, 3))).astype(int)
    for stroke, color, subset in RIPPLE_STROKES:
        pixels = anchors[subset, None, :] + stroke
        xs, ys = pixels[:, :, 0], pixels[:, :, 1]
        visible = (0 <= xs) & (xs < fb.width)
        fb.pixels[ys[visible], xs[visible]] = color
    for radius in (104, 146):
        for i in range(28):
            a = i * math.tau / 28
            b = a + 0.10
            draw_line(fb, SUNNY[0] + radius * math.cos(a), SUNNY[1] + radius * math.sin(a),
                      SUNNY[0] + radius * math.cos(b), SUNNY[1] + radius * math.sin(b), (57, 131, 148))
    for x in (17, WIDTH - 18):
        for y in range(SEA_TOP + 20, SEA_BOTTOM - 12, 25):
            draw_line(fb, x, y, x, y + 5, (74, 145, 161))


def marine(fb, matrix, sinking=False):
    poly(fb, matrix, [(-47, -20), (15, -22), (40, -10), (44, 0), (38, 11),
                      (12, 22), (-47, 20), (-35, 9), (-35, -9)], (46, 132, 159), (46, 132, 159))
    poly(fb, matrix, MARINE_HULL, (61, 137, 176) if not sinking else (49, 100, 130))
    poly(fb, matrix, [(-29, -10), (-22, -15), (15, -14), (35, 0), (15, 14),
                      (-22, 15), (-29, 10)], (224, 217, 172) if not sinking else MUTED)
    poly(fb, matrix, [(-17, -17), (5, -13), (11, 0), (5, 13), (-17, 17), (-22, 0)], PALE)
    line(fb, matrix, (-13, -8), (-10, -3), (38, 105, 174))
    line(fb, matrix, (-10, -3), (-14, 0), (38, 105, 174))
    line(fb, matrix, (-14, 0), (-10, 3), (38, 105, 174))
    line(fb, matrix, (-10, 3), (-13, 8), (38, 105, 174))
    line(fb, matrix, (18, 0), (35, 0), NAVY)
    line(fb, matrix, (-33, 1), (-43, 1), INK)
    poly(fb, matrix, [(-43, 1), (-43, 11), (-34, 8)], (48, 104, 201))


def sunny(fb, game):
    base = translation(*SUNNY)
    poly(fb, base, [(-87, -15), (-65, -30), (33, -38), (77, -23), (91, 0), (75, 24),
                    (32, 36), (-65, 32), (-88, 13), (-79, -1)], (48, 150, 164), (48, 150, 164))
    hull_color = (255, 157, 119) if game.hit_flash else (162, 67, 57)
    poly(fb, base, SUNNY_HULL, hull_color)
    poly(fb, base, [(-65, -12), (-54, -25), (35, -27), (62, -16), (70, 0), (54, 16),
                    (30, 24), (-52, 21), (-65, 10)], (210, 151, 86))
    for y in (-15, -7, 2, 11, 18):
        line(fb, base, (-54, y), (34, y), (167, 106, 65))
    # Vela, mastro e a figura de leão da proa.
    line(fb, base, (-34, -13), (-34, -49), INK)
    poly(fb, base, [(-54, -44), (-13, -44), (-8, -32), (-15, -28), (-51, -30), (-57, -37)], PALE)
    x, y = SUNNY[0] - 32, SUNNY[1] - 38
    fill_circle(fb, x, y, 4, INK)
    draw_line(fb, x - 6, y - 3, x + 6, y + 3, INK)
    draw_line(fb, x - 6, y + 3, x + 6, y - 3, INK)
    for dx in (-1, 1):
        fb.put_pixel(x + dx, y - 1, PALE)

    x, y = SUNNY[0] + 69, SUNNY[1]
    fill_circle(fb, x, y, 16, INK)
    fill_circle(fb, x, y, 15, (184, 81, 54))
    for i in range(8):
        a = math.tau * i / 8
        fill_circle(fb, x + 12 * math.cos(a), y + 12 * math.sin(a), 4, (199, 96, 59))
    fill_circle(fb, x + 1, y, 10, GOLD)
    fill_circle(fb, x - 2, y - 2, 1, INK)
    fill_circle(fb, x + 4, y - 2, 1, INK)
    draw_line(fb, x - 2, y + 4, x + 4, y + 4, INK)

    fill_circle(fb, *SUNNY, 16, INK)
    fill_circle(fb, *SUNNY, 12, (114, 139, 154))
    turret = ship_matrix(*SUNNY, game.angle)
    poly(fb, turret, [(-9, -7), (27, -6), (35, -8), (39, -8), (39, 8), (35, 8),
                      (27, 6), (-9, 7)], (62, 84, 113))
    line(fb, turret, (1, -3), (33, -3), (173, 200, 200))
    line(fb, turret, (32, -6), (32, 6), GOLD)
    fill_circle(fb, *SUNNY, 4, GOLD)


def effect(fb, item):
    progress = item.age / item.duration
    if item.kind == "sink":
        size = item.size * max(0.08, 1 - progress)
        marine(fb, ship_matrix(item.x, item.y, item.angle + progress * 1.1, size), sinking=True)
    color = RED if item.kind in ("hit", "enemy_shot") else GOLD if item.kind in ("sink", "shot") else FOAM
    size = (1 + progress) * (10 if item.kind == "sink" else 5)
    matrix = ship_matrix(item.x, item.y, item.angle + progress * 0.6, size)
    for i in range(6):
        a = math.tau * i / 6
        x, y = math.cos(a), math.sin(a)
        line(fb, matrix, (x, y), (x * 1.35, y * 1.35), color)
    if item.kind in ("sink", "splash"):
        draw_circle(fb, item.x, item.y, size * 1.6, FOAM)


def hud(fb, game):
    rect(fb, 0, 0, WIDTH - 1, SEA_TOP - 1, NAVY)
    rect(fb, 0, 0, WIDTH - 1, 3, GOLD)
    draw_text(fb, 23, 17, "GRAND LINE / ONE PIECE", MUTED)
    draw_text(fb, 22, 31, "THOUSAND SUNNY", GOLD, 3)
    draw_text(fb, 23, 63, "DEFESA DO CONVES", PALE)

    rect(fb, 300, 17, 524, 70, PANEL)
    draw_text(fb, 313, 26, "CASCO", MUTED)
    draw_text(fb, 469, 26, f"{game.hp}/{MAX_HP}", PALE)
    for i in range(MAX_HP):
        x = 313 + i * 24
        rect(fb, x, 43, x + 19, 55, (37, 66, 88))
        if i < game.hp:
            rect(fb, x, 43, x + 19, 55, RED if game.hp <= 2 else GOLD)
            draw_line(fb, x, 43, x + 19, 43, CREAM if game.hp > 2 else (255, 162, 135))
    rect(fb, 540, 17, 655, 70, PANEL)
    rect(fb, 666, 17, WIDTH - 23, 70, PANEL)
    draw_text(fb, 552, 26, "ONDA", MUTED)
    draw_text(fb, 678, 26, "PONTOS", MUTED)
    draw_text(fb, 552, 42, f"{game.wave:02}", PALE, 3)
    draw_text(fb, 678, 44, f"{game.score:05}", PALE, 2)
    draw_line(fb, 0, SEA_TOP - 1, WIDTH - 1, SEA_TOP - 1, LINE)

    rect(fb, 0, SEA_BOTTOM, WIDTH - 1, HEIGHT - 1, NAVY)
    draw_line(fb, 0, SEA_BOTTOM, WIDTH - 1, SEA_BOTTOM, LINE)
    draw_text(fb, 22, SEA_BOTTOM + 11, "MOUSE / A D  MIRA     CLIQUE / ESPACO  DISPARO     P  PAUSA     R  REINICIA", PALE)
    draw_text(fb, WIDTH - 132, SEA_BOTTOM + 11, "CANHAO", MUTED)
    rect(fb, WIDTH - 89, SEA_BOTTOM + 11, WIDTH - 23, SEA_BOTTOM + 17, PANEL)
    charge = 1 - min(PLAYER_COOLDOWN, max(0, game.cooldown)) / PLAYER_COOLDOWN
    if charge > 0:
        rect(fb, WIDTH - 89, SEA_BOTTOM + 11, WIDTH - 89 + int(66 * charge), SEA_BOTTOM + 17, GOLD)


def message(fb, title, subtitle, color):
    x, y = WIDTH // 2, 308
    rect(fb, x - 176, y - 48, x + 176, y + 48, NAVY)
    draw_line(fb, x - 176, y - 48, x + 176, y - 48, color)
    draw_line(fb, x - 176, y + 48, x + 176, y + 48, LINE)
    centered(fb, x, y - 25, title, color, 3)
    centered(fb, x, y + 17, subtitle, PALE, 2)


def projectile(fb, ball):
    color = GOLD if ball.friendly else RED
    matrix = translation(ball.x, ball.y)
    line(fb, matrix, (-ball.vx * 0.043, -ball.vy * 0.043), (0, 0), color)
    [(x, y), (highlight_x, highlight_y)] = apply(matrix, [(0, 0), (-1, -1)])
    fill_circle(fb, x, y, ball.radius + 1, INK)
    fill_circle(fb, x, y, ball.radius - 1, color)
    fb.put_pixel(round(highlight_x), round(highlight_y), PALE)


def draw_game(fb, game):
    sea(fb, game.elapsed)
    for item in game.effects:
        if item.kind == "sink":
            effect(fb, item)
    for ship in game.marines:
        marine(fb, ship.matrix())
    sunny(fb, game)
    for ball in game.balls:
        projectile(fb, ball)
    for item in game.effects:
        if item.kind != "sink":
            effect(fb, item)

    x, y = SUNNY
    a = game.angle
    tx, ty = x + math.cos(a) * 113, y + math.sin(a) * 113
    draw_circle(fb, tx, ty, 8, GOLD)
    draw_line(fb, tx - 11, ty, tx + 11, ty, GOLD)
    draw_line(fb, tx, ty - 11, tx, ty + 11, GOLD)
    hud(fb, game)
    if not game.hp:
        message(fb, "SUNNY AFUNDOU", "R PARA RECOMECAR", RED)
    elif game.paused:
        message(fb, "PAUSA", "P PARA CONTINUAR", GOLD)
