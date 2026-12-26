// Nothing here moves when a page opens (the owner's choice): only the main page has movements.
// What the pages of the products do: the phone menu, the switches, the choices above a list,
// the stage of the history, comparing, and the iPhone that changes its design.
import { motionIsOn, watchPage } from './page';
import './colours';
import { live, startLiveProducts } from './live';
import { startMenus } from './menu';
import './scrollbar';
import { startSmoothScroll } from './scroll';
import { startSettings } from './settings';

const all = <T extends HTMLElement>(selector: string, inside: ParentNode = document) => [
  ...inside.querySelectorAll<T>(selector),
];
const press = (buttons: HTMLElement[], chosen: HTMLElement) =>
  buttons.forEach((button) => button.setAttribute('aria-pressed', String(button === chosen)));

/* ---- the choices above a list ---- */
for (const group of all('[data-filter]')) {
  const buttons = all<HTMLButtonElement>('button', group);
  const items = all(group.dataset.filter!);
  group.addEventListener('click', (event) => {
    const button = (event.target as Element).closest('button');
    if (!button) return;
    press(buttons, button);
    for (const item of items) item.hidden = !!button.value && !hasTag(item, button.value);
    for (const part of all('[data-filter-group]')) part.hidden = !part.querySelector('[data-tag]:not([hidden])');
  });
}
const hasTag = (item: HTMLElement, tag: string) =>
  item.dataset.tag === tag || item.dataset.tag!.split(' ').includes(tag);

/* ---- the history: one year on the stage ---- */
const stage = document.querySelector<HTMLElement>('[data-years]');
if (stage) {
  const years = all('[data-year]', stage);
  const buttons = all('[data-go]', stage);

  function show(year: string, soft = true) {
    const index = years.findIndex((item) => item.dataset.year === year);
    if (index < 0) return;
    years.forEach((item, i) => (item.hidden = i !== index));
    // the years beside it load now, so their scenes are there when you go on
    for (const item of years.slice(Math.max(0, index - 1), index + 2))
      all<HTMLImageElement>('img', item).forEach((image) => (image.loading = 'eager'));
    playFilm();
    press(buttons, buttons[index]);
    buttons.forEach((button, i) => button.classList.toggle('passed', i <= index));
    // on a phone the years slide along, as in the 3D history
    const [line, first, chosen] = [buttons[0].closest('nav')!, buttons[0], buttons[index]];
    const left = chosen.getBoundingClientRect().left - first.getBoundingClientRect().left;
    line.scrollTo({ left, behavior: soft && motionIsOn() ? 'smooth' : 'instant' });
  }
  /** only the scene you see moves, and none of them with Motion off: then its picture stays */
  function playFilm() {
    for (const film of all<HTMLVideoElement>('video', stage!)) {
      const isSeen = !film.closest<HTMLElement>('[data-year]')!.hidden && motionIsOn();
      if (isSeen)
        film.play().then(
          () => film.classList.add('plays'),
          () => {},
        );
      else {
        film.pause();
        film.classList.remove('plays');
      }
    }
  }
  watchPage(['data-motion'], playFilm);

  const go = (year: string) => {
    show(year);
    history.replaceState(null, '', `#${year}`);
  };
  buttons.forEach((button) => button.addEventListener('click', () => go(button.dataset.go!)));
  stage.addEventListener('keydown', (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    const from = buttons.indexOf(document.activeElement as HTMLElement);
    const next = step && from >= 0 ? buttons[from + step] : undefined;
    if (!next) return;
    event.preventDefault();
    next.focus();
    go(next.dataset.go!);
  });
  addEventListener('hashchange', () => show(location.hash.slice(1)));
  show(stage.dataset.years!, false);
  show(location.hash.slice(1), false);
}

/* ---- comparing ---- */
interface Compared {
  name: string;
  image: string;
  values: string[];
}
const table = document.querySelector<HTMLTableElement>('[data-compare]');
if (table) {
  const models: Compared[] = JSON.parse(document.querySelector('[data-models]')!.textContent!);
  const columns = all('[data-column]', table);
  const rows = all<HTMLTableRowElement>('[data-row]', table);

  function show(column: number, name: string) {
    const model = models.find((m) => m.name === name);
    if (!model) return;
    const image = columns[column].querySelector('img')!;
    image.removeAttribute('width');
    image.removeAttribute('height');
    image.src = model.image;
    columns[column].querySelector('[data-model-name]')!.textContent = name;
    columns[column].querySelector('select')!.value = name;
    for (const row of rows) row.querySelectorAll('td')[column].textContent = model.values[Number(row.dataset.row)];
  }

  columns.forEach((column, i) => {
    const select = column.querySelector('select')!;
    select.addEventListener('change', () => show(i, select.value));
  });
  // simplified or detailed
  const detail = document.querySelector<HTMLElement>('[data-detail]')!;
  detail.addEventListener('click', (event) => {
    const button = (event.target as Element).closest('button');
    if (!button) return;
    press(all('button', detail), button);
    table.dataset.viewNow = button.value;
  });
  // the one you came from stands first
  const from = new URLSearchParams(location.search).get('with');
  if (from) show(0, from);
}

/* ---- one iPhone in the design of three times ---- */
const designs = document.querySelector<HTMLElement>('[data-designs]');
if (designs) {
  const buttons = all('button', designs);
  const pictures = all('[data-design]', designs);
  let now = 0;
  let timer = 0;
  const show = (index: number) => {
    now = index;
    press(buttons, buttons[index]);
    pictures.forEach((picture, i) => picture.classList.toggle('shown', i === index));
  };
  const stop = () => clearInterval(timer);
  // it changes by itself while you see it, until you choose one
  const seen = new IntersectionObserver(([{ isIntersecting }]) => {
    stop();
    if (isIntersecting) timer = window.setInterval(() => motionIsOn() && show((now + 1) % pictures.length), 2600);
  });
  seen.observe(designs);
  buttons.forEach((button, i) =>
    button.addEventListener('click', () => {
      seen.disconnect();
      stop();
      show(i);
    }),
  );
  show(0);
}

startMenus();
startSettings(() => {});
document.documentElement.dataset.live = live.possible ? 'yes' : 'no';
// the stage of a 3D history starts its own (years3d.ts)
startLiveProducts(() => (document.documentElement.dataset.live = 'no'), "[data-live='model'], [data-live^='duo']");
startSmoothScroll();
