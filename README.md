# errdistill

[![CI](https://github.com/changgeyinluoshu/errdistill/actions/workflows/ci.yml/badge.svg)](https://github.com/changgeyinluoshu/errdistill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Distill 50,000 lines of failing CI logs into the 200 lines that actually matter — for humans and AI agents.**

把几万行测试/构建失败日志，蒸馏成 200 行：只留失败用例、首个错误和关键堆栈，并报告省了多少 token。

Your coding agent reads 50,000 lines of test output to find one assertion failure. So do you. errdistill keeps only what matters:

- ❌ Failed test cases with expected vs. actual diffs
- 🎯 The first error, with its stack trace
- 📊 A compression report: lines and estimated tokens saved
- 🔗 Original line numbers for every kept block, so you can jump back

Local-first. Zero dependencies. No API key. No LLM. Nothing leaves your machine.

## Install

Not on PyPI yet — install from Git (Python 3.10+):

```bash
pipx install git+https://github.com/changgeyinluoshu/errdistill
# or: pip install git+https://github.com/changgeyinluoshu/errdistill
```

Once published to PyPI, `pipx run errdistill` / `uvx errdistill` will work
with no install step (on the roadmap).

Or skip installing entirely — it's a single file:

```bash
git clone https://github.com/changgeyinluoshu/errdistill
python3 errdistill/errdistill.py errdistill/examples/unittest.log
```

尚未发布到 PyPI，先用上面的 git 方式安装；也可以克隆下来直接跑单文件。

## Usage

```bash
npm test 2>&1 | errdistill
pytest 2>&1 | errdistill --max-lines 200
errdistill ci.log --json
errdistill ci.log --context 5        # more context around each failure
errdistill ci.log --fail-on-error    # exit 1 if failures found (for CI gates)
```

By default errdistill always exits 0, so piping test output through it never
breaks your pipeline; `--fail-on-error` opts into a failing exit code.

## Demo

![errdistill demo](assets/demo.gif)

Real output on the bundled `examples/unittest.log` (generated locally with
`python -m unittest`, 302 tests, 2 failures):

````markdown
## errdistill: 323 → 29 lines (~90.4% fewer tokens, format: unittest)

### 🎯 First error
```
L301: test_expired_token_rejected (test_cart.TestCart.test_expired_token_rejected) ... FAIL
L302: test_total_with_discount (test_cart.TestCart.test_total_with_discount) ... FAIL
L305: FAIL: test_expired_token_rejected (test_cart.TestCart.test_expired_token_rejected)
L308:   File "tests/test_cart.py", line 308, in test_expired_token_rejected
L310: AssertionError: False is not true : expired token was accepted
```
````

## Measured on the bundled examples

Token counts are estimates (~4 chars/token), measured with
`errdistill <example> --json` on this repo's examples:

| Example | Kind | Original | Distilled | Tokens saved (est.) |
| --- | --- | ---: | ---: | ---: |
| `examples/unittest.log` | real (`python -m unittest`) | 323 lines | 29 lines | ~90.4% |
| `examples/node-test.log` | real (`node --test`) | 232 lines | 34 lines | ~87.3% |
| `examples/pytest.log` | synthetic | 3,005 lines | 34 lines | ~98.8% |
| `examples/jest.log` | synthetic | 1,212 lines | 19 lines | ~98.4% |
| `examples/go-test.log` | synthetic | 1,805 lines | 12 lines | ~99.3% |

> The unittest and node-test examples are real runner output generated
> locally (paths normalized). The pytest/Jest/Go examples are synthetic
> logs shaped like real runner output; replacing them with real,
> desensitized CI logs is on the roadmap. Short real logs compress less
> dramatically than long synthetic ones — that's expected: the fixed cost
> of failures + summary dominates.

## Supported log formats

pytest · Python unittest · Jest · Node.js test runner · Go test · Cargo ·
TypeScript (tsc) · Maven · GitHub Actions · generic fallback
(auto-detected; force one with `--format`)

支持 pytest、unittest、Jest、Node 内置 test runner、Go test、Cargo、
TypeScript (tsc)、Maven、GitHub Actions，认不出来时走通用规则。

## Agent Skill

`skill/SKILL.md` teaches a coding agent to distill failing test output
automatically instead of flooding its context window.

## Roadmap

- [x] Real-world example logs (unittest, node-test)
- [x] Maven format
- [x] Before/after demo GIF
- [ ] More real-world example logs (desensitized)
- [ ] Gradle / Vitest / Playwright formats
- [ ] Publish to PyPI (`pipx run errdistill` / `uvx errdistill`)
- [ ] `--from-clipboard`

## Contributing

Adding a log format is two small regex tables — see
[CONTRIBUTING.md](CONTRIBUTING.md). Bug reports and format requests have
issue templates; a desensitized sample log is the most useful thing you can
attach.

## License

MIT
