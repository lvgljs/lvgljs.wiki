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
| [Chart LVGL 9 Migration Plan](Chart-LVGL-9-Migration-Plan) | LVGL 9.5 chart + `lv_scale`; frozen user/bridge API; native through `chart-scale-axes`, then `chart-js-prep`, `chart-bridge-verify` smoke |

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
| [Agent force hints](agent-force-hints) | Cursor rules index (`doc/wiki/rules/`); plan format in [plan-conventions](rules/plan-conventions) |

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

## Plan conventions

Single source: [plan-conventions](rules/plan-conventions) (phase table, headings, links, retire, normalize, agent checklist). General wiki link syntax remains in [Wiki links](#wiki-links) above.
