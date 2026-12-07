"""Unit tests covering all syntax constructs, nesting, and error cases."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import io

from config_translator.cli import EXIT_ERROR, EXIT_SUCCESS, main
from config_translator.evaluator import (
    TranslationError,
    translate_text,
    translate_to_json,
)


class TranslatorTestCase(unittest.TestCase):
    """Test suite for educational configuration language translator."""

    def test_numbers_and_signs(self) -> None:
        """Verify positive, negative, and unsigned integers."""
        src = "'(0 42 +15 -7)"
        self.assertEqual(translate_text(src), [0, 42, 15, -7])

    def test_strings_single_and_multiline(self) -> None:
        """Verify [[...]] strings including multiline content."""
        src = "'([[Привет, мир!]] [[Строка 1\nСтрока 2]])"
        self.assertEqual(
            translate_text(src),
            ["Привет, мир!", "Строка 1\nСтрока 2"],
        )

    def test_comments_ignored(self) -> None:
        """Verify single-line // and multi-line <!-- --> comments."""
        src = """
        // Начало файла
        <!-- Многострочный
             комментарий -->
        '(
            10 // комментарий внутри массива
            <!-- ещё один комментарий -->
            [[ok]]
        )
        """
        self.assertEqual(translate_text(src), [10, "ok"])

    def test_nested_arrays(self) -> None:
        """Verify arbitrarily nested arrays and empty arrays."""
        src = "'( '() '(1 2) '([[a]] '(3 '(4 5))) )"
        self.assertEqual(
            translate_text(src),
            [[], [1, 2], ["a", [3, [4, 5]]]],
        )

    def test_constants_and_arithmetic_operations(self) -> None:
        """Verify constant declarations and +, -, *, / in postfix form."""
        src = """
        BASE = 10;
        STEP = |BASE 5 +|;
        DIFF = |STEP 3 -|;
        PROD = |DIFF 4 *|;
        QUOT = |PROD 6 /|;
        '( |BASE| |STEP| |DIFF| |PROD| |QUOT| )
        """
        self.assertEqual(translate_text(src), [10, 15, 12, 48, 8])

    def test_ord_function_and_nested_expressions(self) -> None:
        """Verify ord() function and chained postfix calculations."""
        src = """
        CODE = |[[A]] ord()|;
        NEXT = |CODE 1 +|;
        '( |CODE| |NEXT| |[[Z]] ord() [[A]] ord() -| )
        """
        self.assertEqual(translate_text(src), [65, 66, 25])

    def test_json_serialization(self) -> None:
        """Verify valid JSON output formatting."""
        src = "PORT = 8080; '([[localhost]] |PORT 80 +|)"
        parsed = json.loads(translate_to_json(src))
        self.assertEqual(parsed, ["localhost", 8160])

    def test_syntax_error_lowercase_name(self) -> None:
        """Reject identifier names not matching [A-Z]+."""
        with self.assertRaises(TranslationError):
            translate_text("abc = 10; '(1)")

    def test_unknown_constant_error(self) -> None:
        """Reject references to undeclared constants."""
        with self.assertRaises(TranslationError):
            translate_text("'(|MISSING 1 +|)")

    def test_division_by_zero_error(self) -> None:
        """Reject division by zero in postfix expressions."""
        with self.assertRaises(TranslationError):
            translate_text("'(|10 0 /|)")

    def test_invalid_ord_argument_error(self) -> None:
        """Reject ord() called on multi-character string or number."""
        with self.assertRaises(TranslationError):
            translate_text("'(|[[AB]] ord()|)")
        with self.assertRaises(TranslationError):
            translate_text("'(|65 ord()|)")

    def test_cli_stdin_to_output_file(self) -> None:
        """Verify CLI reads stdin and writes JSON to -o path."""
        source = "X = 21; '([[result]] |X 2 *|)"
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "out.json"
            with patch("sys.stdin", io.StringIO(source)):
                code = main(["-o", str(out_file)])
            self.assertEqual(code, EXIT_SUCCESS)
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data, ["result", 42])

    def test_cli_returns_error_code_on_invalid_input(self) -> None:
        """Verify CLI writes to stderr and returns non-zero on error."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_file = Path(tmp_dir) / "out.json"
            with patch("sys.stdin", io.StringIO("'(unclosed")):
                with patch("sys.stderr", io.StringIO()):
                    code = main(["-o", str(out_file)])
            self.assertEqual(code, EXIT_ERROR)


if __name__ == "__main__":
    unittest.main()
