// The iPhone 18 Pro of the landing page: the front on the left, the back on the right. You turn each of them by hand.
import { Box3, Color, Mesh, MeshPhysicalMaterial } from 'three';
import lensFile from '../../live/iphone-lenses.webp?url';
import finishes from '../../live/iphone.colours.json';
import modelFile from '../../live/iphone.glb?url';
import { turnFreely } from './hand';
import {
  collectMaterials,
  finishChanger,
  fitFlash,
  fitLenses,
  lensLight,
  lightScreen,
  metal,
  paintFinish,
  type Screen,
} from './materials';
import { sharedModel, sharedPicture } from './models';
import { colourDots, lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';

const screenFiles = import.meta.glob<string>('../../live/iphone-*.webp', {
  eager: true,
  query: '?url',
  import: 'default',
});
const screenOf = (finish: number) => {
  const file = finishes[finish].screen.replace('.jpg', '.webp');
  return sharedPicture(screenFiles[`../../live/${file}`]);
};

/* the phone, in metres */
const HEIGHT = 0.15;
const LENS_RADIUS = 0.0064;
const LENS_MIDDLES: [x: number, y: number][] = [
  [-0.0226, 0.0614],
  [-0.0226, 0.0446],
  [-0.0056, 0.053],
];

export const BURGUNDY = 0;

/** every material that changes with the finish. The small parts take their colour from the frame */
function coloursOf(finish: number) {
  const { frame, panel, lens_ring } = finishes[finish].materials;
  const darkerFrame = (much: number) => new Color(frame).multiplyScalar(much);
  return {
    frame: new Color(frame),
    panel: new Color(panel),
    lens_ring: new Color(lens_ring),
    lines: new Color(frame).lerp(new Color('#fff'), 0.03),
    camera_button: darkerFrame(0.6),
    gap: darkerFrame(0.22),
  };
}

/** the phone itself, on its stand. The part about the lenses uses it too */
export async function createPhone(finish: number) {
  const [phone, lensPicture, screenPicture] = await Promise.all([
    sharedModel(modelFile),
    sharedPicture(lensFile),
    screenOf(finish),
  ]);

  const light = lensLight();
  fitLenses(phone, lensPicture, (index) => ({ middle: LENS_MIDDLES[index], radius: LENS_RADIUS }), light);
  fitFlash(phone.getObjectByName('flash_lamp') as Mesh, lensPicture);

  let screen!: Screen;
  const materials = collectMaterials(phone, (material) => {
    switch (material.name) {
      case 'panel': // matt glass with a thin clear coat
        return new MeshPhysicalMaterial({
          color: material.color,
          roughness: 0.42,
          clearcoat: 0.35,
          clearcoatRoughness: 0.28,
        });
      case 'frame':
      case 'lens_ring':
        return metal(material);
      case 'display':
        screen = lightScreen(material, screenPicture);
        return screen.material;
    }
  });
  paintFinish(materials, coloursOf(finish));

  const { min, max } = new Box3().setFromObject(phone);
  return {
    phone,
    stand: new Stand(phone, 0.9),
    materials,
    /** light on the glass of the lenses */
    light,
    /** the buttons stick out on one side, so the middle of the picture is not at 0 */
    middleX: (max.x + min.x) / 2,
    changeFinish: finishChanger({
      materials,
      coloursOf,
      screens: [screen],
      picturesOf: async (next) => [await screenOf(next)],
    }),
  };
}

export const start = (host: HTMLElement) => startSide(host, 'back');
export const startFront = (host: HTMLElement) => startSide(host, 'front');

async function startSide(host: HTMLElement, side: 'front' | 'back') {
  const isFront = side === 'front';
  const dots = colourDots(host);
  const { phone, stand, materials, middleX, changeFinish } = await createPhone(dots.chosen());
  if (isFront) stand.pose(Math.PI, 0);
  stand.loosen([phone]);

  const shown = show({
    host,
    stand,
    name: isFront ? 'iphone-front' : 'iphone',
    role: 'application',
    label: `iPhone 18 Pro, ${side}, 3D model. The arrow keys turn it any way, Home turns it back`,
    room: { x: spaceBeside(host, 170), y: 40 },
    materials,
    reflections: { display: 0.22, face: 0.3, pit: 0.3 },
    isAsInPicture: () => hand.isStraight(),
    pose(place, _, roomX, roomY) {
      const half = ((HEIGHT / 2) * place.w) / place.h;
      stand.aim({ half, middleX: isFront ? -middleX : middleX, middleY: 0 }, place.w, place.h, roomX, roomY);
    },
  });
  const hand = turnFreely(host, { stand, changed: shown.draw });
  dots.onChange((finish) => changeFinish(finish, shown.draw), screenOf);

  lookInside(isFront ? 'iphone-front' : 'iphone', { stand, materials, hand, shown });
  await shown.start();
}
