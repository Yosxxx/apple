// The 3D history of a product: one pinned stage, and the scroll goes from year to year.
import { live } from './live';
import { clamp, smooth } from './math';
import { motionIsOn, watchPage } from './page';
import type { LiveProduct } from './three/product';

const track = document.querySelector<HTMLElement>('[data-years3d]')!;
const frame = track.querySelector<HTMLElement>('.frame')!;
const stages = [...track.querySelectorAll<HTMLElement>('.stage')];
const links = [...track.querySelectorAll<HTMLAnchorElement>('.timeline a')];
const timeline = track.querySelector<HTMLElement>('.timeline')!;
const last = stages.length - 1;

/** how far a product turns while the next one takes its place */
const TURN = 2.4;

/* ---- from the scroll to a place: 2.5 is halfway between the third and the fourth stage ---- */
const top = () => track.getBoundingClientRect().top + scrollY;
const stageLength = () => (track.offsetHeight - frame.offsetHeight) / Math.max(1, last);
const placeOfScroll = () => clamp((scrollY - top()) / stageLength(), 0, last);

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
    console.warn(`The 3D model of ${id} could not start, so its picture stays.`, error);
  }
}

/* ---- showing a place ---- */
let marked = -1;
function showPlace() {
  request = 0;
  const place = placeOfScroll();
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

  if (nearest !== marked) {
    marked = nearest;
    links.forEach((link, i) => {
      link.classList.toggle('past', i < nearest);
      if (i === nearest) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
    const link = links[nearest];
    timeline.scrollTo({ left: link.offsetLeft - timeline.clientWidth / 2 + link.offsetWidth / 2, behavior: 'instant' });
    [nearest, nearest + 1, nearest - 1].forEach(load);
  }
}
let request = 0;
const showSoon = () => {
  request ||= requestAnimationFrame(showPlace);
};

/* ---- going to a year ---- */
function goTo(year: string, behavior: ScrollBehavior) {
  const i = stages.findIndex((stage) => stage.id === year);
  if (i >= 0) scrollTo({ top: top() + i * stageLength(), behavior });
}
for (const link of links)
  link.addEventListener('click', (event) => {
    event.preventDefault();
    const year = link.hash.slice(1);
    goTo(year, motionIsOn() ? 'smooth' : 'instant');
    history.replaceState(null, '', `#${year}`);
  });

addEventListener('scroll', showSoon, { passive: true });
addEventListener('resize', showSoon);
addEventListener('hashchange', () => goTo(location.hash.slice(1), 'instant'));
watchPage(['data-motion'], showSoon);

if (location.hash) {
  history.scrollRestoration = 'manual';
  goTo(location.hash.slice(1), 'instant');
}
showPlace();
