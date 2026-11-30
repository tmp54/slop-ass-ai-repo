# session-004: Rebuild the frontend UI with shadcn-vue

- **Date:** 2026-12-01
- **Tool and model:** Claude Code, `claude-opus-5-5`
- **Related change:** uncommitted, on branch `frontend-types`
- **Led to:** D-013 (D-014 was written, then removed in Prompt 9)
- **Background:** The frontend was styled by hand-written global CSS. Before the session, the author installed the `shadcn-vue` skill and ran `shadcn-vue init` (`reka-vega` style, `lucide` icons, Geist and Bricolage Grotesque fonts).
- **Source:** Written by Claude at the end of the session, at the author's request.

## Prompt 1: rewrite the frontend with shadcn-vue components

**Author's prompt (summary):** shadcn is initialised; rewrite the frontend so it uses shadcn-vue components, and manage them with the shadcn-vue CLI.

**What Claude did**

- **Init gaps:** found that `@tailwindcss/vite` was installed but not registered in `vite.config.ts`, so no Tailwind CSS would have been generated, and that `--font-sans` named `Geist Variable` while the Google Fonts import serves `Geist`. Fixed both.
- **Aliases:** `init` had added shadcn's default `@/*` alias. Claude pointed `components.json` at the house aliases instead (`@components/ui`, and a new `@lib` for `@lib/utils`), removed `@/*` from `tsconfig.json`, and added `@lib/` to oxfmt's `sortImports.internalPattern`. Before relying on the new `cn` dependency, Claude checked that the package comes from the `shadcn-ui/cn` repository.
- **Components:** added `button card badge alert input textarea field separator spinner empty item collapsible` with the CLI, which also pulled in `label` and `@vueuse/core`, and read the generated files before using them.
- **Rewrite:** `App.vue`, the 9 components and the 4 views. All `data-test` hooks and element ids that tests rely on were kept. `CardTitle` renders a `div`, so each title wraps a real `<h2>`, and panels keep their landmarks through `role="region"` and `aria-labelledby`. `Card` has no `as-child`, so forms wrap the `Card`. `FieldError` renders whenever it gets slot content, so it is rendered only when there is an error. The gaps and misunderstandings `Alert`s use `role="note"` instead of the component's built-in `role="alert"`.
- **Test change:** `SenderActions.test.ts` checked for a `section` that no longer exists. It now checks `[data-slot=card]`.
- **Lint and format:** oxlint failed `curly` in the CLI's `FieldError.vue`. Claude recommended treating `src/components/ui/` like orval's output and leaving it out of oxlint and oxfmt, so it stays identical to the registry and `shadcn-vue diff` shows only real changes. Claude made that change, and the author kept it.
- **Author's concurrent edits:** while Claude worked, the author started adding `oxlint-tailwindcss` to `frontend/oxlint.config.ts` and `sortTailwindcss` to `oxfmt.config.ts`. Claude left those files alone, reported a `no-unsafe-assignment` error from the new config, and pointed out that its `entryPoint` named `src/styles.css`.
- **Docs:** `AGENTS.md` now describes the CLI workflow, the `components/ui/` ignore and the new alias.

**Verification (run by Claude):** `vue-tsc`, tests (30 passed, 1 skipped), oxfmt and `vite build` passed, and the build emitted 40 kB of Tailwind CSS. oxlint failed only on the author's in-progress config.

## Prompt 2: move `cn` into `src/utils/`, and should the utilities be split?

**Author's prompt (summary):** The author had moved `src/utils.ts` to `src/utils/utils.ts`. Move shadcn's `cn` there too, update the code that uses them, and say whether the utilities should be split into several files.

**What Claude did**

