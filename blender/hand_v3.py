"""One hand for all three figures: four fingers and a thumb, each jointed, with nails or claws, and a palm with pads.

Built once as the left hand, palm down: x runs from the wrist to the fingertips, the thumb is on the -y side, z is the
back of the hand, and the palm (wrist to the middle knuckle) is one long. The right hand is its mirror image.
"""
import numpy as np

import sdf_v3 as s
from sdf_v3 import A, F

NAMES = ("index", "middle", "ring", "little")

HUMAN = dict(
    base=((0.93, -0.315, 0.010), (1.00, -0.105, 0.045), (0.95, 0.110, 0.030), (0.85, 0.310, -0.020)),
    fan=(-11, -3, 5.5, 15), long=(0.84, 0.94, 0.86, 0.66), split=(0.45, 0.30, 0.25), bow=(5, 13, 22),
    fat=((0.134, 0.122, 0.107, 0.088), (0.137, 0.125, 0.110, 0.090), (0.131, 0.119, 0.104, 0.086), (0.114, 0.102, 0.090, 0.075)),
    thumb=((0.20, -0.22, -0.090), (0.54, -0.50, -0.165), (0.83, -0.675, -0.185), (1.05, -0.775, -0.185)), tfat=(0.185, 0.156, 0.138, 0.104),
    meat=1.0, claw=False, bone=0.6, arm=(0.62, 0.225))


def make(**kw):
    return dict(HUMAN, **kw)


def bones(H):
    """name: list of joints, and each one's up (toward the nail)."""
    out = {}
    for i, n in enumerate(NAMES):
        p = A(*H["base"][i])
        a = np.radians(H["fan"][i])
        pts, ups = [p], []
        for k in range(3):
            b = np.radians(H["bow"][k])
            d = A(np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), -np.sin(b))
            pts.append(pts[-1] + d * H["long"][i] * H["split"][k])
            ups.append(A(np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)))
        out[n] = (np.array(pts, F), np.array(ups, F))
    t = np.array(H["thumb"], F)
    up = []
    for k in range(3):
        up.append(s.frame(t[k + 1] - t[k], H.get("tup", (-0.35, -0.45, 0.82)))[2])
    out["thumb"] = (t, np.array(up, F))
    return out


def digits(H):
    J = bones(H)
    return [(n, *J[n], H["fat"][i]) for i, n in enumerate(NAMES)] + [("thumb", *J["thumb"], H["tfat"])]


