import * as THREE from 'three';
import { breathe, frame, spent } from '../stage/slices';

// NOTHING IS DRAWN BEFORE IT IS READY. A frame that draws with a new shader program waits for the browser to finish building
// it, and one that draws a mesh or a picture for the first time sends it to the card first. So whatever comes onto the page
// is got ready here before it is shown: its programs are asked for as the frame will ask for them (the lights that will be
// on, the haze, the shadows, where it is drawn to), the browser builds them beside the page, and once every one is done
// each thing is drawn once, a few at a time, into a picture nobody sees.
//
// A program is told apart by how many lamps there are, by the haze, and by whether it draws to the window or into a
// picture: `lit` must hold every light that will be on, and `into` be what it will be drawn to.

/** What is drawn (`of`) and how: `lit` are the scenes and groups whose lights are on; `into` a picture, or null for the window;
 *  `as` says what stands in for a mesh's own material, and null that the mesh is not drawn */
export interface Shown {
  of: THREE.Object3D; cam: THREE.Camera; lit: THREE.Object3D[]; fog?: THREE.Scene['fog'];
  into?: THREE.WebGLRenderTarget | null; as?: (mesh: THREE.Mesh) => THREE.Material | THREE.Material[] | null;
}

// a pixel to draw into, for what the window will show (three writes the window's own colours to it) and for what a picture will
const pixel = (window: boolean) => {
  const target = new THREE.WebGLRenderTarget(1, 1);
  if (window) Object.assign(target, { isXRRenderTarget: true }).texture.colorSpace = THREE.SRGBColorSpace;
  return target;
};
const PIXEL = { window: pixel(true), picture: pixel(false) };

// what three draws a mesh's shadow with if it brings nothing of its own: the same programs, asked for ahead
const shadowSide = { [THREE.FrontSide]: THREE.BackSide, [THREE.BackSide]: THREE.FrontSide, [THREE.DoubleSide]: THREE.DoubleSide };
const plainShadow = new THREE.MeshDepthMaterial();
function shadowOf(mesh: THREE.Mesh, m: THREE.Material) {
  const { alphaMap = null, map = null } = m as THREE.MeshStandardMaterial;
  return Object.assign(mesh.customDepthMaterial ?? plainShadow, {
    side: m.shadowSide ?? shadowSide[m.side], alphaMap, map, alphaTest: m.alphaToCoverage ? 0.5 : m.alphaTest,
  });
}

const listOf = (m: THREE.Material | THREE.Material[] | null | undefined) => (Array.isArray(m) ? m : m ? [m] : []);
const drawable = (o: THREE.Object3D) => (o as THREE.Mesh).isMesh || (o as THREE.Points).isPoints || (o as THREE.Line).isLine;

/** Its pictures go to the card, one a frame. */
const sent = new WeakSet<THREE.Texture>();
export async function upload(gl: THREE.WebGLRenderer, o: THREE.Object3D) {
  const pictures = new Set<THREE.Texture>();
  o.traverse((c) => {
    for (const m of listOf((c as THREE.Mesh).material))
      for (const x of Object.values(m)) if ((x as THREE.Texture | null)?.isTexture && !(x as THREE.Texture).isRenderTargetTexture) pictures.add(x as THREE.Texture);
  });
  for (const x of pictures) {
    if (sent.has(x)) continue;
    sent.add(x);
    await frame();
    gl.initTexture(x);
  }
}

type Program = THREE.WebGLProgram & { isReady(): boolean };

