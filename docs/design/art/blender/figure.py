"""ElectraGuard cast: one sculpted, posable character, rendered in the "Ink and Paper" look.

    blender -b -P figure.py -- <out.png> <width> <height> <shot>

shot: portrait | turn | full

The head is a mesh shaped by measured facial landmarks (brow, eye sockets, nose, lips,
cheekbones, jaw), the body is one continuous skinned mesh, and the clothes are shells around
it. The same function builds the character for every scene, so the face never drifts.
Shared helpers (toon material, ink lines, camera, render) come from eg_art.py.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eg_art as A  # noqa: E402  (sets up an empty scene and the helpers; builds nothing for unknown shots)

SHOT = A.SCENE
_two_tone = A.toon


def toon3(lit, shadow=None, alpha=1.0):
    """Three-tone cel shading: shadow, base and a soft light band where the sun hits square on."""
    lit = A.C(lit)
    shadow = A.C(shadow) if shadow else A.shade(lit, 0.82)
    key = ("t3", lit, shadow, alpha)
    if key in A._materials:
        return A._materials[key]
    m = _two_tone(lit, shadow, alpha).copy()
    ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[1].position = 0.2
    hi = ramp.color_ramp.elements.new(0.62)
    hi.color = A.srgb(A.mix(lit, "#fffaf0", 0.13))
    A._materials[key] = m
    return m


A.toon = toon3


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def gauss(x, z, cx, cz, sx, sz):
    return math.exp(-(((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2))


# ---------- the head ----------
# Unit-sphere coordinates: x right (character's left), y back, z up; the face looks down -Y.
HEAD = dict(w=0.082, d=0.098, h=0.106)  # half width, half depth, half height in metres


def face_offset(x, y, z, f):
    """Outward (towards -Y) offset in unit units for a point on the front of the head."""
    if y > 0.25:
        return 0.0
    front = smooth(0.25, -0.75, y)
    o = 0.0
    for s in (-1, 1):
        o -= 0.075 * gauss(x, z, s * 0.34, 0.04, 0.15, 0.085)  # eye sockets
        o += 0.03 * gauss(x, z, s * 0.36, 0.2, 0.2, 0.05)  # brow ridge
        o += 0.05 * gauss(x, z, s * 0.47, -0.16, 0.17, 0.12)  # cheekbones
        o += f["alae"] * gauss(x, z, s * 0.135, -0.335, 0.075, 0.06)  # nostril wings
        o -= 0.03 * gauss(x, z, s * 0.27, -0.42, 0.06, 0.12)  # smile folds
    # nose: a ridge from the bridge to a rounded tip
    t = smooth(0.12, -0.33, z)
    ridge_w = 0.055 + 0.07 * t
    if -0.42 < z < 0.16:
        fall = 1.0 - smooth(-0.31, -0.4, z)
        o += (0.02 + f["nose"] * t * t) * math.exp(-(x / ridge_w) ** 2) * fall
    o += 0.055 * gauss(x, z, 0.0, -0.33, 0.085, 0.05)  # nose tip
    o -= 0.025 * gauss(x, z, 0.0, -0.43, 0.08, 0.025)  # under the nose
    # lips
    o += 0.03 * gauss(x, z, 0.0, -0.56, 0.2, 0.09)  # the mouth sits on a soft mound
    o -= 0.03 * gauss(x, z, 0.0, -0.7, 0.14, 0.035)  # under the lower lip
    o += 0.06 * gauss(x, z, 0.0, -0.86, 0.17, 0.08)  # chin
    return o * front


def lip_weight(x, y, z):
    if y > -0.5:
        return 0.0
    bow = 0.012 * math.cos(x / 0.05 * math.pi) * math.exp(-(x / 0.06) ** 2)  # cupid's bow
    top = -0.47 - bow + 0.9 * x * x
    bottom = -0.655 + 1.6 * x * x
    if not (bottom < z < top) or abs(x) > 0.2:
        return 0.0
    edge = min(z - bottom, top - z, 0.2 - abs(x))
    return min(1.0, edge / 0.012)


def skin_material(skin, lips):
    """Toon skin whose colour shifts to the lip colour where the 'lipw' attribute is painted."""
    key = ("skin", skin, lips)
    if key in A._materials:
        return A._materials[key]
    m = bpy.data.materials.new("skin_" + skin)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs[0], to_rgb.inputs[0])
    ramps = []
    for col in (skin, lips):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        r.color_ramp.elements[0].color = A.srgb(A.shade(col, 0.8))
        r.color_ramp.elements[1].position = 0.2
        r.color_ramp.elements[1].color = A.srgb(col)
        r.color_ramp.elements.new(0.64).color = A.srgb(A.mix(col, "#f6dcc0", 0.14))
        nt.links.new(to_rgb.outputs[0], r.inputs[0])
        ramps.append(r)
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "lipw"
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    nt.links.new(attr.outputs["Fac"], mixc.inputs["Factor"])
    nt.links.new(ramps[0].outputs[0], mixc.inputs["A"])
    nt.links.new(ramps[1].outputs[0], mixc.inputs["B"])
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mixc.outputs["Result"], emit.inputs[0])
    nt.links.new(emit.outputs[0], out.inputs[0])
    A._materials[key] = m
    return m


def head_mesh(name, skin_mat, f):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1.0)
    lipw = bm.verts.layers.float.new("lipw")
    for v in bm.verts:
        x, y, z = v.co
        v[lipw] = 0.0
        # skull and jaw outline
        jaw = smooth(-0.15, -0.95, z)
        xs = 1.0 - 0.16 * jaw - 0.08 * smooth(0.35, 0.9, z)
        ys = 1.0 - 0.18 * smooth(0.0, -0.9, y) * (0.5 + 0.5 * jaw)
        if y > 0:
            ys *= 1.0 + 0.06 * smooth(-0.2, 0.5, z)  # back of the skull
            ys *= 1.0 - 0.25 * jaw  # neck side of the jaw
        zz = z * (1.0 + 0.06 * smooth(-0.3, -1.0, z) * smooth(0.2, -0.6, y))  # longer chin at the front
        x2, y2 = x * xs, y * ys
        y2 -= face_offset(x, y, z, f)
        v.co = Vector((x2 * HEAD["w"], y2 * HEAD["d"], zz * HEAD["h"]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    A._current_coll[0].objects.link(o)
    me.materials.append(skin_mat)
    for p in me.polygons:
        p.use_smooth = True
    sub = o.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    # shade from a smooth stand-in (the face keeps its silhouette, loses the blotches)
    proxy = A.sphere(name + "_shade", 1.0, (0, 0, 0), skin_mat, scale=(HEAD["w"] * 0.97, HEAD["d"] * 0.92, HEAD["h"]), segments=48, ink=False)
    proxy.hide_render = True
    dt = o.modifiers.new("shade", "DATA_TRANSFER")
    dt.object = proxy
    dt.use_loop_data = True
    dt.data_types_loops = {"CUSTOM_NORMAL"}
    dt.loop_mapping = "POLYINTERP_NEAREST"
    dt.mix_factor = 0.8
    o["shade_proxy"] = proxy.name
    return o


def surface_point(x, z, f, lift=0.0):
    """World point (head space) on the front of the head at unit (x, z)."""
    y = -math.sqrt(max(0.0, 1 - x * x - z * z))
    jaw = smooth(-0.15, -0.95, z)
    xs = 1.0 - 0.16 * jaw - 0.08 * smooth(0.35, 0.9, z)
    ys = 1.0 - 0.18 * smooth(0.0, -0.9, y) * (0.5 + 0.5 * jaw)
    y2 = y * ys - face_offset(x, y, z, f) - lift
    return Vector((x * xs * HEAD["w"], y2 * HEAD["d"], z * HEAD["h"]))


def eyes(name, f, skin_mat):
    white = A.toon("#efe9de", "#d8d0c2")
    iris = A.toon("#2a1a10", "#1a100a")
    lid = skin_mat
    lash = A.toon("ink", "ink")
    objs = []
    for s in (-1, 1):
        c = surface_point(s * 0.34, 0.045, f, lift=-0.02)
        r = 0.0132
        objs.append(A.sphere(f"{name}_eye{s}", r, c, white, scale=(1.0, 0.8, 0.82), segments=24, ink=False))
        objs.append(A.sphere(f"{name}_glint{s}", r * 0.12, c + Vector((0.0025, -r * 0.93, 0.0028)), A.flat("#fbf6ec"), segments=8, ink=False))
        objs.append(A.sphere(f"{name}_iris{s}", r * 0.62, c + Vector((0.0, -r * 0.62, 0.0)), iris, scale=(1, 0.45, 1), segments=20, ink=False))
        # upper lid: a skin cap that covers the top of the eye (calm, not staring)
        up = A.sphere(f"{name}_lid{s}", r * 1.12, c + Vector((0, 0.0005, 0.0)), lid, scale=(1.06, 0.86, 0.9), segments=24)
        me = up.data
        bm = bmesh.new()
        bm.from_mesh(me)
        cut = [v for v in bm.verts if v.co.z < 0.42 * r]
        bmesh.ops.delete(bm, geom=cut, context="VERTS")
        bm.to_mesh(me)
        bm.free()
        up.rotation_euler = (math.radians(-8), 0, math.radians(s * -6))
        objs.append(up)
        # lash line along the lid edge
        pts = []
        for i in range(13):
            a = math.radians(-80 + 160 * i / 12)
            pts.append(c + Vector((math.sin(a) * r * 1.08, -math.cos(a) * r * 0.95, 0.42 * r + 0.0006)))
        for i in range(len(pts) - 1):
            objs.append(A.seg(f"{name}_lash{s}_{i}", pts[i], pts[i + 1], 0.0014, 0.0014, lash, verts=6, ink=False))
        objs.append(A.seg(f"{name}_flick{s}", pts[-1 if s > 0 else 0], pts[-1 if s > 0 else 0] + Vector((s * 0.004, 0.001, 0.0022)), 0.0013, 0.0004, lash, verts=6, ink=False))
        # brow
        bpts = [surface_point(s * (0.18 + 0.36 * i / 6), 0.2 + 0.045 * math.sin(math.pi * (i / 6) ** 0.8), f, lift=0.012) for i in range(7)]
        for i in range(6):
            w = 0.0017 * (1.0 - 0.45 * i / 6)
            objs.append(A.seg(f"{name}_brow{s}_{i}", bpts[i], bpts[i + 1], w, w * 0.9, A.toon("#1c1410", "#120c08"), verts=8, ink=False))
    return objs


def lip_shape(name, c, half_w, half_h, depth, bow, mat, lower=False, yaw=0.0):
    """A lens-shaped lip: flat back, rounded front, optional cupid's bow on the top edge."""
    verts, faces = [], []
    nu, nv = 24, 8
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        width = (1 - u * u) ** 0.7
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            z = v * half_h * width
            if not lower and v > 0:
                z -= bow * math.exp(-(u / 0.18) ** 2) * width
                z += bow * 0.6 * math.exp(-((abs(u) - 0.3) / 0.15) ** 2)
            y = -depth * math.sqrt(max(0.0, 1 - v * v)) * width
            verts.append((u * half_w, y, z))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j
            faces.append((a, a + nv + 1, a + nv + 2, a + 1))
    o = A.mesh_obj(name, verts, faces, mat, ink=False, smooth=True)
    o.location = c
    o.rotation_euler = (0, 0, yaw)
    return o