def field(P, H, wrist=True):
    """The hand's named distances: skin, nail, and what the paint needs to know (names that start with _)."""
    m = H["meat"]
    # ---- the palm: four long bones side by side in one flesh
    palm = None
    for (x, y, z), r in zip(H["base"], (0.140, 0.142, 0.136, 0.122)):
        d = s.cone(P, (0.10, y * 0.52, -0.015), (x - 0.03, y * 0.98, z - 0.028), 0.165, r)
        palm = d if palm is None else s.smin(palm, d, 0.10)
    t = H["thumb"]
    R = s.frame(A(*t[1]) - A(*t[0]))
    ball = s.ell(P, (0.36, -0.285, -0.120), A(0.34, 0.185, 0.165) * m, R)
    heel = s.ell(P, (0.38, 0.225, -0.115), A(0.34, 0.150, 0.125) * m)
    palm = s.smin(palm, ball, 0.10)
    palm = s.smin(palm, heel, 0.09)
    for x, y, z in H["base"]:
        palm = s.smin(palm, s.ell(P, (x - 0.075, y * 0.97, z - 0.125), A(0.105, 0.088, 0.066) * m), 0.06)
    palm = s.smax(palm, -s.ell(P, (0.585, 0.01, -0.270), (0.270, 0.150, 0.100)), 0.10)
    web = s.cone(P, A(*t[1]) * 0.80 + A(0.05, 0.03, 0.02), A(*H["base"][0]) - A(0.20, 0.03, 0.05), 0.075, 0.085)
    palm = s.smin(palm, web, 0.16)
    if wrist:
        q = P * A(1, 0.80, 1.12)
        palm = s.smin(palm, s.cone(q, (-H["arm"][0], 0, 0.0), (0.12, 0, -0.01), H["arm"][1], 0.195), 0.12)
        palm = s.smax(palm, -(P[:, 0] + H["arm"][0]), 0.02)
    # ---- the digits
    skin, nail, crease, knuckle, own, near = palm, None, np.zeros(len(P), F), np.zeros(len(P), F), np.zeros(len(P), F), np.full(len(P), 9.0, F)
    bed = np.full(len(P), 9.0, F)
    fingers = None
    for i, (n, J, U, fat) in enumerate(digits(H)):
        th = n == "thumb"
        d = s.chain(P, J, fat, 0.02)
        tip = J[3] - s.unit(J[3] - J[2]) * fat[3] * 0.25
        d = s.smin(d, s.ell(P, tip - U[2] * fat[3] * 0.12, A(1.15, 1.03, 0.98) * fat[3], s.frame(J[3] - J[2], U[2])), 0.05)       # the pad of the tip
        for k in (1, 2):
            u = s.unit(J[k + 1] - J[k - 1])
            up = s.unit(U[k - 1] + U[min(k, 2)])
            r = fat[k]
            d = s.smin(d, s.ell(P, J[k] + up * r * 0.16, (r * 1.06, r * 1.03, r * 0.95), s.frame(u, up)), 0.04)                    # the joint
            q = P - J[k]
            a, b = q @ u, q @ up / r
            c = np.hypot(q @ np.cross(up, u), q @ up)
            close = 1 - s.step(r * 1.25, r * 1.7, c)
            fold = np.exp(-(a / (0.020 + 0.05 * r)) ** 2) * s.step(0.25, -0.35, b) * close
            back = (np.exp(-((a - 0.18 * r) / (0.13 * r)) ** 2) + np.exp(-((a + 0.20 * r) / (0.13 * r)) ** 2)) * s.step(0.45, 0.85, b) * close
            if not (th and k == 1):
                d = d + 0.014 * fold + 0.004 * back
                crease = np.maximum(crease, np.maximum(0.80 * fold, 0.20 * back))
                knuckle = np.maximum(knuckle, np.exp(-(a / (0.9 * r)) ** 2) * s.step(0.1, 0.9, b) * close)
        # the nail, or the claw, set in a groove of its own
        u, v = s.unit(J[3] - J[2]), U[2]
        r = fat[3]
        R = s.frame(u, v)
        if H["claw"]:
            c0 = J[3] - u * r * 0.55 + v * r * 0.46
            line = [c0, c0 + u * r * 1.05 + v * r * 0.24, c0 + u * r * 1.95 + v * r * 0.10, c0 + u * r * 2.75 - v * r * 0.42]
            e, _ = s.tube(P, line, [r * 0.50, r * 0.56, r * 0.36, r * 0.05], 9)
            root = s.ell(P, c0 + u * r * 0.10 + v * r * 0.02, (r * 0.92, r * 0.80, r * 0.62), R)
            d = s.smin(d, root - 0.004, 0.03)                                          # the flesh that holds it
            d = s.smax(d, -(e - 0.010), 0.018)
        else:
            c0 = J[3] - u * r * 0.12 + v * r * 0.40
            q = s.local(P, c0, R)
            w = r * (0.90 if th else 0.86)
            plate = s.ell(P, c0, (r * 1.36, w, r * 0.68), R)
            plate = s.smax(plate, (np.abs(q[:, 0] - r * 0.06) - r * 1.06), 0.03)
            e = s.smax(plate, -(q[:, 2] - r * 0.10), 0.01)
            d = s.smin(d, e + 0.004, 0.022)                                            # a low swelling; its edge is painted (looks_v3)
            e = e + 9.0
        nail = e if nail is None else np.minimum(nail, e)
        bed = np.minimum(bed, e if H["claw"] else e - 9.0)
        c = d < near
        own = np.where(c, i, own)
        near = np.minimum(near, d)
        fingers = d if fingers is None else np.minimum(fingers, d)
        # flesh from the finger into the palm; not from finger to finger
        reach = 0.075 if not th else 0.12
        skin = np.minimum(skin, s.smin(palm, d, reach))
        # the knuckle on the back of the hand
        if not th:
            kn = s.ell(P, J[0] + A(-0.02, 0, fat[0] * 0.55), (fat[0] * 1.05, fat[0] * 0.80, fat[0] * 0.62))
            skin = s.smin(skin, kn, 0.05)
            knuckle = np.maximum(knuckle, np.exp(-(np.maximum(kn, 0) / 0.05) ** 2) * (P[:, 2] > 0))
            ten = s.cone(P, (0.20, J[0][1] * 0.45, 0.135), J[0] + A(-0.10, 0, 0.115), 0.022, 0.030)
            skin = s.smin(skin, ten, 0.035 * H["bone"] + 0.01)
    # ---- the lines of the palm
    lines = np.zeros(len(P), F)
    under = s.step(0.0, -0.08, P[:, 2])
    for pts in (((0.72, 0.37, -0.16), (0.76, 0.12, -0.18), (0.91, -0.13, -0.16)), ((0.78, -0.34, -0.16), (0.62, -0.02, -0.18), (0.40, 0.16, -0.18)), ((0.78, -0.36, -0.14), (0.55, -0.12, -0.18), (0.18, -0.06, -0.18))):
        c = s.curve(pts, 9)[:, :2]
        d = np.full(len(P), 9.0, F)
        for a, b in zip(c[:-1], c[1:]):
            d = np.minimum(d, s.along(P[:, :2], a, b)[1])
        lines = np.maximum(lines, np.exp(-(d / 0.018) ** 2) * under)
    skin = skin + 0.009 * lines
    return dict(skin=skin, nail=nail, _crease=np.maximum(crease, 0.60 * lines), _knuckle=knuckle, _digit=own, _near=near, _bed=bed, _palm=palm)


