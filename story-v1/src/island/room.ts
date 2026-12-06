import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { sketch, STROKE_LAYER } from '../hero/film/pencil.ts';
import { strokesOf } from './blockout';
import { lerp, seg, smoother } from '../stage/ease';
import { room as bridge } from '../stage/bus';

// THE ROOM (Beats 4 and 5, u 13 to 18). The island was on the DM's laptop all along: the camera comes back out of its
// screen, the laptop, the table and then the people round it are drawn in pencil, the paint crosses the room, the
// lamp comes up, and the camera goes back into the screen, where the waitlist card waits (Overlay.tsx). All of it is
// keyed in Blender (blender/room.py) and written to room.json, sampled along u; at(u) reads it. The island on the
// screen is drawn live into a picture (Stage.tsx draws it, with `lens`, the island's camera as Beat 3 leaves it).
//
// room.json is in Blender's axes (x right as the DM sits, y across the table, z up); the GLB and this scene are Y-up:
// (x, y, z) there is (x, z, -y) here.

const KIT = '/models/kit/';
const DEG = Math.PI / 180;
const FOV = 32; // the page's lens, vertical degrees (room.json camera.fov_vertical)
const TAN = Math.tan((FOV / 2) * DEG);
// The screen's picture is laid out on the window's own pixel grid: the window's frame and a margin round it, this many
// drawing-buffer pixels on the side the screen covers by (render). F stands as much nearer than covering exactly, so
// that where the screen covers the window (u 13, and from 16.9) a pixel of the picture is a pixel of the window
const MARGIN = 4;
// below this share of its own size the picture is drawn smaller, as small as the screen is on the page
const LEAST = 0.2;
// room metres are drawn by the pencil at this many of its units, so the hand's wobble reads as it does on the island
const HAND = 3;
// a facet is outlined where its neighbour turns by more than this (Blender's Freestyle crease, 140 degrees)
const CREASE = 40;
// The painted room's light. Blender lights it with the lamp (14 W), an area fill (70 W) and a dim warm world; this
// scene has no tone curve, so the fill and the world were matched to room_R2.jpg by eye, and the lamp is its watts
// by chips.ts's ratio for Blender's units over a sphere
const LIGHT = { world: 0.45, fill: 1.0, lamp: 0.875 / (4 * Math.PI) };

type Track = number[];
type V3 = [number, number, number];
interface PoseDef { dir: V3; look: V3; distance?: 'cover'; distance_by_aspect?: [number, number][] }
interface RoomFile {
  per_u: number; span: [number, number];
  files: { room: string; die: string };
  screen: { node: string; centre: V3; normal: V3; size: [number, number]; corners: V3[] };
  camera: { poses: Record<'F' | 'R1' | 'R2' | 'R1_portrait' | 'R2_portrait', PoseDef>; segments: [number, number, string, string][] };
  reveal: {
    pencil: { laptop: [number, number]; table: [number, number]; rest: [number, number]; groups: Record<'laptop' | 'table' | 'rest', string[]> };
    paint: { origin: V3; direction: V3; offset: Track; softness: number };
    background: { pencil: V3; painted: V3 };
  };
  lamp: { node: string; light_at: V3; colour: V3; blender_watts: number; on: Track };
  busts: { nodes: Record<string, { root: string; head: string }>; tracks: Record<string, { yaw: Track; pitch: Track; lean: Track }> };
  dice: { file: string; at: V3; yaw: number; scale: number }[];
}

export interface Room {
  loaded: boolean;
  /** the room's own scene (drawn by render; read by blender/out/look/site/room_check.js) */
  scene: THREE.Scene;
  /** the island's camera for the laptop's screen: Stage.tsx places it where Beat 3 leaves the camera (u 13) */
  lens: THREE.PerspectiveCamera;
  /** the room, the busts, the lamp and the window's camera at u (13 to 18) */
  at(u: number, reduced: boolean, cam: THREE.PerspectiveCamera): void;
  /** the island into the screen's picture (`island` draws it with `lens`), then the room */
  render(gl: THREE.WebGLRenderer, cam: THREE.PerspectiveCamera, island: (target: THREE.WebGLRenderTarget) => void): void;
  /** loaded once with Beat 3's assets; its shaders, and the island's for drawing into the screen's picture, warmed */
  load(gl: THREE.WebGLRenderer, island: THREE.Scene): Promise<void>;
}

