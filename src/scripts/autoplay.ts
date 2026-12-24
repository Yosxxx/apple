// The Play button of the history: from year to year by itself, with time to read. Anything you do yourself stops it.
import gsap from 'gsap';
import { motionIsOn, watchPage } from './page';

interface Track {
  button: HTMLButtonElement;
  lastStage: number;
  /** where the scroll is now, in stages */
  placeOfScroll(): number;
  /** the scroll position of a stage */
  scrollOf(stage: number): number;
  isQuiet(stage: number): boolean;
  isVisible(): boolean;
  jumpToStart(): void;
}

/** how long a stage stays, in milliseconds */
const READ = 2600;
const READ_QUIET = 4200;
/** without motion there is no ride between two years, so they stay longer */
const READ_WITHOUT_MOTION = 3600;
const READ_FIRST = 1800;

export function startAutoplay({ button, lastStage, placeOfScroll, scrollOf, isQuiet, isVisible, jumpToStart }: Track) {
  const label = button.querySelector('b')!;
  const ride = { y: 0 };
  let isPlaying = false;
  let timer = 0;

  function setPlaying(playing: boolean) {
    isPlaying = playing;
    button.classList.toggle('playing', playing);
    label.textContent = playing ? 'Pause' : 'Play';
    button.setAttribute('aria-label', playing ? 'Pause' : 'Play the years by themselves');
  }

  function stop() {
    if (!isPlaying) return;
    clearTimeout(timer);
    gsap.killTweensOf(ride);
    setPlaying(false);
  }

  function play() {
    setPlaying(true);
    const isAtEnd = placeOfScroll() >= lastStage - 0.3;
    if (!isAtEnd) return playNext();
    jumpToStart();
    timer = window.setTimeout(playNext, READ_FIRST);
  }

  function playNext() {
    // a hair before a stage counts as being there
    const stage = Math.min(lastStage, Math.floor(placeOfScroll() + 0.02) + 1);
    const goal = scrollOf(stage);

    function stay(time: number, afterLast: number) {
      if (stage < lastStage) timer = window.setTimeout(playNext, time);
      else timer = window.setTimeout(stop, afterLast);
    }

    if (!motionIsOn()) {
      scrollTo({ top: goal, behavior: 'instant' });
      stay(READ_WITHOUT_MOTION, READ_WITHOUT_MOTION);
      return;
    }
    ride.y = scrollY;
    gsap.to(ride, {
      y: goal,
      duration: 1.9,
      ease: 'sine.inOut',
      onUpdate: () => scrollTo({ top: ride.y, behavior: 'instant' }),
      onComplete: () => stay(isQuiet(stage) ? READ_QUIET : READ, 0),
    });
  }

  button.addEventListener('click', () => (isPlaying ? stop() : play()));

  const stopUnlessButton = (event: Event) => {
    const isButton = event.target instanceof Node && button.contains(event.target);
    if (!isButton) stop();
  };
  for (const name of ['wheel', 'touchstart', 'keydown', 'pointerdown']) {
    addEventListener(name, stopUnlessButton, { passive: true, capture: true });
  }
  addEventListener('hashchange', stop);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stop();
  });
  watchPage(['data-view', 'data-part'], () => {
    if (!isVisible()) stop();
  });
}
