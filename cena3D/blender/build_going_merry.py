"""Gera o modelo 3D low-poly do Going Merry (One Piece) no Blender.

Execução em modo headless:
    blender --background --python cena3D/blender/build_going_merry.py

Gera:
    cena3D/assets/going_merry.blend
    cena3D/assets/going_merry.obj
    cena3D/assets/going_merry.mtl
"""

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
BLEND_PATH = ASSETS_DIR / "going_merry.blend"
OBJ_PATH = ASSETS_DIR / "going_merry.obj"

PALETTE = {
    "WoodHull": (0.48, 0.27, 0.13),
    "WoodDark": (0.24, 0.13, 0.06),
    "WoodDeck": (0.70, 0.50, 0.30),
    "HullTrim": (0.93, 0.89, 0.79),
    "SheepWool": (0.96, 0.95, 0.92),
    "SheepHorn": (0.85, 0.66, 0.30),
    "DarkEye": (0.08, 0.08, 0.10),
    "SailCloth": (0.96, 0.94, 0.87),
    "StrawHat": (0.95, 0.77, 0.20),
    "RedRibbon": (0.80, 0.13, 0.13),
    "LeafGreen": (0.17, 0.52, 0.19),
    "Tangerine": (0.97, 0.47, 0.07),
    "WindowGlass": (0.96, 0.82, 0.42),
    "IronMetal": (0.22, 0.24, 0.27),
}


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_materials():
    materials = {}
    for name, (r, g, b) in PALETTE.items():
        mat = bpy.data.materials.new(name=name)
        roughness = 0.75 if name not in ("IronMetal", "WindowGlass") else 0.35
        specular = 0.18 if name not in ("IronMetal", "WindowGlass") else 0.45
        mat.diffuse_color = (r, g, b, 1.0)
        mat.specular_intensity = specular
        mat.roughness = roughness
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Roughness"].default_value = roughness
            if "Specular" in bsdf.inputs:
                bsdf.inputs["Specular"].default_value = specular
            elif "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = specular
        materials[name] = mat
    return materials


def make_object(name, bm, material, collection):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = False
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    collection.objects.link(obj)
    return obj


def add_box(bm, center, size, rot=(0.0, 0.0, 0.0)):
    sx, sy, sz = size
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cylinder(bm, p0, p1, r0, r1=None, segments=10):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-6:
        return
    mid = (v0 + v1) * 0.5
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=mat,
    )


def add_sphere(bm, center, radius, scale=(1.0, 1.0, 1.0), subdivisions=2, rot=(0.0, 0.0, 0.0)):
    sx, sy, sz = scale
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot, "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=mat)


def hull_half_width(y):
    """Largura do casco ao longo do eixo Y (proa em -Y, popa em +Y)."""
    # t = -1 na proa (-2.15), t = +1 na popa (+2.15)
    t = max(-1.0, min(1.0, y / 2.15))
    if t < 0.0:
        # Proa mais afinada
        u = 1.0 + t  # 0 na ponta da proa, 1 no meio
        return 0.06 + 0.92 * (math.sin(u * math.pi * 0.5) ** 0.78)
    # Popa mais cheia e arredondada
    return 0.98 * (1.0 - 0.32 * (t ** 2))


def hull_top_z(y):
    """Altura da borda superior do casco (sobe suavemente na popa e na proa)."""
    t = max(-1.0, min(1.0, y / 2.15))
    sheer = 0.18 * (t ** 2)
    quarter = 0.32 * max(0.0, (y - 0.75) / 1.40)
    return 0.58 + sheer + quarter


def hull_bottom_z(y):
    """Altura da quilha."""
    t = max(-1.0, min(1.0, y / 2.15))
    return -0.34 + 0.24 * (t ** 4)


