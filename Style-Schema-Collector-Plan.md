# Style Schema Collector Plan

**Real goals (steady state):** hand-maintained `scripts/style-schema.json` generates both:

1. **`*StyleType` / `StyleProps`** - TypeScript unions for app authors
2. **`doc/style/*.md`** - documented keys, enums, value grammar, and demo links

This plan covers the **one-time bootstrap** of that schema from existing code and docs; after that, maintainers **edit the JSON Schema by hand**. Types and style docs follow the schema, not the other way around.

Bootstrap: collect user-facing keys from `src/render/react/core/style/`, `doc/style/`, `test/`, and `demo/` into an initial schema. Use deterministic scripts for keys, types, and transforms; use an agent only for descriptions and drift resolution during bootstrap.

Steady state (after bootstrap): edit `scripts/style-schema.json` manually; run (future) `style_types_gen.py` and `style_doc_gen.py` on `yarn gen:all`. Do **not** re-run the collector to overwrite the schema on every `yarn gen:all`.

Internal middleware (`StyleManager::styles`, pipe batch wire) stays out of the public schema.

**After every edit to this plan**, run markdown normalization from the repo root so punctuation, dashes, and line endings stay CI-valid:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

To verify without writing:

```powershell
python scripts/normalize_markdown.py --root doc/wiki --check
```

`normalize_markdown.py` is also run by `yarn gen:all` / `yarn gen:all:check` over `doc/**/*.md`. Do not skip this step when changing phases, tables, or in-page anchors. Keep this plan forward-looking only (no changelog section); remove stale mentions when deleting phases or sections.

## Phases

