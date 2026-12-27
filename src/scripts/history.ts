// The pinned stage of the history: which year is shown follows the scroll position.
import gsap from 'gsap';
import { startAutoplay } from './autoplay';
import { live } from './live';
import { clamp, smooth } from './math';
import { dialogIsOpen, hasModifierKey, motionIsOn, root, watchPage } from './page';
import type { Moment } from './three/history';

export interface History {
  goTo(year: string, behavior: ScrollBehavior): void;
  draw(): void;
}

export function startHistory(): History {
  const track = document.querySelector<HTMLElement>('[data-track]')!;
  const frame = track.querySelector<HTMLElement>('.frame')!;
  const stages = [...track.querySelectorAll<HTMLElement>('.stage')];
  const wordsOf = stages.map((stage) => stage.querySelector<HTMLElement>('.info')!);
  const picturesOf = stages.map((stage) => [...stage.querySelectorAll('img')]);
  const last = stages.length - 1;
  /** the quiet moment of 2011: a stage without a year of its own */
  const pause = stages.findIndex((stage) => stage.dataset.year === 'pause');

  /** the history changes its year when you click it. The 3D history follows the scroll */
  const isClicked = track.dataset.track === 'history';
  /** the year you clicked, as a place */
  let clickedPlace = 0;
  const nameOf = (year: string) => (isClicked ? `#${year}` : `#history/${year}`);

  const isVisible = () => isClicked || root.dataset.view === 'history';

  /* ---- from the scroll position to a place: 2.5 is halfway between the third and the fourth stage ---- */
  const trackTop = () => track.getBoundingClientRect().top + scrollY;
  const stageLength = () => (track.offsetHeight - frame.offsetHeight) / last;
  const scrollOf = (stage: number) => trackTop() + stage * stageLength();
  const placeOfScroll = () => isClicked ? clickedPlace : clamp((scrollY - trackTop()) / stageLength(), 0, last);
  const isPastStages = () => !isClicked && scrollY >= scrollOf(last) + 2;
  const isPastTrack = () => scrollY >= trackTop() + track.offsetHeight;
  /** clicking: from one year to the next as when you scroll, and a little longer over many years */
  const glideTime = (way: number) => (isClicked ? Math.min(1.6, 0.8 + 0.08 * way) : 0.35);

  /** the place that is shown: it follows the scroll softly, so the steps of a mouse wheel become one movement */
  const shownPlace = { value: -1 };
  /** the place of the scroll, for after a change of the window size */
  let scrollPlace: number | null = 0;
  let jump = true;
  let frameRequest = 0;

  /** for the live phones: where the scroll is right now */
  let moment: Moment | null = null;
  let drawPhones = () => {};

  function draw() {
    frameRequest = 0;
    if (!isVisible()) {
      moment = null;
      return;
    }
    const goal = placeOfScroll();
    scrollPlace = isPastStages() ? null : goal;

    if (shownPlace.value < 0 || jump || !motionIsOn()) {
      gsap.killTweensOf(shownPlace);
      shownPlace.value = goal;
      jump = false;
      showPlace();
    } else if (Math.abs(goal - shownPlace.value) > 0.0004) {
      gsap.to(shownPlace, { value: goal, duration: glideTime(Math.abs(goal - shownPlace.value)), ease: isClicked ? 'power2.inOut' : 'power2.out', overwrite: true, onUpdate: showPlace });
    } else {
      showPlace();
    }
  }
  const drawSoon = () => {
    frameRequest ||= requestAnimationFrame(draw);
  };

  function showPlace() {
    if (!isVisible()) return;
    const place = shownPlace.value;
    const from = Math.min(Math.floor(place), last);
    const way = place - from;
    const nearest = way >= 0.5 ? Math.min(from + 1, last) : from;

    /** how far the next stage has replaced this one. Without motion they simply change places halfway */
    let fade = way >= 0.5 ? 1 : 0;
    if (motionIsOn()) fade = smooth((way - 0.25) / 0.5);

    moment = isPastTrack() ? null : { from, way, fade, motion: motionIsOn() };
    drawPhones();
    showStages(from, way, fade, nearest);
    slideTimeline(motionIsOn() ? place : nearest);
    markYear(nearest);
  }

  /** only two stages exist at a time, so only their pictures load */
  function showStages(from: number, way: number, fade: number, nearest: number) {
    stages.forEach((stage, i) => {
      const isNext = i === from + 1;
      const isNear = i === from || isNext;
      stage.classList.toggle('near', isNear);
      if (!isNear) return;

      // lazy loading can miss a stage that was hidden
      for (const picture of picturesOf[i]) picture.loading = 'eager';
      stage.style.opacity = isNext ? String(fade) : '1';
      stage.inert = i !== nearest;

      // the words leave before the next ones come in, so you never read two years at once
      let readable = 1;
      if (motionIsOn()) readable = isNext ? smooth((way - 0.6) / 0.3) : 1 - smooth((way - 0.1) / 0.3);
      wordsOf[i].style.opacity = String(readable);
    });
  }

  /* ---- the timeline ---- */
  const timeline = track.querySelector<HTMLElement>('.timeline')!;
  const yearLinks = [...track.querySelectorAll<HTMLAnchorElement>('[data-stop]')];

  /** on a phone the years slide along. The pause has no year of its own, so there they go half as fast */
  function slideTimeline(place: number) {
    if (timeline.scrollWidth <= timeline.clientWidth) return;
    let year = place;
    if (pause < 0) year = place;
    else if (place >= pause + 1) year = place - 1;
    else if (place > pause - 1) year = pause - 1 + (place - (pause - 1)) / 2;

    const [first, second] = yearLinks.map((link) => link.getBoundingClientRect().left);
    timeline.scrollLeft = year * (second - first);
  }

  let markedStage = -1;
  let addressTimer = 0;

  function markYear(stage: number) {
    if (stage === markedStage) return;
    markedStage = stage;
    for (const link of yearLinks) {
      const stop = Number(link.dataset.stop);
      link.classList.toggle('passed', stop <= stage);
      if (stop === stage) link.setAttribute('aria-current', 'step');
      else link.removeAttribute('aria-current');
    }
    // the address follows once you stay at a year
    clearTimeout(addressTimer);
    addressTimer = window.setTimeout(writeAddress, 400);
  }

  function writeAddress() {
    if (isClicked || !isVisible() || scrollY <= 0 || isPastTrack()) return;
    window.history.replaceState(null, '', nameOf(stages[markedStage].dataset.year!));
  }

  /* ---- moving through the years ---- */
  function goTo(year: string, behavior: ScrollBehavior) {
    const stage = stages.findIndex((s) => s.dataset.year === year);
    jump = behavior === 'instant';
    if (isClicked) {
      if (stage < 0) return;
      clickedPlace = stage;
      return draw();
    }
    scrollTo({ top: stage < 0 ? 0 : scrollOf(stage), behavior });
  }

  /** a click on a year of the history */
  function choose(year: string) {
    window.history.replaceState(null, '', nameOf(year));
    goTo(year, motionIsOn() ? 'smooth' : 'instant');
  }

  function onKey(event: KeyboardEvent) {
    const steps: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1 };
    const step = steps[event.key];
    // on a phone the arrow keys turn it
    if ((event.target as Element).closest?.('[data-hand]')) return;
    if (!step || !isVisible() || hasModifierKey(event) || dialogIsOpen() || isPastTrack()) return;
    if (isClicked && scrollY > track.offsetHeight / 2) return; // you read the list below
    event.preventDefault();
    const stage = clamp((isClicked ? clickedPlace : markedStage) + step, 0, last);
    if (isClicked) return choose(stages[stage].dataset.year!);
    scrollTo({ top: scrollOf(stage), behavior: motionIsOn() ? 'smooth' : 'instant' });
  }

  /** a new window size changes how long the track is: stay at the same year */
  function onResize() {
    if (!isClicked && isVisible() && scrollPlace !== null) scrollTo({ top: scrollOf(scrollPlace), behavior: 'instant' });
    jump = true;
    drawSoon();
  }

  if (isClicked) {
    for (const link of yearLinks)
      link.addEventListener('click', (event) => {
        event.preventDefault();
        choose(link.hash.slice(1));
      });
    addEventListener('hashchange', () => goTo(location.hash.slice(1), 'instant'));
  }
  addEventListener('scroll', drawSoon, { passive: true });
  addEventListener('resize', onResize);
  addEventListener('keydown', onKey);
  watchPage(['data-motion'], drawSoon);

  const button = track.querySelector<HTMLButtonElement>('[data-play]');
  if (button) startAutoplay({
    button,
    lastStage: last,
    placeOfScroll,
    scrollOf,
    isQuiet: (stage) => stage === pause,
    isVisible,
    jumpToStart() {
      jump = true;
      scrollTo({ top: trackTop(), behavior: 'instant' });
    },
  });

  if (live.possible) startLivePhones();

  /* ---- the live phones ---- */
  function startLivePhones() {
    const keepPictures = (error: unknown) => {
      console.warn('The live history could not start, so there are no phones.', error);
    };
    import('./three/history')
      .then((phones) => {
        drawPhones = phones.start(frame, stages, () => (isVisible() ? moment : null));
        draw();
      })
      .catch(keepPictures);
  }

  return { goTo, draw };
}
