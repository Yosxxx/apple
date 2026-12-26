// A product with a 3D model from assets/models that you turn by hand: on the overview and details pages, and on the main page.
// It takes the colour that is chosen in the same [data-coloured] part of the page, with the wallpaper that belongs to it
import type { Finish } from './three/product';

const ITS_OWN: Finish = { parts: null };

export async function startModel(host: HTMLElement) {
  const { model, family, name, space, back } = host.dataset;
  const part = host.closest<HTMLElement>('[data-coloured]');
  if (model === 'duo-2026') return startDuo(host, part);
  const { startProduct } = await import('./three/product');
  const product = await startProduct(host, model!, family!, name!, { space: Number(space), back: back !== undefined });
  if (!part) return;
  const paint = () => product.paint(part.dataset.finish ? JSON.parse(part.dataset.finish) : ITS_OWN);
  if (part.dataset.finish) await paint();
  part.addEventListener('colour', paint);
}

/** the iPhone Duo folds, as on the main page */
async function startDuo(host: HTMLElement, part: HTMLElement | null) {
  const { startWithIcons } = await import('./three/duo');
  /** Star White is the colour that the model has itself */
  const finish = () => Number(!!part?.dataset.finish && JSON.parse(part.dataset.finish).parts !== null);
  const changeTo = await startWithIcons(host, finish());
  part?.addEventListener('colour', () => changeTo(finish()));
}
