import { defineConfig } from 'oxfmt'

export default defineConfig({
  printWidth: 120,
  semi: false,
  singleQuote: true,
  // The frontend's tsconfig path aliases, which would otherwise sort as npm scopes
  sortImports: { internalPattern: ['@api/', '@components/', '@composables/', '@stores/', '@tests/', '@views/'] },
  sortPackageJson: true,
  htmlWhitespaceSensitivity: 'ignore',
  ignorePatterns: ['.agents/**', '.claude/**', 'backend/app/ai/prompts/**'],
})
