"""The proposed party: the same four people on the same skeletons, the heads kept, the outfits rebuilt in layers.

    node live.mjs run party_v2.py GG_RUN=party GG_WHO="bard fighter monk warlock" GG_STEPS="build shots"

Every body starts from party_lp's own forms (so all clips still fit), is repainted garment by garment, and gets its
layers built on top. Built in the rig's own units at rest, scaled by the shipped rig's scale. New bones:

    lid.l/.r  eye.l/.r  brow.l/.r  jaw       the face
    fingers.l/.r                             the grip
    cape.1/.2 (bard, fighter)  sash.1/.2 (monk)  hair.1/.2 and tail.1/.2 (warlock)
"""
import importlib
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import goblin_lp as gl  # noqa: E402
import goblin_v2 as g2  # noqa: E402
import kit_v2 as k2  # noqa: E402
import party_lp as pl  # noqa: E402
import review as rv  # noqa: E402

for _m in (k2, g2):                                          # paints fresh from the scripts, whatever ran before
    importlib.reload(_m)

V, TAU, T, mix = Vector, math.tau, k2.T, k2.mixp
k2.GLOW["orb"] = ("#ff4a1e", 1.0)                          # the page's orb is an ember red
LETTER = dict(bard="PB", fighter="PF", monk="PM", warlock="PW")

k2.PAINTS.update({
    # bard
    "b_skin": ("#e6aa80", 0.1), "b_lo": ("#b97755", 0.08), "b_lip": ("#c4705c", 0.12), "b_hair": ("#d05a1f", 0.1), "b_hair_l": ("#ec8436", 0.12), "b_hair_d": ("#8d3510", 0.05), "b_iris": ("#3f8a55", 0.6),
    "shirt": ("#f0e4c8", 0.0), "shirt_d": ("#c6b48f", 0.0), "teal": ("#2c6f70", 0.05), "teal_l": ("#45918c", 0.05), "teal_d": ("#1c4a4e", 0.03), "wine": ("#8a2f3c", 0.0), "wine_l": ("#b14a4c", 0.0), "wine_d": ("#58202c", 0.0),
    "hose": ("#6d5138", 0.0), "hose_l": ("#8b6a4a", 0.0), "hose_d": ("#493524", 0.0), "boot": ("#54331f", 0.34), "boot_l": ("#7a4e30", 0.34), "boot_d": ("#352014", 0.25),
    "spruce": ("#e8b76a", 0.3), "rosewood": ("#7b3f22", 0.42), "rosewood_l": ("#a8602f", 0.42), "string": ("#fbf2d6", 0.4), "quill": ("#f4efe2", 0.0), "quill_r": ("#c0452a", 0.0),
    # fighter
    "o_skin": ("#77a43e", 0.1), "o_lo": ("#4c7031", 0.06), "o_lip": ("#5d7c30", 0.1), "o_hair": ("#2a2328", 0.12), "o_hair_l": ("#4a3f46", 0.12), "o_hair_d": ("#161215", 0.05), "o_iris": ("#eab31e", 0.6),
    "plate": ("#5b4880", 0.5), "plate_l": ("#8a76ab", 0.55), "plate_d": ("#372b52", 0.4), "steel": ("#b4b6c4", 0.6), "steel_l": ("#e2e4ea", 0.65), "steel_d": ("#70727f", 0.5), "crimson": ("#b0302b", 0.0), "crimson_l": ("#d24f3a", 0.0), "crimson_d": ("#6f1f22", 0.0),
    "fur": ("#8d7355", 0.0), "fur_l": ("#c2a67c", 0.0), "fur_d": ("#574430", 0.0), "mail": ("#55565f", 0.45),
    # monk
    "e_skin": ("#7d5238", 0.12), "e_lo": ("#50321f", 0.08), "e_lip": ("#6b3f30", 0.12), "e_hair": ("#231d20", 0.15), "e_hair_l": ("#443a40", 0.15), "e_hair_d": ("#120f11", 0.08), "e_iris": ("#b47a35", 0.6),
    "robe": ("#ecb92c", 0.0), "robe_l": ("#fbd765", 0.0), "robe_d": ("#b67f16", 0.0), "under": ("#d9622a", 0.0), "under_d": ("#94391a", 0.0), "sash": ("#33477c", 0.03), "sash_l": ("#4f69a6", 0.03), "sash_d": ("#1f2b50", 0.0),
    "bead": ("#9c3f22", 0.5), "bead_l": ("#cf6a35", 0.5), "jade": ("#4aa07c", 0.55), "linen": ("#f2e6c6", 0.0), "linen_d": ("#c4b288", 0.0), "sheath": ("#262c46", 0.5),
    # warlock
    "t_skin": ("#cf4a3f", 0.12), "t_lo": ("#8f2b2e", 0.08), "t_lip": ("#7c1c28", 0.16), "t_hair": ("#451529", 0.18), "t_hair_l": ("#8c2540", 0.2), "t_hair_d": ("#280c19", 0.1), "t_iris": ("#ffcf2c", 0.6),
    "horn": ("#6a3a34", 0.3), "horn_l": ("#d3a27e", 0.3), "horn_d": ("#3d1e20", 0.25), "coat": ("#38304a", 0.1), "coat_l": ("#574b70", 0.12), "coat_d": ("#1f1a2b", 0.06), "lining_v": ("#b3283a", 0.0), "lining_vd": ("#6d1826", 0.0),
    "bodice": ("#54273a", 0.3), "bodice_l": ("#7c3c50", 0.3), "page": ("#efe0b8", 0.0), "ironwood": ("#2f2530", 0.35), "ironwood_l": ("#584659", 0.35), "gem": ("#ff5a2a", 0.6),
    "white": ("#fff4e0", 0.5), "ink": ("#140d0f", 0.6), "mouth": ("#3b1418", 0.1), "tongue": ("#a8504c", 0.2), "tooth": ("#f6ecc9", 0.35),
})

WHO = dict(
    bard=dict(skin=("b_skin", "b_lo", "b_lip"), hair=("b_hair", "b_hair_l", "b_hair_d"), iris="b_iris",
              paint=dict(pl_shirt=("shirt", "shirt", "shirt_d"), pl_vest=("teal", "teal_l", "teal_d"), pl_hose=("hose", "hose_l", "hose_d"), pl_belt=("boot", "boot_l", "boot_d"), pl_boot=("boot", "boot_l", "boot_d"), pl_cuff=("leather", "leather_l", "leather_d")),
              inset=dict(shirt_lo="b_skin", vest_lo="shirt")),
    fighter=dict(skin=("o_skin", "o_lo", "o_lip"), hair=("o_hair", "o_hair_l", "o_hair_d"), iris="o_iris",
                 paint=dict(pl_cuirass=("plate", "plate_l", "plate_d"), pl_tassets=("plate", "plate_l", "plate_d"), pl_hose=("mail", "mail", "steel_d"), pl_belt=("leather", "leather_l", "leather_d"), pl_greave=("plate", "plate_l", "plate_d"), pl_vambrace=("plate", "plate_l", "plate_d"), pl_pauldron=("plate", "plate_l", "plate_d"), pl_spike=("steel_l", "steel_l", "steel")),
                 inset=dict(plate_lo="mail")),
    monk=dict(skin=("e_skin", "e_lo", "e_lip"), hair=("e_hair", "e_hair_l", "e_hair_d"), iris="e_iris",
              paint=dict(pl_robe=("robe", "robe_l", "robe_d"), pl_sash=("sash", "sash_l", "sash_d"), pl_toe=("e_skin", "e_skin", "e_lo")), inset=dict(robe_lo="under")),
    warlock=dict(skin=("t_skin", "t_lo", "t_lip"), hair=("t_hair", "t_hair_l", "t_hair_d"), iris="t_iris",
                 paint=dict(pl_bodice=("bodice", "bodice_l", "coat_d"), pl_hose=("coat_d", "coat", "coat_d"), pl_belt=("leather_d", "leather", "leather_d"), pl_boot=("coat", "coat_l", "coat_d"), pl_glove=("coat_d", "coat", "coat_d"), pl_tail=("t_skin", "t_skin", "t_lo"), pl_tail_tip=("t_lo", "t_lo", "t_lo"), pl_horn=("horn", "horn_l", "horn_d")),
                 inset=dict(trim="lining_v")),
)


def kind(o):
    return o.name.split(".")[0]


def shader(base, light, dark, inset, S):
    """Cloth and plate in three values: light where it faces up, dark underneath and toward the hem."""
    def fn(c, n, name, own):
        nm = name.replace("lp_", "")
        if nm in inset:
            return inset[nm]
        if n.z > 0.05:
            return mix(base, light, min(1.0, 1.25 * n.z))
        return mix(base, dark, min(0.85, -1.1 * n.z)) if n.z < -0.1 else base
    return fn


def cape(b, tree, top, span, long, paints, flare=0.10, nx=10, ny=7, lift=0.045, tag="CAPE", hem=None, ragged=0.0, seed=4):
    """Cloth hung round the back from `top`: folds that deepen as it falls, a lining, a pale hem. Returns its back line."""
    r = random.Random(seed)
    cloth, light, dark, lining = paints
    rows = []
    R = [0.0] * (nx + 1)
    for j in range(ny + 1):
        v = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx * 2 - 1
            a = math.pi + u * span * (1 + 0.10 * v)
            z = top - long * v - (ragged * r.random() if j == ny else 0) - 0.05 * (1 - u * u) * (0 if j else -0.4)
            p, _ = g2.round_at(tree, (0, 0), a, max(z, top - 0.62), far=0.9)
            R[i] = max(R[i], (V((p.x, p.y, 0))).length + lift)
            fold = 0.030 * math.cos(u * 3.5 * math.pi) * (0.25 + v)
            d = R[i] + flare * v ** 1.3 + fold
            row.append(V((math.sin(a) * d, -math.cos(a) * d, z)))
        rows.append(row)
    vs = [p for row in rows for p in row]
    inn = len(vs)
    vs += [p - V((p.x, p.y, 0)).normalized() * 0.020 for row in rows for p in row]
    at = lambda i, j, k=0: j * (nx + 1) + i + k * inn                                          # noqa: E731
    fs, ps, es = [], [], []
    for j in range(ny):
        for i in range(nx):
            u = (i + 0.5) / nx * 2 - 1
            f = math.cos(u * 3.5 * math.pi)
            q = mix(cloth, light, 0.7 * f) if f > 0 else mix(cloth, dark, -0.8 * f)
            fs += [[at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)], [at(i, j, 1), at(i + 1, j, 1), at(i + 1, j + 1, 1), at(i, j + 1, 1)]]
            ps += [q, lining]
            es += [0, 0]
    rim = [at(i, 0) for i in range(nx + 1)] + [at(nx, j) for j in range(1, ny + 1)] + [at(i, ny) for i in range(nx - 1, -1, -1)] + [at(0, j) for j in range(ny - 1, 0, -1)]
    for p, q in zip(rim, rim[1:] + rim[:1]):
        fs.append([p, q, q + inn, p + inn])
        ps.append(hem or light)
        es.append(0.3)
    with b.at(None, tag):
        b.raw(vs, fs, ps, es)
        if hem:
            b.tube([p + V((p.x, p.y, 0)).normalized() * 0.004 for p in rows[ny]], 0.012, 4, hem)
    return rows


