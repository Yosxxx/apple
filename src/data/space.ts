// The empty space around the product in a picture, measured while the site is built
import sharp from 'sharp';

const known = new Map<string, Promise<Space>>();
interface Space {
  /** how much bigger the product becomes without that space */
  zoom: number;
  shape: number;
  /** what brings the product to the middle, in percent of the picture */
  x: number;
  y: number;
}
/** key: of a picture in assets/products, or with a folder of its own, like main-page/airtag */
export function spaceOf(key: string) {
  if (!known.has(key)) known.set(key, measure(key));
  return known.get(key)!;
}

async function measure(key: string): Promise<Space> {
  const file = sharp(`src/assets/${key.startsWith('main-page/') ? key : `products/${key}`}.webp`).ensureAlpha().extractChannel(3).raw();
  const { data, info } = await file.toBuffer({ resolveWithObject: true });
  const { width, height } = info;
  let [left, top, right, bottom] = [width, height, 0, 0];
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++)
      if (data[y * width + x] > 16) {
        left = Math.min(left, x);
        right = Math.max(right, x + 1);
        top = Math.min(top, y);
        bottom = Math.max(bottom, y + 1);
      }
  // the same little air as around the model (AIR in scripts/three/product.ts)
  const zoom = Math.min(width / (right - left), height / (bottom - top)) / 1.02;
  return { zoom, shape: width / height, x: (0.5 - (left + right) / 2 / width) * 100, y: (0.5 - (top + bottom) / 2 / height) * 100 };
}
