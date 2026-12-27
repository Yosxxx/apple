// Both histories of a product: one stage for all years. In the 3D history the scroll goes from year to year, in the history you click them.
import gsap from 'gsap';
import { startAutoplay } from './autoplay';
import { live } from './live';
import { clamp, smooth } from './math';
import { dialogIsOpen, hasModifierKey, motionIsOn, watchPage } from './page';
import type { LiveProduct } from './three/product';

const track = document.querySelector<HTMLElement>('[data-years3d]')!;
const frame = track.querySelector<HTMLElement>('.frame')!;
const stages = [...track.querySelectorAll<HTMLElement>('.stage')];
const links = [...track.querySelectorAll<HTMLAnchorElement>('.timeline a')];
const timeline = track.querySelector<HTMLElement>('.timeline')!;
const last = stages.length - 1;
const isClicked = track.dataset.viewOf === 'history';
/** the history: where it is now, and the year that you clicked */
const clicked = { place: 0, goal: 0 };

/** how far a product turns while the next one takes its place */
const TURN = 2.4;

/* ---- from the scroll to a place: 2.5 is halfway between the third and the fourth stage ---- */
const top = () => track.getBoundingClientRect().top + scrollY;
const stageLength = () => (track.offsetHeight - frame.offsetHeight) / Math.max(1, last);
const scrollOf = (stage: number) => top() + stage * stageLength();
const isPastTrack = () => scrollY >= top() + track.offsetHeight;
const placeOfScroll = () => isClicked ? clicked.place : clamp((scrollY - top()) / stageLength(), 0, last);

/* ---- the models: each one loads when its year is near ---- */
const products = new Map<number, LiveProduct>();
const asked = new Set<number>();
async function load(i: number) {
  if (asked.has(i) || !live.possible || !stages[i]) return;
  asked.add(i);
  const { id, dataset } = stages[i];
  try {
    const { startProduct } = await import('./three/product');
    const host = stages[i].querySelector<HTMLElement>('[data-live]')!;
    products.set(i, await startProduct(host, dataset.model!, track.dataset.years3d!, `${dataset.name}, ${id}`));
    showSoon();
  } catch (error) {
    console.warn(`The 3D model of ${id} could not start, so the pictures come back.`, error);
    document.documentElement.dataset.live = 'no';
  }
}

/* ---- showing a place ---- */
let marked = -1;
/** the last place on the stage, for after a change of the window size */
let lastPlace = 0;
function showPlace() {
  request = 0;
  const place = placeOfScroll();
  lastPlace = place;
  const from = Math.min(Math.floor(place), last);
  const way = place - from;
  const nearest = Math.round(place);
  const moves = motionIsOn();
  /** how far the next product has replaced this one. Without motion they change places halfway */
  const change = moves ? smooth((way - 0.3) / 0.4) : Number(way >= 0.5);

  stages.forEach((stage, i) => {
    const isNext = i === from + 1;
    const isNear = i === from || (isNext && change > 0);
    stage.classList.toggle('near', isNear);
    stage.inert = i !== nearest;
    if (!isNear) return;

    const seen = isNext ? change : 1 - change;
    const words = moves ? (isNext ? smooth((way - 0.62) / 0.28) : 1 - smooth((way - 0.1) / 0.28)) : seen;
    stage.style.setProperty('--seen', String(seen));
    stage.style.setProperty('--words', String(words));
    products.get(i)?.spin(moves ? (isNext ? way - 1 : way) * TURN : 0);
  });

  slideTimeline(moves ? place : nearest);
  if (nearest !== marked) {
    marked = nearest;
    links.forEach((link, i) => {
      link.classList.toggle('passed', i <= nearest);
      if (i === nearest) link.setAttribute('aria-current', 'step');
      else link.removeAttribute('aria-current');
    });
    writeAddressSoon();
    [nearest, nearest + 1, nearest - 1].forEach(load);
  }
}
let request = 0;
/** on a phone the years slide along */
function slideTimeline(place: number) {
  if (links.length < 2 || timeline.scrollWidth <= timeline.clientWidth) return;
  const [first, second] = links.map((link) => link.getBoundingClientRect().left);
  timeline.scrollLeft = place * (second - first);
}

/* the address follows once you stay at a year */
let addressTimer = 0;
function writeAddressSoon() {
  clearTimeout(addressTimer);
  addressTimer = window.setTimeout(() => {
    if (!isClicked && scrollY > 0 && !isPastTrack()) history.replaceState(null, '', `#${stages[marked].id}`);
  }, 400);
}
const showSoon = () => {
  request ||= requestAnimationFrame(showPlace);
};

/* ---- going to a year ---- */
function goTo(year: string, behavior: ScrollBehavior) {
  const i = stages.findIndex((stage) => stage.id === year);
  if (i < 0) return;
  if (!isClicked) return scrollTo({ top: scrollOf(i), behavior });
  const far = Math.abs(i - clicked.place);
  clicked.goal = i;
  gsap.killTweensOf(clicked);
  if (behavior === 'instant') clicked.place = i;
  else gsap.to(clicked, { place: i, duration: Math.min(1.6, 0.8 + 0.08 * far), ease: 'power2.inOut', onUpdate: showSoon });
  showSoon();
}
for (const link of links)
  link.addEventListener('click', (event) => {
    event.preventDefault();
    const year = link.hash.slice(1);
    goTo(year, motionIsOn() ? 'smooth' : 'instant');
    history.replaceState(null, '', `#${year}`);
  });

addEventListener('scroll', showSoon, { passive: true });
addEventListener('resize', () => {
  if (!isClicked && !isPastTrack()) scrollTo({ top: scrollOf(lastPlace), behavior: 'instant' });
  showSoon();
});
addEventListener('keydown', (event) => {
  const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  // on a model the arrow keys turn it
  const isOnModel = (event.target as Element).closest?.('[data-live]');
  if (!step || isOnModel || hasModifierKey(event) || dialogIsOpen() || isPastTrack()) return;
  if (isClicked && scrollY > track.offsetHeight / 2) return; // you read the list below
  event.preventDefault();
  const { id } = stages[clamp((isClicked ? clicked.goal : marked) + step, 0, last)];
  goTo(id, motionIsOn() ? 'smooth' : 'instant');
  if (isClicked) history.replaceState(null, '', `#${id}`);
});
addEventListener('hashchange', () => goTo(location.hash.slice(1), 'instant'));
watchPage(['data-motion'], showSoon);
const button = track.querySelector<HTMLButtonElement>('[data-play]');
if (button) startAutoplay({
  button,
  lastStage: last,
  placeOfScroll,
  scrollOf,
  isQuiet: () => false,
  isVisible: () => true,
  jumpToStart: () => scrollTo({ top: top(), behavior: 'instant' }),
});

if (location.hash) {
  history.scrollRestoration = 'manual';
  goTo(location.hash.slice(1), 'instant');
}
showPlace();
