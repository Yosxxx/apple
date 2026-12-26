// The materials that every live product shares: metal, screens, lenses, and changing to another finish.
import {
  DoubleSide,
  Mesh,
  MeshBasicMaterial,
  MeshPhysicalMaterial,
  Vector2,
  Color,
  type MeshStandardMaterial,
  type Object3D,
  type Texture,
} from 'three';
import { live } from '../live';

export type Materials = Record<string, MeshStandardMaterial>;

/** collect the materials of a model by name. `improve` may give a better one than the file has.
    Each model gets its own copies, because another part of the page may show the same one in another colour */
export function collectMaterials(
  model: Object3D,
  improve: (material: MeshStandardMaterial) => MeshStandardMaterial | void,
) {
  const materials: Materials = {};
  model.traverse((part) => {
    // lenses already have their own picture
    if (!(part instanceof Mesh) || part.material instanceof MeshBasicMaterial) return;
    const { name } = part.material as MeshStandardMaterial;
    if (!materials[name]) {
      const own = part.material.clone();
      materials[name] = improve(own) ?? own;
      materials[name].name = name;
    }
    part.material = materials[name];
  });
  return materials;
}

/** anodised metal: its own colour, under a thin hard layer that also reflects white */
export function metal({ color, metalness, roughness }: MeshStandardMaterial, clearcoat = 1) {
  return new MeshPhysicalMaterial({ color, metalness, roughness, clearcoat, clearcoatRoughness: 0.35 });
}

/* ---- screens ---- */

/** a lit screen. It has two pictures, so a new one can fade in */
export interface Screen {
  material: MeshStandardMaterial;
  show(picture: Texture): void;
  next: { value: Texture };
  /** how much of the next picture you see, from 0 to 1 */
  mixed: { value: number };
}

