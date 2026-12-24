"""Three checks on every clip made here.

    node live.mjs run clip_check_v4.py GG_RUN=clipcheck GG_LIST=1

speed: no bone turns more than 30 degrees between two frames.
twist: how far a forearm is rolled about its own length against its upper arm, and a shin against its thigh: a forearm no more
than 90 degrees from rest, a shin 30; and neither more than 30 outside the range today's clip keeps to (its short jumps left out, and no further than that limit).
drift: where the hands, the grip, the feet and the head are against today's clip: 3 cm at any frame. A __regrip may differ in the
arms; how far is printed.
All of it goes to out/v4/clip_check.txt; GG_LIST prints the lines that fail too.
"""
import math
import os
import sys

import bpy
import numpy as np

LIMIT = 30.0


def turns(act):
    """{bone: (the most degrees it turns in one frame against its parent, the frame it lands on)}"""
    got = {}
    for f in act.layers[0].strips[0].channelbags[0].fcurves:
        if f.data_path.endswith("rotation_quaternion"):
            got.setdefault(f.data_path.split('"')[1], {})[f.array_index] = f
    n, out = int(act.frame_range[1]), {}
    for b, c in got.items():
        if len(c) < 4:
            continue
        q = np.array([[c[i].evaluate(f) for i in range(4)] for f in range(n + 1)])
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        d = 2 * np.degrees(np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
        out[b] = (round(float(d.max()), 1), int(d.argmax()) + 1, int((d > LIMIT).sum()))
    return out


HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
FORE, SHIN, BEYOND, FAR = 90.0, 30.0, 30.0, 0.03
WHO = ("goblin", "bard", "fighter", "monk", "warlock", "gm", "p1", "p2", "p3", "p4")
# moved on purpose from where today's clip has it: the monk's fist up past his head, the fighter's axe hand out of his face
ASKED = {("monk", "cheer"): ("hand.r",), ("fighter", "cheer"): ("hand.r",)}
LIMBS = ("lowerarm.l", "lowerarm.r", "lowerleg.l", "lowerleg.r")
ENDS = ("hand.l", "hand.r", "grip.l", "grip.r", "foot.l", "foot.r", "head")


def roll(q):
    """A joint's turn about the length of its bone, in degrees, -180 to 180: what is left when the bend is taken off."""
    a = math.degrees(2 * math.atan2(q.y, q.w))
    return (a + 180) % 360 - 180


def rolls(C, b):
    return np.array([roll(C.R.basis(C.pose(f), b).to_quaternion()) for f in range(C.n + 1)])


def kept_range(r):
    """The range a run of rolls keeps to: cut where it jumps more than 30 degrees in a frame, and the short pieces left out."""
    cuts = [0] + [i for i in range(1, len(r)) if abs((r[i] - r[i - 1] + 180) % 360 - 180) > 30] + [len(r)]
    runs = [r[a:b] for a, b in zip(cuts, cuts[1:])]
    long = max(len(x) for x in runs)
    keep = np.concatenate([x for x in runs if len(x) >= max(4, 0.34 * long) or len(x) == long])
    return keep.min(), keep.max()


def twist(who, a, C, T):
    """Failures [(bone, frame, degrees, why)] of one clip; T: today's clip, or None."""
    out = []
    for b in LIMBS:
        if b not in C.R.m:
            continue
        r, most = rolls(C, b), FORE if "arm" in b else SHIN
        lo, hi = (max(-most, min(most, x)) for x in (kept_range(rolls(T, b)) if T else (0, 0)))
        over = np.abs(r) - most
        if over.max() > 0.5:
            f = int(over.argmax())
            out.append((b, f, round(float(r[f])), f"past {most:.0f}, {int((over > 0.5).sum())} frames; today {lo:.0f} to {hi:.0f}"))
        if T:
            out_ = np.maximum(r - hi, lo - r)
            if out_.max() > BEYOND:
                f = int(out_.argmax())
                out.append((b, f, round(float(r[f])), f"{out_[f]:.0f} outside today's {lo:.0f} to {hi:.0f}, {int((out_ > BEYOND).sum())} frames"))
    return out


def drift(who, C, T):
    """{bone: (metres, frame)} the most each end of him is away from where today's clip has it."""
    k, out = bpy.data.objects[f"v3_{who}_rig"].matrix_world.to_scale().x, {}
    for b in ENDS:
        if b in C.R.m:
            d = [(C.pose(f)[b].translation - T.pose(f)[b].translation).length * k for f in range(min(C.n, T.n) + 1)]
            out[b] = (max(d), int(np.argmax(d)))
    return out


def all_three(show=True, who=WHO):
    import clip_hands_v4 as ch
    lines, count = [], dict(speed=[0, 0], twist=[0, 0], drift=[0, 0])
    for w in who:
        old = set(ch.clips_of(w)) if w in ch.SLOT else set()
        for a in sorted((a for a in bpy.data.actions if a.name.startswith(f"v4_{w}__")), key=lambda a: a.name):
            clip, again = a.name.split("__")[1], a.name.endswith("__regrip")
            C, T = ch.Clip(w, clip, a), ch.Clip(w, clip) if clip in old else None
            solved = ("l", "r") if w == "goblin" or clip == "strike" else ("l",)          # the arms a __regrip solves afresh
            fast = {b: v for b, v in turns(a).items() if v[0] > LIMIT}
            tw = twist(w, a, C, T)
            count["speed"][1] += 1
            count["twist"][1] += 1
            count["speed"][0] += bool(fast)
            count["twist"][0] += bool(tw)
            if fast:
                lines.append("SPEED " + a.name + " " + " ".join(f"{b}:{v[0]}@{v[1]}" for b, v in sorted(fast.items(), key=lambda x: -x[1][0])))
            for b, f, d, why in tw:
                lines.append(f"TWIST {a.name} {b} frame {f}: {d} degrees, {why}")
            if T:
                far = drift(w, C, T)
                bad = {b: v for b, v in far.items() if v[0] > FAR and not (again and b[:4] in ("hand", "grip") and b[-1] in solved)}
                meant = {b: bad.pop(b) for b in ASKED.get((w, clip), ()) if b in bad}
                if meant:
                    lines.append("MEANT " + a.name + " " + " ".join(f"{b}:{v[0] * 100:.1f}cm@{v[1]}" for b, v in meant.items()))
                count["drift"][1] += 1
                count["drift"][0] += bool(bad)
                if bad:
                    lines.append("DRIFT " + a.name + " " + " ".join(f"{b}:{v[0] * 100:.1f}cm@{v[1]}" for b, v in bad.items()))
                if again:
                    lines.append("ARMS  " + a.name + " " + " ".join(f"{b}:{v[0] * 100:.1f}cm@{v[1]}" for b, v in far.items() if b[:4] == "hand"))
    total = " ".join(f"{k.upper()} {v[0]} of {v[1]}" for k, v in count.items())
    with open(os.path.join(HERE, "out", "v4", "clip_check.txt"), "w", encoding="utf8") as f:
        f.write("\n".join(lines + [total]) + "\n")
    if show:
        print("\n".join(x for x in lines if x[:5] in ("TWIST", "DRIFT")))
    print(total)
    return count


if __name__ == "__main__" or os.environ.get("GG_RUN") == "clipcheck":
    os.environ["GG_RUN"] = ""
    all_three(os.environ.get("GG_LIST") == "1", (os.environ.get("GG_WHO") or " ".join(WHO)).split())
