import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import { lifeOf } from './life';
import { bend } from './meadow';
import { breathe, spent } from '../stage/slices';
import { kept } from '../kept';

// THE KIT. The camp island as Blender exports it: one GLB per piece, a manifest saying what each slot
// is, a layout saying where each one stands. build() assembles it; nothing here knows what a tree is.
// &proof=1 holds everything still for step 1's match view; &play=1 runs the pieces' looping clips.
//
// Blender is Z-up, the files and this scene are Y-up: (x, y, z) there is (x, z, -y) here.

const KIT = '/models/kit/';
// every loader asks by these addresses, for what a model's file names inside itself too
THREE.DefaultLoadingManager.setURLModifier(kept);
const QUERY = new URLSearchParams(window.location.search);
// both are test switches, read in development only
export const PROOF = import.meta.env.DEV && QUERY.get('proof') === '1';
export const PLAY = import.meta.env.DEV && QUERY.get('play') === '1';

/** The island's floor, laid as tiles (blender/floor_place_v5.py writes it): each cell as (i, j, how high its middle lies), which starts at
 *  origin + (i, j) * cell; the stepping slabs as (x, y, half a side); the outline; the rock's outline at a few depths. Blender's axes. */
export type FloorPlan = {
  cell: number; origin: [number, number];
  grass: [number, number, number][]; court: [number, number, number][]; half: [number, number, number][];
  slab: [number, number, number][]; rim: [number, number][];
  under: { rings: { z: number; at: [number, number]; r: number[] }[]; tip: [number, number, number] };
};
type Variant = { glb: string; node?: string; bounds?: number[]; clips?: { name: string; loop: boolean }[]; plan?: FloorPlan };
type Manifest = { slots: Record<string, { default: string; variants: Record<string, Variant> }> };
type Instance = { slot: string; variant?: string; pos: [number, number, number]; yaw?: number; scale?: number; tint?: Tint };
type Layout = { stage: { table_z: number }; instances: Instance[]; meadow?: string[]; life: Life };
type Tint = [number, number, number];
/** What comes and goes on the island (camp.ts): each puddle's place, turn and size, and each perch of the bird's and its turn */
export type Life = { puddles: [number, number, number, number, number][]; perches: [number, number, number, number][] };
/** What stands where, without the models: two small files, enough to block the island out while they load. */
export type Plan = { manifest: Manifest; layout: Layout };
/** `goblin`: his rig, its mixer, and every clip he has, for the beats that step them (dock.ts) */
export type Built = {
  root: THREE.Group; loose: THREE.Group; tableY: number; life: Life;
  goblin: { node: THREE.Object3D; mixer: THREE.AnimationMixer; clips: THREE.AnimationClip[] };
};

// the island's soft shadow on the table: the Blender lamp is 27 m wide, so it is a stain, not an outline
export const STAIN = (() => {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  const fade = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  fade.addColorStop(0, 'rgba(10, 6, 4, 0.55)');
  fade.addColorStop(0.55, 'rgba(10, 6, 4, 0.32)');
  fade.addColorStop(1, 'rgba(10, 6, 4, 0)');
  g.fillStyle = fade;
  g.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(c);
})();

/** THE MEADOW'S PLANTS (blender/plants_v5.py makes them, plants_place_v5.py sets them out): a line of a file's `meadow` is one clump, its
 *  model, x, y, z, turn, size and tint, and on the land its pop range. Read into pieces like the rest: grass or flowers by the model's name. */
export function sown(lines: string[] = []) {
  return lines.map((line) => {
    const [variant, ...n] = line.split(' '), [x, y, z, yaw, scale, r, g, b, up = 0, there = 0] = n.map(Number);
    return {
      slot: /^(low|seam|tuft|tall)_/.test(variant) ? 'grass' : 'flowers', variant,
      at: [x, y, z] as Tint, yaw, scale, tint: [r, g, b] as Tint, pop: [up, there] as [number, number],
    };
  });
}

