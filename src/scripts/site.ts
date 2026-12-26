// Nothing here moves when a page opens (the owner's choice): only the main page has movements.
// What the pages of the products do: the phone menu, the switches, the choices above a list,
// comparing, and the iPhone that changes its design.
import { motionIsOn } from './page';
import './colours';
import { live, startLiveProducts } from './live';
import { startMenus } from './menu';
import { startModel } from './products';
import './scrollbar';
import './stills';
import { startSmoothScroll } from './scroll';
import { startSettings } from './settings';

/** the live models have started. Before that, a new one starts together with the others */
let isRunning = false;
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
  /** its 3D model, and how large it stands */
  model: string;
  frame: { width: number; height: number; space: number };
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
    const old = columns[column].querySelector<HTMLElement>('[data-live]')!;
    if (old.dataset.model !== model.model) {
      // a new place for the new model: the old one goes with its canvas
      const host = document.createElement('div');
      host.className = [...old.classList].filter((name) => !['on', 'steady', 'held'].includes(name)).join(' ');
      for (const { name, value } of [...old.attributes]) if (name.startsWith('data-')) host.setAttribute(name, value);
      Object.assign(host.dataset, { model: model.model, name, space: String(model.frame.space) });
      const place = old.querySelector('img')!.cloneNode() as HTMLImageElement;
      const { width, height } = model.frame;
      place.src = `data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='${width}' height='${height}'/%3E`;
      place.width = width;
      place.height = height;
      host.append(place);
      old.replaceWith(host);
      if (live.possible && isRunning) startModel(host).catch((error) => console.warn('The 3D model could not start.', error));
    }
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
  const phone = designs.querySelector<HTMLElement>('[data-coloured]')!;
  let now = 0;
  let timer = 0;
  const show = (index: number) => {
    now = index;
    press(buttons, buttons[index]);
    phone.dataset.finish = JSON.stringify({ parts: null, screens: { display: buttons[index].dataset.screen } });
    phone.dispatchEvent(new Event('colour'));
  };
  const stop = () => clearInterval(timer);
  // it changes by itself while you see it, until you choose one
  const seen = new IntersectionObserver(([{ isIntersecting }]) => {
    stop();
    if (isIntersecting) timer = window.setInterval(() => motionIsOn() && show((now + 1) % buttons.length), 2600);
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
isRunning = true;
startSmoothScroll();