- Found that the registry's components import `cn` from the `cn` package directly, so moving it only moves the re-export file and the `utils` path in `components.json`, which the CLI uses for third-party registry items. No file in `components/ui/` changed.
- Recommended splitting by concern, without a barrel file, and implemented that without waiting for the author's answer: `cn.ts` (moved from `src/lib/utils.ts`, and `src/lib/` deleted), `state.ts` (the handoff-state labels) and `text.ts` (string helpers).
- Replaced `@lib/*` with `@utils/*` in `tsconfig.json`, oxfmt and `components.json` (`utils: @utils/cn`, `lib: @utils`), and rewrote the 8 relative `'../utils'` imports to aliased per-file imports. Updated `AGENTS.md`.
- Found that oxlint now flagged an unused disable directive in `src/api/client.ts`. The cause was the author's new `rules` block in `frontend/oxlint.config.ts`, which replaced the root config's rules instead of merging them. Claude reported it.

**Verification (run by Claude):** `shadcn-vue info` resolved `utils` and `lib` to `src/utils/`. `vue-tsc`, tests (30 passed, 1 skipped), oxfmt and `vite build` passed.

## Prompt 3: `fmtTime` into `date.ts`, as `YYYY-MM-DD HH:mm:ss`

**Author's prompt (summary):** Move `fmtTime` into `date.ts`, and show every date-time in the app as `YYYY-MM-DD HH:mm:ss`. The author interrupted Claude's first step to add: also rename it to a fitting name.

**What Claude did**

- Wrote `formatDateTime` in `src/utils/date.ts`. It zero-pads the local date fields by hand rather than using `toLocaleString`, so the output is the same in every browser and locale. Updated the 5 files that used `fmtTime`.
- Added `src/utils/__tests__/date.test.ts`. Its input is built from local date fields, so it passes in any timezone.
- Pointed out that times stay in the viewer's local timezone and that nothing on screen says which timezone.

**Verification (run by Claude):** `vue-tsc`, tests (31 passed, 1 skipped) and oxfmt passed.

## Prompt 4: TS2339 on `settings` in `frontend/oxlint.config.ts`

**Author's prompt (summary):** The editor reports that `settings` doesn't exist on the imported root config. The author expects the file to have no errors.

**What Claude did**

- Found the cause in oxlint's types: `defineConfig<T>(config: T): T` returns the literal type it was given, and the root config never sets `settings`. Claude widened the import to `OxlintConfig` once, which also removed the earlier `no-unsafe-assignment` error and the `satisfies` workaround.
- Merged the root's `rules` into the new `rules` block, and changed `entryPoint` to `src/style.css`.
- Lint then reported nothing at all, which looked suspicious for a new plugin, so Claude probed it with throwaway files. Bad classes in a `.vue` template got no diagnostics. The same classes in a `cn()` call in a `.ts` file did. oxlint only lints the `<script>` block of `.vue` files, so the plugin never sees template classes. Claude reported this and named ESLint with `eslint-plugin-vue` as the way to lint templates.

**Verification (run by Claude):** `tsc` on the config file alone passed, and `pnpm lint` in `frontend/` exited 0 with no diagnostics. The probe files were deleted.

## Prompt 5: write the decisions, including the template gap

**Author's prompt (summary):** Record decisions for these changes, and mention that oxlint-tailwindcss doesn't lint templates.

**What Claude did**

- Checked where the frontend lint config applies. CI's lint job and the pre-commit hook both lint from the root with `--disable-nested-config`, so they never load `frontend/oxlint.config.ts`, and the Tailwind rules run only through `pnpm lint` in `frontend/` and in editors. Claude reported this and left CI unchanged.
- Wrote D-013 (shadcn-vue and Tailwind) and D-014 (Tailwind class linting). The options in both entries are Claude's reconstruction, because the author chose shadcn-vue and the plugin before the session, and D-014's **Why** is Claude's guess at the author's reasoning. Claude asked the author to review both.
- Left the date format out of `DECISIONS.md`, because it meets none of the criteria in `AI_GUIDELINES.md`, and folded the utils split into D-013.

## Prompt 6: this log

Claude wrote this log and linked it from D-013 and D-014.

## Prompt 7: update the docs after the author's oxfmt changes

**Author's prompt (summary):** The author changed the oxfmt and oxlint configs; update the docs changed earlier in the session.

**What Claude did**

