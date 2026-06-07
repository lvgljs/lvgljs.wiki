# Style Schema Collector Plan

Generate a **style key-value JSON Schema** (and companion catalog) by collecting from `doc/style/` and `src/render/react/`. Use deterministic scripts for keys, types, and transforms; use an agent only for descriptions, doc normalization, and drift resolution.

**Related plans:** [Style System Refactor](Style-System-Refactor) (batch channel, `style_prop_manifest.json`, codegen), [Style Refactor Migration Checklist](Style-Refactor-Migration-Checklist).

**Deferred overlap:** [TODO](TODO) items *Unknown style object keys* and *Per-component style applicability* can consume generated `STYLE_INPUT_KEYS` / component allowlists once this plan produces the schema catalog.

Editing rules: [Home - Plan conventions](Home#plan-conventions).

**After every edit to this plan**, run markdown normalization from the repo root so punctuation, dashes, and line endings stay CI-valid:

```powershell
python scripts/normalize_markdown.py --root doc/wiki
```

To verify without writing:

```powershell
python scripts/normalize_markdown.py --root doc/wiki --check
```

`normalize_markdown.py` is also run by `yarn gen:all` / `yarn gen:all:check` over `doc/**/*.md`. Do not skip this step when changing phases, tables, or cross-links.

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
| 8 | `schema-test-miner` | [Test fixture miner](#test-fixture-miner-optional) | Real-world style literals from `test/` | Optional |

---

## Context

**JSON Schema scope:** only keys a **user** may put in `style={{ ... }}` (and component `*Style` props). Internal middleware keys are **out of scope** for `style-schema.json`.

| Layer | Location | In user schema? | Role |
|-------|----------|-----------------|------|
| **User CSS input** | `pipe/*.ts` (`*StyleType`), `post.ts`, `style_prop_manifest.json` (`props[].css`, `style_input_keys`) | **Yes** | What app authors type in JSX |
| **Pipeline / batch wire** | Pipes (`StyleAppendProp*`), `payload.batch`, generated `STYLE_PROP` | **No** | TS normalizes user CSS -> numeric batch entries |
| **Native middleware** | `style.cpp` batch handlers, legacy `StyleManager::styles` string map (removed in batch-only path) | **No** | C++ applies batch; users never see these key names |

Users write CSS-like names (`flex-direction`, `width`, `background-color`). They do **not** write `flex-flow`, `width_pct`, `grid-template`, or `LV_STYLE_*` prop IDs. Those exist only inside the pipeline and native layer.

`StyleSheet.pipeline([...])` in `src/render/react/core/style/index.ts` runs transformers. `PostProcessStyle` in `post.ts` handles side-effect props (`background-image`, `arc-image`). `setStyle` accepts `StyleProps | StyleProps[]`.

Docs in `doc/style/` are human-written and **inconsistent** (prose lists, `###` headings, inline `\|` unions, demo links). Code in `pipe/*.ts` and `style_prop_manifest.json` are the **authoritative** user-key sources; docs are supplementary and often lag.

`codegen.py` already references style codegen scripts (`style_prop_gen.py`, `style_keys_gen.py`, validators). This plan adds a **schema collector** that unifies doc + user-input code into one JSON Schema artifact. Existing native/batch validators (`style_migration_check.py`, manifest native sections) stay separate - they guard internal wiring, not the public CSS surface.

---

## Goal and deliverables

### Primary outputs

```text
generated/style-schema.json       # JSON Schema Draft 2020-12
generated/style-catalog.json      # Machine-readable index (keys, sources, transforms)
generated/style-drift-report.json # Doc vs user-input code mismatches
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
      "x-transform": { "internalWire": "flex-flow", "processor": "FlexStyle", "userWritable": true },
      "x-category": "flex",
      "x-demo": ["test/flex"]
    }
  }
}
```

Use `x-*` extension fields for codegen metadata: internal wire targets (catalog only, not extra schema properties), processor, part/state applicability, confidence (`code` | `doc` | `test`). Never add internal-only keys (`flex-flow`, `width_pct`, batch prop IDs) to `properties`.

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
    MANIFEST[style_prop_manifest.json user css keys]
    TEST[test/** style literals]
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
    NATIVE[style.cpp handlers]
  end

  DOC --> PARSE
  PIPE --> PARSE
  POST --> PARSE
  MANIFEST --> PARSE
  TEST --> PARSE
  PARSE --> MERGE
  MERGE --> SCHEMA[style-schema.json user keys only]
  MERGE --> CATALOG[style-catalog.json incl. x-transform]
  MERGE --> DRIFT[style-drift-report.json]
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

Build `userInputKeys: Set<string>` - the only keys that may appear in `style-schema.json` `properties`.

Sources (in priority order):

1. **`scripts/style_prop_manifest.json`** - `props[].css` and `style_input_keys` (pipe-only inputs such as `grid-template-columns`, `grid-child`, `justify-self`)
2. **`src/render/react/core/style/pipe/*.ts`** - `export type *StyleType` property names
3. **`post.ts`** - user-writable side-effect keys (`background-image`, `arc-image`) even when absent from a `*StyleType`
4. **`doc/style/*.md`** - validation target only; doc-only keys become drift warnings until added to manifest or pipes

**Out of scope for `properties`:** `StyleManager::styles` entries, `width_pct` / `*_pct` suffix keys, `flex-flow`, `grid-template`, `grid-align`, `grid-child` batch tuples, `LV_STYLE_*` / `STYLE_PROP` batch IDs. These are internal middleware; document them only under `style-catalog.json` as `x-internalWire` on the corresponding user key.

Optional maintainer cross-check (separate from schema generation): assert every `x-internalWire` target is handled by existing `style_migration_check.py` / manifest native sections. Do not expose those names to app authors.

---

## TypeScript pipe extractor

**Script:** `scripts/style_schema_collect.py` (section: pipes)

Parse each `src/render/react/core/style/pipe/*.ts`:

| Pattern | Extract |
|---------|---------|
| `export type XxxStyleType = { ... }` | User-facing keys + TS unions |
| `const obj = { key: ProcessXxx }` | Keys + processor (`ProcessPx`, `ProcessEnum`, ...) |
| `const flexAlignObj = { ... }` | Enum value maps |
| `if (style.display !== "flex")` | Conditional applicability |
| `StyleAppendProp*` / batch append sites | Internal wire targets (`x-internalWire` in catalog, not schema properties) |

Also scan:

- `post.ts` - `background-image`, `arc-image` (URL/path/symbol; side-effect props)
- `symbol.ts` - built-in symbol enum for image props
- `trans.ts` - `transform` shorthand string grammar, `transition` props
- `prop.ts` - batch prop IDs and `PROP_VALUE_KIND` when generated

---

## Processor to JSON Schema mapping

| Processor / type | JSON Schema |
|------------------|-------------|
| `ProcessPx` / `NormalizePx` | `number` or `"<n>px"` string |
| `ProcessPxOrPercent` / `PixelOrPercent` | `number \| "<n>%" \| "<n>px" \| "auto"` |
| `ProcessEnum({...})` | `enum` from object keys |
| `ProcessColor` / `ColorType` | builtin color names + `#hex` + `rgb()` |
| `ProcessScale` | `number` (0-1 semantic) |
| `ProcessDeg` | `number` or `"<n>deg"` |
| `NormalizeTime` | `number` or `"<n>ms" \| "<n>s"` |
| `ProcessBoolean` | `boolean` |
| Custom (grid templates) | `string` with `pattern` / `x-format` |

---

## Pipeline transform map

Document composite / non-passthrough mappings in **`style-catalog.json` only** (metadata on user keys, not additional schema properties):

| User key (writable) | Internal wire (not user-facing) | Notes |
|---------------------|---------------------------------|-------|
| `flex-direction` + `flex-wrap` | `flex-flow` (bitmask) | Combined in `FlexStyle` |
| `grid-template-columns/rows` | `grid-template` (array) | Parsed string -> array |
| `transform` | batch transform props | Parsed from CSS string in `trans.ts` |
| `transition` | `payload.transition` | Complex grammar in `trans.ts` |
| `width` / `height` / `left` / `top` with `%` | `*_pct` batch entries | `ProcessPxOrPercent`; user still writes `width: "50%"`, never `width_pct` |

---

## Markdown doc miner

**Script:** `scripts/style_schema_collect.py` (section: docs)

Parse `doc/style/*.md` with lightweight rules:

- `### property-name` headings -> candidate keys
- Bullet lists under 'following value" -> enum candidates
- ` ```js ` / ` ```jsx ` blocks -> literal key extraction via regex `"key":`
- `## Demo` / `test/...` -> `x-demo` links
- Filename -> `x-category` (e.g. `flex.md` -> `flex`)

Doc parser output is **low confidence** (`confidence: "doc"`) until matched to pipe types or manifest.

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
# internal wire consistency: optional, delegated to style_migration_check.py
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
  style_schema_parsers.py      # TS/md/cpp parsers (optional split)
generated/
  style-schema.json
  style-catalog.json
  style-drift-report.json
```

Reuse helpers from `scripts/codegen_utils.py` (`parse_lv_style_prop_names`, `STYLE_PROP_META`, manifest loading).

---

## Agent-assisted enrichment

Run **after** the script produces `style-drift-report.json` and a draft schema.

Agent tasks:

1. **Normalize doc prose** - e.g. `flex.md` says `flex-grow > 1` but type is `IntegerGreaterThanOne`; align description with code.
2. **Fill `description` fields** - summarize `doc/style/*.md` sections per key.
3. **Flag doc bugs** - typos (`supoort`, `boder-post`), missing keys (`background-image` in doc but not in `BackgroundStyleType`).
4. **Propose `doc/style/` edits** - structured fixes, not free-form schema changes.
5. **Component-scoped styles** - scan `src/render/react/components/**/comp.ts` for `indicatorStyle`, `knobStyle`, `scrollbarStyle`; add `x-style-parts` metadata (`STYLE_TYPE.PART_*`).

Reusable agent prompt:

```text
Given style-drift-report.json and doc/style/flex.md, write a one-line description
for each key in properties.flex-direction. Do not add keys not present in pipe/flex.ts
or style_prop_manifest.json.
```

---

## Test fixture miner (optional)

Grep `test/**` for style object literals; attach as `x-examples` and discover undocumented keys used in practice.

---

## Known gaps (flag, do not silently merge)

1. **Doc-only keys** - `background-image` (handled in `post.ts`, may be absent from `BackgroundStyleType`)
2. **Internal-only keys** - `width_pct`, `flex-flow`, `grid-template` (pipeline/batch wire; must not appear in user schema)
3. **Conditional keys** - flex/grid require `display`
4. **Component parts** - `STYLE_TYPE.PART_*` on Arc, Chart, ProgressBar, etc.
5. **Shorthand grammars** - `transform`, `transition` strings
6. **Doc/code mismatches** - grid child props; flex `align-content` default vs type union

---

## Success criteria

- [ ] Every user input key (`*StyleType`, manifest `css` / `style_input_keys`, `post.ts`) appears in `style-schema.json` `properties`
- [ ] No internal-only key (`flex-flow`, `width_pct`, batch prop IDs, `StyleManager::styles` names) appears in `style-schema.json` `properties`
- [ ] `yarn gen:all:check` passes with zero errors (doc-only warnings OK in v1)
- [ ] Every `doc/style/*.md` user key is mapped or listed in `style-drift-report.json`
- [ ] Schema supports `StyleProps | StyleProps[]` as used in `setStyle`
- [ ] `style-catalog.json` `x-internalWire` documents all non-passthrough user -> batch mappings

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
| 8. Test fixture miner | Optional | Real-world examples |
| 9. Generate `StyleProps` from schema | Large | Single source of truth (future) |

**Start with steps 1-2** (`style_schema_collect.py` parsing manifest + `pipe/*.ts`). That yields ~80% of the user-facing schema without touching docs or native middleware.
