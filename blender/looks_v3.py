"""How the smooth figures are painted: every colour, and the brushwork all of them share.

A material is three values (deep, base, light). What decides between them, everywhere: how buried a spot is, whether the
form turns out or in there, how far it looks up, and a slow wander so that no large surface is one flat colour. On top
of that each piece paints its own features (lips, brows, nails, seams, wear).
"""
import numpy as np

import hand_v3 as hv
import sdf_v3 as s

F = np.float32


def hexa(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)


def mix(a, b, t):
    t = np.asarray(t, F)
    return a + (b - a) * (t[:, None] if t.ndim == 1 else t)


def over(c, col, t):
    """Paint col on c with strength t."""
    return mix(c, hexa(col) if isinstance(col, str) else col, np.clip(t, 0, 1))


def glaze(c, col, t):
    """A thin layer: darkens and tints."""
    k = hexa(col) if isinstance(col, str) else col
    return mix(c, c * k, np.clip(t, 0, 1))


SKIN = dict(
    human=("#8f4f38", "#d79a73", "#f3c8a0"), gm=("#94553b", "#dba27a", "#f7d4b0"),
    goblin=("#3a5220", "#7a9a38", "#b3c65c"), fighter=("#3a5e2a", "#6f9c45", "#a5c468"),
)
WARM = dict(human="#d9705a", gm="#d07a5a", goblin="#b98a42", fighter="#b9844a")
NAIL = dict(human=("#c98873", "#f2c4ae", "#fff0e4"), gm=("#c08069", "#efbfa6", "#ffeee0"), goblin=("#2b1f1b", "#54423a", "#a08a78"), fighter=("#4a3f2c", "#94855c", "#d8cb9c"))

CLOTH = dict(                                               # deep, base, light
    hood=("#2b1d15", "#5f4431", "#927056"), rust=("#6e2a18", "#b9532b", "#e08a4e"), lining=("#120c0a", "#241814", "#3a2a22"), trim=("#38261a", "#765740", "#a98a68"), patch=("#5f4a2c", "#a88b54", "#d3bb80"),
    jerkin=("#36190f", "#6e3820", "#a8633a"), breeches=("#2b2530", "#584c5c", "#867886"), wrap=("#8a744f", "#d3bf92", "#f5e9c8"), belt=("#1d110c", "#3f271a", "#7a5236"), strap=("#1d110c", "#38231a", "#6e4a32"),
    bracer=("#2c1710", "#56321f", "#93603c"), brass=("#6e4413", "#d19a38", "#ffe9a0"), lace=("#7a5a34", "#cba56a", "#f2dcae"), pouch=("#5a3216", "#a4652f", "#d99c5c"), flap=("#4a2812", "#854c23", "#bd7f45"), rope=("#86683a", "#c9a868", "#eed9a2"),
)

HANDS = dict(
    human=hv.make(),
    gm=hv.make(),
    goblin=hv.make(claw=True, bone=1.1, meat=0.94, base=((0.92, -0.345, 0.010), (1.00, -0.115, 0.045), (0.95, 0.120, 0.030), (0.84, 0.335, -0.020)), fan=(-13, -4, 6, 18), long=(0.90, 1.02, 0.92, 0.70),
                   fat=((0.146, 0.136, 0.116, 0.100), (0.149, 0.139, 0.118, 0.102), (0.142, 0.132, 0.112, 0.097), (0.126, 0.115, 0.098, 0.086)),
                   thumb=((0.20, -0.23, -0.090), (0.55, -0.53, -0.165), (0.87, -0.72, -0.185), (1.12, -0.84, -0.185)), tfat=(0.190, 0.166, 0.150, 0.114)),
    fighter=hv.make(meat=1.12, bone=0.9, base=((0.92, -0.345, 0.010), (0.99, -0.115, 0.045), (0.94, 0.120, 0.030), (0.84, 0.335, -0.020)), long=(0.78, 0.87, 0.79, 0.62),
                    fat=((0.150, 0.138, 0.124, 0.104), (0.154, 0.142, 0.127, 0.106), (0.147, 0.135, 0.121, 0.101), (0.130, 0.119, 0.106, 0.089)), tfat=(0.205, 0.178, 0.160, 0.122)),
)


def body(mat, P, N, ao, bd, f=6.0, wander=0.10, up=0.16, crease=1.0, edge=1.0, seed=0):
    """The three values, blended."""
    d, b, l = (hexa(x) for x in mat)
    n = s.noise(P, f, seed) * 0.65 + s.noise(P, f * 2.3, seed + 3) * 0.35
    t = 0.5 + up * N[:, 2] + (n - 0.5) * 2 * wander + 0.9 * edge * np.clip(bd, 0, 0.3) - 1.1 * crease * np.clip(-bd, 0, 0.4) - 0.75 * crease * (1 - ao)
    t = np.clip(t, 0, 1)
    c = np.where((t < 0.5)[:, None], mix(d, b, s.step(0, 0.5, t)), mix(b, l, s.step(0.5, 1, t)))
    return c


