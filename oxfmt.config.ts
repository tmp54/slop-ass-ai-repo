import { defineConfig } from 'oxfmt'

export default defineConfig({
  printWidth: 120,
  semi: false,
  singleQuote: true,
  sortImports: true,
  sortPackageJson: true,
  htmlWhitespaceSensitivity: 'ignore',
  ignorePatterns: ['.agents/**', '.claude/**', 'backend/app/ai/prompts/**'],
})
