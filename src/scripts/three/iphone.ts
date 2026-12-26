// The iPhone 18 Pro of the landing page: the front on the left, the back on the right. You turn each of them by hand.
import { Box3, MeshPhysicalMaterial } from 'three';
import lensFile from '../../assets/shared/lenses.webp?url';
import { FINISHES, modelFile, screenFile } from './files';
import { turnFreely } from './hand';
import {
  collectMaterials,
  finishChanger,
  fitLenses,
  lensLight,
  lightScreen,
  metal,
  paintFinish,
  partColours,
  type Screen,
} from './materials';
import { sharedModel, sharedPicture } from './models';
import { colourDots, lookInside, show, spaceBeside } from './show';
import { Stand } from './stand';

const finishes = FINISHES.iphone;
const screenOf = (finish: number) => sharedPicture(screenFile(finishes[finish].screens[0]));
const coloursOf = (finish: number) => partColours(finishes[finish].parts);

/** the height of the phone, in metres */
const HEIGHT = 0.15;
export const BURGUNDY = 0;

/** the phone itself, on its stand. The part about the lenses uses it too */
export async function createPhone(finish: number) {
  const [phone, lensPicture, screenPicture] = await Promise.all([
    sharedModel(modelFile('2026')),
    sharedPicture(lensFile),
    screenOf(finish),
  ]);

  const light = lensLight();
  fitLenses(phone, lensPicture, light);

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