/** One of them, out of the file that holds them all. */
export function plant(file: THREE.Object3D, name: string, tint: Tint) {
  const mesh = file.getObjectByName(name)!.clone() as THREE.Mesh;
  const m = mesh.material as THREE.MeshStandardMaterial;
  // a card's edge is cut a sample at a time, or the thin blades crawl. The paper shows through the canvas wherever its alpha is
  // short of 1, so a cut edge may only add to the alpha that is there
  m.alphaToCoverage = true;
  m.alphaTest = 0.42;
  m.blending = THREE.CustomBlending;
  m.blendSrc = m.blendSrcAlpha = m.blendDstAlpha = THREE.OneFactor;
  m.blendDst = THREE.ZeroFactor;
  const node = new THREE.Group();
  node.add(mesh);
  node.userData.tint = tint;
  node.userData.low = /^(low|seam|tuft)_/.test(name);
  return node;
}

/** A plant's own tint, on all of it but a flower's head. */
function tinted(flat: THREE.BufferGeometry, tint: Tint) {
  const c = flat.getAttribute('color'), b = flat.getAttribute('_bend'), out = new Float32Array(c.count * 3);
  for (let i = 0; i < c.count; i++) for (let k = 0; k < 3; k++) out[i * 3 + k] = c.getComponent(i, k) * (b.getY(i) > 0.5 ? 1 : tint[k]);
  flat.setAttribute('color', new THREE.BufferAttribute(out, 3));
}

/** What Beat 3 must change of the island (table.ts) is merged apart from the rest, under a tag of its own: '' for
 *  everything else. `piece` is the placed piece, `mesh` one of its meshes. */
export type Apart = (piece: THREE.Object3D, mesh: THREE.Mesh) => string;

export function place(node: THREE.Object3D, pos: [number, number, number], yaw = 0, scale = 1) {
  node.position.set(pos[0], pos[2], -pos[1]);
  node.rotation.y = THREE.MathUtils.degToRad(yaw);
  node.scale.multiplyScalar(scale);
  node.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
    // the files carry lamp strengths in candela; this scene's sun is in Blender's small numbers
    if ((o as THREE.PointLight).isPointLight) (o as THREE.PointLight).intensity /= 10000;
  });
}

/** THE GROUND'S PAINTING (blender/ground_atlas_v5.py). The island's file and the land's name the same two pictures, the colours and
 *  their relief: whichever comes second takes the first's, so they are on the card once. The dock looks along the floor, hence the
 *  anisotropy; and the material is marked (`ground`), for the weather lies on it by its paint (chips.ts). */
