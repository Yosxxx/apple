// Nothing here moves when a page opens (the owner's choice): only the main page has movements.
// What the pages of the products do: the phone menu, the switches, the choices above a list,
// comparing, and the iPhone that changes its design.
import { motionIsOn } from './page';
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
// the stage of a history starts its own (history.ts, years3d.ts)
startLiveProducts(() => (document.documentElement.dataset.live = 'no'), "[data-live='model'], [data-live^='duo']");
startSmoothScroll();
