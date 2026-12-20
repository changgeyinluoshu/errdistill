#!/usr/bin/env python3
"""errdistill — distill failing test/build logs into the lines that matter.

Zero-dependency, local-first. No LLM, no API key, nothing leaves your machine.

Usage:
    npm test 2>&1 | errdistill
    pytest 2>&1 | errdistill --max-lines 200
    errdistill ci.log --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field

__version__ = "0.2.0"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
TIMESTAMP_RE = re.compile(
    r"^\s*\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\]?\s*"
)
PROGRESS_RE = re.compile(r"^\s*[\[\(]?\s*\d{1,3}%\s*[\]\)]?\s*[#=\->\s]*$")

FORMAT_HINTS = [
    ("pytest", [r"=+ test session starts =+", r"collected \d+ items", r"short test summary info"]),
    ("jest", [r"\bTest Suites:", r"^\s*FAIL\s+\S+\.(?:test|spec)\.", r"●.*›"]),
    ("go-test", [r"^--- FAIL:", r"^=== RUN\s", r"^FAIL\s+\S+\s+[\d.]+s"]),
    ("cargo", [r"running \d+ tests", r"^error\[E\d+\]", r"test result: (?:ok|FAILED)"]),
    ("github-actions", [r"^##\[error\]", r"^##\[group\]", r"Process completed with exit code"]),
    ("unittest", [r"^Ran \d+ tests? in [\d.]+s", r"^(?:FAIL|ERROR): \S+ \(", r"^FAILED \((?:failures|errors)="]),
    ("node-test", [r"^ℹ (?:tests|pass|fail) \d+", r"^✖ failing tests:", r"^[✔✖] "]),
    ("tsc", [r"error TS\d+:", r"^Found \d+ errors?(?: in \d+ files?)?\.?$", r"^\S+\.tsx?\(\d+,\d+\): error"]),
    ("maven", [r"^\[INFO\] BUILD (?:SUCCESS|FAILURE)", r"^\[ERROR\] ", r"Tests run: \d+, Failures: \d+"]),
]

# Lines that mark a failure worth keeping, per format (generic = fallback).
FAILURE_RES = {
    "pytest": [r"^FAILED\s", r"^_{3,}.*_{3,}$", r"^E\s{2,}", r"AssertionError"],
    "jest": [r"^\s*FAIL\s", r"^\s*●\s", r"expect\(.*\)\.", r"^\s*(?:Expected|Received):"],
    "go-test": [r"^--- FAIL:", r"^\s*\S+\.go:\d+:", r"^panic:"],
    "cargo": [r"^error(?:\[E\d+\])?:", r"^test .* FAILED$", r"panicked at"],
    "github-actions": [r"^##\[error\]", r"\bError:", r"Process completed with exit code [1-9]"],
    "unittest": [r"^(?:FAIL|ERROR): ", r"\.\.\. (?:FAIL|ERROR)$", r"AssertionError", r"^FAILED \("],
    "node-test": [r"^✖ ", r"AssertionError", r"^\s+actual:", r"^\s+expected:"],
    "tsc": [r"error TS\d+:", r"^\S+\.tsx?\(\d+,\d+\): error"],
    "maven": [r"^\[ERROR\] ", r"Tests run: \d+, Failures: [1-9]", r"^\[INFO\] BUILD FAILURE", r"<<< (?:FAILURE|ERROR)!"],
    "generic": [
        r"\b(?:ERROR|Error|error|FATAL|Fatal|Exception|Traceback|panic|FAILED|FAIL)\b",
    ],
}

SUMMARY_RE = re.compile(
    r"(?:\d+\s+(?:passed|failed|skipped|errors?|warnings?)|"
    r"(?:^|\s)Tests?:\s|Test Suites:|test result:|BUILD (?:FAILED|FAILURE|SUCCESS)|"
    r"Ran \d+ tests? in|^(?:FAILED|OK)(?: \(|$)|^ℹ (?:tests|pass|fail) \d+|"
    r"Found \d+ errors?|Tests run: \d+, Failures: \d+|"
    r"^(?:FAIL|ok)\s+\S+\s+[\d.]+s|exit code)",
    re.IGNORECASE,
)
STACK_RE = re.compile(
    r"(?:^\s+at\s+\S|^\s+File \"[^\"]+\", line \d+|^\s*\S+\.(?:go|rs|py|js|ts|java):\d+|^\s+-->\s)"
)


@dataclass
class Block:
    title: str
    lines: list[tuple[int, str]] = field(default_factory=list)  # (lineno, text)


@dataclass
class Distilled:
    fmt: str
    original_lines: int
    original_chars: int
    failures: list[Block]
    first_error: Block | None
    summary: list[tuple[int, str]]

    @property
    def has_failures(self) -> bool:
        return bool(self.failures)

    @property
    def kept_lines(self) -> int:
        n = sum(len(b.lines) for b in self.failures) + len(self.summary)
        if self.first_error:
            n += len(self.first_error.lines)
        return n

    def stats(self) -> dict:
        kept_chars = sum(len(t) + 1 for b in self.failures for _, t in b.lines)
        kept_chars += sum(len(t) + 1 for _, t in self.summary)
        if self.first_error:
            kept_chars += sum(len(t) + 1 for _, t in self.first_error.lines)
        return {
            "format": self.fmt,
            "original_lines": self.original_lines,
            "distilled_lines": self.kept_lines,
            "original_tokens_est": max(1, self.original_chars // 4),
            "distilled_tokens_est": max(1, kept_chars // 4),
            "token_saving_pct": round(
                100 * (1 - kept_chars / self.original_chars), 1
            )
            if self.original_chars
            else 0.0,
            "failure_blocks": len(self.failures),
        }


def clean(raw: str) -> list[str]:
    lines = []
    for line in raw.replace("\r\n", "\n").split("\n"):
        # Progress bars redraw with \r; keep only the final state.
        line = line.split("\r")[-1]
        line = ANSI_RE.sub("", line)
        line = TIMESTAMP_RE.sub("", line)
        if PROGRESS_RE.match(line):
            continue
        lines.append(line.rstrip())
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def detect_format(lines: list[str]) -> str:
    text = "\n".join(lines[:400]) + "\n" + "\n".join(lines[-200:])
    best, best_score = "generic", 0
    for fmt, hints in FORMAT_HINTS:
        score = sum(1 for h in hints if re.search(h, text, re.MULTILINE))
        if score > best_score:
            best, best_score = fmt, score
    return best


def _is_failure_line(line: str, patterns: list[re.Pattern]) -> bool:
    return any(p.search(line) for p in patterns)


def extract(lines: list[str], fmt: str, context: int = 3, max_block: int = 40) -> Distilled:
    patterns = [re.compile(p) for p in FAILURE_RES.get(fmt, FAILURE_RES["generic"])]
    if fmt != "generic":
        patterns += [re.compile(p) for p in FAILURE_RES["generic"][:1]]

    # Indices worth keeping: failure lines plus a little context and the
    # stack frames that follow them.
    keep: set[int] = set()
    failure_idx: list[int] = []
    for i, line in enumerate(lines):
        if line.strip() and _is_failure_line(line, patterns):
            failure_idx.append(i)
            keep.update(range(max(0, i - context), min(len(lines), i + context + 1)))
            j = i + 1
            while j < len(lines) and j <= i + 15 and (
                STACK_RE.search(lines[j]) or lines[j].startswith((" ", "\t"))
            ):
                keep.add(j)
                j += 1

    # Group kept indices into blocks, splitting on gaps; fold exact repeats.
    blocks: list[Block] = []
    for i in sorted(keep):
        if not lines[i].strip():
            continue
        if blocks and i - blocks[-1].lines[-1][0] <= context + 2:
            blocks[-1].lines.append((i + 1, lines[i]))
        else:
            blocks.append(Block(title=lines[i].strip()[:100], lines=[(i + 1, lines[i])]))
    for b in blocks:
        b.lines = _fold_repeats(b.lines)[:max_block]

    first_error = None
    if failure_idx:
        i = failure_idx[0]
        seg = [(n + 1, lines[n]) for n in range(i, min(len(lines), i + 12))
               if lines[n].strip()]
        first_error = Block(title="First error", lines=_fold_repeats(seg))

    tail = lines[-60:]
    summary = [
        (i + 1, line)
        for i, line in enumerate(tail, start=max(0, len(lines) - 60))
        if SUMMARY_RE.search(line) and not re.search(r"\bPASSED\b.*\[\s*\d+%\]", line)
    ]
    return Distilled(
        fmt=fmt,
        original_lines=len(lines),
        original_chars=sum(len(l) + 1 for l in lines),
        failures=blocks,
        first_error=first_error,
        summary=_fold_repeats(summary),
    )


def _fold_repeats(pairs: list[tuple[int, str]]) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    seen: dict[str, int] = {}
    for lineno, text in pairs:
        key = text.strip()
        if key in seen and len(key) > 20:
            idx = seen[key]
            n, t = out[idx]
            m = re.search(r"\(×(\d+)\)$", t)
            count = int(m.group(1)) + 1 if m else 2
            out[idx] = (n, re.sub(r"\s*\(×\d+\)$", "", t) + f"  (×{count})")
        else:
            seen[key] = len(out)
            out.append((lineno, text))
    return out


def render_markdown(d: Distilled, max_lines: int) -> str:
    s = d.stats()
    head = [
        f"## errdistill: {s['original_lines']:,} → {s['distilled_lines']} lines "
        f"(~{s['token_saving_pct']}% fewer tokens, format: {s['format']})",
        "",
    ]
    body: list[str] = []
    if d.first_error:
        body += ["### 🎯 First error", "```"]
        body += [f"L{n}: {t}" for n, t in d.first_error.lines]
        body += ["```", ""]
    if d.failures:
        body.append(f"### ❌ Failures ({len(d.failures)} block(s))")
        for b in d.failures:
            body += ["```"] + [f"L{n}: {t}" for n, t in b.lines] + ["```"]
        body.append("")
    if d.summary:
        body += ["### 📊 Summary", "```"]
        body += [f"L{n}: {t}" for n, t in d.summary]
        body += ["```"]
    if d.original_lines == 0:
        body.append("No input received — pipe a log in, e.g. `pytest 2>&1 | errdistill`.")
    elif not d.failures:
        body.append("No failures detected — the log looks clean. 🎉")
    out = head + body
    if len(out) > max_lines:
        out = out[: max_lines - 1] + [
            f"… truncated to {max_lines} lines (raise with --max-lines)"
        ]
    return "\n".join(out) + "\n"


def render_json(d: Distilled) -> str:
    def block(b: Block | None):
        if b is None:
            return None
        return {"title": b.title,
                "lines": [{"line": n, "text": t} for n, t in b.lines]}

    return json.dumps(
        {
            "stats": d.stats(),
            "first_error": block(d.first_error),
            "failures": [block(b) for b in d.failures],
            "summary": [{"line": n, "text": t} for n, t in d.summary],
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="errdistill",
        description="Distill failing test/build logs into the lines that matter.",
    )
    ap.add_argument("file", nargs="?", help="log file (default: stdin)")
    ap.add_argument("--json", action="store_true", help="structured JSON output")
    ap.add_argument("--max-lines", type=int, default=200, help="output line budget")
    ap.add_argument("--context", type=int, default=3,
                    help="context lines kept around each failure (default: 3)")
    ap.add_argument("--fail-on-error", action="store_true",
                    help="exit 1 when failures are found (default: always exit 0, "
                         "so pipelines are not broken)")
    ap.add_argument("--format", choices=[f for f, _ in FORMAT_HINTS] + ["generic"],
                    help="force log format instead of auto-detecting")
    ap.add_argument("--version", action="version", version=f"errdistill {__version__}")
    args = ap.parse_args(argv)

    if args.context < 0:
        ap.error("--context must be >= 0")
    if args.max_lines < 1:
        ap.error("--max-lines must be >= 1")
    if args.file:
        try:
            with open(args.file, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
        except OSError as exc:
            print(f"errdistill: cannot read {args.file}: {exc.strerror or exc}",
                  file=sys.stderr)
            return 2
    else:
        raw = sys.stdin.read()

    lines = clean(raw)
    fmt = args.format or detect_format(lines)
    distilled = extract(lines, fmt, context=args.context)
    sys.stdout.write(
        render_json(distilled) if args.json
        else render_markdown(distilled, args.max_lines)
    )
    return 1 if (args.fail_on_error and distilled.has_failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