def build_hull(materials, collection):
    # Casco principal por loft de seções transversais
    stations = [-2.15, -1.85, -1.35, -0.75, 0.0, 0.75, 1.25, 1.75, 2.12]
    # Perfil da seção: (fator_x, fator_z_entre_fundo_e_topo)
    profile = [
        (0.00, 0.00),
        (0.42, 0.08),
        (0.78, 0.26),
        (0.96, 0.55),
        (1.00, 0.84),
        (0.95, 1.00),
    ]

    bm_hull = bmesh.new()
    rings = []
    for y in stations:
        hw = hull_half_width(y)
        zb = hull_bottom_z(y)
        zt = hull_top_z(y)
        ring = []
        # Lado estibordo (+X) do fundo ao topo, depois bombordo (-X) do topo ao fundo
        for fx, fz in profile:
            z = zb + (zt - zb) * fz
            ring.append(bm_hull.verts.new((hw * fx, y, z)))
        for fx, fz in reversed(profile[1:]):
            z = zb + (zt - zb) * fz
            ring.append(bm_hull.verts.new((-hw * fx, y, z)))
        rings.append(ring)

    ring_len = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(ring_len):
            jn = (j + 1) % ring_len
            bm_hull.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    # Fecha proa e popa
    bm_hull.faces.new(list(reversed(rings[0])))
    bm_hull.faces.new(rings[-1])
    make_object("Hull", bm_hull, materials["WoodHull"], collection)

    # Faixa creme na borda superior (característica do Going Merry)
    bm_trim = bmesh.new()
    for side in (-1.0, 1.0):
        for i in range(len(stations) - 1):
            y0, y1 = stations[i], stations[i + 1]
            x0 = side * (hull_half_width(y0) * 0.99 + 0.02)
            x1 = side * (hull_half_width(y1) * 0.99 + 0.02)
            z0 = hull_top_z(y0) - 0.03
            z1 = hull_top_z(y1) - 0.03
            add_cylinder(bm_trim, (x0, y0, z0), (x1, y1, z1), 0.055, 0.055, segments=6)
    # Faixa traseira na popa
    y_back = stations[-1]
    x_back = hull_half_width(y_back) * 0.98
    z_back = hull_top_z(y_back) - 0.03
    add_cylinder(bm_trim, (-x_back, y_back, z_back), (x_back, y_back, z_back), 0.055, 0.055, segments=6)
    make_object("HullTrimStripe", bm_trim, materials["HullTrim"], collection)

    # Quilha escura sob o casco
    bm_keel = bmesh.new()
    add_box(bm_keel, (0.0, 0.0, -0.37), (0.14, 3.6, 0.16))
    # Leme submerso na popa
    add_box(bm_keel, (0.0, 2.22, -0.05), (0.09, 0.34, 0.65))
    make_object("Keel", bm_keel, materials["WoodDark"], collection)