| # | ID | Title | Focus | Status |
|---|-----|-------|-------|--------|
| 1 | `schema-bootstrap` | [Bootstrap JSON Schema](#bootstrap-json-schema) | One-shot collect from code/docs into `scripts/style-schema.json` | Not started |
| 2 | `schema-input-keys` | [User input key registry](#user-input-key-registry) | Collect keys users may write in `style={{ ... }}` | Not started |
| 3 | `schema-pipe-types` | [TypeScript pipe extractor](#typescript-pipe-extractor) | Parse runtime keys, processors, enum maps in `pipe/*.ts` | Not started |
| 4 | `schema-processor-map` | [Processor to JSON Schema mapping](#processor-to-json-schema-mapping) | Map `Process*` / normalizers to value types | Not started |
| 5 | `schema-transform-map` | [Pipeline transform map](#pipeline-transform-map) | Document user key -> internal wire (catalog only) | Not started |
| 6 | `schema-doc-miner` | [Markdown doc miner](#markdown-doc-miner) | Extract keys, enums, demos from `doc/style/` | Not started |
| 7 | `schema-merge-check` | [Merge, drift report, and CI](#merge-drift-report-and-ci) | `--check` gate wired into `codegen.py` | Not started |
| 8 | `schema-agent-enrich` | [Agent-assisted enrichment](#agent-assisted-enrichment) | Descriptions, doc fixes, component parts | Not started |
| 9 | `schema-fixture-miner` | [Fixture miner](#fixture-miner-optional) | Style literals and `x-demo` links from `test/` and `demo/` | Optional |
| 10 | `schema-type-codegen` | [Generate `*StyleType` from schema](#generate-styletype-from-schema) | Emit TS unions from hand-maintained JSON Schema | Not started |
| 11 | `schema-doc-codegen` | [Generate style docs from schema](#generate-style-docs-from-schema) | Emit `doc/style/*.md` from schema `description`, enums, `x-demo` | Not started |

---

## Context

**JSON Schema scope:** only keys a **user** may put in `style={{ ... }}` (and component `*Style` props). Internal middleware keys are **out of scope** for `scripts/style-schema.json`.

| Layer | Location | Role |
|-------|----------|------|
| **Source of truth (steady state)** | `scripts/style-schema.json` (hand-edited) | Defines valid user keys, value types, enums, descriptions |
| **Generated from schema (goals)** | `pipe/*.ts` `*StyleType`, `StyleProps`; `doc/style/*.md` | TypeScript + human docs for app authors |
| **Bootstrap input only** | `pipe/*.ts`, `post.ts`, enum maps, legacy `doc/style/`, `test/`, `demo/` | One-time feed for initial schema draft |
| **Internal middleware** | Pipe batch wire; `StyleManager::styles` (`style.cpp`) | Never in user schema; catalog `x-internalWire` only |

Today `*StyleType` is hand-written and often incomplete (e.g. `TransStyleType` missing `transition-*` keys). The bootstrap collector must read **runtime maps and `style["..."]` usage**, not only exported types - see [Enum, map, and grammar sources](#enum-map-and-grammar-sources). After bootstrap, fix gaps in the **schema**, then regenerate TS types from it.

`StyleSheet.pipeline([...])` in `src/render/react/core/style/index.ts` runs transformers. `PostProcessStyle` in `post.ts` handles side-effect props (`background-image`, `arc-image`). `setStyle` accepts `StyleProps | StyleProps[]`.

This plan adds **`scripts/style_schema_collect.py`** for bootstrap collection and (future) **`style_types_gen.py`** + **`style_doc_gen.py`** to emit TS types and `doc/style/` pages from the schema.

### Lifecycle

```text
[Bootstrap once]  code/docs  -->  style_schema_collect.py  -->  scripts/style-schema.json (draft)
[Manual]          maintainer edits scripts/style-schema.json (+ descriptions, x-demo, x-category)
[Codegen]         style_types_gen.py  -->  *StyleType / StyleProps
                  style_doc_gen.py    -->  doc/style/*.md (documented keys)
[CI]              validate schema; typecheck TS; fail if generated docs/types stale; do not overwrite schema
```

---

## Goal and deliverables

### Primary outputs

```text
scripts/style-schema.json       # JSON Schema Draft 2020-12
scripts/style-catalog.json      # Machine-readable index (keys, sources, transforms)
scripts/style-drift-report.json # Bootstrap-only doc vs code mismatches
doc/style/*.md                  # Generated from schema (steady state); bootstrap input only before first doc gen
```

Legacy `doc/style/*.md` prose is mined **once** during bootstrap into schema `description` / enum hints. After `style_doc_gen.py` lands, treat generated pages as outputs - edit the schema, not individual markdown files, unless fixing generator templates.

### Schema shape (per property)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "LvgljsStyleProps",
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "flex-direction": {
      "type": "string",
      "enum": ["row", "column"],
      "description": "sets main axis direction",
      "x-sources": ["src/render/react/core/style/pipe/flex.ts", "doc/style/flex.md"],
      "x-processor": "FlexStyle",
      "x-category": "flex",
      "x-demo": ["test/flex", "demo/widgets"]
    }
  }
}
```

Use `x-*` extension fields for codegen metadata: `x-internalWire` (catalog only, not extra schema properties), processor, part/state applicability, confidence (`code` | `doc` | `test` | `demo`). Never add internal middleware keys to `properties`.

### Top-level shape

`StyleProps` is an object or array of objects:

```json
{
  "oneOf": [
    { "$ref": "#/$defs/StyleObject" },
    { "type": "array", "items": { "$ref": "#/$defs/StyleObject" } }
  ]
}
```

`StyleObject` = union/intersection of all `*StyleType` with layout rules:

- `display: "flex"` -> flex props active; grid props ignored at runtime
- `display: "grid"` -> grid props active
- Encode as `allOf` + `if/then` (JSON Schema) or document as `x-rules` for simpler v1

---

## Architecture

```mermaid
flowchart LR
  subgraph user_sources
    DOC[doc/style/*.md]
    PIPE[pipe/*.ts *StyleType]
    POST[post.ts side-effect keys]
    TEST[test/** style literals]
    DEMO[demo/** style literals]
  end

  subgraph script_layer
    COLLECT[scripts/style_schema_collect.py]
    PARSE[AST / regex parsers]
    MERGE[merge + validate]
  end

  subgraph agent_layer
    AGENT[Cursor agent enrichment]
    GAP[descriptions / doc gaps]
  end

  subgraph internal_only
    BATCH[payload.batch / STYLE_PROP]
    NATIVE[StyleManager::styles]
  end

  DOC --> PARSE
  PIPE --> PARSE
  POST --> PARSE
  TEST --> PARSE
  DEMO --> PARSE
  PARSE --> MERGE
  MERGE --> SCHEMA[scripts/style-schema.json]
  MERGE --> CATALOG[scripts/style-catalog.json]
  MERGE --> DRIFT[scripts/style-drift-report.json]
  PIPE -.->|x-internal wire map| BATCH
  BATCH -.-> NATIVE
  DRIFT --> AGENT
  AGENT --> GAP
  GAP --> MERGE
```

**Rule:** during bootstrap, scripts own truth for keys, types, and enums drawn from code. After bootstrap, the **hand-edited JSON Schema** owns truth; the agent helps descriptions and doc fixes - it must not invent keys or overwrite the schema on routine CI runs.

---

## Bootstrap JSON Schema

**Phase 1 - run once** (or with an explicit `--bootstrap` flag). Produces the initial `scripts/style-schema.json` draft from code and docs.

The collector must not assume `*StyleType` is complete. For each `pipe/*.ts`:

1. Collect runtime keys from `style["..."]` reads and `const obj` processor maps.
2. Collect enum unions from named maps (`transitionProperty`, `flexAlignObj`, inline `ProcessEnum({...})`, etc.) - see [Enum, map, and grammar sources](#enum-map-and-grammar-sources).
3. Merge into schema `properties` (prefer map keys over incomplete TS unions when they disagree).
4. Attach `x-sources`, descriptions from `doc/style/`, and catalog `x-internalWire` where needed.

**Known gaps to capture in the bootstrap draft** (not by editing TS types first):

| File | Runtime vs `*StyleType` |
|------|-------------------------|
| `trans.ts` | `transition-*`, `transform-origin`; enums from `transitionProperty`, `timing_function` |
| `background.ts` / `post.ts` | `background-image`, `arc-image` |
| `flex.ts` | `align-content` vs `flexAlignObj` |

After bootstrap: **manually edit** `scripts/style-schema.json` (including `description` on each property), then run phases 10-11 codegen.

**Exit criteria (bootstrap):** draft schema lists every user-writable key from pipes/post and enum/map sources; ready for manual pass.

---

## Generate `*StyleType` from schema

**Phase 10.** **`scripts/style_types_gen.py`** (future) reads hand-maintained `scripts/style-schema.json` and emits:

- `export type XxxStyleType = { ... }` per pipe module (or a single generated `style-types.ts`)
- `StyleProps` union in `index.ts`

Rules:

- Schema `properties` -> TS optional keys; JSON Schema `enum` / `oneOf` -> TS unions.
- Respect `x-category`, layout conditionals (`display: flex|grid`) as typed intersections or generated guards.
- Pipes keep **runtime transform logic** (`FlexStyle`, `TransStyle`, ...); only **types** are generated.
- `yarn gen:all` runs `style_types_gen.py` and `style_doc_gen.py`; it must **not** re-run `style_schema_collect.py` unless `--bootstrap` is passed.

---

## Generate style docs from schema

**Phase 11.** **`scripts/style_doc_gen.py`** (future) reads the same hand-maintained `scripts/style-schema.json` and emits **`doc/style/*.md`** - one page per `x-category` (or existing filename map in catalog).

Per property, generated docs include:

- `### property-name` heading and schema `description`
- Allowed values from JSON Schema `enum`, `oneOf`, patterns, or shorthand notes (`x-format`)
- `## Demo` section from `x-demo` (`test/`, `demo/` paths)
- Usage snippet showing `style={{ ... }}` with documented keys only

Rules:

- Documented keys in `doc/style/` must match schema `properties` exactly; no doc-only keys after doc gen is enabled.
- Long-form prose beyond `description` lives in schema extension fields if needed (e.g. `x-doc-detail`) or in generator templates - not in hand-edited markdown files.
- `yarn gen:all:check` fails when generated `doc/style/*.md` is stale vs schema (same as TS types).

---

## User input key registry

**Script:** `scripts/style_schema_collect.py` (section: input)

Build `userInputKeys: Set<string>` - the only keys that may appear in `scripts/style-schema.json` `properties`.

**Bootstrap only** - sources (in priority order):

1. **`src/render/react/core/style/pipe/*.ts`** - runtime keys, processor maps, enum/map sources (see [Enum, map, and grammar sources](#enum-map-and-grammar-sources)); `*StyleType` is a hint only
2. **`post.ts`** - side-effect keys (`background-image`, `arc-image`)
3. **`doc/style/*.md`** - bootstrap only: import `description`, enum hints, demo links into schema
4. **`test/**`, `demo/**`** - optional `x-examples`, `x-demo` links

**Out of scope for `properties`:** internal middleware (`StyleManager::styles`, pipe batch wire, `STYLE_PROP` IDs). Document non-passthrough mappings in `scripts/style-catalog.json` as `x-internalWire` on the corresponding user key only.

---

## TypeScript pipe extractor

**Script:** `scripts/style_schema_collect.py` (section: pipes)

Parse each `src/render/react/core/style/pipe/*.ts`:

| Pattern | Extract |
|---------|---------|
| `export type XxxStyleType = { ... }` | User-facing keys + TS unions |
| `const obj = { key: ProcessXxx }` | Keys + processor (`ProcessPx`, `ProcessEnum`, ...) |
| `const flexAlignObj = { ... }` | Enum value maps (e.g. flex/grid align objects) |
| `const transitionProperty = { ... }` | Allowed values for `transition-property` (object keys; comma-separated at runtime) |
| `const timing_function = [...]` | Allowed values for `transition-timing-function` |
| `const transformSupportKeys = [...]` | Allowed function names inside `transform` shorthand |
| `style["key"]` without `*StyleType` field | Runtime user keys to register (e.g. `transition-*` in `trans.ts`) |
| `if (style.display !== "flex")` | Conditional applicability |
| `StyleAppendProp*` / batch append sites | Internal wire targets (`x-internalWire` in catalog, not schema properties) |

Also scan:

- `post.ts` - `background-image`, `arc-image` (URL/path/symbol; side-effect props)
- `symbol.ts` - `BUILT_IN_SYMBOL` keys for symbol image values
- `color.ts` - `builtinColor` keys for `ColorType` / `ProcessColor` props
- `trans.ts` - see [Enum, map, and grammar sources](#enum-map-and-grammar-sources)
- `prop.ts` - batch prop IDs and `PROP_VALUE_KIND` when generated

### Enum, map, and grammar sources

Scan `pipe/*.ts`, `post.ts`, `symbol.ts`, and `color.ts` for named maps/arrays and inline `ProcessEnum({...})` literals. Prefer **map/array keys** over incomplete `*StyleType` unions when they disagree (runtime lookup is authoritative for bootstrap).

| File | Symbol | User property | Schema use |
|------|--------|---------------|------------|
| `trans.ts` | `transitionProperty` | `transition-property` | `enum` tokens (comma-separated string) |
| `trans.ts` | `timing_function` | `transition-timing-function` | `enum` |
| `trans.ts` | `transformSupportKeys` | `transform` | allowed `name(...)` functions in shorthand string |
| `flex.ts` | `flexAlignObj` | `justify-content`, `align-items`, `align-content` | `enum` (cross-check `FlexStyleType` unions) |
| `flex.ts` | `flexFlowObj` | (internal) | catalog `x-internalWire` only; composite `${direction}_${wrap}` -> `flex-flow` |
| `grid.ts` | `gridJustifyContentObj` | `justify-content` (grid) | `enum` |
| `grid.ts` | `gridAlignItemsObj` | `align-items` (grid) | `enum` |
| `grid.ts` | `gridChildJustifySelfObj` | `justify-self` | `enum` |
| `grid.ts` | `gridChildAlignSelfObj` | `align-self` | `enum` |
| `grid.ts` | `FR_REG`, `GRID_CONTENT` | `grid-template-columns`, `grid-template-rows` | token grammar: px, `auto`, `<n>fr` |
| `scroll.ts` | `ProcessEnum` in `obj` | `overflow`, `overflow-scrolling`, `scroll-dir`, `scroll-snap-x/y` | `enum` from inline map keys |
| `text.ts` | `ProcessEnum` in `obj` | `text-overflow`, `text-align`, `text-decoration` | `enum` from inline map keys |
| `text.ts` | `builtInFontList` | `font-size` | snapped even px sizes (quantized to list) |
| `pos.ts` | `ProcessEnum` in `obj` | `position` | `enum`: `absolute`, `fixed` |
| `border.ts` | `ProcessEnum` in `obj` | `border-side` | `enum` from inline map keys |
| `background.ts` | `ProcessEnum` in `obj` | `background-grad-color-dir` | `enum`: `none`, `vertical`, `horizontal` |
| `padding.ts` | shorthand splitter | `padding` | 1-4 value CSS shorthand -> side keys |
| `color.ts` | `builtinColor` | any `ColorType` prop | named color `enum` + `#hex` / `rgb()` |
| `symbol.ts` | `BUILT_IN_SYMBOL` | `background-image`, `arc-image` (via `post.ts`) | symbol name `enum` + URL/path |

Runtime user keys absent from `*StyleType` but handled in pipe/post code:

- `trans.ts` - `transition-property`, `transition-duration`, `transition-timing-function`, `transition-delay`, `transform-origin`
- `post.ts` - `background-image`, `arc-image`

---

## Processor to JSON Schema mapping

| Processor / type | JSON Schema |
|------------------|-------------|
| `ProcessPx` / `NormalizePx` | `number` or `"<n>px"` string |
| `ProcessPxOrPercent` / `PixelOrPercent` | `number \| "<n>%" \| "<n>px" \| "auto"` |
| `ProcessEnum({...})` | `enum` from object keys |
| `transitionProperty` keys (`trans.ts`) | `transition-property`: comma-separated string; each token must be a key of `transitionProperty` |
| `timing_function` (`trans.ts`) | `transition-timing-function`: `enum` from array |
| `transformSupportKeys` (`trans.ts`) | `transform`: shorthand string; function names from array |
| `flexAlignObj` / grid `*Obj` maps | respective align props: `enum` from object keys |
| `builtinColor` (`color.ts`) | `ColorType`: named color `enum` + `#hex` + `rgb()` |
| `BUILT_IN_SYMBOL` (`symbol.ts`) | `background-image`, `arc-image`: symbol name `enum` + URL/path |
| `builtInFontList` (`text.ts`) | `font-size`: number or `"<n>px"` snapped to allowed sizes |
| `padding` shorthand (`padding.ts`) | `number` or 1-4 token string |
| `ProcessColor` / `ColorType` | defers to `builtinColor` + `#hex` + `rgb()` |
| `ProcessScale` | `number` (0-1 semantic) |
| `ProcessDeg` | `number` or `"<n>deg"` |
| `NormalizeTime` | `number` or `"<n>ms" \| "<n>s"` |
| `ProcessBoolean` | `boolean` |
| Custom (grid templates) | `string` with `pattern` / `x-format` |

---

## Pipeline transform map

Document composite / non-passthrough mappings in **`scripts/style-catalog.json` only** (metadata on user keys, not additional schema properties):

| User key (writable) | Internal wire (not user-facing) | Notes |
|---------------------|---------------------------------|-------|
| `flex-direction` + `flex-wrap` | `flex-flow` (bitmask) | Combined in `FlexStyle` |
| `grid-template-columns/rows` | `grid-template` (array) | Parsed string -> array; tokens: px, `auto`, `<n>fr` (`FR_REG`) |
| `transform` | batch transform props | Parsed from CSS string in `trans.ts` (`transformSupportKeys`) |
| `transition-property` + `transition-duration` + `transition-timing-function` + `transition-delay` | `transition` (tuple) | `TransStyle` in `trans.ts`; property tokens resolved via `transitionProperty` |
| `width` / `height` / `left` / `top` with `%` | `${key}_pct` | `ProcessPxOrPercent` in `util.ts` -> `StyleManager::styles`; user writes `width: "50%"` |

---

## Markdown doc miner

**Script:** `scripts/style_schema_collect.py` (section: docs) - **bootstrap only**

Parse legacy `doc/style/*.md` once to seed the schema:

- `### property-name` headings -> candidate keys
- Bullet lists under 'following value" -> enum candidates
- ` ```js ` / ` ```jsx ` blocks -> literal key extraction via regex `"key":`
- `## Demo` / `test/...` / `demo/...` -> `x-demo` links
- Filename -> `x-category` (e.g. `flex.md` -> `flex`)

Doc parser output is **low confidence** (`confidence: "doc"`) until merged into schema during bootstrap. Steady-state docs come from [phase 11 doc codegen](#generate-style-docs-from-schema).

---

## Merge, drift report, and CI

```python
# scripts/style_schema_collect.py --check  (bootstrap / drift only; does not overwrite hand-edited schema)
errors = []
# ... validate schema JSON shape, catalog x-internalWire, optional drift vs doc ...
```

### Lazy wire in `scripts/codegen.py` (first step)

Use the existing `_run()` helper - it **skips missing scripts** with `Script ... not found, skipping` until this plan lands files. No new orchestration layer; add calls only.

```python
# scripts/codegen.py - gen:all (steady state; no --bootstrap here)
_run("style_types_gen.py")
_run("style_doc_gen.py")

# scripts/codegen.py - gen:all:check
_run("style_schema_collect.py", "--check")   # schema/catalog validation when present
_run("style_types_gen.py", "--check")
_run("style_doc_gen.py", "--check")
```

**Not** wired into routine `gen:all`: `style_schema_collect.py --bootstrap` (explicit one-shot only, run by hand).

When scripts exist, `_run` executes them; until then `yarn gen:all` / `gen:all:check` behave as today.

| Command | Action |
|---------|--------|
| `yarn gen:all` | Regenerate `*StyleType` and `doc/style/*.md` from schema; **no** schema overwrite |
| `style_schema_collect.py --bootstrap` | One-shot initial schema + catalog + drift report |
| `yarn gen:all:check` | Fail if generated TS stale or schema/catalog invalid |

### Suggested file layout

```text
scripts/
  style_schema_collect.py      # bootstrap collector (--bootstrap)
  style_types_gen.py           # *StyleType codegen from schema (future)
  style_doc_gen.py             # doc/style/*.md codegen from schema (future)
  style_schema_parsers.py      # TS/md/fixture parsers (optional split)
  style-schema.json            # hand-maintained JSON Schema (bootstrap draft, then manual)
  style-catalog.json             # index (keys, sources, transforms)
  style-drift-report.json      # optional bootstrap / doc drift report
```

Reuse shared helpers from `scripts/codegen_utils.py` where useful; TS/md parsing stays local to the collector.

---

## Agent-assisted enrichment

Run **during bootstrap** after the script produces `scripts/style-drift-report.json` and a draft schema. After steady state, edit **schema `description` and metadata**; regenerate docs via `style_doc_gen.py` - do not hand-edit generated `doc/style/*.md` for key lists or enums.

Agent tasks:

1. **Normalize prose into schema** - move corrected descriptions from legacy docs into schema `description` during bootstrap.
2. **Fill `description` fields** - summarize legacy `doc/style/*.md` sections per key into the schema.
3. **Flag doc bugs** - typos (`supoort`, `boder-post`), missing keys; fix in schema, not markdown.
4. **Propose schema edits** - structured fixes; do not re-bootstrap from agent guesses.
5. **Component-scoped styles** - scan `src/render/react/components/**/comp.ts` for `indicatorStyle`, `knobStyle`, `scrollbarStyle`; add `x-style-parts` metadata (`STYLE_TYPE.PART_*`).

Reusable agent prompt:

```text
Given scripts/style-schema.json and doc/style/flex.md, write a one-line description
for each key in properties.flex-direction. Do not add keys not already in the schema.
```

---

## Fixture miner (optional)

Grep `test/**` and `demo/**` for style object literals; attach as `x-examples` and `x-demo` links; discover undocumented keys used in practice (`confidence: "test"` | `"demo"`). Do not add fixture-only keys to `properties` unless they also appear in pipes or `post.ts`.

---

## Known gaps (flag during bootstrap; fix in schema manually)

1. **Incomplete `*StyleType` vs runtime** - e.g. `TransStyleType`, `background-image`; bootstrap from enum maps and `style["..."]`, then fix in schema
2. **Internal middleware** - pipe batch wire and `StyleManager::styles`; must not appear in user schema
3. **Conditional keys** - flex/grid require `display`
4. **Component parts** - `STYLE_TYPE.PART_*` on Arc, Chart, ProgressBar, etc.
5. **Shorthand grammars** - `transform`, `transition-*`, `padding`, grid templates
6. **Doc/code mismatches** - resolve in schema during bootstrap; thereafter docs are generated from schema

---

## Success criteria

- [ ] Bootstrap produces initial `scripts/style-schema.json` covering all runtime user keys and enum/map sources
- [ ] After manual schema edit, `style_types_gen.py` emits `*StyleType` / `StyleProps` that typecheck with `test/` and `demo/`
- [ ] `style_doc_gen.py` emits `doc/style/*.md` whose documented keys match schema `properties` exactly
- [ ] No internal middleware key in `scripts/style-schema.json` `properties`
- [ ] Routine `yarn gen:all` does not overwrite hand-edited schema
- [ ] `yarn gen:all:check` fails when generated TS or `doc/style/*.md` is stale vs schema
- [ ] Schema supports `StyleProps | StyleProps[]` as used in `setStyle`
- [ ] `scripts/style-catalog.json` `x-internalWire` documents non-passthrough user -> wire mappings

---

## Implementation order (recommended)

| Step | Effort | Value |
|------|--------|-------|
| 1. Bootstrap JSON Schema (`--bootstrap`) | Medium | One-shot draft from code/docs |
| 2. Manual schema + catalog edit | Medium | Source of truth for public style surface |
| 3. User input key registry (in collector) | Small | Bootstrap `properties` boundary |
| 4. TS pipe extractor + enum maps | Medium | Bootstrap types and enums from runtime |
| 5. Processor -> JSON Schema mapping | Medium | Correct value types in draft |
| 6. Pipeline transform map (catalog) | Medium | `x-internalWire` on user keys |
| 7. Markdown doc miner | Medium | Descriptions + demo links |
| 8. Drift report + `--check` | Small | Optional CI; no schema overwrite |
| 9. Agent pass (bootstrap) | Small | Polish draft schema and docs |
| 10. Fixture miner (`test/`, `demo/`) | Optional | Examples in bootstrap draft |
| 11. **`style_types_gen.py` - generate `*StyleType`** | Large | TS follows schema |
| 12. **`style_doc_gen.py` - generate `doc/style/`** | Medium | Documented keys follow schema |

**Start with step 1** (`--bootstrap`), **step 2** (manual schema pass), then **steps 11-12** (type + doc codegen). Steps 3-10 are bootstrap implementation detail inside the collector.
