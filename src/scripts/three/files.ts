// Where the 3D models, their screens and their colours are. Every page takes them from here, so a product looks the same everywhere.
import duo from '../../live/colours/duo.json';
import iphone from '../../live/colours/iphone.json';
import list from '../../live/models.json';

const models = import.meta.glob<string>('../../live/models/*/*.glb', { eager: true, query: '?url', import: 'default' });
const screens = import.meta.glob<string>('../../live/screens/**/*.webp', { eager: true, query: '?url', import: 'default' });

export interface About {
  file: string;
  /** the picture on each lit screen, by the name of its material */
  screens: Record<string, string>;
}
/** a product by its id, like 2026 for the iPhone 18 Pro, or airpods-pro-3 */
export const aboutModel = (id: string) => (list as unknown as Record<string, About>)[id];
export const modelFile = (id: string) => models[`../../live/models/${aboutModel(id).file}`];
/** a picture of live/screens. `bare`: the wallpapers of the main page, without icons */
export const screenFile = (name: string) => screens[`../../live/screens/${name}`];
export const bareScreen = (name: string) => screenFile(`bare/${name}`);

/** the finishes of the two phones of the main page: a colour for each part, and the wallpapers */
export const FINISHES = { iphone, duo };
