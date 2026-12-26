// What the whole page is doing right now. It is written on <html> as data attributes, so the styles can read it too.
export const root = document.documentElement;

export const motionIsOn = () => root.dataset.motion === 'on';
/** the switch "Always play" */
export const replayIsOn = () => root.dataset.replay === 'on';
/** the switch "Smooth scroll" */
export const smoothScrollIsOn = () => root.dataset.smooth === 'on';

/** also a list or a small window of a menu */
export const dialogIsOpen = () => !!document.querySelector('[role=dialog][data-state=open], [data-radix-popper-content-wrapper]');

export const hasModifierKey = (event: KeyboardEvent | WheelEvent) => event.altKey || event.ctrlKey || event.metaKey;

/** the visitor asked the browser to load less */
export const savesData = () => !!(navigator as { connection?: { saveData?: boolean } }).connection?.saveData;

/** calls `changed` when one of these data attributes of <html> changes */
export function watchPage(attributes: string[], changed: () => void) {
  new MutationObserver(changed).observe(root, { attributes: true, attributeFilter: attributes });
}
