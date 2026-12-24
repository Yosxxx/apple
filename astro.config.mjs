import { defineConfig } from 'astro/config';

// one page, built once
export default defineConfig({
  output: 'static',
  build: { assets: 'assets' },
  devToolbar: { enabled: false },
});