def build_deck_and_cabin(materials, collection):
    # Convés principal (plano, assentado dentro do casco)
    bm_deck = bmesh.new()
    deck_y = [-1.85, -1.35, -0.75, 0.0, 0.75, 1.05]
    deck_z = 0.48
    left_v = []
    right_v = []
    for y in deck_y:
        hw = hull_half_width(y) * 0.90
        left_v.append(bm_deck.verts.new((-hw, y, deck_z)))
        right_v.append(bm_deck.verts.new((hw, y, deck_z)))
    for i in range(len(deck_y) - 1):
        bm_deck.faces.new((left_v[i], right_v[i], right_v[i + 1], left_v[i + 1]))

    # Tombadilho elevado (popa)
    q_y = [0.95, 1.50, 2.04]
    q_z = 0.86
    ql, qr = [], []
    for y in q_y:
        hw = hull_half_width(y) * 0.90
        ql.append(bm_deck.verts.new((-hw, y, q_z)))
        qr.append(bm_deck.verts.new((hw, y, q_z)))
    for i in range(len(q_y) - 1):
        bm_deck.faces.new((ql[i], qr[i], qr[i + 1], ql[i + 1]))

    # Escada central do convés ao tombadilho
    for step in range(4):
        sy = 0.78 + step * 0.07
        sz = 0.53 + step * 0.09
        add_box(bm_deck, (0.0, sy, sz), (0.44, 0.11, 0.05))
    make_object("Deck", bm_deck, materials["WoodDeck"], collection)

    # Amurada (corrimão + balaústres)
    bm_rail = bmesh.new()
    rail_stations = [-1.75, -1.25, -0.65, 0.0, 0.65, 1.00, 1.50, 1.98]
    for side in (-1.0, 1.0):
        pts = []
        for y in rail_stations:
            hw = hull_half_width(y) * 0.92
            zt = hull_top_z(y)
            top_p = (side * hw, y, zt + 0.22)
            bot_p = (side * hw, y, zt - 0.02)
            add_cylinder(bm_rail, bot_p, top_p, 0.032, 0.032, segments=6)
            pts.append(top_p)
        for i in range(len(pts) - 1):
            add_cylinder(bm_rail, pts[i], pts[i + 1], 0.038, 0.038, segments=6)
    # Corrimão traseiro da popa
    hw_b = hull_half_width(1.98) * 0.92
    zt_b = hull_top_z(1.98) + 0.22
    add_cylinder(bm_rail, (-hw_b, 1.98, zt_b), (hw_b, 1.98, zt_b), 0.038, 0.038, segments=6)
    make_object("Railings", bm_rail, materials["HullTrim"], collection)

    # Cabine da popa (paredes creme + teto de madeira + porta + janelas)
    bm_cabin_wall = bmesh.new()
    add_box(bm_cabin_wall, (0.0, 1.52, 1.15), (1.18, 0.88, 0.58))
    make_object("SternCabinWalls", bm_cabin_wall, materials["HullTrim"], collection)

    bm_cabin_roof = bmesh.new()
    add_box(bm_cabin_roof, (0.0, 1.52, 1.48), (1.28, 0.98, 0.09))
    # Vigas de madeira nos cantos da cabine
    for sx in (-0.58, 0.58):
        for sy in (1.09, 1.95):
            add_box(bm_cabin_roof, (sx, sy, 1.15), (0.08, 0.08, 0.62))
    # Porta da cabine voltada para o convés
    add_box(bm_cabin_roof, (0.0, 1.07, 1.09), (0.34, 0.05, 0.44))
    # Leme (timão) no tombadilho à frente da cabine
    add_cylinder(bm_cabin_roof, (0.0, 0.98, 0.86), (0.0, 0.98, 1.16), 0.045, 0.045, segments=8)
    # Aro do timão
    wheel_c = Vector((0.0, 0.92, 1.14))
    spokes = 8
    for i in range(spokes):
        a0 = (2.0 * math.pi * i) / spokes
        a1 = (2.0 * math.pi * (i + 1)) / spokes
        r = 0.16
        p0 = wheel_c + Vector((math.cos(a0) * r, 0.0, math.sin(a0) * r))
        p1 = wheel_c + Vector((math.cos(a1) * r, 0.0, math.sin(a1) * r))
        add_cylinder(bm_cabin_roof, p0, p1, 0.018, 0.018, segments=6)
        p_out = wheel_c + Vector((math.cos(a0) * (r + 0.05), 0.0, math.sin(a0) * (r + 0.05)))
        add_cylinder(bm_cabin_roof, wheel_c, p_out, 0.014, 0.014, segments=6)
    make_object("SternCabinTimber", bm_cabin_roof, materials["WoodDark"], collection)

    # Janelas iluminadas da cabine (laterais e popa)
    bm_win = bmesh.new()
    for sx in (-0.60, 0.60):
        for sy in (1.32, 1.72):
            add_box(bm_win, (sx, sy, 1.19), (0.04, 0.22, 0.22))
    for sx in (-0.30, 0.0, 0.30):
        add_box(bm_win, (sx, 1.97, 1.19), (0.18, 0.04, 0.22))
    make_object("CabinWindows", bm_win, materials["WindowGlass"], collection)