def paint_hand(P, N, field, who, L=None):
    """Skin with a warmer palm and knuckles, dark folds, and nails with a pale edge and a moon."""
    L = L or s.parts(field, P)
    f = s.solid(field)
    ao = s.occlusion(f, P, N, 0.22)
    bd = s.bend(f, P, 0.03)
    k = s.step(0.05, 0.0, L["_bed"])                                                            # the groove round a nail is thin: do not let it go black
    ao, bd = ao + (1 - ao) * 0.75 * k, bd * (1 - 0.85 * k)
    c = body(SKIN[who], P, N, ao, bd, 4.0, 0.12, up=0.10)
    palm = s.step(0.10, -0.55, N[:, 2])
    pale = {"goblin": "#c9cf74", "fighter": "#a9b865"}.get(who, "#f3bfa0")
    c = over(c, pale, palm * 0.45 * ao)
    c = over(c, WARM[who], L["_knuckle"] * 0.20 * (1 - palm))
    tip = np.exp(-(np.maximum(L["_bed"], 0) / 0.16) ** 2)
    c = over(c, WARM[who], tip * 0.28)
    c = glaze(c, mix(hexa(SKIN[who][0]), hexa(SKIN[who][1]), F(0.45)), L["_crease"] * 0.42)
    c = glaze(c, "#8a6a5a" if who in ("gm", "human") else "#5f7040", s.step(0.026, 0.0, L["_bed"]) * (0.30 if who in ("gm", "human") else 0.45))
    if who in ("goblin", "fighter"):
        k = s.spots(P, 7.0, 0.30, 2) * s.step(0, 0.5, N[:, 2]) * s.step(1.0, 0.4, P[:, 0])
        c = glaze(c, "#8fa858", k * 0.32)
    nail = L["nail"] < L["skin"]
    if not HANDS[who]["claw"]:                                  # a flat nail is drawn, not found: a clean rounded plate
        k, line = np.zeros(len(P), F), np.zeros(len(P), F)
        for nm, J, U, fat in hv.digits(HANDS[who]):
            u, r = s.unit(J[3] - J[2]), fat[3]
            q = P - J[3]
            x, y = q @ u / r + 0.02, q @ np.cross(U[2], u) / r / (0.86 if nm == "thumb" else 0.80)
            e = (np.abs(x) ** 3 + np.abs(y) ** 3 + 1e-9) ** (1 / 3)
            top = s.step(0.15, 0.35, q @ U[2] / r) * (s.norm(q) < 2.2 * r)
            k = np.maximum(k, s.step(1.03, 0.95, e) * top)
            line = np.maximum(line, np.exp(-((e - 1.06) / 0.07) ** 2) * top)
        c = glaze(c, "#7a4a3a" if who in ("gm", "human") else "#4c5a34", 0.28 * line)
        nail, plate = k > 0.02, k
    if nail.any():
        d, b, l = (hexa(x) for x in NAIL[who])
        n = np.zeros((len(P), 3), F) + b
        H = HANDS[who]
        for nm, J, U, fat in hv.digits(H):
            k = nail & (s.norm(P - J[3]) < fat[3] * 3.4)
            u, r = s.unit(J[3] - J[2]), fat[3]
            a = ((P - J[3]) @ u / r)[k]
            q = np.zeros((k.sum(), 3), F) + b
            if H["claw"]:
                q = mix(np.tile(b, (len(a), 1)), d, s.step(0.3, 1.7, a))
                q = mix(q, l, 0.75 * np.exp(-((((P - J[3]) @ np.cross(U[2], u) / r)[k] - 0.10) / 0.16) ** 2) * s.step(-0.5, 0.1, a) * s.step(2.4, 1.2, a) * (N[k] @ U[2] > 0.2))
                q = mix(q, l, 0.5 * s.step(0.0, -0.6, a))
            else:
                q = mix(q, l, s.step(0.72, 0.80, a) * 0.95)                             # the pale edge
                q = mix(q, l, 0.55 * s.step(-0.72, -0.92, a))                          # the moon
                q = mix(q, d, 0.35 * s.step(0.55, 1.0, np.abs(((P - J[3]) @ np.cross(U[2], u) / r)[k]) / 0.8))
                q = mix(q, l, 0.4 * np.exp(-((((P - J[3]) @ np.cross(U[2], u) / r)[k] - 0.22) / 0.12) ** 2))
            n[k] = q
        n = n * (0.70 + 0.30 * ao[:, None])
        c = np.where(nail[:, None], n, c) if HANDS[who]["claw"] else mix(c, n, plate)
    return c