type Group = 'laptop' | 'table' | 'rest';
const GROUPS: Group[] = ['laptop', 'table', 'rest'];

// the reveal in the kit's own material: drawn on (from the far end of the sweep) over the group's span, flat pale
// paper until the paint's edge has passed, then its own colours under the room's light
const REVEAL_PARS = /* glsl */ `
  uniform float uRmDraw; uniform vec3 uRmDir; uniform float uRmOffset; uniform float uRmSoft; uniform vec3 uRmFill;
  varying vec3 vRmW;
`;
const REVEAL = /* glsl */ `
  {
    float rmKey = dot(vRmW, uRmDir);
    if (rmKey < uRmDraw) discard;
    float rmPaint = 1.0 - smoothstep(uRmOffset - uRmSoft, uRmOffset + uRmSoft, rmKey);
    gl_FragColor.rgb = mix(uRmFill, gl_FragColor.rgb, rmPaint);
  }
`;

const lerpAt = (tr: Track, f: number) => {
  const i = Math.min(Math.floor(f), tr.length - 2), k = f - i;
  return tr[i] + (tr[i + 1] - tr[i]) * k;
};

export function createRoom(): Room {
  const lens = new THREE.PerspectiveCamera(FOV, 1.6, 0.1, 200);
  lens.layers.enable(STROKE_LAYER);
  const scene = new THREE.Scene();
  const target = new THREE.WebGLRenderTarget(2, 2, { samples: 4, type: THREE.HalfFloatType });
  const Y = (v: V3, out: THREE.Vector3) => out.set(v[0], v[2], -v[1]);
  let file: RoomFile | null = null;
  const S = { C: new THREE.Vector3(), w: 1, h: 1, corners: [] as THREE.Vector3[] };
  // the picture's pixel grid (render): its size, the window's place in it, the part of it the 16:10 quad shows, and
  // how near F stands for that (wide: the screen's width covers the window's, else its height)
  const grid = { wide: true, W: 2, H: 2, mx: 0, my: 0, rx: 1, ry: 1, ox: 0, oy: 0, over: 1, bx: 0, by: 0 };
  const shared = { uRmDir: { value: new THREE.Vector3() }, uRmOffset: { value: -10 }, uRmSoft: { value: 0.06 }, uRmFill: { value: new THREE.Color() } };
  const drawn: Record<Group, { uRmDraw: { value: number }; keys: [number, number] }> = {
    laptop: { uRmDraw: { value: 1e3 }, keys: [Infinity, -Infinity] },
    table: { uRmDraw: { value: 1e3 }, keys: [Infinity, -Infinity] },
    rest: { uRmDraw: { value: 1e3 }, keys: [Infinity, -Infinity] },
  };
  const lines: { lines: LineSegments2; keys: Float32Array; group: Group }[] = [];
  const busts: { root: THREE.Object3D; rest: THREE.Quaternion; head: THREE.Object3D; name: string }[] = [];
  let lamp: THREE.PointLight | null = null;
  let bulb: THREE.MeshStandardMaterial | null = null;
  const lampColour = new THREE.Color();
  // the walls: a wash at the far plane, paper until the paint comes, the painted room's dark where it has passed. The
  // paint's share of the frame (how far its offset has run) crosses the frame the way the sweep runs on the screen
  const wall = {
    uWay: { value: new THREE.Vector2(1, 0) }, uShare: { value: 0 },
    uPencil: { value: new THREE.Color() }, uPainted: { value: new THREE.Color() },
  };
  const backdrop = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.ShaderMaterial({
      uniforms: wall,
      vertexShader: 'varying vec2 vNdc; void main() { vNdc = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform vec2 uWay; uniform float uShare; uniform vec3 uPencil; uniform vec3 uPainted;
        varying vec2 vNdc;
        void main() {
          float reach = abs(uWay.x) + abs(uWay.y);
          float t = (dot(vNdc, uWay) + reach) / (2.0 * reach);
          float paint = 1.0 - smoothstep(uShare - 0.03, uShare + 0.03, t);
          gl_FragColor = vec4(mix(uPencil, uPainted, paint), 1.0);
        }`,
      depthWrite: false,
    }),
  );
  backdrop.frustumCulled = false;
  backdrop.renderOrder = -1;
  scene.add(backdrop);
  // the same paint at a point of the window, for the captions over the walls
  bridge.painted = (x, y) => {
    const w = wall.uWay.value, s = wall.uShare.value;
    const reach = Math.abs(w.x) + Math.abs(w.y);
    const t = (x * w.x + y * w.y + reach) / (2 * reach);
    const k = Math.min(1, Math.max(0, (t - (s - 0.03)) / 0.06));
    return 1 - k * k * (3 - 2 * k);
  };
  const hemi = new THREE.HemisphereLight(0xfff0dc, 0x3a2a20, 0);
  const fill = new THREE.DirectionalLight(new THREE.Color(1, 0.88, 0.74), 0);
  scene.add(hemi, fill, fill.target);

  const room: Room = {
    loaded: false,
    scene,
    lens,

    async load(gl, island) {
      const loader = new GLTFLoader();
      file = (await fetch(`${KIT}room.json`).then((r) => r.json())) as RoomFile;
      const F = file;
      const [roomFile, dieFile] = await Promise.all([loader.loadAsync(KIT + F.files.room), loader.loadAsync(KIT + F.files.die)]);
      const root = roomFile.scene;
      scene.add(root);
      Y(F.screen.centre, S.C);
      [S.w, S.h] = F.screen.size;
      S.corners = F.screen.corners.map((c) => Y(c, new THREE.Vector3()));
      const P = F.reveal.paint;
      Y(P.direction, shared.uRmDir.value);
      shared.uRmSoft.value = P.softness;
      const lin = (v: V3, out: THREE.Color) => out.setRGB(v[0], v[1], v[2], THREE.LinearSRGBColorSpace);
      // the pencil's paper (blender/room.py looks: 0.86, 0.84, 0.80 linear), and the walls, as the screen shows them
      lin([0.86, 0.84, 0.8], shared.uRmFill.value).convertLinearToSRGB();
      lin(F.reveal.background.pencil, wall.uPencil.value).convertLinearToSRGB();
      lin(F.reveal.background.painted, wall.uPainted.value).convertLinearToSRGB();
      lin(F.lamp.colour, lampColour);
      // the two dice on the table
      for (const d of F.dice) {
        const die = dieFile.scene.clone();
        Y(d.at, die.position);
        die.rotation.y = d.yaw * DEG;
        die.scale.setScalar(d.scale);
        die.name = 'dice';
        root.add(die);
      }
      root.updateMatrixWorld(true);

      // which group each piece is drawn with
      const pattern = (p: string) => new RegExp(`^${p.replace(/\*/g, '.*')}$`);
      const rules = GROUPS.flatMap((g) => F.reveal.pencil.groups[g].map((p) => [pattern(p), g] as const));
      const groupOf = (o: THREE.Object3D): Group => {
        let top = o;
        while (top.parent && top.parent !== root) top = top.parent;
        return rules.find(([re]) => re.test(top.name))?.[1] ?? 'rest';
      };
      // what moves on its own: each bust (it leans) and its head (it turns); the rest of the room stands still
      const B = F.busts.nodes;
      const owners = new Set<THREE.Object3D>([root]);
      for (const [name, n] of Object.entries(B)) {
        const r = root.getObjectByName(n.root), h = root.getObjectByName(n.head);
        if (!r || !h) continue;
        owners.add(r).add(h);
        busts.push({ root: r, rest: r.quaternion.clone(), head: h, name });
      }
      const ownerOf = (o: THREE.Object3D) => {
        for (let p: THREE.Object3D | null = o.parent; p; p = p.parent) if (owners.has(p)) return p;
        return root;
      };

      // the reveal on every material but the screen's, one copy a group; the bulb its own, to glow with the lamp
      const patched = new Map<string, THREE.Material>();
      const reveal = (m: THREE.Material, g: Group, glow: boolean) => {
        const key = `${m.uuid}|${g}|${glow}`;
        if (patched.has(key)) return patched.get(key)!;
        const c = m.clone() as THREE.MeshStandardMaterial;
        if (glow) bulb = c;
        c.onBeforeCompile = (shader) => {
          Object.assign(shader.uniforms, shared, drawn[g]);
          shader.vertexShader = shader.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vRmW;')
            .replace('#include <project_vertex>', '#include <project_vertex>\nvRmW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
          shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', `#include <common>\n${REVEAL_PARS}`)
            .replace('#include <dithering_fragment>', `#include <dithering_fragment>\n${REVEAL}`);
        };
        c.customProgramCacheKey = () => `room-${glow}`;
        patched.set(key, c);
        return c;
      };

      // the pencil's lines: each mesh's creases, wobbling as the hand draws them, gathered by what moves them and by
      // group, and ordered along the paint's way so that one count draws them on and the paint takes them off
      const pencil = (sketch(new THREE.BoxGeometry(1, 1, 1)).children[1] as LineSegments2).material;
      const gathered = new Map<string, { owner: THREE.Object3D; group: Group; strokes: { key: number; at: Float32Array; i: number }[] }>();
      const local = new THREE.Matrix4(), mid = new THREE.Vector3(), dir = shared.uRmDir.value;
      root.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        if (mesh.name === F.screen.node) {
          // the island's picture, placed on the quad by render
          mesh.material = new THREE.MeshBasicMaterial({ map: target.texture, toneMapped: false });
          return;
        }
        const g = groupOf(mesh);
        mesh.material = reveal(mesh.material as THREE.Material, g, mesh.name === F.lamp.node);
        const owner = ownerOf(mesh);
        const geo = mesh.geometry.clone().applyMatrix4(local.copy(owner.matrixWorld).invert().multiply(mesh.matrixWorld));
        const at = strokesOf(geo, CREASE, HAND);
        geo.dispose();
        // where the group reaches along the sweep, for drawing it on
        const box = new THREE.Box3().setFromObject(mesh);
        for (const x of [box.min.x, box.max.x]) for (const z of [box.min.z, box.max.z]) {
          const k = x * dir.x + z * dir.z;
          drawn[g].keys[0] = Math.min(drawn[g].keys[0], k);
          drawn[g].keys[1] = Math.max(drawn[g].keys[1], k);
        }
        const id = `${owner.uuid}|${g}`;
        if (!gathered.has(id)) gathered.set(id, { owner, group: g, strokes: [] });
        const list = gathered.get(id)!.strokes;
        for (let i = 0; i < at.length; i += 6) {
          mid.set((at[i] + at[i + 3]) / 2, (at[i + 1] + at[i + 4]) / 2, (at[i + 2] + at[i + 5]) / 2).applyMatrix4(owner.matrixWorld);
          list.push({ key: mid.dot(dir), at, i });
        }
      });
      for (const { owner, group, strokes } of gathered.values()) {
        strokes.sort((a, b) => b.key - a.key);
        const positions = new Float32Array(strokes.length * 6);
        strokes.forEach((s, n) => positions.set(s.at.subarray(s.i, s.i + 6), n * 6));
        const geometry = new LineSegmentsGeometry();
        geometry.setPositions(positions);
        const l = new LineSegments2(geometry, pencil);
        l.layers.set(STROKE_LAYER);
        l.frustumCulled = false;
        owner.add(l);
        lines.push({ lines: l, keys: Float32Array.from(strokes, (s) => s.key), group });
      }

      // the lamp's light
      lamp = new THREE.PointLight(lampColour, 0, 0, 2);
      Y(F.lamp.light_at, lamp.position);
      scene.add(lamp);
      // the fill from over the DM's left shoulder toward the table (blender/room.py build), the world's dim warmth
      fill.position.set(-0.6, 2.4, 1.4);
      fill.target.position.set(0, 0.75, -0.2);

      // build the room's shaders now, and the island's for a picture (they differ from the window's), not at u 13
      gl.setRenderTarget(target);
      gl.compile(island, lens);
      gl.setRenderTarget(null);
      const shown: THREE.Object3D[] = [];
      for (const l of lines) l.lines.geometry.instanceCount = 1;
      for (const g of GROUPS) drawn[g].uRmDraw.value = -1e3;
      scene.traverse((o) => {
        if (!o.visible) {
          shown.push(o);
          o.visible = true;
        }
      });
      await gl.compileAsync(scene, lens).catch(() => {});
      for (const o of shown) o.visible = false;
      room.loaded = true;
    },

    at(u, reduced, cam) {
      const F = file;
      if (!F) return;
      const f = (Math.min(Math.max(u, F.span[0]), F.span[1]) - F.span[0]) * F.per_u;
      const R = (tr: Track) => lerpAt(tr, f);

      // ---- the camera: from the screen's centre along a direction, at a distance, looking at a point; F covers the
      // window with the screen, R1 and R2 come from the aspect table (portrait ones when taller than wide)
      const aspect = cam.aspect, portrait = aspect < 1;
      const pose = (name: string, out: { dir: THREE.Vector3; look: THREE.Vector3; d: number }) => {
        const key = (portrait && name !== 'F' ? `${name}_portrait` : name) as keyof RoomFile['camera']['poses'];
        const p = F.camera.poses[key];
        Y(p.dir, out.dir);
        Y(p.look, out.look);
        if (p.distance === 'cover') out.d = (grid.wide ? S.w / 2 / (TAN * aspect) : S.h / 2 / TAN) * grid.over;
        else {
          const t = p.distance_by_aspect!;
          let i = 0;
          while (i < t.length - 2 && aspect > t[i + 1][0]) i++;
          const k = Math.min(1, Math.max(0, (aspect - t[i][0]) / (t[i + 1][0] - t[i][0])));
          out.d = lerp(t[i][1], t[i + 1][1], k);
        }
        return out;
      };
      let a = 'F', b = 'F', t = 0;
      if (reduced) a = b = u < 13.25 || u >= 16.65 ? 'F' : 'R1'; // held framings, swapped at a paper dip (Stage.tsx)
      else {
        const sg = F.camera.segments.find(([u0, u1]) => u >= u0 && u <= u1) ?? F.camera.segments[F.camera.segments.length - 1];
        [a, b, t] = [sg[2], sg[3], smoother(seg(u, sg[0], sg[1]))];
      }
      pose(a, A);
      pose(b, Bp);
      v.lerpVectors(A.dir, Bp.dir, t).normalize();
      cam.position.copy(S.C).addScaledVector(v, Math.exp(lerp(Math.log(A.d), Math.log(Bp.d), t)));
      cam.up.set(0, 1, 0);
      cam.lookAt(v.lerpVectors(A.look, Bp.look, t));
      cam.updateMatrixWorld();

      // ---- the reveal: each group drawn on over its span, then the paint's edge across the room
      const Pn = F.reveal.pencil;
      for (const g of GROUPS) {
        const [k0, k1] = drawn[g].keys;
        const k = seg(u, Pn[g][0], Pn[g][1]);
        drawn[g].uRmDraw.value = k <= 0 ? 1e3 : lerp(k1 + 0.01, k0 - 0.01, k);
      }
      const offset = R(F.reveal.paint.offset), O = F.reveal.paint.offset;
      shared.uRmOffset.value = offset;
      wall.uShare.value = lerp(-0.04, 1.04, Math.min(1, Math.max(0, (offset - O[0]) / (O[O.length - 1] - O[0]))));
      for (const l of lines) {
        // lines from the far end down to where they are drawn, and none the paint has passed
        const cut = Math.max(drawn[l.group].uRmDraw.value, offset - shared.uRmSoft.value);
        let lo = 0, hi = l.keys.length;
        while (lo < hi) {
          const m = (lo + hi) >> 1;
          if (l.keys[m] >= cut) lo = m + 1;
          else hi = m;
        }
        l.lines.geometry.instanceCount = lo;
      }

      // ---- the lamp, its bulb, the painted room's light
      const on = R(F.lamp.on);
      if (lamp) lamp.intensity = on * F.lamp.blender_watts * LIGHT.lamp;
      if (bulb) {
        bulb.emissive.copy(lampColour);
        bulb.emissiveIntensity = on * 2;
      }
      hemi.intensity = LIGHT.world;
      fill.intensity = LIGHT.fill;

      // ---- the busts: heads turn and nod about their pivots, a bust leans from its base
      for (const bu of busts) {
        const T = F.busts.tracks[bu.name];
        if (!T) continue;
        bu.head.rotation.set(R(T.pitch) * DEG, R(T.yaw) * DEG, 0, 'YXZ');
        bu.root.quaternion.copy(bu.rest).multiply(q.setFromAxisAngle(X, R(T.lean) * DEG));
      }
    },

    render(gl, cam, island) {
      // the screen's picture: the window's frame (the island's lens as Beat 3 left it, at the drawing buffer's own
      // pixels) grown by whole pixels to the screen's 16:10, so that at u 13 and from 16.9 it is Beat 3's picture
      // pixel for pixel; the quad shows its 16:10 middle, which may end inside a pixel row (or column) at its edges
      gl.getDrawingBufferSize(buf);
      if (grid.bx !== buf.x || grid.by !== buf.y) {
        const bx = buf.x, by = buf.y, wide = bx / by >= 1.6;
        if (wide) {
          const W = bx + 2 * MARGIN, Hq = W / 1.6, my = Math.ceil((Hq - by) / 2), H = by + 2 * my;
          Object.assign(grid, { wide, W, H, mx: MARGIN, my, rx: 1, ry: Hq / H, ox: 0, oy: (H - Hq) / 2 / H, over: bx / W });
        } else {
          const H = by + 2 * MARGIN, Wq = H * 1.6, mx = Math.ceil((Wq - bx) / 2), W = bx + 2 * mx;
          Object.assign(grid, { wide, W, H, mx, my: MARGIN, rx: Wq / W, ry: 1, ox: (W - Wq) / 2 / W, oy: 0, over: by / H });
        }
        Object.assign(grid, { bx, by });
        target.setSize(Math.min(4096, grid.W), Math.min(4096, grid.H));
        lens.fov = FOV;
        lens.aspect = bx / by;
        lens.setViewOffset(bx, by, -grid.mx, -grid.my, grid.W, grid.H);
      }
      // drawn only as finely as the screen shows it: a picture many times the screen's size on the page shimmers
      let l = Infinity, r = -Infinity, b = Infinity, t = -Infinity;
      for (const c of S.corners) {
        v.copy(c).project(cam);
        [l, r, b, t] = [Math.min(l, v.x), Math.max(r, v.x), Math.min(b, v.y), Math.max(t, v.y)];
      }
      const seen = Math.max(((r - l) / 2) * buf.x / (grid.W * grid.rx), ((t - b) / 2) * buf.y / (grid.H * grid.ry));
      const k = Math.min(1, Math.max(LEAST, seen));
      const vw = Math.ceil(target.width * k), vh = Math.ceil(target.height * k);
      target.viewport.set(0, 0, vw, vh);
      const sx = vw / target.width, sy = vh / target.height;
      // the quad's UVs run down from its top (glTF's way); the picture runs up from its bottom
      target.texture.repeat.set(grid.rx * sx, -grid.ry * sy);
      target.texture.offset.set(grid.ox * sx, (grid.oy + grid.ry) * sy);
      island(target);
      // the walls (the sweep's way across the screen, from the room's middle along the paint's direction), the room
      v.set(0, 0.75, 0).project(cam);
      const x0 = v.x, y0 = v.y;
      v.set(0, 0.75, 0).add(shared.uRmDir.value).project(cam);
      wall.uWay.value.set((v.x - x0) * cam.aspect, v.y - y0).normalize();
      wall.uWay.value.x /= cam.aspect;
      gl.render(scene, cam);
    },
  };
  const A = { dir: new THREE.Vector3(), look: new THREE.Vector3(), d: 1 };
  const Bp = { dir: new THREE.Vector3(), look: new THREE.Vector3(), d: 1 };
  const v = new THREE.Vector3(), q = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0);
  const buf = new THREE.Vector2();
  return room;
}