let painting: { map: THREE.Texture; normalMap: THREE.Texture } | undefined;
export function painted(o: THREE.Object3D) {
  o.traverse((c) => {
    const m = (c as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined;
    if (!m?.map || !m.normalMap || m.userData.ground) return;
    m.userData.ground = true;
    painting ??= { map: m.map, normalMap: m.normalMap };
    m.map = painting.map;
    m.normalMap = painting.normalMap;
    m.map.anisotropy = m.normalMap.anisotropy = 8;
  });
}

/** A FIGURE'S FILE: the goblin, one of the party, a skeleton. One that brings a colour map keeps the smooth material it
 *  came with, its maps and all, and that material is marked (`figure`), so that the weather (chips.ts) and the pencil
 *  (table.ts) take it for the kit's own; a faceted one, coloured a vertex, is drawn as it always was. Its hair and brows
 *  (`<name>_soft`) and its glasses (`<name>_lens`) throw no shadow on its face. */
export function figure(body: THREE.Object3D) {
  body.traverse((o) => {
    const mesh = o as THREE.SkinnedMesh;
    if (!mesh.isMesh) return;
    // (a node of several materials is loaded as a group of meshes: the name is then the group's)
    const [, part] = `${mesh.name} ${mesh.parent?.name}`.match(/_(soft|lens)\d*(?: |$)/) ?? [];
    mesh.castShadow = !part;
    mesh.receiveShadow = true;
    mesh.userData.lens = part === 'lens';
    if (mesh.isSkinnedMesh) mesh.frustumCulled = false; // its bounds are the bind pose's
    const m = mesh.material as THREE.MeshStandardMaterial;
    if (m.map) m.userData.figure = true;
  });
}

/** Everything that stands still is drawn as one mesh per material: tens of draw calls instead of thousands. */
export async function batch(root: THREE.Group, moving: Set<THREE.Object3D>, apart?: Apart): Promise<THREE.Group> {
  root.updateMatrixWorld(true);
  const groups = new Map<string, { material: THREE.Material; parts: THREE.BufferGeometry[]; tag: string }>();
  const taken: THREE.Mesh[] = [];
  const moves = (o: THREE.Object3D) => {
    for (let p: THREE.Object3D | null = o; p; p = p.parent) if (moving.has(p)) return true;
    return false;
  };
  root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh && !Array.isArray(mesh.material) && !moves(mesh)) taken.push(mesh);
  });
  for (const mesh of taken) {
    if (spent()) await breathe();
    const material = mesh.material as THREE.MeshStandardMaterial;
    const keep = ['position', 'normal', ...(material.map ? ['uv'] : []), ...(material.vertexColors ? ['color'] : [])];
    const lean = new THREE.BufferGeometry();
    for (const name of keep) {
      const attribute = mesh.geometry.getAttribute(name);
      if (attribute) lean.setAttribute(name, attribute);
    }
    lean.setIndex(mesh.geometry.index);
    const flat = lean.index ? lean.toNonIndexed() : lean.clone();
    flat.applyMatrix4(mesh.matrixWorld);
    // where its piece stands, on every vertex, so a shader can move a whole piece at once (blockout.ts);
    // w is 0 for the ground, which is not a piece but the thing they stand on
    let piece: THREE.Object3D = mesh;
    while (piece.parent && piece.parent !== root) piece = piece.parent;
    const anchor = new Float32Array(flat.getAttribute('position').count * 4);
    for (let i = 0; i < anchor.length; i += 4) {
      anchor[i] = piece.position.x;
      anchor[i + 1] = piece.position.y;
      anchor[i + 2] = piece.position.z;
      anchor[i + 3] = piece.userData.slot === 'island' ? 0 : 1;
    }
    flat.setAttribute('anchor', new THREE.BufferAttribute(anchor, 4));
    // and what it is to the wind, the fire and the clouds (life.ts), so the shader can move it
    const vec = lifeOf(piece, mesh, flat);
    const life = new Float32Array(anchor.length);
    for (let i = 0; i < life.length; i += 4) life.set(vec, i);
    flat.setAttribute('life', new THREE.BufferAttribute(life, 4));
    bend(piece, mesh, flat); // the grass and the flowers are the meadow's (meadow.ts)
    if (piece.userData.tint) tinted(flat, piece.userData.tint);
    const shape = Object.entries(flat.attributes).map(([name, a]) => `${name}:${a.array.constructor.name}:${a.itemSize}`);
    // the low grass is a mesh of its own: it throws no shadow, or a lawn would lie in its own dark
    const tag = apart?.(piece, mesh) || (piece.userData.low ? 'low' : '');
    const key = `${material.uuid}|${shape.sort().join(',')}|${tag}`;
    if (!groups.has(key)) groups.set(key, { material, parts: [], tag });
    groups.get(key)!.parts.push(flat);
  }
  for (const mesh of taken) mesh.removeFromParent();
  const still = new THREE.Group();
  for (const { material, parts, tag } of groups.values()) {
    if (spent()) await breathe();
    const merged = new THREE.Mesh(mergeGeometries(parts), material);
    merged.castShadow = tag !== 'low';
    merged.receiveShadow = true;
    merged.userData.apart = tag;
    // cut plants go over all else that is solid: a soft edge drawn before the ground behind it would let the paper through
    if (material.alphaToCoverage) merged.renderOrder = 1;
    still.add(merged);
  }
  return still;
}

export async function readPlan(): Promise<Plan> {
  const [manifest, layout] = (await Promise.all([
    fetch(kept(`${KIT}manifest.json`)).then((r) => r.json()),
    fetch(kept(`${KIT}layout.json`)).then((r) => r.json()),
  ])) as [Manifest, Layout];
  layout.instances.push(...sown(layout.meadow).map(({ at, ...p }) => ({ ...p, pos: at })));
  return { manifest, layout };
}

