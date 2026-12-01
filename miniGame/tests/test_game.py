import math
import random
import unittest

import glfw

from miniGame.controls import InputFrame
from miniGame.game import MAX_HP, SEA_BOTTOM, SEA_TOP, SUNNY, Ball, Game, Marine

STEP = 1 / 60


def inputs(*, keys=(), mouse=SUNNY, clicks=(), pressed=()):
    return InputFrame(frozenset(keys), mouse, tuple(clicks), frozenset(pressed))


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(random.Random(8))

    def test_aim_cooldown_and_keyboard_rotation(self):
        click = (glfw.MOUSE_BUTTON_LEFT, (SUNNY[0] + 100, SUNNY[1]))
        self.game.update(STEP, inputs(clicks=[click]))
        self.assertEqual(len(self.game.balls), 1)
        ball = self.game.balls[0]
        self.assertGreater(ball.vx, 0)
        self.assertEqual(ball.vy, 0)
        self.game.update(STEP, inputs(keys=[glfw.KEY_D, glfw.KEY_SPACE]))
        self.assertGreater(self.game.angle, 0)
        self.assertEqual(len(self.game.balls), 1)
        for _ in range(14):
            self.game.update(STEP, inputs(keys=[glfw.KEY_SPACE]))
        self.assertEqual(len(self.game.balls), 2)

    def test_mouse_aim_and_click_ignore_both_hud_bars(self):
        initial_angle = self.game.angle
        for y in (SEA_TOP - 1, SEA_BOTTOM, SEA_BOTTOM + 12):
            with self.subTest(y=y):
                pos = (SUNNY[0] + 100, y)
                self.game.update(STEP, inputs(mouse=pos))
                self.assertEqual(self.game.angle, initial_angle)
                self.game.update(STEP, inputs(mouse=pos, clicks=[(glfw.MOUSE_BUTTON_LEFT, pos)]))
                self.assertEqual(self.game.angle, initial_angle)
                self.assertFalse(self.game.balls)

        pos = (SUNNY[0] + 100, SEA_BOTTOM - 1)
        self.game.update(STEP, inputs(mouse=pos, clicks=[(glfw.MOUSE_BUTTON_LEFT, pos)]))
        self.assertNotEqual(self.game.angle, initial_angle)
        self.assertEqual(len(self.game.balls), 1)

    def test_ball_sinks_marine_and_finishes_wave(self):
        self.game.remaining = 0
        self.game.marines = [Marine(200, 220, 0, 5, math.pi / 4, age=1)]
        self.game.balls = [Ball(200, 220, 0, 0, True)]
        self.game.update(STEP, inputs())
        self.assertEqual(self.game.score, 100)
        self.assertEqual(self.game.wave, 2)
        self.assertEqual(self.game.remaining, 4)
        self.assertFalse(self.game.balls or self.game.marines)
        self.assertTrue(any(item.kind == "sink" for item in self.game.effects))

    def test_interception_does_not_damage_sunny(self):
        self.game.balls = [Ball(*SUNNY, 0, 0, False), Ball(*SUNNY, 0, 0, True)]
        self.game.update(STEP, inputs())
        self.assertEqual(self.game.hp, MAX_HP)
        self.assertEqual(self.game.score, 10)
        self.assertFalse(self.game.balls)

    def test_enemy_moves_grows_and_shoots_at_sunny(self):
        marine = Marine(200, SUNNY[1], 60, 0, 0)
        self.game.marines = [marine]
        self.game.update(STEP, inputs())
        self.assertEqual(marine.x, 201)
        self.assertGreater(marine.size, 0.48)
        ball, = self.game.balls
        self.assertFalse(ball.friendly)
        self.assertGreater(ball.vx, 0)

    def test_enemy_fire_ram_game_over_and_restart(self):
        self.game.hp = 3
        self.game.balls = [Ball(*SUNNY, 0, 0, False)]
        self.game.marines = [Marine(SUNNY[0] - 80, SUNNY[1], 0, 5, 0, age=1)]
        self.game.update(STEP, inputs())
        self.assertEqual(self.game.hp, 0)
        self.assertFalse(self.game.marines)
        elapsed = self.game.elapsed
        self.game.update(STEP, inputs(keys=[glfw.KEY_SPACE]))
        self.assertEqual(self.game.elapsed, elapsed)
        self.assertFalse(self.game.balls)
        self.game.update(STEP, inputs(pressed=[glfw.KEY_R]))
        self.assertEqual((self.game.hp, self.game.score, self.game.wave), (MAX_HP, 0, 1))
        self.assertFalse(self.game.effects)

    def test_pause_and_resume_on_press(self):
        self.game.update(STEP, inputs(pressed=[glfw.KEY_P]))
        self.assertTrue(self.game.paused)
        self.game.update(STEP, inputs(keys=[glfw.KEY_SPACE, glfw.KEY_P]))
        self.assertEqual(self.game.elapsed, 0)
        self.assertFalse(self.game.balls)
        self.game.update(STEP, inputs(pressed=[glfw.KEY_P]))
        self.assertFalse(self.game.paused)
        self.assertEqual(self.game.elapsed, STEP)
