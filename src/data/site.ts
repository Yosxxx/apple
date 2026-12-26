// Everything the pages say and show about the products. The data and the pictures come from apple-drafts/site_data.py:
// change them there, not here.
import type { ImageMetadata } from 'astro';
import data from './ecosystem.json';

export interface Words {
  name: string;
  text: string;
}
export interface Shown extends Words {
  image: string;
}
export interface Model {
  id: string;
  name: string;
  info: string;
  image: string;
  /** only the iPhones have a picture of the back */
  back?: string;
  tag: string;
  facts: Record<string, string>;
  colours?: { name: string; hex: string; parts: Record<string, string> | null; screens?: Record<string, string> }[];
  /** what tells it from others with the same name: the chip of a MacBook */
  series?: string;
  under?: string;
  line?: string;
  versus?: string;
  changed?: string[][];
  source?: string;
}
export interface Year {
  year: string;
  models: Model[];
  /** the four below: only for iPhone, where every year has a page of its own */
  title?: string;
  line?: string;
  news?: Words[];
  source?: string;
}
export interface Change {
  year: string;
  name: string;
  old: string;
  new: string;
  note: string;
  tags: string[];
  image: string;
  /** a scene from Blender with the phones in it, and its moving version */
  film?: string;
  loop?: string;
}
export interface Family {
  name: string;
  plural: string;
  first: string;
  menu: string[];
  chips: string[];
  filters: string[];
  hero: Shown | null;
  cards: Shown[];
  news: Words[];
  /** the title above the news, and the words below it */
  newsTitle: string[];
  story: string[] | null;
  years: Year[];
  history: Change[];
  stage: { title: string; start: string };
  compare: {
    models: { name: string; image: string; /** one for each row of the groups, in their order */ values: string[] }[];
    /** simple: this row is in the simplified view too */
    groups: { name: string; rows: { name: string; simple: boolean }[] }[];
    source: string;
  } | null;
}
export type FamilyId = 'iphone' | 'macbook' | 'airpods' | 'airtag' | 'ipod';

export const families = Object.fromEntries(
  (['iphone', 'macbook', 'airpods', 'airtag', 'ipod'] as const).map((id) => [id, data[id] as unknown as Family]),
) as Record<FamilyId, Family>;
export const { ios, eras, designs } = data;

/** the menu at the top of every page */
export const PRODUCTS = [
  { name: 'MacBook', to: '/macbook/' },
  { name: 'iPhone', to: '/iphone/' },
  { name: 'AirPods', to: '/airpods/' },
  { name: 'AirTag', to: '/airtag/' },
  { name: 'iPod', to: '/ipod/' },
];

/** the address of a page of one product */
export function pageOf(id: FamilyId, page: string) {
  if (page === 'Overview') return `/${id}/`;
  if (page === 'All models') return `/${id}/models/`;
  return `/${id}/${page.toLowerCase()}/`;
}

/** an iPhone is on the page of its year, every other product has a page of its own */
export const modelPage = (id: FamilyId, model: Model, year: string) =>
  id === 'iphone' ? `/iphone/${year}/` : `/${id}/${model.id}/`;

/** "MacBook Pro" is the name of many models: with its chip you know which one */
export const fullName = (model: Model) => (model.series ? `${model.name} ${model.series}` : model.name);
/** size, chip and year in one line */
export const describe = (model: Model, year: string) => (model.info.includes(year) ? model.info : `${model.info} · ${year}`);

export function findModel(id: FamilyId, name: string) {
  for (const year of families[id].years) {
    const model = year.models.find((m) => m.name === name);
    if (model) return { model, to: modelPage(id, model, year.year) };
  }
  throw new Error(`There is no ${id} with the name ${name}`);
}

const files = import.meta.glob<{ default: ImageMetadata }>('../assets/products/**/*.webp', { eager: true });
export function pictureOf(key: string) {
  const file = files[`../assets/products/${key}.webp`];
  if (!file) throw new Error(`The picture ${key} is missing. Run apple-drafts/site_data.py`);
  return file.default;
}
