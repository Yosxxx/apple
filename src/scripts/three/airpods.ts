// The AirPods Pro 3: while they come in they float apart, turn once around and settle into the picture. Drag to turn them any way.
import { MeshPhysicalMaterial, Vector3, type Object3D } from 'three';
import { modelFile } from './files';
import { turnFreely } from './hand';
import { collectMaterials, metal } from './materials';
import { sharedModel } from './models';
import { lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';

/** how far a bud is turned in the design, in radians */
const TURNED = 0.4;

/** how far a bud reaches towards the other one when it is turned by `angle`, in metres.
    Its ear tip is the longest part: 16.6 mm to the side and 18.8 mm back from the middle. The body itself reaches 6 mm */
function reachInwards(angle: number, side: number) {
  const body = 0.006;
  const tip = -0.0166 * Math.cos(angle * side) - 0.0188 * Math.sin(angle * side);
  const farther = tip - body;
  // the tip when it reaches farther than the body, with a soft change between the two
  return body + (farther + Math.hypot(farther, 0.004)) / 2;
}
const REACH_IN_DESIGN = reachInwards(TURNED, 1) * 2;

function findBud(pair: Object3D, name: string, side: 1 | -1) {
  const bud = pair.getObjectByName(name)!;
  return { bud, side, x: bud.position.x, y: bud.position.y };
}

export function paintBuds(pair: Object3D) {
  const materials = collectMaterials(pair, (material) => {
    if (material.name === 'shell') {
      // glossy white plastic
      const { color } = material;
      return new MeshPhysicalMaterial({ color, roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.06 });
    }
    if (material.name === 'contact') return metal(material, 0.3);
  });
  // these come out darker here than in the still
  materials.case_seam.color.set('#c4c4c1');
  materials.ear_tip.color.set('#e6e6e4');
  return materials;
}

/** both buds turned as in the picture, for the pages where they do not float */
export function turnBuds(pair: Object3D) {
  for (const { bud, side, x } of [findBud(pair, 'bud_left', 1), findBud(pair, 'bud_right', -1)]) {
    bud.rotation.set(0, side * TURNED, 0);
    bud.position.x = x + side * 0.003;
  }
}

export async function start(host: HTMLElement) {
  const pair = await sharedModel(modelFile('airpods-pro-3'));
  const materials = paintBuds(pair);
  const stand = new Stand(pair, 0.6, new Vector3(-0.037, 0.0155, 0));
  const buds = [findBud(pair, 'bud_left', 1), findBud(pair, 'bud_right', -1)];

  /** progress: 0 to 1, the way in. They move apart when their tips point inwards */
  function pose(progress: number) {
    const floating = Math.sin(Math.PI * progress);
    const angles = buds.map(({ side }) => side * (TURNED + (1 - progress) * Math.PI * 2));
    const reach = buds.reduce((sum, { side }, i) => sum + reachInwards(angles[i], side), 0);
    const apart = (reach - REACH_IN_DESIGN) / 2 + 0.004 * floating;

    buds.forEach(({ bud, side, x, y }, i) => {
      bud.rotation.set(0.12 * floating * side, angles[i], -0.16 * floating * side);
      bud.position.x = x + side * (0.003 - apart);
      bud.position.y = y + side * 0.0026 * floating;
    });
  }
  pose(1);
  stand.pose(0, 0.1);
  const design = stand.fit(1144, 988);
  stand.loosen(buds.map(({ bud }) => bud));

  const shown = show({
    host,
    stand,
    name: 'airpods',
    role: 'application',
    label: 'AirPods Pro 3, 3D model. The arrow keys turn them any way, Home turns them back',
    room: { x: spaceBeside(host, 120), y: 48 },
    materials,
    reflections: { sensor: 0.4 },
    follows: 'airpods',
    isAsInPicture: () => shown.hasArrived() && hand.isStraight(),
    pose(place, _, roomX, roomY) {
      pose(shown.progress());
      stand.aim(design, place.w, place.h, roomX, roomY);
    },
  });
  const hand = turnFreely(host, { stand, changed: shown.draw });

  lookInside('airpods', { stand, materials, hand, shown });
  await shown.start();
}
