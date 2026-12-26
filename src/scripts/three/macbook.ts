// The MacBook Pro at the top of the page. Drag to turn it any way, click to shut it and to open it again.
import { BufferAttribute, Mesh, Vector3, type Object3D, type Texture } from 'three';
import keysFile from '../../assets/main-page/macbook-keyboard.webp?url';
import { live } from '../live';
import { lerp, smooth } from '../math';
import { engine } from './engine';
import { modelFile, screenFile } from './files';
import { softNumber, turnFreely } from './hand';
import { collectMaterials, lightScreen, metal } from './materials';
import { loadPicture, sharedModel } from './models';
import { lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';

/** how far the lid is turned when it is closed, in radians */
const LID_SHUT = 1.8326;
const SCREEN_LIGHT = '#07142b';

/** the letters come from the picture of the keyboard, seen straight from above: sharp from far away too, where real letters turn into dots */
function printKeys(laptop: Object3D) {
  // the part of the laptop that the picture shows, in metres
  const picture = { width: 0.298, depth: 0.16044, middleZ: -0.0222 };
  const keys = laptop.getObjectByName('keys') as Mesh;
  const corners = keys.geometry.attributes.position;
  const uv = new Float32Array(corners.count * 2);
  const corner = new Vector3();

  laptop.updateMatrixWorld(true);
  for (let i = 0; i < corners.count; i++) {
    corner.fromBufferAttribute(corners, i).applyMatrix4(keys.matrixWorld);
    const u = corner.x / picture.width + 0.5;
    const v = (corner.z - picture.middleZ) / picture.depth + 0.5;
    uv.set([u, v], i * 2);
  }
  keys.geometry.setAttribute('uv', new BufferAttribute(uv, 2));
  laptop.getObjectByName('legends')!.visible = false;
}

function paintLaptop(laptop: Object3D, screenPicture: Texture, keysPicture: Texture) {
  return collectMaterials(laptop, (material) => {
    switch (material.name) {
      case 'base_shell':
      case 'lid_shell':
      case 'trackpad': {
        // blasted aluminium, measured against the still
        const aluminium = live.simple ? material : metal(material, 0.4);
        return Object.assign(aluminium, { metalness: 0.5, roughness: 0.4 });
      }
      case 'keys':
        material.map = keysPicture;
        material.color.set('#fff');
        return material;
      case 'display':
        return lightScreen(material, screenPicture).material;
    }
  });
}

export async function start(host: HTMLElement) {
  const [laptop, screenPicture, keysPicture] = await Promise.all([
    sharedModel(modelFile('macbook-pro-14-m6')),
    loadPicture(screenFile('without-icons/macbook-pro/blue.webp')),
    loadPicture(keysFile),
  ]);
  printKeys(laptop);
  const materials = paintLaptop(laptop, screenPicture, keysPicture);
  const stand = new Stand(laptop, 1, new Vector3(0, 0.105, 0));
  const lid = laptop.getObjectByName('lid')!;
  const tinyParts = ['speaker_grilles', 'port_floors', 'feet'].map((name) => laptop.getObjectByName(name)!);

  /** 0 is shut, 1 is open as in the design */
  function pose(open: number) {
    lid.rotation.x = LID_SHUT * (1 - smooth((open - 0.1) / 0.9));
    // the screen shines on the keys
    for (const name of ['keys', 'deck_well']) materials[name].emissive.set(SCREEN_LIGHT).multiplyScalar(smooth(open));
    // you look at it more from above when it is shut
    stand.pose(0, lerp(0.34, 0.1, smooth(open / 0.8)));
  }
  pose(1);
  const design = stand.fit(2080, 1096, 'bottom');
  stand.loosen([laptop.getObjectByName('base')!, lid]);

  /** how far the lid is closed: 0 open, 1 shut */
  const shut = softNumber(() => shown.draw());
  const moveLid = (goal: 0 | 1) => shut.to(goal, 1.1, 'power2.inOut');

  const shown = show({
    host,
    stand,
    name: 'macbook',
    role: 'application',
    label: 'MacBook Pro, 3D model. The arrow keys turn it any way, Home turns it back, Enter shuts and opens it',
    room: { x: spaceBeside(host, 90), y: 80 },
    materials,
    reflections: { display: 0.15, bezel: 0.3, keys: 0.35, deck_well: 0.35 },
    brightness: 1.15,
    isAsInPicture: () => hand.isStraight() && shut.value < 0.002,
    pose(place, _, roomX, roomY) {
      for (const part of tinyParts) part.visible = engine().drawsTinyParts;
      pose(1 - shut.value);
      stand.aim(design, place.w, place.h, roomX, roomY);
    },
  });
  const hand = turnFreely(host, {
    stand,
    changed: shown.draw,
    tap: () => moveLid(shut.goal > 0.5 ? 0 : 1),
    parts: { isAway: () => shut.goal > 0.002, goBack: () => moveLid(0) },
  });

  lookInside('macbook', { stand, materials, hand, shown, shut });
  await shown.start();
}
