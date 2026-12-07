"""Command-line interface for reading stdin and writing JSON output."""

import argparse
from pathlib import Path
import sys

from config_translator.evaluator import TranslationError, translate_to_json

EXIT_SUCCESS = 0
EXIT_ERROR = 1


def build_arg_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser with required output path flag."""
    parser = argparse.ArgumentParser(
        prog="config-translator",
        description="Транслятор учебного конфигурационного языка в JSON.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="путь к выходному JSON-файлу",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Read configuration from stdin, translate, and write JSON to file."""
    args = build_arg_parser().parse_args(argv)
    source = sys.stdin.read()
    try:
        json_output = translate_to_json(source)
        output_path = Path(args.output)
        output_path.write_text(json_output + "\n", encoding="utf-8")
    except (TranslationError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_SUCCESS