def mouth(name, f, lips):
    upper = A.toon(A.shade(lips, 0.9), A.shade(lips, 0.75))
    lower = A.toon(lips, A.shade(lips, 0.8))
    line = A.toon(A.shade(lips, 0.55), A.shade(lips, 0.5))
    objs = []
    cu = surface_point(0.0, -0.515, f, lift=-0.01)
    cl = surface_point(0.0, -0.6, f, lift=-0.01)
    objs.append(lip_shape(name + "_lipup", cu, 0.0185, 0.0045, 0.0036, 0.0014, upper))
    objs.append(lip_shape(name + "_liplow", cl, 0.0168, 0.0056, 0.0046, 0.0, lower, lower=True))
    pts = [surface_point(x, -0.556 + 0.35 * x * x, f, lift=0.012) for x in [(-0.27 + 0.54 * i / 12) for i in range(13)]]
    for i in range(12):
        w = 0.0007 + 0.0006 * math.sin(math.pi * i / 11)
        objs.append(A.seg(f"{name}_mouth{i}", pts[i], pts[i + 1], w, w, line, verts=6, ink=False))
    shadow = A.toon(A.shade(lips, 0.6))
    for s in (-1, 1):
        # nostril, and the curve of the nostril wing
        c = surface_point(s * 0.075, -0.4, f, lift=0.003)
        n = A.sphere(f"{name}_nostril{s}", 0.0036, c, shadow, scale=(1.4, 0.9, 0.6), segments=10, ink=False)
        n.rotation_euler = (math.radians(-30), 0, math.radians(s * 25))
        objs.append(n)
    return objs


def ears(name, skin_mat):
    objs = []
    for s in (-1, 1):
        c = Vector((s * HEAD["w"] * 0.93, HEAD["d"] * 0.08, -0.004))
        e = A.sphere(f"{name}_ear{s}", 0.03, c, skin_mat, scale=(0.32, 0.55, 1.0), segments=16)
        e.rotation_euler = (0, math.radians(s * 12), 0)
        objs.append(e)
    return objs


def hijab(name, colour, f):
    """A head scarf: a close shell with a clean oval opening for the face, falling over the shoulders."""
    mat = A.toon(colour)
    rings, around = 28, 96
    back = Vector((0.0, 1.0, 0.0))
    verts, faces = [], []
    for j in range(rings + 1):
        t = j / rings
        for i in range(around):
            a = 2 * math.pi * i / around
            ex, ez = 0.66 * math.sin(a), -0.17 + 0.9 * math.cos(a)
            ey = -math.sqrt(max(0.0, 1 - ex * ex - ez * ez))
            e = Vector((ex, ey, ez)).normalized()
            ang = e.angle(back)
            p = e if ang < 1e-6 else (e * math.sin((1 - t) * ang) + back * math.sin(t * ang)) / math.sin(ang)
            x, y, z = p
            jaw = smooth(-0.15, -0.95, z)
            sc = 1.05 + 0.02 * t
            verts.append((x * HEAD["w"] * sc * (1 - 0.16 * jaw), y * HEAD["d"] * sc, z * HEAD["h"] * sc + 0.003))
    for j in range(rings):
        for i in range(around):
            a, b = j * around + i, j * around + (i + 1) % around
            faces.append((a, b, b + around, a + around))
    o = A.mesh_obj(name, verts, faces, mat, smooth=True)
    o.visible_shadow = False
    sol = o.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.005
    sol.offset = 1
    sub = o.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    band = []
    for i in range(41):
        a = math.pi * (-0.62 + 1.24 * i / 40)
        ex, ez = 0.66 * math.sin(a), -0.17 + 0.9 * math.cos(a)
        ey = -math.sqrt(max(0.0, 1 - ex * ex - ez * ez))
        jaw = smooth(-0.15, -0.95, ez)
        sc = 1.03
        band.append(Vector((ex * HEAD["w"] * sc * (1 - 0.16 * jaw), ey * HEAD["d"] * sc, ez * HEAD["h"] * sc + 0.003)))
    under = A.toon(A.C("ink2"), A.C("ink"))
    parts = []
    for i in range(40):
        parts.append(A.seg(f"{name}_band{i}", band[i], band[i + 1], 0.0045, 0.0045, under, verts=8, ink=False))
    drape = None
    return [o] + parts


