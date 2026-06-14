# lvgljs wiki

Development plans and migration guides for the lvgljs project.

## Plans

| Plan | Description |
|------|-------------|
| [Style System Refactor](Style-System-Refactor) | Numeric batch channel for all style properties; phased removal of string dispatch |
| [Style batch pipeline + core strict TypeScript plan](style-batch-pipeline-plan) | Direct `Uint32Array` style batch in `StyleSheet.transform`; strict `tsc` for `src/render/react/core` |
| [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist) | Phase checkboxes (`style-*` IDs), verification commands, smoke matrix |
| [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan) | Keep TS bridge, React wrappers, and C++ `*_wrap.cpp` bindings in sync |
| [Component Memory Leak Fix Plan](Component-Memory-Leak-Fix-Plan) | Reconciler unmount teardown, native `comp_map` leak probes (Mask/Calendar) |
| [Style Relationship Check Plan](Style-Relationship-Check-Plan) | Baseline compare + cpp handler audits (`rel-trans-compare`, `rel-cpp-trans`) |
| [Style Pipeline Test Plan](Style-Pipeline-Test-Plan) | Vitest unit tests for style normalizers, pipes, pipeline, and post-process |
| [Upgrade lv_conf*.h task](lv_conf-upgrade-task) | Migrate `deps/lv_conf_sim.h` and `deps/lv_conf_device.h` from LVGL v8.2 to v9.5 template |
| [Chart LVGL 9 Migration Plan](Chart-LVGL-9-Migration-Plan) | LVGL 9.5 chart + `lv_scale`; 8 phases (ID-based); frozen user/bridge API; native through `chart-scale-axes`, then `chart-js-prep`, `chart-bridge-verify` smoke |

Related style plans: [Style Relationship Check Plan](Style-Relationship-Check-Plan) complements [Style System Refactor](Style-System-Refactor).

## Reports

| Report | Description |
|--------|-------------|
| [Cpp Lv Symbol Mapping Report](Cpp-Lv-Symbol-Mapping-Report) | Generated cpp-key -> LVGL symbol audit |
| [Transition property vs LVGL enum](Transition-LVGL-Compare-Table) | Generated transition prop id vs `lv_style.h` enum baseline (`transition_lvgl_compare.py`) |
| [Style Refactor Review Report](Style-Refactor-Review-Report) | Review findings for the style pipeline refactor: regressions fixed, NaN design, known gaps |

## Reference

| Page | Description |
|------|-------------|
| [Native JS bindings](Native-JS-Bindings) | QuickJS / TJS conventions (`TJS_CFUNC_DEF`, arity, `WRAPPED_*` macros) |

## Agent rules

