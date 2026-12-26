// Moving a product by hand: with the mouse, a finger or the keyboard.
import { Quaternion, Vector3 } from 'three';
import gsap from 'gsap';
import { hasModifierKey, motionIsOn } from '../page';
import type { Stand } from './stand';

/** the owner's choice: a product that stands differently from the design goes back by itself, this long after you let go of it */
const REST_AFTER = 3000;
/** let go later than this after the last movement, and the product does not roll on. In milliseconds */
const STILL_MOVING = 80;

/** moves shorter than this are a tap. A finger is less steady than a mouse. In pixels */
const tapSize = (event: PointerEvent) => (event.pointerType === 'mouse' ? 3 : 8);

/** call the result at every touch: it starts the wait again. While you hold the product nothing happens */
function goBackLater(isHeld: () => boolean, isAway: () => boolean, goBack: () => void) {
  let timer = 0;
  return function wait() {
    clearTimeout(timer);
    timer = window.setTimeout(() => {
      if (isHeld()) wait();
      else if (isAway()) goBack();
    }, REST_AFTER);
  };
}

/* ---- dragging ---- */
interface Drag {
  /** only a move to the side counts as the start of a drag */
  sideways?: boolean;
  onPress?(): void;
  onStart?(): void;
  /** dx, dy: since the last move. totalX: since the start. time: milliseconds since the last move */
  onMove(move: { dx: number; dy: number; totalX: number; time: number }): void;
  /** isMoving: you let go in the middle of a movement */
  onDrop(isMoving: boolean): void;
  onTap?(): void;
  /** after a press of any kind */
  onRelease?(): void;
}

/** with a finger, start sideways: up and down stays a scroll until you hold the product */
function watchDrag(host: HTMLElement, drag: Drag) {
  let press: {
    id: number;
    startX: number;
    startY: number;
    x: number;
    y: number;
    time: number;
    isDrag: boolean;
  } | null = null;

  host.addEventListener('pointerdown', (event) => {
    if (event.button || !host.classList.contains('on')) return;
    const { pointerId: id, clientX: x, clientY: y, timeStamp: time } = event;
    press = { id, startX: x, startY: y, x, y, time, isDrag: false };
    drag.onPress?.();
  });

  host.addEventListener('pointermove', (event) => {
    if (event.pointerId !== press?.id) return;
    // the button came up outside the product, where we could not see it
    if (!event.buttons) {
      press = null;
      return;
    }
    const { clientX: x, clientY: y, timeStamp: time } = event;

    if (!press.isDrag) {
      const distance = drag.sideways ? Math.abs(x - press.startX) : Math.hypot(x - press.startX, y - press.startY);
      if (distance < tapSize(event)) return;
      Object.assign(press, { isDrag: true, startX: x, startY: y, x, y });
      host.setPointerCapture(event.pointerId);
      host.classList.add('held');
      drag.onStart?.();
    }
    const move = { dx: x - press.x, dy: y - press.y, totalX: x - press.startX, time: Math.max(1, time - press.time) };
    Object.assign(press, { x, y, time });
    drag.onMove(move);
  });

  function release(event: PointerEvent) {
    if (event.pointerId !== press?.id) return;
    const { isDrag, time } = press;
    press = null;
    host.classList.remove('held');
    if (isDrag) drag.onDrop(event.timeStamp - time < STILL_MOVING);
    else if (event.type === 'pointerup') drag.onTap?.();
    drag.onRelease?.();
  }
  host.addEventListener('pointerup', release);
  host.addEventListener('pointercancel', release);

  return { isHeld: () => !!press?.isDrag };
}

/** the speed of a hand is uneven, so each new measurement only counts for a part */
const steadySpeed = (before: number, now: number) => before * 0.6 + now * 0.4;

/* ---- one number that a sideways drag changes: a fold, a tilt ---- */
interface SlideTarget {
  /** in radians */
  value(): number;
  set(value: number): void;
  /** how much a drag as wide as the picture changes */
  reach: number;
  width(): number;
  /** speed in radians per millisecond, 0 if you had stopped */
  release(speed: number): void;
  tap?(): void;
  /** arrow left, arrow right */
  step(direction: -1 | 1): void;
  /** the Home key */
  home(): void;
  /** does it stand differently from the design, and the way back */
  isAway(): boolean;
  goBack(): void;
}

export function slideByHand(host: HTMLElement, target: SlideTarget) {
  let start = 0;
  let speed = 0;
  const drag = watchDrag(host, {
    sideways: true,
    onPress: () => wait(),
    onStart() {
      start = target.value();
      speed = 0;
    },
    onMove({ totalX, time }) {
      const next = start + (totalX / target.width()) * target.reach;
      speed = steadySpeed(speed, (next - target.value()) / time);
      target.set(next);
    },
    onDrop: (isMoving) => target.release(isMoving ? speed : 0),
    onTap: () => target.tap?.(),
    onRelease: () => wait(),
  });
  const wait = goBackLater(drag.isHeld, target.isAway, target.goBack);

  const keys: Record<string, (() => void) | undefined> = {
    ArrowLeft: () => target.step(-1),
    ArrowRight: () => target.step(1),
    Home: () => target.home(),
  };
  watchKeys(host, keys, target.tap && (() => target.tap!()), () => wait());
  return drag;
}