def weights(P, H):
    """Which bones carry a point: hand, and three to a digit (index.1 .. thumb.3)."""
    D = digits(H)
    names = ["hand"] + [f"{n}.{k}" for n, *_ in D for k in (1, 2, 3)]
    W = np.zeros((len(P), len(names)), F)
    d = np.stack([s.chain(P, J, fat) for _, J, _, fat in D], 1)
    who = d.argmin(1)
    for i, (n, J, U, fat) in enumerate(D):
        k = who == i
        if not k.any():
            continue
        p = P[k]
        w = np.ones(len(p), F)
        w0 = []
        for j in range(3):
            u = s.unit(J[j + 1] - J[max(j - 1, 0)]) if j else s.unit(J[1] - J[0])
            a = (p - J[j]) @ u
            b = fat[j] * (0.55 if j else (0.9 if n != "thumb" else 1.0))
            w0.append(s.step(-b, b, a))
        far = 1 - s.step(0.02, 0.11, d[k, i] if n != "thumb" else d[k, i] * 0.7)       # the palm between does not follow
        a1 = w0[0] * np.maximum(far, w0[1])
        c = 1 + i * 3
        W[k, c] = a1 * (1 - w0[1])
        W[k, c + 1] = a1 * w0[1] * (1 - w0[2])
        W[k, c + 2] = a1 * w0[1] * w0[2]
        W[k, 0] = 1 - a1
    return names, W


REACH = ((-0.72, -1.05, -0.45), (2.20, 0.75, 0.42))

GRIP = dict(                                                  # degrees toward the palm at the three joints, and the spread taken out
    open=dict(f=(0, 0, 0), t=(0, 0, 0), close=0.0),
    relaxed=dict(f=(18, 26, 16), t=(6, 8, 10), close=0.45, more=(0, 5, 10, 14)),
    fist=dict(f=(70, 88, 52), t=(26, 24, 30), close=0.9),
)
