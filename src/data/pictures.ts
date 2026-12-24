import type { ImageMetadata } from 'astro';
import { getImage } from 'astro:assets';

// every picture in src/assets, by its name: picture('product/iphone-back')
const files = import.meta.glob<{ default: ImageMetadata }>('../assets/**/*.webp', { eager: true });

export function picture(name: string): ImageMetadata {
  const file = files[`../assets/${name}.webp`];
  if (!file) throw new Error(`There is no picture src/assets/${name}.webp`);
  return file.default;
}

/** the same picture in several widths, for `srcset` */
export async function pictureSet(name: string, widths: number[]) {
  const image = await getImage({ src: picture(name), widths, format: 'webp' });
  return image.srcSet.attribute;
}

/** one file in high quality, for a phone that stands in front of its stage */
export async function pictureFile(name: string) {
  const image = await getImage({ src: picture(name), format: 'webp', quality: 90 });
  return image.src;
}
