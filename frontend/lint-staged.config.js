export default {
  // A commit that stages only generated client files leaves oxlint nothing to lint after its ignores
  '*.{js,mjs,cjs,ts,mts,cts,vue}': 'oxlint --no-error-on-unmatched-pattern --fix',
  '*': 'oxfmt --no-error-on-unmatched-pattern',
  '*.{ts,mts,cts,vue}': () => 'pnpm typecheck',
}
