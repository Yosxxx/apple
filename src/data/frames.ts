// How large every product stands in its place on a page: [width, height, how much smaller than that place it is].
// The numbers are in frames.json. Those of one family have the same scale, so a taller iPhone is also taller here. A new product without numbers stands like the others of its family
import known from './frames.json';

const LIKE: Record<string, string> = {
  iphone: 'iphone/2026',
  macbook: 'macbook/macbook-pro-14',
  airpods: 'airpods/airpods-pro-3',
  airtag: 'airtag/airtag-2',
  ipod: 'ipod/ipod-touch-7',
};

/** key: of a product, like iphone/2019, or of one on the main page, like main-page/duo-back */
export function frameOf(key: string) {
  const all = known as unknown as Record<string, [number, number, number]>;
  const [width, height, space] = all[key] ?? all[LIKE[key.split('/')[0]]];
  return { width, height, space };
}
