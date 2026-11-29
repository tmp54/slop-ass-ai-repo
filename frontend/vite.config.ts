import vue from '@vitejs/plugin-vue'
/// <reference types="vitest/config" />
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  server: { port: 5173, strictPort: true },
  test: { environment: 'jsdom', globals: true },
})
