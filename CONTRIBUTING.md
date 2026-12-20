# Contributing to errdistill

Thanks for helping! errdistill is a zero-dependency, single-file Python CLI.
That constraint is a feature — please keep it: **standard library only, no
new runtime dependencies.**

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

No install step needed. Try the CLI on the bundled examples:

```bash
python3 errdistill.py examples/unittest.log
python3 errdistill.py examples/node-test.log --json
```

## Add support for a new log format (most wanted!)

A format is just two small regex tables in `errdistill.py`:

1. **`FORMAT_HINTS`** — 2–3 patterns that *identify* the format (banner
   lines, summary lines). These are matched against the head and tail of the
   log; the format with the most hits wins.
2. **`FAILURE_RES`** — patterns for lines that *mark a failure* worth
   keeping (failed test names, assertion diffs, error headers). Context and
   stack frames around them are kept automatically.

Then:

3. Add a sample log to `examples/<format>.log`. A real, desensitized log is
   best; a synthetic one shaped like real output is fine if you say so in
   the PR. **Strip secrets, tokens, usernames and absolute home paths.**
4. Add a test in `tests/test_errdistill.py` asserting the format is detected
   and the key failure line survives distillation.
5. Update the format list in `README.md` and add a `CHANGELOG.md` entry.

Check your patterns don't steal other formats' logs: run the full test suite,
which distills every bundled example.

## Report a bug / request a format

Use the issue templates. For bugs, a minimal log snippet that reproduces the
problem (desensitized!) is worth more than a long description.

## 中文说明

欢迎贡献！最需要的帮助是新增日志格式支持：往 `errdistill.py` 的
`FORMAT_HINTS` 和 `FAILURE_RES` 两张表里各加几条正则，再补一份
`examples/` 示例日志和一个测试即可。提交前请跑
`python3 -m unittest discover -s tests -v`，并注意给示例日志脱敏
（去掉密钥、用户名和本机绝对路径）。保持零依赖，只用标准库。
