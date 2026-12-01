from dataclasses import dataclass

import glfw


@dataclass(frozen=True)
class InputFrame:
    keys: frozenset
    mouse: tuple
    clicks: tuple
    pressed: frozenset = frozenset()


class Controls:
    def __init__(self, window):
        self.keys = set()
        self.pressed = set()
        self.mouse = glfw.get_cursor_pos(window)
        self.clicks = []
        glfw.set_key_callback(window, self.on_key)
        glfw.set_cursor_pos_callback(window, self.on_cursor_move)
        glfw.set_mouse_button_callback(window, self.on_mouse_button)

    def on_key(self, window, key, scancode, action, mods):
        if action == glfw.PRESS:
            self.keys.add(key)
            self.pressed.add(key)
            if key == glfw.KEY_ESCAPE:
                glfw.set_window_should_close(window, True)
        elif action == glfw.RELEASE:
            self.keys.discard(key)

    def on_cursor_move(self, window, x, y):
        self.mouse = x, y

    def on_mouse_button(self, window, button, action, mods):
        if action == glfw.PRESS:
            self.mouse = glfw.get_cursor_pos(window)
            self.clicks.append((button, self.mouse))

    def next_step(self):
        # Cliques e apertos ficam na fila até o próximo update.
        state = InputFrame(frozenset(self.keys), self.mouse, tuple(self.clicks), frozenset(self.pressed))
        self.clicks.clear()
        self.pressed.clear()
        return state
