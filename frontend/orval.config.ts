import { defineConfig } from 'orval'

// Generates vue-query hooks from the backend spec. Runs on `pnpm install` (prepare) and from `just openapi`.
export default defineConfig({
  api: {
    input: '../backend/openapi.json',
    output: {
      mode: 'split',
      target: 'src/api/generated/handoff.ts',
      client: 'vue-query',
      httpClient: 'fetch',
      override: {
        mutator: { path: 'src/api/client.ts', name: 'request' },
        fetch: { includeHttpResponseReturnType: false },
      },
    },
    hooks: { afterAllFilesWrite: 'oxfmt' },
  },
})
