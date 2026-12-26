import { existsSync, readdirSync, readFileSync } from 'node:fs';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'astro/config';

// Pictures that only the owner may see, on this computer: they stay outside this folder,
// and only `npm run dev` shows them. A build never has them
const privatePictures = {
  name: 'private-pictures',
  apply: 'serve',
  configureServer(server) {
    const folder = new URL('../apple-drafts/private/', import.meta.url);
    const types = { webp: 'image/webp', svg: 'image/svg+xml' };
    server.middlewares.use('/private/', (request, response, next) => {
      const name = request.url.slice(1).split('?')[0];
      const type = types[name.split('.').pop()];
      if (!type || !existsSync(folder) || !readdirSync(folder).includes(name)) return next();
      response.setHeader('Content-Type', type);
      response.end(readFileSync(new URL(name, folder)));
    });
  },
};

// one page, built once
export default defineConfig({
  output: 'static',
  build: { assets: 'assets' },
  devToolbar: { enabled: false },
  // only for the menus and buttons of shadcn (src/components/ui)
  integrations: [react()],
  vite: { plugins: [privatePictures, tailwindcss()] },
});
