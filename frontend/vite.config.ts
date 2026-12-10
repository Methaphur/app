import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const django = 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [react()],
  // In development Vite serves the app and passes the rest on to Django.
  // In production nginx does this; see docker/nginx.conf.
  server: {
    proxy: { '/api': django, '/admin': django, '/media': django, '/static': django },
  },
});
