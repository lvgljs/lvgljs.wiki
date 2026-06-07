# Style Schema Collector Plan

Collect user-facing style keys from `src/render/react/core/style/`, `doc/style/`, `test/`, and `demo/`. Use deterministic scripts for keys, types, and transforms; use an agent only for descriptions, doc normalization, and drift resolution.

Wire the collector into `scripts/codegen.py` (`yarn gen:all` / `yarn gen:all:check`). Internal middleware (`StyleManager::styles`, pipe batch wire) stays out of the public schema.

Once this plan produces the schema catalog, generated user-key lists and component allowlists can drive unknown-key validation and per-component style applicability.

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
| 1 | `schema-input-keys` | [User input key registry](#user-input-key-registry) | Collect keys users may write in `style={{ ... }}` | Not started |
| 2 | `schema-pipe-types` | [TypeScript pipe extractor](#typescript-pipe-extractor) | Parse `pipe/*.ts` `*StyleType` and processors | Not started |
| 3 | `schema-processor-map` | [Processor to JSON Schema mapping](#processor-to-json-schema-mapping) | Map `Process*` / normalizers to value types | Not started |
| 4 | `schema-transform-map` | [Pipeline transform map](#pipeline-transform-map) | Document user key -> internal wire (catalog only) | Not started |
| 5 | `schema-doc-miner` | [Markdown doc miner](#markdown-doc-miner) | Extract keys, enums, demos from `doc/style/` | Not started |
| 6 | `schema-merge-check` | [Merge, drift report, and CI](#merge-drift-report-and-ci) | `--check` gate wired into `codegen.py` | Not started |
| 7 | `schema-agent-enrich` | [Agent-assisted enrichment](#agent-assisted-enrichment) | Descriptions, doc fixes, component parts | Not started |
| 8 | `schema-fixture-miner` | [Fixture miner](#fixture-miner-optional) | Style literals and `x-demo` links from `test/` and `demo/` | Optional |

---

## Context

**JSON Schema scope:** only keys a **user** may put in `style={{ ... }}` (and component `*Style` props). Internal middleware keys are **out of scope** for `scripts/style-schema.json`.

| Layer | Location | In user schema? | Role |
|-------|----------|-----------------|------|
| **User CSS input** | `pipe/*.ts` (`*StyleType`), `post.ts` | **Yes** | What app authors type in JSX |
| **Internal middleware** | Pipe batch wire (`StyleAppendProp*`, `payload.batch`, `STYLE_PROP`); `StyleManager::styles` (`style.cpp`) | **No** | TS/C++ apply normalized styles; users never see these key names |

Users write CSS-like names (`flex-direction`, `width`, `background-color`). Internal middleware keys are produced by pipes and native handlers, not by app authors.

`StyleSheet.pipeline([...])` in `src/render/react/core/style/index.ts` runs transformers. `PostProcessStyle` in `post.ts` handles side-effect props (`background-image`, `arc-image`). `setStyle` accepts `StyleProps | StyleProps[]`.

Docs in `doc/style/` are human-written and **inconsistent** (prose lists, `###` headings, inline `\|` unions, demo links). Code in `pipe/*.ts` and `post.ts` are the **authoritative** user-key sources; docs are supplementary and often lag.

This plan adds **`scripts/style_schema_collect.py`**, a schema collector that unifies doc + user-input code into one JSON Schema artifact.

---

## Goal and deliverables

### Primary outputs

```text
scripts/style-schema.json       # JSON Schema Draft 2020-12
scripts/style-catalog.json      # Machine-readable index (keys, sources, transforms)
scripts/style-drift-report.json # Doc vs user-input code mismatches
```

Optional: `doc/style/schema.md` (human summary, generated).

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

**Rule:** scripts own truth for keys, types, and enums. The agent fills descriptions, resolves ambiguous doc prose, and proposes doc fixes - it must not invent keys.

---

## User input key registry

**Script:** `scripts/style_schema_collect.py` (section: input)

Build `userInputKeys: Set<string>` - the only keys that may appear in `scripts/style-schema.json` `properties`.

Sources (in priority order):

1. **`src/render/react/core/style/pipe/*.ts`** - `export type *StyleType` property names, processor maps, and enum/map sources (see [Enum, map, and grammar sources](#enum-map-and-grammar-sources))
2. **`post.ts`** - user-writable side-effect keys (`background-image`, `arc-image`) even when absent from a `*StyleType`
3. **`doc/style/*.md`** - validation target only; doc-only keys become drift warnings until added to pipes or `post.ts`
4. **`test/**`, `demo/**`** - optional; style literals for `x-examples`, `x-demo` links, and undocumented-key hints (`confidence: "test"` | `"demo"`)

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

Scan `pipe/*.ts`, `post.ts`, `symbol.ts`, and `color.ts` for named maps/arrays and inline `ProcessEnum({...})` literals. Prefer **map/array keys** over `*StyleType` unions when they disagree (runtime lookup is authoritative).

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

**Script:** `scripts/style_schema_collect.py` (section: docs)

Parse `doc/style/*.md` with lightweight rules:

- `### property-name` headings -> candidate keys
- Bullet lists under 'following value" -> enum candidates
- ` ```js ` / ` ```jsx ` blocks -> literal key extraction via regex `"key":`
- `## Demo` / `test/...` / `demo/...` -> `x-demo` links
- Filename -> `x-category` (e.g. `flex.md` -> `flex`)

Doc parser output is **low confidence** (`confidence: "doc"`) until matched to pipe types or `post.ts`.

---

## Merge, drift report, and CI

```python
# scripts/style_schema_collect.py --check
errors = []
for key in schema_properties:
    if key not in user_input_keys: errors.append(...)  # no internal keys in schema
for key in user_input_keys:
    if key not in schema_properties: errors.append(...)
for doc_key in doc_keys:
    if doc_key not in user_input_keys: warnings.append(...)
# internal middleware: catalog x-internalWire only, never schema properties
```

Wire into `scripts/codegen.py`:

```python
_run("style_schema_collect.py")              # generate
_run("style_schema_collect.py", "--check")     # CI (--check mode)
```

| Command | Action |
|---------|--------|
| `yarn gen:all` | Regenerate schema + catalog + drift report |
| `yarn gen:all:check` | Fail if generated files stale or drift errors |

### Suggested file layout

```text
scripts/
  style_schema_collect.py      # main collector + generator
  style_schema_parsers.py      # TS/md/fixture parsers (optional split)
  style-schema.json            # generated JSON Schema
  style-catalog.json           # generated index (keys, sources, transforms)
  style-drift-report.json      # generated doc vs code mismatches
```

Reuse shared helpers from `scripts/codegen_utils.py` where useful; TS/md parsing stays local to the collector.

---

## Agent-assisted enrichment

Run **after** the script produces `scripts/style-drift-report.json` and a draft schema.

Agent tasks:

1. **Normalize doc prose** - e.g. `flex.md` says `flex-grow > 1` but type is `IntegerGreaterThanOne`; align description with code.
2. **Fill `description` fields** - summarize `doc/style/*.md` sections per key.
3. **Flag doc bugs** - typos (`supoort`, `boder-post`), missing keys (`background-image` in doc but not in `BackgroundStyleType`).
4. **Propose `doc/style/` edits** - structured fixes, not free-form schema changes.
5. **Component-scoped styles** - scan `src/render/react/components/**/comp.ts` for `indicatorStyle`, `knobStyle`, `scrollbarStyle`; add `x-style-parts` metadata (`STYLE_TYPE.PART_*`).

Reusable agent prompt:

```text
Given scripts/style-drift-report.json and doc/style/flex.md, write a one-line description
for each key in properties.flex-direction. Do not add keys not present in pipe/flex.ts
or post.ts.
```

---

## Fixture miner (optional)

Grep `test/**` and `demo/**` for style object literals; attach as `x-examples` and `x-demo` links; discover undocumented keys used in practice (`confidence: "test"` | `"demo"`). Do not add fixture-only keys to `properties` unless they also appear in pipes or `post.ts`.

---

## Known gaps (flag, do not silently merge)

1. **Doc-only keys** - `background-image` (handled in `post.ts`, may be absent from `BackgroundStyleType`)
2. **Internal middleware** - pipe batch wire and `StyleManager::styles`; must not appear in user schema
3. **Conditional keys** - flex/grid require `display`
4. **Component parts** - `STYLE_TYPE.PART_*` on Arc, Chart, ProgressBar, etc.
5. **Shorthand grammars** - `transform` (`transformSupportKeys`); `transition-*` (`transitionProperty`, `timing_function`); `padding` shorthand; grid template tokens
6. **Doc/code mismatches** - grid child props; flex `align-content` default vs type union

---

## Success criteria

- [ ] Every user input key (`*StyleType`, `post.ts`) appears in `scripts/style-schema.json` `properties`
- [ ] No internal middleware key appears in `scripts/style-schema.json` `properties`
- [ ] `yarn gen:all:check` passes with zero errors (doc-only warnings OK in v1)
- [ ] Every `doc/style/*.md` user key is mapped or listed in `scripts/style-drift-report.json`
- [ ] Schema supports `StyleProps | StyleProps[]` as used in `setStyle`
- [ ] `scripts/style-catalog.json` `x-internalWire` documents all non-passthrough user -> batch mappings

---

## Implementation order (recommended)

| Step | Effort | Value |
|------|--------|-------|
| 1. User input key registry | Small | Defines schema `properties` boundary |
| 2. TS `*StyleType` parser | Medium | Authoritative user types and enums |
| 3. Processor -> JSON Schema mapping | Medium | Correct value types |
| 4. Pipeline transform map (catalog) | Medium | `x-internalWire` on user keys only |
| 5. Markdown doc miner | Medium | Descriptions + demo links |
| 6. Drift report + `--check` | Small | CI gate |
| 7. Agent pass on drift + descriptions | Small | Polish |
| 8. Fixture miner (`test/`, `demo/`) | Optional | Real-world examples and demo links |
| 9. Generate `StyleProps` from schema | Large | Single source of truth (future) |

**Start with steps 1-2** (`style_schema_collect.py` parsing `pipe/*.ts` and `post.ts`). That yields ~80% of the user-facing schema without touching docs or native middleware.
