// One live phone of the history. It can stretch to the size of another phone, for the change from one year to the next.
import {
  Box3,
  Mesh,
  MeshPhysicalMaterial,
  Vector3,
  Vector4,
  type Material,
  type MeshStandardMaterial,
  type Object3D,
  type Texture,
} from 'three';
import data from '../../live/history/phones.json';
import lensFile from '../../live/iphone-lenses.webp?url';
import { live } from '../live';
import { engine } from './engine';
import { collectMaterials, fitFlash, lens, lightScreen, metal, type Materials } from './materials';
import { loadModel, loadPicture, sharedPicture } from './models';
import { reflect } from './show';
import { readPose } from './stage';
import { Stand } from './stand';

const files = import.meta.glob<string>('../../live/history/*.{glb,webp}', {
  eager: true,
  query: '?url',
  import: 'default',
});
const fileOf = (name: string) => files[`../../live/history/${name}`];

/** what is on the screen. 2023 has a picture of its own on the owner's computer, never in a build (astro.config.mjs) */
async function loadScreen(year: string) {
  if (import.meta.env.DEV && year === '2023') {
    try {
      return await loadPicture('/private/2023-screen.webp');
    } catch {
      // not the owner's computer
    }
  }
  return loadPicture(fileOf(`${year}.webp`));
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
  /** the middle of the model and its scale, to get back to metres */
  box: { value: Vector4 };
  from: { value: Vector4 };
  to: { value: Vector4 };
}

const STRETCH_SIDE = `
  uniform vec4 box, from, to;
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
  vec3 was = position * box.w + box.xyz;
  vec3 now = vec3(
    stretchSide(was.x, from.x, from.z, to.x, to.z),
    stretchSide(was.y, from.y, from.z, to.y, to.z),
    stretchDepth(was.z, from.w, to.w)
  );
  transformed = (now - box.xyz) / box.w;`;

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

/* ---- materials ---- */
const glass = (
  color: MeshStandardMaterial['color'],
  roughness: number,
  clearcoat: number,
  clearcoatRoughness: number,
) => new MeshPhysicalMaterial({ color, roughness, clearcoat, clearcoatRoughness });

function improve(material: MeshStandardMaterial, screenPicture: Texture) {
  const { name, color, metalness, roughness } = material;
  if (name === 'display') return lightScreen(material, screenPicture).material;

  if (live.simple) {
    // no graphics chip: plain materials, close enough
    if (metalness > 0.25) material.metalness *= 0.7;
    else if (roughness < 0.2 && name !== 'face') material.roughness = 0.35;
    return material;
  }

  const isBack = /^(back|bump|bump_glass|strip|panel)$/.test(name);
  const isLens = /camera|lens_glass/.test(name);
  if (isBack && metalness <= 0.5)
    return roughness > 0.2 ? glass(color, 0.42, 0.35, 0.28) : glass(color, 0.35, 0.3, 0.12);
  if (isBack || (metalness > 0.25 && !isLens)) return metal(material, 0.6);
  return material;
}

/** how much each front material mirrors the lamps, as in the pictures */
function setReflections(materials: Materials, room: Texture) {
  // black glass hardly mirrors them; a white front is lit like everything else
  const isWhite = materials.face?.color.g > 0.2;
  reflect(materials.display, room, 0.2);
  reflect(materials.face, room, isWhite ? 1 : 0.28);
  reflect(materials.pit, room, 0.3);
}

function fitHistoryLenses(phone: Object3D, about: PhoneData, picture: Texture) {
  const [middleX, middleY] = about.mid;
  const made: Material[] = [];
  phone.traverse((part) => {
    const name = /^lens_(\d)$/.exec(part.name);
    if (!name || !(part instanceof Mesh)) return;
    const index = Number(name[1]);
    const [x, y, radius] = about.lenses[index];
    const middle: [number, number] = [(x - middleX) / about.size, (y - middleY) / about.size];
    part.material = lens(picture, { index, middle, radius: radius / about.size });
    made.push(part.material);
  });
  const flash = phone.getObjectByName('flash');
  if (flash instanceof Mesh) made.push(fitFlash(flash, picture));
  return made;
}

export async function loadHistoryPhone(about: PhoneData): Promise<HistoryPhone> {
  const [phone, lensPicture, screenPicture] = await Promise.all([
    loadModel(fileOf(`${about.year}.glb`)),
    sharedPicture(lensFile),
    loadScreen(about.year),
  ]);

  const lensMaterials = fitHistoryLenses(phone, about, lensPicture);
  const materials = collectMaterials(phone, (material) => improve(material, screenPicture));

  const vector = (shape: Shape) => ({ value: new Vector4(...shape) });
  const box = vector([...about.mid, about.size]);
  const body: Stretch = { box, from: vector(about.body), to: vector(about.body) };
  const screen: Stretch = { box, from: vector(about.screen), to: vector(about.screen) };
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