def build_tangerine_trees(materials, collection):
    """As 3 laranjeiras da Nami sobre o teto da cabine da popa."""
    bm_pots = bmesh.new()
    bm_leaves = bmesh.new()
    bm_fruits = bmesh.new()

    positions = [(-0.38, 1.56, 1.52), (0.0, 1.64, 1.52), (0.38, 1.56, 1.52)]
    for idx, (tx, ty, tz) in enumerate(positions):
        # Vaso de madeira
        add_box(bm_pots, (tx, ty, tz + 0.08), (0.24, 0.24, 0.16))
        # Tronco
        trunk_h = 0.26 + (0.05 if idx == 1 else 0.0)
        add_cylinder(bm_pots, (tx, ty, tz + 0.15), (tx, ty, tz + 0.15 + trunk_h), 0.036, 0.025, segments=6)
        # Copa low-poly
        crown_z = tz + 0.15 + trunk_h + 0.14
        r = 0.20 if idx == 1 else 0.17
        add_sphere(bm_leaves, (tx, ty, crown_z), r, scale=(1.05, 1.05, 0.92), subdivisions=1)
        # Laranjinhas ao redor da copa
        for k in range(5):
            ang = k * (2.0 * math.pi / 5.0) + idx * 0.7
            fx = tx + math.cos(ang) * (r * 0.85)
            fy = ty + math.sin(ang) * (r * 0.85)
            fz = crown_z + (0.04 if k % 2 == 0 else -0.04)
            add_sphere(bm_fruits, (fx, fy, fz), 0.042, subdivisions=1)

    make_object("TangerineTrunks", bm_pots, materials["WoodDark"], collection)
    make_object("TangerineCanopy", bm_leaves, materials["LeafGreen"], collection)
    make_object("TangerineFruits", bm_fruits, materials["Tangerine"], collection)


def build_sheep_figurehead(materials, collection):
    """Cabeça de carneiro icônica na proa do Going Merry."""
    # Roda de proa e colarinho de madeira sustentando a figura de proa (sem atravessar o rosto)
    bm_spar = bmesh.new()
    add_cylinder(bm_spar, (0.0, -1.92, 0.35), (0.0, -2.26, 0.78), 0.22, 0.19, segments=10)
    add_cylinder(bm_spar, (0.0, -1.85, 0.62), (0.0, -2.18, 0.78), 0.14, 0.16, segments=8)
    make_object("BowStem", bm_spar, materials["WoodDark"], collection)

    # Cabeça de carneiro (lã branca)
    bm_wool = bmesh.new()
    # Crânio
    add_sphere(bm_wool, (0.0, -2.42, 0.98), 0.30, scale=(0.95, 1.05, 1.00), subdivisions=2)
    # Focinho voltado para frente (-Y) e levemente inclinado para baixo
    add_sphere(bm_wool, (0.0, -2.68, 0.89), 0.20, scale=(0.82, 1.15, 0.84), subdivisions=2, rot=(0.22, 0.0, 0.0))
    # Topete fofo de lã
    add_sphere(bm_wool, (0.0, -2.44, 1.24), 0.16, scale=(1.10, 1.15, 0.75), subdivisions=1)
    add_sphere(bm_wool, (-0.12, -2.38, 1.19), 0.12, subdivisions=1)
    add_sphere(bm_wool, (0.12, -2.38, 1.19), 0.12, subdivisions=1)
    # Orelhas laterais
    for side in (-1.0, 1.0):
        add_sphere(
            bm_wool,
            (side * 0.29, -2.36, 0.96),
            0.10,
            scale=(1.35, 0.65, 0.55),
            subdivisions=1,
            rot=(0.0, side * 0.45, side * -0.25),
        )
    make_object("SheepHead", bm_wool, materials["SheepWool"], collection)

    # Chifres espiralados dourados
    bm_horns = bmesh.new()
    for side in (-1.0, 1.0):
        horn_pts = []
        steps = 12
        for i in range(steps + 1):
            t = i / steps
            angle = -0.3 + t * 4.35
            # Espiral saindo da lateral da cabeça, curvando para trás, baixo e frente
            x = side * (0.22 + 0.18 * math.sin(t * math.pi * 0.85) + 0.08 * t)
            y = -2.38 + 0.22 * math.sin(angle)
            z = 1.05 + 0.19 * math.cos(angle) - 0.06 * t
            r = 0.075 * (1.0 - 0.62 * t)
            horn_pts.append((Vector((x, y, z)), r))
        for i in range(len(horn_pts) - 1):
            (p0, r0), (p1, r1) = horn_pts[i], horn_pts[i + 1]
            add_cylinder(bm_horns, p0, p1, r0, r1, segments=7)
    make_object("SheepHorns", bm_horns, materials["SheepHorn"], collection)

    # Olhos e focinho do carneiro
    bm_eyes = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_eyes, (side * 0.16, -2.67, 1.01), 0.042, subdivisions=1)
    # Nariz / sorriso simples
    add_box(bm_eyes, (0.0, -2.88, 0.85), (0.09, 0.03, 0.035))
    make_object("SheepEyes", bm_eyes, materials["DarkEye"], collection)