def strap(b, tree, a, c, bow, w, paint, n=9, out=0.014, studs=None, bone=None):
    """A strap over the body between two (angle, height) points."""
    pts = []
    for k in range(n + 1):
        t = k / n
        ang, z = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t + bow * math.sin(math.pi * t)
        p, nn = g2.round_at(tree, (0, 0), ang, z, far=0.9)
        pts.append((p + V((math.sin(ang), -math.cos(ang), 0)) * out, V((math.sin(ang), -math.cos(ang), 0))))
    vs, fs = [], []
    for k, (p, d) in enumerate(pts):
        t = (pts[min(n, k + 1)][0] - pts[max(0, k - 1)][0]).normalized()
        s = t.cross(d).normalized() * w / 2
        vs += [p + s, p - s, p - s - d * 0.016, p + s - d * 0.016]
        if k:
            q = 4 * (k - 1)
            fs += [[q + e, q + (e + 1) % 4, q + 4 + (e + 1) % 4, q + 4 + e] for e in range(4)]
    with b.at(None, bone or ""):
        b.raw(vs, fs, paint, 0.5)
        if studs:
            for p, d in pts[1:-1:2]:
                b.lathe([(0.011, 0), (0.007, 0.008)], 5, studs, k2.along(p, p + d))
    return pts


def rolled(b, tree, z, r, paint, n=16, c=(0, 0), tilt=0.0, bone="", out=0.0, sides=5):
    """A rolled edge round a form."""
    pts = []
    for k in range(n + 1):
        a = k / n * TAU
        zz = z + tilt * math.cos(a)
        p, _ = g2.round_at(tree, c, a, zz, far=0.9)
        pts.append(p + V((math.sin(a), -math.cos(a), 0)) * out)
    with b.at(None, bone):
        b.tube(pts, r, sides, paint, close=(False, False))
    return pts


# ---------------------------------------------------------------- the head, on its own bones
def head(b, who, spec, PL, look):
    F = spec["F"]
    skin, lo, lip = look["skin"]
    hair, hl, hd = look["hair"]
    r = F.get("eye", 0.033) * 1.16
    b.at(PL, "head")
    mz = F.get("mouth_z", -0.118)
    horns = []
    for o in spec["face"](F):
        k = kind(o)
        if k in ("pl_eye", "pl_lid", "pl_brow"):
            continue
        if k == "pl_head":
            def tone(c, n, name, own):
                nm = name.replace("lp_", "")
                if nm == "mouth":
                    return "mouth"
                if nm == F["lo"]:
                    return lo
                q = skin
                for at, rad, col, kk in (((0, -0.24, -0.06), 0.07, lip, 0.42), ((0.115, -0.13, -0.045), 0.075, lip, 0.35), ((-0.115, -0.13, -0.045), 0.075, lip, 0.35), ((0, -0.21, mz), 0.045, lip, 0.85), ((0, 0.04, -0.33), 0.18, lo, 0.8), ((0.10, -0.17, -0.02), 0.035, lo, 0.4), ((-0.10, -0.17, -0.02), 0.035, lo, 0.4)):
                    t = kk * gl.smooth(1 - (c - V(at)).length / rad)
                    if t > 0.02:
                        q = mix(q, col, t)
                return mix(q, lo, 0.6) if n.z < -0.5 else q
            b.take(o, tone, Matrix.Identity(4), bone="FACE")
        elif k == "pl_beard":
            b.take(o, lambda c, n, name, own: mix(hair, hl, 0.7) if n.z > 0.3 else mix(hair, hd, 0.6) if n.z < -0.4 else hair, Matrix.Identity(4), bone="FACE")
        elif k == "pl_hair":
            b.take(o, lambda c, n, name, own: mix(hair, hl, min(1, 0.9 * n.z + 0.25 * math.sin(c.x * 60))) if n.z > 0.25 else mix(hair, hd, 0.5) if n.z < -0.3 else hair, Matrix.Identity(4), bone="HAIR" if who == "warlock" else None)
        elif k == "pl_ear":
            b.take(o, lambda c, n, name, own: mix(lo, lip, 0.4) if name.replace("lp_", "") == F["lo"] else skin, Matrix.Identity(4))
        elif k == "pl_horn":
            horns.append(o)
        elif k in ("pl_teeth", "pl_tusk"):
            b.take(o, "tooth", Matrix.Identity(4), bone="jaw" if k == "pl_tusk" else None)
        else:
            b.take(o, hair, Matrix.Identity(4))
    p, h = pl.mouth_line(F, 0)
    if who in ("fighter", "bard", "monk", "warlock"):
        b.bone = "jaw"
        b.ball(p + V((0, 0.040, -0.012)), (0.036, 0.030, 0.008), 1, "tongue")
        b.bone = "head"
        if who != "bard":
            b.box((0.072, 0.014, 0.010), T(0, p.y + 0.028, p.z + h + 0.001), "tooth", ch=0)
    for s, side in ((1, "l"), (-1, "r")):
        c = V((s * pl.EYE.x, pl.EYE.y, pl.EYE.z))
        gaze = V((-s * 0.05, -1, -0.02)).normalized()
        q = V((0, 0, 1)).rotation_difference(gaze).to_matrix().to_4x4()
        b.bone = "eye." + side
        rings = []
        for ang in (0, 23, 40, 64, 95):
            a = math.radians(ang)
            rings.append([V((0, 0, r))] if ang == 0 else [V((math.cos(k / 9 * TAU) * math.sin(a), math.sin(k / 9 * TAU) * math.sin(a), math.cos(a))) * r for k in range(9)])
        b.rings(list(reversed(rings)), ["white", "white", look["iris"], "ink"], (False, False), M=Matrix.Translation(c) @ q)
        g = (gaze + V((-0.24, 0, 0.30))).normalized()
        b.lathe([(r * 0.20, 0), (0, r * 0.05)], 5, "white", k2.along(c + g * r, c + g * 2 * r))
        b.bone = "lid." + side
        over = V((s * 0.16, 0.16, 1)).normalized()
        Rm = V((0, 0, 1)).rotation_difference(over).to_matrix().to_4x4()
        rs = [[V((math.cos(k / 10 * TAU) * math.sin(a), math.sin(k / 10 * TAU) * math.sin(a), math.cos(a))) * (r + o_) for k in range(10)] for a, o_ in ((math.radians(66), 0.003), (math.radians(63), 0.0135), (math.radians(34), 0.012))]
        b.rings(rs, ["ink" if who == "warlock" else lo, mix(skin, lo, 0.55)], (False, True), M=Matrix.Translation(c) @ Rm, caps=(lo, lo))
        b.bone = "brow." + side
        bk = F.get("brow", 1.0)
        tilt = F.get("brow_tilt", 4) * 0.0018
        pts = [V((s * 0.022, -0.224, 0.080 - tilt)), V((s * 0.060, -0.226, 0.092 - tilt * 0.4)), V((s * 0.100, -0.206, 0.099)), V((s * 0.136, -0.172, 0.088))]
        b.tube(pts, [0.010 * bk, 0.017 * bk, 0.014 * bk, 0.0], 4, [hl if who != "warlock" else hair, hair, hair], ref=(0, -1, 0))
        b.bone = "head"
    if who == "warlock":                                     # ridged horns with pale tips and a gold band
        for s in (1, -1):
            pts = k2.curve([V((s * 0.110, -0.090, 0.160)), V((s * 0.195, -0.030, 0.295)), V((s * 0.265, 0.100, 0.300)), V((s * 0.305, 0.185, 0.180)), V((s * 0.310, 0.130, 0.050)), V((s * 0.322, 0.050, 0.020)), V((s * 0.335, 0.000, 0.060))], 15)
            rad = [0.060 * (1 - k / 14) ** 0.75 * (1.10 if k % 2 else 0.94) for k in range(15)]
            b.tube(pts, rad, 6, lambda i, k: "horn_l" if i > 10 else mix("horn", "horn_l", i / 16) if i % 2 else "horn_d")
            b.tube([pts[3].lerp(pts[4], 0.2), pts[4]], rad[3] * 1.18, 7, "gold")
        for s in (1, -1):
            b.tube([V((s * 0.23, 0.02, -0.02)), V((s * 0.23, 0.02, -0.065))], [0.004, 0.012], 5, "gold")
        b.ball((0, -0.205, 0.145), (0.016, 0.010, 0.022), 1, "gem")
        for s in (-1, 1):                                    # long locks in front, over the mass of hair
            b.bone = "HAIR"
            for dx, L_, w in ((0.0, 0.52, 0.038), (0.035, 0.44, 0.030)):
                b.tube(k2.curve([V((s * (0.150 + dx), -0.075, 0.110)), V((s * (0.190 + dx), -0.085, -0.080)), V((s * (0.185 + dx), -0.120, -0.30)), V((s * (0.160 + dx), -0.115, 0.05 - L_ - 0.10))], 7), [w * 0.6, w, w * 1.05, w, w * 0.8, w * 0.5, 0], 5, ["t_hair_l", "t_hair", "t_hair_l", "t_hair", "t_hair_l", "t_hair"])
            b.bone = "head"
    if who == "bard":                                        # a swept fringe, a curled moustache, a feather behind the ear
        for k in range(5):
            x = -0.12 + 0.058 * k
            b.tube([V((x, -0.085, 0.285)), V((x + 0.030, -0.195, 0.240 - 0.006 * k)), V((x + 0.062, -0.210, 0.168 - 0.006 * k))], [0.040, 0.034, 0.0], 5, ["b_hair_l", "b_hair"])
        for s in (-1, 1):
            b.tube(k2.curve([V((s * 0.010, -0.250, -0.088)), V((s * 0.050, -0.244, -0.100)), V((s * 0.095, -0.215, -0.085)), V((s * 0.112, -0.205, -0.050))], 5), [0.014, 0.019, 0.015, 0.009, 0.0], 5, "b_hair_l")
        a, e = V((-0.195, 0.00, 0.05)), V((-0.330, 0.18, 0.330))
        b.tube([a, a.lerp(e, 0.5) + V((-0.02, 0, 0.02)), e], [0.006, 0.005, 0.002], 4, "quill")
        d = (e - a).normalized()
        side = d.cross(V((1, 0.4, 0))).normalized()
        q = [a.lerp(e, t) + V((-0.02, 0, 0.02)) * math.sin(math.pi * t) for t in (0.22, 0.45, 0.7, 0.9, 1.06)]
        for sg in (1, -1):
            w = [0.012, 0.036, 0.040, 0.026, 0.0]
            vs = [p for p in q] + [p + side * sg * x - d * 0.012 for p, x in zip(q, w)] + [p + side * sg * x * 0.5 + V((0.006, 0, 0)) for p, x in zip(q, w)]
            for k in range(4):
                b.raw([vs[k], vs[k + 1], vs[k + 6], vs[k + 5], vs[k + 10], vs[k + 11]], [[0, 1, 2, 3], [4, 3, 2, 5], [0, 4, 5, 1]], "quill_r" if k > 1 else "wine_l")
    if who == "fighter":                                     # a warrior's tail of hair, two braids in the beard, a scar
        b.bone = "head"
        b.tube(k2.curve([V((0, 0.170, 0.225)), V((0, 0.265, 0.220)), V((0.01, 0.305, 0.080)), V((0.02, 0.290, -0.090))], 7), [0.045, 0.040, 0.050, 0.054, 0.048, 0.034, 0.0], 6, ["crimson", "o_hair_l", "o_hair", "o_hair_l", "o_hair", "o_hair_d"])
        for s in (-1, 1):
            b.bone = "jaw"
            for k in range(3):
                b.ball(V((s * 0.052, -0.198 - 0.004 * k, -0.315 - 0.042 * k)), (0.026 - 0.003 * k, 0.024 - 0.003 * k, 0.026), 1, "o_hair_l" if k % 2 else "o_hair")
            b.tube([V((s * 0.052, -0.208, -0.425)), V((s * 0.052, -0.208, -0.452))], 0.019, 6, "gold")
            b.tube([V((s * 0.052, -0.208, -0.452)), V((s * 0.052, -0.206, -0.495))], [0.016, 0], 5, "o_hair_d")
        b.bone = "head"
        b.tube([V((-0.105, -0.216, 0.100)), V((-0.092, -0.196, 0.052))], 0.006, 4, "o_lip")
        b.tube([V((-0.108, -0.168, -0.020)), V((-0.112, -0.160, -0.070))], [0.007, 0.003], 4, mix("o_skin", "white", 0.35))
        for s in (1, -1):
            b.tube([V((s * 0.232, 0.050, 0.035)) + V((math.cos(t) * 0.016, 0.004, math.sin(t) * 0.018)) for t in [k / 7 * TAU for k in range(8)]], 0.005, 4, "gold", close=(False, False))
    if who == "monk":                                        # the top-knot bound in cord, a jade stud, a brow mark
        b.tube([V((0, 0.066, 0.290)), V((0, 0.070, 0.312))], 0.056, 8, "crimson")
        b.tube([V((-0.105, 0.075, 0.345)), V((0.105, 0.080, 0.360))], [0.008, 0.006], 5, "gold")
        for s in (-1, 1):
            b.ball(V((s * 0.108, 0.078, 0.352)) * 1.0, 0.014, 1, "jade")
            b.tube([V((s * 0.150, -0.140, 0.080)), V((s * 0.190, -0.070, -0.060)), V((s * 0.196, -0.060, -0.170))], [0.014, 0.018, 0.0], 5, ["e_hair_l", "e_hair"])
        b.prism([(0, 0.014), (0.009, 0), (0, -0.014), (-0.009, 0)], 0.008, T(0, -0.200, 0.130, rx=-14), "jade", ch=0)
    b.__exit__()


