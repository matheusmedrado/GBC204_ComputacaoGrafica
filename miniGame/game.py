import math
import random
from dataclasses import dataclass

import glfw

from .collision import circle_circle, circle_convex, convex_sat
from .transform import apply, compose, rotation, scale, translation

WIDTH, HEIGHT = 800, 600
SEA_TOP = 88
SEA_BOTTOM = HEIGHT - 30
SUNNY = (400, 343)
SUNNY_HULL = [(-71, -14), (-57, -29), (38, -32), (70, -19), (78, 0),
              (59, 21), (32, 30), (-56, 26), (-72, 12)]
MARINE_HULL = [(-35, -13), (-24, -20), (12, -19), (30, -12), (43, 0),
               (30, 12), (12, 19), (-24, 20), (-35, 13)]
SUNNY_WORLD = apply(translation(*SUNNY), SUNNY_HULL)
MAX_HP = 8
PLAYER_COOLDOWN = 0.22


def heading(origin, target):
    return math.atan2(target[1] - origin[1], target[0] - origin[0])


def in_sea(point):
    x, y = point
    return 0 <= x < WIDTH and SEA_TOP <= y < SEA_BOTTOM


def ship_matrix(x, y, angle, size=1):
    return compose(scale(size, size), rotation(angle), translation(x, y))


