import { defineConfig } from 'oxlint'

import config from '../oxlint.config.ts'

export default defineConfig({
  ...config,
  // Only here, not in the root config: the root lints just its own config files, which have no tsconfig
  options: { ...config.options, typeAware: true },
})
