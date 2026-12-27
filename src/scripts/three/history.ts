// The live phones of the history. Scrolling through a year turns them a little. Between two years the old phone becomes the new one:
// both are drawn in the same place, both stretched to the same in-between size, and one fades into the other.
// The numbers are in assets/history.json.
import { Object3D, Quaternion } from 'three';
import { clamp, extraSmooth, lerp, smooth } from '../math';
import { live } from '../live';
import { engine, type Layer, type Part, type View } from './engine';
import { turnFreely } from './hand';
import { loadHistoryPhone, PHONES, type HistoryPhone, type Shape } from './historyPhone';
import { lookInside } from './show';
import { drawShadows, HALF_VIEW, placeOnStage, stageFor, type Pose } from './stage';

/** the phones are a little smaller than drawn, but stand on the same floor (as .floor in Stage.astro) */
const PHONE_SIZE = 0.9;
const STRAIGHT = new Quaternion();

/** where the scroll is: between stage `from` and the next one, `way` of it done. The still pictures use `fade` */
export interface Moment {
  from: number;
  way: number;
  fade: number;
  motion: boolean;
}

/** one phone somewhere on the stage, and the shape it has right now */
interface Spot extends Pose {
  body: Shape;
  screen: Shape;
  /** how you turned it by hand */
  free?: Quaternion;
}

/* ---- from one year to the next ---- */
const between = (a: number[], b: number[], amount: number) => a.map((value, i) => lerp(value, b[i], amount));

function spotBetween(a: Spot, b: Spot, amount: number): Spot {
  const mix = (key: keyof Pose) => lerp(a[key], b[key], amount);
  return {
    x: mix('x'),
    y: mix('y'),
    size: mix('size'),
    turn: mix('turn'),
    tip: mix('tip'),
    roll: mix('roll'),
    foot: mix('foot'),
    body: between(a.body, b.body, amount),
    screen: between(a.screen, b.screen, amount),
  };
}

type Pair = [oldPose: number, newPose: number];

/** which phone becomes which. From two to three one splits in two, and back. Otherwise each takes the one nearest in place and angle */
function findPairs(from: number, to: number): Pair[] {
  const a = PHONES[from].poses;
  const b = PHONES[to].poses;
  if (a.length === 2 && b.length === 3)
    return [
      [0, 0],
      [0, 1],
      [1, 2],
    ];
  if (a.length === 3 && b.length === 2)
    return [
      [0, 0],
      [1, 0],
      [2, 1],
    ];

  const distance = (p: Pose, q: Pose) => Math.abs(p.x - q.x) / 150 + Math.abs(p.turn - q.turn);
  const straight = distance(a[0], b[0]) + distance(a[1], b[1]);
  const crossed = distance(a[0], b[1]) + distance(a[1], b[0]);
  return straight <= crossed
    ? [
        [0, 0],
        [1, 1],
      ]
    : [
        [0, 1],
        [1, 0],
      ];
}

