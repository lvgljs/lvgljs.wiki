# lvgljs wiki

Development plans, migration guides, and repeat tasks for the lvgljs project.

## Plans

| Plan | Description |
|------|-------------|
| [Style System Refactor](Style-System-Refactor) | Numeric batch channel for all style properties; phased removal of string dispatch |
| [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist) | Phase checkboxes (`style-*` IDs), verification commands, smoke matrix |
| [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan) | Keep TS bridge, React wrappers, and C++ `*_wrap.cpp` bindings in sync |
| [Style Relationship Check Plan](Style-Relationship-Check-Plan) | `rel-cpp-trans` + `rel-style-cpp`: `cpp_keys` <-> `trans_keys`, then `style_keys` <-> `cpp_keys` |

Related style plans: [Style Relationship Check Plan](Style-Relationship-Check-Plan) complements [Style System Refactor](Style-System-Refactor).

## TODO

Work **outside** active plans until explicitly pulled in: [TODO](TODO) (transition timing numeric wire, unknown style keys, per-component applicability, and other deferrals from [Style System Refactor](Style-System-Refactor)).

## Repeat tasks

| Task | Trigger | Description |
|------|---------|-------------|
| [Commit with detailed message](Commit-With-Detailed-Message) | User asks to commit (especially with a full message body) | Inspect diff, stage selectively, write layered commit message, verify |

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
| Cursor / wiki rule | `[rule-name](rules/rule-file)` | `[wiki-plans-location](rules/wiki-plans-location)` |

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

- **Location.** All plans live under **`doc/wiki/`** only (see [wiki-plans-location](rules/wiki-plans-location)). Do not add plan pages under `doc/dev/` or elsewhere; register each plan in the **Plans** table with a sibling-page link (see [Wiki links](#wiki-links)).
- **Retiring a plan.** To remove a plan page, delete the `.md` file and strip its **Plans** row plus every cross-link. **Never** `git checkout HEAD --` or recreate the file because links broke - see [no-auto-recover-deletions](rules/no-auto-recover-deletions).
- **No Changes section.** Do not add a "Changes", changelog, or edit-history section to plan pages. Completed work is recorded in git history and phase status (`Done`, checkboxes). Keep plans forward-looking only.
- **No ghost references.** When you remove a phase, task, script, or section from a plan, delete every remaining mention in that plan (phase table rows, execution-order bullets, cross-links, `Partial` / `done` callouts, strikethrough notes). Do not leave pointers to removed work; git history is enough.
- **Phase not Step.** Use the **Phases** table with **ID** / **Title** for all plan work breakdown. Do **not** label sections or prose as "Step 1", "Step 2", or "Implementation steps".
- **No phase numbers in prose.** Do **not** write "Phase 0", "Phase 1", etc. in plan body text, subsection titles, or cross-page descriptions. Order lives in the **Phases** table `#` column only. Refer to work by **Title** link (`[Cpp keys to transition keys](#cpp-keys-to-transition-keys)`) or stable **ID** slug (`` `rel-cpp-trans` ``).
- **Phase headings.** Each phase section is `## Title`. Link phases as `[Title](#title-slug)` in the table Title column and inline on the same page. The **ID** column holds the stable slug for checklists only.
- **Normalize after edits.** After any change to a plan page under `doc/wiki/`, run `python scripts/normalize_markdown.py --root doc/wiki` from the repo root (or `yarn gen:all`, which includes the same check). Use `--check` in CI to fail when normalization is needed. This keeps dashes, quotes, and line endings ASCII-consistent so `gen:all:check` passes.
