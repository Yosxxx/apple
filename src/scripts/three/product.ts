// One MacBook, iPod, AirTag or pair of AirPods in the 3D history of a product. You turn it by hand, and it turns with the scroll.
import { Box3, DoubleSide, Vector3, type MeshStandardMaterial } from 'three';
import { turnFreely } from './hand';
import { collectMaterials, lightScreen, metal } from './materials';
import { loadPicture, sharedModel } from './models';
import { lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';
import models from '../../live/products/models.json';

const files = import.meta.glob<string>('../../live/products/*.{glb,webp}', {
  eager: true,
  query: '?url',
  import: 'default',
});
const fileOf = (name: string) => files[`../../live/products/${name}`];

interface About {
  file: string;
  /** the picture on each lit screen, by the name of its material */
  screens: Record<string, string>;
}
const MODELS = models as unknown as Record<string, About>;

/** how each kind stands: as in its picture. distance: of the camera, in metres. rim: the colour of the light from behind */
const KINDS = {
  macbook: { yaw: -0.42, pitch: 0.3, distance: 1.5, rim: [0.45, 0.62, 1] },
  airpods: { yaw: 0, pitch: 0.1, distance: 0.4, rim: [0.85, 0.88, 1] },
  max: { yaw: -0.5, pitch: 0.08, distance: 1, rim: [0.85, 0.88, 1] },
  airtag: { yaw: Math.PI - 0.35, pitch: 0.1, distance: 0.4, rim: [0.75, 0.92, 1] },
  ipod: { yaw: -0.42, pitch: 0.06, distance: 0.7, rim: [0.72, 0.6, 1] },
};
/** a little air around the product */
const AIR = 1.02;

export interface LiveProduct {
  /** turned by the scroll, in radians, on top of how it stands */
  spin(angle: number): void;
}

export async function startProduct(host: HTMLElement, id: string, family: string, name: string): Promise<LiveProduct> {
  const about = MODELS[id];
  const kind = KINDS[id.includes('max') ? 'max' : (family as keyof typeof KINDS)];
  const screenNames = Object.keys(about.screens);
  const [product, ...pictures] = await Promise.all([
    sharedModel(fileOf(about.file)),
    ...screenNames.map((screen) => loadPicture(fileOf(about.screens[screen]))),
  ]);

  const materials = collectMaterials(product, (material: MeshStandardMaterial) => {
    const screen = screenNames.indexOf(material.name);
    if (screen >= 0) return lightScreen(material, pictures[screen]).material;
    if (material.metalness > 0.5) return metal(material, 0.4);
    // the signs are flat, and some of them look the other way
    if (material.name.startsWith('ink')) material.side = DoubleSide;
  });

  const middle = new Box3().setFromObject(product).getCenter(new Vector3());
  const stand = new Stand(product, kind.distance, middle);
  let spun = 0;
  const pose = () => stand.pose(kind.yaw - spun, kind.pitch);
  pose();
  const still = host.querySelector('img')!;
  const design = stand.fit(Number(still.getAttribute('width')), Number(still.getAttribute('height')));
  design.half *= AIR;
  stand.loosen([product]);

  const shown = show({
    host,
    stand,
    name: `product ${id} ${host.closest('[data-year]')!.id}`,
    role: 'application',
    label: `${name}, 3D model. The arrow keys turn it any way, Home turns it back`,
    room: { x: spaceBeside(host, 120), y: 40 },
    materials,
    reflections: { display: 0.1 },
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

  return {
    spin(angle) {
      if (Math.abs(angle - spun) < 0.0005) return;
      spun = angle;
      shown.draw();
    },
  };
}
