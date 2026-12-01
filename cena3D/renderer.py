"""Renderizador OpenGL 3.3 Core com pipeline MVP, iluminação ambiente + difusa e depth buffer."""

import ctypes
import math
import numpy as np
from OpenGL.GL import (
    GL_ARRAY_BUFFER,
    GL_COLOR_BUFFER_BIT,
    GL_COMPILE_STATUS,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_FILL,
    GL_FLOAT,
    GL_FRAGMENT_SHADER,
    GL_FRONT_AND_BACK,
    GL_LESS,
    GL_LINE,
    GL_LINK_STATUS,
    GL_MULTISAMPLE,
    GL_PACK_ALIGNMENT,
    GL_RGB,
    GL_STATIC_DRAW,
    GL_TRIANGLES,
    GL_TRUE,
    GL_UNSIGNED_BYTE,
    GL_VERTEX_SHADER,
    glAttachShader,
    glBindBuffer,
    glBindVertexArray,
    glBufferData,
    glClear,
    glClearColor,
    glCompileShader,
    glCreateProgram,
    glCreateShader,
    glDeleteBuffers,
    glDeleteProgram,
    glDeleteShader,
    glDeleteVertexArrays,
    glDepthFunc,
    glDrawArrays,
    glEnable,
    glEnableVertexAttribArray,
    glGenBuffers,
    glGenVertexArrays,
    glGetProgramInfoLog,
    glGetProgramiv,
    glGetShaderInfoLog,
    glGetShaderiv,
    glGetUniformLocation,
    glLinkProgram,
    glPixelStorei,
    glPolygonMode,
    glReadPixels,
    glShaderSource,
    glUniform1f,
    glUniform3fv,
    glUniformMatrix3fv,
    glUniformMatrix4fv,
    glUseProgram,
    glVertexAttribPointer,
    glViewport,
)

from .math3d import identity, normal_matrix, normalize, rotation_x, rotation_y, rotation_z, translation

SKY_COLOR = (0.53, 0.77, 0.94)

VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec3 a_position;
layout (location = 1) in vec3 a_normal;
layout (location = 2) in vec3 a_color;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_projection;
uniform mat3 u_normal_matrix;
uniform float u_wave_time;
uniform float u_is_ocean;

out vec3 v_world_pos;
out vec3 v_normal;
out vec3 v_color;

void main() {
    vec3 pos = a_position;
    vec3 norm = a_normal;

    if (u_is_ocean > 0.5) {
        float w1 = sin(pos.x * 0.55 + u_wave_time * 1.45) * 0.08;
        float w2 = cos(pos.z * 0.45 - u_wave_time * 1.15) * 0.07;
        pos.y += w1 + w2;
        float dx = cos(pos.x * 0.55 + u_wave_time * 1.45) * 0.55 * 0.08;
        float dz = -sin(pos.z * 0.45 - u_wave_time * 1.15) * 0.45 * 0.07;
        norm = normalize(vec3(-dx, 1.0, -dz));
    }

    vec4 world_pos = u_model * vec4(pos, 1.0);
    v_world_pos = world_pos.xyz;
    v_normal = normalize(u_normal_matrix * norm);
    v_color = a_color;
    gl_Position = u_projection * u_view * world_pos;
}
"""

FRAGMENT_SHADER = """
#version 330 core
in vec3 v_world_pos;
in vec3 v_normal;
in vec3 v_color;

uniform vec3 u_light_dir;
uniform vec3 u_light_color;
uniform vec3 u_view_pos;
uniform vec3 u_sky_color;
uniform float u_ambient_strength;
uniform float u_specular_strength;
uniform float u_is_ocean;

out vec4 frag_color;

