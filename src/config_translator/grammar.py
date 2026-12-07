"""Lark grammar and AST builder for the configuration language."""

from dataclasses import dataclass
from typing import Any

from lark import Lark, Transformer, v_args

GRAMMAR = r"""
start: statement* value

statement: NAME "=" value ";"

?value: NUMBER        -> number
      | STRING        -> string
      | array
      | const_expr

array: "'(" value* ")"

const_expr: "|" expr_item+ "|"

?expr_item: NUMBER    -> expr_number
          | STRING    -> expr_string
          | NAME      -> expr_name
          | OP        -> expr_op

NAME: /[A-Z]+/
NUMBER: /[+-]?\d+/
STRING: /\[\[(?:.|\n)*?\]\]/
OP: "ord()" | "ord" | "+" | "-" | "*" | "/"

LINE_COMMENT: /\/\/[^\n]*/
BLOCK_COMMENT: /<!--(?:.|\n)*?-->/

%import common.WS
%ignore WS
%ignore LINE_COMMENT
%ignore BLOCK_COMMENT
"""


@dataclass(frozen=True)
class ConstRef:
    """Reference to a named constant inside a postfix expression."""

    name: str


@dataclass(frozen=True)
class OperatorToken:
    """Operator or function token inside a postfix expression."""

    symbol: str


@dataclass(frozen=True)
class PostfixExpr:
    """Postfix constant expression enclosed in vertical bars."""

    items: tuple[Any, ...]


@dataclass(frozen=True)
class ConstDecl:
    """Translation-time constant declaration."""

    name: str
    value: Any


@dataclass(frozen=True)
class Document:
    """Parsed configuration document with declarations and root value."""

    declarations: tuple[ConstDecl, ...]
    root: Any


@v_args(inline=True)
class AstBuilder(Transformer):
    """Transforms Lark parse tree nodes into typed AST nodes."""

    def start(self, *nodes: Any) -> Document:
        """Build root Document from declarations and final value."""
        decls = tuple(nodes[:-1])
        return Document(declarations=decls, root=nodes[-1])

    def statement(self, name: Any, value: Any) -> ConstDecl:
        """Build a constant declaration node."""
        return ConstDecl(name=str(name), value=value)

    def number(self, token: Any) -> int:
        """Convert numeric token to integer."""
        return int(str(token))

    def string(self, token: Any) -> str:
        """Strip [[ and ]] delimiters from string literal."""
        raw = str(token)
        return raw[2:-2]

    def array(self, *items: Any) -> list[Any]:
        """Build list from parsed array elements."""
        return list(items)

    def const_expr(self, *items: Any) -> PostfixExpr:
        """Build postfix expression node."""
        return PostfixExpr(items=tuple(items))

    def expr_number(self, token: Any) -> int:
        """Convert operand number to integer."""
        return int(str(token))

    def expr_string(self, token: Any) -> str:
        """Strip delimiters from operand string."""
        raw = str(token)
        return raw[2:-2]

    def expr_name(self, token: Any) -> ConstRef:
        """Wrap operand identifier as ConstRef."""
        return ConstRef(name=str(token))

    def expr_op(self, token: Any) -> OperatorToken:
        """Wrap operator or function symbol."""
        return OperatorToken(symbol=str(token))


def create_parser() -> Lark:
    """Create configured LALR parser instance."""
    return Lark(
        GRAMMAR,
        start="start",
        parser="lalr",
        transformer=AstBuilder(),
    )