# ---------------------------------------------------------------- hands that can close
def hands(b, B, P, skin, light, dark, wrap=None):
    a = P.get("arm", 1.0)
    hd, tip = B["hand.l"]
    palm = hd.lerp(tip, 0.35)
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "hand." + side):
            rs = [[palm + V((x * a, math.cos(t) * wy * a, dz + math.sin(t) * wz * a)) for t in [(k + 0.5) / 8 * TAU for k in range(8)]] for x, wy, wz, dz in ((-0.070, 0.036, 0.030, 0), (-0.030, 0.056, 0.036, 0), (0.025, 0.068, 0.034, 0), (0.060, 0.062, 0.022, 0))]
            b.rings([list(reversed(q)) for q in rs], skin, caps=(skin, skin))
            for j, (y, L_) in enumerate(((-0.046, 0.92), (-0.016, 1.04), (0.015, 1.0), (0.044, 0.84))):
                p = palm + V((0.055 * a, y * a, 0.0))
                p1, p2, p3 = (p + V((x * L_, 0, z)) * a for x, z in ((0.052, -0.008), (0.078, -0.048), (0.052, -0.086)))
                b.ball(p + V((0, 0, 0.013 * a)), (0.018 * a, 0.017 * a, 0.012 * a), 1, light)
                b.bone = "fingers." + side
                b.tube([p - V((0.01, 0, 0)), p1, p2, p3], [0.0195 * a, 0.0195 * a, 0.018 * a, 0.012 * a], 5, [skin, skin, dark], ref=(0, 1, 0))
                b.bone = "hand." + side
            p = palm + V((-0.022, -0.050, -0.004)) * a
            b.bone = "fingers." + side if False else "hand." + side
            b.tube([p - V((0.012, -0.016, 0)), p, p + V((0.040, -0.040, -0.022)) * a, p + V((0.060, -0.040, -0.062)) * a], [0.021 * a, 0.024 * a, 0.020 * a, 0.012 * a], 6, [skin, skin, dark])
            if wrap:
                for k, (x, wy, wz) in enumerate(((-0.055, 0.050, 0.038), (-0.018, 0.064, 0.042), (0.018, 0.070, 0.041))):
                    rs = [[palm + V((x + dx + 0.006 * math.cos(t + k), math.cos(t) * (wy + o_), math.sin(t) * (wz + o_))) * 1.0 for t in [j / 9 * TAU for j in range(9)]] for dx, o_ in ((-0.018, -0.004), (-0.015, 0.004), (0.017, 0.005), (0.020, -0.004))]
                    b.rings([list(reversed(q)) for q in rs], ["linen_d", wrap if k % 2 else mix(wrap, "linen_d", 0.35), "linen_d"], (False, False), edge=[0.4, 0, 0.4])


def wound(b, a, c, ra, rc, n, seg=9, tilt=0.010, pale="linen", dark="linen_d"):
    """Cloth wound round a limb from a to c: n bands, each lapping the one before."""
    M = k2.along(a, c)
    L_ = (c - a).length
    for k in range(n):
        z0, z1 = L_ * (k - 0.12) / n, L_ * (k + 1.10) / n
        r = ra + (rc - ra) * (k + 0.5) / n
        lap = 0.007 if k % 2 else 0.0
        rs = [[V((math.cos(j / seg * TAU) * q, math.sin(j / seg * TAU) * q, z + tilt * math.cos(j / seg * TAU + k * 1.7))) for j in range(seg)] for q, z in ((r - 0.008, z0), (r + 0.006 + lap, z0 + 0.004), (r + 0.004 + lap, z1 - 0.004), (r - 0.008, z1))]
        b.rings(rs, [dark, pale if k % 2 else mix(pale, dark, 0.35), dark], (False, False), M=M, edge=[0.4, 0, 0.4])


# ---------------------------------------------------------------- what each one wears and carries
def frame_of(a, c, side=None):
    """Z from a to c; X toward `side`."""
    z = (c - a).normalized()
    x = (side - z * side.dot(z)).normalized() if side is not None else z.orthogonal().normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = a
    return m


class Now:
    """The shipped figure's pieces at rest, in the rig's units: where the gear sits in the hand."""
    def __init__(self, src, rig):
        inv = rig.matrix_world.inverted()
        self.p = {}
        for o in src:
            if o.type == "MESH":
                self.p.setdefault((o.get("part") or o.name).split(".")[0], []).append([inv @ o.matrix_world @ v.co for v in o.data.vertices])

    def mid(self, name, i=0):
        ps = self.p[name][i]
        return sum(ps, V()) / len(ps)

    def axis(self, name, toward, i=0):
        ps = self.p[name][i]
        c = sum(ps, V()) / len(ps)
        far = max(ps, key=lambda q: (q - c).length)
        d = (far - c).normalized()
        for _ in range(8):
            d = sum(((q - c) * (q - c).dot(d) for q in ps), V()).normalized()
        if d.dot(toward - c) < 0:
            d = -d
        ts = [(q - c).dot(d) for q in ps]
        return c + d * min(ts), c + d * max(ts)