export function start(frame: HTMLElement, stages: HTMLElement[], getMoment: () => Moment | null) {
  const canvas = document.createElement('canvas');
  canvas.className = 'phones';
  frame.append(canvas);

  /* ---- stages and phones: the quiet moment is a stage without a phone ---- */
  const pause = stages.findIndex((stage) => stage.dataset.year === 'pause');
  const NONE = -1;
  function phoneOf(stage: number) {
    if (stage === pause || stage >= stages.length) return NONE;
    return pause < 0 || stage < pause ? stage : stage - 1;
  }

  /* ---- the canvas only covers the part of the stage where phones can be ---- */
  let stage = stageFor(1440, 900);
  const area = { x: 0, y: 0, w: 0, h: 0 };

  function measure() {
    const width = frame.clientWidth;
    const height = frame.clientHeight;
    if (!width || !height) return;
    stage = stageFor(width, height, PHONE_SIZE);
    const { isTall, pixel } = stage;

    const left = isTall ? width / 2 - 235 * pixel : stage.left + 600 * pixel;
    const right = isTall ? width / 2 + 235 * pixel : stage.left + 1560 * pixel;
    area.x = Math.max(0, left);
    area.w = Math.min(width, right) - area.x;
    area.y = isTall ? 0.34 * height : 0;
    area.h = isTall ? 0.56 * height : 0.9 * height;

    canvas.style.left = `${area.x}px`;
    canvas.style.top = `${area.y}px`;
    canvas.style.width = `${area.w}px`;
    canvas.style.height = `${area.h}px`;
  }

  /* ---- turning a phone by hand: over each phone of the year lies a box that takes the mouse, a finger and the keys ---- */
  interface Hand {
    box: HTMLElement;
    free: Object3D;
  }
  const hands: Hand[][] = [];

  function handsOf(phone: number) {
    hands[phone] ??= PHONES[phone].poses.map((_, i) => {
      const box = document.createElement('div');
      box.className = 'hand on';
      box.dataset.hand = '';
      box.tabIndex = 0;
      box.setAttribute('role', 'application');
      box.setAttribute('aria-roledescription', '3D model');
      box.setAttribute('aria-label', `The iPhone of ${PHONES[phone].year}, ${i + 1} of ${PHONES[phone].poses.length}. The arrow keys turn it any way, Home turns it back`);
      frame.append(box);
      const free = new Object3D();
      turnFreely(box, { stand: { free }, changed: () => draw() });
      return { box, free };
    });
    return hands[phone];
  }

  /** the boxes of the year that you see, exactly over its phones. In between two years there are none */
  function placeHands() {
    const moment = getMoment();
    let here = NONE;
    if (moment && moment.way < 0.12) here = phoneOf(moment.from);
    else if (moment && moment.way > 0.88) here = phoneOf(moment.from + 1);
    hands.forEach((all, phone) => all.forEach(({ box }) => (box.hidden = phone !== here)));
    if (here === NONE || !ready.has(here)) return;
    handsOf(here).forEach(({ box }, i) => {
      const { x, y, size, turn, roll } = placeOnStage(PHONES[here].poses[i], stage);
      const [halfWidth, halfHeight] = PHONES[here].body;
      const metre = size * stage.pixel;
      const width = 2 * halfWidth * metre * Math.max(0.4, Math.abs(Math.cos(turn)));
      const height = 2 * halfHeight * metre;
      box.hidden = false;
      box.style.cssText = `left:${stage.left + x * stage.pixel - width / 2}px;top:${y * stage.pixel - height / 2}px;width:${width}px;height:${height}px;rotate:${-roll}rad`;
    });
  }

  /* ---- where the phones are ---- */

  /** swing: how far the scroll is past this year. The phones turn with it, each its own way */
  function spotOf(phone: number, poseIndex: number, swing: number): Spot {
    const { poses, body, screen } = PHONES[phone];
    const pose = placeOnStage(poses[poseIndex], stage);
    const turn = pose.turn + swing * (poseIndex % 2 ? 0.95 : -0.8);
    // on the way to another year it turns back
    const mine = hands[phone]?.[poseIndex]?.free.quaternion;
    const free = mine && new Quaternion().slerp(mine, 1 - smooth(Math.abs(swing) / 0.22));
    return { ...pose, turn, body, screen, free };
  }
  const spotsOf = (phone: number, swing: number) => PHONES[phone].poses.map((_, i) => spotOf(phone, i, swing));

  /** morph: how far the old phones have become the new ones */
  function spotsBetween(from: number, to: number, morph: number, way: number) {
    const pairs = findPairs(from, to);
    const spots = pairs.map(([oldPose, newPose], i) => {
      const amount = extraSmooth((morph - i * 0.05) / 0.9); // one after the other
      const a = spotOf(from, oldPose, way);
      const b = spotOf(to, newPose, way - 1);
      const spot = spotBetween(a, b, amount);
      // a phone that rolls over is lifted a little, clear of the years line
      const rolls = Math.min(1, Math.abs(a.roll - b.roll));
      spot.y -= Math.sin(Math.PI * amount) * rolls * 46 * stage.scale;
      return spot;
    });
    // when they change places, the other one comes in front halfway
    const isCrossed = pairs[0][1] > pairs[1][1];
    return isCrossed && morph > 0.5 ? spots.reverse() : spots;
  }

  const viewsOf = ({ stand, stretchTo }: HistoryPhone, spots: Spot[]) =>
    spots.map((spot): View => {
      const side = 2 * HALF_VIEW * spot.size * stage.pixel;
      return {
        scene: stand.scene,
        camera: stand.camera,
        x: stage.left + spot.x * stage.pixel - side / 2 - area.x,
        y: spot.y * stage.pixel - side / 2 - area.y,
        w: side,
        h: side,
        before() {
          stretchTo(spot.body, spot.screen);
          stand.free.quaternion.copy(spot.free ?? STRAIGHT);
          stand.pivot.rotation.set(spot.tip, spot.turn + Math.PI, spot.roll, 'ZXY');
          stand.aim({ half: HALF_VIEW, middleX: 0, middleY: 0 }, side, side);
        },
      };
    });

  /* ---- drawing ---- */
  const ready = new Map<number, HistoryPhone>();
  /** the phones that throw a shadow now */
  let standing: Spot[] = [];

  function layersNow(): Layer[] {
    standing = [];
    const moment = getMoment();
    if (!moment) return [];

    const { from, way, fade, motion } = moment;
    const oldIndex = phoneOf(from);
    const newIndex = phoneOf(from + 1);
    const oldPhone = ready.get(oldIndex);
    const newPhone = ready.get(newIndex);
    const oldSpots = () => spotsOf(oldIndex, motion ? way : 0);
    const newSpots = () => spotsOf(newIndex, motion ? way - 1 : 0);

    if (oldPhone && newPhone) {
      let morph = way >= 0.5 ? 1 : 0;
      if (motion) morph = clamp((way - 0.22) / 0.56);

      if (morph === 0) {
        standing = oldSpots();
        return [{ opacity: 1, views: viewsOf(oldPhone, standing) }];
      }
      if (morph === 1) {
        standing = newSpots();
        return [{ opacity: 1, views: viewsOf(newPhone, standing) }];
      }
      standing = spotsBetween(oldIndex, newIndex, morph, way);
      const opacity = smooth((morph - 0.26) / 0.48);
      const layers = [
        { opacity: 1 - opacity, views: viewsOf(oldPhone, standing) },
        { opacity, views: viewsOf(newPhone, standing) },
      ];
      return layers.filter((layer) => layer.opacity > 0.002);
    }

    // next to the quiet moment, or while one of them is still loading: a simple fade, like the pictures
    const layers: Layer[] = [];
    if (oldPhone && fade < 1) {
      const spots = oldSpots();
      layers.push({ opacity: 1 - fade, views: viewsOf(oldPhone, spots) });
      standing = spots;
    }
    if (newPhone && fade > 0) {
      const spots = newSpots();
      layers.push({ opacity: fade, views: viewsOf(newPhone, spots) });
      if (fade > 0.5) standing = spots;
    }
    return layers;
  }

  function drawUnder(context: CanvasRenderingContext2D) {
    const moment = getMoment();
    if (!moment) return;
    const bothReady = ready.has(phoneOf(moment.from)) && ready.has(phoneOf(moment.from + 1));
    // in a simple fade the shadows of one year leave before those of the next come in
    context.globalAlpha = bothReady ? 1 : Math.abs(moment.fade - 0.5) * 2;
    drawShadows(context, stage, standing, stage.left - area.x, -area.y);
    context.globalAlpha = 1;
  }

  const part: Part = { canvas, layers: layersNow, drawUnder };
  let loadTimer = 0;

  function draw() {
    placeHands();
    if (!getMoment()) return;
    engine().draw(part);
    if (!live.simple) return loadNearby();
    // reading a phone takes the processor a moment: only while you stand still
    clearTimeout(loadTimer);
    loadTimer = window.setTimeout(loadNearby, 350);
  }

  /* ---- loading: the years around you first. Far ones are thrown away again ---- */
  const AT_ONCE = live.simple ? 1 : 2;
  const NEARBY = live.simple ? 1.6 : 2.6;
  const MOST_KEPT = 9;
  const loading = new Set<number>();
  let hasFailed = false;

  /** your place in the row of phones: 2.5 is halfway between the third and the fourth */
  function placeInRow({ from, way }: Moment) {
    const phone = phoneOf(from);
    return phone === NONE ? phoneOf(from + 1) - 1 + way : phone + way;
  }

  function loadNearby() {
    const moment = getMoment();
    if (!moment || hasFailed) return;
    const here = placeInRow(moment);
    const distance = (phone: number) => Math.abs(phone - here);
    const wanted = PHONES.map((_, phone) => phone)
      .filter((phone) => !ready.has(phone) && !loading.has(phone) && distance(phone) < NEARBY)
      .sort((a, b) => distance(a) - distance(b));
    for (const phone of wanted.slice(0, AT_ONCE - loading.size)) load(phone);
  }

  async function load(index: number) {
    loading.add(index);
    try {
      ready.set(index, await loadHistoryPhone(PHONES[index]));
    } catch (error) {
      hasFailed = true;
      console.warn('The live history could not load a phone, so there are no phones.', error);
      return;
    } finally {
      loading.delete(index);
    }
    throwAwayFar();
    if (getMoment()) engine().paint(part);
    draw();
  }

  function throwAwayFar() {
    const moment = getMoment();
    if (!moment) return;
    const here = placeInRow(moment);
    for (const index of [...ready.keys()]) {
      if (ready.size > MOST_KEPT && Math.abs(index - here) > 4) throwAway(index);
    }
  }
  function throwAway(index: number) {
    ready.get(index)?.dispose();
    ready.delete(index);
  }

  engine().onLost.add(() => [...ready.keys()].forEach(throwAway));
  engine().onBack.add(draw);
  new ResizeObserver(() => {
    measure();
    draw();
  }).observe(frame);
  measure();
  lookInside('history', { ready, part, getMoment });
  return draw;
}