void main() {
    vec3 n = normalize(v_normal);
    if (!gl_FrontFacing) {
        n = -n;
    }

    vec3 l = normalize(u_light_dir);
    vec3 v = normalize(u_view_pos - v_world_pos);
    vec3 h = normalize(l + v);

    // Iluminação ambiente com preenchimento suave de céu/mar
    float hemi = 0.5 * n.y + 0.5;
    vec3 ambient = u_ambient_strength * mix(vec3(0.45, 0.55, 0.68), vec3(1.0, 0.98, 0.94), hemi);

    // Iluminação difusa (Lambert)
    float diff = max(dot(n, l), 0.0);
    vec3 diffuse = diff * u_light_color;

    // Brilho especular discreto (mais forte na água)
    float shininess = u_is_ocean > 0.5 ? 48.0 : 28.0;
    float spec_gain = u_is_ocean > 0.5 ? 0.35 : u_specular_strength;
    float spec = pow(max(dot(n, h), 0.0), shininess) * spec_gain;

    vec3 color = (ambient + diffuse) * v_color + spec * u_light_color;

    // Neblina de horizonte para suavizar as bordas do oceano
    float dist = length(v_world_pos.xz);
    float fog = smoothstep(14.0, 34.0, dist);
    color = mix(color, u_sky_color, fog);

    frag_color = vec4(clamp(color, 0.0, 1.0), 1.0);
}
"""


def _compile_shader(source, shader_type):
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        log = glGetShaderInfoLog(shader).decode("utf-8", errors="replace")
        glDeleteShader(shader)
        raise RuntimeError(f"Erro ao compilar shader: {log}")
    return shader


def _create_program(vertex_src, fragment_src):
    vs = _compile_shader(vertex_src, GL_VERTEX_SHADER)
    fs = _compile_shader(fragment_src, GL_FRAGMENT_SHADER)
    program = glCreateProgram()
    glAttachShader(program, vs)
    glAttachShader(program, fs)
    glLinkProgram(program)
    glDeleteShader(vs)
    glDeleteShader(fs)
    if not glGetProgramiv(program, GL_LINK_STATUS):
        log = glGetProgramInfoLog(program).decode("utf-8", errors="replace")
        glDeleteProgram(program)
        raise RuntimeError(f"Erro ao linkar programa GLSL: {log}")
    return program


def _build_ocean_mesh(radius=36.0, cells=44):
    """Cria uma grade triangulada low-poly para o mar sob o Going Merry."""
    step = (2.0 * radius) / cells
    rows = []
    for iz in range(cells):
        for ix in range(cells):
            x0 = -radius + ix * step
            x1 = x0 + step
            z0 = -radius + iz * step
            z1 = z0 + step
            # Pequena variação de azul entre triângulos para estética low-poly
            c_a = (0.07, 0.36, 0.58) if (ix + iz) % 2 == 0 else (0.09, 0.40, 0.62)
            c_b = (0.06, 0.33, 0.54) if (ix + iz) % 2 == 0 else (0.08, 0.38, 0.60)
            p00 = (x0, 0.0, z0)
            p10 = (x1, 0.0, z0)
            p11 = (x1, 0.0, z1)
            p01 = (x0, 0.0, z1)
            for p in (p00, p01, p11):
                rows.append((*p, 0.0, 1.0, 0.0, *c_a))
            for p in (p00, p11, p10):
                rows.append((*p, 0.0, 1.0, 0.0, *c_b))
    return np.asarray(rows, dtype=np.float32)


class GPUMesh:
    def __init__(self, vertices):
        data = np.ascontiguousarray(vertices, dtype=np.float32)
        self.vertex_count = len(data)
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)

        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)

        stride = 9 * 4  # 9 floats por vértice: pos(3) + normal(3) + color(3)
        glVertexAttribPointer(0, 3, GL_FLOAT, False, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 3, GL_FLOAT, False, stride, ctypes.c_void_p(3 * 4))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 3, GL_FLOAT, False, stride, ctypes.c_void_p(6 * 4))
        glEnableVertexAttribArray(2)

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def draw(self):
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)
        glBindVertexArray(0)

    def destroy(self):
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])


class SceneRenderer:
    def __init__(self, ship_mesh_data):
        self.program = _create_program(VERTEX_SHADER, FRAGMENT_SHADER)
        self.ship_mesh = GPUMesh(ship_mesh_data.vertices)
        self.ocean_mesh = GPUMesh(_build_ocean_mesh())

        self.u_model = glGetUniformLocation(self.program, "u_model")
        self.u_view = glGetUniformLocation(self.program, "u_view")
        self.u_projection = glGetUniformLocation(self.program, "u_projection")
        self.u_normal_matrix = glGetUniformLocation(self.program, "u_normal_matrix")
        self.u_light_dir = glGetUniformLocation(self.program, "u_light_dir")
        self.u_light_color = glGetUniformLocation(self.program, "u_light_color")
        self.u_view_pos = glGetUniformLocation(self.program, "u_view_pos")
        self.u_sky_color = glGetUniformLocation(self.program, "u_sky_color")
        self.u_ambient_strength = glGetUniformLocation(self.program, "u_ambient_strength")
        self.u_specular_strength = glGetUniformLocation(self.program, "u_specular_strength")
        self.u_wave_time = glGetUniformLocation(self.program, "u_wave_time")
        self.u_is_ocean = glGetUniformLocation(self.program, "u_is_ocean")

        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LESS)
        glEnable(GL_MULTISAMPLE)
        glClearColor(*SKY_COLOR, 1.0)

    def ship_model_matrix(self, anim_time):
        """Matriz Model do Going Merry com balanço suave nas ondas."""
        bob_y = math.sin(anim_time * 1.45) * 0.08
        roll_z = math.sin(anim_time * 1.15) * math.radians(2.8)
        pitch_x = math.cos(anim_time * 0.90) * math.radians(1.8)
        yaw_y = math.sin(anim_time * 0.35) * math.radians(3.0)
        return (
            translation(0.0, bob_y, 0.0)
            @ rotation_y(yaw_y)
            @ rotation_z(roll_z)
            @ rotation_x(pitch_x)
        )

    def render(self, fb_width, fb_height, camera, scene_state):
        if fb_width <= 0 or fb_height <= 0:
            return
        glViewport(0, 0, fb_width, fb_height)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glPolygonMode(GL_FRONT_AND_BACK, GL_LINE if scene_state.wireframe else GL_FILL)

        aspect = fb_width / float(fb_height)
        view = camera.view_matrix()
        projection = camera.projection_matrix(aspect)
        eye = camera.position()

        light_dir = normalize(
            (
                math.cos(scene_state.light_angle) * 0.85,
                0.95,
                math.sin(scene_state.light_angle) * 0.85,
            )
        )

        glUseProgram(self.program)
        glUniformMatrix4fv(self.u_view, 1, GL_TRUE, view)
        glUniformMatrix4fv(self.u_projection, 1, GL_TRUE, projection)
        glUniform3fv(self.u_light_dir, 1, light_dir)
        glUniform3fv(self.u_light_color, 1, np.array([1.0, 0.97, 0.90], dtype=np.float32))
        glUniform3fv(self.u_view_pos, 1, eye)
        glUniform3fv(self.u_sky_color, 1, np.array(SKY_COLOR, dtype=np.float32))
        glUniform1f(self.u_ambient_strength, 0.38)
        glUniform1f(self.u_specular_strength, 0.14)
        glUniform1f(self.u_wave_time, scene_state.anim_time)

        # 1. Desenha o oceano
        ocean_model = identity()
        glUniform1f(self.u_is_ocean, 1.0)
        glUniformMatrix4fv(self.u_model, 1, GL_TRUE, ocean_model)
        glUniformMatrix3fv(self.u_normal_matrix, 1, GL_TRUE, normal_matrix(ocean_model))
        self.ocean_mesh.draw()

        # 2. Desenha o Going Merry carregado do modelo do Blender
        ship_model = self.ship_model_matrix(scene_state.anim_time)
        glUniform1f(self.u_is_ocean, 0.0)
        glUniformMatrix4fv(self.u_model, 1, GL_TRUE, ship_model)
        glUniformMatrix3fv(self.u_normal_matrix, 1, GL_TRUE, normal_matrix(ship_model))
        self.ship_mesh.draw()

        glUseProgram(0)

    def destroy(self):
        self.ship_mesh.destroy()
        self.ocean_mesh.destroy()
        glDeleteProgram(self.program)


def read_framebuffer_rgb(fb_width, fb_height):
    """Lê o framebuffer atual como array RGB (H, W, 3) uint8, orientado de cima para baixo."""
    glPixelStorei(GL_PACK_ALIGNMENT, 1)
    raw = glReadPixels(0, 0, fb_width, fb_height, GL_RGB, GL_UNSIGNED_BYTE)
    img = np.frombuffer(raw, dtype=np.uint8).reshape((fb_height, fb_width, 3))
    return np.flipud(img)
