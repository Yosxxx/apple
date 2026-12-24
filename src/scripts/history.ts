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

  const isVisible = () => root.dataset.view === 'history' && root.dataset.part === 'years';

  /* ---- from the scroll position to a place: 2.5 is halfway between the third and the fourth stage ---- */
  const trackTop = () => track.getBoundingClientRect().top + scrollY;
  const stageLength = () => (track.offsetHeight - frame.offsetHeight) / last;
  const scrollOf = (stage: number) => trackTop() + stage * stageLength();
  const placeOfScroll = () => clamp((scrollY - trackTop()) / stageLength(), 0, last);
  const isPastStages = () => scrollY >= scrollOf(last) + 2;
  const isPastTrack = () => scrollY >= trackTop() + track.offsetHeight;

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
      gsap.to(shownPlace, { value: goal, duration: 0.35, ease: 'power2.out', overwrite: true, onUpdate: showPlace });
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
    if (place >= pause + 1) year = place - 1;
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
    if (!isVisible() || scrollY <= 0 || isPastTrack()) return;
    window.history.replaceState(null, '', `#history/${stages[markedStage].dataset.year}`);
  }

  /* ---- moving through the years ---- */
  function goTo(year: string, behavior: ScrollBehavior) {
    const stage = stages.findIndex((s) => s.dataset.year === year);
    jump = behavior === 'instant';
    scrollTo({ top: stage < 0 ? 0 : scrollOf(stage), behavior });
  }

  function onKey(event: KeyboardEvent) {
    const steps: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1 };
    const step = steps[event.key];
    if (!step || !isVisible() || hasModifierKey(event) || dialogIsOpen() || isPastTrack()) return;
    event.preventDefault();
    const stage = clamp(markedStage + step, 0, last);
    scrollTo({ top: scrollOf(stage), behavior: motionIsOn() ? 'smooth' : 'instant' });
  }

  /** a new window size changes how long the track is: stay at the same year */
  function onResize() {
    if (isVisible() && scrollPlace !== null) scrollTo({ top: scrollOf(scrollPlace), behavior: 'instant' });
    jump = true;
    drawSoon();
  }

  addEventListener('scroll', drawSoon, { passive: true });
  addEventListener('resize', onResize);
  addEventListener('keydown', onKey);
  watchPage(['data-motion'], drawSoon);

  startAutoplay({
    button: track.querySelector<HTMLButtonElement>('[data-play]')!,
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
      console.warn('The live history could not start, so its pictures stay.', error);
    };
    import('./three/history')
      .then((phones) => {
        drawPhones = phones.start(frame, stages, () => (isVisible() ? moment : null));
        draw();
      })
      .catch(keepPictures);

    // the folding phone of the spin-offs, once you get there
    const foldingPhone = document.querySelector<HTMLElement>('[data-fold] .floor')!;
    const nearby = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      nearby.disconnect();
      import('./three/fold').then((fold) => fold.start(foldingPhone)).catch(keepPictures);
    });
    nearby.observe(foldingPhone);
  }

  return { goTo, draw };
}
