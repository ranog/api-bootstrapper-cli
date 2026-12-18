---
name: api-bootstrapper-post-implementation-review
description: Audit a completed implementation in this repository against requirements, tests, architecture, and public contracts. Use when the user asks for a post-implementation review, targeted mutation testing with Mutmut, investigation of surviving mutants, and a final quality report without PR changes.
---
# API Bootstrapper Post Implementation Review

Read `AGENTS.md` and the complete `references/workflow.md` before auditing. Use `references/parameters-and-errors.md` for scope and environment limits. The implementation is already complete; do not recreate a TDD history.

1. Establish the actual branch diff and identify the changed behavior and relevant Spec Kit artifacts.
2. Run applicable tests and quality checks before Mutmut. Distinguish product failures from environment limits.
3. Run targeted mutations in affected production modules. Inspect surviving, uncovered, timed-out, and equivalent mutants against observable contracts.
4. Add a behavior test for real gaps; use a failing regression test before correcting a production defect. Rerun affected tests and mutations.
5. Report the exact mutation scope, counts, findings, residual risks, and validation evidence.

This audit is local. Do not commit, push, or change the PR, including comments. Ask `Proceed? (yes/no)` only if a necessary action falls outside the user's current authorization; continue independent audit work. Do not ask again for authorized corrections or validations.