@dataclass
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    friendly: bool

    @property
    def radius(self):
        return 5 if self.friendly else 4

    def step(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt


@dataclass
class Marine:
    x: float
    y: float
    speed: float
    cooldown: float
    angle: float
    age: float = 0

    @property
    def size(self):
        return 0.48 + 0.52 * min(1, self.age / 0.85)

    def matrix(self):
        return ship_matrix(self.x, self.y, self.angle, self.size)

    def step(self, dt):
        self.age += dt
        distance = math.hypot(SUNNY[0] - self.x, SUNNY[1] - self.y)
        travel = min(distance, self.speed * dt)
        self.x += travel * math.cos(self.angle)
        self.y += travel * math.sin(self.angle)
        self.cooldown -= dt


@dataclass
class Effect:
    x: float
    y: float
    kind: str
    angle: float = 0
    size: float = 1
    age: float = 0

    @property
    def duration(self):
        return 0.72 if self.kind == "sink" else 0.36


class Game:
    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()
        self.restart()

    def restart(self):
        self.hp = MAX_HP
        self.score = 0
        self.wave = 0
        self.elapsed = 0
        self.paused = False
        self.angle = -math.pi / 2
        self.last_mouse = None
        self.cooldown = 0
        self.hit_flash = 0
        self.marines = []
        self.balls = []
        self.effects = []
        self.next_wave()

    def next_wave(self):
        self.wave += 1
        self.remaining = min(12, 2 + self.wave)
        self.spawn_timer = 0.35 if self.wave == 1 else 1.7

    def spawn_marine(self):
        side = self.rng.randrange(4)
        if side in (0, 1):
            x = self.rng.uniform(65, WIDTH - 65)
            y = SEA_TOP + 12 if side == 0 else HEIGHT - 39
        else:
            x = 12 if side == 2 else WIDTH - 12
            y = self.rng.uniform(SEA_TOP + 48, HEIGHT - 75)
        speed = min(115, 36 + self.wave * 8) * self.rng.uniform(0.9, 1.1)
        cooldown = self.rng.uniform(1.10, 2.35)
        self.marines.append(Marine(x, y, speed, cooldown, heading((x, y), SUNNY)))

    def shoot(self, matrix, muzzle, friendly):
        origin, tip = apply(matrix, [(0, 0), (muzzle, 0)])
        angle = heading(origin, tip)
        speed = 410 if friendly else min(270, 148 + 12 * self.wave)
        self.balls.append(Ball(*tip, speed * math.cos(angle), speed * math.sin(angle), friendly))
        self.effects.append(Effect(*tip, "shot" if friendly else "enemy_shot", angle))

    def aim_and_fire(self, dt, inputs):
        keys = inputs.keys
        turn = bool(keys & {glfw.KEY_D, glfw.KEY_RIGHT}) - bool(keys & {glfw.KEY_A, glfw.KEY_LEFT})
        click = next((pos for button, pos in reversed(inputs.clicks)
                      if button == glfw.MOUSE_BUTTON_LEFT and in_sea(pos)), None)
        if click is not None and click != SUNNY:
            self.angle = heading(SUNNY, click)
        elif turn:
            self.angle = (self.angle + dt * turn * 2.8) % math.tau
        elif inputs.mouse != self.last_mouse and inputs.mouse != SUNNY and in_sea(inputs.mouse):
            self.angle = heading(SUNNY, inputs.mouse)
        self.last_mouse = inputs.mouse
        self.cooldown -= dt
        if self.cooldown <= 0 and (click is not None or glfw.KEY_SPACE in (keys | inputs.pressed)):
            self.shoot(ship_matrix(*SUNNY, self.angle), 40, True)
            self.cooldown = PLAYER_COOLDOWN

    def damage(self, amount, x, y):
        self.hp = max(0, self.hp - amount)
        self.hit_flash = 0.22
        self.effects.append(Effect(x, y, "hit"))

    def resolve_collisions(self):
        enemy_hulls = [apply(marine.matrix(), MARINE_HULL) for marine in self.marines]
        sunk, spent = set(), set()
        for i, ball in enumerate(self.balls):
            center = ball.x, ball.y
            if ball.friendly:
                for j, hull in enumerate(enemy_hulls):
                    if j not in sunk and circle_convex(center, ball.radius, hull):
                        sunk.add(j)
                        spent.add(i)
                        self.score += 100
                        break
                if i not in spent:
                    for k, other in enumerate(self.balls):
                        if not other.friendly and k not in spent and circle_circle(
                                center, ball.radius, (other.x, other.y), other.radius):
                            spent.update((i, k))
                            self.effects.append(Effect(*center, "splash"))
                            self.score += 10
                            break

        for i, ball in enumerate(self.balls):
            if not ball.friendly and i not in spent and circle_convex((ball.x, ball.y), ball.radius, SUNNY_WORLD):
                spent.add(i)
                self.damage(1, ball.x, ball.y)

        for j, marine in enumerate(self.marines):
            if j not in sunk and convex_sat(enemy_hulls[j], SUNNY_WORLD):
                sunk.add(j)
                self.damage(2, marine.x, marine.y)
            if j in sunk:
                self.effects.append(Effect(marine.x, marine.y, "sink", marine.angle, marine.size))

        self.marines = [marine for j, marine in enumerate(self.marines) if j not in sunk]
        self.balls = [ball for i, ball in enumerate(self.balls) if i not in spent
                      and -12 <= ball.x <= WIDTH + 12 and SEA_TOP - 8 <= ball.y <= HEIGHT + 12]

    def update(self, dt, inputs):
        if glfw.KEY_R in inputs.pressed:
            self.restart()
            return
        if glfw.KEY_P in inputs.pressed and self.hp:
            self.paused = not self.paused
        if self.paused or not self.hp:
            return

        self.elapsed += dt
        self.hit_flash = max(0, self.hit_flash - dt)
        for effect in self.effects:
            effect.age += dt
        self.effects = [effect for effect in self.effects if effect.age < effect.duration]
        self.aim_and_fire(dt, inputs)

        if self.remaining:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self.spawn_marine()
                self.remaining -= 1
                self.spawn_timer += max(0.38, 0.98 - 0.07 * self.wave)

        for marine in self.marines:
            marine.step(dt)
            if marine.cooldown <= 0:
                self.shoot(marine.matrix(), 45, False)
                marine.cooldown += max(1.05, 2.9 - 0.17 * self.wave) * self.rng.uniform(0.8, 1.2)
        for ball in self.balls:
            ball.step(dt)

        self.resolve_collisions()
        if not self.remaining and not self.marines and self.hp:
            self.next_wave()
