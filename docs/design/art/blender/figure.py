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
        r.color_ramp.elements[1].position = 0.22
        r.color_ramp.elements[1].color = A.srgb(col)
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
    mat = A.toon(colour, A.shade(colour, 0.8))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0)
    line = {"hair": 0.28, "wrap": 0.3, "cap": 0.42}[kind]
    gone = [v for v in bm.verts if v.co.z < line - 0.55 * max(0.0, v.co.y) - (0.25 if kind == "hair" and v.co.y > 0.3 else 0.0)]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    grow = {"hair": 1.04, "wrap": 1.18, "cap": 1.06}[kind]
    for v in bm.verts:
        x, y, z = v.co
        top = 1.0 + (0.6 if kind == "wrap" else 0.22 if kind == "cap" else 0.0) * smooth(0.5, 1.0, z)
        v.co = Vector((x * HEAD["w"] * grow, y * HEAD["d"] * grow, z * HEAD["h"] * grow * top))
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
    if kind == "wrap":  # the knot at the back
        parts.append(A.sphere(name + "_knot", 0.03, (0.02, HEAD["d"] * 0.9, HEAD["h"] * 0.75), mat, scale=(1.2, 0.8, 0.9), segments=14))
    return parts


def head(name, skin="#7a4f31", lips="#6a3a2a", f=None, scarf=None, cover=None, beard=False):
    f = dict(nose=0.2, alae=0.08, lips=0.06) | (f or {})
    sk = A.toon(skin, A.shade(skin, 0.8))
    root = A.empty(name + "_head")
    parts = [head_mesh(name + "_skull", skin_material(skin, lips), f)] + eyes(name, f, sk) + mouth(name, f, lips) + ears(name, sk)
    if scarf:
        parts += hijab(name + "_hijab", scarf, f)
    if cover:
        parts += head_cover(name + "_cover", cover[1], cover[0])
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
def loft(name, rings, mat, around=64, power=2.2, cap_top=False, ink=True, subsurf=1):
    """A closed tube through elliptical rings [(z, rx, ry, dy)], superellipse cross-section."""
    verts, faces = [], []
    for z, rx, ry, dy in rings:
        for i in range(around):
            a = 2 * math.pi * i / around
            c, sn = math.cos(a), math.sin(a)
            x = rx * math.copysign(abs(c) ** (2 / power), c)
            y = ry * math.copysign(abs(sn) ** (2 / power), sn) + dy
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


def scarf_drape(name, colour, neck=(0.0, 0.0, 1.5)):
    """The part of the scarf that falls over the shoulders: built in body space so it stays put when the head turns."""
    mat = A.toon(colour)
    nx, ny, nz = neck
    rings = [(nz + 0.03, 0.07, 0.068, ny - 0.008), (nz - 0.02, 0.118, 0.095, ny), (nz - 0.065, 0.175, 0.115, ny),
             (nz - 0.105, 0.195, 0.124, ny), (nz - 0.13, 0.198, 0.126, ny)]
    o = loft(name, rings, mat, power=2.1)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for v in bm.verts:
        if v.co.z < nz - 0.13:
            front = max(0.0, -(v.co.y - ny) / 0.133)
            v.co.z -= 0.13 * front ** 2.2
    bm.to_mesh(o.data)
    bm.free()
    return o


