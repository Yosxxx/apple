// The products that you cannot turn (Still3d.astro): each is drawn once from its 3D model when you come near, a few at a time.
// So a page with every iPhone needs no more memory than a page with a few
import { live } from './live';

const hosts = [...document.querySelectorAll<HTMLElement>('[data-still3d]')];
const near = new Set<HTMLElement>();
/** the size that each one was drawn in */
const drawn = new Map<HTMLElement, string>();
const darkMode = matchMedia('(prefers-color-scheme: dark)');
/** how many are drawn at the same time: while one loads, another is drawn */
const AT_ONCE = live.simple ? 1 : 4;
let busy = 0;

/** what the drawing depends on. Seen from the front it stands in the light of the main page, which changes in dark mode */
const stateOf = (host: HTMLElement) =>
  `${host.offsetWidth} ${host.offsetHeight} ${host.dataset.front !== undefined && darkMode.matches}`;

function next() {
  const middle = innerHeight / 2;
  const distance = (host: HTMLElement) => Math.abs(host.getBoundingClientRect().top - middle);
  return [...near]
    .filter((host) => host.offsetWidth && drawn.get(host) !== stateOf(host))
    .sort((a, b) => distance(a) - distance(b))[0];
}

function drawAll() {
  while (live.possible && busy < AT_ONCE && next()) drawRow();
}
async function drawRow() {
  busy++;
  for (let host = next(); host; host = next()) {
    drawn.set(host, stateOf(host));
    const { drawProduct } = await import('./three/product');
    const { model, family, space, front, stands, screen } = host.dataset;
    let canvas = host.querySelector('canvas');
    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.setAttribute('aria-hidden', 'true');
      canvas.style.cssText = 'width:100%;height:100%';
      host.append(canvas);
    }
    try {
      await drawProduct(canvas, host.querySelector('img')!, model!, family!, { space: Number(space), front: front !== undefined, stands: stands !== undefined, screen });
    } catch (error) {
      console.warn(`The 3D model ${model} could not be drawn.`, error);
    }
  }
  busy--;
}

if (hosts.length && live.possible) {
  const nearby = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) near.add(target as HTMLElement);
        else near.delete(target as HTMLElement);
      }
      drawAll();
    },
    { rootMargin: '100% 0px' },
  );
  const resized = new ResizeObserver(drawAll);
  for (const host of hosts) {
    nearby.observe(host);
    resized.observe(host);
  }
  darkMode.addEventListener('change', drawAll);
}