| Page | Description |
|------|-------------|
| [Agent force hints](agent-force-hints) | Cursor rules index (`doc/wiki/rules/`); links to [plan conventions](#plan-conventions) on this page |

## TODO

Work **outside** active plans until explicitly pulled in: [TODO](TODO) (transition timing numeric wire, unknown style keys, per-component applicability, and other deferrals from [Style System Refactor](Style-System-Refactor)).

## Local editing

Clone or update the wiki under `doc/wiki/` in the main repo:

```powershell
git clone https://github.com/lvgljs/lvgljs.wiki.git doc/wiki
```

Edit pages here, then push from `doc/wiki/`:

```powershell
cd doc/wiki
git add -A
git commit -m "your message"
git push origin master
```

Pages appear on GitHub at https://github.com/lvgljs/lvgljs/wiki

**Cursor rules:** `.cursor/rules` in the main repo is a **symlink** to `doc/wiki/rules/`. Single source of truth - edit and commit rules only in the wiki repo (`doc/wiki/rules/*.mdc`), not a separate copy under `.cursor/`.

## Wiki links

Use these rules for every page under `doc/wiki/`:

| Kind | Syntax | Example |
|------|--------|---------|
| Same page (phase / section) | `[Title](#title-slug)` | `[Transition vs LVGL enum](#transition-vs-lvgl-enum)` |
| Sibling wiki page | `[Page Title](Page-File-Name)` | `[Style System Refactor](Style-System-Refactor)` |
| Sibling page + section | `[Label](Page-Name#section-slug)` | `[Native pipe migration](Style-System-Refactor#native-pipe-migration)` |
| Cursor / wiki rule | `[rule-name](rules/rule-file)` | `[doc-wiki](rules/doc-wiki)` |

**Do**

- Omit `.md` on wiki page links (GitHub wiki and VS Code/Cursor resolve sibling files).
- Derive `#section-slug` from the heading text (lowercase, spaces to `-`, drop punctuation).
- Register new plans in the **Plans** table above with a sibling-page link.
- When removing a plan page, remove its table row and every cross-link (no ghost references).

**Do not**

- Link plan pages under `doc/dev/` or paths outside `doc/wiki/`.
- Use raw `.md` paths in cross-page links unless linking to the main repo (e.g. `src/...` in code tables).

### VS Code / Cursor preview

VS Code and GitHub derive heading anchors from the heading text (lowercase, spaces to `-`, punctuation removed). Example: `## Batch bridge` -> `#batch-bridge`; link as `[Batch bridge](#batch-bridge)`.

Install [Markdown All in One](https://marketplace.visualstudio.com/items?itemName=yzhang.markdown-all-in-one) for editing shortcuts and TOC:

```powershell
cursor --install-extension yzhang.markdown-all-in-one
```

Preview with `Ctrl+Shift+V` (or `Ctrl+K V` to the side). In-page phase links then work without extra extensions.

**Tradeoff:** if you rename a phase **Title**, update every `[Title](#...)` link to match the new slug. The **ID** column (`rel-trans-lvgl`, `style-batch-bridge`, etc.) stays stable for checklists and codegen; it is not used as the markdown anchor.

## Phase IDs and titles

Each plan has a numbered **Phases** table at the top (`#` = display order).

| Column | Role |
|--------|------|
| **ID** | Stable slug (e.g. `style-batch-only`); plain text in the table; never changes when reordered |
| **Title** | Readable name; section heading and link text |
| **Focus** | One-line scope summary |

See [Wiki links](#wiki-links) for same-page vs cross-page syntax.

- Section heading: `## Title` (plain markdown; no `{#id}` suffix).
- Phase table **Title** column: link with `[Title](#title-slug)`.
- Cross-page: `[Page Title](Page-File-Name#section-slug)`.

Renumber `#` rows when order changes; IDs stay fixed for checklists. Renaming a title requires updating link anchors on that page and any sibling pages that link to the section.

## Plan conventions

- **Location.** All plans live under **`doc/wiki/`** only (see [doc-wiki](rules/doc-wiki)). Do not add plan pages under `doc/dev/` or elsewhere; register each plan in the **Plans** table with a sibling-page link (see [Wiki links](#wiki-links)).
- **Retiring a plan.** To remove a plan page, delete the `.md` file and strip its **Plans** row plus every cross-link. **Never** `git checkout HEAD --` or recreate the file because links broke - see [no-auto-recover-deletions](rules/no-auto-recover-deletions).
- **No Changes section.** Do not add a "Changes", changelog, or edit-history section to plan pages. Completed work is recorded in git history and phase status (`Done`, checkboxes). Keep plans forward-looking only.
- **No ghost references.** When you remove a phase, task, script, or section from a plan, delete every remaining mention in that plan (phase table rows, execution-order bullets, cross-links, `Partial` / `done` callouts, strikethrough notes). Do not leave pointers to removed work; git history is enough.
- **Phase not Step.** Use the **Phases** table with **ID** / **Title** for all plan work breakdown. Do **not** label sections or prose as "Step 1", "Step 2", or "Implementation steps".
- **No phase numbers in prose.** Do **not** write "Phase 0", "Phase 1", etc. in plan body text, subsection titles, or cross-page descriptions. Order lives in the **Phases** table `#` column only. Refer to work by **Title** link (`[Cpp keys to LVGL symbols](#cpp-keys-to-lvgl-symbols)`) or stable **ID** slug (`` `rel-cpp-trans` ``).
- **Phase headings.** Each phase section is `## Title`. Link phases as `[Title](#title-slug)` in the table Title column and inline on the same page. The **ID** column holds the stable slug for checklists only.
- **Normalize after edits.** After any change to a plan page under `doc/wiki/`, run `python scripts/normalize_markdown.py --root doc/wiki` from the repo root (or `yarn gen:all`, which includes the same check). Use `--check` in CI to fail when normalization is needed. This keeps dashes, quotes, and line endings ASCII-consistent so `gen:all:check` passes.
