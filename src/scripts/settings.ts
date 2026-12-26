// The switches of the Motion panel (components/menus/MotionSwitches.tsx). Each is a data attribute of <html>.
export type Setting = 'motion' | 'replay' | 'smooth' | 'scrollbar';

export const isOn = (name: Setting) => document.documentElement.dataset[name] !== 'off';

const write = (name: Setting, on: boolean) => (document.documentElement.dataset[name] = on ? 'on' : 'off');

function remembered(name: Setting) {
  try {
    return localStorage.getItem(name);
  } catch {
    return null;
  }
}

export function changeSetting(name: Setting, on: boolean) {
  write(name, on);
  try {
    localStorage.setItem(name, on ? 'on' : 'off');
  } catch {
    // a private window may refuse to remember anything: then the choice only lasts until the page closes
  }
  document.dispatchEvent(new CustomEvent('setting', { detail: name }));
}

export function watchSettings(changed: () => void) {
  const observer = new MutationObserver(changed);
  observer.observe(document.documentElement, { attributeFilter: ['data-motion', 'data-replay', 'data-smooth', 'data-scrollbar'] });
  return () => observer.disconnect();
}

/** changed: the movements on the page have to be made again */
export function startSettings(changed: () => void) {
  // Motion is already chosen before the first paint, in the head of the page.
  // the owner's choice: everything is on at first
  write('replay', remembered('replay') !== 'off');
  write('smooth', remembered('smooth') !== 'off');
  write('scrollbar', remembered('scrollbar') !== 'off');
  document.addEventListener('setting', (event) => {
    if (['motion', 'replay'].includes((event as CustomEvent<Setting>).detail)) changed();
  });
}