def head_cover(name, colour, kind):
    """Short hair, a cap or a head wrap: a shell over the top of the head, open at the face."""
    mat = colour if not isinstance(colour, str) else A.toon(colour, A.shade(colour, 0.8))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0)
    line = {"hair": 0.28, "wrap": 0.3, "cap": 0.42, "puff": 0.28}[kind]
    gone = [v for v in bm.verts if v.co.z < line - 0.55 * max(0.0, v.co.y) - (0.25 if kind in ("hair", "puff") and v.co.y > 0.3 else 0.0)]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    grow = {"hair": 1.04, "wrap": 1.18, "cap": 1.06, "puff": 1.05}[kind]
    for v in bm.verts:
        x, y, z = v.co
        top = 1.0 + (0.3 if kind == "wrap" else 0.22 if kind == "cap" else 0.0) * smooth(0.5, 1.0, z)
        wide = 1.0 + (0.32 * smooth(0.25, 0.95, z) if kind == "wrap" else 0.0)
        v.co = Vector((x * HEAD["w"] * grow * wide, y * HEAD["d"] * grow * (1 + 0.15 * (wide - 1)), z * HEAD["h"] * grow * top))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    A._current_coll[0].objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    m = o.modifiers.new("smooth", "SUBSURF")
    m.levels = m.render_levels = 1
    parts = [o]
    if kind == "puff":  # natural hair gathered into a round puff at the crown
        parts.append(A.sphere(name + "_puff", 0.075, (0.0, HEAD["d"] * 0.55, HEAD["h"] * 1.05), mat, scale=(1.0, 0.95, 0.88), segments=24))
        parts.append(A.seg(name + "_band", (-0.05, HEAD["d"] * 0.3, HEAD["h"] * 0.9), (0.05, HEAD["d"] * 0.3, HEAD["h"] * 0.9), 0.006, 0.006,
                           A.toon("sunStrong", "#9c6d20"), verts=8))
    if kind == "wrap":  # the sculpted fans of a gele, and the knot behind
        for i, (dx, rz, sc) in enumerate(((0.0, 0.0, 1.0), (0.05, 38, 0.82), (-0.05, -34, 0.78))):
            fan = A.sphere(f"{name}_fan{i}", 0.085 * sc, (dx, 0.02, HEAD["h"] * 1.3 + 0.01 * i), mat, scale=(1.35, 0.3, 0.72), segments=24)
            fan.rotation_euler = (math.radians(-22), math.radians(rz), 0)
            parts.append(fan)
        parts.append(A.sphere(name + "_knot", 0.03, (0.03, HEAD["d"] * 1.0, HEAD["h"] * 0.6), mat, scale=(1.2, 0.8, 0.9), segments=14))
    return parts


def head(name, skin="#7a4f31", lips="#6a3a2a", f=None, scarf=None, cover=None, beard=False, specs=False, studs=False):
    f = dict(nose=0.2, alae=0.08, lips=0.06) | (f or {})
    sk = A.toon(skin, A.shade(skin, 0.8))
    root = A.empty(name + "_head")
    parts = [head_mesh(name + "_skull", skin_material(skin, lips), f)] + eyes(name, f, sk) + mouth(name, f, lips) + ears(name, sk)
    if scarf:
        parts += hijab(name + "_hijab", scarf, f)
    if cover:
        parts += head_cover(name + "_cover", cover[1], cover[0])
    if specs:
        parts += glasses(name + "_specs", f)
    if studs:
        parts += earrings(name + "_studs")
    if beard:  # short, neat beard along the jaw
        b = A.toon("#2a1e16", "#1c140e")
        pts = [surface_point(math.sin(a) * 0.62, -0.62 - 0.3 * math.cos(a), f, lift=0.012) for a in [math.radians(-80 + 160 * i / 12) for i in range(13)]]
        for i in range(12):
            parts.append(A.seg(f"{name}_beard{i}", pts[i], pts[i + 1], 0.009, 0.009, b, verts=8, ink=False))
    for p in parts:
        A.attach(p, root)
    root.scale = (1.1, 1.1, 1.1)
    return root



# ---------- the body ----------
def loft(name, rings, mat, around=64, power=2.2, cap_top=False, ink=True, subsurf=1, folds=None):
    """A closed tube through elliptical rings [(z, rx, ry, dy)], superellipse cross-section.

    folds=(count, depth, z_start): soft vertical folds that grow from z_start down to the hem.
    """
    if folds:  # more rings so the folds can fade in smoothly
        dense = []
        for a_, b_ in zip(rings, rings[1:]):
            for k in range(3):
                t = k / 3
                dense.append(tuple(a_[q] + (b_[q] - a_[q]) * t for q in range(4)))
        dense.append(rings[-1])
        rings = dense
        around = max(around, 96)
    zmin = min(r[0] for r in rings)
    verts, faces = [], []
    for z, rx, ry, dy in rings:
        for i in range(around):
            a = 2 * math.pi * i / around
            c, sn = math.cos(a), math.sin(a)
            k = 1.0
            if folds:
                count, depth, z0 = folds
                grow = smooth(z0, zmin, z)
                k += depth * grow * (math.sin(count * a + 0.7) * 0.7 + math.sin(count * 1.7 * a) * 0.3)
            x = k * rx * math.copysign(abs(c) ** (2 / power), c)
            y = k * ry * math.copysign(abs(sn) ** (2 / power), sn) + dy
            verts.append((x, y, z))
    n = len(rings)
    for j in range(n - 1):
        for i in range(around):
            a, b = j * around + i, j * around + (i + 1) % around
            faces.append((a, b, b + around, a + around))
    if cap_top:
        faces.append(tuple(range((n - 1) * around, n * around)))
    o = A.mesh_obj(name, verts, faces, mat, ink=ink, smooth=True)
    if subsurf:
        m = o.modifiers.new("smooth", "SUBSURF")
        m.levels = m.render_levels = subsurf
    return o


def limb(name, chain, mat, ink=True):
    """A smooth limb from [(point, rx, ry)] using the skin modifier, then subdivided."""
    verts = [tuple(p) for p, _, _ in chain]
    edges = [(i, i + 1) for i in range(len(verts) - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    o = bpy.data.objects.new(name, me)
    (A._current_coll[0] if ink else A.NOINK).objects.link(o)
    sk = o.modifiers.new("skin", "SKIN")
    sk.use_smooth_shade = True
    for i, (_, rx, ry) in enumerate(chain):
        me.skin_vertices[0].data[i].radius = (rx, ry)
    me.skin_vertices[0].data[0].use_root = True
    sub = o.modifiers.new("smooth", "SUBSURF")
    sub.levels = sub.render_levels = 2
    me.materials.append(mat)
    return o


def print_fabric(base, motif, accent, scale=9.0):
    """Ankara-style wax print: dots with rings on a base colour, cel shaded like everything else."""
    key = ("print", base, motif, accent)
    if key in A._materials:
        return A._materials[key]
    m = bpy.data.materials.new("print_" + base)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs[0], to_rgb.inputs[0])
    shaded = []
    for col in (base, motif, accent):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        r.color_ramp.elements[0].color = A.srgb(A.shade(col, 0.8))
        r.color_ramp.elements[1].position = 0.2
        r.color_ramp.elements[1].color = A.srgb(col)
        nt.links.new(to_rgb.outputs[0], r.inputs[0])
        shaded.append(r)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (math.radians(90), 0, math.radians(45))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    dots = nt.nodes.new("ShaderNodeMath")
    dots.operation = "LESS_THAN"
    dots.inputs[1].default_value = 0.16
    nt.links.new(vor.outputs["Distance"], dots.inputs[0])
    ring = nt.nodes.new("ShaderNodeMath")
    ring.operation = "LESS_THAN"
    ring.inputs[1].default_value = 0.31
    nt.links.new(vor.outputs["Distance"], ring.inputs[0])
    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "RGBA"
    nt.links.new(ring.outputs[0], mix1.inputs["Factor"])
    nt.links.new(shaded[0].outputs[0], mix1.inputs["A"])
    nt.links.new(shaded[2].outputs[0], mix1.inputs["B"])
    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    nt.links.new(dots.outputs[0], mix2.inputs["Factor"])
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(shaded[1].outputs[0], mix2.inputs["B"])
    outer_a = nt.nodes.new("ShaderNodeMath")
    outer_a.operation = "GREATER_THAN"
    outer_a.inputs[1].default_value = 0.37
    nt.links.new(vor.outputs["Distance"], outer_a.inputs[0])
    outer_b = nt.nodes.new("ShaderNodeMath")
    outer_b.operation = "LESS_THAN"
    outer_b.inputs[1].default_value = 0.41
    nt.links.new(vor.outputs["Distance"], outer_b.inputs[0])
    outer = nt.nodes.new("ShaderNodeMath")
    outer.operation = "MULTIPLY"
    nt.links.new(outer_a.outputs[0], outer.inputs[0])
    nt.links.new(outer_b.outputs[0], outer.inputs[1])
    mix3 = nt.nodes.new("ShaderNodeMix")
    mix3.data_type = "RGBA"
    nt.links.new(outer.outputs[0], mix3.inputs["Factor"])
    nt.links.new(mix2.outputs["Result"], mix3.inputs["A"])
    nt.links.new(shaded[1].outputs[0], mix3.inputs["B"])
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix3.outputs["Result"], emit.inputs[0])
    nt.links.new(emit.outputs[0], out.inputs[0])
    A._materials[key] = m
    return m


