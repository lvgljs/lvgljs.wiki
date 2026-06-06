# Repeat task: commit with detailed message

**Type:** periodic workflow (not a plan; no milestones).

**Trigger:** user asks to commit - especially *"commit with full detailed message body list"*.

**Frequency:** every time a change set is committed with a structured message.

---

## Steps

### 1. Inspect (parallel)

```powershell
git status
git diff
git diff --cached
git log -10 --oneline
```

Understand modified vs untracked files, full diff, and recent commit message style.

### 2. Stage selectively

**Include:** source, config, docs for this change (including `scripts/normalize_common.py`, `scripts/normalize_commit_msg.py` when updating this workflow).

**Exclude:**

| Kind | Examples |
|------|----------|
| Debug output | `error.txt`, `trace.txt`, `typecheck-output.txt` |
| Temp / local | `_screenshots/`, `.git-commit-msg-tmp.txt` |
| Git helpers | `.git-msg-editor.ps1`, `.git-seq-editor.ps1` |
| Cache | `scripts/__pycache__/` |
| Submodule noise | `deps/txiki` untracked content (unless that is the task) |

```powershell
git add <paths...>
```

### 3. Write message

**Subject** (one line):

```
<type>(<scope>): <short summary>
```

**Body** (blank line after subject):

1. Opening paragraph - why / outcome (1-2 sentences).
2. Named sections - one per layer or concern.
3. Bullet lists - paths, symbols, counts.

Example section layout:

```
Bridge module (src/render/react/core/bridge.ts):
- ...

Component and core module updates:
- ...

TypeScript configuration:
- ...

Build script (build.js):
- ...
```

Checklist:

- [ ] Subject ~72 chars or less
- [ ] Body explains why, not only what
- [ ] Sections match the diff layers
- [ ] No secrets; no unrelated files listed
- [ ] Use ASCII punctuation only (`-`, `'`, `"`); avoid em dash, smart quotes, ellipsis

### 4. Normalize encoding (required)

AI editors and shells can write `.git-commit-msg-tmp.txt` with smart punctuation or
non-UTF-8 bytes. Git then warns *"commit message did not conform to UTF-8"* and stores
mojibake (e.g. em dash becomes `-`).

Run the cross-platform normalizer **after** writing the message, **before** `git commit`:

```bash
python scripts/normalize_commit_msg.py
```

The script (`scripts/normalize_commit_msg.py`, shared rules in `scripts/normalize_common.py` with `normalize_markdown.py`):

- Applies byte-level and Unicode punctuation fixes (em/en dash, smart quotes, ellipsis, mojibake)
- Strips control characters; normalizes newlines
- Rewrites UTF-8 without BOM
- Exits non-zero if any non-ASCII characters remain (fix the message and re-run)

Optional custom path or CI check:

```bash
python scripts/normalize_commit_msg.py --path .git-commit-msg-tmp.txt
python scripts/normalize_commit_msg.py --check
```

### 5. Commit (Windows / PowerShell)

HEREDOC does not work in PowerShell. Write `.git-commit-msg-tmp.txt`, normalize (step 4), then:

```powershell
git commit -F .git-commit-msg-tmp.txt
git status
git log -1 --format=full
```

Do not commit `.git-commit-msg-tmp.txt`.

### 6. Report

- Commit hash and file count
- What was included / excluded
- Push only if user explicitly asks

---

## Safety (every run)

| Rule | |
|------|--|
| Commit only when asked | Never proactive commits |
| No `git config` | |
| No `--no-verify` / `--no-gpg-sign` | Unless user requests |
| No force push to main/master | Warn if requested |
| Hook failed | Fix + **new** commit; do not amend failed commit |
| Amend | Only if user asks, HEAD is yours, not pushed |
| No secrets | `.env`, credentials, tokens |

---

## For AI agents (Cursor)

On *"commit it with full detailed message body list"*:

1. `git status` + `git diff` + `git diff --cached` + `git log` in parallel
2. Stage relevant paths only
3. Subject + layered body in `.git-commit-msg-tmp.txt` (ASCII punctuation only)
4. `python scripts/normalize_commit_msg.py`
5. `git commit -F .git-commit-msg-tmp.txt`
6. Verify with `git log -1 --format=full` (no mojibake, no UTF-8 warning)
7. Do not push unless asked
