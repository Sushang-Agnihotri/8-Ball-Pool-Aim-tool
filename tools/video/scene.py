"""Photo-style renders of shots played by the project's own physics engine.

Needs Blender's Python module in a separate environment (``pip install bpy numpy pillow``), then:
    python tools/video/scene.py <shot> <out_dir> [first last step] [--still]
Every ball movement comes from ``pool_aim.physics``. The guide lines come from ``pool_aim.geometry``.
"""

from __future__ import annotations

import math
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pool_aim import geometry, physics  # noqa: E402

L, W, R = physics.LENGTH, physics.WIDTH, physics.RADIUS
S = 0.1  # scene units per inch
FPS = 24
COLOURS = ["#f3efe0", "#f0b400", "#123fa6", "#c81e1c", "#4a2078", "#e2600f", "#0b6a42", "#701419", "#0c0c0f"]
TMP = Path(tempfile.gettempdir()) / "pool-aim-textures"


def at(x, y, z=0.0):
    """Table inches (y down) to scene units (y up), centred on the table."""
    return Vector(((x - L / 2) * S, (W / 2 - y) * S, z * S))


# ---------------- Materials -----------------
def material(name, colour, rough=0.5, coat=0.0, emit=0.0, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    rgb = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Metallic"].default_value = metallic
    if emit:
        b.inputs["Emission Color"].default_value = (*lin, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def cloth_material():
    m = material("cloth", "#0a6a52", 0.95)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Sheen Weight"].default_value = 0.04
    b.inputs["Sheen Roughness"].default_value = 0.5
    b.inputs["Specular IOR Level"].default_value = 0.15
    coord = t.nodes.new("ShaderNodeTexCoord")
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260
    noise.inputs["Detail"].default_value = 3
    bump = t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.01
    t.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    t.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def wood_material(name, dark, light, scale=(0.5, 7, 7)):
    m = material(name, dark, 0.32, coat=0.5)
    t = m.node_tree
    coord = t.nodes.new("ShaderNodeTexCoord")
    mapping = t.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = scale
    noise = t.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 9
    noise.inputs["Distortion"].default_value = 1.3
    ramp = t.nodes.new("ShaderNodeValToRGB")
    for stop, colour in ((0, dark), (1, light)):
        rgb = [(int(colour[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        ramp.color_ramp.elements[stop].color = (*rgb, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    t.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    t.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    t.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def ball_material(n):
    TMP.mkdir(exist_ok=True)
    w, h = 1024, 512
    base = COLOURS[n if n <= 8 else n - 8]
    img = Image.new("RGB", (w, h), COLOURS[0] if n > 8 or n == 0 else base)
    d = ImageDraw.Draw(img)
    if n > 8:
        d.rectangle([0, h * 0.3, w, h * 0.7], fill=base)
    if n:
        font = ImageFont.truetype("arialbd.ttf", 84)
        for cx in (w // 4, 3 * w // 4):
            d.ellipse([cx - 74, h // 2 - 74, cx + 74, h // 2 + 74], fill=COLOURS[0])
            d.text((cx, h // 2), str(n), fill="#101014", font=font, anchor="mm")
            if n in (6, 9):
                d.line([cx - 24, h // 2 + 46, cx + 24, h // 2 + 46], fill="#101014", width=7)
    else:  # red measles dots, so the spin of the cue ball can be seen
        for cx in (0, w // 4, w // 2, 3 * w // 4, w):
            d.ellipse([cx - 20, h // 2 - 20, cx + 20, h // 2 + 20], fill="#c01c1c")
        for cy in (0, h):
            d.rectangle([0, cy - 14, w, cy + 14], fill="#c01c1c")
    path = TMP / f"ball{n}.png"
    img.save(path)
    m = material(f"ball{n}", "#ffffff", 0.07, coat=1.0)
    tex = m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path))
    m.node_tree.links.new(tex.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


# ---------------- Objects -----------------
def box(name, x0, y0, x1, y1, z0, z1, mat, bevel=0.0):
    a, b = at(x0, y0, z0), at(x1, y1, z1)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(a + b) / 2)
    o = bpy.context.object
    o.name = name
    o.scale = [abs(b[i] - a[i]) for i in range(3)]
    bpy.ops.object.transform_apply(location=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel * S, 4
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def prism(name, points, z0, z1, mat, bevel=0.0):
    """Extrude a flat outline (table inches)."""
    n = len(points)
    verts = [at(x, y, z) for z in (z0, z1) for x, y in points]
    faces = [list(range(n)), [n + i for i in range(n)][::-1]]
    faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    o.select_set(False)
    mesh.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel * S, 3
    return o


HOLES = [(-0.9, -0.9), (L / 2, -2.1), (L + 0.9, -0.9), (-0.9, W + 0.9), (L / 2, W + 2.1), (L + 0.9, W + 0.9)]
HOLE_R = 2.55


def build_table():
    cloth, rail_cloth = cloth_material(), cloth_material()
    wood = wood_material("rail wood", "#2a1208", "#6d3617")
    dark = material("pocket", "#050505", 0.9)
    leather = material("leather", "#1a1210", 0.45)
    pearl = material("pearl", "#e9e2cf", 0.2, coat=1)

    bed = box("bed", -5.6, -5.6, L + 5.6, W + 5.6, -2, 0, cloth)
    frame = [
        box("rail top", -6.4, -6.4, L + 6.4, -2, -3, 1.55, wood, 0.5),
        box("rail bottom", -6.4, W + 2, L + 6.4, W + 6.4, -3, 1.55, wood, 0.5),
        box("rail left", -6.4, -6.3, -2, W + 6.3, -3, 1.55, wood, 0.5),
        box("rail right", L + 2, -6.3, L + 6.4, W + 6.3, -3, 1.55, wood, 0.5),
    ]
    for o in [bed, *frame]:
        for i, (hx, hy) in enumerate(HOLES):
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=HOLE_R * S, depth=2, location=at(hx, hy))
            cutter = bpy.context.object
            cutter.hide_render = cutter.hide_viewport = True
            cutter.display_type = "WIRE"
            mod = o.modifiers.new(f"hole{i}", "BOOLEAN")
            mod.operation, mod.object, mod.solver = "DIFFERENCE", cutter, "EXACT"
        if o is not bed:  # cut first, then round the edges
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_move_to_index(modifier="bevel", index=len(o.modifiers) - 1)
    for hx, hy in HOLES:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=(HOLE_R + 0.02) * S, depth=0.1, location=at(hx, hy, -5))
        bpy.context.object.data.materials.append(dark)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48, radius=(HOLE_R + 0.01) * S, depth=5 * S, end_fill_type="NOTHING", location=at(hx, hy, -2.9)
        )
        bpy.context.object.data.materials.append(dark)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=(HOLE_R + 0.12) * S, minor_radius=0.2 * S, major_segments=64, location=at(hx, hy, 1.5)
        )
        ring = bpy.context.object
        ring.data.materials.append(leather)
        cx, cy = min(max(hx, 0), L), min(max(hy, 0), W)
        out = (at(hx, hy) - at(L / 2 if hx == L / 2 else cx * 0.5 + L / 4, W / 2)).normalized()
        for v in ring.data.vertices:  # keep only the part that sits on the wood
            if v.co.xy.normalized().dot(out.xy) < -0.05:
                v.co.z -= 2.2 * S
        del cy
    # Cushions: angled at the pocket mouths, nose at ball height
    c, sgap = 2.6, 2.7
    nose = [
        [(c, 0), (L / 2 - sgap, 0), (L / 2 - sgap + 0.7, -2.1), (c - 2.1, -2.1)],
        [(L / 2 + sgap, 0), (L - c, 0), (L - c + 2.1, -2.1), (L / 2 + sgap - 0.7, -2.1)],
    ]
    for k, shape in enumerate(nose):
        prism(f"cushion t{k}", shape, 0.55, 1.5, rail_cloth, 0.22)
        prism(f"cushion b{k}", [(x, W - y) for x, y in shape], 0.55, 1.5, rail_cloth, 0.22)
    side = [(0, c), (0, W - c), (-2.1, W - c + 2.1), (-2.1, c - 2.1)]
    prism("cushion l", side, 0.55, 1.5, rail_cloth, 0.22)
    prism("cushion r", [(L - x, y) for x, y in side], 0.55, 1.5, rail_cloth, 0.22)
    spots = [(i * 12.5, y) for i in (1, 2, 3, 5, 6, 7) for y in (-4.2, W + 4.2)]
    spots += [(x, i * 12.5) for i in (1, 2, 3) for x in (-4.2, L + 4.2)]
    for x, y in spots:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.24 * S, depth=0.02 * S, location=at(x, y, 1.555))
        bpy.context.object.data.materials.append(pearl)
    body = wood_material("body wood", "#1c0c05", "#48230f")
    box("apron", -5.6, -5.6, L + 5.6, W + 5.6, -9, -2.2, body, 0.4)


def build_room():
    floor = wood_material("floor", "#1a100a", "#3a2415", (1.2, 0.18, 1))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -3.2))
    bpy.context.object.data.materials.append(floor)
    wall = material("wall", "#4a3a30", 0.9)
    for loc, rot in (
        ((0, 14, 5), (math.pi / 2, 0, 0)),
        ((17, 0, 5), (math.pi / 2, 0, math.pi / 2)),
        ((-17, 0, 5), (math.pi / 2, 0, math.pi / 2)),
        ((0, -14, 5), (math.pi / 2, 0, 0)),
    ):
        bpy.ops.mesh.primitive_plane_add(size=40, location=loc, rotation=rot)
        bpy.context.object.data.materials.append(wall)
    glow = material("bulb", "#ffb060", 0.5, emit=9)
    rng = np.random.default_rng(4)
    for _ in range(26):  # out-of-focus bar lights
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=(rng.uniform(-15, 15), 13.4, rng.uniform(0.2, 4.2)))
        bpy.context.object.data.materials.append(glow)
    for x in (-2.9, 0, 2.9):
        bpy.ops.object.light_add(type="AREA", location=(x, 0, 6.2))
        lamp = bpy.context.object.data
        lamp.shape, lamp.size, lamp.size_y = "RECTANGLE", 2.1, 1.3
        lamp.energy, lamp.color = 210, (1, 0.9, 0.76)
    bpy.ops.object.light_add(type="AREA", location=(0, -11, 7), rotation=(math.radians(55), 0, 0))
    fillin = bpy.context.object.data
    fillin.size, fillin.energy, fillin.color = 8, 130, (0.55, 0.7, 1)
    for x, y, turn in (
        (-9, 13.2, 0),
        (0, 13.2, 0),
        (9, 13.2, 0),
        (16.2, -5, -90),
        (16.2, 5, -90),
    ):  # warm glow on the walls
        bpy.ops.object.light_add(type="SPOT", location=(x, y, 6.5), rotation=(math.radians(12), 0, math.radians(turn)))
        spot = bpy.context.object.data
        spot.energy, spot.color, spot.spot_size, spot.spot_blend = 420, (1, 0.62, 0.3), math.radians(70), 1
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.016, 0.026, 1)


def build_cue():
    parts = (
        ("tip", 0, 0.45, 0.25, 0.255, "#2f6fb5", 0.9),
        ("ferrule", 0.45, 1.4, 0.255, 0.26, "#f2eee2", 0.3),
        ("shaft", 1.4, 30, 0.26, 0.42, "#d8ae72", 0.28),
        ("collar", 30, 30.8, 0.42, 0.43, "#b9b9c0", 0.2),
        ("butt", 30.8, 58, 0.43, 0.6, "#1b0f0d", 0.15),
    )
    root = bpy.data.objects.new("cue", None)
    bpy.context.collection.objects.link(root)
    for name, a, b, r1, r2, colour, rough in parts:
        bpy.ops.mesh.primitive_cone_add(
            vertices=40,
            radius1=r1 * S,
            radius2=r2 * S,
            depth=(b - a) * S,
            location=(-(a + b) / 2 * S, 0, 0),
            rotation=(0, -math.pi / 2, 0),
        )
        o = bpy.context.object
        bpy.ops.object.shade_smooth_by_angle()
        o.data.materials.append(material(name, colour, rough, coat=0.6))
        o.parent = root
    return root


# ---------------- Shots -----------------
def aim_at(cue, obj, pocket):
    """Angle that sends ``obj`` into ``pocket``, found with the ghost-ball method."""
    ghost = geometry.ghost_ball(obj, pocket, R)
    return math.atan2(ghost[1] - cue[1], ghost[0] - cue[0])


def shot(name):
    """Returns balls, angle, power, follow, side, seconds of play, camera and whether to draw the guides."""
    if name == "cut":
        balls = [
            physics.Ball(0, 42, 33),
            physics.Ball(8, 72, 22),
            physics.Ball(3, 84, 38),
            physics.Ball(11, 60, 9),
            physics.Ball(5, 90, 12),
            physics.Ball(14, 52, 42),
        ]
        return dict(
            balls=balls,
            angle=aim_at((42, 33), (72, 22), (99.2, 0.8)),
            power=0.36,
            follow=-0.15,
            side=0,
            play=2.8,
            cam="behind",
            guides=True,
        )
    if name == "draw":
        balls = [
            physics.Ball(0, 58, 28),
            physics.Ball(1, 78, 38.6),
            physics.Ball(12, 88, 14),
            physics.Ball(7, 66, 10),
            physics.Ball(10, 40, 40),
        ]
        return dict(
            balls=balls,
            angle=aim_at((58, 28), (78, 38.6), (99.3, 49.3)),
            power=0.4,
            follow=-0.95,
            side=0,
            play=2.6,
            cam="side",
            guides=True,
        )
    if name == "break":
        return dict(
            balls=physics.eight_ball(), angle=0.012, power=1.0, follow=0.1, side=0, play=3.8, cam="break", guides=False
        )
    if name == "top":
        balls = [
            physics.Ball(0, 30, 36),
            physics.Ball(8, 66, 20),
            physics.Ball(2, 80, 36),
            physics.Ball(13, 44, 10),
            physics.Ball(4, 90, 22),
            physics.Ball(9, 56, 41),
            physics.Ball(6, 14, 14),
        ]
        return dict(
            balls=balls,
            angle=aim_at((30, 36), (66, 20), (99.2, 0.8)),
            power=0.42,
            follow=-0.2,
            side=0,
            play=3.2,
            cam="top",
            guides=False,
        )
    raise SystemExit(f"unknown shot {name}")


AIM_FRAMES = 60  # aiming and the stroke before the cue ball is hit


def simulate(spec):
    table = physics.Table(spec["balls"])
    spin = {b.number: Quaternion() for b in table.balls}
    rng = np.random.default_rng(3)
    for n in spin:
        if n:
            turn = Quaternion((0, 0, 1), rng.uniform(-0.5, 0.5))
            if spec["cam"] == "top":  # numbers face the camera above
                tilt = Quaternion((0, 1, 0), math.pi / 2 + rng.uniform(-0.45, 0.45))
            else:
                tilt = Quaternion((1, 0, 0), rng.uniform(0.7, 1.5))
            spin[n] = turn @ tilt @ Quaternion((0, 0, 1), -math.pi / 2)
    sunk = {}
    frames = []

    def record(f):
        row = {}
        for b in table.balls:
            z = R
            x, y = b.x, b.y
            if b.pocketed:
                k = f - sunk[b.number][0]
                hx, hy = HOLES[sunk[b.number][1]]
                mix = min(1, k / 3)
                x, y = b.x + (hx - b.x) * mix, b.y + (hy - b.y) * mix
                z = R - min(8, 0.7 * k * k)
            row[b.number] = (at(x, y, z), spin[b.number].copy())
        frames.append(row)

    for f in range(AIM_FRAMES):
        record(f)
    table.strike(spec["angle"], spec["power"], spec["follow"], spec["side"])
    steps = round(1 / FPS / physics.DT)
    for f in range(AIM_FRAMES, AIM_FRAMES + int(spec["play"] * FPS)):
        for _ in range(steps):
            for e in table.step():
                if e.kind == "pocket":
                    sunk[e.a] = (f, e.b)
            for b in table.balls:
                v = Vector((b.sx, -b.sy, 0))
                if v.length > 1e-6:
                    axis = Vector((0, 0, 1)).cross(v).normalized()
                    spin[b.number] = Quaternion(axis, v.length * physics.DT / R) @ spin[b.number]
        record(f)
    return frames


def strip(a, b, mat, width=0.16):
    mid = (at(*a) + at(*b)) / 2
    d = at(*b) - at(*a)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(mid.x, mid.y, 0.05 * S), rotation=(0, 0, math.atan2(d.y, d.x)))
    o = bpy.context.object
    o.scale = (d.length, width * S, 0.02 * S)
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


def build_guides(spec):
    cue, *rest = spec["balls"]
    aim = (math.cos(spec["angle"]), math.sin(spec["angle"]))
    index, ghost, _ = geometry.first_contact((cue.x, cue.y), aim, [(b.x, b.y) for b in rest], R)
    obj = rest[index]
    line = (obj.x - ghost[0], obj.y - ghost[1])
    white, gold = material("guide white", "#ffffff", emit=1.6), material("guide gold", "#ffc21a", emit=2.2)
    made = [strip((cue.x + aim[0] * R, cue.y + aim[1] * R), ghost, white)]
    end = geometry.bank_segments((obj.x, obj.y), line, geometry.inset_rect((0, 0, L, W), R), 1)[0][1]
    made.append(strip((obj.x, obj.y), end, gold, 0.2))
    after = geometry.cue_after_contact(aim, line, spec["follow"])
    n, size = geometry.unit((0, 0), after), math.hypot(*after)
    reach = 5 + 16 * size
    for k in range(0, int(reach), 2):
        a, b = (ghost[0] + n[0] * k, ghost[1] + n[1] * k), (ghost[0] + n[0] * (k + 1.1), ghost[1] + n[1] * (k + 1.1))
        made.append(strip(a, b, white, 0.12))
    bpy.ops.mesh.primitive_torus_add(
        major_radius=R * S, minor_radius=0.07 * S, major_segments=64, location=at(*ghost, 0.08)
    )
    bpy.context.object.data.materials.append(white)
    bpy.context.object.visible_shadow = False
    made.append(bpy.context.object)
    for o in made:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=0)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=AIM_FRAMES + 8)


def animate(spec, frames):
    for n in frames[0]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=R * S)
        o = bpy.context.object
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.materials.append(ball_material(n))
        o.rotation_mode = "QUATERNION"
        for f, row in enumerate(frames):
            o.location, o.rotation_quaternion = row[n]
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
    cue_ball = spec["balls"][0]
    stick = build_cue()
    a = spec["angle"]
    stick.rotation_euler = (0, math.radians(5.5), -a)
    start = frames[0][0][0]
    direction = Vector((math.cos(a), -math.sin(a), 0))
    lift = Vector((0, 0, (spec["follow"] * 0.45 + 0.12) * S))
    del cue_ball

    def pull(f):  # two practice strokes, a pause, then the hit
        if f < 40:
            return 1.6 + 2.6 * (0.5 - 0.5 * math.cos(f / 20 * 2 * math.pi))
        if f < 54:
            return 1.6 + (5.4 + 5 * spec["power"]) * (0.5 - 0.5 * math.cos((f - 40) / 14 * math.pi))
        if f < AIM_FRAMES:
            k = (f - 54) / (AIM_FRAMES - 54)
            return (7 + 5 * spec["power"]) * (1 - k * k)
        return -min(3.2, (f - AIM_FRAMES) * 1.1) + max(0, f - AIM_FRAMES - 10) * 1.3

    for f in range(len(frames)):
        raise_up = Vector((0, 0, max(0, f - AIM_FRAMES - 10) * 0.35 * S))
        stick.location = start - direction * (R + pull(f)) * S + lift + raise_up
        stick.keyframe_insert("location", frame=f)
    for block in bpy.data.actions:
        for curve in block.fcurves:
            for k in curve.keyframe_points:
                k.interpolation = "LINEAR"


def camera(spec, frames):
    data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    if spec["cam"] == "top":
        data.type, data.ortho_scale = "ORTHO", 118 * S
        cam.location = (0, 0, 9)
        return
    data.dof.use_dof = True
    data.dof.aperture_fstop = 1.1
    start = frames[0][0][0]
    a = spec["angle"]
    fwd, right = Vector((math.cos(a), -math.sin(a), 0)), Vector((-math.sin(a), -math.cos(a), 0))
    n = len(frames)
    target = next((frames[0][b.number][0] for b in spec["balls"][1:2]), start)
    for f in range(0, n, 4):
        t = f / (n - 1)
        ease = t * t * (3 - 2 * t)
        if spec["cam"] == "behind":
            data.lens = 30
            pos = start - fwd * (2.7 - 1.2 * ease) + right * (0.75 - 0.4 * ease) + Vector((0, 0, 1.05 + 0.35 * ease))
            look = start.lerp(target, 0.55 + 0.45 * ease).lerp(at(99, 1), 0.4 * ease)
        elif spec["cam"] == "side":
            data.lens = 32
            pos = at(78 + 3 * ease, 88 - 6 * ease, 30 - 4 * ease)  # cue ball, object ball and pocket in one view
            look = at(80, 36, 0)
        else:
            data.lens = 29
            pos = at(88 - 6 * ease, 62 - 4 * ease, 13 + 9 * ease)
            look = at(66 + 4 * ease, 27, 0)
        cam.location = pos
        cam.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
        data.dof.focus_distance = (look - pos).length
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        data.dof.keyframe_insert("focus_distance", frame=f)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    name, out = args[0], Path(args[1]).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spec = shot(name)
    frames = simulate(spec)
    build_table()
    build_room()
    if spec["guides"]:
        build_guides(shot(name))
    animate(spec, frames)
    camera(spec, frames)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.fps = FPS
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_options.resolution_scale = "2"
    scene.eevee.use_shadows = True
    scene.render.use_motion_blur = spec["cam"] != "top"
    scene.render.motion_blur_shutter = 0.35
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35
    first, last, step = (int(v) for v in args[2:5]) if len(args) >= 5 else (0, len(frames) - 1, 1)
    out.mkdir(parents=True, exist_ok=True)
    print(f"{name}: {len(frames)} frames", flush=True)
    for f in range(first, last + 1, step):
        path = out / f"{f:04d}.png"
        if path.exists():
            continue  # an interrupted render can be resumed
        scene.frame_set(f)
        scene.render.filepath = str(path)
        started = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"frame {f}: {time.perf_counter() - started:.1f}s", flush=True)


if __name__ == "__main__":
    main()
