import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from envaudit.audit import audit, render_json
from envaudit.cli import EXIT_FINDINGS, EXIT_OK, EXIT_USAGE, main
from envaudit.model import EnvParseError, parse_text

SCHEMA = "API_URL=\nWEBHOOK_SECRET=\nRETRY_LIMIT=3\n"


def write_file(directory, name, text):
    path = Path(directory) / name
    path.write_text(text, encoding="utf-8")
    return path


class ParseTest(unittest.TestCase):
    def test_comments_are_skipped(self):
        entries = parse_text("# payload routing\nexport TOKEN=abc\n")
        self.assertEqual([entry.key for entry in entries], ["TOKEN"])

    def test_quoted_value_is_unwrapped(self):
        entries = parse_text('NAME="webhook payloads"\n')
        self.assertTrue(entries[0].quoted)
        self.assertEqual(entries[0].value, "webhook payloads")

    def test_line_without_equals_is_rejected(self):
        with self.assertRaises(EnvParseError):
            parse_text("NOT A KEY\n")


class AuditTest(unittest.TestCase):
    def test_clean_file_has_no_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = write_file(
                tmp,
                ".env",
                "API_URL=https://hooks.local\nWEBHOOK_SECRET=local-dev-value\nRETRY_LIMIT=3\n",
            )
            schema = write_file(tmp, ".env.example", SCHEMA)
            report = audit(env, schema)
        self.assertTrue(report.ok)

    def test_missing_and_empty_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = write_file(tmp, ".env", "API_URL=\nWEBHOOK_SECRET=local-dev-value\n")
            schema = write_file(tmp, ".env.example", SCHEMA)
            report = audit(env, schema)
        kinds = {finding.key: finding.kind for finding in report.findings}
        self.assertEqual(kinds["API_URL"], "empty")
        self.assertEqual(kinds["RETRY_LIMIT"], "missing")

    def test_json_report_lists_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = write_file(tmp, ".env", "API_URL=\n")
            schema = write_file(tmp, ".env.example", SCHEMA)
            payload = json.loads(render_json(audit(env, schema)))
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["counts"]["missing"], 2)


class CliTest(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            schema = write_file(tmp, ".env.example", SCHEMA)
            good = write_file(tmp, "good.env", "API_URL=x\nWEBHOOK_SECRET=y\nRETRY_LIMIT=3\n")
            bad = write_file(tmp, "bad.env", "API_URL=\n")
            with redirect_stdout(StringIO()):
                self.assertEqual(main([str(good), str(schema)]), EXIT_OK)
                self.assertEqual(main([str(bad), str(schema), "--quiet"]), EXIT_FINDINGS)

    def test_unreadable_file_exits_usage(self):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            code = main(["/nonexistent/.env", "/nonexistent/.env.example"])
        self.assertEqual(code, EXIT_USAGE)


if __name__ == "__main__":
    unittest.main()
