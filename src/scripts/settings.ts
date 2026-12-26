// The switches of the Motion panel (components/menus/Switches.astro). Each is a data attribute of <html>.
export type Setting = 'motion' | 'replay' | 'smooth' | 'scrollbar';

const isOn = (name: Setting) => document.documentElement.dataset[name] !== 'off';

const write = (name: Setting, on: boolean) => (document.documentElement.dataset[name] = on ? 'on' : 'off');

function remembered(name: Setting) {
  try {
    return localStorage.getItem(name);
  } catch {
    return null;
  }
}

function changeSetting(name: Setting, on: boolean) {
  write(name, on);
  try {
    localStorage.setItem(name, on ? 'on' : 'off');
  } catch {
    // a private window may refuse to remember anything: then the choice only lasts until the page closes
  }
}

const switches = () => document.querySelectorAll<HTMLInputElement>('[data-setting]');

/** every switch exists twice, in the menu bar and in the phone menu: all of them show how it is now */
function showSwitches() {
  for (const input of switches()) {
    const name = input.dataset.setting as Setting;
    input.checked = isOn(name);
    // these two only count while Motion is on
    input.disabled = (name === 'replay' || name === 'smooth') && !isOn('motion');
  }
}

/** changed: the movements on the page have to be made again */
export function startSettings(changed: () => void) {
  // Motion is already chosen before the first paint, in the head of the page.
  // the owner's choice: everything is on at first
  write('replay', remembered('replay') !== 'off');
  write('smooth', remembered('smooth') !== 'off');
  write('scrollbar', remembered('scrollbar') !== 'off');
  showSwitches();
  for (const input of switches()) {
    input.addEventListener('change', () => {
      const name = input.dataset.setting as Setting;
      changeSetting(name, input.checked);
      showSwitches();
      if (name === 'motion' || name === 'replay') changed();
    });
  }
}