def hand(name, wrist, fwd, across, mat, curl=0.35, spread=1.0, size=1.0):
    """A hand with a palm, four fingers and a thumb. fwd: wrist to knuckles; across: little finger to index side."""
    wrist = Vector(wrist)
    fwd, across = Vector(fwd).normalized(), Vector(across).normalized()
    normal = fwd.cross(across).normalized()  # back of the hand (callers flip "across" for the left hand)
    k = size
    knuckle = wrist + fwd * 0.07 * k
    parts = [limb(name + "_palm", [(wrist, 0.019 * k, 0.011 * k), (wrist + fwd * 0.04 * k, 0.025 * k, 0.011 * k), (knuckle, 0.024 * k, 0.009 * k)], mat)]
    for i, (off, length) in enumerate(zip((-1.5, -0.5, 0.5, 1.5), (0.05, 0.062, 0.066, 0.06))):
        p = knuckle + across * off * 0.0105 * k * spread - fwd * abs(off) * 0.004 * k
        d = (fwd + across * off * 0.06 * spread).normalized()
        chain = [(p, 0.0064 * k, 0.0058 * k)]
        for j, frac in enumerate((0.45, 0.32, 0.23)):
            ang = curl * (1.0 + 0.3 * j)
            d = (d * math.cos(ang) - normal * math.sin(ang)).normalized()
            p = p + d * length * frac * k
            chain.append((p, (0.0058 - 0.0006 * j) * k, (0.0053 - 0.0006 * j) * k))
        parts.append(limb(f"{name}_f{i}", chain, mat))
    tb = wrist + fwd * 0.022 * k + across * 0.017 * k
    td = (fwd * 0.6 + across * 0.7 - normal * 0.25).normalized()
    t1 = tb + td * 0.032 * k
    td2 = (td * math.cos(curl) + fwd * math.sin(curl)).normalized()
    parts.append(limb(name + "_thumb", [(tb, 0.009 * k, 0.008 * k), (t1, 0.0065 * k, 0.006 * k), (t1 + td2 * 0.026 * k, 0.0055 * k, 0.005 * k)], mat))
    return parts


def embroidery(name, colour, front_y, z_top=1.43, z_bottom=1.08, width=0.05):
    """Hausa-style chest embroidery: a centre line with paired spirals, in fine thread."""
    colour = A.C(colour)
    mat = A.toon(colour, A.shade(colour, 0.8))
    parts = []

    def thread(pts, w=0.0016):
        for i in range(len(pts) - 1):
            parts.append(A.seg(f"{name}_t{len(parts)}", pts[i], pts[i + 1], w, w, mat, verts=5, ink=False))

    thread([Vector((0, front_y(z), z)) for z in [z_top - (z_top - z_bottom) * i / 10 for i in range(11)]], 0.0022)
    for s_ in (-1, 1):
        edge = [Vector((s_ * (width * 0.5 + 0.03), front_y(z) - 0.001, z)) for z in [z_top - (z_top - z_bottom) * i / 12 for i in range(13)]]
        thread(edge, 0.0018)
        dots = [Vector((s_ * (width * 0.5 + 0.038), front_y(z) - 0.001, z)) for z in [z_top - 0.01 - (z_top - z_bottom - 0.02) * i / 16 for i in range(17)]]
        for i, d in enumerate(dots):
            parts.append(A.sphere(f"{name}_dot{s_}_{i}", 0.0024, d, mat, segments=8, ink=False))
    hem = [Vector((x, front_y(z_bottom) - 0.001, z_bottom - 0.004 - 0.02 * (1 - (x / (width * 0.5 + 0.03)) ** 2)))
           for x in [-(width * 0.5 + 0.03) + (width + 0.06) * i / 14 for i in range(15)]]
    thread(hem, 0.0018)
    n = 7
    for k in range(n):
        zc = z_top - 0.035 - k * (z_top - z_bottom - 0.05) / (n - 1)
        r = 0.0125 * (1.0 - 0.06 * k)
        for s_ in (-1, 1):
            spiral = []
            for i in range(22):
                a = 2.4 * math.pi * i / 21
                rr = r * (1 - i / 26)
                x = s_ * (width * 0.5 + rr * math.cos(a))
                z = zc + rr * math.sin(a)
                spiral.append(Vector((x, front_y(z) - 0.0015, z)))
            thread(spiral)
    return parts


def sandals(name, colour, at=(0.075, -0.1), toes="#6b4630"):
    sole = A.toon(colour, A.shade(colour, 0.75))
    strap = A.toon(A.shade(colour, 0.8), A.shade(colour, 0.6))
    for s_ in (-1, 1):
        x, y = s_ * at[0], at[1]
        A.sphere(f"{name}_sole{s_}", 0.034, (x, y, 0.008), sole, scale=(0.78, 1.62, 0.22), segments=20)
        A.sphere(f"{name}_toes{s_}", 0.026, (x, y - 0.03, 0.02), A.toon(toes, A.shade(toes, 0.8)), scale=(0.9, 0.9, 0.5), segments=14)
        A.seg(f"{name}_strap{s_}", (x - 0.022, y - 0.012, 0.022), (x + 0.022, y - 0.012, 0.022), 0.006, 0.006, strap, verts=8)


def glasses(name, f):
    frame = A.toon("#2a211b", "#1a140f")
    parts = []
    for s_ in (-1, 1):
        c = surface_point(s_ * 0.34, 0.04, f, lift=0.075)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0175, minor_radius=0.0013, location=c, rotation=(math.radians(90), 0, 0))
        ring = bpy.context.active_object
        ring.scale = (1.0, 0.82, 1.0)
        A.put(ring, frame, f"{name}_rim{s_}", ink=False, smooth=True)
        parts.append(ring)
        parts.append(A.seg(f"{name}_arm{s_}", c + Vector((s_ * 0.0175, 0, 0.004)), Vector((s_ * HEAD["w"] * 0.97, HEAD["d"] * 0.15, 0.01)), 0.0012, 0.0012, frame, verts=6, ink=False))
    a = surface_point(-0.15, 0.06, f, lift=0.07)
    b = surface_point(0.15, 0.06, f, lift=0.07)
    parts.append(A.seg(name + "_bridge", a, b, 0.0012, 0.0012, frame, verts=6, ink=False))
    return parts


def earrings(name, colour="sunStrong"):
    mat = A.toon(A.C(colour), A.shade(A.C(colour), 0.75))
    return [A.sphere(f"{name}_ear{s_}", 0.0055, (s_ * HEAD["w"] * 0.98, HEAD["d"] * 0.04, -0.034), mat, segments=10) for s_ in (-1, 1)]


