import { existsSync, readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';

// Pictures that only the owner may see, on this computer: they stay outside this folder,
// and only `npm run dev` shows them. A build never has them
const privatePictures = {
  name: 'private-pictures',
  apply: 'serve',
  configureServer(server) {
    server.middlewares.use('/private/2023.webp', (_request, response, next) => {
      const file = new URL('../apple-drafts/private/2023.webp', import.meta.url);
      if (!existsSync(file)) return next();
      response.setHeader('Content-Type', 'image/webp');
      response.end(readFileSync(file));
    });
  },
};

// one page, built once
export default defineConfig({
  output: 'static',
  build: { assets: 'assets' },
  devToolbar: { enabled: false },
  vite: { plugins: [privatePictures] },
});
