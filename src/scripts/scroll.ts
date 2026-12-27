// Smooth scrolling for a mouse wheel: the page glides to where the wheel sends it, instead of jumping in steps.
// Fingers, touchpads, the keyboard and the scroll bar already move smoothly by themselves, so they stay as the browser does them.
import gsap from 'gsap';
import { clamp } from './math';
import { dialogIsOpen, hasModifierKey, motionIsOn, root, smoothScrollIsOn } from './page';

/** how many pixels one line is, for browsers that count a wheel in lines */
const LINE = 33;

function pixelsOf(event: WheelEvent) {
  if (event.deltaMode === WheelEvent.DOM_DELTA_LINE) return event.deltaY * LINE;
  if (event.deltaMode === WheelEvent.DOM_DELTA_PAGE) return event.deltaY * innerHeight;
  return event.deltaY;
}

/** a touchpad sends small steps of any size, a wheel whole notches of 120 */
function comesFromTouchpad(event: WheelEvent) {
  const notch = (event as WheelEvent & { wheelDeltaY?: number }).wheelDeltaY;
  return event.deltaMode === WheelEvent.DOM_DELTA_PIXEL && notch !== undefined && notch % 120 !== 0;
}

/** is the mouse over something that scrolls by itself, like an open menu? An open list also keeps the wheel at its first and last choice */
function isInsideScroller(event: WheelEvent) {
  let element = event.target as Element | null;
  if (element?.closest('.options')) return true;
  while (element && element !== document.body && element !== root) {
    const overflows = element.scrollHeight > element.clientHeight + 1;
    if (overflows && /auto|scroll/.test(getComputedStyle(element).overflowY)) return true;
    element = element.parentElement;
  }
  return false;
}

export function startSmoothScroll() {
  const position = { y: 0 };
  let goal = 0;
  let gliding = false;
  /** where our last step left the page */
  let ourScroll = 0;

  function stop() {
    gsap.killTweensOf(position);
    gliding = false;
  }

  function glide(distance: number) {
    if (!gliding) {
      position.y = goal = scrollY;
      gliding = true;
    }
    goal = clamp(goal + distance, 0, root.scrollHeight - innerHeight);
    gsap.to(position, {
      y: goal,
      duration: 0.9,
      ease: 'power3.out',
      overwrite: true,
      onUpdate() {
        scrollTo({ top: position.y, behavior: 'instant' });
        ourScroll = scrollY;
      },
      onComplete() {
        gliding = false;
      },
    });
  }

  function onWheel(event: WheelEvent) {
    if (!motionIsOn() || !smoothScrollIsOn()) return;
    if (hasModifierKey(event) || event.shiftKey || dialogIsOpen()) return;
    const isSideways = Math.abs(event.deltaX) > Math.abs(event.deltaY);
    if (!event.deltaY || isSideways || isInsideScroller(event)) return;
    if (comesFromTouchpad(event)) return stop();

    event.preventDefault();
    glide(pixelsOf(event));
  }
  addEventListener('wheel', onWheel, { passive: false });

  // anything else that moves the page wins
  const onScroll = () => {
    if (gliding && Math.abs(scrollY - ourScroll) > 3) stop();
  };
  addEventListener('scroll', onScroll, { passive: true });
  for (const name of ['keydown', 'pointerdown', 'touchstart', 'hashchange']) {
    addEventListener(name, stop, { passive: true, capture: true });
  }
}
