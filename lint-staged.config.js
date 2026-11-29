export default {
  '*.{js,mjs,cjs,ts,mts,cts,vue}': 'oxlint --disable-nested-config --fix',
  '*': 'oxfmt --no-error-on-unmatched-pattern',
  '*.py': [
    'uv run --directory backend ruff check --fix',
    'uv run --directory backend ruff format',
    () => 'uv run --directory backend ty check',
  ],
}
