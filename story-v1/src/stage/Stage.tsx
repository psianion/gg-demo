import { useEffect, useMemo, useRef } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { HERO_FOV, ISLAND_RX, HERO_REST } from '../hero/film/stages/hero.ts';
import { build as buildKit, readPlan, type Plan } from '../island/kit';
import { createBlockout, clocks, DRAWN, type Blockout } from '../island/blockout';
import { LIFE, stepLife } from '../island/life';
import { createFire, type Fire } from '../island/fire';
import { createDock, type Dock, type DockAt } from '../island/dock';
import { createChips, type Chips, type ChipsLook } from '../island/chips';
import { apartOf, createTable, readTable, type Table } from '../island/table';
import { createRoom, type Room } from '../island/room';
import { setPencilResolution, STROKE_LAYER } from '../hero/film/pencil.ts';
import { clock, stepClock } from './clock';
import { clamp, lerp, seg, smooth } from './ease';
import { heroPose, frameDock, placeCamera, type Pose } from './camera';
import { frameHooks, stats, prm, sceneOut, live as bus, nav } from './bus';

const DEG = Math.PI / 180;
const HERO_DOLLY = { amp: 0.012, periodS: 13 }; // the hero camera's slow breath, plus or minus 1.2%
/** how far the island leans toward the mouse at the window's edge, in degrees */
const FOLLOW = { yaw: 16, pitch: 6 };

// BEATS 0 TO 2 (rebuild). The hero is the kit island, and the kit docks it onto its map sheet over the first two
// units of scroll (island/dock.ts); the goblin acts out the three chips on it from 2 to 8 (island/chips.ts); the party
// arrives, the land grows and the die is rolled from 8 to 13 (island/table.ts); from 13 to 18 the island is on the
// DM's laptop in the room (island/room.ts), held as Beat 3 leaves it. If the kit cannot load, the page stays paper.
// The kit is in metres, about 5.2 from middle to rim, and its front faces +Z; the hero camera stands on the -Z
// side of an island 2.6 units from middle to rim.
// from here the island stays as Beat 3 leaves it, and is seen on the laptop's screen
const ROOM_U = 13;
const KIT_SCALE = ISLAND_RX / 7.2; // smaller than rim-to-rim, so its tall trees stay inside the hero frame
// its rim, as the film's framings take one: docking ends on the film's own dock framing of it (camera.ts)
const KIT_RIM = Array.from({ length: 48 }, (_, i) => {
  const a = (i / 48) * Math.PI * 2;
  return new THREE.Vector3(Math.cos(a), 0, Math.sin(a)).multiplyScalar(5.1 * KIT_SCALE);
});

interface KitHero {
  scene: THREE.Scene; float: THREE.Group; root: THREE.Group; mixers: THREE.AnimationMixer[];
  // the entrance (blockout.ts): drawn as a pencil blockout, then painted. The pencil starts with the plan
  // (`since`) and is what the visitor watches while the page loads; the paint starts (`paintAt`) once the
  // models are in (`loaded`), the load gate has opened (`ready`) and the drawing is whole
  draw: Blockout; since: number; loaded: boolean; ready: boolean; paintAt: number | null;
  // the camera's way in (blender/hero_dolly.py): where it is, frame by frame, relative to where it rests.
  // While the page loads it only creeps along the start of the move; the rest is run with the paint
  move: Dolly;
  // the wash of sky round the island: how far in it is (0 to 1, with the paint), its middle and reach on screen, and
  // its colours (the night turns them)
  sky: {
    uSky: THREE.IUniform<number>; uCentre: THREE.IUniform<THREE.Vector2>; uReach: THREE.IUniform<THREE.Vector2>;
    uLow: THREE.IUniform<THREE.Color>; uMid: THREE.IUniform<THREE.Color>; uHigh: THREE.IUniform<THREE.Color>;
  };
  fog: THREE.Fog;
  // the campfire's embers, smoke and flicker (fire.ts), once the models are in
  fire: Fire | null;
  // the island's own space, and the docking in it (dock.ts), once the models are in
  turn: THREE.Group; dock: Dock | null;
  // the chips after it (chips.ts, u 2 to 8), and the lights the night and the weather turn
  chips: Chips | null; lights: { hemi: THREE.HemisphereLight; key: THREE.DirectionalLight };
  // Beat 3 (table.ts, u 8 to 13): set up with the chips, its figures and land loaded once the entrance is over; the
  // room of Beats 4 and 5 (room.ts, u 13 to 18) with them
  table: Table | null; tableAsked: boolean; room: Room | null;
  // a page that comes back mid-beat is not shown the entrance: the island is there, painted
  skip: boolean;
}
interface Dolly { fps: number; az: number[]; el: number[]; d: number[] }

