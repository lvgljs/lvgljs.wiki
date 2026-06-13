# CI screenshot baselines and diff

PNG baselines are **not** checked into git. They are published as `.tar.gz` assets on the same [GitHub Release](https://github.com/lvgljs/lvgljs/releases) as the version tag (e.g. `v8.2.0`).

## Directory layout

All screenshot working files live under `_screenshots/` (gitignored). Subdirectories are created automatically when any screenshot script runs:

| Path | Purpose |
|------|---------|
| `_screenshots/capture/` | Test capture PNGs |
| `_screenshots/diff/` | Pixel-diff overlay images |
| `_screenshots/baseline/` | Extracted baseline (from release or Actions) |
| `_screenshots/download/` | Temp dir for `fetch` (release download) |
| `_screenshots/import/` | Downloaded CI artifacts before packaging |
| `_screenshots/packages/` | Packaged `.tar.gz` for release upload |

Defined in `scripts/lib/screenshot-paths.js` (`ensureScreenshotDirs`).

## Scripts

Capture and diff are separate steps - composed in `package.json` or CI:

| Yarn script | Script | Purpose |
|-------------|--------|---------|
| `yarn capture:screenshots` | `scripts/capture-screenshots.js` | Run GUI tests with `--capture` |
| `yarn diff:screenshots` | `scripts/diff-screenshots.js` | Fetch baseline (if env set) + pixel-diff |
| `yarn package:screenshots:baseline` | `scripts/screenshot-baseline.js package` | Download, package, and optionally publish baselines |
| `yarn fetch:screenshots:baseline` | `scripts/screenshot-baseline.js fetch` | Download and extract a baseline only (local) |

### Shared libraries (`scripts/lib/`)

| Module | Role |
|--------|------|
| `screenshot-paths.js` | Path constants; auto-create `_screenshots/` tree |
| `screenshot-baseline-platforms.js` | Parse platform list from `build.yml` |
| `download-screenshot-import.js` | Download combined CI artifact via `gh` (`--tag` / `--run`); clears `_screenshots/import` first |
| `fetch-screenshot-baseline.js` | Download baseline from GitHub Release or Actions run |
| `publish-screenshot-baseline.js` | Upload assets to the existing git tag's GitHub Release |

## Platform list from build.yml

Platforms are the jobs listed in `collect-screenshots.needs`:

```yaml
collect-screenshots:
  needs: [linux-device, linux, macos, windows]
```

`scripts/lib/screenshot-baseline-platforms.js` parses `build.yml` with the `yaml` package, reads `collect-screenshots.needs`, and looks up each job's `lvgljs-test-screenshots-*` upload-artifact name.

After download, the combined artifact layout under `_screenshots/import/` is:

```
_screenshots/import/lvgljs-test-screenshots-linux/
_screenshots/import/lvgljs-test-screenshots-linux-device/
_screenshots/import/lvgljs-test-screenshots-macos/
_screenshots/import/lvgljs-test-screenshots-windows/
```

## End-to-end workflow

1. **Capture** - `yarn capture:screenshots`; each platform job uploads `_screenshots/capture/` (90-day artifact); `collect-screenshots` merges them into `lvgljs-test-screenshots`.
2. **Diff** (optional) - `yarn diff:screenshots --baseline _screenshots/baseline` fetches from release/Actions when env is set, then diffs.
3. **Package** - `yarn package:screenshots:baseline --all` produces one `.tar.gz` per platform under `_screenshots/packages/`.
4. **Publish** - with `--tag`, assets are uploaded to the existing git tag's release; otherwise upload manually with `gh release upload`.

Asset naming: `{job-id}-{filter}.tar.gz` (filter `all` when `SCREENSHOT_DIFF_FILTER` is empty).

## Package baseline (`package:screenshots:baseline`)

### One-command publish from a git tag

```bash
yarn package:screenshots:baseline --all --tag v8.2.0
```

This runs the full pipeline:

1. `git rev-parse` the tag to a commit SHA
2. `gh run list --workflow build.yml --commit <sha>` to find the latest successful run
3. Remove `_screenshots/import`, then `gh run download <run> -n lvgljs-test-screenshots -D _screenshots/import`
4. Package each available platform into `_screenshots/packages/*.tar.gz`
5. Create a GitHub Release on that tag if missing, or update title/notes if it already exists (`--target <sha>` on create only)
6. `gh release upload v8.2.0 --clobber <assets>`

**No new git tag is created** when the tag already exists (e.g. `v8.2.0`). Assets are uploaded to that release (`--clobber`), and the release title/description are refreshed from the current run metadata.

Requires `gh` authenticated with permission to create/upload releases on the repo.

### Package options

| Option | Description |
|--------|-------------|
| `--all` | Package every job in `collect-screenshots.needs` |
| `--platform <id>` | Package a single platform (uses `--from`, default `_screenshots/capture`) |
| `--tag <git-tag>` | Download from CI via tag, package, and upload to that tag's GitHub Release |
| `--run <id>` | Download combined artifact from an explicit Actions run ID (no auto-publish) |
| `--from-root <dir>` | Parent of per-platform import dirs (default: `_screenshots/import`) |
| `--filter <text>` | Only include PNGs whose file name contains this substring |
| `--label <text>` | Manifest label and GitHub Release title (when publishing) |
| `--commit <sha>` | Source commit for manifest (auto-filled from `--tag`) |
| `--branch <name>` | Source branch for manifest |
| `--repo <owner/name>` | GitHub repo for `gh` (default: `GITHUB_REPOSITORY` or `lvgljs/lvgljs`) |
| `--strict` | Fail when any platform from `build.yml` is missing (default: skip with warning) |
| `--no-release` | Skip `gh release create/upload` even when `--tag` is set |
| `--workflow <file>` | Workflow file to read platforms from (default: `.github/workflows/build.yml`) |

### Examples

```bash
# full pipeline: download + package + publish to v8.2.0 release
yarn package:screenshots:baseline --all --tag v8.2.0 \
  --label "Screenshot baseline v8.2.0" --branch develop/v8.3.1

# download + package only (inspect assets before publishing)
yarn package:screenshots:baseline --all --tag v8.2.0 --no-release

# chart tests only
yarn package:screenshots:baseline --all --tag v8.2.0 --filter chart

# download by run ID, manual upload
yarn package:screenshots:baseline --all --run 27415518550 --filter chart \
  --label "LVGL 8.3" --commit 69f0c60 --branch develop/v8.3.1
gh release upload v8.3.1 _screenshots/packages/*.tar.gz

# package from already-downloaded artifacts
yarn package:screenshots:baseline --all --from-root _screenshots/import
```

### Missing platforms

If a platform job failed in CI and its screenshots are absent from the combined artifact, packaging **skips** that platform with a warning and continues (exit 0 if at least one platform was packaged). Use `--strict` to fail instead:

```bash
yarn package:screenshots:baseline --all --tag v8.2.0 --strict
```

## Fetch baseline (`fetch:screenshots:baseline`)

Download and extract a single platform baseline from an existing GitHub Release:

```bash
yarn fetch:screenshots:baseline --release v8.3.1 --platform linux --filter chart
```

| Option | Description |
|--------|-------------|
| `--release <tag>` | Release tag (e.g. `v8.3.1`) |
| `--platform <id>` | Derive asset name from platform + filter |
| `--asset <file>` | Explicit asset name (e.g. `linux-chart.tar.gz`) |
| `--filter <text>` | Filter suffix in asset name (default: `SCREENSHOT_DIFF_FILTER` or `all`) |
| `--out <dir>` | Extract here (default: `_screenshots/baseline`) |
| `--repo <owner/name>` | GitHub repo |

## Enable diff in CI

Set env vars in `.github/workflows/build.yml`:

```yaml
env:
  SCREENSHOT_DIFF_BASELINE_RELEASE: 'v8.3.1'
  SCREENSHOT_DIFF_FILTER: 'chart'
```

Linux job: `yarn capture:screenshots` then `yarn diff:screenshots` (fetch + compare in one step). On mismatch, `_screenshots/diff/` is uploaded as `lvgljs-screenshot-diffs-linux` (14-day retention).

Other env vars:

| Variable | Purpose |
|----------|---------|
| `SCREENSHOT_DIFF_BASELINE_RELEASE` | Release tag to fetch baseline from |
| `SCREENSHOT_DIFF_BASELINE_ASSET` | Override asset name (default: `<job>-<filter>.tar.gz`) |
| `SCREENSHOT_DIFF_BASELINE_RUN_ID` | Fallback: download from Actions run instead of release |
| `SCREENSHOT_DIFF_FILTER` | Substring filter for capture and diff |

## Local capture and diff

```bash
yarn capture:screenshots chart

# with baseline already in _screenshots/baseline:
yarn diff:screenshots --baseline _screenshots/baseline chart

# or fetch baseline from release first:
yarn fetch:screenshots:baseline --release v8.3.1 --platform linux --filter chart
yarn diff:screenshots --baseline _screenshots/baseline chart
```
