// The menu on a phone. The main page has two: its own, and the one of the iPhone history.
export function startMenus() {
  const menus = [...document.querySelectorAll<HTMLDialogElement>('[data-menu]')];
  const openers = document.querySelectorAll('[data-menu-open]');
  menus.forEach((menu, i) => {
    openers[i].addEventListener('click', () => menu.showModal());
    menu.addEventListener('click', (event) => {
      if ((event.target as Element).closest('a, [data-menu-close]')) menu.close();
    });
  });
  matchMedia('(min-width: 900px)').addEventListener('change', () => menus.forEach((menu) => menu.close()));
}
