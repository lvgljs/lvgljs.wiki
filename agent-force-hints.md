# Agent force hints

Cursor rules: [`rules/`](rules/) (symlinked from `.cursor/rules/`; gitignored in main repo).

| Rule | Scope |
|------|-------|
| [plan-conventions](rules/plan-conventions) | **Mandatory** checklist when creating/editing plan pages |
| [doc-wiki](rules/doc-wiki) | Plan location, format, links, normalize |
| [questions-answer-only](rules/questions-answer-only) | Questions (incl. where/why/review) -> answer only, no edits unless asked |
| [no-auto-recover-deletions](rules/no-auto-recover-deletions) | Never restore deleted files without asking |
| [build-and-test](rules/build-and-test) | Codegen, verify, bundle, native build |
| [commit-with-detailed-message](rules/commit-with-detailed-message) | Commits when user asks |

Plan format spec: [plan-conventions](rules/plan-conventions) (single source). [Home.md](Home) indexes plans and general wiki links.
