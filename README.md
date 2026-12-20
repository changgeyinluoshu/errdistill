# errdistill

**Distill 50,000 lines of failing CI logs into the 200 lines that actually matter — for humans and AI agents.**

把几万行测试/构建失败日志，蒸馏成 200 行：只留失败用例、首个错误和关键堆栈，并报告省了多少 token。

Your coding agent reads 50,000 lines of test output to find one assertion failure. So do you. errdistill keeps only what matters:

- ❌ Failed test cases with expected vs. actual diffs
- 🎯 The first error, with its stack trace
- 📊 A compression report: lines and estimated tokens saved
- 🔗 Original line numbers for every kept block, so you can jump back

Local-first. Zero dependencies. No API key. No LLM. Nothing leaves your machine.

## Usage

```bash
npm test 2>&1 | errdistill
pytest 2>&1 | errdistill --max-lines 200
errdistill ci.log --json
python3 errdistill.py examples/pytest.log   # try it from a clone, no install
```

## Measured on the bundled examples

| Example | Original | Distilled | Tokens saved (est.) |
| --- | ---: | ---: | ---: |
| `examples/pytest.log` | 3,005 lines | 32 lines | ~98.9% |
| `examples/jest.log` | 1,212 lines | 17 lines | ~98.6% |
| `examples/go-test.log` | 1,805 lines | 10 lines | ~99.4% |

> The bundled examples are synthetic logs shaped like real runner output.
> Replacing them with real, desensitized CI logs is on the roadmap.

## Supported log formats

pytest · Jest / Vitest · Go test · Cargo · GitHub Actions · generic fallback
(auto-detected; force one with `--format`)

## Agent Skill

`skill/SKILL.md` teaches a coding agent to distill failing test output
automatically instead of flooding its context window.

## Roadmap

- [ ] Real-world example logs (desensitized) + before/after demo GIF
- [ ] Maven / Gradle format
- [ ] Publish to PyPI (`pipx run errdistill` / `uvx errdistill`)
- [ ] `--from-clipboard`

## License

MIT
