# Changelog

## 0.2.0 — 2026-12-20

- New log formats: Python `unittest`, Node.js built-in test runner
  (`node --test`), TypeScript `tsc`, and Maven (Surefire).
- New flags: `--context N` (context lines around each failure) and
  `--fail-on-error` (exit 1 when failures are found; default stays 0 so
  pipelines are not broken).
- Empty input now reports "No input received" instead of looking like a
  clean log; unreadable files exit 2 with a clear message instead of a
  traceback.
- Real example logs generated locally with `python -m unittest` and
  `node --test` join the synthetic pytest/Jest/Go examples.
- Repo infrastructure: GitHub Actions CI (Python 3.10–3.13), CONTRIBUTING
  guide, issue templates.

## 0.1.0 — 2026-12-20

- First release: zero-dependency Python CLI that distills failing
  test/build logs into failures, first error, and summary with original
  line numbers and an estimated token-saving report.
- Formats: pytest, Jest, Go test, Cargo, GitHub Actions, generic fallback.
- Markdown / JSON output, `--max-lines` budget, bundled Agent Skill.
