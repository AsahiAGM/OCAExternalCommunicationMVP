"""ManualResponseInput のユニットテスト。"""

import tempfile
import unittest
from pathlib import Path

from oca_external_communication.response import ManualResponseInput


class TestManualResponseInput(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.response_dir = Path(self.temp_dir.name)
        self.reader = ManualResponseInput()

    def test_read_response_reads_utf8_japanese(self):
        response_path = self.response_dir / "response.txt"
        expected = "これは日本語の回答です。\n回答の2行目です。\n"

        response_path.write_text(
            expected,
            encoding="utf-8",
        )

        result = self.reader.read_response(response_path)

        self.assertEqual(result, expected)

    def test_read_response_preserves_code_blocks(self):
        response_path = self.response_dir / "response.txt"

        expected = (
            "以下が実装例です。\n\n"
            "```python\n"
            "def hello():\n"
            "    print(\"こんにちは\")\n"
            "```\n"
        )

        response_path.write_text(
            expected,
            encoding="utf-8",
        )

        result = self.reader.read_response(response_path)

        self.assertEqual(result, expected)

    def test_read_response_normalizes_crlf_to_lf(self):
        response_path = self.response_dir / "response.txt"
        response_path.write_bytes(b"line1\r\nline2\r\n")

        result = self.reader.read_response(response_path)

        self.assertEqual(result, "line1\nline2\n")

    def test_read_response_normalizes_cr_to_lf(self):
        response_path = self.response_dir / "response.txt"
        response_path.write_bytes(b"line1\rline2\r")

        result = self.reader.read_response(response_path)

        self.assertEqual(result, "line1\nline2\n")

    def test_read_response_preserves_leading_and_trailing_whitespace(self):
        response_path = self.response_dir / "response.txt"
        expected = "  answer\n\n"

        response_path.write_text(
            expected,
            encoding="utf-8",
        )

        result = self.reader.read_response(response_path)

        self.assertEqual(result, expected)

    def test_read_response_rejects_empty_file(self):
        response_path = self.response_dir / "empty.txt"
        response_path.write_text("", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.reader.read_response(response_path)

    def test_read_response_rejects_whitespace_only_file(self):
        response_path = self.response_dir / "whitespace.txt"
        response_path.write_text("  \n\t\n", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.reader.read_response(response_path)

    def test_read_response_rejects_missing_file(self):
        response_path = self.response_dir / "missing.txt"

        with self.assertRaises(FileNotFoundError):
            self.reader.read_response(response_path)

    def test_read_response_rejects_invalid_utf8(self):
        response_path = self.response_dir / "invalid.txt"
        response_path.write_bytes(b"\xff\xfe\xfa")

        with self.assertRaises(ValueError):
            self.reader.read_response(response_path)

    def test_read_response_rejects_directory_path(self):
        with self.assertRaises(IsADirectoryError):
            self.reader.read_response(self.response_dir)


if __name__ == "__main__":
    unittest.main()