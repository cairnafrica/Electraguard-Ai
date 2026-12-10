"""ElectraGuard "One polling day, across Nigeria": twenty peoples in everyday polling-day dress.

    blender -b -P nigeria_cast.py -- <out_dir> <width> <height> <shot> [only]

shot: nig-each  (one transparent PNG per person, <out_dir>/<key>.png)
      nig-sheet (every person in one contact sheet, <out_dir>/sheet.png)
only: comma-separated keys, to render just those people

Built on the same sculpted cast as figure.py (head, hands, toon shading, Freestyle ink), so the
new people sit beside the existing hero art. Dress follows the research dossier: read-in-full
facts where the sources have them, plain everyday clothes where they do not. Nothing from the
do-not-depict list (masquerades, chieftaincy regalia, initiation or funeral cloth, party or
movement colours, facial marks) is modelled.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eg_art as A  # noqa: E402
import figure as F  # noqa: E402  (unknown shot: builds nothing)

OUT_DIR = A.OUT
ONLY = set(A.args[4].split(",")) if len(A.args) > 4 and A.args[4] not in ("probe", "svg") else None

# ---------- cloth ----------
INDIGO, WHITE, CREAM, INK, INK2, SAND = "#2f3a52", "#efe9dd", "#e3d8c4", "#2a2622", "#45413a", "#c98f2e"
BRICK, WINE, MOSS, DENIM, STONE = "#8c4a3a", "#5a2f3a", "#4f5a45", "#3f4a5e", "#8a8172"


def woven(base, a, b=None, kind="stripe", scale=14.0, width=0.28):
    """Woven cloth, cel shaded: stripes (aso oke, a'nger, George borders) or a madras-style check."""
    key = ("woven", base, a, b, kind, scale, width)
    if key in A._materials:
        return A._materials[key]
    m = bpy.data.materials.new(f"woven_{kind}_{base}")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs[0], to_rgb.inputs[0])

    def shaded(col):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.interpolation = "CONSTANT"
        r.color_ramp.elements[0].color = A.srgb(A.shade(col, 0.8))
        r.color_ramp.elements[1].position = 0.2
        r.color_ramp.elements[1].color = A.srgb(col)
        nt.links.new(to_rgb.outputs[0], r.inputs[0])
        return r.outputs[0]

    tc = nt.nodes.new("ShaderNodeTexCoord")

    def bands(axis, sc, w):
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = sc
        nt.links.new(sep.outputs[axis], mul.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath")
        fr.operation = "FRACT"
        nt.links.new(mul.outputs[0], fr.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = w
        nt.links.new(fr.outputs[0], lt.inputs[0])
        return lt.outputs[0], fr.outputs[0]

    def mix(fac, ca, cb):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(fac, mx.inputs["Factor"])
        nt.links.new(ca, mx.inputs["A"])
        nt.links.new(cb, mx.inputs["B"])
        return mx.outputs["Result"]

    c_base, c_a = shaded(base), shaded(a)
    if kind == "stripe":  # vertical warp stripes, with a fine second thread
        main, fr = bands("X", scale, width)
        col = mix(main, c_base, c_a)
        if b:
            thin = nt.nodes.new("ShaderNodeMath")
            thin.operation = "COMPARE"
            thin.inputs[1].default_value = 0.62
            thin.inputs[2].default_value = 0.035
            nt.links.new(fr, thin.inputs[0])
            col = mix(thin.outputs[0], col, shaded(b))
    elif kind == "band":  # horizontal bands (a head-tie or a'nger worn across)
        main, _ = bands("Z", scale, width)
        col = mix(main, c_base, c_a)
        if b:
            fine, _ = bands("Z", scale * 3, 0.12)
            col = mix(fine, col, shaded(b))
    else:  # check: two band sets crossing, a darker cell where they meet, a fine dark line
        x, _ = bands("X", scale, width)
        z, _ = bands("Z", scale, width)
        both = nt.nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        nt.links.new(x, both.inputs[0])
        nt.links.new(z, both.inputs[1])
        either = nt.nodes.new("ShaderNodeMath")
        either.operation = "MAXIMUM"
        nt.links.new(x, either.inputs[0])
        nt.links.new(z, either.inputs[1])
        col = mix(either.outputs[0], c_base, c_a)
        col = mix(both.outputs[0], col, shaded(b or A.shade(a, 0.7)))
        line, _ = bands("X", scale * 2, 0.06)
        col = mix(line, col, shaded(INK2))
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, emit.inputs[0])
    nt.links.new(emit.outputs[0], out.inputs[0])
    A._materials[key] = m
    return m


def cloth(spec):
    """("plain", colour) | ("print", base, motif, accent[, scale]) | ("stripe"/"band"/"check", base, a[, b, scale, width])."""
    kind = spec[0]
    if kind == "plain":
        return A.toon(spec[1], A.shade(spec[1], 0.8))
    if kind == "print":
        return F.print_fabric(*spec[1:])
    base, a, *rest = spec[1:]
    b = rest[0] if rest else None
    scale = rest[1] if len(rest) > 1 else 14.0
    width = rest[2] if len(rest) > 2 else 0.28
    return woven(base, a, b, kind, scale, width)


# ---------- garments (rings: z, half-width, half-depth, forward offset) ----------
TOPS = {
    "blouse": [(1.455, 0.06, 0.055, 0.0), (1.42, 0.14, 0.09, 0.0), (1.37, 0.178, 0.1, 0.0), (1.28, 0.163, 0.11, -0.006),
               (1.14, 0.134, 0.097, 0.0), (1.03, 0.162, 0.112, 0.0), (0.95, 0.192, 0.128, 0.0)],
    "shirt": [(1.47, 0.065, 0.06, 0.0), (1.44, 0.16, 0.1, 0.0), (1.39, 0.2, 0.11, 0.0), (1.25, 0.185, 0.118, -0.004),
              (1.02, 0.172, 0.115, 0.0), (0.88, 0.176, 0.118, 0.0)],
    "tee": [(1.47, 0.07, 0.064, 0.0), (1.44, 0.16, 0.1, 0.0), (1.39, 0.198, 0.11, 0.0), (1.22, 0.18, 0.116, -0.004),
            (0.98, 0.17, 0.114, 0.0), (0.9, 0.172, 0.115, 0.0)],
    "riga": [(1.47, 0.066, 0.06, 0.0), (1.44, 0.19, 0.106, 0.0), (1.38, 0.255, 0.116, 0.0), (1.22, 0.245, 0.124, -0.004),
             (0.9, 0.255, 0.13, 0.0), (0.5, 0.285, 0.138, 0.0), (0.3, 0.3, 0.142, 0.0)],
    "kaftan": [(1.47, 0.065, 0.06, 0.0), (1.44, 0.16, 0.1, 0.0), (1.39, 0.205, 0.112, 0.0), (1.25, 0.19, 0.122, -0.004),
               (1.0, 0.18, 0.12, 0.0), (0.6, 0.195, 0.13, 0.0), (0.33, 0.205, 0.136, 0.0)],
    "dress": [(1.455, 0.06, 0.055, 0.0), (1.42, 0.14, 0.09, 0.0), (1.37, 0.178, 0.1, 0.0), (1.28, 0.163, 0.11, -0.006),
              (1.13, 0.133, 0.097, 0.0), (0.98, 0.158, 0.113, 0.004), (0.6, 0.19, 0.136, 0.006), (0.25, 0.214, 0.156, 0.0),
              (0.06, 0.224, 0.166, -0.005)],
    "abaya": [(1.455, 0.06, 0.055, 0.0), (1.42, 0.15, 0.092, 0.0), (1.37, 0.19, 0.104, 0.0), (1.2, 0.18, 0.116, -0.004),
              (0.9, 0.19, 0.126, 0.0), (0.4, 0.21, 0.146, 0.0), (0.04, 0.226, 0.164, -0.005)],
}
WRAPPER = [(1.07, 0.146, 0.106, 0.0), (0.92, 0.166, 0.12, 0.0), (0.55, 0.172, 0.126, 0.0), (0.15, 0.166, 0.122, 0.0), (0.035, 0.16, 0.116, 0.0)]
OUTER = [(1.055, 0.156, 0.116, 0.0), (0.92, 0.177, 0.13, 0.0), (0.66, 0.184, 0.136, 0.0), (0.52, 0.182, 0.135, 0.0)]
LONG = ("dress", "abaya")


def scaled(rings, w):
    return [(z, rx * w, ry * (1 + (w - 1) * 0.6), dy) for z, rx, ry, dy in rings]


def head_wear(name, kind, mat):
    """Head ties and caps over the sculpted head: gele, a tied head-tie, a hula cap, a folded fila."""
    if kind == "gele":
        return F.head_cover(name, mat, "wrap")
    if kind == "tie":  # kallabi, ichafu or a plain headscarf: the wrap shell, a knot instead of fans
        parts = F.head_cover(name, mat, "wrap")
        keep = []
        for o in parts:
            if "_fan" in o.name:
                bpy.data.objects.remove(o, do_unlink=True)
            else:
                keep.append(o)
        knot = A.sphere(name + "_front", 0.032, (0.035, -F.HEAD["d"] * 0.55, F.HEAD["h"] * 1.18), mat, scale=(1.3, 0.8, 0.9), segments=16)
        flap = A.sphere(name + "_flap", 0.026, (0.065, -F.HEAD["d"] * 0.4, F.HEAD["h"] * 1.24), mat, scale=(1.4, 0.5, 0.7), segments=14)
        flap.rotation_euler = (0, math.radians(-30), 0)
        for o in keep:
            o.scale = (1.0, 1.0, 0.86)
        return keep + [knot, flap]
    if kind in ("cap", "fila"):
        parts = F.head_cover(name, mat, "cap")
        for o in parts:
            if kind == "fila":
                o.scale = (1.0, 1.04, 1.22)
                o.rotation_euler = (math.radians(-6), math.radians(12), 0)
        return parts
    return []


def person(key, skin="#82543a", top="shirt", top_cloth=("plain", WHITE), lower=None, lower_cloth=None, outer=False,
           hair=("hair", "#1c1410"), wear=None, wear_cloth=None, hijab=None, beard=False, specs=False, studs=False,
           embroid=None, pose="down", extras=(), height=1.0, build=1.0, look=(4, 0), lips=None, sandal="#4a3a2e"):
    g = A.Group(key)
    sk = A.toon(skin, A.shade(skin, 0.8))
    tm = cloth(top_cloth)
    rings = scaled(TOPS[top], build)
    folds = (13, 0.035, 0.95) if top in LONG else (11, 0.03, 1.0) if top in ("riga", "kaftan") else None
    F.loft(key + "_top", rings, tm, power=2.4, folds=folds)
    trousers_cloth = None
    if lower == "wrapper":
        lm = cloth(lower_cloth or top_cloth)
        F.loft(key + "_wrapper", scaled(WRAPPER, build), lm, power=2.3, folds=(5, 0.018, 0.9))
        # the tuck where the wrapper is folded in at the waist
        A.seg(key + "_tuck", (0.05 * build, -0.118 * build, 1.06), (0.04 * build, -0.124 * build, 0.82), 0.004, 0.003, A.toon(A.shade(INK2, 1.0)), verts=6, ink=False)
        if outer:
            om = cloth(lower_cloth or top_cloth)
            F.loft(key + "_outer", scaled(OUTER, build), om, power=2.3, folds=(6, 0.02, 0.86))
    elif top not in LONG:
        trousers_cloth = lower_cloth or ("plain", A.shade(WHITE, 0.92) if top in ("riga", "kaftan") else INK2)
    if trousers_cloth:
        trm = cloth(trousers_cloth)
        top_z = rings[-1][0] + 0.06
        for s_ in (-1, 1):
            F.limb(f"{key}_leg{s_}", [(Vector((s_ * 0.078 * build, 0, top_z)), 0.07 * build, 0.064), (Vector((s_ * 0.08 * build, -0.005, 0.45)), 0.06, 0.057),
                                      (Vector((s_ * 0.08 * build, -0.01, 0.05)), 0.052, 0.05)], trm)
    if embroid:
        F.embroidery(key + "_emb", embroid, F.front_y(rings), z_top=1.43, z_bottom=1.1)
    A.seg(key + "_neck", (0, 0.0, 1.43), (0, 0.004, 1.5), 0.034, 0.032, sk)

    # arms
    wide = top == "riga"
    sleeve_r = 0.075 if wide else 0.042
    sh_x = (0.225 if wide else 0.172) * build
    for s_ in (-1, 1):
        sh = Vector((s_ * sh_x, 0.0, 1.37))
        held = None
        if pose == "card" and s_ == 1:  # holds the voter card at the chest
            el = Vector((s_ * (sh_x + 0.03), -0.06, 1.1))
            wr = Vector((0.07, -0.2, 1.16))
            fwd, across, curl, spread = Vector((-0.6, -0.4, 0.5)), Vector((0, 0, 1)), 0.75, 0.8
            held = "card"
        elif pose == "finger" and s_ == 1:  # raises the inked finger
            el = Vector((s_ * (sh_x + 0.09), -0.07, 1.22))
            wr = Vector((s_ * (sh_x + 0.06), -0.12, 1.47))
            fwd, across, curl, spread = Vector((0, -0.15, 1)), Vector((-1, 0, 0)), 0.12, 0.7
            held = "ink"
        elif "stick" in extras and s_ == -1:
            el = Vector((s_ * (sh_x + 0.07), -0.04, 1.12))
            wr = Vector((s_ * (sh_x + 0.1), -0.12, 0.92))
            fwd, across, curl, spread = Vector((0, -1, -0.15)), Vector((0, 0, 1)), 1.25, 0.8
            held = "stick"
        elif pose == "fold":  # arms folded against the morning cold
            el = Vector((s_ * (sh_x + 0.04), -0.08, 1.12))
            wr = Vector((-s_ * 0.09, -0.17, 1.2))
            fwd, across, curl, spread = Vector((-s_ * 1, -0.2, 0.1)), Vector((0, 0, 1)), 0.5, 0.9
        else:
            el = Vector((s_ * (sh_x + 0.03), 0.02, 1.1))
            wr = Vector((s_ * (sh_x + 0.02), -0.05, 0.875))
            fwd, across, curl, spread = Vector((-s_ * 0.05, -0.12, -1)), Vector((0, -1, 0)), 0.32, 0.9
        F.limb(f"{key}_arm{s_}", [(sh, sleeve_r, sleeve_r), (el, sleeve_r * 0.95, sleeve_r * 0.95), (wr + (wr - el).normalized() * 0.01, sleeve_r * 0.82, sleeve_r * 0.78)], tm)
        F.hand(f"{key}_hand{s_}", wr, fwd, across if s_ == -1 else -across, sk, curl=curl, spread=spread)
        if held == "card":
            A.box(key + "_card", (0.085, 0.004, 0.055), wr + Vector((-0.045, -0.035, 0.03)), A.toon("sun", "sunStrong"), rot=(math.radians(12), 0, math.radians(-14)))
        elif held == "ink":
            f_ = fwd.normalized()
            ac = (-across).normalized()
            tip = wr + f_ * 0.125 + ac * 0.016
            A.sphere(key + "_ink", 0.0075, tip, A.toon("#1c1714", "#100d0b"), segments=10, ink=False)
        elif held == "stick":
            top_ = wr + Vector((0, -0.075, -0.01))
            A.seg(key + "_stick", top_ + Vector((0, 0, 0.04)), Vector((top_.x + 0.01, top_.y - 0.05, 0.0)), 0.0105, 0.0095, A.toon("line", "ink3"))

    # extras
    if "anger" in extras:  # a striped a'nger cloth over the left shoulder
        am = woven(CREAM, INK, BRICK, "band", 22.0, 0.34)
        A.seg(key + "_anger_f", (-0.1 * build, -0.115, 1.43), (-0.13 * build, -0.13, 0.86), 0.05, 0.05, am, sx=1.0, sy=0.18, verts=16)
        A.seg(key + "_anger_b", (-0.1 * build, 0.105, 1.43), (-0.12 * build, 0.12, 0.98), 0.05, 0.05, am, sx=1.0, sy=0.18, verts=16)
    if "shawl" in extras:  # gyale over the shoulders
        F.scarf_drape(key + "_gyale", wear_cloth[1] if wear_cloth and wear_cloth[0] == "plain" else CREAM, neck=(0.0, 0.0, 1.5))
    if "netbag" in extras:
        strap = A.toon(STONE, A.shade(STONE, 0.75))
        A.seg(key + "_strap", (0.12, -0.11, 1.4), (-0.17, -0.13, 1.0), 0.007, 0.007, strap, verts=8)
        net = A.toon("#b9ad96", "#8f8574")
        bag = A.sphere(key + "_net", 0.09, (-0.2 * build - 0.02, -0.06, 0.92), net, scale=(0.6, 0.9, 1.1), segments=10)
        bag.modifiers.new("net", "WIREFRAME").thickness = 0.006
    if "baby" in extras:  # a baby tied on the mother's back
        bm = cloth(lower_cloth or top_cloth)
        A.sphere(key + "_babywrap", 0.13, (0.0, 0.17, 1.12), bm, scale=(1.05, 0.65, 1.25), segments=24)
        A.sphere(key + "_babyhead", 0.062, (0.07, 0.2, 1.34), sk, segments=20)
        A.sphere(key + "_babyhair", 0.06, (0.07, 0.212, 1.36), A.toon("#1c1410", "#120d0a"), scale=(1.02, 0.9, 0.7), segments=16)

    F.sandals(key + "_sandals", sandal, at=(0.075, -0.1 if top in LONG or lower == "wrapper" or top == "riga" else -0.04), toes=A.shade(skin, 0.92))
    if hijab:
        F.scarf_drape(key + "_drape", hijab, neck=(0.0, 0.0, 1.5))

    cover = hair if (hair and not wear and not hijab) else None
    h = F.head(key + "_h", skin=skin, scarf=hijab, cover=cover, beard=beard, specs=specs, studs=studs, **({"lips": lips} if lips else {}))
    if wear:
        wm = cloth(wear_cloth or ("plain", CREAM))
        for p in head_wear(key + "_wear", wear, wm):
            A.attach(p, h)
            p.matrix_parent_inverse.identity()
    h.location = (0, -0.01, 1.585)
    h.rotation_euler = (math.radians(look[0]), 0, math.radians(look[1]))
    root = g.done((0, 0, 0), 0)
    root.scale = (height, height, height)
    return root


S1, S2, S3, S4, S5 = "#82543a", "#6b4630", "#5a3a28", "#8f5e3f", "#74492f"
AS_OKE = ("stripe", CREAM, SAND, INK2, 26.0, 0.3)
GEORGE = ("print", WINE, "#efe2c8", SAND, 10.0)
MADRAS = ("check", "#efe6d6", BRICK, INDIGO, 9.0, 0.34)
IDOMA_TIE = ("band", BRICK, INK, None, 30.0, 0.45)
WAX1 = ("print", SAND, INK2, "#f2e6cc", 11.0)
WAX2 = ("print", MOSS, "#e9e0cc", SAND, 10.0)
WAX3 = ("print", INDIGO, "#e9e0cc", "#8fa0bf", 10.0)
WAX4 = ("print", BRICK, "#f2e6cc", INK2, 11.0)
LACE = ("print", "#f4efe5", "#d9cfbc", "#e8e1d3", 22.0)
VELVET = ("plain", WINE)

# key: (group, place, dress) are read by the page; spec builds the figure
CAST = {
    # 07:30 Kano and Maiduguri
    "hausa-m": dict(skin=S2, top="riga", top_cloth=("plain", WHITE), wear="cap", wear_cloth=("plain", "#efe9dd"), embroid=SAND, pose="card", height=1.03, build=1.04),
    "hausa-f": dict(skin=S1, top="blouse", top_cloth=WAX1, lower="wrapper", wear="tie", wear_cloth=WAX1, extras=("shawl",), pose="finger", height=0.95, build=0.96, studs=True),
    "fulani-f": dict(skin=S4, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=WAX3, wear="tie", wear_cloth=("plain", INDIGO), extras=("shawl",), height=0.97, build=0.94),
    "fulani-m": dict(skin=S1, top="riga", top_cloth=("plain", CREAM), wear="cap", wear_cloth=("plain", WHITE), hair=("hair", "#bdb6a8"), beard=True, extras=("stick",), height=0.99, build=0.92),
    "kanuri-f": dict(skin=S3, top="abaya", top_cloth=("plain", MOSS), hijab="#d9c9a8", pose="card", height=0.94, build=0.95),
    "kanuri-m": dict(skin=S3, top="riga", top_cloth=("plain", INDIGO), wear="cap", wear_cloth=("plain", WHITE), beard=True, height=1.01),
    # 08:10 Jos Plateau
    "berom-m": dict(skin=S2, top="shirt", top_cloth=("stripe", STONE, "#6e6a62", None, 60.0, 0.5), wear="cap", wear_cloth=("plain", INK2), pose="card", build=1.06),
    "berom-f": dict(skin=S3, top="blouse", top_cloth=("plain", MOSS), lower="wrapper", lower_cloth=WAX2, wear="tie", wear_cloth=("plain", MOSS), pose="fold", height=0.95),
    "berom-y": dict(skin=S1, top="shirt", top_cloth=("stripe", "#6e6a62", STONE, None, 60.0, 0.5), lower_cloth=("plain", DENIM), hair=("hair", "#1c1410"), pose="finger", height=1.02, build=0.95),
    # 08:45 Benue
    "tiv-m": dict(skin=S3, top="shirt", top_cloth=("plain", WHITE), lower_cloth=("plain", INK2), extras=("anger",), height=1.02, build=1.04),
    "tiv-f": dict(skin=S2, top="blouse", top_cloth=("band", CREAM, INK, None, 20.0, 0.2), lower="wrapper", lower_cloth=WAX4, wear="tie", wear_cloth=WAX4, pose="card", height=0.95),
    "idoma-y": dict(skin=S1, top="tee", top_cloth=("plain", "#d9cfbc"), lower_cloth=("plain", DENIM), hair=("hair", "#1c1410"), pose="finger", height=1.03, build=0.95),
    "idoma-f": dict(skin=S3, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=GEORGE, wear="tie", wear_cloth=IDOMA_TIE, height=0.96),
    "igala-m": dict(skin=S2, top="kaftan", top_cloth=("plain", WHITE), wear="cap", wear_cloth=("plain", WHITE), hair=("hair", "#bdb6a8"), beard=True, specs=True, pose="card"),
    "nupe-m": dict(skin=S1, top="riga", top_cloth=("plain", "#3d4a5a"), wear="cap", wear_cloth=("plain", INDIGO), build=1.04),
    "nupe-f": dict(skin=S2, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=WAX1, wear="tie", wear_cloth=("plain", SAND), extras=("baby",), height=0.95),
    # 09:20 Ibadan and Lagos
    "yoruba-f": dict(skin=S2, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=AS_OKE, wear="gele", wear_cloth=AS_OKE, pose="finger", height=0.96, studs=True),
    "yoruba-m": dict(skin=S1, top="shirt", top_cloth=LACE, lower_cloth=LACE, wear="fila", wear_cloth=("print", WINE, "#efe2c8", SAND, 14.0), pose="card", height=1.02, build=1.04),
    "yoruba-w": dict(skin=S3, top="dress", top_cloth=WAX2, hair=("puff", "#1c1410"), height=0.97, build=0.94, studs=True),
    "yoruba-h": dict(skin=S4, top="abaya", top_cloth=VELVET, hijab="#efe9dd", pose="card", height=0.95),
    # 10:00 Owerri and Enugu
    "igbo-f": dict(skin=S1, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=GEORGE, wear="gele", wear_cloth=GEORGE, pose="card", build=1.06, studs=True),
    "igbo-m": dict(skin=S3, top="shirt", top_cloth=("plain", INK2), lower_cloth=("plain", INK), wear="cap", wear_cloth=("band", CREAM, INK, None, 40.0, 0.4), height=1.02),
    "igbo-y": dict(skin=S2, top="shirt", top_cloth=WAX4, lower_cloth=("plain", INK2), hair=("hair", "#1c1410"), pose="finger", build=0.95),
    "igbo-e": dict(skin=S5, top="blouse", top_cloth=("plain", CREAM), lower="wrapper", lower_cloth=WAX1, wear="tie", wear_cloth=GEORGE, extras=("stick",), specs=True, height=0.92),
    # 11:00 Benin City and Warri
    "edo-m": dict(skin=S3, top="shirt", top_cloth=("plain", WHITE), lower="wrapper", lower_cloth=("stripe", CREAM, BRICK, INK2, 18.0, 0.3), hair=("hair", "#1c1410"), pose="card", build=1.06, height=1.02),
    "edo-f": dict(skin=S2, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=VELVET, wear="tie", wear_cloth=VELVET, height=0.96),
    "urhobo-f": dict(skin=S1, top="blouse", top_cloth=WAX2, lower="wrapper", wear="tie", wear_cloth=GEORGE, pose="finger", height=0.95),
    "urhobo-m": dict(skin=S2, top="shirt", top_cloth=("plain", CREAM), hair=None, beard=True, build=1.06),
    # 12:00 Calabar and Uyo
    "efik-f": dict(skin=S2, top="dress", top_cloth=LACE, hair=("puff", "#1c1410"), pose="card", height=0.97, studs=True),
    "efik-m": dict(skin=S1, top="shirt", top_cloth=("plain", WHITE), lower_cloth=("plain", INK2), hair=("hair", "#1c1410"), pose="finger", height=1.02),
    "ibibio-f": dict(skin=S3, top="dress", top_cloth=WAX3, hair=("puff", "#1c1410"), build=0.94),
    "ibibio-m": dict(skin=S2, top="shirt", top_cloth=("stripe", "#dfe3e8", "#8fa0bf", None, 40.0, 0.25), lower_cloth=("plain", INK2), hair=("hair", "#1c1410"), build=1.03, height=1.01),
    # 13:00 Buguma, Bonny and Andoni
    "kalabari-f": dict(skin=S3, top="blouse", top_cloth=("plain", WHITE), lower="wrapper", lower_cloth=MADRAS, outer=True, wear="tie", wear_cloth=("plain", WHITE), pose="finger", height=0.97, studs=True),
    "kalabari-m": dict(skin=S2, top="shirt", top_cloth=("plain", WHITE), lower_cloth=("plain", INK), hair=("hair", "#1c1410"), pose="card", build=1.06, height=1.02),
    "ibani-f": dict(skin=S1, top="blouse", top_cloth=LACE, lower="wrapper", lower_cloth=GEORGE, wear="tie", wear_cloth=GEORGE, pose="card", build=1.06),
    "ibani-m": dict(skin=S3, top="shirt", top_cloth=("stripe", CREAM, INK2, None, 30.0, 0.22), lower_cloth=("plain", INK2), hair=("hair", "#bdb6a8"), beard=True),
    "obolo-f": dict(skin=S2, top="blouse", top_cloth=WAX4, lower="wrapper", wear="tie", wear_cloth=WAX4, pose="finger", height=0.95),
    "obolo-m": dict(skin=S3, top="shirt", top_cloth=("plain", CREAM), lower_cloth=("plain", DENIM), hair=("hair", "#1c1410"), extras=("netbag",), build=1.06),
    # 14:00 Port Harcourt and the creeks
    "ijaw-m": dict(skin=S3, top="tee", top_cloth=("stripe", "#d9cfbc", INK2, None, 24.0, 0.3), lower_cloth=("plain", DENIM), hair=("hair", "#1c1410"), extras=("netbag",), build=1.06),
    "ijaw-f": dict(skin=S2, top="blouse", top_cloth=WAX3, lower="wrapper", wear="tie", wear_cloth=("plain", INDIGO), pose="card", height=0.96),
    "ikwerre-m": dict(skin=S1, top="shirt", top_cloth=("plain", WHITE), lower_cloth=("plain", INK), hair=("hair", "#1c1410"), specs=True, pose="finger", height=1.03),
    "ikwerre-f": dict(skin=S3, top="blouse", top_cloth=GEORGE, lower="wrapper", lower_cloth=WAX1, wear="tie", wear_cloth=WAX1, pose="fold", build=1.06),
    "ogoni-m": dict(skin=S2, top="shirt", top_cloth=WAX2, lower_cloth=("plain", INK2), hair=("puff", "#1c1410"), build=0.94),
    "ogoni-f": dict(skin=S3, top="blouse", top_cloth=("plain", CREAM), lower="wrapper", lower_cloth=GEORGE, wear="tie", wear_cloth=("stripe", CREAM, INK2, None, 30.0, 0.3), extras=("stick",), height=0.93),
}


def keys():
    return [k for k in CAST if not ONLY or k in ONLY]


_ALWAYS_HIDDEN = set()


def hide(obj, hidden):
    """Show one person and hide the rest, leaving helper objects (the head's shading stand-in) hidden."""
    if not _ALWAYS_HIDDEN:
        _ALWAYS_HIDDEN.update(o.name for o in bpy.data.objects if o.hide_render)
    for o in [obj] + list(obj.children_recursive):
        o.hide_render = hidden or o.name in _ALWAYS_HIDDEN


def each():
    A.world_paper()
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    roots = {}
    for i, k in enumerate(keys()):
        roots[k] = person(k, **CAST[k])
        roots[k].location = (i * 3.0, 0, 0)
        roots[k].rotation_euler = (0, 0, math.radians(-18))
    A.ink_setup(sil_px=max(1.1, A.WIDTH / 260), crease_ratio=0.5)
    cam = None
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, k in enumerate(keys()):
        for kk, r in roots.items():
            hide(r, kk != k)
        if cam is None:
            cam = A.camera((i * 3.0, -8, 2.3), (i * 3.0, 0, 0.9), ortho=2.0)
        cam.location = (i * 3.0, -8, 2.3)
        bpy.context.view_layer.update()
        A.scene.render.filepath = os.path.join(OUT_DIR, k + ".png")
        A.OUT = A.scene.render.filepath
        A.render()


def sheet():
    A.world_paper()
    A.sun_light((0.45, 0.75, -0.55), energy=4.0)
    ks = keys()
    per_row = 12
    for i, k in enumerate(ks):
        r = person(k, **CAST[k])
        r.location = ((i % per_row) * 0.72, (i // per_row) * 0.01, -(i // per_row) * 2.1)
        r.rotation_euler = (0, 0, math.radians(-18))
    rows = (len(ks) + per_row - 1) // per_row
    w = per_row * 0.72
    cx, cz = (per_row - 1) * 0.72 / 2, 0.93 - (rows - 1) * 2.1 / 2
    A.camera((cx, -12, cz), (cx, 0, cz), ortho=max(w + 0.4, rows * 2.1 * A.WIDTH / A.HEIGHT))
    A.ink_setup(sil_px=max(1.1, A.WIDTH / 1400), crease_ratio=0.5)
    A.scene.render.filepath = os.path.join(OUT_DIR, "sheet.png")
    A.OUT = A.scene.render.filepath
    A.render()


if A.SCENE == "nig-each":
    each()
elif A.SCENE == "nig-sheet":
    sheet()
