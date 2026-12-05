import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.spec.ts'],
    css: false,
    server: {
      deps: {
        // zod's ESM entry re-exports ``z`` as a namespace object; some runtimes
        // (bun, used locally where node is unavailable) drop it. Inlining lets
        // Vite transform the package itself so ``import { z } from 'zod'`` works.
        inline: ['zod'],
      },
    },
  },
})
