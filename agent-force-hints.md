# Agent force hints

Canonical Cursor rules live in [`rules/`](rules/). They are symlinked from `.cursor/rules/` (local only; both paths are gitignored in the main repo).

- [no-auto-recover-deletions.mdc](rules/no-auto-recover-deletions.mdc) - do not restore or revert user deletions without explicit approval
- [build-and-test.mdc](rules/build-and-test.mdc) - codegen, verify, bundle, native build, and test smoke (from [Style-System-Refactor](Style-System-Refactor.md))
- [Transition-Property-Origin-None.md](Transition-Property-Origin-None.md) - transition tokens with `x-style-property.origin: none` and `possible_alias` suggestions