def person(name, skin="#82543a", gown="#5e5048", gown_shape="gown", vest=None, scarf=None, cover=None,
           beard=False, arms="phone", stick=False, loc=(0, 0, 0), yaw=0.0, look=(0, 0), height=1.0, lips=None):
    """One simple figure: a soft gown or kaftan, head wear, and one of three arm poses (phone, down, stick)."""
    g = A.Group(name)
    sk = A.toon(skin, A.shade(skin, 0.8))
    gm = A.toon(gown, A.shade(gown, 0.8))
    if gown_shape == "gown":  # long A-line dress, a hint of waist
        rings = [(1.455, 0.06, 0.055, 0.0), (1.42, 0.14, 0.09, 0.0), (1.37, 0.18, 0.1, 0.0), (1.28, 0.165, 0.112, -0.006),
                 (1.13, 0.135, 0.098, 0.0), (0.98, 0.16, 0.115, 0.004), (0.6, 0.19, 0.138, 0.006), (0.25, 0.215, 0.158, 0.0),
                 (0.04, 0.228, 0.17, -0.005)]
    else:  # kaftan to the shins, straight, broader shoulders; trousers below
        rings = [(1.47, 0.065, 0.06, 0.0), (1.44, 0.16, 0.1, 0.0), (1.39, 0.205, 0.112, 0.0), (1.25, 0.19, 0.122, -0.004),
                 (1.0, 0.18, 0.12, 0.0), (0.6, 0.195, 0.13, 0.0), (0.33, 0.205, 0.136, 0.0)]
        trousers = A.toon(A.shade(gown, 0.9), A.shade(gown, 0.72))
        for s_ in (-1, 1):
            A.seg(f"{name}_leg{s_}", (s_ * 0.075, 0, 0.36), (s_ * 0.08, -0.01, 0.06), 0.06, 0.05, trousers)
    loft(name + "_gown", rings, gm, power=2.4)
    if vest:  # observer tabard
        vr = [(1.405, 0.15, 0.1, 0.0), (1.37, 0.186, 0.108, 0.0), (1.28, 0.172, 0.12, -0.006), (1.13, 0.143, 0.106, 0.0), (1.02, 0.158, 0.116, 0.003)]
        loft(name + "_tabard", vr, A.toon(A.C(vest), A.C("sunStrong")), power=2.6)
        card_c = Vector((-0.06, -0.135, 1.2))
        A.box(name + "_card", (0.052, 0.003, 0.072), card_c, A.toon("paper", "fill"))
        A.box(name + "_cardstripe", (0.052, 0.0035, 0.014), card_c + Vector((0, -0.0005, 0.026)), A.toon("ink2", "ink"), ink=False)
        for s_ in (-1, 1):
            A.seg(f"{name}_lanyard{s_}", (s_ * 0.045, -0.08, 1.43), card_c + Vector((s_ * 0.012, 0, 0.036)), 0.0035, 0.0035, A.toon("ink2", "ink"), verts=6)
    A.seg(name + "_neck", (0, 0.0, 1.43), (0, 0.004, 1.5), 0.034, 0.032, sk)
    # arms
    ph = Vector((0.02, -0.21, 1.13))
    for s_ in (-1, 1):
        sh = Vector((s_ * (0.17 if gown_shape == "gown" else 0.19), 0.0, 1.375))
        if arms == "phone" or (arms == "stick" and s_ == 1 and False):
            el = Vector((s_ * 0.185, -0.05, 1.11))
            wr = ph + Vector((s_ * 0.05, 0.03, -0.035))
            hand_end = ph + Vector((s_ * 0.03, 0.0, 0.0))
        elif arms == "stick" and s_ == -1:  # right hand rests on the walking stick
            el = Vector((s_ * 0.24, -0.04, 1.12))
            wr = Vector((s_ * 0.27, -0.16, 0.9))
            hand_end = wr + Vector((0, -0.03, -0.02))
        else:  # relaxed at the side
            el = Vector((s_ * 0.2, 0.02, 1.1))
            wr = Vector((s_ * 0.19, -0.05, 0.87))
            hand_end = wr + Vector((-s_ * 0.005, -0.012, -0.07))
        limb(f"{name}_arm{s_}", [(sh, 0.046, 0.046), (el, 0.04, 0.04), (wr, 0.034, 0.032)], gm)
        limb(f"{name}_hand{s_}", [(wr, 0.02, 0.016), (hand_end, 0.024, 0.013), (hand_end + (hand_end - wr).normalized() * 0.025, 0.012, 0.009)], sk)
        if arms == "stick" and s_ == -1:
            A.seg(name + "_stick", hand_end + Vector((0, 0, 0.02)), Vector((hand_end.x + 0.01, hand_end.y - 0.04, 0.0)), 0.011, 0.01, A.toon("line", "ink3"))
    if arms == "phone":
        phone = A.box(name + "_phone", (0.072, 0.009, 0.15), ph, A.toon("ink", "ink"))
        phone.rotation_euler = (math.radians(-62), 0, 0)
        scr = A.box(name + "_screen", (0.062, 0.002, 0.13), ph + Vector((0, -0.006, 0.003)), A.flat("sunWash"), ink=False)
        scr.rotation_euler = (math.radians(-62), 0, 0)
    for s_ in (-1, 1):
        A.sphere(f"{name}_foot{s_}", 0.032, (s_ * 0.075, -0.1 if gown_shape == "gown" else -0.045, 0.018), A.toon("line", "ink3"), scale=(0.8, 1.5, 0.5), segments=16)
    if scarf:
        scarf_drape(name + "_drape", scarf, neck=(0.0, 0.0, 1.5))
    h = head(name + "_h", skin=skin, scarf=scarf, cover=cover, beard=beard, **({"lips": lips} if lips else {}))
    h.location = (0, -0.01, 1.585)
    h.rotation_euler = (math.radians(look[0]), 0, math.radians(look[1]))
    root = g.done(loc, yaw)
    root.scale = (height, height, height)
    return root


