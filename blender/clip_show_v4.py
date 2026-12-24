"""Pictures of the clips on the standing figures: whole, and the hands close with what they hold in them."""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import clip_core_v4 as c4
import clip_hands_v4 as ch
import goblin_anim as ga
import review as rv

V = Vector


def rod(name, r, colour, sides=10):
    """A plain round stick of ours, one long, along its own +Z from its origin."""
    o = bpy.data.objects.get(name)
    if o:
        return o
    a = [i / sides * math.tau for i in range(sides)]
    co = [(math.cos(x) * r, math.sin(x) * r, z) for z in (0, 1) for x in a]
    fa = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], fa)
    if me.validate():
        raise RuntimeError(name)
    m = bpy.data.materials.get("v4_act_" + colour) or bpy.data.materials.new("v4_act_" + colour)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = dict(rope=(0.46, 0.30, 0.13, 1), wood=(0.24, 0.12, 0.05, 1))[colour]
    me.materials.append(m)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    c4.coll().objects.link(o)
    return o


def between(o, a, b):
    d = b - a
    o.matrix_world = Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length, 1))


def copies(names, tag):
    out = []
    for n in names:
        k = "v4_act_show_" + tag + "_" + n
        o = bpy.data.objects.get(k)
        if o is None:
            o = bpy.data.objects.new(k, bpy.data.objects[n].data)
            c4.coll().objects.link(o)
        out.append(o)
    return out


CHIPS = None


def sack_at(clip, f):
    """The sack against his root, as the page has them at a frame of a clip (chips.json)."""
    global CHIPS
    if CHIPS is None:
        CHIPS = json.load(open(os.path.join(rv.KIT, "chips.json")))
    s = CHIPS["scroll"]
    t, w = s["clips"][clip]["t"], s["clips"][clip]["w"]
    i = min((i for i in range(len(t)) if w[i] > 0.5), key=lambda i: abs(t[i] - f / 24))
    g, k = s["goblin"], s["sack"]
    G = Matrix.Translation((g["x"][i], g["y"][i], g["z"][i])) @ Matrix.Rotation(math.radians(g["yaw"][i]), 4, "Z")
    S = Matrix.Translation((k["x"][i], k["y"][i], k["z"][i])) @ Quaternion([k[q][i] for q in ("qw", "qx", "qy", "qz")]).to_matrix().to_4x4()
    return G.inverted() @ S


def props(who, clip, f, rig):
    """What to show with him at this frame, put where the page puts it."""
    if who != "goblin":
        return []
    clip, again = clip.replace("__regrip", ""), clip.endswith("__regrip")
    M, out = rig.matrix_world, []
    pose = rig.pose.bones
    at = lambda b, p=(0, 0, 0): M @ (pose[b].matrix @ V(p))                                    # noqa: E731
    if clip in ga.TAPER:
        sock, _ = ga.taper_at(clip, f)
        o = copies(["v2_taper"], "taper")[0]
        q = pose[sock].matrix.to_3x3().normalized()
        y = q @ V((0, 1, 0))
        o.matrix_world = Matrix.Translation(at(sock)) @ (y.to_track_quat("Z", "Y")).to_matrix().to_4x4()
        out.append(o)
    if clip == "haul_rope" or (clip == "take_rope" and f >= 24):
        o = rod("v4_act_show_rope", 0.030, "rope")
        between(o, M @ (ga.ROPE_FROM - ga.ROPE_ALONG * 0.3), M @ (ga.ROPE_FROM + ga.ROPE_ALONG * 1.2))
        out.append(o)
    line = clip == "haul_cloud" or (clip == "throw_rope" and f >= ga.THROW[1])
    if line or (clip in ("shake_cloud", "catch_flake") and f > 6):
        o = rod("v4_act_show_line24", 0.024, "rope", 8)
        a, b = at("grip.r"), at("hand.l", (0, 0.1, 0))
        if again and line:
            a, b = M @ (ga.ROPE_FROM - ga.W_AIM * 0.2), M @ (ga.ROPE_FROM + ga.W_AIM * 0.9)
        elif not line:
            a, b = M @ V((0, ga.W_PARK.y, 0.9)), M @ V((0, ga.W_PARK.y, 2.6))
        if a.z > b.z:
            a, b = b, a
        d = (b - a).normalized()
        between(o, a - d * 0.10, b + d * 0.25)
        out.append(o)
    if clip in ("drag_sack", "tip_sack", "pick_up") and not (clip == "tip_sack" and f > 46):
        S = Matrix.Translation(M.translation) @ sack_at(clip, f)
        for o, src in zip(copies([n for n in bpy.data.objects.keys() if n.startswith("now_sack_")], "sack"), [n for n in bpy.data.objects.keys() if n.startswith("now_sack_")]):
            o.matrix_world = S @ Matrix.Translation(-rv.HOME) @ bpy.data.objects[src].matrix_world
            out.append(o)
    return out


