# Agent force hints

Cursor rules: [`rules/`](rules/) (symlinked from `.cursor/rules/`; gitignored in main repo).

| Rule | Scope |
|------|-------|
| [doc-wiki](rules/doc-wiki) | Plan location, format, links, normalize |
| [no-auto-recover-deletions](rules/no-auto-recover-deletions) | Never restore deleted files without asking |
| [build-and-test](rules/build-and-test) | Codegen, verify, bundle, native build |
| [commit-with-detailed-message](rules/commit-with-detailed-message) | Commits when user asks |

Human-readable plan detail stays in [Home.md](Home.md#plan-conventions) - rules point there, not duplicate it.
