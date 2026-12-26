// Where the 3D models, their screens and their colours are. Every page takes them from here, so a product looks the same everywhere.
import duo from '../../assets/colours/duo.json';
import iphone from '../../assets/colours/iphone.json';
import list from '../../assets/models.json';

const models = import.meta.glob<string>('../../assets/models/*/*.glb', { eager: true, query: '?url', import: 'default' });
const screens = import.meta.glob<string>('../../assets/screens/**/*.webp', { eager: true, query: '?url', import: 'default' });

export interface About {
  file: string;
  /** the picture on each lit screen, by the name of its material */
  screens: Record<string, string>;
}
/** a product by its id, like 2026 for the iPhone 18 Pro, or airpods-pro-3 */
export const aboutModel = (id: string) => (list as unknown as Record<string, About>)[id];
export const modelFile = (id: string) => models[`../../assets/models/${aboutModel(id).file}`];
/** a picture of assets/screens. Each iPhone has a folder with a picture for each colour. `without-icons` has the wallpapers of the main page */
export const screenFile = (name: string) => screens[`../../assets/screens/${name}`];

/** the finishes of the two phones of the main page: a colour for each part, and the wallpapers */
export const FINISHES = { iphone, duo };
