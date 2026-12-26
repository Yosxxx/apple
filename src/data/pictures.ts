import { existsSync } from 'node:fs';
import type { ImageMetadata } from 'astro';
import { getImage } from 'astro:assets';

// the pictures of the main page and the history, by their name: picture('main-page/iphone-back')
const files = import.meta.glob<{ default: ImageMetadata }>('../assets/{main-page,stage,pose}/*.webp', { eager: true });

export function picture(name: string): ImageMetadata {
  const file = files[`../assets/${name}.webp`];
  if (!file) throw new Error(`There is no picture src/assets/${name}.webp`);
  return file.default;
}

/** 2023 on the owner's computer only, never in a build (astro.config.mjs): the owner's own scene, and the phones in it */
function privateFile(name: string) {
  const file = { 'stage/2023-wide': '2023-wide', 'stage/2023-tall': '2023-tall', 'pose/2023': '2023-pose', 'pose/2023-phone': '2023-pose-phone' }[name];
  return import.meta.env.DEV && file && existsSync(`../apple-drafts/private/${file}.webp`) ? `/private/${file}.webp` : undefined;
}

/** the same picture in several widths, for `srcset` */
export async function pictureSet(name: string, widths: number[]) {
  const own = privateFile(name);
  if (own) return own;
  const image = await getImage({ src: picture(name), widths, format: 'webp' });
  return image.srcSet.attribute;
}

/** one file in high quality, for a phone that stands in front of its stage */
export async function pictureFile(name: string) {
  const own = privateFile(name);
  if (own) return own;
  const image = await getImage({ src: picture(name), format: 'webp', quality: 90 });
  return image.src;
}
