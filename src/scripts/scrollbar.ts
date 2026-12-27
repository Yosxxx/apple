// The scroll bar floats over the page, so it takes no room and nothing moves aside when a page is longer or shorter.
// Only for a mouse: on a phone the browser's own bar floats already. Without this script the browser's own bar stays (global.css)
import { root } from './page';

if (matchMedia('(hover: hover) and (pointer: fine)').matches) start();

function start() {
  const bar = document.createElement('div');
  bar.className = 'scrollbar';
  bar.setAttribute('aria-hidden', 'true');
  const thumb = document.createElement('div');
  bar.append(thumb);
  document.body.append(bar);
  root.classList.add('own-scrollbar');

  const GAP = 4;
  /** how far the thumb can go, and how far the page can */
  let way = 0;
  let pageWay = 0;

  function measure() {
    pageWay = root.scrollHeight - innerHeight;
    bar.hidden = pageWay < 2;
    const room = innerHeight - 2 * GAP;
    const length = Math.max(48, (room * innerHeight) / root.scrollHeight);
    way = room - length;
    thumb.style.height = `${length}px`;
    place();
  }
  function place() {
    thumb.style.translate = `0 ${GAP + (pageWay > 0 ? (scrollY / pageWay) * way : 0)}px`;
  }
  const scrollToPage = (top: number) => scrollTo({ top, behavior: 'instant' });

  bar.addEventListener('pointerdown', (event) => {
    if (event.button) return;
    event.preventDefault();
    const box = thumb.getBoundingClientRect();
    // beside the thumb: it comes to the pointer first
    if (event.clientY < box.top || event.clientY > box.bottom)
      scrollToPage(((event.clientY - GAP - box.height / 2) / way) * pageWay);
    const [from, page] = [event.clientY, scrollY];
    const move = (now: PointerEvent) => scrollToPage(page + ((now.clientY - from) / way) * pageWay);
    bar.setPointerCapture(event.pointerId);
    bar.classList.add('held');
    bar.addEventListener('pointermove', move);
    const release = () => {
      bar.classList.remove('held');
      bar.removeEventListener('pointermove', move);
    };
    bar.addEventListener('pointerup', release, { once: true });
    bar.addEventListener('pointercancel', release, { once: true });
  });

  addEventListener('scroll', place, { passive: true });
  addEventListener('resize', measure);
  new ResizeObserver(measure).observe(document.body);
  measure();
}
