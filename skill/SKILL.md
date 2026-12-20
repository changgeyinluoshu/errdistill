---
name: errdistill
description: Distill long failing test/build logs before reading them. Use whenever a test or CI command produces more than ~200 lines of output, so only failures, the first error, and the summary enter context.
---

# errdistill

When running tests or builds, pipe the output through errdistill:

```bash
pytest 2>&1 | errdistill
npm test 2>&1 | errdistill --max-lines 200
errdistill ci.log --json
```

Read the distilled report first. It keeps failed cases, expected vs. actual
diffs, the first error with its stack, and the run summary, each tagged with
original line numbers. Only open the raw log around those line numbers if the
distilled version is not enough to fix the failure.

Supported formats are auto-detected: pytest, unittest, Jest, Node test
runner, Go test, Cargo, tsc, Maven, GitHub Actions. Use `--context N` for
more surrounding lines, `--json` for structured output. errdistill exits 0
by default; do not rely on its exit code to judge test success unless you
pass `--fail-on-error`.