export async function build(mixers: THREE.AnimationMixer[], plan?: Plan, apart?: Apart): Promise<Built> {
  const { manifest, layout } = plan ?? (await readPlan());
  const loader = new GLTFLoader();
  const files = new Map<string, Promise<GLTF>>();
  const file = (name: string) => {
    if (!files.has(name)) files.set(name, loader.loadAsync(KIT + name));
    return files.get(name)!;
  };
  const root = new THREE.Group(); // the island and everything standing on it
  const loose = new THREE.Group(); // what lies on the table beside it
  const moving = new Set<THREE.Object3D>();
  // every piece's cap of snow lies in the piece's own space: it is placed with it and merged with the other caps, all in one
  // material (`snow`), and shown by the weather (camp.ts)
  const caps = PROOF ? undefined : manifest.slots.snow_cap?.variants;
  let snow: THREE.Material | undefined;
  // what lies on the table beside the island is shown only by the match view (IslandProof.tsx, &proof=1): the
  // page does not fetch it
  const pieces = layout.instances.filter((inst) => manifest.slots[inst.slot] && (inst.slot !== 'd20' || PROOF));
  const variantOf = (inst: Instance) => manifest.slots[inst.slot].variants[inst.variant ?? manifest.slots[inst.slot].default];
  await Promise.all([file('goblin__lp.glb'), ...pieces.flatMap((inst) => [file(variantOf(inst).glb), caps?.[inst.slot] && file(caps[inst.slot].glb)])]);
  for (const inst of pieces) {
    if (spent()) await breathe();
    const variant = variantOf(inst);
    const gltf = await file(variant.glb);
    const node = variant.node ? plant(gltf.scene, variant.node, inst.tint ?? [1, 1, 1]) : clone(gltf.scene);
    if (caps?.[inst.slot]) {
      const cap = clone((await file(caps[inst.slot].glb)).scene);
      cap.name = 'cap';
      cap.traverse((o) => {
        const mesh = o as THREE.Mesh;
        if (!mesh.isMesh) return;
        (snow ??= mesh.material as THREE.Material).userData.snow = true;
        mesh.material = snow;
      });
      node.add(cap);
    }
    place(node, inst.pos, inst.yaw, inst.scale);
    node.userData.slot = inst.slot;
    if (inst.slot === 'island') painted(node);
    node.userData.bounds = variant.bounds;
    (inst.slot === 'd20' ? loose : root).add(node);
    if (inst.slot === 'sack') moving.add(node); // the Encounters chip drags it about (chips.ts)
    if (!PLAY) continue;
    const loops = new Set((variant.clips ?? []).filter((c) => c.loop).map((c) => c.name));
    const clips = gltf.animations.filter((a) => loops.has(a.name));
    if (!clips.length) continue;
    moving.add(node);
    const mixer = new THREE.AnimationMixer(node);
    for (const clip of clips) mixer.clipAction(clip).play();
    mixer.setTime(inst.pos[0] * 0.11); // a gust crosses the island, it does not hit everything at once
    mixers.push(mixer);
  }
  const rig = await file('goblin__lp.glb');
  const goblin = clone(rig.scene);
  place(goblin, [-0.9, 0, 0], 48);
  figure(goblin);
  goblin.userData.slot = 'goblin';
  const idle = rig.animations.find((a) => a.name === 'idle_alive');
  const mixer = new THREE.AnimationMixer(goblin);
  if (idle) {
    mixer.clipAction(idle).play();
    mixer.setTime(0); // the match view holds him on this frame
    if (PLAY || !PROOF) mixers.push(mixer);
  }
  root.add(goblin);
  moving.add(goblin); // he stays a rig of separate parts
  root.add(await batch(root, moving, apart));
  loose.add(await batch(loose, new Set()));
  return { root, loose, tableY: layout.stage.table_z, life: layout.life, goblin: { node: goblin, mixer, clips: rig.animations } };
}