/** Where the camera is `t` seconds into its move: round and up from rest in radians, and its distance over rest's. */
function dollyAt(move: Dolly, t: number) {
  const at = Math.min(move.az.length - 1, Math.max(0, t * move.fps));
  const i = Math.min(move.az.length - 2, Math.floor(at)), k = at - i;
  return { az: lerp(move.az[i], move.az[i + 1], k), el: lerp(move.el[i], move.el[i + 1], k), d: lerp(move.d[i], move.d[i + 1], k) };
}

// how the kit island is first seen: from in front and lower than the old film's hero, so its side and the rock
// under it show. Docking (dock.ts) moves on from here.
const KIT_VIEW = { az: 3 * DEG, el: 23 * DEG };
const CREEP = { rate: 0.2, most: 0.7 }; // seconds of the move spent per second of drawing at first, and at most
// the rest goes a little slower than it was keyed, so it settles gently just after the paint has crossed, and
// takes this long to gather that speed
const RUN = { rate: 0.85, gather: 1.4 };

/** How far into its move the camera is, in the move's own seconds: creeping ever slower while the pencil works,
 *  never quite stopping, then gathering speed from that creep as the paint starts. No step in speed anywhere. */
function moved(drawing: number, painting: number) {
  const creep = (t: number) => CREEP.most * (1 - Math.exp((-t * CREEP.rate) / CREEP.most));
  if (painting <= 0) return creep(drawing);
  const began = drawing - painting;
  const slow = CREEP.rate * Math.exp((-began * CREEP.rate) / CREEP.most);
  const k = Math.min(1, painting / RUN.gather);
  // the speed eases from the creep's to the run's; this is that ease summed
  const gathered = RUN.gather * (k * k * k - (k * k * k * k) / 2) + Math.max(0, painting - RUN.gather);
  return creep(began) + slow * painting + (RUN.rate - slow) * gathered;
}

// The island hangs in its own pocket of warm, hazy sky (blender/out/look/island_sky.png): a wash round it, peach
// under it and pale blue over it, thinning to the bare page well before the page's edge. The colours are written
// as the screen shows them.
const HAZE = '#f3dcc0';
const SKY = /* glsl */ `
  uniform float uSky;
  uniform vec2 uCentre;
  uniform vec2 uReach;
  uniform vec3 uLow, uMid, uHigh; // by day (0.961, 0.824, 0.651), (0.973, 0.918, 0.824), (0.914, 0.937, 0.941); chips.ts turns them by night
  varying vec2 vNdc;
  void main() {
    vec2 q = (vNdc - uCentre) / uReach; // 1 at the island's rim
    vec3 low = uLow, mid = uMid, high = uHigh;
    float t = clamp(0.5 + q.y * 0.22, 0.0, 1.0);
    vec3 c = t < 0.5 ? mix(low, mid, t * 2.0) : mix(mid, high, t * 2.0 - 1.0);
    float a = uSky * (1.0 - smoothstep(1.0, 2.3, length(q))) * (1.0 - smoothstep(0.75, 1.0, abs(vNdc.y)));
    gl_FragColor = vec4(c * a, a);
  }
`;

