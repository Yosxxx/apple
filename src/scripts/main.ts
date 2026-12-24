// Starts everything, and switches between the two views of the page.
import { startHistory, type History } from './history';
import { startLiveProducts } from './live';
import { setMovement } from './motion';
import { motionIsOn, root } from './page';
import { startSmoothScroll } from './scroll';
import { startSettings } from './settings';
import { startStory } from './story';

/* ---- the phone menu, and the note behind the Buy buttons ---- */
const menu = document.querySelector<HTMLDialogElement>('[data-menu]')!;
document.querySelector('[data-menu-open]')!.addEventListener('click', () => menu.showModal());
document.querySelector('[data-menu-close]')!.addEventListener('click', () => menu.close());
menu.addEventListener('click', (event) => {
  if ((event.target as Element).closest('a')) menu.close();
});
matchMedia('(min-width: 900px)').addEventListener('change', () => menu.close());

const note = document.querySelector<HTMLDialogElement>('[data-buy-note]')!;
for (const button of document.querySelectorAll('[data-buy]')) button.addEventListener('click', () => note.showModal());

/* ---- two views in one page. Addresses: #history, #history/2012, #spin-offs, and the sections of the landing page ---- */
let history: History | undefined;
/** where you were on the landing page, for the way back */
let landingScroll = 0;

const scrollBehavior = (soft: boolean): ScrollBehavior => (soft && motionIsOn() ? 'smooth' : 'instant');

function showHistory(part: 'years' | 'spin', year: string | undefined, isFirst: boolean) {
  const cameFrom = root.dataset.view;
  const isSamePart = !isFirst && cameFrom === 'history' && root.dataset.part === part;
  if (cameFrom === 'home') landingScroll = scrollY;

  root.dataset.view = 'history';
  root.dataset.part = part;
  document.title = part === 'years' ? 'iPhone history | Apple study' : 'The spin-offs | Apple study';
  if (!isSamePart) setMovement();

  history ??= startHistory();
  if (year) history.goTo(year, scrollBehavior(isSamePart));
  else scrollTo({ top: 0, behavior: scrollBehavior(isSamePart) });
  history.draw();
}

function showLandingPage(sectionId: string, isFirst: boolean) {
  const cameFrom = root.dataset.view;
  root.dataset.view = 'home';
  document.title = 'Apple study';
  if (cameFrom === 'history') setMovement();

  const section = sectionId && document.getElementById(sectionId);
  if (section) section.scrollIntoView({ behavior: scrollBehavior(cameFrom === 'home' && !isFirst) });
  else if (cameFrom === 'history') scrollTo({ top: landingScroll, behavior: 'instant' });
}

function followAddress(isFirst = false) {
  const address = decodeURIComponent(location.hash.slice(1));
  const [name, year] = address.split('/');
  if (name === 'history') showHistory('years', year, isFirst);
  else if (name === 'spin-offs') showHistory('spin', undefined, isFirst);
  else showLandingPage(address, isFirst);
}

addEventListener('hashchange', () => followAddress());
// a click on the address you are already at does not change it, but should still take you there
document.addEventListener('click', (event) => {
  const link = (event.target as Element).closest<HTMLAnchorElement>('a[href^="#"]');
  if (link?.getAttribute('href') !== location.hash) return;
  event.preventDefault();
  followAddress();
});

/* ---- start ---- */
root.dataset.part = 'years';
if (location.hash) window.history.scrollRestoration = 'manual';
// the first screen comes in with CSS, also only once
document
  .querySelector('#macbook .macbook')!
  .addEventListener('animationend', () => (root.dataset.came = 'yes'), { once: true });

startSettings(setMovement);
setMovement();
startLiveProducts(setMovement);
startStory();
startSmoothScroll();
if (location.hash) followAddress(true);
