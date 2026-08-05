/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import { configDefaults } from 'vitest/config'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: true,
    testTimeout: 15000,
    // e2e/ são specs do Playwright (rodam com `npm run test:e2e`, contra o
    // backend real) — sem isso o Vitest tenta rodá-las com seu próprio
    // runner e quebra, já que usam a API do @playwright/test.
    exclude: [...configDefaults.exclude, 'e2e/**'],
  },
})