def scarf_drape(name, colour, neck=(0.0, 0.0, 1.5)):
    """The part of the scarf that falls over the shoulders: built in body space so it stays put when the head turns."""
    mat = A.toon(colour)
    nx, ny, nz = neck
    rings = [(nz - 0.025, 0.066, 0.064, ny + 0.004), (nz - 0.055, 0.112, 0.092, ny), (nz - 0.09, 0.165, 0.112, ny),
             (nz - 0.12, 0.182, 0.12, ny), (nz - 0.14, 0.185, 0.122, ny)]
    o = loft(name, rings, mat, power=2.1, folds=(9, 0.035, nz - 0.07))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        if v.co.z < nz - 0.13:
            front = max(0.0, -(v.co.y - ny) / 0.133)
            v.co.z -= 0.13 * front ** 2.2
    bm.to_mesh(o.data)
    bm.free()
    return o


def front_y(rings):
    """The front surface (y) of a loft at height z, for placing embroidery on it."""
    def at(z):
        for a_, b_ in zip(rings, rings[1:]):
            if b_[0] <= z <= a_[0]:
                t = (a_[0] - z) / max(1e-6, a_[0] - b_[0])
                ry = a_[2] + (b_[2] - a_[2]) * t
                dy = a_[3] + (b_[3] - a_[3]) * t
                return -ry + dy - 0.002
        return -rings[-1][2]
    return at


def person(name, skin="#82543a", gown="#5e5048", gown_shape="gown", gown_print=None, vest=None, vest_card=True, scarf=None,
           cover=None, beard=False, specs=False, studs=False, embroid=None, bag=None, sandal="#5a4636", arms="phone", phone="smart",
           loc=(0, 0, 0), yaw=0.0, look=(0, 0), height=1.0, lips=None):
    """One figure: gown or kaftan with soft folds, head wear, real hands, and one of three arm poses (phone, down, stick)."""
    g = A.Group(name)
    sk = A.toon(skin, A.shade(skin, 0.8))
    gm = print_fabric(*gown_print) if gown_print else A.toon(gown, A.shade(gown, 0.8))
    sleeve = gm
    if gown_shape == "gown":  # long A-line dress, a hint of waist
        rings = [(1.455, 0.06, 0.055, 0.0), (1.42, 0.14, 0.09, 0.0), (1.37, 0.18, 0.1, 0.0), (1.28, 0.165, 0.112, -0.006),
                 (1.13, 0.135, 0.098, 0.0), (0.98, 0.16, 0.115, 0.004), (0.6, 0.19, 0.138, 0.006), (0.25, 0.215, 0.158, 0.0),
                 (0.04, 0.228, 0.17, -0.005)]
        loft(name + "_gown", rings, gm, power=2.4, folds=(13, 0.035, 0.95))
    else:  # kaftan to the shins, straight, broader shoulders; trousers below
        rings = [(1.47, 0.065, 0.06, 0.0), (1.44, 0.16, 0.1, 0.0), (1.39, 0.205, 0.112, 0.0), (1.25, 0.19, 0.122, -0.004),
                 (1.0, 0.18, 0.12, 0.0), (0.6, 0.195, 0.13, 0.0), (0.33, 0.205, 0.136, 0.0)]
        loft(name + "_gown", rings, gm, power=2.4, folds=(11, 0.028, 1.0))
        trousers = A.toon(A.shade(gown, 0.92), A.shade(gown, 0.74))
        for s_ in (-1, 1):
            limb(f"{name}_leg{s_}", [(Vector((s_ * 0.075, 0, 0.36)), 0.062, 0.058), (Vector((s_ * 0.078, -0.005, 0.2)), 0.056, 0.054),
                                     (Vector((s_ * 0.08, -0.01, 0.05)), 0.052, 0.05)], trousers)
        if embroid:
            embroidery(name + "_emb", embroid, front_y(rings), z_top=1.43, z_bottom=1.1)
    if vest:  # tabard
        vr = [(1.405, 0.15, 0.1, 0.0), (1.37, 0.186, 0.108, 0.0), (1.28, 0.172, 0.12, -0.006), (1.13, 0.143, 0.106, 0.0), (1.02, 0.158, 0.116, 0.003)]
        if gown_shape != "gown":
            vr = [(z, rx * 1.16, ry * 1.1, dy) for z, rx, ry, dy in vr]
        loft(name + "_tabard", vr, A.toon(A.C(vest), A.shade(A.C(vest), 0.8)), power=2.6)
        # reflective band, as on real field tabards
        band = [(1.06, 0.152, 0.113, 0.003), (1.04, 0.155, 0.115, 0.003)]
        bk = 1.16 if gown_shape != "gown" else 1.0
        loft(name + "_band", [(z + 0.002, rx * 1.012 * bk, ry * 1.012 * bk, dy) for z, rx, ry, dy in band], A.toon("paper2", "fill"), power=2.6, ink=False)
        if vest_card:
            card_c = Vector((-0.06, -0.135, 1.2))
            A.box(name + "_card", (0.052, 0.003, 0.072), card_c, A.toon("paper", "fill"))
            A.box(name + "_cardstripe", (0.052, 0.0035, 0.014), card_c + Vector((0, -0.0005, 0.026)), A.toon("ink2", "ink"), ink=False)
            A.box(name + "_cardphoto", (0.016, 0.0035, 0.02), card_c + Vector((-0.012, -0.0005, 0.0)), A.toon("fill", "line"), ink=False)
            for s_ in (-1, 1):
                A.seg(f"{name}_lanyard{s_}", (s_ * 0.045, -0.08, 1.43), card_c + Vector((s_ * 0.012, 0, 0.036)), 0.0035, 0.0035, A.toon("ink2", "ink"), verts=6)
    if bag:  # cross-body bag
        strap = A.toon(A.C(bag), A.shade(A.C(bag), 0.75))
        A.seg(name + "_strap1", (0.12, -0.11, 1.4), (-0.15, -0.135, 1.02), 0.008, 0.008, strap, verts=8)
        A.seg(name + "_strap2", (0.12, 0.11, 1.4), (-0.17, 0.08, 1.02), 0.008, 0.008, strap, verts=8)
        A.box(name + "_pouch", (0.05, 0.13, 0.15), (-0.205, -0.03, 0.96), strap)
        A.box(name + "_flap", (0.052, 0.13, 0.05), (-0.207, -0.03, 1.01), A.toon(A.shade(A.C(bag), 0.85)))
    A.seg(name + "_neck", (0, 0.0, 1.43), (0, 0.004, 1.5), 0.034, 0.032, sk)
    # arms and hands
    ph = Vector((0.02, -0.21, 1.13))
    for s_ in (-1, 1):
        sh = Vector((s_ * (0.165 if gown_shape == "gown" else 0.178), 0.0, 1.37))
        mirror = s_ == 1
        if arms == "phone":
            el = Vector((s_ * 0.185, -0.05, 1.11))
            wr = ph + Vector((s_ * 0.062, 0.035, -0.06))
            fwd = (ph + Vector((s_ * 0.012, 0.0, 0.02))) - wr
            across = Vector((0, -0.45, 1.0))
            curl, spread = 0.5, 0.85
        elif arms == "desk":  # seated, hands on the laptop keyboard
            el = Vector((s_ * 0.2, -0.1, 1.14))
            wr = Vector((s_ * 0.11, -0.33, 1.2))
            fwd = Vector((-s_ * 0.25, -1, -0.15))
            across = Vector((0, 0, 1)) if s_ == -1 else Vector((0, 0, 1))
            curl, spread = 0.45, 1.0
        elif arms == "stick" and s_ == -1:  # right hand grips the walking stick
            el = Vector((s_ * 0.24, -0.04, 1.12))
            wr = Vector((s_ * 0.27, -0.12, 0.92))
            fwd = Vector((0, -1, -0.15))
            across = Vector((0, 0, 1))
            curl, spread = 1.25, 0.8
        else:  # relaxed at the side, fingers softly curled
            el = Vector((s_ * 0.2, 0.02, 1.1))
            wr = Vector((s_ * 0.19, -0.05, 0.875))
            fwd = Vector((-s_ * 0.05, -0.12, -1))
            across = Vector((0, -1, 0))
            curl, spread = 0.32, 0.9
        limb(f"{name}_arm{s_}", [(sh, 0.04, 0.04), (el, 0.038, 0.038), (wr + (wr - el).normalized() * 0.01, 0.034, 0.032)], sleeve)
        hand(f"{name}_hand{s_}", wr, fwd, across if not mirror else -across, sk, curl=curl, spread=spread)
        if arms == "stick" and s_ == -1:
            top = wr + Vector((0, -0.075, -0.01))
            A.seg(name + "_stick", top + Vector((0, 0, 0.04)), Vector((top.x + 0.01, top.y - 0.05, 0.0)), 0.0105, 0.0095, A.toon("line", "ink3"))
            A.seg(name + "_stickcap", Vector((top.x, top.y, 0.0)) + Vector((0.01, -0.05, 0.0)), Vector((top.x + 0.01, top.y - 0.05, 0.03)), 0.013, 0.012, A.toon("ink2", "ink"))
    if arms == "phone" and phone == "smart":
        ph_o = A.box(name + "_phone", (0.072, 0.009, 0.15), ph, A.toon("ink", "ink"))
        ph_o.rotation_euler = (math.radians(-62), 0, 0)
        scr = A.box(name + "_screen", (0.062, 0.002, 0.13), ph + Vector((0, -0.006, 0.003)), A.flat("sunWash"), ink=False)
        scr.rotation_euler = (math.radians(-62), 0, 0)
    elif arms == "phone":  # a basic keypad phone
        tilt = (math.radians(-55), 0, 0)
        body = A.box(name + "_phone", (0.05, 0.017, 0.112), ph, A.toon("#3a3632", "ink"))
        body.rotation_euler = tilt
        rot = body.matrix_world.to_3x3() if False else None
        from mathutils import Euler
        R = Euler(tilt).to_matrix()

        def on(dx, dz):
            return ph + R @ Vector((dx, -0.0095, dz))
        A.box(name + "_screen", (0.036, 0.002, 0.03), on(0, 0.03), A.flat("sunWash"), rot=tilt, ink=False)
        for r_ in range(4):
            for c_ in range(3):
                A.box(f"{name}_key{r_}{c_}", (0.01, 0.002, 0.007), on((c_ - 1) * 0.013, -0.004 - r_ * 0.011), A.toon("paper2", "fill"), rot=tilt, ink=False)
    sandals(name + "_sandals", sandal, at=(0.075, -0.1 if gown_shape == "gown" else -0.04), toes=A.shade(skin, 0.92))
    if scarf:
        scarf_drape(name + "_drape", scarf, neck=(0.0, 0.0, 1.5))
    if cover and cover[1] == "print":
        cover = (cover[0], gm)
    h = head(name + "_h", skin=skin, scarf=scarf, cover=cover, beard=beard, specs=specs, studs=studs, **({"lips": lips} if lips else {}))
    h.location = (0, -0.01, 1.585)
    h.rotation_euler = (math.radians(look[0]), 0, math.radians(look[1]))
    root = g.done(loc, yaw)
    root.scale = (height, height, height)
    return root


