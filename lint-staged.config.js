export default {
  // A commit that stages only generated client files leaves oxlint nothing to lint after its ignores
  '*.{js,mjs,cjs,ts,mts,cts,vue}': 'oxlint --disable-nested-config --no-error-on-unmatched-pattern --fix',
  '*': 'oxfmt --no-error-on-unmatched-pattern',
  '*.py': [
    'uv run --directory backend ruff check --fix',
    'uv run --directory backend ruff format',
    () => 'just --justfile backend/justfile typecheck',
  ],
  'frontend/**/*.{ts,mts,cts,vue}': () => 'pnpm --dir frontend typecheck',
}
