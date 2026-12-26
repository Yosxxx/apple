// A product with a 3D model from live/products that you turn by hand: on the overview and details pages, and on the main page.
// It takes the colour that is chosen in the same [data-coloured] part of the page
import type { Parts } from './three/product';

export async function startModel(host: HTMLElement) {
  const { model, family, name, space } = host.dataset;
  const { startProduct } = await import('./three/product');
  const product = await startProduct(host, model!, family!, name!, Number(space));
  const part = host.closest<HTMLElement>('[data-coloured]');
  if (!part) return;
  const paint = () => product.paint(JSON.parse(part.dataset.parts || 'null') as Parts | null);
  paint();
  part.addEventListener('colour', paint);
}
