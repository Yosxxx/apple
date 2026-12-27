// The iPhone Duo. The closed phone on the left is turned freely, and does not fold.
// The open one on the right only folds: drag it, or click to shut it and to open it again.
import lensFile from '../../assets/shared/lenses.webp?url';
import { clamp, lerp, smooth } from '../math';
import { FINISHES, modelFile, screenFile } from './files';
import { closeFold } from './fold';
import { slideByHand, softNumber, turnFreely } from './hand';
import {
  collectMaterials,
  finishChanger,
  fitLenses,
  lightScreen,
  metal,
  paintFinish,
  partColours,
  type Screen,
} from './materials';
import { sharedModel, sharedPicture } from './models';
import { colourDots, lookInside, show, spaceBeside } from './show';
import { Stand, type Frame } from './stand';

/* a fold is how far the cover is folded over, in radians: 0 is flat */
export const SHUT = Math.PI;
/** folded farther than this, it falls shut */
const ALMOST_SHUT = 2.4;
/** as in the picture of the design */
const OPEN = 0.72;
export const REFLECTIONS = { display: 0.03, outer_display: 0.03 };

/** how far the phone is turned away while it folds, so you look into it */
export const yawOf = (fold: number) => 0.16 + fold / 2 - 1.31 * smooth((fold - 1.3) / (SHUT - 1.3));

const finishes = FINISHES.duo;
/** the two screens of a finish, inside and outside: the desert by day or by night */
const picturesOf = (finish: number) => Promise.all(finishes[finish].screens.map((file) => sharedPicture(screenFile(file))));
/** the same two with icons, as on the pages of the iPhone */
const homeScreensOf = (finish: number) =>
  Promise.all(finishes[finish].screens.map((file) => sharedPicture(screenFile(file.replace('without-icons/', '')))));
const coloursOf = (finish: number) => partColours(finishes[finish].parts);

/** the phone itself, in one of its finishes, and how to fold it */
export async function createDuo(finish = 0, screensOf = picturesOf) {
  const [phone, pictures, lensPicture] = await Promise.all([
    sharedModel(modelFile('duo-2026')),
    screensOf(finish),
    sharedPicture(lensFile),
  ]);
  fitLenses(phone, lensPicture);

  const screens: Screen[] = [];
  const materials = collectMaterials(phone, (material) => {
    switch (material.name) {
      case 'frame':
      case 'lens_ring':
        return metal(material);
      case 'display':
        screens[0] = lightScreen(material, pictures[0]);
        return screens[0].material;
      case 'outer_display':
        screens[1] = lightScreen(material, pictures[1]);
        return screens[1].material;
    }
  });
  paintFinish(materials, coloursOf(finish));

  const cover = phone.getObjectByName('cover')!;
  const body = phone.getObjectByName('body')!;
  const spine = phone.getObjectByName('spine')!;
  const bendStrips = closeFold(phone);
  return {
    phone,
    materials,
    /** the parts that move on their own */
    halves: [body, cover],
    changeFinish: finishChanger({ materials, coloursOf, screens, picturesOf: screensOf }),
    foldTo(fold: number) {
      cover.rotation.y = fold;
      bendStrips();
      spine.visible = fold > 2.7; // the round edge of the hinge only shows when it is closed
    },
  };
}

/* ---- folding by hand ---- */
interface Folding {
  /** the fold of the picture */
  open: number;
  /** the fold without your hand: what the design or the scroll says */
  base(): number;
  /** how wide the phone is in the page */
  width(): number;
  changed(): void;
}

/** drag to the left to close it, like the cover of a book. A click shuts it, and opens it again */
export function foldByHand(host: HTMLElement, { open, base, width, changed }: Folding) {
  /** what you folded, more or less than the base */
  const byHand = softNumber(changed, describe);
  const fold = () => clamp(base() + byHand.value, 0, SHUT);
  const foldTo = (goal: number, seconds: number, ease?: string) => byHand.to(goal - base(), seconds, ease);

  /** what a screen reader says about the fold */
  function describe() {
    const percent = Math.round((1 - fold() / SHUT) * 100);
    let text = `${percent} percent open`;
    if (percent < 5) text = 'Folded shut';
    if (percent > 95) text = 'Open flat';
    host.setAttribute('aria-valuenow', String(percent));
    host.setAttribute('aria-valuetext', text);
  }

  const hand = slideByHand(host, {
    value: fold,
    set: (value) => byHand.set(clamp(value, 0, SHUT) - base()),
    reach: -3.4,
    width,
    release(speed) {
      const goal = fold() + speed * 160;
      if (goal > ALMOST_SHUT) foldTo(SHUT, 0.4, 'power2.out');
      else foldTo(clamp(goal, 0, ALMOST_SHUT), 0.6);
    },
    tap: () => foldTo(fold() < ALMOST_SHUT ? SHUT : open, 0.4, 'power2.inOut'),
    step(direction) {
      const goal = base() + byHand.goal - direction * (Math.PI / 12);
      foldTo(clamp(goal, 0, SHUT), 0.35);
    },
    home: () => foldTo(open, 0.35),
    isAway: () => Math.abs(byHand.goal) > 0.004,
    goBack: () => byHand.to(0, 0.9, 'power2.inOut'),
  });

  function reset() {
    byHand.set(0);
    describe();
  }
  return { fold, byHand, describe, reset, isHeld: hand.isHeld };
}

