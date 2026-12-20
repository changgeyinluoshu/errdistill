import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import errdistill as ed

EXAMPLES = pathlib.Path(__file__).resolve().parent.parent / "examples"


def distill(name):
    lines = ed.clean((EXAMPLES / name).read_text())
    return ed.extract(lines, ed.detect_format(lines))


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


class TestCleaning(unittest.TestCase):
    def test_ansi_and_timestamps_stripped(self):
        lines = ed.clean("\x1b[31m2026-12-20T07:00:00Z ERROR boom\x1b[0m\nok\n")
        self.assertEqual(lines[0], "ERROR boom")

    def test_clean_log_reports_no_failures(self):
        d = ed.extract(ed.clean("all good\n42 passed\n"), "generic")
        self.assertIn("looks clean", ed.render_markdown(d, 200))

    def test_max_lines_budget(self):
        d = distill("pytest.log")
        self.assertLessEqual(len(ed.render_markdown(d, 10).splitlines()), 10)


if __name__ == "__main__":
    unittest.main()
