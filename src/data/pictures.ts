import { existsSync } from 'node:fs';
import type { ImageMetadata } from 'astro';
import { getImage } from 'astro:assets';

// the pictures of the main page and the history, by their name: picture('stage/2019-wide')
const files = import.meta.glob<{ default: ImageMetadata }>('../assets/{main-page,stage}/*.webp', { eager: true });

export function picture(name: string): ImageMetadata {
  const file = files[`../assets/${name}.webp`];
  if (!file) throw new Error(`There is no picture src/assets/${name}.webp`);
  return file.default;
}

/** 2023 on the owner's computer only, never in a build (astro.config.mjs): the owner's own scene */
function privateFile(name: string) {
  const file = { 'stage/2023-wide': '2023-wide', 'stage/2023-tall': '2023-tall' }[name];
  return import.meta.env.DEV && file && existsSync(`../apple-drafts/private/${file}.webp`) ? `/private/${file}.webp` : undefined;
}

/** the same picture in several widths, for `srcset` */
export async function pictureSet(name: string, widths: number[]) {
  const own = privateFile(name);
  if (own) return own;
  const image = await getImage({ src: picture(name), widths, format: 'webp' });
  return image.srcSet.attribute;
}