# the fixed cast (same face every time a character appears)
CAST = {
    "amina": dict(skin="#82543a", gown="#5e5048", scarf="#ece4d4", vest="sun", arms="phone", look=(17, 6)),
    "musa": dict(skin="#6b4630", gown="#efe9dd", gown_shape="kaftan", cover=("cap", "#3d4a3a"), beard=True, arms="down",
                 lips="#4e3022", height=1.04),
    "mama_ngozi": dict(skin="#7a4d33", gown="#c98f2e", scarf=None, cover=("wrap", "#45413a"), arms="stick", height=0.95),
    "tunde": dict(skin="#8f5e3f", gown="#8a8172", gown_shape="kaftan", cover=("hair", "#1c1410"), arms="down", lips="#5c3a2a"),
}


def cast(key, loc, yaw, **over):
    c = dict(CAST[key])
    c.update(over)
    return person(key, loc=loc, yaw=yaw, **c)


def full():
    A.world_paper()
    for i, key in enumerate(CAST):
        x = (i - 1.5) * 0.85
        A.pool("pool" + key, (x, 0), 0.38, 0.28)
        cast(key, (x, 0, 0), -24)
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    A.camera((0, -12, 3.0), (0, 0, 0.9), ortho=3.9)
    A.ink_setup(sil_px=max(1.2, A.WIDTH / 1100), crease_ratio=0.5)
    A.render()


def panel1():
    """How a report travels, panel 1: at the polling unit, 08:42. Amina reports the queue from beside it."""
    A.world_paper()
    A.pool("ground", (-0.2, 0.4), 3.6, 1.9)
    A.polling_table("table", (1.25, 1.75, 0), -12, w=2.0)
    A.plastic_chair("chair", (0.95, 2.45, 0), 168)
    A.cubicle("screen", (2.75, 2.75, 0), -30)
    # the queue, a diagonal line moving towards the table
    cast("musa", (-0.15, 1.0, 0), 48, look=(3, -6))
    cast("mama_ngozi", (-0.95, 0.45, 0), 50, look=(2, -10))
    cast("tunde", (-1.75, -0.1, 0), 52, look=(0, -14))
    # Amina at the front, reporting on her phone
    cast("amina", (1.45, -0.85, 0), -36)
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    A.camera((-2.6, -10, 3.5), (0.3, 0.5, 0.85), ortho=4.9)
    A.ink_setup(sil_px=max(1.2, A.WIDTH / 1100), crease_ratio=0.5)
    A.render()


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
