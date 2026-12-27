// The live 3D models: can this browser show them, and loading each one just before you reach it.
import { savesData } from './page';

/** simple: there is no graphics chip, so the processor has to draw */
export const live = { possible: false, simple: false };
checkGraphics();

function checkGraphics() {
  if (savesData()) return;
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return;

  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const chip = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  live.simple = /swiftshader|basic render|llvmpipe|software/i.test(chip);
  live.possible = true;
  gl.getExtension('WEBGL_lose_context')?.loseContext();
}

/** how far the scroll has moved a product: 0 is the start of its way, 1 is how it stands in the design */
export const scrolled = { lens: 1, airpods: 1 };
export type ScrolledProduct = keyof typeof scrolled;

export function resetScrolled() {
  scrolled.lens = 1;
  scrolled.airpods = 1;
}

/** asks one live product for a new picture, by its name. Every product adds itself when it starts */
export const redraw: Record<string, () => void> = {};

type StartProduct = (host: HTMLElement) => Promise<void>;
const PRODUCTS: Record<string, () => Promise<StartProduct>> = {
  macbook: async () => (await import('./three/macbook')).start,
  keyboard: async () => (await import('./three/keyboard')).start,
  iphone: async () => (await import('./three/iphone')).start,
  'iphone-front': async () => (await import('./three/iphone')).startFront,
  lens: async () => (await import('./three/lenses')).start,
  'duo-closed': async () => (await import('./three/duo')).startClosed,
  duo: async () => (await import('./three/duo')).start,
  airpods: async () => (await import('./three/airpods')).start,
  model: async () => (await import('./products')).startModel,
};

/** load each live model once its part is about a screen away. Any trouble: the pictures simply stay */
export function startLiveProducts(failed: () => void, which = 'main [data-live]') {
  if (!live.possible) return;

  async function startProduct(host: HTMLElement) {
    const name = host.dataset.live!;
    try {
      const start = await PRODUCTS[name]();
      await start(host);
    } catch (error) {
      console.warn(`The live ${name} could not start, so its pictures stay.`, error);
      if (!live.possible) return;
      live.possible = false;
      failed();
    }
  }

  const nearby = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue;
        nearby.unobserve(target);
        startProduct(target as HTMLElement);
      }
    },
    { rootMargin: '150% 0px' },
  );
  // a product without a picture may not leave a hole: the first one starts at once, the others when they come near
  const bare = [...document.querySelectorAll<HTMLElement>(which)].filter((host) => host.matches('[data-bare]'));
  for (const host of bare) {
    if (host.matches('[data-first]')) startProduct(host);
    else nearby.observe(host);
  }

  const watchProducts = () => document.querySelectorAll<HTMLElement>(which).forEach((host) => {
      if (!bare.includes(host)) nearby.observe(host);
    });

  // first the words and pictures, then the models
  if (document.readyState === 'complete') watchProducts();
  else addEventListener('load', watchProducts);
}