/* ---- the closed phone on the left ---- */
export async function startClosed(host: HTMLElement) {
  const dots = colourDots(host);
  const { phone, materials, changeFinish, foldTo } = await createDuo(dots.chosen());
  foldTo(SHUT);
  const stand = new Stand(phone, 1.2);
  stand.pose(0.42, 0.04); // as in its picture (assets/main-page/duo-back)
  const design = stand.fit(1000, 1360);
  stand.loosen([phone]);

  const shown = show({
    host,
    stand,
    name: 'duo-closed',
    role: 'application',
    label: 'iPhone Duo, closed, 3D model. The arrow keys turn it any way, Home turns it back',
    room: { x: spaceBeside(host, 60), y: 64 },
    materials,
    reflections: { ...REFLECTIONS, glass: 0.2 },
    isAsInPicture: () => hand.isStraight(),
    pose: (place, _, roomX, roomY) => stand.aim(design, place.w, place.h, roomX, roomY),
  });
  const hand = turnFreely(host, { stand, changed: shown.draw });
  dots.onChange((finish) => changeFinish(finish, shown.draw), picturesOf);

  lookInside('closed', { stand, materials, hand, shown });
  await shown.start();
}

/* ---- the open phone on the right ---- */

/** its middle moves while it folds, so the camera follows it. Measured once at a few steps */
function measureFolding(stand: Stand, pose: (fold: number) => void) {
  const STEPS = 12;
  const PICTURE = [1760, 1240] as const;
  const frames: Frame[] = [];
  for (let i = 0; i <= STEPS; i++) {
    pose((i / STEPS) * SHUT);
    frames.push(stand.fit(...PICTURE));
  }
  pose(OPEN);
  const design = stand.fit(...PICTURE);

  return (fold: number): Frame => {
    const place = (fold / SHUT) * STEPS;
    const step = Math.min(STEPS - 1, Math.floor(place));
    const way = place - step;
    const between = (smooth(way) + way) / 2;
    const [a, b] = [frames[step], frames[step + 1]];

    // exactly the picture when it is as far open as in the picture
    const likePicture = 1 - smooth(Math.abs(fold - OPEN) / 0.2);
    return {
      half: design.half,
      middleX: lerp(lerp(a.middleX, b.middleX, between), design.middleX, likePicture),
      middleY: lerp(lerp(a.middleY, b.middleY, between), design.middleY, likePicture),
    };
  };
}

export async function start(host: HTMLElement) {
  const dots = colourDots(host);
  const changeTo = await startFolding(host, 'duo', dots.chosen(), picturesOf);
  dots.onChange(changeTo, picturesOf);
}

/** the open phone on the pages of the iPhone, with icons on its screens. Returns how to give it another finish */
export const startWithIcons = (host: HTMLElement, finish: number) =>
  startFolding(host, `duo ${host.dataset.name}`, finish, homeScreensOf);

async function startFolding(host: HTMLElement, name: string, finish: number, screensOf: typeof picturesOf) {
  const { phone, materials, halves, changeFinish, foldTo } = await createDuo(finish, screensOf);
  const stand = new Stand(phone, 0.75);

  function pose(fold: number) {
    foldTo(fold);
    stand.pose(Math.PI + yawOf(fold), 0.1);
  }
  const frameOf = measureFolding(stand, pose);
  stand.loosen(halves);

  const shown = show({
    host,
    stand,
    name,
    role: 'slider',
    range: [0, 100],
    label: 'iPhone Duo, 3D model. The left and right arrow keys fold it, Enter folds it shut or open',
    room: { x: 24, y: 64 },
    materials,
    reflections: { ...REFLECTIONS, glass: 0.2 },
    isAsInPicture: () => Math.abs(hand.byHand.value) < 0.004,
    pose(place, _, roomX, roomY) {
      const fold = hand.fold();
      pose(fold);
      stand.aim(frameOf(fold), place.w, place.h, roomX, roomY);
    },
  });
  const hand = foldByHand(host, {
    open: OPEN,
    base: () => OPEN,
    width: () => shown.place()?.w || 500,
    changed: () => shown.draw(),
  });
  lookInside('duo', { stand, materials, shown, hand });
  hand.describe();
  await shown.start();
  return (next: number) => changeFinish(next, shown.draw);
}
