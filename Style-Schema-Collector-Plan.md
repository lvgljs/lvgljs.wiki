# Style Schema Collector Plan

**Real goals (steady state):** hand-maintained `scripts/style-schema.json` will eventually drive:

1. **`*StyleType` / `StyleProps`** - TypeScript unions for app authors (**planned** - **hand-written today** in `pipe/*.ts` and `index.ts`)
2. **`doc/style/*.md`** - documented keys, enums, value grammar, and demo links (**planned** - **hand-maintained today**)

This plan covers the **one-time bootstrap** of that schema from existing code and docs; after that, maintainers **edit the JSON Schema by hand**. Until phases 10-11 are enabled, **fix gaps in hand-written pipe `*StyleType` exports and legacy docs**, using the schema and collector as reference - not generated output.

Bootstrap: collect user-facing keys from `src/render/react/core/style/`, `doc/style/`, `test/`, and `demo/` into an initial schema. Use deterministic scripts for keys, types, and transforms; use an agent only for descriptions and drift resolution during bootstrap.

Steady state (today on `develop/style_gen`): edit `scripts/style-schema.json` manually; keep **`StyleProps`** as the intersection of hand-written `*StyleType` exports in `index.ts`; keep **`doc/style/*.md`** by hand. **`style_types_gen.py` was removed**; **`style_doc_gen.py` exists but is not wired** into `yarn gen:all`. Both belong in `STYLE_OUTPUT_GENERATORS` in `codegen.py` (**last**, **opt-in**, empty until ready). Do **not** re-run the collector to overwrite the schema on every `yarn gen:all`.

Internal middleware (`StyleManager::styles`, pipe batch wire) stays out of the public schema.

### Current status (branch snapshot)