def bard(b, S, B, trees, now):
    hip, ch, w = S["hip"], S["chest"], S["waist"]
    shirt, vest, belt = trees["pl_shirt"], trees["pl_vest"], trees["pl_belt"]
    # scarf, twice round, with a tail
    for k, (z, r_, tl) in enumerate(((S["neck"] - 0.035, 0.034, 0.030), (S["neck"] + 0.012, 0.030, -0.015))):
        with b.at(None, "chest"):
            b.tube([V((math.sin(a) * (0.128 + 0.020 * math.sin(a * 3 + k)), -0.012 - math.cos(a) * (0.120 + 0.028 * (math.cos(a) > 0)), z + tl * math.cos(a) - 0.045 * max(0, math.cos(a)))) for a in [j / 12 * TAU for j in range(13)]], r_ * 1.25, 6, ("wine", "wine_l")[k], close=(False, False))
    with b.at(None, "chest"):
        b.ball((0.05, -0.165, S["neck"] - 0.070), (0.036, 0.030, 0.034), 1, "wine_l")
        for dx, L_ in ((0.0, 0.21), (0.045, 0.15)):
            b.box((0.050, 0.020, L_), T(0.045 + dx, -0.192, S["neck"] - 0.085 - L_ / 2, ry=-7 - dx * 150, rx=-3), "wine" if dx else "wine_l", ch=0.005, taper=(1.25, 1.0))
    # vest: edges, a row of brass, a pocket each side
    for s in (-1, 1):
        ps = []
        for k in range(8):
            z = hip + 0.075 + k * 0.066
            a = s * (0.52 - 0.030 * k)
            p, n = g2.round_at(vest, (0, 0), a, z, far=0.9)
            ps.append(p + n * 0.004)
        b.tube(ps, 0.013, 5, "gold")
        for p in ps[1:7]:
            b.lathe([(0.013, 0), (0.008, 0.010)], 6, "brass", k2.along(p + V((s * 0.028, 0.0, 0)), p + V((s * 0.028 + 0.004 * s, -0.05, 0))))
        p, n = g2.round_at(vest, (0, 0), s * 0.95, w + 0.13, far=0.9)
        b.box((0.092, 0.018, 0.034), g2.facing(p + n * 0.006, n), "teal_l", ch=0.005)
    # skirts of the vest, cut in tabs
    for k in range(9):
        a = 0.62 + (TAU - 1.24) * k / 8
        p, n = g2.round_at(vest, (0, 0), a, hip + 0.10, far=0.9)
        with b.at(None, "TABS"):
            b.prism([(-0.075, 0.03), (0.075, 0.03), (0.086, -0.135), (0, -0.165), (-0.086, -0.135)], 0.020, g2.facing(p + n * 0.012, V((n.x, n.y, 0.30))), "teal" if k % 2 else "teal_d", ch=0.005)
    g2.girdle(b, belt, w - 0.055, w + 0.000, 16, 0.008, "boot", thick=0.02, c=(0, 0))
    p, n = g2.round_at(belt, (0, 0), 0.0, w - 0.028)
    with b.at(None, "hips"):
        g2.buckle(b, g2.facing(p + n * 0.020, n), 0.100, 0.090)
        p, n = g2.round_at(belt, (0, 0), 1.15, w - 0.03)
        M = g2.facing(p + n * 0.055, n)                      # coin purse
        b.lathe([(0.018, -0.150), (0.052, -0.135), (0.060, -0.090), (0.026, -0.040), (0.036, -0.018)], 8, ["leather", "leather_l", "leather", "leather_l"], M, wob=0.05)
        b.tube([M @ V((0.028, 0, -0.040)), M @ V((0, -0.03, -0.042)), M @ V((-0.028, 0, -0.040)), M @ V((0, 0.03, -0.042)), M @ V((0.028, 0, -0.040))], 0.007, 4, "gold")
        p, n = g2.round_at(belt, (0, 0), -1.0, w - 0.03)     # a rolled song sheet through the belt
        M = g2.facing(p + n * 0.034, n) @ T(ry=16)
        b.tube([M @ V((0, 0, -0.14)), M @ V((0, 0, 0.12))], 0.026, 8, "page", caps=("shirt_d", "shirt_d"))
        b.tube([M @ V((0, 0, -0.012)), M @ V((0, 0, 0.012))], 0.029, 8, "wine")
    boots(b, B, trees["pl_boot"], "boot_l", "boot_d", "leather_l", top=0.095)
    cuffs(b, B, "leather_l", "belt")
    # a short cape off the back
    cape(b, vest, S["shoulder"] + 0.03, 1.05, 0.86, ("wine", "wine_l", "wine_d", "wine_d"), flare=0.13, hem="gold")
    # ---- the lute, in the place of today's
    a, e = now.axis("pl_lute_neck", now.mid("pl_lute_head"))
    rose = now.mid("pl_lute_rose")
    nrm = rose - now.mid("pl_lute")
    along = (e - a).normalized()
    nrm = (nrm - along * nrm.dot(along)).normalized()
    M = frame_of(rose - along * 0.03, e, nrm)                # Z up the neck, X out of the sound board, Y across
    with b.at(M, "chest"):
        zs = (-0.250, -0.225, -0.150, -0.050, 0.060, 0.170, 0.250)
        ws = (0.045, 0.110, 0.168, 0.180, 0.145, 0.085, 0.045)
        nr = 9
        rows = [[V((0.0 - math.sin(math.pi * k / nr) * w_ * 0.78, math.cos(math.pi * k / nr) * w_, z)) for k in range(nr + 1)] for z, w_ in zip(zs, ws)]
        vs = [p for r_ in rows for p in r_]
        fs, ps = [], []
        for j in range(len(rows) - 1):
            for k in range(nr):
                q = j * (nr + 1) + k
                fs.append([q, q + 1, q + nr + 2, q + nr + 1])
                ps.append("rosewood_l" if k % 2 else "rosewood")
        b.raw(vs, fs, ps, 0.0)
        rim = [r_[0] for r_ in rows] + [r_[-1] for r_ in reversed(rows)]
        n = len(rim)
        b.raw([p + V((0.010, 0, 0)) for p in rim], [list(range(n))], "spruce", 0.4)
        b.raw([p + V((0.010, 0, 0)) for p in rim] + [p - V((0.004, 0, 0)) + V((0, p.y * 0.05, 0)) for p in rim], [[k, k + n, (k + 1) % n + n, (k + 1) % n] for k in range(n)], "rosewood_l", 0.5)
        b.tube([p + V((0.012, -p.y * 0.06, 0)) for p in rim + rim[:1]], 0.006, 4, "quill", close=(False, False))
        b.lathe([(0.052, 0.0), (0.052, 0.004), (0.036, 0.006)], 12, ["quill", "rosewood"], T(0.010, 0, 0.03, ry=90))
        b.lathe([(0.036, 0.0075), (0.0, 0.0076)], 12, "ink", T(0.010, 0, 0.03, ry=90))
        b.box((0.018, 0.130, 0.024), T(0.016, 0, -0.165), "rosewood", ch=0.005)
        L_ = (e - (rose - along * 0.03)).length
        b.box((0.030, 0.058, L_ - 0.17), T(0.004, 0, 0.17 + (L_ - 0.17) / 2), "rosewood", ch=0.007, taper=(1, 0.8))
        for k in range(7):
            b.box((0.006, 0.054 - 0.002 * k, 0.006), T(0.021, 0, 0.215 + (L_ - 0.24) * (1 - 0.86 ** k) / 0.66), "brass", ch=0)
        H = T(0.0, 0, L_, ry=-52)
        b.box((0.034, 0.056, 0.170), H @ T(0, 0, 0.080), "rosewood", ch=0.008, taper=(0.8, 0.8))
        for k in range(4):
            for s in ((1, -1)[k % 2],):
                z = 0.035 + 0.032 * k
                b.tube([H @ V((0, s * 0.02, z)), H @ V((0, s * 0.055, z))], [0.006, 0.006], 5, "spruce")
                b.box((0.010, 0.020, 0.022), H @ T(0, s * 0.062, z), "quill", ch=0.004)
        for k in range(4):
            y = (k - 1.5)
            b.tube([V((0.027, y * 0.022, -0.165)), V((0.026, y * 0.010, L_)), H @ V((0.018, y * 0.008, 0.06))], 0.0028, 3, "string")
    # quiver, strap and arrows
    a, e = now.axis("pl_quiver", now.mid("pl_fletch"))
    M = Matrix.Translation((0, 0.085, 0)) @ frame_of(a, e)      # outside the cape
    q = (e - a).length
    with b.at(M, "chest"):
        b.lathe([(0.046, 0), (0.056, 0.03), (0.062, q * 0.5), (0.068, q - 0.03), (0.076, q - 0.025), (0.076, q + 0.02), (0.058, q + 0.02), (0.054, q - 0.06)], 9, ["leather_d", "leather", "leather", "leather_d", "gold", "leather_l", "ink"], caps=("leather_d", "ink"))
        b.lathe([(0.068, q * 0.30), (0.070, q * 0.36)], 9, "leather_l")
        for k in range(5):
            t = k / 5 * TAU
            x, y, h_ = math.cos(t) * 0.028, math.sin(t) * 0.028, q + 0.15 + 0.03 * (k % 3)
            b.tube([V((x, y, q - 0.05)), V((x * 1.4, y * 1.4, h_))], 0.0055, 4, "wood_l")
            for f in range(3):
                d = V((math.cos(f * TAU / 3 + k), math.sin(f * TAU / 3 + k), 0)) * 0.028
                o_ = V((x * 1.4, y * 1.4, 0))
                b.raw([o_ + V((0, 0, h_ - 0.09)), o_ + d + V((0, 0, h_ - 0.075)), o_ + d + V((0, 0, h_ - 0.012)), o_ + V((0, 0, h_))], [[0, 1, 2, 3], [3, 2, 1, 0]], "quill_r" if k % 2 else "quill")
    strap(b, vest, (-0.85, w + 0.10), (0.70, S["shoulder"] - 0.02), 0.0, 0.052, "leather_l", studs="brass", bone="chest", out=0.020)


def boots(b, B, tree, light, dark, strap_p, top=0.095):
    """Tops turned down, a sole, two straps."""
    kn, an = B["lowerleg.l"][0], B["foot.l"][0]
    for s, side in ((1, "l"), (-1, "r")):
        c = (s * kn.x, kn.y + 0.012)
        tr = tree[0] if s > 0 else tree[-1]
        g2.girdle(b, tr, kn.z - top - 0.075, kn.z - top + 0.004, 11, 0.020, light, c=c, thick=0.026, far=0.26, lift=lambda a: 0.014 * math.cos(a * 2))
        with b.at(None, "lowerleg." + side):
            for z in (an.z + 0.075, an.z + 0.150):
                g2.girdle(b, tr, z - 0.014, z + 0.014, 10, 0.010, strap_p, c=c, thick=0.014, far=0.26)
                p, n = g2.round_at(tr, c, 0.6 * s, z, far=0.26)
                g2.buckle(b, g2.facing(p + n * 0.012, n), 0.036, 0.036, tongue=False)
        with b.at(None, "foot." + side):
            n = 12
            pts = [V((s * (an.x + 0.005) + math.cos(k / n * TAU) * 0.108 * (1 if math.sin(k / n * TAU) < 0 else 0.85), -0.080 + math.sin(k / n * TAU) * 0.205, 0)) for k in range(n)]
            rs = [[p + V((0, 0, z)) for p in pts] for z in (0.004, 0.034)]
            b.rings(rs, dark, caps=(dark, dark), edge=0.5)


def cuffs(b, B, light, dark):
    el, wr = B["lowerarm.l"][0], B["wrist.l"][0]
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "lowerarm." + side):
            for x, r_ in ((wr.x - 0.112, 0.088), (wr.x - 0.014, 0.078)):
                b.tube([V((x, el.y + math.cos(t) * r_, el.z + math.sin(t) * r_)) for t in [k / 10 * TAU for k in range(11)]], 0.011, 4, light, close=(False, False))
            for k in range(3):
                x = wr.x - 0.092 + 0.030 * k
                b.tube([V((x, el.y - 0.090, el.z + 0.020)), V((x + 0.014, el.y - 0.096, el.z - 0.020))], 0.006, 3, "linen")