export function lightScreen(material: MeshStandardMaterial, picture: Texture): Screen {
  const next = { value: picture };
  const mixed = { value: 0 };

  if (live.simple) {
    // only the picture, without reflections: screens are the biggest part of most products
    const flat = new MeshBasicMaterial({ map: picture });
    const show = (texture: Texture) => void (flat.map = texture);
    return { material: flat as unknown as MeshStandardMaterial, show, next, mixed };
  }

  material.emissiveMap = picture;
  material.emissive.set('#fff');
  material.roughness = 0.08;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.nextScreen = next;
    shader.uniforms.mixed = mixed;
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform sampler2D nextScreen;
        uniform float mixed;`,
      )
      .replace(
        '#include <emissivemap_fragment>',
        `vec4 shownNow = texture2D(emissiveMap, vEmissiveMapUv);
        vec4 shownNext = texture2D(nextScreen, vEmissiveMapUv);
        totalEmissiveRadiance *= mix(shownNow, shownNext, mixed).rgb;`,
      );
  };
  const show = (texture: Texture) => void (material.emissiveMap = texture);
  return { material, show, next, mixed };
}

/* ---- lenses ---- */

/** the picture of the lenses has four next to each other: three lenses and the flash */
const IN_PICTURE = 4;
const FLASH = 3;

/** light on the glass: where the lamp is, and how much the inside slides along when you look from the side */
export interface LensLight {
  lamp: { value: Vector2 };
  slide: { value: number };
}
export const lensLight = (): LensLight => ({ lamp: { value: new Vector2() }, slide: { value: 0.34 } });

interface LensShape {
  index: number;
  /** in the numbers of the shape itself */
  middle: [x: number, y: number];
  radius: number;
}

/** the glass inside a lens: its picture from the still, sliding a little as you look from the side */
export function lens(picture: Texture, { index, middle, radius }: LensShape, light = lensLight()) {
  const material = new MeshBasicMaterial({ map: picture, toneMapped: false, side: DoubleSide });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, {
      middle: { value: new Vector2(...middle) },
      radius: { value: radius },
      index: { value: index },
      count: { value: IN_PICTURE },
      ...light,
    });
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 lensAt;
        varying vec2 lensView;
        uniform vec2 middle;
        uniform float radius;`,
      )
      .replace(
        '#include <project_vertex>',
        `#include <project_vertex>
        lensAt = (position.xy - middle) / radius;
        vec3 eye = (inverse(modelViewMatrix) * vec4(0., 0., 0., 1.)).xyz;
        vec3 toEye = normalize(eye - position);
        lensView = toEye.xy / max(.35, toEye.z);`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec2 lensAt;
        varying vec2 lensView;
        uniform float index;
        uniform float count;
        uniform vec2 lamp;
        uniform float slide;`,
      )
      .replace(
        '#include <map_fragment>',
        `float inner = 1. - smoothstep(.55, .8, length(lensAt));
        vec2 q = clamp(lensAt - lensView * slide * inner, -.98, .98);
        diffuseColor *= texture2D(map, vec2((index + .5 + q.x * .5) / count, .5 - q.y * .5));

        // the reflection of a soft lamp, turned a little. Only there while the light moves
        vec2 away = lensAt - vec2(-.2, .34) - lamp * vec2(.5, .42);
        away = vec2(away.x * .8 + away.y * .6, away.y * .8 - away.x * .6);
        float inWidth = 1. - smoothstep(.05, .2, abs(away.x));
        float inHeight = 1. - smoothstep(.12, .34, abs(away.y));
        float onGlass = 1. - smoothstep(.6, .86, length(lensAt));
        float strength = min(1., length(lamp) * 1.4);
        diffuseColor.rgb += vec3(.42, .5, .62) * inWidth * inHeight * onGlass * strength;`,
      );
  };
  material.customProgramCacheKey = () => 'lens';
  return material;
}

/** give every lens of a phone its glass, and the flash its picture. The models have parts called lens_0_barrel, lens_0_glass and lens_0_core.
    Where a lens is, and how large, comes from its barrel */
export function fitLenses(phone: Object3D, picture: Texture, light?: LensLight) {
  const made: MeshBasicMaterial[] = [];
  const barrels = new Map<string, { x: number; y: number; radius: number }>();
  const lenses: [part: Mesh, index: string, kind: string][] = [];
  phone.traverse((part) => {
    const name = /^lens_(\d)_(barrel|glass|core)$/.exec(part.name);
    if (!name || !(part instanceof Mesh)) return;
    lenses.push([part, name[1], name[2]]);
    if (name[2] !== 'barrel') return;
    part.geometry.computeBoundingBox();
    const { min, max } = part.geometry.boundingBox!;
    barrels.set(name[1], {
      x: part.position.x + ((min.x + max.x) / 2) * part.scale.x,
      y: part.position.y + ((min.y + max.y) / 2) * part.scale.y,
      radius: ((max.x - min.x) / 2) * part.scale.x * 1.016,
    });
  });
  for (const [part, index, kind] of lenses) {
    if (kind === 'core') {
      part.visible = false; // it is in the picture
      continue;
    }
    const { x, y, radius } = barrels.get(index)!;
    // a shape in the file may have a place and a scale of its own
    const middle: [number, number] = [(x - part.position.x) / part.scale.x, (y - part.position.y) / part.scale.y];
    const glass = lens(picture, { index: Number(index), middle, radius: radius / part.scale.x }, light);
    part.material = glass;
    made.push(glass);
  }
  const flash = phone.getObjectByName('flash_lamp');
  if (flash instanceof Mesh) made.push(fitFlash(flash, picture));
  return made;
}

const glass = ({ color }: MeshStandardMaterial, roughness: number, clearcoat: number, clearcoatRoughness: number) =>
  new MeshPhysicalMaterial({ color, roughness, clearcoat, clearcoatRoughness });

/** a better material for a part of a phone than its file has. coat: how hard the layer on its metal reflects */
export function phoneMaterial(material: MeshStandardMaterial, coat = 1) {
  const { name, metalness, roughness } = material;
  if (live.simple) {
    // no graphics chip: plain materials, close enough
    if (metalness > 0.25) material.metalness *= 0.7;
    else if (roughness < 0.2 && name !== 'face') material.roughness = 0.35;
    return material;
  }
  const isBack = /^(back|bump|bump_glass|strip|panel)$/.test(name);
  const isLens = /camera(?!_button)|lens_glass/.test(name);
  if (isBack && metalness <= 0.5)
    return roughness > 0.2 ? glass(material, 0.42, 0.35, 0.28) : glass(material, 0.35, 0.3, 0.12);
  if (isBack || (metalness > 0.25 && !isLens)) return metal(material, coat);
  return material;
}

/** the flash: its picture from the still, on whatever shape the model has for it */
function fitFlash(part: Mesh, picture: Texture) {
  part.geometry.computeBoundingBox();
  const { min, max } = part.geometry.boundingBox!;
  const middle: [number, number] = [(min.x + max.x) / 2, (min.y + max.y) / 2];
  const material = lens(picture, { index: FLASH, middle, radius: ((max.x - min.x) / 2) * 1.14 });
  part.material = material;
  return material;
}

/* ---- another finish ---- */

interface Finishes {
  materials: Materials;
  coloursOf(finish: number): Record<string, Color>;
  screens: Screen[];
  /** the pictures of the screens in this finish, in the same order */
  picturesOf(finish: number): Promise<Texture[]>;
}

export const partColours = (parts: object): Record<string, Color> =>
  Object.fromEntries(Object.entries(parts).map(([name, colour]) => [name, new Color(colour)]));

export function paintFinish(materials: Materials, colours: Record<string, Color>) {
  for (const [name, colour] of Object.entries(colours)) materials[name]?.color.copy(colour);
}

/** returns how to change the finish: at once, without a fade (the owner's choice) */
export function finishChanger({ materials, coloursOf, screens, picturesOf }: Finishes) {
  let wanted = -1;

  return async (finish: number, draw: () => void) => {
    wanted = finish;
    const pictures = await picturesOf(finish);
    if (wanted !== finish) return; // another dot was clicked while this one was loading

    paintFinish(materials, coloursOf(finish));
    screens.forEach((screen, i) => screen.show(pictures[i]));
    draw();
  };
}
