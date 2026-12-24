// Three lenses: the live iPhone from close by, always in burgundy.
// The view moves closer while you scroll, and light slides over the glass when you move the mouse.
import gsap from 'gsap';
import { clamp, lerp, smooth } from '../math';
import { motionIsOn } from '../page';
import { slideByHand, softNumber } from './hand';
import { BURGUNDY, createPhone } from './iphone';
import { lookInside, show } from './show';

/** the farthest that it tilts, in radians */
const MOST = (8 * Math.PI) / 180;
/** the height of the phone in metres, for the size of the picture */
const PHONE_HEIGHT = 0.15;
const GLASS_SLIDE = 0.8;

/** what a screen reader says about the tilt */
function describeTilt(degrees: number) {
  if (!degrees) return 'Facing you';
  return `Tilted ${Math.abs(degrees)} degrees to the ${degrees > 0 ? 'right' : 'left'}`;
}

export async function start(host: HTMLElement) {
  const { stand, materials, light, middleX } = await createPhone(BURGUNDY);
  const still = host.querySelector('img')!;
  light.slide.value = GLASS_SLIDE;

  /** to the side, and up and down */
  const tilt = softNumber(() => shown.draw(), describe);
  const nod = { value: 0 };

  function describe() {
    const degrees = Math.round((tilt.value * 180) / Math.PI);
    host.setAttribute('aria-valuenow', String(degrees));
    host.setAttribute('aria-valuetext', describeTilt(degrees));
  }

  /** the picture hangs partly outside its box, so this is the part of the phone that you see */
  function frameInPicture(width: number, height: number) {
    const pixel = PHONE_HEIGHT / still.offsetHeight;
    return {
      half: (width / 2) * pixel,
      middleX: (width / 2 - still.offsetLeft - still.offsetWidth / 2) * pixel + middleX,
      middleY: (still.offsetTop + still.offsetHeight / 2 - height / 2) * pixel,
    };
  }

  const shown = show({
    host,
    stand,
    name: 'lens',
    role: 'slider',
    range: [-8, 8],
    label: 'Three lenses, 3D model. The left and right arrow keys tilt it, so light slides over the glass',
    room: { x: 0, y: 0 },
    materials,
    follows: 'lens',
    places: () => [{ x: 0, y: 0, w: host.clientWidth, h: host.clientHeight }],
    isAsInPicture: () => shown.hasArrived() && Math.abs(tilt.value) + Math.abs(nod.value) < 0.002,
    pose({ w, h }) {
      const near = smooth(shown.progress());
      const end = frameInPicture(w, h);
      stand.pose(lerp(-0.7, 0, near) + tilt.value, lerp(0.16, 0, near) + nod.value);
      light.lamp.value.set(tilt.value / MOST, -nod.value / MOST);
      const frame = {
        half: end.half * lerp(1.9, 1, near),
        middleX: lerp(0, end.middleX, near),
        middleY: lerp(0.028, end.middleY, near),
      };
      stand.aim(frame, w, h);
    },
    onLeave() {
      tilt.set(0);
      nod.value = 0;
      describe();
    },
  });

  /** the arrow keys moved it last, not the mouse */
  let movedByKeys = false;
  const hand = slideByHand(host, {
    value: () => tilt.value,
    set: (value) => tilt.set(clamp(value, -MOST, MOST)),
    reach: 0.5,
    width: () => host.clientWidth,
    release: () => tilt.to(0, 0.9),
    step(direction) {
      movedByKeys = true;
      tilt.to(clamp(tilt.goal + direction * (MOST / 4), -MOST, MOST), 0.3);
    },
    home: () => tilt.to(0, 0.3),
    // only after the arrow keys. The mouse has its own way: it leans with you, and back when you leave
    isAway: () => movedByKeys && Math.abs(tilt.goal) > 0.002,
    goBack: () => tilt.to(0, 0.9),
  });

  /** x and y run from -1 to 1 over the whole part */
  function leanTo(x: number, y: number) {
    movedByKeys = false;
    tilt.to(x * MOST, 0.7);
    const duration = motionIsOn() ? 0.7 : 0;
    gsap.to(nod, { value: y * MOST * 0.7, duration, ease: 'power3.out', overwrite: true, onUpdate: shown.draw });
  }

  // the mouse over the whole part is enough, you do not have to press
  const section = host.closest('section')!;
  section.addEventListener('pointermove', (event) => {
    if (event.pointerType !== 'mouse' || hand.isHeld() || !motionIsOn()) return;
    const { left, top, width, height } = section.getBoundingClientRect();
    leanTo(((event.clientX - left) / width) * 2 - 1, ((event.clientY - top) / height) * 2 - 1);
  });
  section.addEventListener('pointerleave', () => {
    if (!hand.isHeld()) leanTo(0, 0);
  });
  host.addEventListener('blur', () => {
    if (!hand.isHeld()) tilt.to(0, 0.6);
  });

  lookInside('lens', { stand, materials, shown, tilt, nod });
  describe();
  await shown.start();
}