def add_billowing_sail(bm, y_mast, z_bot, z_top, half_w_bot, half_w_top, bulge=-0.42, thickness=0.035):
    """Cria uma vela enfunada (sólida com espessura) ao longo do mastro."""
    nx, nz = 8, 6
    front = []
    back = []
    for iz in range(nz + 1):
        vz = iz / nz
        z = z_bot + (z_top - z_bot) * vz
        hw = half_w_bot + (half_w_top - half_w_bot) * vz
        row_f, row_b = [], []
        for ix in range(nx + 1):
            vx = ix / nx
            x = -hw + 2.0 * hw * vx
            # Barriga suave da vela no vento (mais forte no centro)
            belly = math.sin(vx * math.pi) * math.sin(vz * math.pi)
            y = y_mast - 0.08 + bulge * belly
            row_f.append(bm.verts.new((x, y, z)))
            row_b.append(bm.verts.new((x, y + thickness, z)))
        front.append(row_f)
        back.append(row_b)

    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((front[iz][ix], front[iz][ix + 1], front[iz + 1][ix + 1], front[iz + 1][ix]))
            bm.faces.new((back[iz][ix], back[iz + 1][ix], back[iz + 1][ix + 1], back[iz][ix + 1]))

    # Fecha bordas da vela
    for ix in range(nx):
        bm.faces.new((front[0][ix], back[0][ix], back[0][ix + 1], front[0][ix + 1]))
        bm.faces.new((front[nz][ix], front[nz][ix + 1], back[nz][ix + 1], back[nz][ix]))
    for iz in range(nz):
        bm.faces.new((front[iz][0], front[iz + 1][0], back[iz + 1][0], back[iz][0]))
        bm.faces.new((front[iz][nx], back[iz][nx], back[iz + 1][nx], front[iz + 1][nx]))


def add_triangular_jib_sail(bm, p_top, p_front, p_back, bulge_x=0.14, thickness=0.025):
    """Cria uma vela triangular de proa (jib) que não bloqueia a vela principal."""
    pt = Vector(p_top)
    pf = Vector(p_front)
    pb = Vector(p_back)
    mid = (pt + pf + pb) / 3.0 + Vector((bulge_x, -0.05, 0.0))

    n = (pf - pt).cross(pb - pt).normalized() * (thickness * 0.5)
    f_pts = [bm.verts.new(p + n) for p in (pt, pf, pb, mid)]
    b_pts = [bm.verts.new(p - n) for p in (pt, pf, pb, mid)]

    for i, j in ((0, 1), (1, 2), (2, 0)):
        bm.faces.new((f_pts[i], f_pts[j], f_pts[3]))
        bm.faces.new((b_pts[j], b_pts[i], b_pts[3]))
        bm.faces.new((f_pts[i], b_pts[i], b_pts[j], f_pts[j]))


