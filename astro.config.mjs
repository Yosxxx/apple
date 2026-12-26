import { existsSync, readFileSync } from 'node:fs';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'astro/config';

// Pictures that only the owner may see, on this computer: they stay outside this folder,
// and only `npm run dev` shows them. A build never has them
const privatePictures = {
  name: 'private-pictures',
  apply: 'serve',
  configureServer(server) {
    for (const [name, type] of [['2023.webp', 'image/webp'], ['favicon.svg', 'image/svg+xml']]) {
      server.middlewares.use(`/private/${name}`, (_request, response, next) => {
        const file = new URL(`../apple-drafts/private/${name}`, import.meta.url);
        if (!existsSync(file)) return next();
        response.setHeader('Content-Type', type);
        response.end(readFileSync(file));
      });
    }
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
