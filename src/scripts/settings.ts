// The three switches of the Motion panel. The phone menu has the same ones, so each switch exists twice.
import { motionIsOn, root } from './page';

type Setting = 'motion' | 'replay' | 'smooth';

/** a private window may refuse to remember anything */
function remember(name: Setting, value: string) {
  try {
    localStorage.setItem(name, value);
  } catch {
    // then the choice only lasts until the page closes
  }
}
function remembered(name: Setting) {
  try {
    return localStorage.getItem(name);
  } catch {
    return null;
  }
}

const switchesOf = (name: Setting) => [...document.querySelectorAll<HTMLInputElement>(`[data-setting='${name}']`)];

function set(name: Setting, on: boolean) {
  root.dataset[name] = on ? 'on' : 'off';
  for (const input of switchesOf(name)) input.checked = on;
  // the other two only count while Motion is on
  for (const input of [...switchesOf('replay'), ...switchesOf('smooth')]) input.disabled = !motionIsOn();
}

/** changed: the movements on the page have to be made again */
export function startSettings(changed: () => void) {
  set('motion', motionIsOn()); // already chosen before the first paint, in index.astro
  // the owner's choice: everything is on at first
  set('replay', remembered('replay') !== 'off');
  set('smooth', remembered('smooth') !== 'off');

  for (const name of ['motion', 'replay', 'smooth'] as const) {
    for (const input of switchesOf(name)) {
      input.addEventListener('change', () => {
        set(name, input.checked);
        remember(name, input.checked ? 'on' : 'off');
        if (name !== 'smooth') changed();
      });
    }
  }
}
