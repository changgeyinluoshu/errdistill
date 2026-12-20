import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import errdistill as ed

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"


def distill(name, context=3):
    lines = ed.clean((EXAMPLES / name).read_text())
    return ed.extract(lines, ed.detect_format(lines), context=context)


def distill_text(text, context=3):
    lines = ed.clean(text)
    return ed.extract(lines, ed.detect_format(lines), context=context)


TSC_LOG = """\
src/cart.ts(12,7): error TS2322: Type 'string' is not assignable to type 'number'.
src/cart.ts(20,3): error TS2304: Cannot find name 'discount'.
src/app.ts(5,1): error TS6133: 'unused' is declared but its value is never read.

Found 3 errors in 2 files.
"""

MAVEN_LOG = """\
[INFO] Scanning for projects...
[INFO] Building demo 1.0
[INFO] --- surefire:3.0.0:test (default-test) @ demo ---
[ERROR] Tests run: 42, Failures: 1, Errors: 0, Skipped: 0, Time elapsed: 1.2 s <<< FAILURE!
[ERROR] testTotalWithDiscount(com.example.CartTest)  Time elapsed: 0.01 s  <<< FAILURE!
[ERROR] org.opentest4j.AssertionFailedError: expected: <90> but was: <100>
[INFO] BUILD FAILURE
"""


class TestExamples(unittest.TestCase):
    def test_pytest(self):
        d = distill("pytest.log")
        self.assertEqual(d.fmt, "pytest")
        text = ed.render_markdown(d, 200)
        self.assertIn("test_total_with_discount", text)
        self.assertIn("assert 100 == 90", text)
        self.assertLess(d.kept_lines, 60)
        self.assertGreater(d.stats()["token_saving_pct"], 95)

    def test_jest(self):
        d = distill("jest.log")
        self.assertEqual(d.fmt, "jest")
        self.assertIn("Expected: 90", ed.render_markdown(d, 200))

    def test_go(self):
        d = distill("go-test.log")
        self.assertEqual(d.fmt, "go-test")
        self.assertIn("expected total 90, got 100", ed.render_markdown(d, 200))

    def test_unittest_real_example(self):
        d = distill("unittest.log")
        self.assertEqual(d.fmt, "unittest")
        text = ed.render_markdown(d, 200)
        self.assertIn("AssertionError: 100 != 90", text)
        self.assertIn("Ran 302 tests", text)
        self.assertTrue(d.has_failures)

    def test_node_test_real_example(self):
        d = distill("node-test.log")
        self.assertEqual(d.fmt, "node-test")
        text = ed.render_markdown(d, 200)
        self.assertIn("total with discount", text)
        self.assertIn("100 !== 90", text)
        # Summary must come from the ℹ lines, not stack frames.
        self.assertTrue(any("ℹ fail 1" in t for _, t in d.summary))


class TestNewFormats(unittest.TestCase):
    def test_tsc(self):
        d = distill_text(TSC_LOG)
        self.assertEqual(d.fmt, "tsc")
        text = ed.render_markdown(d, 200)
        self.assertIn("error TS2322", text)
        self.assertIn("Found 3 errors", text)

    def test_maven(self):
        d = distill_text(MAVEN_LOG)
        self.assertEqual(d.fmt, "maven")
        text = ed.render_markdown(d, 200)
        self.assertIn("expected: <90> but was: <100>", text)
        self.assertIn("BUILD FAILURE", text)


class TestCleaning(unittest.TestCase):
    def test_ansi_and_timestamps_stripped(self):
        lines = ed.clean("\x1b[31m2026-12-20T07:00:00Z ERROR boom\x1b[0m\nok\n")
        self.assertEqual(lines[0], "ERROR boom")

    def test_clean_log_reports_no_failures(self):
        d = ed.extract(ed.clean("all good\n42 passed\n"), "generic")
        self.assertIn("looks clean", ed.render_markdown(d, 200))
        self.assertFalse(d.has_failures)

    def test_empty_input(self):
        d = ed.extract(ed.clean(""), "generic")
        self.assertIn("No input received", ed.render_markdown(d, 200))
        self.assertEqual(d.stats()["token_saving_pct"], 0.0)

    def test_max_lines_budget(self):
        d = distill("pytest.log")
        self.assertLessEqual(len(ed.render_markdown(d, 10).splitlines()), 10)

    def test_context_controls_kept_lines(self):
        small = distill("unittest.log", context=0)
        big = distill("unittest.log", context=5)
        self.assertLess(small.kept_lines, big.kept_lines)


class TestCli(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ed.main(argv)
        return code, out.getvalue()

    def write_tmp(self, text):
        fh = tempfile.NamedTemporaryFile(
            "w", suffix=".log", delete=False, encoding="utf-8")
        fh.write(text)
        fh.close()
        self.addCleanup(pathlib.Path(fh.name).unlink, missing_ok=True)
        return fh.name

    def test_fail_on_error_exit_codes(self):
        bad = self.write_tmp(TSC_LOG)
        good = self.write_tmp("all good\n42 passed\n")
        self.assertEqual(self.run_main([bad])[0], 0)  # default: pipelines safe
        self.assertEqual(self.run_main([bad, "--fail-on-error"])[0], 1)
        self.assertEqual(self.run_main([good, "--fail-on-error"])[0], 0)

    def test_empty_file_exit_zero(self):
        empty = self.write_tmp("")
        code, out = self.run_main([empty, "--fail-on-error"])
        self.assertEqual(code, 0)
        self.assertIn("No input received", out)

    def test_missing_file_exit_two(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ed.main(["/nonexistent/nope.log"]), 2)

    def test_context_flag(self):
        path = str(EXAMPLES / "unittest.log")
        _, out_small = self.run_main([path, "--context", "0"])
        _, out_big = self.run_main([path, "--context", "5"])
        self.assertLess(len(out_small), len(out_big))


if __name__ == "__main__":
    unittest.main()
