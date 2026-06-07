# lvgljs wiki

Development plans, migration guides, and repeat tasks for the lvgljs project.

## Plans

| Plan | Description |
|------|-------------|
| [Style System Refactor](Style-System-Refactor) | Numeric batch channel for all style properties; phased removal of string dispatch |
| [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist) | Phase checkboxes (`style-*` IDs), verification commands, smoke matrix |
| [Style Schema Collector Plan](Style-Schema-Collector-Plan) | Script + agent pipeline to build JSON Schema for valid CSS style keys/values from `doc/style/` and `src/render/react/` |
| [Bridge & Component Alignment Plan](Bridge-&-Component-Alignment-Plan) | Keep TS bridge, React wrappers, and C++ `*_wrap.cpp` bindings in sync |
| [Transition Property Mapping Plan](Transition-Property-Mapping-Plan) | List-based `x-lv-style-prop` rules for transition tokens; batches to clear `origin: none` |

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

### VS Code / Cursor preview links

VS Code and GitHub derive heading anchors from the heading text (lowercase, spaces to `-`, punctuation removed). Example: `## Batch bridge` -> `#batch-bridge`; link as `[Batch bridge](#batch-bridge)`.

Install [Markdown All in One](https://marketplace.visualstudio.com/items?itemName=yzhang.markdown-all-in-one) for editing shortcuts and TOC:

```powershell
cursor --install-extension yzhang.markdown-all-in-one
```

Preview with `Ctrl+Shift+V` (or `Ctrl+K V` to the side). In-page phase links then work without extra extensions.

**Tradeoff:** if you rename a phase **Title**, update every `[Title](#...)` link to match the new slug. The **ID** column (`style-batch-bridge`, etc.) stays stable for checklists and codegen; it is not used as the markdown anchor.

## Phase IDs and titles

Each plan has a numbered **Phases** table at the top (`#` = display order).

| Column | Role |
|--------|------|
| **ID** | Stable slug (e.g. `style-batch-only`); plain text in the table; never changes when reordered |
| **Title** | Readable name; section heading and link text |
| **Focus** | One-line scope summary |

- Section heading: `## Title` (plain markdown; no `{#id}` suffix).
- Links: `[Title](#title-slug)` - slug from heading text (VS Code / GitHub rules).
- Cross-page: `[Native pipe migration](Style-System-Refactor#native-pipe-migration)` (omit `.md`; wiki page slug; VS Code/Cursor resolve sibling `.md` files automatically).

Renumber `#` rows when order changes; IDs stay fixed for checklists. Renaming a title requires updating link anchors.

## Plan conventions

- **No Changes section.** Do not add a "Changes", changelog, or edit-history section to plan pages. Completed work is recorded in git history and phase status (`Done`, checkboxes). Keep plans forward-looking only.
- **No ghost references.** When you remove a phase, task, script, or section from a plan, delete every remaining mention in that plan (phase table rows, execution-order bullets, cross-links, `Partial` / `done` callouts, strikethrough notes). Do not leave pointers to removed work; git history is enough.
- **Phase headings.** Each phase section is `## Title`. Link phases as `[Title](#title-slug)` in the table Title column, the bullet list under the table, and inline references on the same page. The **ID** column holds the stable slug for checklists only.
- **Normalize after edits.** After any change to a plan page under `doc/wiki/`, run `python scripts/normalize_markdown.py --root doc/wiki` from the repo root (or `yarn gen:all`, which includes the same check). Use `--check` in CI to fail when normalization is needed. This keeps dashes, quotes, and line endings ASCII-consistent so `gen:all:check` passes.