- Found that only oxfmt had changed. The oxlint configs matched Prompt 4, apart from the removed comment. The root oxfmt config now sorts classes in `cn`/`cva` calls too, and `frontend/oxfmt.config.ts` extends the root config with `stylesheet: 'src/style.css'` instead of re-exporting it.
- Found that 6 `.vue` files had been formatted before the stylesheet was set. With the theme loaded, oxfmt sorts theme classes such as `bg-background` and `text-muted-foreground` differently, so `pnpm format` failed in both `frontend/` and the root. Claude reformatted them. Only class order changed.
- Checked which oxfmt runs read the nested config. Explicit file paths (as the pre-commit hook passes them), `frontend/` and a whole-repo run all do. A directory below `frontend/` does not: `oxfmt --check frontend/src` from the root sorts without the theme.
- Updated `AGENTS.md` (the frontend configs now extend the root ones, and a Tailwind bullet) and D-014's **Decision** and **AI involvement**.

**Verification (run by Claude):** oxfmt passed in `frontend/` and at the root after the reformat.

## Prompt 8: lint and format the shadcn components

**Author's prompt (summary):** Keep shadcn's components linted and formatted; a clean diff against the shadcn-vue CLI doesn't matter much. This overrides the ignore Claude recommended in Prompt 1.

**What Claude did**

- Removed `**/src/components/ui/**` from the oxlint and oxfmt ignore patterns. The root `oxlint.config.ts` is back to its committed state.
- Ran `oxfmt` over the folder: 53 files changed, mostly import order, quotes and Tailwind class order inside `cn()`/`cva()`.
- Fixed the two lint findings by hand. `FieldError.vue` got braces for `curly`. In `button/index.ts`, `active:not-aria-[haspopup]:translate-y-px` became `not-aria-[haspopup]:active:translate-y-px` for the plugin's `consistent-variant-order` warning; both compile to the same selector.
- Updated D-013 (Decision, Why, AI involvement, Consequences), D-014's note on what the plugin covers, and `AGENTS.md`: the ignore bullet is removed, and the shadcn bullet now says to format and lint after `add` and to merge `diff` by hand instead of using `add --overwrite`.

**Verification (run by Claude):** oxlint passed at the root and in `frontend/`, oxfmt passed in both, and `vue-tsc`, tests (31 passed, 1 skipped) and `vite build` passed. `shadcn-vue diff` now lists every installed component, as expected.

## Prompt 9: drop oxlint-tailwindcss

**Author's prompt (summary):** The author removed `oxlint-tailwindcss` and decided not to use it. Remove its decision entry.

**What Claude did**

- Confirmed the removal: the package is gone from `frontend/package.json`, and `frontend/oxlint.config.ts` now only spreads the root config. oxfmt's class sorting stays.
- Deleted D-014. Its only remaining fact, oxfmt's class sorting with the theme stylesheet, moved into D-013 as a Decision bullet, noting that nothing lints the classes themselves.
- In `AGENTS.md`, the Tailwind bullet now covers only oxfmt and points to D-013, and says that unknown or conflicting classes only show up in review.
- The variant-order fix in `button/index.ts` from Prompt 8 stays. It came from the plugin, but it is harmless.

## Human changes and review

- Before or during the session, the author ran `shadcn-vue init`, installed the `shadcn-vue` skill, moved `src/utils.ts` to `src/utils/utils.ts`, added `oxlint-tailwindcss` with its rule set (later removed, Prompt 9), and set up oxfmt's class sorting (`cn`/`cva` functions at the root, the theme stylesheet in `frontend/oxfmt.config.ts`).
- The author removed Claude's comment explaining the `OxlintConfig` widening in `frontend/oxlint.config.ts`.
- The author overrode Claude's recommendation to leave `components/ui/` out of lint and format (Prompt 8).
- The author has not yet reviewed the rewritten components line by line.

## Not verified

- **CI:** no CI run. CI would not run the Tailwind rules anyway (Prompt 5).
- **Less prominent AI output:** whether the neutral `Alert` styling makes AI gaps easier to miss than the old amber box is a question for the evaluation.
