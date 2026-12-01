"""Eventos de mouse e teclado do GLFW para a câmera em órbita e controles da cena."""

import glfw


class Controls:
    def __init__(self, window, camera, scene_state):
        self.window = window
        self.camera = camera
        self.scene = scene_state
        self.keys = set()
        self._dragging_left = False
        self._dragging_right = False
        self._last_pos = glfw.get_cursor_pos(window)

        glfw.set_key_callback(window, self.on_key)
        glfw.set_cursor_pos_callback(window, self.on_cursor_move)
        glfw.set_mouse_button_callback(window, self.on_mouse_button)
        glfw.set_scroll_callback(window, self.on_scroll)

    def on_key(self, window, key, scancode, action, mods):
        if action == glfw.PRESS:
            self.keys.add(key)
            self._handle_press(window, key)
        elif action == glfw.RELEASE:
            self.keys.discard(key)

    def _handle_press(self, window, key):
        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)
        elif key == glfw.KEY_SPACE:
            self.scene.animate = not self.scene.animate
        elif key == glfw.KEY_TAB:
            self.scene.wireframe = not self.scene.wireframe
        elif key == glfw.KEY_L:
            self.scene.orbit_light = not self.scene.orbit_light
        elif key == glfw.KEY_R:
            self.camera.reset()
            self.scene.reset()
        elif key == glfw.KEY_1:
            self.camera.apply_preset("hero")
        elif key == glfw.KEY_2:
            self.camera.apply_preset("proa")
        elif key == glfw.KEY_3:
            self.camera.apply_preset("popa")
        elif key == glfw.KEY_4:
            self.camera.apply_preset("topo")
        elif key in (glfw.KEY_LEFT_BRACKET, glfw.KEY_F):
            self.camera.adjust_fov(-5.0)
        elif key in (glfw.KEY_RIGHT_BRACKET, glfw.KEY_G):
            self.camera.adjust_fov(5.0)

    def on_mouse_button(self, window, button, action, mods):
        pressed = action == glfw.PRESS
        if pressed:
            self._last_pos = glfw.get_cursor_pos(window)
        if button == glfw.MOUSE_BUTTON_LEFT:
            if pressed and (mods & glfw.MOD_SHIFT):
                self._dragging_right = True
                self._dragging_left = False
            else:
                self._dragging_left = pressed
                if not pressed:
                    self._dragging_right = False
        elif button == glfw.MOUSE_BUTTON_RIGHT or button == glfw.MOUSE_BUTTON_MIDDLE:
            self._dragging_right = pressed

    def on_cursor_move(self, window, x, y):
        dx = x - self._last_pos[0]
        dy = y - self._last_pos[1]
        self._last_pos = (x, y)

        if self._dragging_left:
            self.camera.orbit(-dx * 0.0075, dy * 0.0065)
        elif self._dragging_right:
            self.camera.pan(dx, dy)

    def on_scroll(self, window, xoffset, yoffset):
        if yoffset != 0:
            self.camera.zoom(yoffset)

    def apply_continuous(self, dt):
        """Controles contínuos por teclado para navegar sem depender só do mouse."""
        orbit_speed = 1.6 * dt
        zoom_speed = 6.0 * dt
        light_speed = 1.2 * dt

        if glfw.KEY_LEFT in self.keys or glfw.KEY_A in self.keys:
            self.camera.orbit(-orbit_speed, 0.0)
        if glfw.KEY_RIGHT in self.keys or glfw.KEY_D in self.keys:
            self.camera.orbit(orbit_speed, 0.0)
        if glfw.KEY_UP in self.keys or glfw.KEY_W in self.keys:
            self.camera.orbit(0.0, orbit_speed * 0.8)
        if glfw.KEY_DOWN in self.keys or glfw.KEY_S in self.keys:
            self.camera.orbit(0.0, -orbit_speed * 0.8)
        if glfw.KEY_E in self.keys or glfw.KEY_EQUAL in self.keys or glfw.KEY_KP_ADD in self.keys:
            self.camera.zoom(zoom_speed)
        if glfw.KEY_Q in self.keys or glfw.KEY_MINUS in self.keys or glfw.KEY_KP_SUBTRACT in self.keys:
            self.camera.zoom(-zoom_speed)
        if glfw.KEY_J in self.keys:
            self.scene.light_angle -= light_speed
        if glfw.KEY_K in self.keys:
            self.scene.light_angle += light_speed
