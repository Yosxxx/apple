// One live phone of the history. It can stretch to the size of another phone, for the change from one year to the next.
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  Group,
  Mesh,
  MeshPhysicalMaterial,
  Vector3,
  Vector4,
  type Material,
  type Object3D,
  type Texture,
} from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import data from '../../assets/history.json';
import lensFile from '../../assets/shared/lenses.webp?url';
import { engine } from './engine';
import { aboutModel, modelFile, screenFile } from './files';
import { collectMaterials, fitLenses, lightScreen, phoneMaterial, type Materials } from './materials';
import { loadModel, loadPicture, sharedPicture } from './models';
import { reflect } from './show';
import { readPose } from './stage';
import { Stand } from './stand';

/** what is on the screen. 2023 has a picture of its own on the owner's computer, never in a build (astro.config.mjs) */
async function loadScreen(year: string) {
  if (import.meta.env.DEV && year === '2023') {
    try {
      return await loadPicture('/private/2023-screen.webp');
    } catch {
      // not the owner's computer
    }
  }
  return loadPicture(screenFile(aboutModel(year).screens.display));
}

export const PHONES = data.phones.map((phone) => ({ ...phone, poses: phone.poses.map(readPose) }));
type PhoneData = (typeof PHONES)[number];

/** the size of a phone, or of its screen: half the width, half the height, the radius of the corners and half the depth */
export type Shape = number[];

export interface HistoryPhone {
  stand: Stand;
  stretchTo(body: Shape, screen: Shape): void;
  dispose(): void;
}

/* ---- stretching: every corner stays round while the phone changes size ---- */
interface Stretch {
  from: { value: Vector4 };
  to: { value: Vector4 };
}

const STRETCH_SIDE = `
  uniform vec4 from, to;
  // one side of the phone: the straight part gets longer, the round corner grows with its radius
  float stretchSide(float v, float oldHalf, float oldRadius, float newHalf, float newRadius) {
    float distance = abs(v);
    float straight = oldHalf - oldRadius;
    float moved = newHalf + distance - oldHalf;
    if (distance <= straight) moved = distance * (newHalf - newRadius) / straight;
    else if (distance <= oldHalf) moved = newHalf - newRadius + (distance - straight) * newRadius / oldRadius;
    return sign(v) * moved;
  }
  float stretchDepth(float v, float oldHalf, float newHalf) {
    float distance = abs(v);
    return sign(v) * (distance <= oldHalf ? distance * newHalf / oldHalf : newHalf + distance - oldHalf);
  }`;
const STRETCH_POSITION = `
  transformed = vec3(
    stretchSide(position.x, from.x, from.z, to.x, to.z),
    stretchSide(position.y, from.y, from.z, to.y, to.z),
    stretchDepth(position.z, from.w, to.w)
  );`;

function makeStretchy(material: Material, kind: string, stretch: Stretch) {
  const before = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    Object.assign(shader.uniforms, stretch);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${STRETCH_SIDE}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${STRETCH_POSITION}`);
  };
  material.customProgramCacheKey = () => `history ${kind}`;
}

/* ---- the parts of a phone ---- */

/** the shape of a part in metres, where it is on the phone. A file has whole numbers, with a place and a scale for every part */
function inMetres(part: Mesh) {
  const shape = new BufferGeometry();
  for (const name of ['position', 'normal', 'uv']) {
    const from = part.geometry.getAttribute(name);
    if (!from) continue;
    const numbers = new Float32Array(from.count * from.itemSize);
    for (let i = 0; i < from.count; i++)
      for (let k = 0; k < from.itemSize; k++) numbers[i * from.itemSize + k] = from.getComponent(i, k);
    shape.setAttribute(name, new BufferAttribute(numbers, from.itemSize));
  }
  shape.setIndex(part.geometry.index);
  return shape.applyMatrix4(part.matrixWorld);
}

/** the same phone with one shape for each material, so a single rule can stretch it, and it is quick to draw */
function prepare(model: Object3D, lensPicture: Texture) {
  model.updateMatrixWorld(true);
  const parts = new Group();
  model.traverse((part) => {
    if (!(part instanceof Mesh)) return;
    const own = new Mesh(inMetres(part), part.material);
    own.name = part.name;
    parts.add(own);
    part.geometry.dispose();
  });
  const lensMaterials = fitLenses(parts, lensPicture);

  const groups = new Map<Material, BufferGeometry[]>();
  for (const part of parts.children as Mesh<BufferGeometry, Material>[]) {
    if (!part.visible) continue;
    if (!groups.has(part.material)) groups.set(part.material, []);
    groups.get(part.material)!.push(part.geometry);
  }
  const phone = new Group();
  for (const [material, shapes] of groups) {
    // shapes only fit together when all of them have the same numbers
    if (!shapes.every((shape) => shape.hasAttribute('uv'))) for (const shape of shapes) shape.deleteAttribute('uv');
    const mesh = new Mesh(mergeGeometries(shapes), material);
    mesh.name = material.name;
    phone.add(mesh);
  }
  return { phone, lensMaterials };
}

/** how much each front material mirrors the lamps, as in the pictures */
function setReflections(materials: Materials, room: Texture) {
  // black glass hardly mirrors them; a white front is lit like everything else
  const isWhite = materials.face?.color.g > 0.2;
  reflect(materials.display, room, 0.2);
  reflect(materials.face, room, isWhite ? 1 : 0.1);
  reflect(materials.pit, room, 0.3);
}

export async function loadHistoryPhone(about: PhoneData): Promise<HistoryPhone> {
  const [model, lensPicture, screenPicture] = await Promise.all([
    loadModel(modelFile(about.year)),
    sharedPicture(lensFile),
    loadScreen(about.year),
  ]);

  const { phone, lensMaterials } = prepare(model, lensPicture);
  const materials = collectMaterials(phone, (material) =>
    material.name === 'display' ? lightScreen(material, screenPicture).material : phoneMaterial(material, 0.6),
  );

  const vector = (shape: Shape) => ({ value: new Vector4(...shape) });
  const body: Stretch = { from: vector(about.body), to: vector(about.body) };
  const screen: Stretch = { from: vector(about.screen), to: vector(about.screen) };
  for (const material of lensMaterials) makeStretchy(material, 'lens', body);
  for (const [name, material] of Object.entries(materials)) {
    if (name === 'display') makeStretchy(material, 'screen', screen);
    else makeStretchy(material, material instanceof MeshPhysicalMaterial ? 'coated' : 'plain', body);
  }

  const middle = new Box3().setFromObject(phone).getCenter(new Vector3());
  const stand = new Stand(phone, 0.62, middle);
  stand.pivot.rotation.order = 'ZXY';

  const room = engine().stage(about.rim);
  stand.scene.environment = room.texture;
  setReflections(materials, room.texture);
  await engine().renderer.compileAsync(stand.scene, stand.camera);

  return {
    stand,
    stretchTo(bodyShape, screenShape) {
      body.to.value.fromArray(bodyShape);
      screen.to.value.fromArray(screenShape);
    },
    dispose() {
      phone.traverse((part) => {
        if (part instanceof Mesh) part.geometry.dispose();
      });
      for (const material of [...lensMaterials, ...Object.values(materials)]) material.dispose();
      screenPicture.dispose();
      room.dispose();
    },
  };
}