function kitHeroScene(plan: Plan, move: Dolly, since: number): KitHero {
  const draw = createBlockout(plan, KIT_SCALE);
  const root = new THREE.Group(); // the drawing now, and the models beside it when they arrive
  root.add(draw.group);
  const scene = new THREE.Scene();
  const fog = new THREE.Fog(HAZE, 1, 100);
  scene.fog = fog;
  const sky = {
    uSky: { value: 0 }, uCentre: { value: new THREE.Vector2() }, uReach: { value: new THREE.Vector2(1, 1) },
    uLow: { value: new THREE.Color(0.961, 0.824, 0.651) }, uMid: { value: new THREE.Color(0.973, 0.918, 0.824) }, uHigh: { value: new THREE.Color(0.914, 0.937, 0.941) },
  };
  const backdrop = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.ShaderMaterial({
      uniforms: sky,
      vertexShader: 'varying vec2 vNdc; void main() { vNdc = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }',
      fragmentShader: SKY,
      // drawn at the far plane after everything solid, so it fills only what the island and clouds left empty
      transparent: true, premultipliedAlpha: true, depthWrite: false,
    }),
  );
  backdrop.frustumCulled = false;
  scene.add(backdrop);
  const hemi = new THREE.HemisphereLight('#e6ecff', '#7a6650', 1.15);
  scene.add(hemi);
  const key = new THREE.DirectionalLight('#ffd9a8', 1.75);
  key.position.set(0.52, 0.74, -0.42).multiplyScalar(22);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera;
  sc.left = sc.bottom = -3.5;
  sc.right = sc.top = 3.5;
  sc.near = 8;
  sc.far = 40;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.015;
  const fill = new THREE.DirectionalLight('#ccdeff', 0.6);
  fill.position.set(-27, 18, -23);
  const float = new THREE.Group();
  float.add(root);
  const turn = new THREE.Group();
  turn.rotation.y = Math.PI;
  turn.scale.setScalar(KIT_SCALE);
  turn.add(float);
  scene.add(key, key.target, fill, turn);
  return {
    scene, float, root, mixers: [], draw, since, loaded: false, ready: false, paintAt: null, move, sky, fog, fire: null, turn, dock: null,
    chips: null, lights: { hemi, key }, skip: false, table: null, tableAsked: false, room: null,
  };
}