/** Its programs only: for what is drawn already, or must be drawn soon. */
export async function programs(gl: THREE.WebGLRenderer, shown: Shown[]): Promise<void> {
  const mine = new Set<Program>();
  // ---- asked for one by one. (Each is asked for with the lights of `lit` round it and nothing else of the page: a
  // mesh that carries a lamp would have it counted twice)
  for (const { of, cam, lit, fog = null, into = null, as } of shown) {
    const traverseVisible = (see: (o: THREE.Object3D) => void) => lit.forEach((o) => o.traverseVisible(see));
    const [place, dark] = [fog, null].map((haze) => ({ traverseVisible, isScene: true, fog: haze, environment: null }) as unknown as THREE.Scene);
    const ask = (mesh: THREE.Object3D, material: THREE.Material, where: THREE.Scene, to: THREE.WebGLRenderTarget | null) => {
      const one = Object.create(mesh, { material: { value: material } }) as THREE.Object3D;
      const was = gl.getRenderTarget();
      gl.setRenderTarget(to);
      gl.compile({ traverse: (see: (o: THREE.Object3D) => void) => see(one), traverseVisible: () => {} } as unknown as THREE.Object3D, cam, where);
      gl.setRenderTarget(was);
      for (const p of (gl.properties.get(material) as { programs: Map<string, Program> }).programs.values()) mine.add(p);
    };
    const meshes: THREE.Mesh[] = [];
    of.traverse((o) => drawable(o) && meshes.push(o as THREE.Mesh));
    const asked = new Set<string>(); // (what is drawn alike is asked for once: the drawing is hundreds of meshes of two materials)
    for (const mesh of meshes)
      for (const m of listOf(as ? as(mesh) : mesh.material)) {
        const { attributes, morphAttributes } = mesh.geometry, { isSkinnedMesh, isInstancedMesh, instanceColor } = mesh as Partial<THREE.SkinnedMesh & THREE.InstancedMesh>;
        const kind = [m.uuid, mesh.castShadow, mesh.receiveShadow, isSkinnedMesh, isInstancedMesh, !!instanceColor, mesh.customDepthMaterial?.uuid, Object.keys(attributes), Object.values(morphAttributes).map((a) => a?.length)].join();
        if (asked.has(kind)) continue;
        asked.add(kind);
        if (spent()) await breathe();
        ask(mesh, m, place, into);
        if (mesh.castShadow && !as) ask(mesh, shadowOf(mesh, m), dark, PIXEL.picture);
      }
  }

  // ---- the browser builds them; then what each one takes is read, a few at a time
  while (![...mine].every((p) => p.isReady())) await new Promise((go) => setTimeout(go, 8));
  for (const p of mine) {
    if (spent()) await breathe();
    if (gl.info.programs!.includes(p)) p.getUniforms();
  }
}

/** And drawn once. */
export async function ready(gl: THREE.WebGLRenderer, shown: Shown[]): Promise<void> {
  await programs(gl, shown);
  for (const s of shown) await draw(gl, s);
}

/** The lights of `scene` are counted now (with `lit`, if it is given, for all of them): three draws the shadows with the count of the
 *  frame before, and with another count they are other programs. */
export function relight(gl: THREE.WebGLRenderer, scene: THREE.Scene, cam: THREE.Camera, lit?: THREE.Object3D[]) {
  const was = scene.children;
  if (lit) scene.children = lit;
  gl.compile(new THREE.Object3D(), cam, scene);
  scene.children = was;
}

async function draw(gl: THREE.WebGLRenderer, { of, cam, lit, fog = null, into = null, as }: Shown) {
  const meshes: THREE.Mesh[] = [];
  of.traverse((o) => drawable(o) && meshes.push(o as THREE.Mesh));
  const bench = new THREE.Scene();
  bench.matrixWorldAutoUpdate = false;
  relight(gl, bench, cam, lit);
  for (const mesh of meshes) {
    if (spent()) await breathe();
    const material = as ? as(mesh) : mesh.material;
    if (!material) continue;
    const lights: THREE.Object3D[] = [];
    for (const o of lit) o.traverseVisible((l) => (l as THREE.Light).isLight && lights.push(l));
    const was = { target: gl.getRenderTarget(), children: bench.children, visible: mesh.visible, culled: mesh.frustumCulled, material: mesh.material };
    bench.fog = fog;
    bench.children = [...lights, mesh];
    Object.assign(mesh, { visible: true, frustumCulled: false, material });
    gl.setRenderTarget(into ? PIXEL.picture : PIXEL.window);
    gl.render(bench, cam);
    gl.setRenderTarget(was.target);
    bench.children = was.children;
    Object.assign(mesh, { visible: was.visible, frustumCulled: was.culled, material: was.material });
  }
}