# the fixed cast (same face every time a character appears)
CAST = {
    "amina": dict(skin="#82543a", gown="#5e5048", scarf="#ece4d4", vest="sun", arms="phone", look=(17, 6), sandal="#4a3a2e"),
    "musa": dict(skin="#6b4630", gown="#efe9dd", gown_shape="kaftan", cover=("cap", "#3d4a3a"), beard=True, embroid="sunStrong",
                 arms="down", lips="#4e3022", height=1.04, sandal="#3b2f26"),
    "mama_ngozi": dict(skin="#7a4d33", gown_print=("#c98f2e", "#45413a", "#f2e6cc", 11.0), cover=("wrap", "print"), specs=True,
                       studs=True, arms="stick", height=0.95, sandal="#5a4636"),
    "tunde": dict(skin="#8f5e3f", gown="#8a8172", gown_shape="kaftan", cover=("hair", "#1c1410"), bag="ink2", arms="down",
                  lips="#5c3a2a", sandal="#2e2620"),
    "ifeoma": dict(skin="#7d5136", gown="#e3d8c4", cover=("puff", "#1c1410"), studs=True, arms="desk", lips="#663a2a",
                   sandal="#3b2f26"),
    "emeka": dict(skin="#74492f", gown="#d9cfbc", gown_shape="kaftan", cover=("hair", "#6e6a62"), vest="ink3", specs=True,
                  arms="down", lips="#553424", look=(6, 0), height=1.02),
}


def cast(key, loc, yaw, **over):
    c = dict(CAST[key])
    c.update(over)
    return person(key, loc=loc, yaw=yaw, **c)


def facing(frm, to):
    """Yaw (degrees) that turns a figure at frm to face the point to."""
    return math.degrees(math.atan2(to[0] - frm[0], -(to[1] - frm[1])))


def full():
    A.world_paper()
    keys = ["amina", "musa", "mama_ngozi", "tunde", "emeka"]
    for i, key in enumerate(keys):
        x = (i - 2) * 0.82
        A.pool("pool" + key, (x, 0), 0.38, 0.28)
        cast(key, (x, 0, 0), -24)
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    A.camera((0, -12, 3.0), (0, 0, 0.9), ortho=4.4)
    A.ink_setup(sil_px=max(1.2, A.WIDTH / 1100), crease_ratio=0.5)
    A.render()


def closeup():
    """Hands, print and embroidery up close, to check the detail holds."""
    A.world_paper()
    cast("mama_ngozi", (-0.42, 0, 0), -20)
    cast("musa", (0.42, 0, 0), -30)
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    A.camera((0, -12, 2.4), (0, 0, 1.15), ortho=1.25)
    A.ink_setup(sil_px=max(1.2, A.WIDTH / 1000), crease_ratio=0.5)
    A.render()


# ---------- motion: seamless 4-second loops (96 frames at 24 fps) ----------
ANIM = len(A.args) > 4 and A.args[4] == "anim"
LOOP = 96


def wave(f, cycles=1.0, phase=0.0):
    """A sine that repeats exactly over the loop, so the last frame meets the first."""
    return math.sin(2 * math.pi * (cycles * (f - 1) / LOOP + phase))


def ease_loop(f, keys):
    """Smoothly interpolated value through [(frame, value)] keys that wrap around the loop."""
    keys = sorted(keys)
    ext = [(k - LOOP, v) for k, v in keys] + keys + [(k + LOOP, v) for k, v in keys]
    for (k0, v0), (k1, v1) in zip(ext, ext[1:]):
        if k0 <= f <= k1:
            t = (f - k0) / max(1e-6, k1 - k0)
            t = t * t * (3 - 2 * t)
            return v0 + (v1 - v0) * t
    return keys[0][1]


def obj(name):
    return bpy.data.objects.get(name)


def parts(prefix):
    return [o for o in bpy.data.objects if o.name.startswith(prefix)]


def key_each_frame(o, path, fn):
    """Sets o.<path> from fn(frame) on every frame of the loop."""
    if o is None:
        return
    for f in range(1, LOOP + 1):
        val = fn(f)
        setattr(o, path, val)
        o.keyframe_insert(path, frame=f)


def body_idle(name, sway=0.6, breath=0.004, phase=0.0):
    """Weight shifting from foot to foot and breathing: the whole figure, pivoting at the feet."""
    root = obj(name + "_root")
    if root is None:
        return
    rot = tuple(root.rotation_euler)
    sc = tuple(root.scale)
    key_each_frame(root, "rotation_euler", lambda f: (rot[0], rot[1] + math.radians(sway) * wave(f, 1, phase), rot[2]))
    key_each_frame(root, "scale", lambda f: (sc[0], sc[1], sc[2] * (1 + breath * wave(f, 2, phase + 0.1))))


