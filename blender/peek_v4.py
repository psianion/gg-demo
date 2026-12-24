"""The goblin's head and fingers over the end card's edge: story-v1/public/models/kit/peek_head.png and peek_head@2x.png.
table.py's peek() drew them from the old model; this draws the v4 one into the same place: 1024 x 1024, clear all round, cut
along the card's top edge 0.5613 of the way down (overlay.css counts on it), his ear tips where they were.

    node live.mjs run peek_v4.py GG_PEEK=draw         out/v4/peek/raw.png, from v4_goblin as it stands in the scene
    python peek_v4.py [folder]                        both sizes from it, as small as they go, into the kit or the folder

It poses v4_goblin_rig and puts it back; its camera, card and two lights are its own (v4_goblin_peek_*) and go again.
"""
import os
import subprocess
import sys

HERE = r"D:\dev\gg-demo\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)
RAW = os.path.join(HERE, "out", "v4", "peek", "raw.png")
KIT = os.path.normpath(os.path.join(HERE, "..", "story-v1", "public", "models", "kit"))
EDGE, SIZE = 0.5613, 1024
EARS = 0.906                                              # tip to tip, of the picture's width, as in the old one
AWAY = 1.55


def draw():
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view as w2c
    from mathutils import Matrix, Vector as V

    import export_v4 as ex
    import goblin_anim as ga
    import stage_v4 as sg
    rig = bpy.data.objects["v4_goblin_rig"]
    skin = [bpy.data.objects["v4_goblin"]]
    keep = {b.name: (b.rotation_mode, b.matrix_basis.copy()) for b in rig.pose.bones}
    s, new = bpy.context.scene, []
    cy = {n: getattr(s.cycles, n) for n in ("samples", "use_denoising", "use_adaptive_sampling")}

    def mine(name, data):
        o = bpy.data.objects.new("v4_goblin_peek_" + name, data)
        sg.coll().objects.link(o)
        new.append(o)
        return o
    try:
        with sg.studio(128):
            # ---- table.py's peeking(): chin over the edge, both hands up on it, looking at us
            c = ga.stand()
            c["head"] = (-12, 0, 0)
            for x, k in (("l", 1), ("r", -1)):
                c[f"arm_{x}"] = {"off": V((k * 0.10, -0.40, 0.04)), "pole": V((k * 1.0, 0.0, -1.0)), "hand": (60, 0, 0)}
            body = ga.Body(rig)
            p = body.solve(c)
            for b in rig.pose.bones:
                b.rotation_mode = "QUATERNION"
                b.matrix_basis = Matrix.Identity(4)
            for n in p:
                if n != "root":
                    loc, q, _ = body.basis(p, n).decompose()
                    rig.pose.bones[n].rotation_quaternion = q
                    if n == "hips":
                        rig.pose.bones[n].location = loc
            rest = {b.name: b.matrix_local for b in rig.data.bones}
            bend = ex.curl({n: dict(matrix=[list(r) for r in m]) for n, m in rest.items()}, {x: dict(f=(6, 14, 12), more=(0, 1, 2, 4), close=0.15, t=(4, 8, 10), across=0) for x in "lr"})
            for n, R in bend.items():                                                             # fingers up over the edge, a little hooked
                m = rest[n].to_3x3()
                rig.pose.bones[n].rotation_quaternion = (m.inverted() @ Matrix(R[:3, :3].tolist()) @ m).to_quaternion()
            bpy.context.view_layer.update()
            W = rig.matrix_world
            head = W @ rig.pose.bones["head"].head
            hands = [W @ rig.pose.bones[f"hand.{x}"].tail for x in "lr"]
            edge = min(h.z for h in hands) - 0.015
            deps = bpy.context.evaluated_depsgraph_get()
            me = skin[0].evaluated_get(deps).data
            P = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", P)
            M = np.array(skin[0].matrix_world)
            P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            front = float(P[P[:, 2] < edge][:, 1].min()) - 0.01                                     # in front of all of him that is under it
            # ---- the card, as a hole in the picture
            q = bpy.data.meshes.new("v4_goblin_peek_card")
            q.from_pydata([(head.x - 1, front, edge - 1.5), (head.x + 1, front, edge - 1.5), (head.x + 1, front, edge), (head.x - 1, front, edge)], [], [(0, 1, 2, 3)])
            assert not q.validate()
            hole = bpy.data.materials.get("v4_goblin_peek_hole") or bpy.data.materials.new("v4_goblin_peek_hole")
            hole.use_nodes = True
            t = hole.node_tree
            t.nodes.clear()
            t.links.new(t.nodes.new("ShaderNodeHoldout").outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
            q.materials.append(hole)
            card = mine("card", q)
            # ---- a cool rim from behind and above parts the dark hood from a dimmed page, a warm fill lifts the face
            for n, at, w, col in (("rim", head + V((0.35, 0.9, 0.9)), 20.0, (0.80, 0.88, 1.0)), ("fill", head + V((-0.6, -1.2, 0.3)), 9.0, (1.0, 0.92, 0.82))):
                ld = bpy.data.lights.new("v4_goblin_peek_" + n, "AREA")
                ld.energy, ld.size, ld.color = w, 0.8, col
                o = mine(n, ld)
                o.location = at
                o.visible_glossy = n == "rim"                                                       # the fill would lie on his eyes as a grey square
                o.rotation_euler = (at - head).to_track_quat("Z", "Y").to_euler()
            # ---- the camera: as far off as it was, as long as puts his ear tips where they were, as high as puts the edge there
            cd = bpy.data.cameras.new("v4_goblin_peek_cam")
            cam = mine("cam", cd)
            y = head.y - AWAY
            cd.sensor_fit, cd.sensor_width, cd.clip_start = "HORIZONTAL", 36.0, 0.05
            up = P[P[:, 2] > edge]
            f = EARS / 2 / float((np.abs(up[:, 0] - head.x) / (up[:, 1] - y)).max())
            cd.lens = f * 36.0
            cam.location = (head.x, y, edge + (EDGE - 0.5) * (front - y) / f)
            cam.rotation_euler = (np.pi / 2, 0, 0)
            sg.show(skin + [card])
            for o in new:
                o.hide_render = False
            for n in ("rv_key", "rv_fill"):
                bpy.data.objects[n].hide_render = False
            s.camera = cam
            s.render.resolution_x = s.render.resolution_y = SIZE
            bpy.context.view_layer.update()
            print("PEEK edge", round(1 - w2c(s, cam, V((head.x, front, edge))).y, 4), "hands", [round(w2c(s, cam, h).x, 4) for h in hands], "lens", round(cd.lens, 1))
            s.render.engine = "CYCLES"                                                              # the hood shades his face as it did: the page's own light has no such dark
            s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = 256, True, True
            s.render.filepath = RAW
            bpy.ops.render.render(write_still=True)
    finally:
        for n, v in cy.items():
            setattr(s.cycles, n, v)
        for b in rig.pose.bones:
            b.rotation_mode, b.matrix_basis = keep[b.name][0], keep[b.name][1]
        for o in new:
            d = o.data
            kind = {"MESH": bpy.data.meshes, "LIGHT": bpy.data.lights, "CAMERA": bpy.data.cameras}[o.type]
            bpy.data.objects.remove(o, do_unlink=True)
            kind.remove(d)
        m = bpy.data.materials.get("v4_goblin_peek_hole")
        if m and not m.users:
            bpy.data.materials.remove(m)
        bpy.context.view_layer.update()
    print("PEEK left behind", [o.name for o in bpy.data.objects if o.name.startswith("v4_goblin_peek")])


def write(folder=KIT):
    """Halved in light that counts its own clearness, so no dark line runs round him; nothing kept where he is not."""
    for name, size in (("peek_head@2x.png", SIZE), ("peek_head.png", SIZE // 2)):
        out = os.path.join(folder, name)
        vf = f"format=rgba,premultiply=inplace=1,scale={size}:{size}:flags=area,unpremultiply=inplace=1"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", RAW, "-vf", vf, "-frames:v", "1", "-pix_fmt", "rgba", "-compression_level", "100", "-pred", "mixed", out], check=True)
        print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__" and not os.environ.get("GG_PEEK"):
    write(*sys.argv[1:2])
elif os.environ.get("GG_PEEK") == "draw":
    draw()
