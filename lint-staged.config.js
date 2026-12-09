// frontend/ has its own lint-staged.config.js; lint-staged hands each staged file to the closest config
export default {
  '*.{js,mjs,cjs,ts,mts,cts}': 'oxlint --disable-nested-config --fix',
  '*': 'oxfmt --no-error-on-unmatched-pattern',
  '.github/workflows/*.{yml,yaml}': 'jactionlint',
  'backend/**/*.py': [
    'uv run --directory backend ruff check --fix',
    'uv run --directory backend ruff format',
    () => 'just --justfile backend/justfile typecheck',
  ],
  'packages/handoff-ai/**/*.py': [
    'uv run --directory packages/handoff-ai ruff check --fix',
    'uv run --directory packages/handoff-ai ruff format',
    () => 'just --justfile packages/handoff-ai/justfile typecheck',
  ],
}