def palm_view(cam, who, s, way, dist):
    """Aim at a hand from a side of its own: way is (fingers, thumb's side, back)."""
    rig = bpy.data.objects[f"v4_act_{who}_rig"]
    R = c4.Rest(rig)
    c, F, T, U = ch.frame_of(R, s)
    D = rig.pose.bones[f"hand.{s}"].matrix @ R.m[f"hand.{s}"].inverted()
    M = rig.matrix_world @ D
    at = M @ (c + F * 0.02 - U * 0.03)
    d = (M.to_3x3() @ (F * way[0] + T * way[1] + U * way[2])).normalized()
    c4.look_from(cam, at + d * dist, at, 24)
    cam.data.clip_start = dist - 0.20 * rig.matrix_world.to_scale().x                        # what stands before the hand is cut away


SIDES = ((0.35, 0.85, -0.55), (0.45, -0.25, 0.9))


def hands(who, clip, frames, path, size=(260, 230), sides="rl", dist=None, more=lambda f: []):
    s = bpy.context.scene
    was, rig = s.frame_current, bpy.data.objects[f"v4_act_{who}_rig"]
    act = bpy.data.actions[f"v4_{who}__{clip}"]
    dist = dist or 0.62 * rig.matrix_world.to_scale().x / 0.5
    rows = [[] for _ in range(len(sides) * 2)]
    try:
        base = c4.body(who)
        every = [o for o in bpy.data.objects if o.name.startswith("v4_act_show_")]
        for f in frames:
            c4.play(rig, act, f)
            props(who, clip, f, rig)
        every = [o for o in bpy.data.objects if o.name.startswith("v4_act_show_")]
        with c4.studio(base + every, 8) as cam:
            for f in frames:
                c4.play(rig, act, f)
                on = props(who, clip, f, rig)
                for o in every:
                    o.hide_render = o not in on
                bpy.context.view_layer.update()
                i = 0
                for k in sides:
                    for w in SIDES:
                        palm_view(cam, who, k, w, dist)
                        rows[i].append(c4.label(rv.shoot(None, size, "#8d8579"), f"{f} {k}", 13))
                        i += 1
    finally:
        s.frame_set(was)
        bpy.data.objects["rv_cam"].data.clip_start = 0.05
    if path:
        c4.sheet(rows, path)
    return rows


def whole(who, clip, frames, path, views=((-28, 10), (50, 8)), size=(240, 280), fov=26, dist=None):
    s = bpy.context.scene
    was, rig = s.frame_current, bpy.data.objects[f"v4_act_{who}_rig"]
    act = bpy.data.actions[f"v4_{who}__{clip}"]
    k = rig.matrix_world.to_scale().x
    h = max(b.tail_local.z for b in rig.data.bones if b.name in ("head", "hood_brim")) * k
    rows = [[] for _ in views]
    try:
        for f in frames:
            c4.play(rig, act, f)
            props(who, clip, f, rig)
        every = [o for o in bpy.data.objects if o.name.startswith("v4_act_show_")]
        with c4.studio(c4.body(who) + every, 8) as cam:
            for f in frames:
                c4.play(rig, act, f)
                on = props(who, clip, f, rig)
                for o in every:
                    o.hide_render = o not in on
                bpy.context.view_layer.update()
                hip = rig.matrix_world @ rig.pose.bones["hips"].head
                mid = V((hip.x, hip.y, rig.matrix_world.translation.z + h * 0.60))
                for r, (az, el) in zip(rows, views):
                    a, e = math.radians(az), math.radians(el)
                    way = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
                    c4.look_from(cam, mid + way * (dist or h * 3.1), mid, fov)
                    r.append(c4.label(rv.shoot(None, size, "#8d8579"), f"{f}", 13))
    finally:
        s.frame_set(was)
    if path:
        c4.sheet(rows, path)
    return rows