def fighter(b, S, B, trees, now):
    hip, ch, w, sh = S["hip"], S["chest"], S["waist"], B["upperarm.l"][0]
    cu, ta, belt = trees["pl_cuirass"], trees["pl_tassets"], trees["pl_belt"]
    # cuirass: a raised keel, bands across the belly, rolled edges, a medallion, rivets
    keel = [g2.round_at(cu, (0, 0), 0, z, 0.9)[0] + V((0, -0.006, 0)) for z in [w + 0.10 + 0.065 * k for k in range(8)]]
    b.tube(keel, [0.010] + [0.022] * 6 + [0.010], 4, "plate_l")
    for k, z in enumerate((w + 0.075, w + 0.140, w + 0.205)):
        g2.girdle(b, cu, z - 0.034, z + 0.024, 20, 0.012 + 0.006 * k, ("plate_d", "plate", "plate_l")[k], thick=0.018, edge=0.8)
    for s in (-1, 1):                                        # breast plates' edges in steel
        ps = [g2.round_at(cu, (0, 0), s * a, z, 0.9) for a, z in ((0.10, ch + 0.17), (0.55, ch + 0.16), (0.95, ch + 0.06), (1.10, ch - 0.06), (0.80, ch - 0.14), (0.35, ch - 0.165), (0.06, ch - 0.15))]
        b.tube([p + n * 0.006 for p, n in ps], 0.013, 5, "steel")
        for p, n in ps[1:-1:2]:
            b.lathe([(0.016, 0), (0.009, 0.012)], 6, "gold", k2.along(p + n * 0.010, p + n * 0.05))
    p, n = g2.round_at(cu, (0, 0), 0, ch + 0.045, 0.9)
    M = g2.facing(p + n * 0.030, n)
    b.prism([(math.sin(k / 6 * TAU) * 0.066, math.cos(k / 6 * TAU) * 0.066) for k in range(6)], 0.026, M, "gold", ch=0.008)
    b.prism([(math.sin(k / 6 * TAU) * 0.038, math.cos(k / 6 * TAU) * 0.038) for k in range(6)], 0.030, M @ T(0, -0.010, 0), "crimson_l", ch=0.010)
    # fur round the neck
    r = random.Random(12)
    for ring_, (z, out, L_) in enumerate(((S["neck"] - 0.075, 0.020, 0.125), (S["neck"] - 0.030, 0.006, 0.105))):
        for k in range(15):
            a = (k + 0.5 * ring_) / 15 * TAU
            p, _ = g2.round_at(cu, (0, 0), a, z - 0.02, 0.9)
            d = V((math.sin(a), -math.cos(a), 0))
            p = d * (0.125 + out) + V((0, -0.01, z + 0.060))
            q = p + d * (L_ + 0.035) * r.uniform(0.85, 1.1) + V((0, 0, -0.050 * r.uniform(0.5, 1.2)))
            with b.at(None, "chest"):
                b.tube([p + V((0, 0, 0.012)), p.lerp(q, 0.5) + V((0, 0, 0.030)), q], [0.046, 0.044, 0.0], 5, [("fur", "fur_l")[k % 2], ("fur_l", "fur", "fur_d")[k % 3]], flat=0.7)
    # tassets: lames laid over the hips, each with a steel rim; a tabard in front
    for a in (0.72, 1.35, 2.05, 2.8, TAU - 2.8, TAU - 2.05, TAU - 1.35, TAU - 0.72):
        for k in range(3):
            z = w - 0.055 - 0.082 * k
            p, n = g2.round_at(ta, (0, 0), a, max(z, hip - 0.20), 0.9)
            M = g2.facing(p + n * (0.020 + 0.007 * (2 - k)), V((n.x, n.y, 0.12)))
            hw = 0.104 - 0.004 * k
            with b.at(None, "TABS"):
                b.prism([(-hw, 0.035), (hw, 0.035), (hw, -0.055), (0, -0.080), (-hw, -0.055)], 0.018, M, ("plate_l", "plate", "plate_d")[k], ch=0.005)
                if k == 2:
                    b.tube([M @ V((-hw, -0.012, -0.055)), M @ V((0, -0.012, -0.080)), M @ V((hw, -0.012, -0.055))], 0.009, 4, "steel")
                elif abs(a - math.pi) > 0.9:
                    b.lathe([(0.012, 0), (0.007, 0.009)], 5, "gold", M @ T(0, -0.009, 0.004, rx=90))
    p, _ = g2.round_at(ta, (0, 0), 0, hip - 0.02, 0.9)
    with b.at(None, "TABS"):
        n = 5
        vs, fs, ps = [], [], []
        for j in range(5):
            for i in range(n + 1):
                x = (i / n * 2 - 1)
                z = w - 0.04 - 0.115 * j - (0.05 * (1 - abs(x)) + 0.02 * (i % 2) if j == 4 else 0)
                vs.append(V((x * (0.120 + 0.010 * j), p.y - 0.022 - 0.014 * math.cos(x * 4.5) - 0.006 * j, z)))
        m = len(vs)
        vs += [v + V((0, 0.018, 0)) for v in vs]
        for j in range(4):
            for i in range(n):
                q = j * (n + 1) + i
                fs += [[q, q + n + 1, q + n + 2, q + 1], [q + m, q + 1 + m, q + n + 2 + m, q + n + 1 + m]]
                ps += ["gold" if j == 3 and False else ("crimson_l" if i in (1, 3) else "crimson"), "crimson_d"]
        b.raw(vs, fs, ps, 0.0)
        b.tube([v + V((0, -0.004, 0)) for v in vs[4 * (n + 1):5 * (n + 1)]], 0.011, 4, "gold")
    g2.girdle(b, belt, w - 0.040, w + 0.040, 18, 0.010, "leather", thick=0.02)
    for z in (w - 0.034, w + 0.034):
        g2.girdle(b, belt, z - 0.006, z + 0.006, 18, 0.016, "leather_l", thick=0.010, edge=0.2)
    p, n = g2.round_at(belt, (0, 0), 0, w)
    with b.at(None, "hips"):
        g2.buckle(b, g2.facing(p + n * 0.030, n), 0.150, 0.130, "steel", tongue=False)
        b.prism([(0, 0.040), (0.036, 0), (0, -0.040), (-0.036, 0)], 0.030, g2.facing(p + n * 0.030, n), "gold", ch=0.008)
        for a in (1.25, 1.75):
            p, n = g2.round_at(belt, (0, 0), a, w)
            M = g2.facing(p + n * 0.042, n)
            b.box((0.095, 0.060, 0.115), M @ T(0, 0, -0.035), "leather_l", ch=0.012, taper=(0.9, 0.9))
            b.box((0.104, 0.068, 0.045), M @ T(0, -0.002, 0.006), "leather_d", ch=0.010)
            b.lathe([(0.011, 0), (0.007, 0.009)], 6, "steel", M @ T(0, -0.036, -0.004, rx=90))
    # pauldrons: a rim of steel, a second lame under the first
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "upperarm." + side):
            for k, (r_, dz, w_) in enumerate(((0.205, -0.075, 0.110), (0.180, -0.130, 0.090))):
                n = 9
                arc = lambda t, x, rr, z: V((sh.x + x, math.cos(t) * rr, sh.z + z + math.sin(t) * rr * 0.72))          # noqa: E731
                ts = [math.pi * (0.02 + 0.96 * j / n) for j in range(n + 1)]
                x0 = 0.150 + 0.085 * k
                rs = [[arc(t, x0, r_, 0.0), arc(t, x0 + w_, r_ * 0.86, -0.02), arc(t, x0 + w_, r_ * 0.86 - 0.02, -0.02), arc(t, x0, r_ - 0.02, 0.0)] for t in ts]
                vs = [p for q in rs for p in q]
                fs, ps = [], []
                for j in range(n):
                    q = j * 4
                    fs += [[q + 4, q + 5, q + 1, q], [q + 5, q + 6, q + 2, q + 1], [q + 6, q + 7, q + 3, q + 2]]
                    ps += [("plate", "plate_d")[k], "steel", "plate_d"]
                b.raw(vs, fs, ps, [0.5, 0.3, 0] * n)
            for t in (0.8, 1.6, 2.4):
                p = V((sh.x + 0.195, math.cos(t) * 0.198, sh.z + math.sin(t) * 0.198 * 0.72))
                b.lathe([(0.015, 0), (0.008, 0.012)], 5, "gold", k2.along(p, p + V((0.2, math.cos(t), math.sin(t))) * 0.05))
    # greaves: knee cop with a fan, straps; vambrace edges
    kn, el, wr = B["lowerleg.l"][0], B["lowerarm.l"][0], B["wrist.l"][0]
    for s, side in ((1, "l"), (-1, "r")):
        tr = trees["pl_greave"][0] if s > 0 else trees["pl_greave"][-1]
        c = (s * kn.x, kn.y)
        with b.at(None, "lowerleg." + side):
            p, n = g2.round_at(tr, c, 0, kn.z + 0.01, 0.35)
            b.lathe([(0.082, 0), (0.072, 0.026), (0.030, 0.050), (0.0, 0.058)], 7, ["steel", "plate_l", "plate_l"], k2.along(p + n * -0.012, p + V((0, -1, 0.1))))
            ridge = [g2.round_at(tr, c, 0, z, 0.35)[0] + V((0, -0.006, 0)) for z in (kn.z - 0.09, kn.z - 0.22, kn.z - 0.36)]
            b.tube(ridge, [0.012, 0.018, 0.012], 4, "plate_l")
            for z in (kn.z - 0.12, kn.z - 0.30):
                g2.girdle(b, tr, z - 0.014, z + 0.014, 10, 0.008, "leather_l", c=c, thick=0.014, far=0.35)
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "lowerarm." + side):
            for x, r_ in ((el.x + 0.055, 0.128), (wr.x - 0.012, 0.108)):
                b.tube([V((x, el.y + math.cos(t) * r_, el.z + math.sin(t) * r_)) for t in [k / 10 * TAU for k in range(11)]], 0.014, 4, "steel", close=(False, False))
            for k in range(3):
                x = el.x + 0.10 + 0.07 * k
                b.tube([V((x, el.y, el.z + 0.118)), V((x + 0.02, el.y, el.z + 0.165))], [0.022, 0], 5, "steel_l")
    cape(b, cu, S["shoulder"] + 0.02, 0.95, 1.36, ("crimson", "crimson_l", "crimson_d", "crimson_d"), flare=0.16, lift=0.06, ny=8, ragged=0.10)
    # ---- the axe: the same reach and grip as today's
    blades = [now.mid("pl_axe_blade", i) for i in range(len(now.p["pl_axe_blade"]))]
    a, e = now.axis("pl_axe_haft", sum(blades, V()) / len(blades))
    M = frame_of(a, e, blades[0] - e)
    L_ = (e - a).length
    with b.at(M, "hand.r"):
        b.tube([V((0, 0, 0)), V((0, 0, L_ * 0.5)), V((0, 0, L_ + 0.02))], [0.025, 0.028, 0.026], 7, ["wood", "wood_l"])
        b.lathe([(0.0, -0.075), (0.034, -0.035), (0.036, 0.0), (0.030, 0.020)], 7, ["steel", "steel_d", "gold"])
        for k in range(8):
            b.tube([V((0, 0, 0.27 + 0.036 * k)), V((0, 0, 0.292 + 0.036 * k))], [0.033, 0.031], 7, "leather_l" if k % 2 else "leather_d")
        zc = L_ - 0.12
        b.lathe([(0.046, zc - 0.15), (0.054, zc - 0.13), (0.050, zc), (0.054, zc + 0.13), (0.044, zc + 0.15)], 8, ["gold", "steel_d", "steel_d", "gold"])
        for s in (1, -1):
            f = lambda x, z, y: V((s * x, y, zc + z))                                          # noqa: E731
            out = [(0.045, -0.100), (0.170, -0.170), (0.260, -0.285), (0.360, -0.190), (0.405, 0.0), (0.360, 0.190), (0.250, 0.300), (0.165, 0.165), (0.045, 0.100)]
            inn = [(0.045, -0.085), (0.165, -0.130), (0.225, -0.205), (0.295, -0.145), (0.325, 0.0), (0.295, 0.145), (0.215, 0.215), (0.160, 0.125), (0.045, 0.085)]
            n = len(out)
            vs = [f(x, z, 0.0) for x, z in out] + [f(x, z, -0.024) for x, z in inn] + [f(x, z, 0.024) for x, z in inn]
            fs, ps, es = [], [], []
            for k in range(n - 1):
                w_ = [k, k + 1, n + k + 1, n + k]
                q = [k + 1, k, 2 * n + k, 2 * n + k + 1]
                fs += [w_ if s > 0 else w_[::-1], q if s > 0 else q[::-1]]
                ps += ["steel_l", "steel_l"]
                es += [0.3, 0.3]
            up, dn = list(range(n, 2 * n)), list(range(2 * n, 3 * n))
            for tri in ([0, 1, 7, 8], [1, 2, 3], [1, 3, 4, 7], [4, 5, 7], [5, 6, 7]):
                u_, d_ = [up[t] for t in tri], [dn[t] for t in tri][::-1]
                fs += [u_ if s > 0 else u_[::-1], d_ if s > 0 else d_[::-1]]
                ps += ["steel", "steel"]
                es += [0.2, 0.2]
            b.raw(vs, fs, ps, es)
            for y in (-0.026, 0.026):
                b.prism([(0.10, 0), (0.17, 0.045), (0.24, 0), (0.17, -0.045)], 0.006, Matrix.Translation((0, y, zc)) @ Matrix.Diagonal((s, 1, 1, 1)), "gold", ch=0)
        b.lathe([(0.040, L_ + 0.02), (0.020, L_ + 0.10), (0.0, L_ + 0.17)], 6, ["steel", "steel_l"])


