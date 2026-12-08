import { defineConfig } from 'oxfmt'
import type { OxfmtConfig } from 'oxfmt'

import root from '../oxfmt.config.ts'

const config: OxfmtConfig = root

export default defineConfig({
  ...config,
  sortTailwindcss: {
    stylesheet: 'src/styles/main.css',
    functions: ['cn', 'cva'],
  },
})