def head_track(name, keys_pitch, keys_turn):
    """Head pitch and turn (degrees, added to the pose) through looping keys [(frame, deg)]."""
    h = obj(name + "_h_head")
    if h is None:
        return
    base = tuple(h.rotation_euler)
    key_each_frame(h, "rotation_euler", lambda f: (base[0] + math.radians(ease_loop(f, keys_pitch)), base[1],
                                                   base[2] + math.radians(ease_loop(f, keys_turn))))


def blink(name, frames=(30, 77)):
    """Eyes close for two frames at each blink."""
    for s_ in (-1, 1):
        for part in ("eye", "iris", "glint"):
            o = obj(f"{name}_h_{part}{s_}")
            if o is None:
                continue
            base = tuple(o.scale)

            def fn(f, base=base):
                shut = any(f in (b, b + 1) for b in frames)
                half = any(f in (b - 1, b + 2) for b in frames)
                k = 0.08 if shut else 0.55 if half else 1.0
                return (base[0], base[1], base[2] * k)
            key_each_frame(o, "scale", fn)


def hands_move(name, fn_left, fn_right, extra=()):
    """Offsets (metres, figure space) for each hand, its fingers, and anything held (phone, keys)."""
    for s_, fn in ((-1, fn_right), (1, fn_left)):
        for o in parts(f"{name}_hand{s_}"):
            base = tuple(o.location)
            key_each_frame(o, "location", lambda f, base=base, fn=fn: tuple(b + d for b, d in zip(base, fn(f))))
    for prefix in extra:
        for o in parts(prefix):
            base = tuple(o.location)
            key_each_frame(o, "location", lambda f, base=base: tuple(b + (dl + dr) / 2 for b, dl, dr in zip(base, fn_left(f), fn_right(f))))


def tapping(name, rate=6):
    """Typing on a phone: the right thumb side taps, the left hand steadies it."""
    hands_move(name,
               lambda f: (0.0, 0.0, 0.0015 * wave(f, 1)),
               lambda f: (0.0, -0.002 * max(0.0, wave(f, rate)), 0.003 * max(0.0, wave(f, rate))),
               extra=(f"{name}_phone", f"{name}_screen", f"{name}_key"))


def typing(name):
    hands_move(name,
               lambda f: (0.0, 0.0, 0.004 * max(0.0, wave(f, 7))),
               lambda f: (0.0, 0.0, 0.004 * max(0.0, wave(f, 7, 0.5))))


def trees_sway():
    for o in bpy.data.objects:
        if o.name.endswith("_root") and (o.name.startswith("palm") or o.name.startswith("neem")):
            base = tuple(o.rotation_euler)
            ph = (hash(o.name) % 100) / 100.0
            key_each_frame(o, "rotation_euler", lambda f, base=base, ph=ph: (base[0] + math.radians(0.7) * wave(f, 1, ph),
                                                                             base[1] + math.radians(0.5) * wave(f, 1, ph + 0.25), base[2]))


def finish():
    """A still for the page and the reduced-motion fallback, or the frames of the loop."""
    if not ANIM:
        A.render()
        return
    sc = A.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        if e in engines:
            sc.render.engine = e
            break
    try:
        sc.eevee.taa_render_samples = 16
        sc.eevee.shadow_pool_size = "1024"
    except Exception:
        pass
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = False  # the world paints the paper behind everything
    sc.frame_start, sc.frame_end = 1, LOOP
    sc.frame_step = 2  # drawn "on twos": 48 pictures played at 12 per second, like hand-drawn animation
    sc.render.fps = 24
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = A.OUT
    bpy.ops.render.render(animation=True)
    print("RENDERED FRAMES", A.OUT)


def panel1():
    """How a report travels, panel 1: at the polling unit, 08:42. Amina reports the queue from beside it."""
    A.world_paper()
    A.polling_unit()
    cx, cy = A.CANOPY
    A.canopy("canopy", (cx, cy, 0), -5, w=5.6, d=4.0)
    A.polling_table("table", (cx + 1.8, cy - 0.3, 0), -90, w=2.0)
    A.plastic_chair("chair1", (cx + 2.55, cy + 0.5, 0), 85)
    A.cubicle("cubicle", (cx + 1.2, cy + 1.7, 0), -10)
    # the officer faces the queue across the table
    cast("emeka", (cx + 2.35, cy - 0.35, 0), -90)
    # the queue runs across the view towards the table, everyone glancing ahead
    ahead = (cx + 3.4, cy - 1.6)
    for key, pt in zip(("musa", "mama_ngozi", "tunde"), [(cx + 1.05, cy - 0.55), (cx + 0.2, cy - 0.85), (cx - 0.65, cy - 1.15)]):
        cast(key, (pt[0], pt[1], 0), facing(pt, ahead), look=(3, 0))
    # Amina in the foreground, reporting it
    am = (cx - 1.2, cy - 2.35)
    cast("amina", (am[0], am[1], 0), facing(am, (cx + 1.6, cy - 8.0)))
    A.sun_light((0.6, 0.55, -0.58), energy=4.0)
    cam = A.camera((cx - 0.8, cy - 6.5, 1.8), (cx + 0.3, cy - 0.85, 1.12), lens=38)
    A.sun_disc(cam, 0.86, 0.9, frac=0.028, halo=3.6)
    A.ink_setup()
    if ANIM:
        body_idle("amina", 0.5)
        head_track("amina", [(1, 0), (34, 0), (46, -14), (64, -14), (76, 0)], [(1, 0), (34, 0), (46, 16), (64, 16), (76, 0)])
        tapping("amina")
        for i, key in enumerate(("musa", "mama_ngozi", "tunde", "emeka")):
            body_idle(key, 0.7, phase=0.2 * (i + 1))
            blink(key, frames=(12 + 17 * i, 60 + 9 * i))
        head_track("musa", [(1, 0)], [(1, 0), (20, 0), (30, -12), (52, -12), (62, 0)])
        head_track("tunde", [(1, 0), (40, 0), (50, 8), (70, 8), (80, 0)], [(1, 0), (40, 0), (50, -10), (70, -10), (80, 0)])
        head_track("emeka", [(1, 0), (55, 0), (63, 6), (80, 6), (88, 0)], [(1, 0)])
        blink("amina", frames=(22, 70))
    finish()


def room(name, w=7.0, d=5.0, h=3.0, window=True):
    """A plain office room: floor, back and left walls, skirting, a window with louvres."""
    wall = A.toon("wall", A.shade(A.C("wall"), 0.86))
    floor = A.toon("ground", "rule")
    A.box(name + "_floor", (w, d, 0.05), (0, d / 2 - 1.0, -0.025), floor, ink=False)
    A.box(name + "_back", (w, 0.1, h), (0, d - 1.0, h / 2), wall)
    A.box(name + "_left", (0.1, d, h), (-w / 2, d / 2 - 1.0, h / 2), wall)
    A.box(name + "_skirt", (w, 0.12, 0.12), (0, d - 1.06, 0.06), A.toon("fill", "line"))
    if window:
        A.box(name + "_win", (0.06, 1.4, 1.2), (-w / 2 + 0.06, 1.2, 1.6), A.toon("ballot", A.shade(A.C("ballot"), 0.84)))
        for i in range(7):
            A.box(f"{name}_louvre{i}", (0.08, 1.4, 0.03), (-w / 2 + 0.09, 1.2, 1.06 + i * 0.18), A.toon("fill", "line"))