def build_masts_and_sails(materials, collection):
    bm_masts = bmesh.new()
    # Mastro principal (centro)
    main_y = -0.25
    add_cylinder(bm_masts, (0.0, main_y, 0.45), (0.0, main_y, 4.45), 0.115, 0.06, segments=10)
    # Vergas (travessas horizontais) do mastro principal
    add_cylinder(bm_masts, (-1.58, main_y - 0.06, 3.22), (1.58, main_y - 0.06, 3.22), 0.048, 0.048, segments=8)
    add_cylinder(bm_masts, (-1.70, main_y - 0.06, 1.32), (1.70, main_y - 0.06, 1.32), 0.050, 0.050, segments=8)
    # Cesto da gávea (crow's nest)
    add_cylinder(bm_masts, (0.0, main_y, 3.55), (0.0, main_y, 3.90), 0.25, 0.30, segments=10)

    # Mastro de mezena / popa (vela triangular menor atrás, fiel à caravela Going Merry)
    mizzen_y = 1.02
    add_cylinder(bm_masts, (0.0, mizzen_y, 0.85), (0.0, mizzen_y, 2.95), 0.075, 0.045, segments=8)
    add_cylinder(bm_masts, (0.0, mizzen_y + 0.04, 1.85), (0.0, mizzen_y + 1.12, 2.55), 0.032, 0.025, segments=6)

    # Cordames (estais) presos atrás do pescoço do carneiro e na popa
    add_cylinder(bm_masts, (0.0, -2.02, 0.84), (0.0, main_y, 3.50), 0.015, 0.015, segments=5)
    add_cylinder(bm_masts, (0.0, main_y, 3.92), (0.0, mizzen_y, 2.85), 0.014, 0.014, segments=5)
    add_cylinder(bm_masts, (0.0, mizzen_y, 2.85), (0.0, 2.02, 1.25), 0.014, 0.014, segments=5)
    for side in (-1.0, 1.0):
        add_cylinder(bm_masts, (side * 0.90, main_y + 0.18, 0.65), (side * 0.18, main_y, 3.55), 0.014, 0.014, segments=5)
        add_cylinder(bm_masts, (side * 0.80, mizzen_y + 0.05, 0.98), (side * 0.10, mizzen_y, 2.75), 0.012, 0.012, segments=5)
    make_object("MastsAndRigging", bm_masts, materials["WoodDark"], collection)

    # Vela principal enfunada + pequena vela triangular na mezena
    bm_sails = bmesh.new()
    add_billowing_sail(bm_sails, main_y, 1.35, 3.18, 1.56, 1.40, bulge=-0.46)
    add_triangular_jib_sail(
        bm_sails,
        (0.0, mizzen_y + 0.05, 2.78),
        (0.0, mizzen_y + 1.06, 2.50),
        (0.0, mizzen_y + 0.08, 1.72),
        bulge_x=0.14,
    )
    make_object("Sails", bm_sails, materials["SailCloth"], collection)

    # Jolly Roger dos Chapéus de Palha na frente da vela principal (100% visível!)
    emblem_y = main_y - 0.56
    emblem_z = 2.26

    # Ossos cruzados e contorno escuro contrastado sobre a vela branca
    bm_emblem_dark = bmesh.new()
    # Ossos cruzados em alto contraste escuro
    add_box(bm_emblem_dark, (0.0, emblem_y - 0.015, emblem_z - 0.08), (1.06, 0.032, 0.11), rot=(0.0, 0.62, 0.0))
    add_box(bm_emblem_dark, (0.0, emblem_y - 0.015, emblem_z - 0.08), (1.06, 0.032, 0.11), rot=(0.0, -0.62, 0.0))
    # Pontinhas redondas dos ossos cruzados
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            bx = sx * 0.43
            bz = emblem_z - 0.08 + sz * 0.30
            add_sphere(bm_emblem_dark, (bx, emblem_y - 0.015, bz + 0.045), 0.068, scale=(1.0, 0.35, 1.0), subdivisions=1)
            add_sphere(bm_emblem_dark, (bx + sx * 0.045, emblem_y - 0.015, bz - 0.035), 0.068, scale=(1.0, 0.35, 1.0), subdivisions=1)
    # Contorno escuro atrás do crânio
    add_sphere(bm_emblem_dark, (0.0, emblem_y - 0.005, emblem_z - 0.04), 0.31, scale=(1.04, 0.22, 0.96), subdivisions=2)
    add_box(bm_emblem_dark, (0.0, emblem_y - 0.010, emblem_z - 0.28), (0.29, 0.04, 0.17))
    make_object("JollyRogerOutline", bm_emblem_dark, materials["DarkEye"], collection)

    bm_skull = bmesh.new()
    # Crânio e maxilar brancos sobre o contorno escuro
    add_sphere(bm_skull, (0.0, emblem_y - 0.035, emblem_z - 0.04), 0.26, scale=(1.02, 0.22, 0.92), subdivisions=2)
    add_box(bm_skull, (0.0, emblem_y - 0.042, emblem_z - 0.26), (0.22, 0.045, 0.13))
    make_object("JollyRogerSkull", bm_skull, materials["SheepWool"], collection)

    bm_eyes = bmesh.new()
    for sx in (-0.095, 0.095):
        add_sphere(bm_eyes, (sx, emblem_y - 0.085, emblem_z - 0.04), 0.062, scale=(1.0, 0.32, 1.0), subdivisions=1)
    add_box(bm_eyes, (0.0, emblem_y - 0.085, emblem_z - 0.145), (0.048, 0.03, 0.052))
    # Linha dos dentes
    add_box(bm_eyes, (0.0, emblem_y - 0.072, emblem_z - 0.26), (0.21, 0.025, 0.024))
    make_object("JollyRogerEyes", bm_eyes, materials["DarkEye"], collection)

    # Chapéu de palha no topo da caveira
    bm_hat = bmesh.new()
    add_box(bm_hat, (0.0, emblem_y - 0.052, emblem_z + 0.14), (0.72, 0.065, 0.075))
    add_sphere(bm_hat, (0.0, emblem_y - 0.045, emblem_z + 0.22), 0.27, scale=(1.05, 0.25, 0.72), subdivisions=2)
    make_object("JollyRogerHat", bm_hat, materials["StrawHat"], collection)

    bm_ribbon = bmesh.new()
    add_box(bm_ribbon, (0.0, emblem_y - 0.070, emblem_z + 0.195), (0.52, 0.05, 0.065))
    make_object("JollyRogerRibbon", bm_ribbon, materials["RedRibbon"], collection)

    # Bandeira pirata no topo do mastro principal
    bm_flag = bmesh.new()
    segs = 6
    f_pts = []
    for i in range(segs + 1):
        u = i / segs
        fy = main_y + 0.06 + u * 0.82
        fx = 0.06 * math.sin(u * math.pi * 1.6)
        f_pts.append((fx, fy))
    for i in range(segs):
        x0, y0 = f_pts[i]
        x1, y1 = f_pts[i + 1]
        v0 = bm_flag.verts.new((x0 - 0.015, y0, 4.04))
        v1 = bm_flag.verts.new((x1 - 0.015, y1, 4.04))
        v2 = bm_flag.verts.new((x1 - 0.015, y1, 4.38))
        v3 = bm_flag.verts.new((x0 - 0.015, y0, 4.38))
        u0 = bm_flag.verts.new((x0 + 0.015, y0, 4.04))
        u1 = bm_flag.verts.new((x1 + 0.015, y1, 4.04))
        u2 = bm_flag.verts.new((x1 + 0.015, y1, 4.38))
        u3 = bm_flag.verts.new((x0 + 0.015, y0, 4.38))
        bm_flag.faces.new((v0, v1, v2, v3))
        bm_flag.faces.new((u0, u3, u2, u1))
        bm_flag.faces.new((v3, v2, u2, u3))
        bm_flag.faces.new((v0, u0, u1, v1))
    make_object("PirateFlag", bm_flag, materials["DarkEye"], collection)


