// The iPhone Duo on its own stage in the history: closed in the back, and in front one that opens while you scroll.
// Drag to fold it, or click: shut, and open again.
import { Box3, Vector3 } from 'three';
import gsap from 'gsap';
import data from '../../live/history/phones.json';
import { redraw } from '../live';
import { clamp, lerp, smooth } from '../math';
import { motionIsOn } from '../page';
import { createDuo, foldByHand, REFLECTIONS, SHUT, yawOf } from './duo';
import { lookInside, show, type Place } from './show';
import { drawShadows, HALF_VIEW, placeOnStage, readPose, stageFor, type Pose } from './stage';
import { Stand } from './stand';

/** as in the picture */
const OPEN = 0.78;
const [BACK, FRONT] = data.duo.map(readPose);
const RIM = [1, 0.62, 0.5];

/** 0 when it is shut, 1 when it is flat */
const openness = (fold: number) => (1 + Math.cos(fold)) / 2;

/** the middle of the phone moves while it folds. Measured once at a few steps */
function measureMiddles(measure: (fold: number) => Vector3) {
  const STEPS = 16;
  const middles = Array.from({ length: STEPS + 1 }, (_, i) => measure((i / STEPS) * SHUT));
  const openMiddle = measure(OPEN);

  return (fold: number) => {
    const place = clamp((fold / SHUT) * STEPS, 0, STEPS);
    const step = Math.min(STEPS - 1, Math.floor(place));
    const middle = middles[step].clone().lerp(middles[step + 1], place - step);
    // exactly the picture when it is as far open as in the picture
    return middle.lerp(openMiddle, 1 - smooth(Math.abs(fold - OPEN) / 0.15));
  };
}

export async function start(host: HTMLElement) {
  const { phone, materials, foldTo } = await createDuo();
  const stand = new Stand(phone, 0.62);
  stand.pivot.rotation.order = 'ZXY';

  const box = new Box3();
  const middleOf = measureMiddles((fold) => {
    foldTo(fold);
    stand.scene.updateMatrixWorld(true);
    box.makeEmpty();
    phone.traverseVisible((part) => {
      if ('isMesh' in part) box.expandByObject(part);
    });
    return box.getCenter(new Vector3());
  });

  /* ---- how far the scroll has opened it ---- */
  const track = host.closest<HTMLElement>('[data-fold]')!;
  const byScroll = { progress: scrollProgress() };
  const foldOfScroll = () => lerp(SHUT, OPEN, byScroll.progress);

  function scrollProgress() {
    const { top, height } = track.getBoundingClientRect();
    const way = height - host.clientHeight;
    if (!motionIsOn() || way < 40) return 1;
    return smooth((-top / way - 0.06) / 0.72);
  }

  function followScroll() {
    if (!track.offsetHeight) return; // the other part of the history is open
    const progress = scrollProgress();
    if (Math.abs(progress - byScroll.progress) <= 0.0005) return;
    gsap.to(byScroll, {
      progress,
      duration: motionIsOn() ? 0.4 : 0,
      ease: 'power2.out',
      overwrite: true,
      onUpdate: shown.draw,
      onComplete() {
        hand.describe();
        shown.draw();
      },
    });
  }

  /* ---- in the page ---- */
  function onStage(pose: Pose) {
    const stage = stageFor(host.clientWidth, host.clientHeight);
    return { stage, ...placeOnStage(pose, stage) };
  }
  function placeOf(pose: Pose): Place {
    const { stage, x, y, size } = onStage(pose);
    const side = 2 * HALF_VIEW * size * stage.pixel;
    return { x: x * stage.pixel - side / 2, y: y * stage.pixel - side / 2, w: side, h: side };
  }

  const shown = show({
    host,
    stand,
    name: 'fold',
    role: 'slider',
    range: [0, 100],
    label: 'iPhone Duo, 3D model. The left and right arrow keys fold it, Enter folds it shut or open',
    room: { x: 0, y: 0 },
    materials,
    reflections: { ...REFLECTIONS, glass: 0.28 },
    rim: RIM,
    places: () => [BACK, FRONT].map(placeOf),
    isAsInPicture: () => Math.abs(hand.fold() - OPEN) < 0.004,
    pose({ w, h }, index) {
      const isFront = index === 1;
      const { size, turn, tip, roll } = isFront ? FRONT : BACK;
      const fold = isFront ? hand.fold() : SHUT;
      foldTo(fold);
      phone.position.copy(middleOf(fold)).negate();
      stand.pivot.rotation.set(tip, isFront ? -Math.PI - yawOf(fold) : turn, roll, 'ZXY');

      // while it closes, the phone in front moves a little to the side
      const closed = Math.max(0, openness(OPEN) - openness(fold));
      const middleX = isFront ? (-40 * closed) / size : 0;
      stand.aim({ half: HALF_VIEW, middleX, middleY: 0 }, w, h);
    },
    drawUnder(context) {
      const { stage, x, size, foot } = onStage(FRONT);
      const wide = lerp(1, 1.75, openness(hand.fold()));
      drawShadows(context, stage, [{ x, size, foot, wide }]);
    },
    onLeave() {
      if (!hand.isHeld()) hand.reset();
    },
  });
  const hand = foldByHand(host, {
    open: OPEN,
    base: foldOfScroll,
    width: () => (shown.place()?.w ?? 500) * 1.2,
    changed: () => shown.draw(),
  });

  addEventListener('scroll', followScroll, { passive: true });
  addEventListener('resize', followScroll);
  lookInside('fold', { stand, materials, hand, shown });
  hand.describe();
  await shown.start();
  // Motion was switched on or off, or this part was opened
  redraw.fold = () => {
    followScroll();
    shown.draw();
  };
}