function StageScene() {
  const { camera, size, gl } = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  const F = useRef<Pose | null>(null); // the hero's own framing, for this window
  const kitDock = useRef<Pose | null>(null); // where docking leaves the camera: the film's dock framing of the kit island
  const pose = useMemo<Pose>(() => ({ look: new THREE.Vector3(), az: 0, el: 0, d: 1 }), []);
  const loading = useMemo<Promise<unknown>[]>(() => [], []); // what the load gate waits for
  const live = useRef({
    t: 0,
    hover: { yaw: 0, pitch: 0, vy: 0, vp: 0, ty: 0, tp: 0 },
    drag: null as null | { x: number; y: number; ty: number; tp: number },
  });

  // ---- mount: the rail reads the toggles off the kit island's chips, once they are in
  useEffect(() => {
    bus.effective = (u) => kit.current?.chips?.effective(u) ?? null;
    if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__stage = { camera, gl, clock, prm };
    return () => {
      bus.effective = null;
    };
  }, [gl, camera]);

  // ---- the kit island for the hero. Its plan is two small files, and the drawing starts as soon as they are
  // in: that is the loading screen. The models follow, and the load gate below waits for them. If any of it
  // cannot load, the page stays paper
  const kit = useRef<KitHero | null>(null);
  const kitTried = useRef(false); // until the plan has loaded or failed the hero draws nothing: the page opens blank
  useEffect(() => {
    let on = true;
    const mixers: THREE.AnimationMixer[] = [];
    const made = Promise.all([readPlan(), fetch('/models/kit/hero_dolly.json').then((r) => r.json() as Promise<Dolly>)])
      .then(([plan, move]) => {
        if (!on) return;
        const k = kitHeroScene(plan, move, live.current.t);
        kit.current = k;
        if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__kit = k;
        // Beat 3's file first: what of the island it changes is merged apart (table.ts)
        return readTable()
          .then((file) => buildKit(mixers, plan, apartOf(file)).then((built) => Promise.all([built, createDock(built, KIT_SCALE), file])))
          .then(([built, dock, file]) => {
            // the blockout learns the island first, so the chips' weather goes on over its pop and paint
            k.draw.attach(built.root);
            const S = k.sky;
            return Promise.all([built, dock, createChips(built, dock, {
              scene: k.scene, lights: k.lights, sky: { low: S.uLow.value, mid: S.uMid.value, high: S.uHigh.value }, fog: k.fog, mixers,
              popped: k.draw.popped,
            }), file]);
          })
          .then(([built, dock, chips, file]) => {
            if (!on) return;
            k.root.add(built.root);
            k.fire = createFire(built.root, k.draw.popped);
            k.table = createTable(built, chips, file, plan, KIT_SCALE, mixers);
            k.room = createRoom();
            k.turn.add(dock.sheet);
            k.dock = dock;
            k.chips = chips;
            k.mixers = mixers;
            k.loaded = true;
          });
      })
      .catch(() => {
        if (on) kit.current = null;
      })
      .then(() => {
        if (on) kitTried.current = true;
      });
    loading.push(made);
    // the paint waits for the load gate, so none of it is spent on a page still warming up
    const begin = () => {
      if (kit.current) kit.current.ready = true;
    };
    window.addEventListener('gg-ready', begin);
    return () => {
      on = false;
      kit.current = null;
      kitTried.current = false;
      window.removeEventListener('gg-ready', begin);
    };
  }, [loading, cam]);

  // ---- pointer: the island leans toward the mouse (the heavy spring in tick eases it), and back to rest
  // when the mouse leaves the window; touch drags it instead. Under reduced motion tick zeroes it (hw)
  useEffect(() => {
    const L = live.current;
    const move = (e: PointerEvent) => {
      const nx = (e.clientX / window.innerWidth) * 2 - 1;
      const ny = -(e.clientY / window.innerHeight) * 2 + 1;
      if (e.pointerType === 'mouse') {
        L.hover.ty = nx * FOLLOW.yaw;
        L.hover.tp = ny * FOLLOW.pitch;
      } else if (L.drag) {
        L.hover.ty = clamp(L.drag.ty + ((e.clientX - L.drag.x) / window.innerWidth) * 70, -25, 25);
        L.hover.tp = clamp(L.drag.tp - ((e.clientY - L.drag.y) / window.innerHeight) * 30, -8, 8);
      }
    };
    const down = (e: PointerEvent) => {
      if (e.pointerType === 'mouse') return;
      L.drag = { x: e.clientX, y: e.clientY, ty: L.hover.ty, tp: L.hover.tp };
    };
    const up = () => (L.drag = null);
    const rest = () => {
      L.hover.ty = 0;
      L.hover.tp = 0;
    };
    const el = gl.domElement;
    window.addEventListener('pointermove', move, { passive: true });
    el.addEventListener('pointerdown', down, { passive: true });
    window.addEventListener('pointerup', up, { passive: true });
    window.addEventListener('pointercancel', up, { passive: true });
    document.documentElement.addEventListener('mouseleave', rest);
    return () => {
      document.documentElement.removeEventListener('mouseleave', rest);
      window.removeEventListener('pointermove', move);
      el.removeEventListener('pointerdown', down);
      window.removeEventListener('pointerup', up);
      window.removeEventListener('pointercancel', up);
    };
  }, [camera, gl]);

  // ---- resize: every framing is solved here, never per frame
  useEffect(() => {
    F.current = heroPose(size.width, size.height);
    kitDock.current = frameDock(size.width / Math.max(1, size.height), KIT_RIM);
    cam.fov = HERO_FOV;
    cam.near = 0.1;
    cam.far = 200;
    cam.updateProjectionMatrix();
    cam.layers.enable(STROKE_LAYER);
    setPencilResolution(size.width, size.height);
  }, [size.width, size.height, cam]);

  // the load gate (review 2): fonts in, the kit's plan and models in, then three drawn frames — the story
  // holds the scroll until `gg-ready`
  useEffect(() => {
    let off = false;
    let done = false;
    const h = () => {
      if (done || stats.frames < need) return;
      done = true;
      window.dispatchEvent(new Event('gg-ready'));
    };
    let need = Infinity;
    Promise.all([document.fonts?.ready ?? Promise.resolve(), ...loading]).then(() => {
      if (off) return;
      need = stats.frames + 3;
      frameHooks.push(h);
    });
    return () => {
      off = true;
      const i = frameHooks.indexOf(h);
      if (i >= 0) frameHooks.splice(i, 1);
    };
  }, [loading]);

  const tmpPos = useMemo(() => new THREE.Vector3(), []);
  const tmpLook = useMemo(() => new THREE.Vector3(), []);
  const q = useMemo(() => new THREE.Quaternion(), []);
  const q2 = useMemo(() => new THREE.Quaternion(), []);
  const axY = useMemo(() => new THREE.Vector3(0, 1, 0), []);
  const axR = useMemo(() => new THREE.Vector3(), []);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.1);
    const L = live.current;
    const f = F.current;
    if (!f) return;
    stepClock(dt);
    const u = clock.u;
    L.t += dt;
    const reduced = prm.reduced;

    // ---- hover spring (critically damped, heavy) and its decay into the dock
    const H = L.hover;
    const w = 3.6;
    for (const [k, v, tgt] of [['yaw', 'vy', H.ty], ['pitch', 'vp', H.tp]] as const) {
      const x0 = H[k] - tgt;
      const e = Math.exp(-w * dt);
      const kk = H[v] + w * x0;
      H[k] = tgt + (x0 + kk * dt) * e;
      H[v] = (H[v] - w * kk * dt) * e;
    }
    const hw = (1 - smooth(seg(u, 0, 0.9))) * (reduced ? 0 : 1);

    // ---- camera
    let docked: DockAt | null = null;
    let look: ChipsLook | null = null;
    // Beats 4 and 5: the island stays as Beat 3 leaves it (u 13), seen on the laptop through the room's own lens
    const inside = u >= ROOM_U && kit.current?.room?.loaded ? kit.current.room : null;
    const iu = Math.min(u, ROOM_U);
    // the kit island's own view at rest, then docking: down and in, to the film's dock framing of the kit
    // island (kitDock), along the move keyed in blender/dock.py
    const p = pose;
    p.look.copy(f.look);
    p.d = f.d;
    p.az = KIT_VIEW.az;
    p.el = KIT_VIEW.el;
    const hero = kit.current;
    if (hero) {
      docked = hero.dock?.at(u) ?? null;
      // the chips (u 2 to 8, and a click at any u): the goblin, the props, the night and the weather
      look = hero.chips?.at(u, dt, reduced) ?? null;
      const end = kitDock.current;
      if (docked && end) {
        p.look.lerp(end.look, docked.glide);
        p.az = lerp(p.az, end.az, docked.turn);
        p.el = lerp(p.el, end.el, docked.turn);
        p.d = Math.exp(lerp(Math.log(p.d), Math.log(end.d), docked.dolly));
      }
      // the small drift toward his climb (blender/chips.py): the look point up, the camera with it, and in a little
      if (look) {
        p.look.y += look.up * KIT_SCALE;
        p.d *= 1 - look.into;
      }
      // Beat 3 (u 8 to 13): the party, the land and the die over what the chips left at u 8, and its camera on
      // from that dock framing; held at 13 after it
      hero.table?.at(iu, dt, reduced);
      if (hero.table && u > 8) hero.table.camera(iu, p, cam.aspect, p);
      // the way in gives way to the scroll
      const w = 1 - smooth(seg(u, 0, 0.06));
      if (hero.paintAt === null && !hero.skip && hero.loaded && hero.ready && L.t - hero.since >= DRAWN) {
        if (u > 0.02) hero.skip = true;
        else hero.paintAt = L.t;
      }
      if (!reduced && !hero.skip) {
        // its way in: close over the drawing, creeping, then back and round to that view as the paint crosses
        const [drawing, painting] = clocks(L.t - hero.since, hero.paintAt === null ? -1 : L.t - hero.paintAt);
        const m = dollyAt(hero.move, moved(drawing, painting));
        p.az += m.az * w;
        p.el += m.el * w;
        p.d *= 1 + (m.d - 1) * w;
      }
    }
    if (inside) {
      // the island's camera for the screen's picture, and the room's for the window
      placeCamera(inside.lens, p);
      inside.lens.updateMatrixWorld();
      inside.at(u, reduced, cam);
    } else placeCamera(cam, p);
    cam.updateMatrixWorld();
    if (hero && !inside) {
      // where the kit island's centre and reach fall in the lens at this pose, before the breath, the lean and
      // HERO_REST's own turn of the lens (hero.ts): the homepage's glide works in these
      tmpPos.set(0, 0, 0).applyMatrix4(cam.matrixWorldInverse);
      const t = Math.tan((cam.fov * DEG) / 2);
      const z = -tmpPos.z;
      Object.assign(HERO_REST.seen, { w: size.width, h: size.height, x: tmpPos.x / (z * t * cam.aspect), y: tmpPos.y / (z * t), r: (5.2 * KIT_SCALE) / (z * t) });
    }
    // breath (still under reduced motion) + the hover orbit about the island's centre
    const breath = 1 + HERO_DOLLY.amp * Math.sin((L.t * Math.PI * 2) / HERO_DOLLY.periodS) * hw;
    tmpPos.copy(cam.position).sub(p.look).multiplyScalar(breath).add(p.look);
    tmpLook.copy(p.look);
    if (hw > 0) {
      axR.setFromMatrixColumn(cam.matrixWorld, 0);
      q.setFromAxisAngle(axY, -H.yaw * DEG * hw);
      q2.setFromAxisAngle(axR, H.pitch * DEG * hw);
      q.multiply(q2);
      tmpPos.applyQuaternion(q);
      tmpLook.applyQuaternion(q);
    }
    if (!inside) {
      cam.position.copy(tmpPos);
      cam.lookAt(tmpLook);
    }
    cam.updateMatrixWorld();

    // past the chips (u 8) the kit island finishes its own takes at once, so nothing is left paused or handed on
    if (!look || u > 8) kit.current?.chips?.settle();
    // the site's palette follows the island's look
    if (look) {
      sceneOut.night = look.night;
      sceneOut.rain = look.rain;
      sceneOut.snow = look.snow;
    }
    sceneOut.island = !!look;
    sceneOut.freeze = look && kit.current?.table ? kit.current.table.grey(u) : 0;

    // ---- render (nothing to draw once the page has carried the stage away)
    const W = size.width, Hh = size.height;
    if (!nav.stageVisible) {
      for (const h of frameHooks) h(u, dt);
      return;
    }
    const canvas = gl.domElement;
    // under reduced motion the kit island scrubs through (no held cut inside it), and the room's held framings swap at
    // a paper dip, as the film's did
    canvas.style.opacity = reduced ? String(roomDip(u)) : '1';
    const k = kit.current;
    if (!k) {
      // the kit's plan is still loading: leave the paper bare, so the drawing is the first thing seen. If it could
      // not load, the page's words need not wait for its paint
      if (kitTried.current) sceneOut.painted = 1;
    } else {
      // the hero: the kit island afloat (a slow bob and drift, held still under reduced motion), the goblin idling;
      // then docking, which settles the bob, lifts the sky and clouds away and brings the sheet in under it.
      // His clips were set for this u with the camera above, before his mixer runs here
      const m = reduced ? 0 : 1;
      // Beat 3's figures and land load once the entrance is over (or skipped, or the scroll has begun)
      if (k.loaded && k.table && !k.tableAsked && (k.skip || u > 0.3 || (k.paintAt !== null && L.t - k.paintAt > 4))) {
        k.tableAsked = true;
        k.table.load(gl, k.scene, cam).catch(() => {});
        k.room?.load(gl, k.scene).catch(() => {});
      }
      // in Beat 3's freeze nothing lives but the goblin and the die (table.ts)
      const run = k.table?.still(iu) ? 0 : 1;
      // from u 13 the island is drawn through the room's lens, into the laptop's screen
      const isl = inside ? inside.lens : cam;
      for (const mixer of k.mixers) mixer.update(dt * m);
      const bob = (docked?.bob ?? 1) * m;
      k.float.position.y = (Math.sin(L.t * 0.9) * 0.13 + Math.sin(L.t * 0.37) * 0.05) * bob;
      k.float.rotation.y = Math.sin(L.t * 0.27) * 0.1 * bob;
      // the page opens as paper: the sky comes in behind the island as the paint crosses it, and goes again as
      // the island docks
      const painted = reduced || k.skip
        ? k.draw.at(Infinity, k.loaded ? Infinity : -1)
        : k.draw.at(L.t - k.since, k.paintAt === null ? -1 : L.t - k.paintAt);
      sceneOut.painted = painted;
      // what lives on it once painted (life.ts, fire.ts): wind in the trees, drifting clouds, the fire. After
      // the entrance has set the lamps, since the fire's flicker rides on them
      stepLife(dt * run, m);
      LIFE.uAway.value = docked?.away ?? 0;
      k.fire?.update(dt * m * run, m, look?.lantern ?? 0);
      if (k.dock) k.dock.rope.visible = k.draw.popped(k.dock.lip[0], k.dock.lip[1]) > 0.5;
      // the single-hero page rests the island right of centre (hero.ts HERO_REST): the lens turns to that as
      // the paint crosses, so the drawing has the whole window and the painted island settles to the right
      HERO_REST.fit?.(W, Hh);
      if (HERO_REST.right !== 0 || HERO_REST.size !== 1 || HERO_REST.down !== 0) {
        const s = painted * painted * (3 - 2 * painted);
        cam.zoom = lerp(1, HERO_REST.size, s);
        cam.setViewOffset(W, Hh, -HERO_REST.right * W * s, -HERO_REST.down * Hh * s, W, Hh);
      } else if (cam.view?.enabled) {
        cam.zoom = 1;
        cam.clearViewOffset();
      }
      const sky = docked?.sky ?? 1;
      k.sky.uSky.value = painted * painted * (3 - 2 * painted) * sky;
      // the wash follows the island on the screen, and reaches as far as the island is wide there
      const reach = (5.2 * KIT_SCALE * isl.zoom) / (isl.position.length() * Math.tan((isl.fov * DEG) / 2));
      tmpPos.set(0, 0, 0).project(isl);
      k.sky.uCentre.value.set(tmpPos.x, tmpPos.y);
      k.sky.uReach.value.set(reach / isl.aspect, reach);
      // haze begins at the island's near rim and thickens behind it; it clears with the sky, off the sheet
      k.fog.near = isl.position.length() - 5.2 * KIT_SCALE + (1 - sky) * 400;
      k.fog.far = k.fog.near + 40 * KIT_SCALE;
      // the night's and the weather's lights over the lamps the blockout has set, his brim, the taper's flame, the
      // line, the stars behind the island (all after his mixer has run and the lens has its last turn)
      k.chips?.after(dt * m * run, m, isl);
      // Beat 3 over that: the goblin in or out of the sack, the die, the fire's light in the freeze, the names
      k.table?.after(iu, look, isl);
      if (inside)
        inside.render(gl, cam, (target) => {
          gl.setRenderTarget(target);
          gl.render(k.scene, isl);
          gl.setRenderTarget(null);
        });
      else {
        gl.render(k.scene, cam);
        k.table?.ink(gl, cam);
      }
    }

    for (const h of frameHooks) h(u, dt);
    stats.frames++;
  }, 1);

  return null;
}

/** under reduced motion the room's held framings swap at a paper dip too */
function roomDip(u: number) {
  return Math.min(clamp(Math.abs(u - 13.25) / 0.18), clamp(Math.abs(u - 16.65) / 0.18));
}

export default function Stage() {
  return (
    <Canvas
      className="stage-canvas"
      // sized by its layout box, so a transform on a wrapper (the homepage's scroll curtain) never resizes it
      resize={{ offsetSize: true }}
      flat
      shadows="percentage"
      dpr={[1, 2]}
      gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
      camera={{ fov: HERO_FOV, near: 0.1, far: 200, position: [0, 5, -9] }}
    >
      <StageScene />
    </Canvas>
  );
}
