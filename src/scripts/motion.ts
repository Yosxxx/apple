// Everything on the page that moves with the scroll, with GSAP ScrollTrigger. It only exists while Motion is on.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { live, redraw, resetScrolled, scrolled, type ScrolledProduct } from './live';
import { motionIsOn, replayIsOn, root } from './page';
import { playTile } from './story';
gsap.registerPlugin(ScrollTrigger);

/* ---- the one way in which everything comes in: titles, words, buttons and products alike ---- */
const RISE = { opacity: 0, y: 40 };
const RISE_TIMING = { duration: 1, ease: 'power2.out' };

/** what has come in stays, also after a visit to the other view. A refresh starts again */
const alreadyCameIn = new Set<Element>();

/** only once, or with "Always play" on every time, from below and from above */
function rise(elements: Iterable<Element>, trigger: Element, { stagger = 0.1, delay = 0 } = {}) {
  const list = [...elements].filter((element) => replayIsOn() || !alreadyCameIn.has(element));
  if (!list.length) return;

  const howOften = replayIsOn() ? { toggleActions: 'play none restart reverse' } : { once: true };
  gsap.from(list, {
    ...RISE,
    ...RISE_TIMING,
    stagger,
    delay,
    onStart: () => list.forEach((element) => alreadyCameIn.add(element)),
    scrollTrigger: { trigger, start: 'top 88%', ...howOften },
  });
}

/* ---- the landing page ---- */
function moveLandingPage() {
  if (replayIsOn()) replayFirstScreen();
  for (const section of document.querySelectorAll<HTMLElement>('#view-home section:not(#macbook)')) {
    bringIn(section);
    if (section.matches('.story')) moveStory(section);
    if (live.possible) followScroll(section);
    else growPicture(section);
  }
}

/** the first screen comes in with CSS at the start, and like this when you scroll back up to it */
function replayFirstScreen() {
  const items = document.querySelectorAll('#macbook .text > *, #macbook .macbook');
  const comeBack = () => {
    const end = { opacity: 1, y: 0, ...RISE_TIMING, stagger: 0.1, overwrite: true, clearProps: 'opacity,transform' };
    gsap.fromTo(items, { ...RISE }, end);
  };
  ScrollTrigger.create({ trigger: '#macbook', start: 'top top', end: 'bottom top', onEnterBack: comeBack });
}

/** no title without its picture, and no picture without its title. Side by side they come in together */
function bringIn(section: HTMLElement) {
  const words = section.querySelector(':scope > .text, :scope > .split');
  const product = section.querySelector('[data-live], [data-still]');
  const { display, flexDirection } = getComputedStyle(section);
  const sideBySide = display === 'flex' && flexDirection.startsWith('row');

  if (words && product && sideBySide) {
    rise([...words.children, product], product);
  } else {
    if (words) rise(words.children, words);
    const products = product?.closest('.folding, .both') ?? product; // two phones beside each other come in as one
    if (products) rise([products], products);
  }

  for (const item of section.querySelectorAll('.picker, .window')) rise([item], item);
  for (const row of section.querySelectorAll(':scope > .columns, .door > ul'))
    rise(row.children, row, { stagger: 0.06 });
  if (section.matches('.details')) rise(section.children, section, { stagger: 0.12 });
  for (const title of section.querySelectorAll(':scope > .headline, :scope > .big')) rise([title], title);
  for (const text of section.querySelectorAll(':scope > .words > p')) rise([text], text);
}

/** the three pictures come in big, settle, and play their shot with the scroll */
function moveStory(section: HTMLElement) {
  for (const tile of section.querySelectorAll<HTMLElement>('[data-series]')) {
    gsap.from(tile, {
      opacity: 0,
      scale: tile.matches('.film') ? 0.86 : 0.8,
      ease: 'power1.out',
      scrollTrigger: { trigger: tile, start: 'top 98%', end: 'top 55%', scrub: 0.6 },
    });
    const shot = { progress: 0 };
    gsap.to(shot, {
      progress: 1,
      ease: 'none',
      onUpdate: () => playTile(tile, shot.progress),
      scrollTrigger: { trigger: tile, start: 'top 90%', end: 'bottom 12%', scrub: 0.4 },
    });
  }
}

/** the owner's choice: only the lenses, the story and the AirPods follow the scroll. The other products move by hand only.
    They move while they come in, and are in place when they reach the middle of the screen */
function followScroll(section: HTMLElement) {
  const ends: Record<ScrolledProduct, string> = { lens: 'center 55%', airpods: 'center 45%' };
  const host = section.querySelector<HTMLElement>('[data-live]');
  const name = host?.dataset.live as ScrolledProduct;
  if (!(name in ends)) return;

  gsap.fromTo(
    scrolled,
    { [name]: 0 },
    {
      [name]: 1,
      ease: 'none',
      onUpdate: () => redraw[name]?.(),
      scrollTrigger: { trigger: host, start: 'top bottom', end: ends[name], scrub: 0.6 },
    },
  );
}

/** without live models the pictures of the lenses and the AirPods grow a little instead */
function growPicture(section: HTMLElement) {
  const picture = section.querySelector<HTMLElement>('[data-grow]');
  if (!picture) return;
  const box = picture.closest('.close') ?? picture;
  gsap.from(picture, {
    scale: Number(picture.dataset.grow),
    transformOrigin: picture.dataset.origin || '50% 50%',
    ease: 'none',
    scrollTrigger: { trigger: box, start: 'top bottom', end: 'center center', scrub: 0.6 },
  });
}

/* ---- the history: only the lineup of the spin-offs. The stages have their own way (history.ts) ---- */
function moveHistory() {
  const lineup = document.querySelector(`#view-history [data-part='${root.dataset.part}'] .lineup`);
  if (!lineup) return; // only the spin-offs have one
  const head = lineup.querySelector('.head')!;
  const [words, buttons] = head.children;
  rise([...words.children, buttons], head);

  for (const text of lineup.querySelectorAll('.family > h3, .family > p')) rise([text], text);
  for (const phone of lineup.querySelectorAll('li')) {
    const fromLeft = phone.getBoundingClientRect().left / innerWidth; // so a row runs from left to right
    rise([phone], phone, { delay: fromLeft * 0.4 });
  }
}

/* ---- putting it on the page ---- */
let movements: gsap.Context | undefined;

/** put the movements on the page again: after a change of view, of the switches, or when the 3D fails */
export function setMovement() {
  movements?.revert();
  movements = undefined;
  resetScrolled();
  root.dataset.live = live.possible ? 'yes' : 'no';

  if (motionIsOn()) movements = gsap.context(root.dataset.view === 'home' ? moveLandingPage : moveHistory);
  ScrollTrigger.refresh();
  Object.values(redraw).forEach((draw) => draw());
}
