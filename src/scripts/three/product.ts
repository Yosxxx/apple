// One product on an overview or details page, or in the 3D history of a product. You turn it by hand, and it turns with the scroll.
import { Box3, DoubleSide, Vector3, type MeshStandardMaterial } from 'three';
import lensFile from '../../assets/shared/lenses.webp?url';
import { paintBuds, turnBuds } from './airpods';
import { aboutModel, modelFile, screenFile } from './files';
import { turnFreely } from './hand';
import { collectMaterials, fitLenses, lightScreen, metal, phoneMaterial, type Screen } from './materials';
import { loadPicture, sharedModel, sharedPicture } from './models';
import { lookInside, show, spaceBeside } from './show';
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

export async function startProduct(host: HTMLElement, id: string, family: string, name: string, { space = 1, back = false } = {}): Promise<LiveProduct> {
  const about = aboutModel(id);
  const isPhone = family === 'iphone';
  const kind = KINDS[id.startsWith('airpods-max') ? 'max' : (family as keyof typeof KINDS)];
  const screenNames = Object.keys(about.screens);
  const [product, lensPicture, ...pictures] = await Promise.all([
    sharedModel(modelFile(id)),
    isPhone ? sharedPicture(lensFile) : null,
    ...screenNames.map((screen) => loadPicture(screenFile(about.screens[screen]))),
  ]);

  if (lensPicture) fitLenses(product, lensPicture);
  // the round edge of its hinge only shows when it is shut, and here it is open
  const spine = product.getObjectByName('spine');
  if (spine) spine.visible = false;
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
  let spun = 0;
  const yaw = back ? kind.yaw - Math.PI : kind.yaw;
  const pose = () => stand.pose(yaw - spun, kind.pitch);
  pose();
  const still = host.querySelector('img')!;
  const design = stand.fit(Number(still.getAttribute('width')), Number(still.getAttribute('height')));
  // space: how much empty space its picture has around it, so model and picture are equally large
  design.half *= AIR * space;
  stand.loosen([product]);

  const shown = show({
    host,
    stand,
    name: `product ${id} ${host.closest('[data-year]')?.id ?? name}${back ? ' back' : ''}`,
    role: 'application',
    label: `${name}${back ? ', back' : ''}, 3D model. The arrow keys turn it any way, Home turns it back`,
    room: { x: spaceBeside(host, 120), y: 40 },
    materials,
    reflections: { display: 0.1, sensor: 0.4 },
    rim: kind.rim,
    // the picture comes from another program, so it only stands in until the model is there
    isAsInPicture: () => false,
    pose(place, _, roomX, roomY) {
      pose();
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
