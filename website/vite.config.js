import { defineConfig } from 'vite';
import { resolve } from 'node:path';

const page = name => resolve(process.cwd(), name);

export default defineConfig({
  server: { host: '0.0.0.0', allowedHosts: true },
  preview: { host: '0.0.0.0', allowedHosts: true },
  build: {
    target: 'es2020',
    rollupOptions: {
      input: {
        main: page('index.html'),
        features: page('features.html'),
        security: page('security.html'),
        download: page('download.html'),
        privacy: page('privacy.html'),
        terms: page('terms.html'),
        404: page('404.html'),
      },
    },
  },
});