/** Enter and the space bar do the same as a tap */
function watchKeys(
  host: HTMLElement,
  keys: Record<string, (() => void) | undefined>,
  tap: (() => void) | undefined,
  touched: () => void,
) {
  host.addEventListener('keydown', (event) => {
    if (hasModifierKey(event)) return;
    const isTap = tap && (event.key === 'Enter' || event.key === ' ');
    const action = isTap ? tap : keys[event.key];
    if (!action) return;

    event.preventDefault();
    touched();
    // holding the key down turns on and on, but taps only once
    if (!isTap || !event.repeat) action();
  });
}

/* ---- turning a product freely ---- */

/** how far one press of an arrow key turns */
const KEY_TURN = Math.PI / 12;
/** the farthest that a product rolls on after you let go */
const FARTHEST_ROLL = 2.2;

interface Turning {
  stand: Pick<Stand, 'free'>;
  changed(): void;
  tap?(): void;
  /** something on it that moves on its own, like a lid, and goes back together with it */
  parts?: { isAway(): boolean; goBack(): void };
}

/** like a ball under your hand: any way, all the way round, upside down too. Three seconds after you let go it turns back */
export function turnFreely(host: HTMLElement, { stand, changed, tap, parts }: Turning) {
  const turned = stand.free.quaternion;
  const straight = new Quaternion();
  const isStraight = () => 2 * Math.acos(Math.min(1, Math.abs(turned.w))) < 0.004;

  const step = new Quaternion();
  const axis = new Vector3();
  /** in radians: to the right, and down */
  function turnBy(x: number, y: number) {
    const angle = Math.hypot(x, y);
    if (!angle) return;
    step.setFromAxisAngle(axis.set(y / angle, x / angle, 0), angle);
    turned.premultiply(step).normalize();
    changed();
  }

  /* ---- movements that go on by themselves ---- */
  const running = new Set<gsap.core.Tween>();
  let isGoingBack = false;

  function stop() {
    running.forEach((tween) => tween.kill());
    running.clear();
    isGoingBack = false;
  }

  /** move gets the progress from 0 to 1. Without motion it arrives at once */
  function animate(seconds: number, ease: string, move: (progress: number) => void) {
    if (!motionIsOn()) return move(1);
    const state = { progress: 0 };
    const tween: gsap.core.Tween = gsap.to(state, {
      progress: 1,
      duration: seconds,
      ease,
      onUpdate: () => move(state.progress),
      onComplete: () => void running.delete(tween),
    });
    running.add(tween);
  }

  /** turn by this much, softly. Several at the same time add up */
  function glideBy(x: number, y: number, seconds: number) {
    let done = 0;
    animate(seconds, 'power3.out', (progress) => {
      const part = progress - done;
      done = progress;
      turnBy(x * part, y * part);
    });
  }

  function goBack() {
    stop();
    parts?.goBack();
    if (isStraight()) return;
    const from = turned.clone();
    isGoingBack = true;
    animate(1, 'power2.inOut', (progress) => {
      turned.slerpQuaternions(from, straight, progress);
      if (progress === 1) isGoingBack = false;
      changed();
    });
  }

  /* ---- the hand ---- */
  const radiansPerPixel = () => 2.8 / Math.min(host.offsetWidth || 400, 460);
  const speed = { x: 0, y: 0 };

  function rollOn() {
    const fast = Math.hypot(speed.x, speed.y);
    const distance = Math.min(FARTHEST_ROLL, fast * 260);
    if (distance <= 0.03 || !motionIsOn()) return;
    glideBy((speed.x / fast) * distance, (speed.y / fast) * distance, 1.1);
  }

  const drag = watchDrag(host, {
    onPress() {
      stop();
      wait();
    },
    onStart() {
      speed.x = speed.y = 0;
    },
    onMove({ dx, dy, time }) {
      const x = dx * radiansPerPixel();
      const y = dy * radiansPerPixel();
      speed.x = steadySpeed(speed.x, x / time);
      speed.y = steadySpeed(speed.y, y / time);
      turnBy(x, y);
    },
    onDrop(isMoving) {
      if (isMoving) rollOn();
    },
    onTap: tap,
    onRelease: () => wait(),
  });
  const wait = goBackLater(drag.isHeld, () => !isStraight() || !!parts?.isAway(), goBack);

  const turnWithKey = (x: number, y: number) => () => {
    if (isGoingBack) stop();
    glideBy(x * KEY_TURN, y * KEY_TURN, 0.35);
  };
  const keys = {
    ArrowLeft: turnWithKey(-1, 0),
    ArrowRight: turnWithKey(1, 0),
    ArrowUp: turnWithKey(0, -1),
    ArrowDown: turnWithKey(0, 1),
    Home: goBack,
  };
  watchKeys(host, keys, tap, () => wait());

  return { isStraight };
}

/** a number that moves softly to its goal */
export function softNumber(changed: () => void, arrived = () => {}) {
  const state = { value: 0 };
  let goal: number | null = null;
  return {
    get value() {
      return state.value;
    },
    /** where it is going. Pressing a key again while it moves counts on from here */
    get goal() {
      return goal ?? state.value;
    },
    set(value: number) {
      gsap.killTweensOf(state);
      goal = null;
      state.value = value;
      changed();
    },
    to(value: number, seconds: number, ease = 'power3.out') {
      goal = value;
      gsap.to(state, {
        value,
        duration: motionIsOn() ? seconds : 0,
        ease,
        overwrite: true,
        onUpdate: changed,
        onComplete() {
          goal = null;
          arrived();
          changed();
        },
      });
    },
  };
}
