import { useEffect, useLayoutEffect, useMemo, useRef } from 'react';
import { Canvas, flushSync, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { HERO_FOV, ISLAND_RX, HERO_REST } from '../hero/film/stages/hero.ts';
import { build as buildKit, readPlan, type Plan } from '../island/kit';
import { programs, ready, relight, upload } from '../island/ready';
import { createBlockout, clocks, DRAWN, type Blockout } from '../island/blockout';
import { LIFE, stepLife } from '../island/life';
import { petalsIn, tread } from '../island/meadow';
import { createFire, type Fire } from '../island/fire';
import { createDock, type Dock, type DockAt } from '../island/dock';
import { createChips, createFall, readChips, readStorm, type Chips, type ChipsLook, type Fall } from '../island/chips';
import { apartOf, createTable, LAND, pencil, readTable, type Table } from '../island/table';
import { createRoom, type Room } from '../island/room';
import { createSky, type Sky } from '../island/sky';
import { createAct, type Act } from '../island/act';
import { createFeet, type Feet } from '../island/feet';
import { pencilNight, setPencilResolution, STROKE_LAYER } from '../hero/film/pencil.ts';
import { clock, film, stepFilm, U_MAX } from './clock';
import { clamp, lerp, seg, smooth } from './ease';
import { closer, heroPose, frameDock, placeCamera, readPath, type Pose } from './camera';
import { frameHooks, goblin, stats, prm, sceneOut, live as bus, nav, stage, wanted, moment } from './bus';
import { actions, chipOf, saved } from './state';
import { kept } from '../kept';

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
  // the sky painted round it (sky.ts)
  sky: Sky;
  fog: THREE.Fog;
  // the campfire's embers, smoke and flicker (fire.ts), once the models are in
  fire: Fire | null;
  // the island's own space, and the docking in it (dock.ts), once the models are in
  turn: THREE.Group; dock: Dock | null;
  // the rain and the snow (chips.ts createFall), which fall on the drawing before the models are in
  fall: Fall | null;
  // the chips after it (chips.ts, u 2 to 8), and the lights the night and the weather turn
  chips: Chips | null; lights: { hemi: THREE.HemisphereLight; key: THREE.DirectionalLight; back: THREE.DirectionalLight };
  // Beat 3 (table.ts, u 8 to 13): set up with the chips, its figures and land loaded once the visitor reaches for the
  // film; the room of Beats 4 and 5 (room.ts, u 13 to 18) with them
  table: Table | null; tableAsked: boolean; room: Room | null;
  // the performance's clock over all three (act.ts): where what is acted is, which goes after the scroll in its own time
  act: Act | null;
  // how far under it the sheet was a frame ago (dock.ts)
  lift: number;
  feet: Feet;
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

const HAZE = '#f3dcc0';

async function kitHeroScene(gl: THREE.WebGLRenderer, plan: Plan, move: Dolly): Promise<KitHero> {
  const draw = await createBlockout(plan, KIT_SCALE);
  const root = new THREE.Group(); // the drawing now, and the models beside it when they arrive
  root.add(draw.group);
  const scene = new THREE.Scene();
  const fog = new THREE.Fog(HAZE, 1, 100);
  scene.fog = fog;
  const sky = createSky(gl, scene);
  const hemi = new THREE.HemisphereLight('#e6eeff', '#8a6f4e', 1.12);
  scene.add(hemi);
  const key = new THREE.DirectionalLight('#ffd7a0', 1.9);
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
  // the light from behind by day and of the moon by night (chips.ts), out until the models are in. It is counted from the start: with
  // one light more all that is drawn would be drawn by other shaders
  const back = new THREE.DirectionalLight('#ffffff', 0);
  const float = new THREE.Group();
  float.add(root);
  const turn = new THREE.Group();
  turn.rotation.y = Math.PI;
  turn.scale.setScalar(KIT_SCALE);
  turn.add(float);
  scene.add(key, key.target, fill, back, back.target, turn);
  return {
    scene, float, root, mixers: [], draw, since: 0, loaded: false, ready: false, paintAt: null, move, sky, fog, fire: null, turn, dock: null,
    fall: null, chips: null, lights: { hemi, key, back }, skip: false, table: null, tableAsked: false, room: null, act: null, lift: 0, feet: createFeet(),
  };
}

/** Whether a homepage has the stage (resident.tsx says), and what the scene does when that changes */
export interface Hold { parked: boolean; turn: null | (() => void) }

function StageScene({ hold }: { hold: Hold }) {
  const { camera, size, gl, get, frameloop } = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  const F = useRef<Pose | null>(null); // the hero's own framing, for this window
  const kitDock = useRef<Pose | null>(null); // where docking leaves the camera: the film's dock framing of the kit island
  const pose = useMemo<Pose>(() => ({ look: new THREE.Vector3(), az: 0, el: 0, d: 1 }), []);
  const loading = useMemo<Promise<unknown>[]>(() => [], []); // what the load gate waits for
  const live = useRef({
    t: 0,
    hover: { yaw: 0, pitch: 0, vy: 0, vp: 0, ty: 0, tp: 0 },
    drag: null as null | { x: number; y: number; ty: number; tp: number },
    // how free the camera is to go in on the acts, and to drift with a clicked take
    ease: { near: 1, vn: 0, drift: 0, vd: 0 },
  });

  // ---- mount: the rail reads the toggles off the kit island's chips, once they are in
  useEffect(() => {
    bus.effective = (u) => kit.current?.chips?.effective(u) ?? null;
    // (reading a program's messages holds the page up till the browser has built it)
    gl.debug.checkShaderErrors = import.meta.env.DEV;
    if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__stage = { camera, gl, clock, prm };
    if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__film = film;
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
    const made = Promise.all([readPlan(), fetch(kept('/models/kit/hero_dolly.json')).then((r) => r.json() as Promise<Dolly>), readPath()])
      .then(async ([plan, move]) => {
        const k = await kitHeroScene(gl, plan, move);
        await programs(gl, [{ of: k.scene, cam, lit: [k.scene], fog: k.fog }]);
        if (!on) return;
        k.since = live.current.t;
        kit.current = k;
        if (import.meta.env.DEV) (window as unknown as Record<string, unknown>).__kit = k;
        const falling = readChips().then(async (file) => {
          k.sky.paint(file.looks);
          const fall = createFall(file);
          // (the freeze's pencil goes on them now: put on once they fall, it would have their shaders built again)
          pencil(fall.group);
          await programs(gl, [{ of: fall.group, cam, lit: [k.scene], fog: k.fog }]);
          k.root.add((k.fall = fall).group);
          return { file, fall };
        });
        // with rain or snow saved the storm cloud is drawn with the rest of the island. (What falls is waited for below)
        const { weather } = saved;
        falling
          .then(({ file }) => (weather === 'clear' ? null : readStorm(file, weather)))
          .then((storm) => {
            if (on && storm) k.draw.add(storm.solid, storm.placed);
          })
          .catch(() => {});
        // Beat 3's file first: what of the island it changes is merged apart (table.ts)
        return readTable()
          .then((file) => buildKit(mixers, plan, apartOf(file)).then((built) => Promise.all([built, createDock(built, KIT_SCALE), file, falling])))
          .then(([built, dock, file, chipsFile]) => {
            // the blockout learns the island first, so the chips' weather goes on over its pop and paint
            k.draw.attach(built.root);
            return Promise.all([built, dock, createChips(built, dock, {
              scene: k.scene, lights: k.lights, sky: k.sky, fog: k.fog, mixers,
              popped: k.draw.popped, fall: chipsFile.fall,
            }, chipsFile.file), file]);
          })
          .then(async ([built, dock, chips, file]) => {
            if (!on) return;
            // what falls is the island's for the freeze's pencil (table.ts)
            if (k.fall) built.root.add(k.fall.group);
            k.fire = createFire(built.root, k.draw.popped);
            k.table = createTable(built, chips, file, plan, KIT_SCALE, mixers);
            k.act = createAct(
              [{ from: 0, secs: dock.secs, least: dock.least }, { from: 2, secs: chips.secs, least: chips.least }, { from: 8, secs: k.table.secs, least: k.table.least }],
              chips.goblin,
            );
            // a bound kicks up the turf where he leaves it, and more where he comes down
            k.act.step = (at, landing) => chips.fx.dust(at.setY(at.y + 0.01), landing ? 10 : 6, landing ? 0.075 : 0.06, 0, 0);
            k.room = createRoom();
            k.turn.add(dock.sheet);
            k.dock = dock;
            k.chips = chips;
            k.mixers = mixers;
            if (k.fall) k.root.add(k.fall.group); // (seen on the drawing till the island is)
            // all of it is got ready beside the drawing. Its lamps count in the shaders of everything on the page, so what is
            // there already (the drawing, the sky, what falls) is asked for again with them on
            const lit = [k.scene, built.root], how = { cam, lit, fog: k.fog };
            petalsIn(k.root);
            await upload(gl, built.root);
            await programs(gl, [{ of: k.scene, ...how }]);
            await ready(gl, [{ of: built.root, ...how }, { of: dock.sheet, ...how }]);
            if (!on) return;
            k.root.add(built.root);
            if (k.fall) built.root.add(k.fall.group);
            relight(gl, k.scene, cam);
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
  }, [loading, cam, gl]);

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

  // ---- resize: every framing is solved here, never per frame. In the same step as the size itself, so a stage that
  // wakes in a window of another size is framed for it in its first picture
  useLayoutEffect(() => {
    F.current = heroPose(size.width, size.height);
    kitDock.current = frameDock(size.width / Math.max(1, size.height), KIT_RIM);
    cam.fov = HERO_FOV;
    cam.near = 0.1;
    cam.far = 200;
    cam.updateProjectionMatrix();
    cam.layers.enable(STROKE_LAYER);
    setPencilResolution(size.width, size.height);
  }, [size.width, size.height, cam]);

  // ---- parked while no homepage has it: no frame runs. Woken, it draws one frame there and then, at the size of the
  // box it is in now, so the returning page's first picture has the island in it
  useLayoutEffect(() => {
    const still = () => {
      get().setFrameloop('never');
      get().internal.frames = 0;
    };
    hold.turn = () => {
      const k = kit.current;
      if (hold.parked) {
        // a take he was on ends here, so the look that was clicked is the one the next page is in
        k?.chips?.settle();
        return still();
      }
      // left before it was painted, and the models have come in since: there is nothing left to draw it for
      if (k?.loaded && sceneOut.painted < 1) k.skip = true;
      const box = gl.domElement.closest<HTMLElement>('.stage-canvas')!;
      const W = box.offsetWidth, H = box.offsetHeight, was = get().size;
      if (W && H && (W !== was.width || H !== was.height)) flushSync(() => get().setSize(W, H, was.top, was.left));
      get().advance(get().clock.elapsedTime + 1 / 60);
      get().setFrameloop('always');
    };
    // (the canvas starts its loop again whenever it takes a new size)
    if (hold.parked && frameloop !== 'never') still();
    return () => {
      hold.turn = null;
    };
  }, [hold, gl, get, frameloop]);

  // the load gate (review 2): fonts in, the kit's plan and models in, then three drawn frames — the story
  // holds the scroll until `gg-ready`
  useEffect(() => {
    let off = false;
    let done = false;
    const h = () => {
      if (done || stats.frames < need) return;
      done = true;
      stage.ready = true;
      moment('gg-ready');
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
    stepFilm(dt, kit.current);
    const u = clock.u;
    if (u > 0) moment('gg-film-start');
    if (u >= U_MAX) moment('gg-film-end');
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
    // where the performance is (act.ts): what is acted is read there; the camera and the page stay with u
    const act = hero?.act ?? null;
    const pu = act ? act.at(u, actions.story && !reduced) : u;
    const ip = Math.min(pu, ROOM_U);
    if (hero) {
      docked = hero.dock?.at(u, pu, act) ?? null;
      // the chips (u 2 to 8, and a click at any u): the goblin, the props, the night and the weather
      look = hero.chips?.at(u, dt, reduced, act) ?? null;
      const end = kitDock.current;
      if (docked && end) {
        p.look.lerp(end.look, docked.glide);
        p.az = lerp(p.az, end.az, docked.turn);
        p.el = lerp(p.el, end.el, docked.turn);
        p.d = Math.exp(lerp(Math.log(p.d), Math.log(end.d), docked.dolly));
      }
      // the camera follows u, but for a click: it stays back while he is off on something that is another beat's, and
      // drifts a little toward his climb (blender/chips.py): the look point up, the camera with it, and in
      const E = L.ease, run = actions.running;
      const off = run && chipOf(run) !== (u < 4 ? 'light' : u < 6 ? 'weather' : 'encounters');
      for (const [k, v, to] of [['near', 'vn', off ? 0 : 1], ['drift', 'vd', run ? 1 : 0]] as const) {
        const x0 = E[k] - to, e = Math.exp(-3 * dt), kk = E[v] + 3 * x0;
        E[k] = to + (x0 + kk * dt) * e;
        E[v] = (E[v] - 3 * kk * dt) * e;
      }
      if (look) {
        p.look.y += look.up * KIT_SCALE * E.drift;
        p.d *= 1 - look.into * E.drift;
      }
      // Beat 3 (u 8 to 13): the party, the land and the die over what the chips left at u 8, and its camera on
      // from that dock framing; held at 13 after it
      hero.table?.at(iu, dt, reduced, ip, act);
      if (hero.table && u > 8) hero.table.camera(iu, p, cam.aspect, p);
      // then the story's own path over all of it (camera.ts)
      closer(iu, p, cam.aspect, KIT_SCALE, E.near);
      // everyone has posed him for this frame: his bound over whatever the performance skipped
      act?.settle(dt, actions.story && !reduced);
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
    sceneOut.freeze = look && kit.current?.table ? kit.current.table.grey(ip) : 0;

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
      // then docking, which settles the bob, lifts the near clouds away, lets the sky down onto the horizon and brings the
      // sheet in under it.
      // His clips were set for this u with the camera above, before his mixer runs here
      const m = reduced ? 0 : 1;
      // Beat 3's figures and land, and the room, load once the visitor reaches for the film (Home.tsx) or it has begun:
      // who never plays it never fetches them
      if (k.loaded && k.table && !k.tableAsked && (wanted.film || u > 0)) {
        k.tableAsked = true;
        // (the party's own paces are known once it is in: act.ts)
        moment('gg-film-asked');
        const party = k.table.load(gl, k.scene, cam).then(() => k.act?.lay());
        const room = k.room?.load(gl, k.scene, party);
        Promise.all([party, room]).then(() => moment('gg-film-files'), () => {});
      }
      // in Beat 3's freeze nothing lives but the goblin and the die (table.ts)
      const run = k.table?.still(ip) ? 0 : 1;
      // from u 13 the island is drawn through the room's lens, into the laptop's screen
      const isl = inside ? inside.lens : cam;
      k.feet.undo();
      for (const mixer of k.mixers) mixer.update(dt * m);
      // no figure's limb outruns the frame, whatever its clips ask of it (act.ts SLEW)
      if (k.act && k.table) {
        for (const o of k.table.figures()) k.act.watch(o);
        for (const s of k.chips?.monsters ?? []) k.act.watch(s.holder);
        k.act.come(dt * m, !reduced);
        // what each does of itself, over its clips (alive.ts)
        k.table.alive(ip, dt * m * run, !reduced, look, isl);
        k.chips?.alive(dt * m, !reduced, isl);
        k.act.calm(dt * m, !reduced);
        // and a foot that is down stays put (feet.ts), but not on a bound
        if (k.chips) k.feet.watch(k.chips.goblin.node);
        for (const o of k.table.figures()) k.feet.watch(o);
        const him = k.chips?.goblin.node, act = k.act;
        k.feet.plant(dt * m, reduced || act.jumped, (o) => o === him && (act.bounding || k.chips!.leaping()));
      }
      // the rope goes by his hand (rope.ts)
      k.dock?.hold();
      const bob = (docked?.bob ?? 1) * m;
      k.float.position.y = (Math.sin(L.t * 0.9) * 0.13 + Math.sin(L.t * 0.37) * 0.05) * bob;
      k.float.rotation.y = Math.sin(L.t * 0.27) * 0.1 * bob;
      // the page opens as paper: the sky comes in behind the island as the paint crosses it
      const painted = reduced || k.skip
        ? k.draw.at(Infinity, k.loaded ? Infinity : -1)
        : k.draw.at(L.t - k.since, k.paintAt === null ? -1 : L.t - k.paintAt);
      sceneOut.painted = painted;
      // by night the drawing is in a light line, turned over the middle of the dusk as the page's own ink is (site/theme.ts);
      // once it is painted the pencil is the room's
      pencilNight(painted < 1 ? smooth(seg(look?.night ?? saved.night, 0.45, 0.75)) : 0);
      if (!k.chips) k.fall?.at(dt * m, m, saved.weather === 'rain' ? 1 : 0, saved.weather === 'snow' ? 1 : 0);
      // what lives on it once painted (life.ts, fire.ts): wind in the trees, drifting clouds, the fire. After
      // the entrance has set the lamps, since the fire's flicker rides on them
      stepLife(dt * run, m);
      if (k.chips && k.table) tread(dt * run, m, k.root, [k.chips.goblin.node, ...k.table.figures(), ...k.chips.monsters.map((s) => s.holder)], LAND.uLandS.value);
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
      // the sky follows the island on the screen, as wide as the island is there, and settles on the map's horizon as it
      // docks. On the homepage its left is the words'
      const reach = (5.2 * KIT_SCALE * isl.zoom) / (isl.position.length() * Math.tan((isl.fov * DEG) / 2));
      k.sky.at(gl, { lens: isl, reach, amount: painted * painted * (3 - 2 * painted), dock: 1 - sky, words: clamp(HERO_REST.right / 0.1), dt: dt * m });
      // haze begins at the island's near rim and thickens behind it; it clears with the sky, off the sheet
      k.fog.near = isl.position.length() - 5.2 * KIT_SCALE + (1 - sky) * 400;
      k.fog.far = k.fog.near + 40 * KIT_SCALE;
      // the night's and the weather's lights over the lamps the blockout has set, his brim, the taper's flame, the
      // line (all after his mixer has run and the lens has its last turn)
      k.chips?.after(dt * m * run, m, isl, dt * m);
      // the island comes down on its sheet: dust off the paper all round its rim
      if (k.dock && k.chips && docked) {
        if (m && actions.story && !act?.jumped && k.lift > 0.06 && docked.lift <= 0.06)
          for (let i = 0; i < 26; i++) {
            const a = (i / 26) * Math.PI * 2;
            k.chips.fx.dust(tmpPos.set(Math.cos(a) * 4.7, k.dock.ground + 0.05, Math.sin(a) * 4.7), 2, 0.15, Math.cos(a) * 0.7, Math.sin(a) * 0.7);
          }
        k.lift = docked.lift;
      }
      // Beat 3 over that: the goblin in or out of the sack, the die, the fire's light in the freeze, the names
      k.table?.after(ip, look, isl, dt * m, act);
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
      moment('gg-pencil');
      if (k.loaded && sceneOut.painted === 1) moment('gg-painted');
    }

    // where the goblin is on the screen, as he was just drawn: his body is from 0.1 under his feet to 1.2 over them
    const him = k && !inside && sceneOut.painted === 1 ? k.chips?.goblin.node : null;
    if (him) {
      him.getWorldPosition(tmpPos);
      const m = him.getWorldScale(tmpLook).y;
      tmpLook.copy(tmpPos).setY(tmpPos.y + 1.2 * m).project(cam);
      const top = tmpLook.y;
      tmpLook.copy(tmpPos).setY(tmpPos.y - 0.1 * m).project(cam);
      const foot = tmpLook.y;
      tmpPos.setY(tmpPos.y + 0.55 * m).project(cam);
      goblin.at = { x: tmpPos.x, y: tmpPos.y, tall: (top - foot) / 2 };
    } else goblin.at = null;

    for (const h of frameHooks) h(u, dt);
    stats.frames++;
  }, 1);

  return null;
}

/** under reduced motion the room's held framings swap at a paper dip too */
function roomDip(u: number) {
  return Math.min(clamp(Math.abs(u - 13.25) / 0.18), clamp(Math.abs(u - 16.65) / 0.18));
}

export default function Stage({ hold }: { hold: Hold }) {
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
      <StageScene hold={hold} />
    </Canvas>
  );
}
