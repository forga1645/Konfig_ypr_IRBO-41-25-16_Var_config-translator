"""Translation-time constant evaluator and JSON serializer."""

import json
from typing import Any, Callable

from lark.exceptions import LarkError

from config_translator.grammar import (
    ConstRef,
    Document,
    OperatorToken,
    PostfixExpr,
    create_parser,
)

MIN_UNARY_STACK = 1
MIN_BINARY_STACK = 2
EXPECTED_FINAL_STACK = 1
SINGLE_CHAR_LEN = 1


class TranslationError(Exception):
    """Raised on syntax, semantic, or evaluation errors."""


def _div_numbers(left: int, right: int) -> int | float:
    """Divide two numbers with zero check and exact integer preservation."""
    if right == 0:
        raise TranslationError("Деление на ноль в константном выражении.")
    if left % right == 0:
        return left // right
    return left / right


BINARY_OPS: dict[str, Callable[[Any, Any], Any]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": _div_numbers,
}


def _apply_ord(stack: list[Any]) -> None:
    """Pop a single-character string and push its Unicode code point."""
    if len(stack) < MIN_UNARY_STACK:
        raise TranslationError("Недостаточно операндов для функции ord().")
    operand = stack.pop()
    if not isinstance(operand, str) or len(operand) != SINGLE_CHAR_LEN:
        raise TranslationError(
            "Функция ord() принимает только строку из одного символа."
        )
    stack.append(ord(operand))


def _apply_binary(symbol: str, stack: list[Any]) -> None:
    """Pop two numeric operands and push binary operation result."""
    if len(stack) < MIN_BINARY_STACK:
        raise TranslationError(
            f"Недостаточно операндов для операции '{symbol}'."
        )
    right = stack.pop()
    left = stack.pop()
    is_left_num = isinstance(left, (int, float)) and not isinstance(left, bool)
    is_right_num = isinstance(right, (int, float)) and not isinstance(
        right, bool
    )
    if not (is_left_num and is_right_num):
        raise TranslationError(
            f"Операция '{symbol}' применима только к числам."
        )
    stack.append(BINARY_OPS[symbol](left, right))


def evaluate_postfix(expr: PostfixExpr, env: dict[str, Any]) -> Any:
    """Evaluate a postfix constant expression against known constants."""
    stack: list[Any] = []
    for item in expr.items:
        if isinstance(item, ConstRef):
            if item.name not in env:
                raise TranslationError(
                    f"Неизвестная константа: '{item.name}'."
                )
            stack.append(env[item.name])
        elif isinstance(item, OperatorToken):
            if item.symbol in {"ord()", "ord"}:
                _apply_ord(stack)
            else:
                _apply_binary(item.symbol, stack)
        else:
            stack.append(item)

    if len(stack) != EXPECTED_FINAL_STACK:
        raise TranslationError("Некорректное постфиксное выражение.")
    return stack[0]


def resolve_value(node: Any, env: dict[str, Any]) -> Any:
    """Recursively evaluate AST values including nested arrays."""
    if isinstance(node, PostfixExpr):
        return evaluate_postfix(node, env)
    if isinstance(node, list):
        return [resolve_value(element, env) for element in node]
    return node


def translate_text(source: str) -> Any:
    """Parse configuration source text and evaluate to Python data."""
    parser = create_parser()
    try:
        document: Document = parser.parse(source)
    except LarkError as error:
        raise TranslationError(f"Синтаксическая ошибка:\n{error}") from error

    env: dict[str, Any] = {}
    for decl in document.declarations:
        env[decl.name] = resolve_value(decl.value, env)
    return resolve_value(document.root, env)


def translate_to_json(source: str) -> str:
    """Translate configuration source text into formatted JSON string."""
    result = translate_text(source)
    return json.dumps(result, ensure_ascii=False, indent=2)
