"""A hand of quads: a palm in rows, four fingers and a thumb each a tube of eight, three rings at every joint, the web
between two fingers shared by both. It lies on hand_v3's form (the bones, pads, knuckles, creases and nails of a real
hand) in that form's own measure: the palm is one long, x runs to the fingertips, the thumb is at -y, the back is up."""
import numpy as np

import base_v4 as b
import hand_v3 as hv
import sdf_v3 as s
from sdf_v3 import A, F

ALONG = (0.62, 0.80, 0.91, 1.00, 1.12, 1.48, 1.84, 2.00, 2.18, 2.55, 2.86)
THUMB = (0.88, 1.00, 1.14, 1.50, 1.84, 2.00, 2.18, 2.55, 2.86)
ROUND = np.radians([0, 45, 90, 135, 180, 225, 270, 315])


def hand(H, wrist=-0.34):
    J = hv.bones(H)
    O, D, dg, al, q, over = [], [], [], [], [], []                                                # over: 1 for a face on the back of the hand

    def add(o, d, finger=-1, u=0.0):
        O.append(A(*o)), D.append(s.unit(A(*d))), dg.append(finger), al.append(u)
        return len(O) - 1
    base = np.array(H["base"], F)
    n = hv.NAMES
    ys = lambda x: np.interp(x, (-0.4, 0.0, 0.45, 0.95), (0.62, 0.70, 0.86, 1.0))                  # noqa: E731
    bc = base[:, 1]
    bd = np.concatenate([[bc[0] - 0.115], (bc[1:] + bc[:-1]) / 2, [bc[3] + 0.100]])               # the lines between fingers
    rows = []
    for x in (wrist, -0.16, 0.05, 0.34, 0.64, 0.80):
        k = ys(x)
        c = -0.03 if x > 0 else 0.0
        top, bot = [], []
        for i in range(4):
            top += [bd[i], bc[i]]
            bot += [bd[i], bc[i]]
        top += [bd[4]]
        bot += [bd[4]]
        r = [add((x + 0.10 * (abs(y) < 0.2) * (x > 0.5), y * k * 0.72, c), (0, y * 0.75, 1)) for y in top]
        r += [add((x, bd[4] * k * 0.55, c - 0.02), (0, 1, 0))]
        r += [add((x, y * k * 0.72, c), (0, y * 0.75, -1)) for y in bot[::-1]]
        r += [add((x, bd[0] * k * 0.55, c - 0.02), (0, -1, 0))]
        rows.append(r)
    m = len(rows[0])                                                                              # 20: nine over, one side, nine under, one side
    hole = {(2, 19), (2, 18), (3, 19), (3, 18)}                                                  # where the thumb comes out: two by two about the side
    for r in range(len(rows) - 1):
        for i in range(m):
            if (r, i) in hole:
                continue
            q.append([rows[r][i], rows[r][(i + 1) % m], rows[r + 1][(i + 1) % m], rows[r + 1][i]])
            over.append(i < 9 or i == 19)
    # ---- the web: over and under lines shared by neighbours
    wt, wb, wm = [], [], []
    for i in range(5):
        if 0 < i < 4:
            p = (J[n[i - 1]][0][0] + J[n[i]][0][0]) / 2
            d = s.unit(J[n[i - 1]][0][1] - J[n[i - 1]][0][0] + J[n[i]][0][1] - J[n[i]][0][0])
            o = p + d * 0.06
            wt.append(add(o, d * 0.55 + A(0, 0, 1))), wb.append(add(o + A(0, 0, -0.03), d * 0.85 + A(0, 0, -1))), wm.append(add(o, d))
        else:
            f = 0 if i == 0 else 3
            j, up = J[n[f]]
            o = j[0] + (j[1] - j[0]) * 0.20
            sd = np.cross(up[0], s.unit(j[1] - j[0])) * (-1 if i == 0 else 1)
            wt.append(add(o, up[0] + sd, f, 0.2)), wb.append(add(o, -up[0] + sd, f, 0.2)), wm.append(add(o, sd, f, 0.2))
    ct, cb = [], []
    for f in range(4):
        j, up = J[n[f]]
        o = j[0] + (j[1] - j[0]) * 0.16
        ct.append(add(o, up[0], f, 0.16)), cb.append(add(o + (j[1] - j[0]) * 0.18, -up[0], f, 0.3))
    last = rows[-1]
    front = []
    for i in range(4):
        front += [wt[i], ct[i]]
    front += [wt[4], wm[4]]
    for i in range(3, -1, -1):
        front += [wb[i + 1], cb[i]]
    front += [wb[0], wm[0]]
    for i in range(m):
        q.append([last[i], last[(i + 1) % m], front[(i + 1) % m], front[i]])
        over.append(i < 9 or i == 19)

    # ---- the fingers
    def digit(f, name, first, along):
        j, up = J[name]
        prev = first
        turn = 0
        if f == 4:                                                                                # which of the eight comes first, so nothing is wrung
            t, v = s.unit(j[1] - j[0]), up[0]
            sd = s.unit(np.cross(v, t))
            g = np.array([O[i] + D[i] * 0.17 for i in first]) - (j[0] + (j[1] - j[0]) * along[0])
            th = np.arctan2(g @ sd, g @ v)
            turn = min(range(8), key=lambda k: sum(1 - np.cos(ROUND[(i + k) % 8] - th[i]) for i in range(8)))
        RD = np.roll(ROUND, -turn)
        top_ = [np.cos((RD[i] + np.radians(22.5))) > 0 for i in range(8)]
        for u in along:
            k = min(int(u), 2)
            o = j[k] + (j[k + 1] - j[k]) * (u - k)
            jn = round(u)
            t = s.unit(j[k + 1] - j[k])
            v = up[k]
            if abs(u - jn) < 0.3 and 0 < jn < 3:                                                 # at a joint a ring stands half way between the two bones
                w = 0.5 + (u - jn) / 0.6
                t = s.unit(b.lerp(s.unit(j[jn] - j[jn - 1]), s.unit(j[jn + 1] - j[jn]), w))
                v = s.unit(b.lerp(up[jn - 1], up[jn], w))
            sd = s.unit(np.cross(v, t))
            ring = [add(o, v * np.cos(a) + sd * np.sin(a) + t * (0.25 if u > 2.8 else 0), f, u) for a in RD]
            for i in range(8):
                q.append([prev[i], prev[(i + 1) % 8], ring[(i + 1) % 8], ring[i]])
            over.extend(top_)
            prev = ring
        t, v = s.unit(j[3] - j[2]), up[2]
        sd = s.unit(np.cross(v, t))
        ring = [add(j[3] - t * 0.02, t * 1.25 + (v * np.cos(a) + sd * np.sin(a)) * 0.85, f, 3.0) for a in RD]
        for i in range(8):
            q.append([prev[i], prev[(i + 1) % 8], ring[(i + 1) % 8], ring[i]])
        over.extend(top_ + [True, False, False])
        q.append([ring[0], ring[1], ring[2], ring[3]]), q.append([ring[0], ring[3], ring[4], ring[7]]), q.append([ring[4], ring[5], ring[6], ring[7]])
    for f in range(4):
        digit(f, n[f], [ct[f], wt[f + 1], wm[f + 1], wb[f + 1], cb[f], wb[f], wm[f], wt[f]], ALONG)
    r2, r3, r4 = rows[2], rows[3], rows[4]
    top, side, bot = 0, 19, 18
    digit(4, "thumb", [r3[top], r4[top], r4[side], r4[bot], r3[bot], r2[bot], r2[side], r2[top]], THUMB)
    dg, al = np.array(dg, F), np.array(al, F)
    fat = np.array([H["fat"][int(f)][min(int(round(u)), 3)] if f < 4 else H["tfat"][min(int(round(u)), 3)] for f, u in zip(np.maximum(dg, 0), al)], F)
    far = np.where(dg >= 0, fat * 1.55 + 0.05 * (al < 0.7), 0.45)
    far[wm[1:4]] = 0.13
    far[wt[1:4] + wb[1:4]] = 0.24
    p = b.Piece("hand", O, D, q, at=dict(finger=dg, u=al, far=far))
    p.seams = b.between(p.Q, np.array(over))                                                     # laid out as a back and a palm
    round_ = dict(H, claw=False)                                                                  # claws are pieces of their own: the fingertip under them is whole
    field = lambda P: hv.field(P, round_)                                                        # noqa: E731
    solid = lambda P: s.least(field(P)).astype(F)                                               # noqa: E731

    b.cast(p, solid, far)
    loose = (dg == 4) & (al < 1.55) | (dg >= 0) & (dg < 4) & (al < 0.7)
    loose[wt + wb + wm] = True
    loose[rows[2] + rows[3] + rows[4] + rows[5]] = True
    b.settle(p, solid, loose, 60, 0.006)
    b.keep(p, np.ones(len(p.Q), bool))

    def put(p):
        p.P = b.press(p.P, solid, 0.004, 5)
        t, i = J["thumb"][0], J["index"][0]
        web = b.lerp(t[1], i[0], 0.42)                                                           # the fork of the thumb: the skin there is evened out
        b.settle(p, solid, (s.norm(p.P - web) < 0.26) | (p.at["u"] > 0) & (p.at["u"] < 0.6) & (p.at["finger"] > -1), 50, 0.010)
        return p
    p.field = field
    return p, put


def claws(H, line, n=5):
    """The claws, each a bent cone out of its bed. line: how hand_v3 draws one, from its root to its point."""
    ps = []
    for nm, J, U, fat in hv.digits(H):
        u, v, r = s.unit(J[3] - J[2]), U[2], fat[3]
        c0 = J[3] - u * r * 0.55 + v * r * 0.46
        ps.append(b.horn([c0 + u * r * 0.25, c0 + u * r * 1.05 + v * r * 0.24, c0 + u * r * 1.95 + v * r * 0.10, c0 + u * r * 2.75 - v * r * 0.42], [r * 0.54, r * 0.57, r * 0.37, r * 0.04], v, n, 4))
    return b.join(ps, "claw")
