// One product on an overview or details page, or in the 3D history of a product. You turn it by hand, and it turns with the scroll.
import { Box3, DoubleSide, Mesh, Vector3, type MeshStandardMaterial } from 'three';
import lensFile from '../../assets/shared/lenses.webp?url';
import { paintBuds, turnBuds } from './airpods';
import { engine } from './engine';
import { aboutModel, modelFile, screenFile } from './files';
import { turnFreely } from './hand';
import { collectMaterials, fitLenses, lightScreen, metal, phoneMaterial, type Screen } from './materials';
import { loadModel, loadPicture, sharedModel, sharedPicture } from './models';
import { lightProduct, lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';

/** how each kind stands: as in its picture. distance: of the camera, in metres. rim: the colour of the light from behind */
const KINDS = {
  macbook: { yaw: -0.42, pitch: 0.3, distance: 1.5, rim: [0.45, 0.62, 1] },
  airpods: { yaw: 0, pitch: 0.1, distance: 0.4, rim: [0.85, 0.88, 1] },
  max: { yaw: -0.5, pitch: 0.08, distance: 1, rim: [0.85, 0.88, 1] },
  airtag: { yaw: Math.PI - 0.35, pitch: 0.1, distance: 0.4, rim: [0.75, 0.92, 1] },
  iphone: { yaw: Math.PI + 0.3, pitch: 0, distance: 0.9, rim: [0.72, 0.72, 0.9] },
  ipod: { yaw: -0.42, pitch: 0.06, distance: 0.7, rim: [0.72, 0.6, 1] },
};
/** a little air around the product */
const AIR = 1.02;

export interface LiveProduct {
  /** turned by the scroll, in radians, on top of how it stands */
  spin(angle: number): void;
  /** other colours for its parts and another picture on its screens, or its own again */
  paint(finish: Finish): Promise<void>;
}
export interface Finish {
  /** the name of a part of the model, and its colour. null: as the model is already */
  parts: Record<string, string> | null;
  /** the name of a screen, and its picture in assets/screens */
  screens?: Record<string, string>;
}

interface Look {
  /** how much empty space there is around it in its place (data/frames.json) */
  space?: number;
  back?: boolean;
  /** seen from straight ahead, as on the main page */
  front?: boolean;
  /** on the bottom of its place, instead of in the middle */
  stands?: boolean;
  /** another picture on its first screen */
  screen?: string;
}

/** the product with its materials, in front of its camera. kept: the model stays in memory, for the next one that needs it */
async function build(id: string, family: string, place: HTMLImageElement, { space = 1, back = false, front = false, stands = false, screen }: Look, kept: boolean) {
  const about = aboutModel(id);
  const isPhone = family === 'iphone';
  const kind = KINDS[id.startsWith('airpods-max') ? 'max' : (family as keyof typeof KINDS)];
  const screenNames = Object.keys(about.screens);
  const [product, lensPicture, ...pictures] = await Promise.all([
    (kept ? sharedModel : loadModel)(modelFile(id)),
    isPhone ? sharedPicture(lensFile) : null,
    ...screenNames.map((name, i) => loadPicture(screenFile((!i && screen) || about.screens[name]))),
  ]);

  const lenses = lensPicture ? fitLenses(product, lensPicture) : [];
  // the Duo stands there closed. Where you can fold it, it comes from duo.ts
  const cover = product.getObjectByName('cover');
  if (cover) cover.rotation.y = Math.PI;
  const isPro3 = id === 'airpods-pro-3';
  if (isPro3) turnBuds(product);

  const lit: Screen[] = [];
  const materials = isPro3 ? paintBuds(product) : collectMaterials(product, (material: MeshStandardMaterial) => {
    const screen = screenNames.indexOf(material.name);
    if (screen >= 0) return (lit[screen] = lightScreen(material, pictures[screen])).material;
    if (isPhone) return phoneMaterial(material);
    // blasted aluminium, as on the main page
    if (/^(base_shell|lid_shell|trackpad)$/.test(material.name))
      return Object.assign(metal(material, 0.4), { metalness: 0.5, roughness: 0.4 });
    if (material.metalness > 0.5) return metal(material, 0.4);
    // the signs are flat, and some of them look the other way
    if (material.name.startsWith('ink')) material.side = DoubleSide;
  });

  const middle = new Box3().setFromObject(product).getCenter(new Vector3());
  const stand = new Stand(product, kind.distance, middle);
  let yaw = back ? kind.yaw - Math.PI : kind.yaw;
  let { pitch } = kind;
  if (front) [yaw, pitch] = isPhone ? [Math.PI, 0] : [0, 0.1];
  /** spun: turned further than it stands */
  const pose = (spun = 0) => stand.pose(yaw - spun, pitch);
  pose();
  const [width, height] = ['width', 'height'].map((side) => Number(place.getAttribute(side)));
  const design = stand.fit(width, height, stands ? 'bottom' : 'middle');
  const feet = design.middleY - (design.half * height) / width;
  design.half *= AIR * space;
  if (stands) design.middleY = feet + (design.half * height * 0.97) / width;
  return { product, materials, lit, lenses, pictures, screenNames, stand, pose, design, rim: front ? undefined : kind.rim };
}

/** a product that you turn by hand */
export async function startProduct(host: HTMLElement, id: string, family: string, name: string, look: Look = {}): Promise<LiveProduct> {
  const { back } = look;
  const { product, materials, lit, pictures, screenNames, stand, pose, design, rim } = await build(id, family, host.querySelector('img')!, look, true);
  stand.loosen([product]);
  let spun = 0;

  const shown = show({
    host,
    stand,
    name: `product ${id} ${host.closest('[data-year]')?.id ?? name}${back ? ' back' : ''}`,
    role: 'application',
    label: `${name}${back ? ', back' : ''}, 3D model. The arrow keys turn it any way, Home turns it back`,
    room: { x: spaceBeside(host, 120), y: 40 },
    materials,
    reflections: { display: 0.1, sensor: 0.4 },
    rim,
    isAsInPicture: () => false,
    pose(place, _, roomX, roomY) {
      pose(spun);
      stand.aim(design, place.w, place.h, roomX, roomY);
    },
  });
  const hand = turnFreely(host, { stand, changed: shown.draw });
  lookInside(id, { stand, materials, shown, hand });
  await shown.start();

  let painted = 0;
  const own = new Map(Object.entries(materials).map(([part, material]) => [part, (material as MeshStandardMaterial).color?.clone()]));

  return {
    spin(angle) {
      if (Math.abs(angle - spun) < 0.0005) return;
      spun = angle;
      shown.draw();
    },
    async paint({ parts, screens }) {
      const mine = ++painted;
      const next = await Promise.all(
        screenNames.map((screen, i) => (screens?.[screen] ? sharedPicture(screenFile(screens[screen])) : pictures[i])),
      );
      if (mine !== painted) return; // another colour was chosen while this one was loading
      next.forEach((picture, i) => lit[i].show(picture));
      for (const [part, colour] of own) {
        if (!colour) continue;
        const { color } = materials[part] as MeshStandardMaterial;
        if (parts?.[part]) color.set(parts[part]);
        else color.copy(colour);
      }
      shown.draw();
    },
  };
}

/* ---- products that only stand there: drawn once, and then forgotten again ---- */

/** the last few stay a moment longer, because the next product uses the same shaders */
const lately: (() => void)[] = [];

export async function drawProduct(canvas: HTMLCanvasElement, place: HTMLImageElement, id: string, family: string, look: Look) {
  const { product, materials, lenses, pictures, stand, design, rim } = await build(id, family, place, look, false);
  const { offsetLeft: x, offsetTop: y, offsetWidth: w, offsetHeight: h } = place;
  // a product may be a little wider than its place
  const room = Math.max(0, x);
  lightProduct({ stand, materials, rim, reflections: { display: 0.1, sensor: 0.4 } })();
  await engine().renderer.compileAsync(stand.scene, stand.camera);
  const view = { scene: stand.scene, camera: stand.camera, x: x - room, y, w: w + 2 * room, h, before: () => stand.aim(design, w, h, room) };
  engine().paint({ canvas, layers: () => [{ opacity: 1, views: [view] }] });

  lately.push(() => {
    product.traverse((part) => {
      if (part instanceof Mesh) part.geometry.dispose();
    });
    for (const material of [...Object.values(materials), ...lenses]) material.dispose();
    for (const picture of pictures) picture.dispose();
  });
  if (lately.length > 6) lately.shift()!();
}
