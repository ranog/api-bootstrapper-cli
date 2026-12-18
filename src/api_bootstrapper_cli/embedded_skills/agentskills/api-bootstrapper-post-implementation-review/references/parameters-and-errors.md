# Parameters and Errors

## Inputs

- Current branch and a reliable base, or another explicitly supplied change scope.
- Available requirements, contracts, and Spec Kit artifacts.
- Project test commands and `[tool.mutmut]` configuration in `pyproject.toml`.

## Limits

- Unknown base or mixed local changes: state what can be attributed to the demand; do not invent a diff.
- Mutmut runs only the configured unit selection by default. A survivor with no relevant unit test may still be covered by integration tests; verify before classifying it.
- Failed clean or stats run: diagnose the setup and do not report survivor counts as trustworthy.
- Partial mutation run: report the selected pattern and processed mutants; do not present a repository-wide mutation score.
- Environment or external-service failures: separate them from regressions and identify the unverified behavior.