def panel2():
    """Panel 2, no signal: the report waits on the phone; the mast in the distance is quiet."""
    A.world_paper()
    A.polling_unit()
    A.mast("mast", (-10.0, 24.0, 0), h=9.0)
    ghost = A.toon("rule", A.shade(A.C("rule"), 0.95))
    for o in list(bpy.data.objects):  # the mast is faded and unlined: no signal
        if o.name.startswith("mast") and o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(ghost)
            A._link(o, False)
    am = (-3.2, -4.6)
    cast("amina", (am[0], am[1], 0), facing(am, (-4.0, -12.0)), look=(19, 4))
    cam = A.camera((-2.0, -8.4, 1.45), (-4.6, 4.0, 2.3), lens=36)
    A.sun_light((0.6, 0.55, -0.58), energy=4.0)
    A.sun_disc(cam, 0.82, 0.86, frac=0.026, halo=3.6)
    A.ink_setup()
    if ANIM:
        body_idle("amina", 0.6)
        head_track("amina", [(1, 0), (28, 0), (42, -20), (62, -20), (76, 0)], [(1, 0), (28, 0), (42, -14), (62, -14), (76, 0)])
        tapping("amina", rate=5)
        blink("amina", frames=(18, 66))
        trees_sway()
    finish()


def panel3():
    """Panel 3, a basic phone: Mama Ngozi sends her report by USSD in the shade of the neem."""
    A.world_paper()
    A.polling_unit()
    nx, ny = 12.0, 7.6  # the neem's trunk
    mn = (nx - 1.2, ny - 1.6)
    cast("mama_ngozi", (mn[0], mn[1], 0), facing(mn, (nx - 3.0, ny - 8.0)), arms="phone", phone="feature", look=(18, 4))
    A.seg("stick_leaning", (nx - 0.3, ny - 0.5, 0.0), (nx - 0.12, ny - 0.3, 0.95), 0.011, 0.01, A.toon("line", "ink3"))
    tp = (mn[0] - 0.75, mn[1] - 0.15)
    cast("tunde", (tp[0], tp[1], 0), facing(tp, (mn[0], mn[1] - 0.4)), arms="down", look=(14, 0))
    cam = A.camera((mn[0] - 1.6, mn[1] - 4.4, 1.5), (mn[0] - 0.2, mn[1] + 0.2, 1.25), lens=38)
    A.sun_light((0.6, 0.55, -0.58), energy=4.0)
    A.ink_setup()
    if ANIM:
        body_idle("mama_ngozi", 0.5)
        tapping("mama_ngozi", rate=8)
        head_track("mama_ngozi", [(1, 0), (44, 0), (52, -5), (60, 0)], [(1, 0)])
        blink("mama_ngozi", frames=(26, 74))
        body_idle("tunde", 0.7, phase=0.4)
        head_track("tunde", [(1, 0), (30, 0), (40, 6), (66, 6), (76, 0)], [(1, 0), (30, 0), (40, 10), (66, 10), (76, 0)])
        blink("tunde", frames=(14, 58))
        trees_sway()
    finish()


def panel4():
    """Panel 4, privacy: close on Amina as she checks the report before it is sent."""
    A.world_paper()
    A.polling_unit()
    cx, cy = A.CANOPY
    A.canopy("canopy", (cx, cy, 0), -5, w=5.6, d=4.0)
    A.polling_table("table", (cx + 1.8, cy - 0.3, 0), -90, w=2.0)
    am = (cx - 1.2, cy - 2.35)
    yaw = facing(am, (cx + 1.6, cy - 8.0))
    cast("amina", (am[0], am[1], 0), yaw)
    # the phone's world position, to frame it from behind her right shoulder
    root = bpy.data.objects["amina_root"]
    bpy.context.view_layer.update()
    phone = root.matrix_world @ Vector((0.02, -0.21, 1.13))
    eye = root.matrix_world @ Vector((0.4, -1.75, 1.5))
    look_at = root.matrix_world @ Vector((0.0, -0.08, 1.33))
    A.camera(tuple(eye), tuple(look_at), lens=44)
    A.sun_light((0.6, 0.55, -0.58), energy=4.0)
    A.ink_setup(sil_px=max(1.6, A.WIDTH / 800))
    if ANIM:
        body_idle("amina", 0.35, breath=0.005)
        head_track("amina", [(1, 0), (40, 0), (52, -13), (70, -13), (82, 0)], [(1, 0), (40, 0), (52, -5), (70, -5), (82, 0)])
        tapping("amina", rate=6)
        blink("amina", frames=(20, 60, 88))
    finish()


def panel5():
    """Panel 5, the situation room: Ifeoma reviews the report; the suggestion waits for her decision."""
    A.world_paper()
    room("room", w=8.0, d=5.5)
    A.desk_scene("desk", (0.0, 0.6, 0), 0)
    A.plastic_chair("chair_rev", (0.05, 1.42, 0), 0, colour="ink3")
    cast("ifeoma", (0.05, 1.0, -0.42), 0, arms="desk", look=(16, 0))
    A.results_board("board", (1.3, 3.9, 0), 0)
    cast("emeka", (2.2, 2.9, 0), facing((2.2, 2.9), (1.0, 3.9)), vest=None, gown="#4e4a44", look=(-2, 0))
    A.desk_scene("desk2", (-2.4, 2.6, 0), 0)
    A.camera((-1.5, -3.0, 1.75), (0.25, 1.4, 1.2), lens=36)
    A.sun_light((0.45, 0.75, -0.6), energy=4.0)
    A.ink_setup()
    if ANIM:
        typing("ifeoma")
        head_track("ifeoma", [(1, 0), (50, 0), (60, -9), (74, -9), (84, 0)], [(1, 0), (50, 0), (60, 6), (74, 6), (84, 0)])
        blink("ifeoma", frames=(24, 80))
        body_idle("emeka", 0.6, phase=0.3)
        head_track("emeka", [(1, 0)], [(1, 0), (30, 0), (42, -25), (60, -25), (72, 0)])
        blink("emeka", frames=(16, 66))
    finish()


def panel6():
    """Panel 6, the public page, early evening: Tunde checks the reviewed numbers; Musa reads over his shoulder."""
    A.MOOD["warm"] = 0.12
    A.world_paper("paper2")
    A.polling_unit(lamps_lit=True)
    tx, ty = 2.6, -3.4
    cast("tunde", (tx, ty, 0), facing((tx, ty), (tx - 2.0, ty - 8.0)), arms="phone", look=(18, 2))
    cast("musa", (tx + 0.55, ty + 0.35, 0), facing((tx + 0.55, ty + 0.35), (tx + 0.05, ty - 0.2)), look=(22, 0))
    cam = A.camera((tx - 1.3, ty - 3.6, 1.5), (tx + 0.4, ty + 1.2, 1.3), lens=36)
    A.sun_light((-0.75, 0.45, -0.25), energy=3.6)
    A.sun_disc(cam, 0.12, 0.62, frac=0.035, halo=4.0)
    A.ink_setup()
    if ANIM:
        body_idle("tunde", 0.5)
        tapping("tunde", rate=3)
        blink("tunde", frames=(20, 68))
        body_idle("musa", 0.6, phase=0.35)
        head_track("musa", [(1, 0), (24, 0), (32, 7), (40, 0), (48, 7), (56, 0)], [(1, 0)])
        blink("musa", frames=(36, 84))
        trees_sway()
    finish()



def portrait(yaws=(-28,)):
    A.world_paper()
    n = len(yaws)
    for i, yaw in enumerate(yaws):
        h = head(f"amina{i}", skin="#82543a", scarf="#ece4d4")
        h.location = ((i - (n - 1) / 2) * 0.26, 0, 0)
        h.rotation_euler = (0, 0, math.radians(yaw))
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    A.camera((0, -2.2, 0.05), (0, 0, 0.0), ortho=0.36 * max(1, n * 0.75))
    A.ink_setup(sil_px=max(1.2, A.WIDTH / 900), crease_ratio=0.5)
    A.render()


if SHOT == "portrait":
    portrait((-32,))
elif SHOT == "turn":
    portrait((0, -30, -60, -90))
elif SHOT == "full":
    full()
elif SHOT == "panel1":
    panel1()
elif SHOT == "closeup":
    closeup()
elif SHOT == "panel2":
    panel2()
elif SHOT == "panel3":
    panel3()
elif SHOT == "panel4":
    panel4()
elif SHOT == "panel5":
    panel5()
elif SHOT == "panel6":
    panel6()