| Area | State |
|------|--------|
| `scripts/style-schema.json` | Hand-maintained; `$defs`, `x-style-types`, `x-type-refs` |
| `scripts/style-demos.json` | Demo links sidecar (`x-demo` removed from schema) |
| `style_schema_collect.py --check` | Wired in `yarn gen:all:check` |
| Hand-written `*StyleType` | Source of truth for app types; gap report shows 0 missing keys vs collector |
| `style-types.generated.ts` | **Removed** (reverted) |
| `style_types_gen.py` | **Removed** - re-implement in phase 10 |
| `style_doc_gen.py` | Present in repo; **not** in `codegen.py` until phase 11 |
| `doc/style/*.md` | Hand-maintained (generated pages reverted) |
| `style_type_gap_report.py` | Compare hand-written pipe types vs collector/schema |
| `style_type_tsc_report.py` | Optional: tsc + missing-key report for pipe `*StyleType` |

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
| 1 | `schema-bootstrap` | [Bootstrap JSON Schema](#bootstrap-json-schema) | One-shot collect from code/docs into `scripts/style-schema.json` | Done |
| 2 | `schema-input-keys` | [User input key registry](#user-input-key-registry) | Collect keys users may write in `style={{ ... }}` | Done |
| 3 | `schema-pipe-types` | [TypeScript pipe extractor](#typescript-pipe-extractor) | Parse runtime keys, processors, enum maps in `pipe/*.ts` | Done |
| 4 | `schema-processor-map` | [Processor to JSON Schema mapping](#processor-to-json-schema-mapping) | Map `Process*` / normalizers to value types | Done |
| 5 | `schema-transform-map` | [Pipeline transform map](#pipeline-transform-map) | Document user key -> internal wire (catalog only) | Done |
| 6 | `schema-doc-miner` | [Markdown doc miner](#markdown-doc-miner) | Extract keys, enums, demos from `doc/style/` | Done |
| 7 | `schema-merge-check` | [Merge, drift report, and CI](#merge-drift-report-and-ci) | `--check` gate wired into `codegen.py` | Done |
| 7b | `schema-metadata` | Schema `$defs`, `x-style-types`, demo sidecar | `style_schema_tokens.py`, `style_schema_types.py`, `style-demos.json` | Done |
| 8 | `schema-agent-enrich` | [Agent-assisted enrichment](#agent-assisted-enrichment) | Descriptions, doc fixes, component parts | Not started |
| 9 | `schema-fixture-miner` | [Fixture miner](#fixture-miner-optional) | Style literals and demo links from `test/` and `demo/` | Done |
| 9b | `handwritten-types` | [Hand-written `*StyleType` maintenance](#hand-written-styletype-maintenance) | Pipe export types + gap report; optional style-module `noImplicitAny` | In progress |
| 10 | `schema-type-codegen` | [Generate `*StyleType` from schema](#generate-styletype-from-schema) | Emit TS unions from hand-maintained JSON Schema | **Planned** |
| 11 | `schema-doc-codegen` | [Generate style docs from schema](#generate-style-docs-from-schema) | Emit `doc/style/*.md` from schema `description`, enums, demos sidecar | **Planned** |

---

## Context

**JSON Schema scope:** only keys a **user** may put in `style={{ ... }}` (and component `*Style` props). Internal middleware keys are **out of scope** for `scripts/style-schema.json`.

| Layer | Location | Role |
|-------|----------|------|
| **Source of truth (steady state)** | `scripts/style-schema.json` (hand-edited) | Defines valid user keys, value types, enums, descriptions |
| **Hand-written (today)** | `pipe/*.ts` `*StyleType`; `StyleProps` union in `index.ts`; `doc/style/*.md` | TypeScript + human docs for app authors |
| **Planned from schema** | `style_types_gen.py` (removed; rewrite in phase 10), `style_doc_gen.py` (exists, disabled) | Future TS + doc outputs when schema is stable |
| **Bootstrap input only** | `pipe/*.ts`, `post.ts`, enum maps, legacy `doc/style/`, `test/`, `demo/` | One-time feed for initial schema draft |
| **Internal middleware** | Pipe batch wire; `StyleManager::styles` (`style.cpp`) | Never in user schema; catalog `x-internalWire` only |

Hand-written `*StyleType` exports must stay aligned with runtime pipe maps and `post.ts`. Use **`python scripts/style_type_gap_report.py`** (collector vs pipe exports) after editing types or schema bindings. Optional: **`python scripts/style_type_tsc_report.py`** with `src/render/react/core/style/tsconfig.json` (`noImplicitAny`) to catch missing keys via tsc.

`StyleSheet.pipeline([...])` in `index.ts` runs transformers. `PostProcessStyle` in `post.ts` handles side-effect props (`background-image`, `arc-image`). `setStyle` accepts `StyleProps | StyleProps[]`. **`StyleProps`** is the intersection of all hand-written pipe `*StyleType` exports (plus layout union for flex/grid/display).

Collector + schema tooling: **`style_schema_collect.py`**, **`style-schema.json`**, **`style-demos.json`**, **`style_schema_types.py`**, **`style_schema_tokens.py`**. **Phase 10-11 generators are not part of routine CI** until uncommented in `STYLE_OUTPUT_GENERATORS`.

### Lifecycle

```text
[Bootstrap once]  code/docs  -->  style_schema_collect.py  -->  scripts/style-schema.json (draft)
[Manual]          maintainer edits scripts/style-schema.json (+ descriptions, x-category, x-style-types)
[Today]           edit pipe/*.ts *StyleType + index.ts StyleProps; edit doc/style/*.md by hand
[Planned last]    style_types_gen.py  -->  *StyleType / StyleProps (rewrite; enable in codegen.py)
                  style_doc_gen.py    -->  doc/style/*.md (enable in codegen.py)
[CI today]        typecheck; schema collect --check; no schema overwrite; no type/doc gen
```

---

## Goal and deliverables

### Primary outputs

```text
scripts/style-schema.json       # JSON Schema Draft 2020-12 (hand-maintained)
scripts/style-demos.json        # Demo links sidecar (key -> test/demo paths)
scripts/style-catalog.json      # Machine-readable index (keys, sources, transforms)
scripts/style-drift-report.json # Bootstrap-only doc vs code mismatches
doc/style/*.md                  # Hand-maintained; future output of style_doc_gen.py (phase 11)
src/render/react/core/style/    # Hand-written *StyleType + StyleProps (no generated .ts)
```

Legacy `doc/style/*.md` prose is mined **once** during bootstrap into schema `description` / enum hints. **Planned:** after `style_doc_gen.py` lands, treat generated pages as outputs - edit the schema, not individual markdown files. Until then, maintain docs by hand.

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
      "x-style-types": ["FlexStyleType"]
    }
  }
}
```

Demo links live in **`scripts/style-demos.json`**, not inline `x-demo` on schema properties.

Use `x-*` extension fields for codegen metadata: `x-style-types`, `x-type-refs`, `x-internalWire` (catalog only), processor, part/state applicability, confidence (`code` | `doc` | `test` | `demo`). Never add internal middleware keys to `properties`.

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

**Known gaps to capture in the bootstrap draft** (fix in schema manually; mirror in hand-written `*StyleType` when user-facing):

| File | Notes |
|------|--------|
| `trans.ts` | `transition-*`, `transform-origin`; enums from `transitionProperty`, `timing_function` |
| `background.ts` / `post.ts` | `background-image`, `arc-image` |
| `flex.ts` | `align-content` vs `flexAlignObj` |

Hand-written pipe exports should include post-process keys (`background-image`, `arc-image`, `transition-*`) even though some are not in pipe `obj` maps. Run **`style_type_gap_report.py`** after edits.

After bootstrap: **manually edit** `scripts/style-schema.json`. **Do not enable** phases 10-11 until schema value types and descriptions are stable.

**Exit criteria (bootstrap):** draft schema lists every user-writable key from pipes/post and enum/map sources; ready for manual pass.

---

## Hand-written `*StyleType` maintenance

**Phase 9b - in progress.** Until phase 10, pipe files own export types; `index.ts` builds `StyleProps` from their intersection.

| Task | Tool / location |
|------|-----------------|
| Add missing keys to pipe `*StyleType` | Edit `src/render/react/core/style/pipe/*.ts` |
| Verify vs runtime collector | `python scripts/style_type_gap_report.py` |
| Optional strict key check | `python scripts/style_type_tsc_report.py` + `style/tsconfig.json` |
| Post-process keys | `background-image`, `arc-image` on `BackgroundStyleType` / `ArcStyleType` (used in `post.ts`) |
| App-facing union | `export type StyleProps = StyleType \| StyleType[]` in `index.ts` |

Do **not** import generated types into pipe processors. Schema `x-style-types` documents which export type owns each key - use it when editing hand-written types.

---

## Generate `*StyleType` from schema

**Phase 10 - Planned.** `style_types_gen.py` was prototyped and **removed**; do not re-add until schema `$defs`, `x-style-types`, and hand-written pipe types agree. When re-implemented, it reads `scripts/style-schema.json` and emits:

- `export type XxxStyleType = { ... }` per pipe module, or a single generated file (previous prototype used `style-types.generated.ts` - **not** used at runtime today)
- Optionally replace the `StyleProps` union in `index.ts` - **pipes keep hand-written export types** until migration is explicit

Rules:

- Schema `properties` -> TS optional keys; JSON Schema `enum` / `oneOf` -> TS unions.
- Respect `x-category`, layout conditionals (`display: flex|grid`) as typed intersections or generated guards.
- Pipes keep **runtime transform logic** (`FlexStyle`, `TransStyle`, ...); only **types** may be generated later.
- **`yarn gen:all`:** run via `STYLE_OUTPUT_GENERATORS` in `codegen.py` - **last** step, **opt-in** (empty until ready). Must **not** re-run `style_schema_collect.py` unless `--bootstrap` is passed.

---

## Generate style docs from schema

**Phase 11 - Planned.** `scripts/style_doc_gen.py` **exists** but is **disabled** in `codegen.py`. Do not enable until phase 10 (or hand-written types) and schema descriptions are stable. When enabled, it reads `scripts/style-schema.json` and **`scripts/style-demos.json`** and emits **`doc/style/*.md`** - one page per `x-category` (or existing filename map).

Per property, generated docs include:

- `### property-name` heading and schema `description`
- Allowed values from JSON Schema `enum`, `oneOf`, patterns, or shorthand notes (`x-format`)
- `## Demo` section from `style-demos.json` (`test/`, `demo/` paths)
- Usage snippet showing `style={{ ... }}` with documented keys only

Rules:

- Documented keys in `doc/style/` must match schema `properties` exactly; no doc-only keys after doc gen is enabled.
- Long-form prose beyond `description` lives in schema extension fields if needed (e.g. `x-doc-detail`) or in generator templates - not in hand-edited markdown files.
- **`yarn gen:all:check`:** when enabled, fail when generated `doc/style/*.md` is stale vs schema (same as TS types). Runs **last**, after schema validation and `normalize_markdown.py`.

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

### `scripts/codegen.py` order

```python
# gen:all / gen:all:check (simplified)
_run_typecheck()
# lv_conf, style prop/keys, enum alias, migration ...
_run("style_schema_collect.py", *check_flag)  # check mode only
_run("normalize_markdown.py", *check_flag)
_run_style_output_generators(*check_flag)     # LAST; no-op until enabled

STYLE_OUTPUT_GENERATORS: tuple[str, ...] = (
    # "style_types_gen.py",   # phase 10 - script removed; rewrite before enabling
    # "style_doc_gen.py",     # phase 11 - exists; uncomment when ready
)
```

**Not** wired into routine `gen:all`: `style_schema_collect.py --bootstrap` (explicit one-shot only, run by hand).

| Command | Action |
|---------|--------|
| `yarn gen:all` | Validators + hand-maintained codegen; **no** schema overwrite; **no** type/doc gen until enabled |
| `style_schema_collect.py --bootstrap` | One-shot initial schema + catalog + drift report |
| `yarn gen:all:check` | Fail if schema/catalog invalid; type/doc stale checks only when generators enabled |

### Suggested file layout

```text
scripts/
  style_schema_collect.py      # bootstrap + --check (no routine overwrite)
  style_schema_parsers.py        # TS/md/fixture parsers
  style_schema_mapping.py        # processor -> JSON Schema types
  style_schema_catalog.py        # catalog + x-internalWire
  style_schema_doc.py            # markdown miner (bootstrap)
  style_schema_fixture.py        # test/demo miner (bootstrap)
  style_schema_tokens.py         # $defs, x-token-enum normalization
  style_schema_types.py          # x-style-types / x-type-refs bindings
  style_schema_demos.py          # style-demos.json sidecar
  style_schema_json.py           # load/merge schema helpers
  style_type_gap_report.py       # hand-written *StyleType vs collector
  style_type_tsc_report.py         # optional tsc missing-key report
  style-schema.json              # hand-maintained JSON Schema
  style-demos.json               # demo links sidecar
  style-catalog.json             # index (keys, sources, transforms)
  style_doc_gen.py               # phase 11 - EXISTS, disabled in codegen.py
  style_types_gen.py             # phase 10 - REMOVED; rewrite before enable
```

Reuse shared helpers from `scripts/codegen_utils.py` where useful; TS/md parsing stays local to the collector.

---

## Agent-assisted enrichment

Run **during bootstrap** after the script produces `scripts/style-drift-report.json` and a draft schema. After steady state, edit **schema `description` and metadata**; **planned:** regenerate docs via `style_doc_gen.py` - until then, maintain `doc/style/*.md` by hand.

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

## Known gaps (ongoing)

1. **Schema value types** - some bootstrap enums still wrong (e.g. shared border enums on unrelated props); fix in schema manually
2. **Hand-written vs schema** - keep pipe `*StyleType` aligned via `style_type_gap_report.py`
3. **Internal middleware** - pipe batch wire and `StyleManager::styles`; must not appear in user schema
4. **Conditional keys** - flex/grid require `display`
5. **Component parts** - `STYLE_TYPE.PART_*` on Arc, Chart, ProgressBar, etc.
6. **Shorthand grammars** - `transform`, `transition-*`, `padding`, grid templates
7. **Doc/code mismatches** - resolve in schema; docs hand-maintained until phase 11
8. **Strict typing** - optional `noImplicitAny` on style module (`style/tsconfig.json`) to harden pipe types

---

## Success criteria

- [x] Bootstrap produces initial `scripts/style-schema.json` covering runtime user keys and enum/map sources
- [x] Hand-written pipe `*StyleType` exports cover collector bindings (`style_type_gap_report.py` clean)
- [x] `StyleProps` union in `index.ts` (no `style-types.generated.ts`)
- [x] `doc/style/*.md` hand-maintained (generated doc pass reverted)
- [ ] **Planned:** rewrite `style_types_gen.py` and enable in `STYLE_OUTPUT_GENERATORS`
- [ ] **Planned:** enable `style_doc_gen.py` in `STYLE_OUTPUT_GENERATORS`
- [x] No internal middleware key in `scripts/style-schema.json` `properties`
- [x] Routine `yarn gen:all` does not overwrite hand-edited schema
- [x] Hand-written `StyleProps` supports `StyleProps | StyleProps[]` as used in `setStyle`
- [x] Demo links in `scripts/style-demos.json` sidecar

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
| 9b. Hand-written `*StyleType` + gap report | Small | **Current focus** - keep pipe exports complete |
| 10. Fixture miner (`test/`, `demo/`) | Optional | Done (bootstrap) |
| 11. **`style_types_gen.py`** | Large | **Planned** - rewrite; enable last in `codegen.py` |
| 12. **`style_doc_gen.py`** | Medium | **Planned** - script exists; enable last in `codegen.py` |

**Current focus:** manual schema polish (step 2), hand-written types (9b), agent enrichment (8). **Steps 11-12** only after schema value types and descriptions stabilize - uncomment `STYLE_OUTPUT_GENERATORS` entries one at a time.
