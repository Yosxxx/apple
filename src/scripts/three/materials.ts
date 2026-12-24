// The materials that every live product shares: metal, screens, lenses, and changing to another finish.
import {
  DoubleSide,
  Mesh,
  MeshBasicMaterial,
  MeshPhysicalMaterial,
  Vector2,
  type Color,
  type MeshStandardMaterial,
  type Object3D,
  type Texture,
} from 'three';
import gsap from 'gsap';
import { live } from '../live';
import { motionIsOn } from '../page';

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

/** give every lens of a phone its glass. The models have parts called lens_0_barrel, lens_0_glass and lens_0_core */
export function fitLenses(
  phone: Object3D,
  picture: Texture,
  shapeOf: (index: number, part: Mesh) => Omit<LensShape, 'index'>,
  light?: LensLight,
) {
  phone.traverse((part) => {
    const name = /^lens_(\d)_(barrel|glass|core)$/.exec(part.name);
    if (!name || !(part instanceof Mesh)) return;
    const index = Number(name[1]);
    if (name[2] === 'core') part.visible = false;
    else part.material = lens(picture, { index, ...shapeOf(index, part) }, light);
  });
}

/** the flash: its picture from the still, on whatever shape the model has for it */
export function fitFlash(part: Mesh, picture: Texture) {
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
  /** the pictures that are on the screens now */
  shown: Texture[];
}

export function paintFinish(materials: Materials, colours: Record<string, Color>) {
  for (const [name, colour] of Object.entries(colours)) materials[name]?.color.copy(colour);
}

/** returns how to change the finish: the metal and the screens fade over to it together */
export function finishChanger({ materials, coloursOf, screens, picturesOf, shown }: Finishes) {
  let wanted = -1;
  let fade: gsap.core.Tween | undefined;

  return async (finish: number, draw: () => void) => {
    wanted = finish;
    const pictures = await picturesOf(finish);
    if (wanted !== finish) return; // another dot was clicked while this one was loading

    fade?.kill();
    screens.forEach((screen, i) => {
      screen.show(shown[i]);
      screen.next.value = pictures[i];
      screen.mixed.value = 0;
    });
    shown = pictures;

    const changes = Object.entries(coloursOf(finish))
      .filter(([name]) => materials[name])
      .map(([name, to]) => ({ color: materials[name].color, from: materials[name].color.clone(), to }));
    const progress = { value: 0 };
    fade = gsap.to(progress, {
      value: 1,
      duration: motionIsOn() ? 0.25 : 0,
      ease: 'none',
      onUpdate() {
        for (const { color, from, to } of changes) color.lerpColors(from, to, progress.value);
        for (const screen of screens) screen.mixed.value = progress.value;
        draw();
      },
      onComplete() {
        for (const { color, to } of changes) color.copy(to);
        screens.forEach((screen, i) => {
          screen.show(pictures[i]);
          screen.mixed.value = 0;
        });
        draw();
      },
    });
  };
}