def monk(b, S, B, trees, now):
    hip, ch, w, kn, el, sh = S["hip"], S["chest"], S["waist"], S["knee"], B["lowerarm.l"][0], B["upperarm.l"][0]
    robe, sash = trees["pl_robe"], trees["pl_sash"]
    # the crossing collar: two bands, one over the other, on an orange under-robe
    for s, out, pa in ((-1, 0.010, "robe_l"), (1, 0.022, "robe_l")):
        ps = []
        for k in range(9):
            t = k / 8
            a = s * (0.95 - 1.45 * t)
            z = S["neck"] - 0.02 + (w + 0.09 - S["neck"] + 0.02) * t ** 0.9
            p, n = g2.round_at(robe, (0, 0), a, z, 0.9)
            d = V((math.sin(a), -math.cos(a), 0))
            ps.append(d * min(V((p.x, p.y, 0)).length, 0.150 + 0.25 * t) + V((0, 0, p.z + (0.020 if k == 0 else 0))) + d * out)
        with b.at(None, "chest"):
            b.tube(ps, 0.030, 4, pa, flat=0.45, ref=(0, -1, 0))
            b.tube([p + V((0, -0.006, 0.026)) for p in ps], 0.012, 4, "under")
    # layered skirts: an under-hem, folds, a dark border with a pale line
    hem = kn - 0.25
    g2.girdle(b, robe, hem - 0.075, hem + 0.02, 18, 0.000, lambda k: "under" if k % 2 else "under_d", thick=0.03, far=0.9, lift=lambda a: 0.018 * math.sin(a * 5))
    g2.girdle(b, robe, hem + 0.004, hem + 0.070, 18, 0.010, "sash", thick=0.02, far=0.9)
    g2.girdle(b, robe, hem + 0.078, hem + 0.092, 18, 0.008, "robe_l", thick=0.012, far=0.9)
    for k in range(9):
        a = 0.35 + k / 9 * TAU
        ps = [g2.round_at(robe, (0, 0), a + 0.05 * math.sin(j + k), z, 0.9)[0] for j, z in enumerate((w - 0.10, hip - 0.15, kn + 0.05, hem + 0.11))]
        b.tube([p + V((math.sin(a), -math.cos(a), 0)) * 0.004 for p in ps], [0.008, 0.020, 0.026, 0.020], 4, "robe_l" if k % 2 else "robe", flat=0.8)
    for s, side in ((1, "l"), (-1, "r")):                    # sleeve borders
        n = 12
        ps = []
        for k in range(n + 1):
            t = k / n * TAU
            c = V((s * (el.x + 0.180), 0.0, el.z - 0.095))
            d = V((0, math.cos(t), math.sin(t) * 1.45))
            hit = robe.ray_cast(c + d * 0.6 - V((s * 0.012, 0, 0)), -d.normalized(), 0.75)[0]
            ps.append(hit if hit else c + d * 0.10)
        b.tube(ps, 0.022, 4, "sash", close=(False, False))
        b.tube([p - V((s * 0.030, 0, 0)) for p in ps], 0.009, 4, "robe_l", close=(False, False))
    # the sash: wound in bands, a knot, two hanging ends that swing
    for k, z in enumerate((w - 0.030, w + 0.016, w + 0.060)):
        g2.girdle(b, sash, z - 0.026, z + 0.026, 16, 0.010 + 0.006 * (k % 2), ("sash_d", "sash_l", "sash")[k], thick=0.02, far=0.9, lift=lambda a, k=k: 0.010 * math.sin(a + 2 * k))
    p, n = g2.round_at(sash, (0, 0), 0.55, w + 0.02, 0.9)
    with b.at(None, "hips"):
        b.ball(p + n * 0.030, (0.048, 0.036, 0.042), 1, "sash_l")
    for k, (dx, L_) in enumerate(((-0.012, 0.50), (0.040, 0.40))):
        q = p + n * 0.032 + V((dx, 0, -0.02))
        with b.at(None, "SASH"):
            n_ = 6
            rs = []
            for j in range(n_ + 1):
                t = j / n_
                c = q + V((0.03 * math.sin(t * 4 + k), -0.10 * t ** 0.6 - 0.01 * math.sin(t * 6), -L_ * t))
                hw = 0.030 + 0.012 * t
                rs.append([c + V((-hw, 0, 0)), c + V((0, -0.010, 0)), c + V((hw, 0, 0)), c + V((0, 0.010, 0))])
            b.rings(rs, ["sash", "sash_l", "sash", "sash_l", "sash", "gold"])
            for j in range(3):
                e = q + V((0.03 * math.sin(4 + k) + (j - 1) * 0.026, -0.10 - 0.01 * math.sin(6), -L_))
                b.tube([e, e + V((0, 0, -0.050))], [0.010, 0], 4, "gold")
    # big prayer beads, over one shoulder's width and down the chest
    n = 19
    for k in range(n):
        t = k / n * TAU
        a = 0.98 * math.sin(t) if math.cos(t) > 0 else math.pi - 1.05 * math.sin(math.pi - t) if False else 0
        front = -math.cos(t)
        z = S["neck"] - 0.045 - 0.31 * max(0, math.cos(t)) ** 1.25 - 0.02 * max(0, front)
        ang = math.sin(t) * 0.95 if math.cos(t) > 0 else (math.pi - math.asin(max(-1, min(1, math.sin(t)))) * 1.25)
        p, nn = g2.round_at(robe, (0, 0), ang, z, 0.9)
        big = 1.35 if k == 0 else 1.0
        with b.at(None, "chest"):
            d = V((math.sin(ang), -math.cos(ang), 0))
            b.ball(d * (min(V((p.x, p.y, 0)).length, 0.165) if math.cos(t) < 0.35 else V((p.x, p.y, 0)).length) + V((0, 0, p.z)) + d * 0.030, 0.0285 * big, 1, "jade" if k == 0 else "bead_l" if k % 3 == 0 else "bead")
    p, nn = g2.round_at(robe, (0, 0), 0, S["neck"] - 0.355, 0.9)
    with b.at(None, "chest"):
        b.tube([p + V((0, -0.030, -0.030)), p + V((0, -0.034, -0.105))], [0.012, 0.020], 6, "crimson")
    # wraps: forearms, hands (in hands()), shins and insteps
    an, knb = B["foot.l"][0], B["lowerleg.l"][0]
    wr = B["wrist.l"][0]
    for s, side in ((1, "l"), (-1, "r")):
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "lowerarm." + side):
            wound(b, V((wr.x - 0.165, el.y, el.z)), V((wr.x + 0.012, el.y, el.z)), 0.066, 0.052, 6)
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "lowerleg." + side):
            wound(b, V((an.x + 0.003, an.y + 0.004, an.z + 0.025)), V((an.x + 0.006, an.y + 0.022, an.z + 0.270)), 0.062, 0.084, 6)
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "foot." + side):
            for y in (-0.060, -0.110):
                b.tube([V((an.x + 0.005 + math.cos(t) * 0.080, y, 0.030 + math.sin(t) * 0.062)) for t in [math.pi * j / 6 for j in range(7)]], 0.016, 4, "linen", ref=(0, 1, 0))
    # ---- the sword: lacquer, cord on the grip, a square guard, a silk tie
    a, e = now.axis("pl_sheath", now.mid("pl_sheath") * 2 - now.mid("pl_hilt"))
    pm = now.mid("pl_pommel")
    M = frame_of(a, e, V((0, 0, 1)))
    L_ = (e - a).length
    with b.at(M, "hips"):
        bow = lambda t: 0.055 * t * t                                                          # noqa: E731
        pts = [V((-bow(t), 0, 0.012 + L_ * t)) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        b.tube(pts, [0.032, 0.031, 0.030, 0.029, 0.027, 0.020], 6, ["gold", "sheath", "sheath", "sheath", "gold"], flat=0.62, ref=(1, 0, 0))
        b.tube([V((-0.004, 0, 0.14)), V((-0.004, 0, 0.19))], 0.040, 6, "crimson", flat=0.7, ref=(1, 0, 0))
        b.tube([V((0.0, -0.036, 0.165)), V((-0.05, -0.050, 0.20)), V((-0.13, -0.040, 0.21))], [0.012, 0.012, 0.006], 4, "crimson_l")
        b.prism([(-0.050, -0.040), (0.050, -0.040), (0.058, 0), (0.050, 0.040), (-0.050, 0.040), (-0.058, 0)], 0.014, T(0, 0, 0, rx=90), "gold", ch=0.004)
        H = 0.300
        b.tube([V((0, 0, 0)), V((0.006, 0, -H))], [0.024, 0.022], 6, "linen", flat=0.75, ref=(1, 0, 0))
        for k in range(7):
            z = -0.030 - 0.038 * k
            for s in (-1, 1):
                b.prism([(0, 0.016), (0.014, 0), (0, -0.016), (-0.014, 0)], 0.005, T(0.001, s * 0.019, z), "sash_d", ch=0)
        b.lathe([(0.024, 0), (0.027, 0.014), (0.014, 0.034)], 6, "gold", T(0.006, 0, -H, rx=180))


def warlock(b, S, B, trees, now):
    hip, ch, w, kn, sh = S["hip"], S["chest"], S["waist"], S["knee"], B["upperarm.l"][0]
    bod, belt = trees["pl_bodice"], trees["pl_belt"]
    # bodice: boning, lacing over the red, a gold-edged top
    rolled(b, bod, ch + 0.118, 0.014, "gold", n=16, tilt=0.018, bone="chest", out=0.004)
    for s in (-1, 1):
        for a in (0.32, 0.85, 1.5):
            ps = [g2.round_at(bod, (0, 0), s * a, z, 0.9) for z in (w + 0.02, w + 0.12, ch - 0.09, ch + 0.02, ch + 0.09)]
            b.tube([p + n * 0.003 for p, n in ps], 0.0085, 4, "gold" if a < 0.5 else "bodice_l")
    for k in range(6):
        z = w + 0.045 + 0.062 * k
        l_, r_ = (g2.round_at(bod, (0, 0), s * 0.17, z + s * 0.012 * (-1) ** k, 0.9)[0] + V((0, -0.010, 0)) for s in (-1, 1))
        b.tube([l_, (l_ + r_) / 2 + V((0, -0.010, 0)), r_], 0.0065, 4, "linen")
    # the coat: open in front, high collar, lapels and lining in red, long skirts that split
    body = trees["pl_bodice"]
    rows = cape(b, body, ch + 0.10, 2.35, 1.38, ("coat", "coat_l", "coat_d", "lining_v"), flare=0.24, nx=18, ny=8, lift=0.030, hem="gold", tag="COAT")
    for s, i in ((1, 0), (-1, 18)):                          # red facing turned back down each front edge
        ps = [rows[j][i] for j in range(9)]
        with b.at(None, "COAT"):
            b.tube([p + V((0, -0.010, 0)) for p in ps], [0.030, 0.036, 0.034, 0.030, 0.030, 0.034, 0.036, 0.036, 0.030], 4, "lining_v", flat=0.45, ref=(0, -1, 0))
    n = 11
    vs, fs, ps = [], [], []
    for k in range(n + 1):                                   # collar, standing behind the head
        a = math.pi + (k / n * 2 - 1) * 1.55
        u = 1 - abs(k / n * 2 - 1)
        d = V((math.sin(a), -math.cos(a), 0))
        lo, hi = d * 0.155 + V((0, 0, ch + 0.13)), d * (0.235 + 0.02 * u) + V((0, 0.02, ch + 0.30 + 0.07 * u + (0.03 if k % 2 else 0)))
        vs += [lo, hi, hi - d * 0.018, lo - d * 0.018]
        if k:
            q = 4 * (k - 1)
            fs += [[q, q + 4, q + 5, q + 1], [q + 1, q + 5, q + 6, q + 2], [q + 2, q + 6, q + 7, q + 3]]
            ps += ["coat_l" if k % 2 else "coat", "gold", "lining_v"]
    with b.at(None, "chest"):
        b.raw(vs, fs, ps, 0.2)
    for s, side in ((1, "l"), (-1, "r")):                    # shoulders of the coat, puffed and slashed, on the arms
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "upperarm." + side):
            for k in range(10):
                t = k / 10 * TAU
                d = lambda x, r_: V((sh.x + x, math.cos(t) * r_, sh.z - 0.01 + math.sin(t) * r_))                     # noqa: E731
                b.tube([d(-0.040, 0.070), d(0.030, 0.118), d(0.095, 0.112), d(0.145, 0.076)], [0.026, 0.040, 0.038, 0.020], 4, "coat" if k % 2 else "lining_v" if k % 4 == 0 else "coat_l")
            b.tube([V((sh.x + 0.148, math.cos(t) * 0.080, sh.z - 0.01 + math.sin(t) * 0.080)) for t in [k / 9 * TAU for k in range(10)]], 0.013, 4, "gold", close=(False, False))
        el, wr = B["lowerarm.l"][0], B["wrist.l"][0]
        with b.at(Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else None, "lowerarm." + side):
            for x, r_ in ((el.x + 0.04, 0.074), (wr.x - 0.02, 0.060)):
                b.tube([V((x, el.y + math.cos(t) * r_, el.z + math.sin(t) * r_)) for t in [k / 9 * TAU for k in range(10)]], 0.010, 4, "gold", close=(False, False))
            b.prism([(-0.08, -0.020), (0.07, -0.016), (0.10, 0), (0.07, 0.016), (-0.08, 0.020)], 0.012, T(el.x + 0.16, el.y, el.z + 0.066, rx=-90), "lining_v", ch=0.003)
    boots(b, B, trees["pl_boot"], "bodice", "coat_d", "leather_l", top=-0.10)
    # belts: two, crossed, a chained book and phials
    g2.girdle(b, belt, w - 0.052, w - 0.006, 16, 0.008, "leather", thick=0.018, lift=lambda a: -0.02 * math.cos(a))
    pts = strap(b, belt, (-1.6, w - 0.02), (1.9, w - 0.05), -0.085, 0.034, "leather_l", n=12, out=0.022, studs="gold", bone="hips")
    p, n = g2.round_at(belt, (0, 0), 0, w - 0.045)
    with b.at(None, "hips"):
        g2.buckle(b, g2.facing(p + n * 0.024, n), 0.080, 0.080, "gold", tongue=False)
        b.ball(p + n * 0.026, (0.020, 0.014, 0.020), 1, "gem")
        p, n = g2.round_at(belt, (0, 0), 1.25, w - 0.05)     # the book of pacts, no lettering
        M = g2.facing(p + n * 0.070, n) @ T(0, 0, -0.135, ry=6)
        b.box((0.135, 0.050, 0.175), M, "page", ch=0.004)
        for s in (-1, 1):
            b.box((0.150, 0.012, 0.190), M @ T(0.004, s * 0.030, 0), "bodice", ch=0.004)
        b.box((0.014, 0.066, 0.190), M @ T(-0.074, 0, 0), "bodice_l", ch=0.004)
        for x, z in ((0.062, 0.080), (0.062, -0.080), (-0.050, 0.080), (-0.050, -0.080)):
            b.box((0.032, 0.016, 0.032), M @ T(x, -0.032, z), "gold", ch=0.004)
        b.prism([(0, 0.036), (0.030, 0), (0, -0.036), (-0.030, 0)], 0.014, M @ T(0.004, -0.038, 0), "gold", ch=0.004)
        b.ball(M @ V((0.004, -0.046, 0)), (0.013, 0.008, 0.016), 1, "gem")
        for x in (-0.03, 0.04):
            b.box((0.014, 0.014, 0.080), M @ T(x, 0.010, 0.125), "leather_l", ch=0.003)
        for k, a in enumerate((-0.75, -1.05)):               # phials
            p, n = g2.round_at(belt, (0, 0), a, w - 0.05)
            M = g2.facing(p + n * 0.040, n)
            b.lathe([(0.0, -0.125), (0.024, -0.115), (0.028, -0.080), (0.014, -0.045), (0.014, -0.025), (0.017, -0.022), (0.017, -0.006)], 7, ["jade" if k else "gem", "jade" if k else "gem", "jade" if k else "gem", "white", "wood_l", "wood_l"], M)
    # the tail's rings
    # ---- the staff: a twisted trunk, claws, a cut crystal that gives the light, shards round it
    a, e = now.axis("pl_staff", now.mid("pl_orb"))
    orb = now.mid("pl_orb")
    M = frame_of(a, orb, V((0, 1, 0)))
    L_, O = (e - a).length, (orb - a).length
    with b.at(M, "hand.r"):
        pts = [V((0.016 * math.sin(k * 1.3), 0.014 * math.cos(k * 1.7), L_ * k / 12)) if 0 < k < 12 else V((0, 0, L_ * k / 12)) for k in range(13)]
        b.tube(pts, [0.016 + 0.010 * k / 12 + (0.005 if k % 3 == 1 else 0) for k in range(13)], 6, lambda i, k: "ironwood_l" if (i + k) % 6 == 0 else "ironwood")
        b.lathe([(0.0, -0.05), (0.022, 0.0), (0.024, 0.05)], 6, "gold")
        for k in range(7):
            b.tube([V((0, 0, L_ * 0.40 + 0.036 * k)), V((0, 0, L_ * 0.40 + 0.026 + 0.036 * k))], 0.032, 6, "bodice_l" if k % 2 else "bodice")
        b.lathe([(0.030, L_ - 0.10), (0.046, L_ - 0.075), (0.046, L_ - 0.045), (0.034, L_ - 0.02)], 7, ["gold", "gold", "gold"])
        for k in range(4):
            t = k / 4 * TAU + 0.4
            d = V((math.cos(t), math.sin(t), 0))
            b.tube(k2.curve([V((0, 0, L_ - 0.03)) + d * 0.02, d * 0.125 + V((0, 0, L_ + 0.05)), d * 0.150 + V((0, 0, O + 0.02)), d * 0.085 + V((0, 0, O + 0.150)), d * 0.040 + V((0, 0, O + 0.185))], 8), [0.026, 0.026, 0.024, 0.021, 0.017, 0.013, 0.008, 0.0], 5, ["ironwood", "ironwood_l", "ironwood", "ironwood_l", "ironwood", "gold", "gold"])
        b.lathe([(0.0, O - 0.115), (0.062, O - 0.045), (0.078, O + 0.020), (0.052, O + 0.085), (0.0, O + 0.150)], 6, "orb")
        for k in range(3):
            t = k / 3 * TAU + 1.0
            c = V((math.cos(t) * 0.205, math.sin(t) * 0.205, O + 0.03 + 0.07 * (k - 1)))
            b.lathe([(0.0, -0.040), (0.017, 0.0), (0.0, 0.034)], 4, "orb", Matrix.Translation(c) @ T(ry=20 * k, rx=15))