def build_cannons_and_anchor(materials, collection):
    bm_iron = bmesh.new()
    bm_wood = bmesh.new()

    # Dois canhões no convés (bombordo e estibordo)
    for side in (-1.0, 1.0):
        cy = -0.55
        cx = side * 0.72
        add_box(bm_wood, (cx, cy, 0.56), (0.24, 0.22, 0.14))
        add_cylinder(bm_iron, (cx - side * 0.10, cy, 0.65), (cx + side * 0.34, cy, 0.68), 0.068, 0.052, segments=8)

    # Âncora pendurada no lado estibordo da proa
    ax, ay, az = 0.62, -1.65, 0.32
    add_cylinder(bm_iron, (ax, ay, az + 0.28), (ax, ay, az - 0.16), 0.025, 0.025, segments=6)
    add_cylinder(bm_iron, (ax, ay - 0.14, az + 0.18), (ax, ay + 0.14, az + 0.18), 0.022, 0.022, segments=6)
    add_cylinder(bm_iron, (ax, ay, az - 0.16), (ax, ay - 0.17, az - 0.04), 0.024, 0.014, segments=6)
    add_cylinder(bm_iron, (ax, ay, az - 0.16), (ax, ay + 0.17, az - 0.04), 0.024, 0.014, segments=6)

    make_object("CannonsAndAnchor", bm_iron, materials["IronMetal"], collection)
    make_object("CannonCarriages", bm_wood, materials["WoodDark"], collection)


