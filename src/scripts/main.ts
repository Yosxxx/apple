// Starts everything, and takes you to the address of the page.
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

/* ---- addresses: the sections of the landing page ---- */
const scrollBehavior = (soft: boolean): ScrollBehavior => (soft && motionIsOn() ? 'smooth' : 'instant');

function showLandingPage(sectionId: string, isFirst: boolean) {
  const cameFrom = root.dataset.view;
  root.dataset.view = 'home';
  document.title = 'Apple study';

  const section = sectionId && document.getElementById(sectionId);
  if (section) section.scrollIntoView({ behavior: scrollBehavior(cameFrom === 'home' && !isFirst) });
}

function followAddress(isFirst = false) {
  showLandingPage(decodeURIComponent(location.hash.slice(1)), isFirst);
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