DRESS = dict(bard=bard, fighter=fighter, monk=monk, warlock=warlock)
SKIP = {"pl_finger", "pl_thumb", "pl_buckle", "pl_coat"}


def build(who):
    col = rv.clear("v2_" + who)
    src = rv.shipped("party__" + who)
    rig0 = next(o for o in src if o.type == "ARMATURE")
    if rig0.animation_data:
        rig0.animation_data.action = None
    rig0.data.pose_position = "REST"
    bpy.context.view_layer.update()
    look = WHO[who]
    pl.colours()
    spec = pl.WHO[who]()
    S, P = spec["S"], spec["P"]
    U = rig0.matrix_world.copy()                             # rig units to the world
    scale = U.to_scale().x
    B = {x.name: (x.head_local.copy(), x.tail_local.copy()) for x in rig0.data.bones}
    now = Now(src, rig0)
    PL = Matrix.Translation((0, -0.012, S["neck"] + 0.045 + 0.20 * spec["hs"])) @ Matrix.Scale(spec["hs"], 4)
    b = k2.Build("v2_" + who, 5)
    b.at(T(s=scale))
    count = {}
    with g2.Temp():
        worn, hung = spec["dress"](S, B, P)
        import bmesh
        bm = bmesh.new()
        pl.torso(bm, S, P)
        for s in (-1, 1):
            pl.arm(bm, B, P, s, hand=False)
            pl.leg(bm, B, P, s, shoe=spec["shod"], foot=not spec["shod"])
        trunk = gl.lowpoly("v2_trunk", bm, 1200, voxel=0.011, soften=4)
        trees = {}
        for o in worn:
            tr = g2.tree_of(o)
            if kind(o) in ("pl_boot", "pl_greave", "pl_cuff", "pl_vambrace", "pl_glove"):
                trees.setdefault(kind(o), []).append(tr)
            else:
                trees[kind(o)] = tr
        gl.strip_under(trunk, worn)
        skin, lo, lip = look["skin"]
        b.take(trunk, lambda c, n, name, own: mix(skin, lo, 0.6) if n.z < -0.4 else skin, Matrix.Identity(4),
               keep=(lambda c, n: not S["knee"] - 0.22 < c.z < S["chest"]) if who == "monk" else None)
        for o in worn:
            b.take(o, shader(*look["paint"][kind(o)], look["inset"], S), Matrix.Identity(4))
        for o, bone in hung:
            if kind(o) in SKIP:
                continue
            tag = "TAIL" if kind(o).startswith("pl_tail") else bone
            b.take(o, shader(*look["paint"][kind(o)], look["inset"], S), Matrix.Identity(4), bone=tag)
        count["base"] = b.tris()
        DRESS[who](b, S, B, trees, now)
        count["layers and gear"] = b.tris() - sum(count.values())
        head(b, who, spec, PL, look)
        count["head"] = b.tris() - sum(count.values())
        if who == "warlock":
            hands(b, B, P, "coat_d", "coat", "coat_d")
        else:
            hands(b, B, P, skin, mix(skin, "white", 0.18), lo, "linen" if who == "monk" else None)
        count["hands"] = b.tris() - sum(count.values())
    # ---- bones
    W = lambda p: U @ V(p)                                                                     # noqa: E731
    F = spec["F"]
    new = {"jaw": ("head", W(PL @ V((0, -0.010, -0.075))), W(PL @ V((0, -0.150, -0.190))), (0, 0, 1))}
    hd, tip = B["hand.l"]
    palm = hd.lerp(tip, 0.35)
    for s, side in ((1, "l"), (-1, "r")):
        e = V((s * pl.EYE.x, pl.EYE.y, pl.EYE.z))
        for n in ("eye", "lid"):
            new[f"{n}.{side}"] = ("head", W(PL @ e), W(PL @ (e + V((0, -0.09, 0)))), (0, 0, 1))
        q = V((s * 0.080, -0.20, 0.090))
        new["brow." + side] = ("head", W(PL @ q), W(PL @ (q + V((s * 0.07, 0.0, 0.0)))), (0, 0, 1))
        k0 = palm + V((0.055 * P.get("arm", 1.0), 0, 0))
        m = lambda p: W((s * p.x, p.y, p.z))                                                   # noqa: E731
        new["fingers." + side] = ("hand." + side, m(k0), m(k0 + V((0.09, 0, -0.01))), (0, 0, 1))
    chain = dict(bard=("cape", "chest", (0, 0.20, S["shoulder"]), (0, 0.27, S["shoulder"] - 0.42), (0, 0.33, S["shoulder"] - 0.84)),
                 fighter=("cape", "chest", (0, 0.24, S["shoulder"]), (0, 0.34, S["shoulder"] - 0.66), (0, 0.42, S["shoulder"] - 1.34)),
                 monk=("sash", "hips", (0.12, -0.24, S["waist"]), (0.12, -0.32, S["waist"] - 0.24), (0.12, -0.34, S["waist"] - 0.48)),
                 warlock=("hair", "head", tuple(PL @ V((0, 0.17, -0.02))), tuple(PL @ V((0, 0.19, -0.30))), tuple(PL @ V((0, 0.15, -0.62)))))[who]
    new[chain[0] + ".1"] = (chain[1], W(chain[2]), W(chain[3]), None)
    new[chain[0] + ".2"] = (chain[0] + ".1", W(chain[3]), W(chain[4]), None)
    if who == "warlock":
        new["coat.1"] = ("hips", W((0, 0.18, S["hip"])), W((0, 0.26, S["knee"])), None)
        new["coat.2"] = ("coat.1", W((0, 0.26, S["knee"])), W((0, 0.34, S["ankle"])), None)
        new["tail.1"] = ("hips", W((0.06, 0.24, S["hip"] - 0.10)), W((0.26, 0.36, S["knee"] - 0.10)), None)
        new["tail.2"] = ("tail.1", W((0.26, 0.36, S["knee"] - 0.10)), W((0.47, 0.06, S["ankle"] + 0.22)), None)
    rig = g2.rig_copy(rig0, f"v2_{who}_rig", col, new)
    rig["figure"] = who
    b.__exit__()
    o = b.finish(col, ao=0.42, reach=0.07, edge=0.42, rise=0.10, jitter=0.05, sharp=30, rays=14)
    rv.settle([o])
    rig.data.pose_position = rig0.data.pose_position = "POSE"
    skins = [x for x in src if x.type == "MESH" and x.vertex_groups]
    inv, Pinv = U.inverted(), PL.inverted()
    pts, ws = [], []
    for sk in skins:
        nm = {g.index: g.name for g in sk.vertex_groups}
        for v in sk.data.vertices:
            pts.append(inv @ (U @ (rig0.matrix_world.inverted() @ (sk.matrix_world @ v.co))))
            ws.append({nm[g.group]: g.weight for g in v.groups if g.weight > 0.01})
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()

    def near(q):
        w, tot = {}, 0
        for _, i, d in kd.find_n(q, 6):
            k = 1 / (d + 0.006) ** 2
            tot += k
            for n, x in ws[i].items():
                w[n] = w.get(n, 0) + x * k
        return {n: x / tot for n, x in w.items()}
    sm = gl.smooth
    lipz = F.get("mouth_z", -0.118)

    def swing(q, a, c, names, top):
        t = (q - V(a)).dot(V(c) - V(a)) / (V(c) - V(a)).length_squared
        x, y = sm(t / 0.35), sm((t - 0.40) / 0.30)
        out = {n: v * (1 - x) for n, v in top.items()}
        out[names[0]] = out.get(names[0], 0) + x * (1 - y)
        out[names[1]] = out.get(names[1], 0) + x * y
        return out

    def extra(p, w, part):
        q = inv @ p
        if part == "FACE":                                   # the jaw takes what lies below the lips
            h = Pinv @ q
            y0, _ = pl.mouth_line(F, max(-1, min(1, h.x / F.get("mouth_w", 0.06))))
            front = sm((0.030 - h.y) / 0.13)
            low = sm((y0.z + 0.004 - h.z) / 0.012) if abs(h.x) < F.get("mouth_w", 0.06) * 1.1 and h.y < -0.10 else sm((lipz + 0.012 - h.z) / 0.055)
            neck = sm((h.z + 0.330) / 0.10) if h.y > -0.10 else 1.0
            k = front * low * neck
            return {"head": 1 - k, "jaw": k}
        if part == "HAIR":
            h = Pinv @ q
            return swing(h, (0, 0.17, -0.02), (0, 0.15, -0.62), ("hair.1", "hair.2"), {"head": 1.0})
        if part == "CAPE":
            return swing(q, chain[2], chain[4], ("cape.1", "cape.2"), {"chest": 1.0})
        if part == "SASH":
            return swing(q, chain[2], chain[4], ("sash.1", "sash.2"), {"hips": 1.0})
        if part == "TAIL":
            t = min(1.0, max(0.0, (q.x - 0.02) / 0.42)) if q.y > 0.05 else 1.0
            x, y = sm(t / 0.3), sm((t - 0.45) / 0.35)
            return {"hips": 1 - x, "tail.1": x * (1 - y), "tail.2": x * y}
        if part == "COAT":
            if q.z > S["waist"]:
                return near(q)
            side = "l" if q.x > 0 else "r"
            t = (S["waist"] - q.z) / (S["waist"] - S["ankle"])
            leg = 0.55 * sm(t / 0.4) * sm((0.16 - q.y) / 0.25)
            x, y = sm(t / 0.35), sm((t - 0.45) / 0.35)
            return {"hips": (1 - leg) * (1 - x), "coat.1": (1 - leg) * x * (1 - y), "coat.2": (1 - leg) * x * y, "upperleg." + side: leg * (1 - y), "lowerleg." + side: leg * y}
        if part == "TABS":
            k = 0.65 * sm((S["hip"] + 0.02 - q.z) / 0.25)
            if abs(q.x) < 0.09 and q.y < 0:
                f = 0.5 + q.x / 0.18
                return {"hips": 1 - k * 0.8, "upperleg.l": k * 0.8 * f, "upperleg.r": k * 0.8 * (1 - f)}
            return {"hips": 1 - k, "upperleg.l" if q.x > 0 else "upperleg.r": k}
        return w
    k2.skin(o, rig, b, skins, extra)
    print(who.upper(), rv.tris([o]), "triangles", count)
    return o, rig