def add_scene_lighting_and_camera():
    # Câmera e luz no arquivo .blend para ficar pronto para inspeção no Blender também
    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = (5.8, -6.2, 3.6)
    direction = Vector((0.0, -0.2, 1.4)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    light_data = bpy.data.lights.new("Sun", type="SUN")
    light_data.energy = 3.0
    light_obj = bpy.data.objects.new("Sun", light_data)
    bpy.context.scene.collection.objects.link(light_obj)
    light_obj.location = (4.0, -4.0, 7.0)
    light_obj.rotation_euler = (math.radians(45), math.radians(15), math.radians(35))


def main():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()
    materials = create_materials()

    ship_col = bpy.data.collections.new("GoingMerry")
    bpy.context.scene.collection.children.link(ship_col)

    build_hull(materials, ship_col)
    build_deck_and_cabin(materials, ship_col)
    build_tangerine_trees(materials, ship_col)
    build_sheep_figurehead(materials, ship_col)
    build_masts_and_sails(materials, ship_col)
    build_cannons_and_anchor(materials, ship_col)

    add_scene_lighting_and_camera()

    # Salva o .blend com a cena completa
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Seleciona apenas os objetos da coleção GoingMerry para exportar o OBJ limpo
    bpy.ops.object.select_all(action="DESELECT")
    for obj in ship_col.objects:
        obj.select_set(True)

    if hasattr(bpy.types, "WM_OT_obj_export"):
        bpy.ops.wm.obj_export(
            filepath=str(OBJ_PATH),
            export_selected_objects=True,
            export_materials=True,
            export_normals=True,
            export_triangulated_mesh=True,
            export_uv=False,
            forward_axis="NEGATIVE_Z",
            up_axis="Y",
        )
    else:
        bpy.ops.export_scene.obj(
            filepath=str(OBJ_PATH),
            use_selection=True,
            use_materials=True,
            use_normals=True,
            use_triangles=True,
            use_uvs=False,
            axis_forward="-Z",
            axis_up="Y",
        )
    print(f"Salvo: {BLEND_PATH}")
    print(f"Exportado: {OBJ_PATH}")


if __name__ == "__main__":
    main()