# ---------------------------------------------------------------- the pictures
def face(rig, blink=0.0, brow=0.0, jaw=0.0, look=(0, 0)):
    from mathutils import Quaternion
    R = rig.data.bones
    def turn(name, axis, deg):
        pb = rig.pose.bones[name]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion(R[name].matrix_local.to_3x3().inverted() @ V(axis).normalized(), math.radians(deg))
    for s, sg in (("l", 1), ("r", -1)):
        turn("lid." + s, (1, 0, 0), 64 * blink)
        turn("eye." + s, (0, 0, 1), look[0])
        turn("brow." + s, (0, 1, 0), -brow * sg)
        pb = rig.pose.bones["brow." + s]
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ V((0, 0, 0.0013 * brow))
    turn("jaw", (1, 0, 0), jaw)


TEXT = dict(
    bard=("bard", "Teal vest edged in brass over a cream shirt, wine scarf and short cape, tabs over the hose, turned-down boots.", "A staved lute with a rosette, frets, pegs and four strings; a quiver of fletched arrows on a studded strap; a coin purse and a rolled song sheet."),
    fighter=("fighter", "Purple plate split into bands, lames and rims of steel, a fur collar, a crimson tabard and a ragged cape.", "The same great axe, same reach and grip: bevelled double blades with a bright cutting edge, a bound haft, gold inlay."),
    monk=("monk", "Yellow robe over an orange under-robe with a blue border, a wound sash with two loose ends, linen wraps on arms, hands and shins.", "Big prayer beads with a jade guide bead, and the sword: lacquered sheath, cord-wrapped grip, silk tie."),
    warlock=("warlock", "A long dark coat with a red lining and a standing collar, a laced wine bodice, puffed slashed shoulders, gold edging.", "A twisted staff holding a cut crystal with three loose shards, and a clasped book of pacts with two phials. The crystal is the colour today's orb is; the page adds the glow and the light."),
)


def shots(who, only=None):
    L = LETTER[who]
    new, rig = bpy.data.objects["v2_" + who], bpy.data.objects[f"v2_{who}_rig"]
    src = rv.shipped("party__" + who)
    now = [o for o in src if o.type == "MESH"]
    rig0 = next(o for o in src if o.type == "ARMATURE")
    slot = "party__" + who
    want = lambda i: not only or i in only                                                    # noqa: E731
    name, dress, gear = TEXT[who]
    def both(clip, f):
        g2.clip(rig0, clip, f, slot)
        g2.clip(rig, clip, f, slot)
        g2.at_frame(f)
    both("idle", 12)
    joint = lambda n, d=(0, 0, 0): tuple(V(rig.matrix_world @ rig.pose.bones[n].head) - rv.HOME + V(d))               # noqa: E731
    if want(L + "0"):
        rv.pair(L + "0", f"The {name}, whole", "Same person, same head, same skeleton and clips. " + dress, now, [new], (("three-quarter", dict(az=-30, el=8)), ("front", dict(az=0, el=6)), ("back", dict(az=155, el=10))), group="P", story=True)
        both("ready", 12)
        rv.pair(L + "0", f"The {name}, whole", None, now, [new], (("ready", dict(az=-20, el=8)),), fresh=False)
        both("idle", 12)
    hz = joint("head")
    for i, title, text, views, c, r in (
            ("1", "Head and hair", "The face is kept. Larger eyes with whites and a glint, lids, brows and jaw on their own bones, warmer nose and cheeks, hair in two values.", (("", dict(az=-24, el=5)), ("front", dict(az=0, el=2))), (hz[0], hz[1] - 0.02, hz[2] + 0.13), 0.135),
            ("2", "Upper outfit", dress, (("", dict(az=-22, el=6)),), joint("chest", (0, -0.02, 0.0)), 0.19),
            ("3", "Lower outfit", dress, (("", dict(az=-22, el=6)),), joint("lowerleg.r", (0.08, 0, 0.04)), 0.25),
            ("4", "Hands", "Palm, knuckles, four jointed fingers and a thumb; one new bone a hand opens and closes the grip.", (("", dict(az=-50, el=12)),), joint("hand.r", (0, 0, -0.03)), 0.075)):
        if want(L + i):
            rv.pair(L + i, title, text, now, [new], tuple((l, dict(v, focus=g2.ball_points(c, r))) for l, v in views), group="P", size=(520, 520))
    if want(L + "5"):
        both("idle", 12)
        vs = {"bard": ((joint("chest", (0, -0.08, -0.02)), 0.23, -15, 8), (joint("chest", (-0.05, 0.1, 0.05)), 0.22, 160, 10)), "fighter": ((joint("hand.r", (0.0, 0.12, 0.20)), 0.36, -25, 8),),
              "monk": ((joint("hips", (0.10, 0.10, 0.0)), 0.30, 75, 8), (joint("chest", (0, -0.05, 0.02)), 0.16, 0, 6)), "warlock": ((joint("hand.r", (0, 0, 0.42)), 0.19, -20, 6), (joint("hips", (0.10, -0.02, 0)), 0.16, 40, 8))}[who]
        for k, (c, r, az, el) in enumerate(vs):
            rv.pair(L + "5", "Own gear", gear, now, [new], ((("", "second view")[k], dict(az=az, el=el, focus=g2.ball_points(c, r))),), group="P", size=(520, 520), fresh=k == 0)
    if want(L + "6"):
        g2.freeze(rig)
        for k, (label, kw) in enumerate((("rest", {}), ("blink", dict(blink=1)), ("brows up", dict(brow=16)), ("brows down", dict(brow=-14)), ("jaw open", dict(jaw=17)), ("eyes left", dict(look=(26, 0))))):
            face(rig, **kw)
            bpy.context.view_layer.update()
            rv.pair(L + "6", "What the face can do", "Poses, not animation yet: lids, brows, jaw and eyes on bones of their own.", [], [new], ((label, dict(az=-12, el=2, focus=g2.ball_points((hz[0], hz[1] - 0.05, hz[2] + 0.12), 0.095))),), group="P", size=(360, 360), fresh=k == 0, tb=0)
    g2.rest(rig, rig0)


if __name__ == "__main__" or os.environ.get("GG_RUN") == "party":
    os.environ["GG_RUN"] = ""
    whos = os.environ.get("GG_WHO", "bard fighter monk warlock").split()
    steps = os.environ.get("GG_STEPS", "build shots").split()
    ids = os.environ.get("GG_IDS", "").split()
    for w_ in whos:
        if "build" in steps:
            build(w_)
        if "shots" in steps:
            with rv.studio():
                shots(w_, [LETTER[w_] + i for i in ids] or None)
            rv.look_sheet([LETTER[w_] + i for i in (ids or "0123456")], os.path.join(rv.WORK, w_ + ".jpg"), cell=int(os.environ.get("GG_CELL", "300")), cols=3, stories=True, max_views=9)
