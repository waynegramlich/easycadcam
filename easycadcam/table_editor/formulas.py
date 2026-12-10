"""The formulas of a table's cells (`T.te~1` #n22), no Qt.

A cell's text starting `=` is a formula, read by `ast` with only a safe
subset allowed: numbers, `+ - * / ** %`, signs, parentheses, the
functions of `FUNCTIONS` and the constants of `CONSTANTS`, and cells
named by their labels.  A bare name or a string is a column label,
meaning the cell in the same row (`=D/2`, `="Overall Length"/2`); a
column and a row joined by `@` is the cell in that row
(`=D@"1/4 in"`).  Labels are used, never places, so that moving rows
and columns breaks no formula.  A column label wins over a function
or constant of the same name.

A label renamed is renamed in every formula naming it too
(`renamed()`, #n26), only the name's own text changing; a name that
is not a plain word is written quoted (#n31).
"""

import ast
import keyword
import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum

# The functions a formula may call, by name.
FUNCTIONS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "acos": math.acos,
    "asin": math.asin,
    "atan": math.atan,
    "atan2": math.atan2,
    "ceil": math.ceil,
    "cos": math.cos,
    "degrees": math.degrees,
    "floor": math.floor,
    "hypot": math.hypot,
    "max": max,
    "min": min,
    "radians": math.radians,
    "round": round,
    "sin": math.sin,
    "sqrt": math.sqrt,
    "tan": math.tan,
}

# The constants a formula may name.
CONSTANTS: dict[str, float] = {"e": math.e, "pi": math.pi}

# The operators allowed, by `ast` class.
BINARY: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: lambda left, right: left + right,
    ast.Sub: lambda left, right: left - right,
    ast.Mult: lambda left, right: left * right,
    ast.Div: lambda left, right: left / right,
    ast.Pow: lambda left, right: left**right,
    ast.Mod: lambda left, right: left % right,
}
UNARY: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: lambda value: value,
    ast.USub: lambda value: -value,
}


# Class `Label`:
class Label(StrEnum):
    """What a label in a formula names: a column or a row."""

    COLUMN = "column"
    ROW = "row"


# Class `FormulaError`:
class FormulaError(ValueError):
    """A formula that can not be read or worked out; its message says
    why, for the user."""


# Class `Reference`:
@dataclass(frozen=True, slots=True)
class Reference:
    """A cell named in a formula.

    Attributes:
    * `column` (`str`): Its column's label.
    * `row` (`str | None`): Its row's label; `None` for the formula's
      own row.

    Constructor:
    * `Reference(column, row)`
    """

    # Constructor arguments:
    column: str = field(init=True)
    row: str | None = field(init=True)


# The lookup a formula is evaluated with: a reference's value, or a
# `FormulaError` saying why there is none.
Lookup = Callable[[Reference], float]


# Function `parse()`:
def parse(text: str) -> ast.expr:
    """Read a formula (without its `=`).

    Arguments:
    * `text` (`str`): The formula.

    Returns:
    * (`ast.expr`): Its expression.

    Raises:
    * `FormulaError`: When it is not a formula.
    """
    if not text.strip():
        raise FormulaError("The formula is empty")
    try:
        tree: ast.Expression = ast.parse(text.strip(), mode="eval")
    except SyntaxError as error:
        raise FormulaError(f"Not a formula: {error.msg}") from error
    return tree.body


# Function `evaluate()`:
def evaluate(expression: ast.expr, lookup: Lookup, columns: set[str]) -> float:
    """Work out a formula.

    Arguments:
    * `expression` (`ast.expr`): The formula, from `parse()`.
    * `lookup` (`Lookup`): A named cell's value.
    * `columns` (`set[str]`): The column labels, so that a bare name
      is known as a column rather than a function or constant.

    Returns:
    * (`float`): Its value.

    Raises:
    * `FormulaError`: When it uses what is not allowed, names a
      cell with no value, or can not be worked out.
    """
    try:
        return _value(expression, lookup, columns)
    except ZeroDivisionError as error:
        raise FormulaError("Divides by zero") from error
    except (ArithmeticError, ValueError, TypeError) as error:
        if isinstance(error, FormulaError):
            raise
        raise FormulaError(f"Can not be worked out: {error}") from error


# Function `_value()`:
def _value(node: ast.expr, lookup: Lookup, columns: set[str]) -> float:
    """Work out one node of a formula.

    Arguments:
    * `node` (`ast.expr`): The node.
    * `lookup` (`Lookup`): A named cell's value.
    * `columns` (`set[str]`): The column labels.

    Returns:
    * (`float`): Its value.

    Raises:
    * `FormulaError`: When it uses what is not allowed.
    """
    match node:
        # A number, a label, a constant or `COLUMN@ROW`.
        case ast.Constant() | ast.Name() | ast.BinOp(op=ast.MatMult()):
            return _named(node, lookup, columns)

        # Arithmetic.
        case ast.BinOp(left=left, op=operator, right=right):
            binary: Callable[[float, float], float] | None = BINARY.get(
                type(operator)
            )
            if binary is None:
                raise FormulaError("An operator not allowed")
            return binary(
                _value(left, lookup, columns), _value(right, lookup, columns)
            )
        case ast.UnaryOp(op=operator, operand=operand):
            unary: Callable[[float], float] | None = UNARY.get(type(operator))
            if unary is None:
                raise FormulaError("An operator not allowed")
            return unary(_value(operand, lookup, columns))

        # A function of `FUNCTIONS`.
        case ast.Call(func=ast.Name(id=name), args=arguments, keywords=[]):
            function: Callable[..., float] | None = FUNCTIONS.get(name)
            if function is None:
                raise FormulaError(f"No function {name}()")
            return float(
                function(
                    *(
                        _value(argument, lookup, columns)
                        for argument in arguments
                    )
                )
            )
        case _:
            raise FormulaError("Only numbers, labels and arithmetic allowed")


# Function `_named()`:
def _named(node: ast.expr, lookup: Lookup, columns: set[str]) -> float:
    """Work out a number, a label, a constant or `COLUMN@ROW`.

    Arguments:
    * `node` (`ast.expr`): The node.
    * `lookup` (`Lookup`): A named cell's value.
    * `columns` (`set[str]`): The column labels.

    Returns:
    * (`float`): Its value.

    Raises:
    * `FormulaError`: When it is not a number or a label.
    """
    match node:
        # A number, or a string naming a column.
        case ast.Constant(value=bool()):
            raise FormulaError("True and False are not numbers")
        case ast.Constant(value=int() | float() as number):
            return float(number)
        case ast.Constant(value=str() as label):
            return lookup(Reference(label, None))

        # A name: a column, else a constant.
        case ast.Name(id=name):
            if name in columns or name not in CONSTANTS:
                return lookup(Reference(name, None))
            return CONSTANTS[name]

        # A cell of another row: `COLUMN@ROW`.
        case ast.BinOp(left=left, op=ast.MatMult(), right=right):
            return lookup(Reference(_label(left), _label(right)))
        case _:
            raise FormulaError("Only numbers, labels and arithmetic allowed")


# Function `_label()`:
def _label(node: ast.expr) -> str:
    """Read a label on one side of `@`: a name or a string.

    Arguments:
    * `node` (`ast.expr`): That side.

    Returns:
    * (`str`): The label.

    Raises:
    * `FormulaError`: When it is neither.
    """
    match node:
        case ast.Name(id=name):
            return name
        case ast.Constant(value=str() as label):
            return label
        case _:
            raise FormulaError('Each side of @ is a label, as D@"1/4 in"')


# Function `renamed()`:
def renamed(
    text: str, label: Label, old: str, new: str, columns: set[str]
) -> str:
    """Rewrite a formula so that a column or row it names as `old` is
    named `new` (#n26).  Only the names change; the rest of the text
    is kept as typed.  A bare name stays bare when `new` is a plain
    word, and is quoted otherwise (#n31); a quoted one stays quoted.

    Arguments:
    * `text` (`str`): The formula (without its `=`).
    * `label` (`Label`): Whether `old` is a column's or a row's.
    * `old` (`str`): The label's old text.
    * `new` (`str`): Its new text.
    * `columns` (`set[str]`): The column labels (see `evaluate()`).

    Returns:
    * (`str`): The formula rewritten; `text` itself when it does not
      name `old`, or can not be read.
    """
    # Where each use of `old` is, in the UTF-8 bytes `ast` counts.
    try:
        body: ast.expr = parse(text)
    except FormulaError:
        return text
    lead: int = len(text[: len(text) - len(text.lstrip())].encode())
    spans: list[tuple[int, int, bool]] = [
        (
            lead + node.col_offset,
            lead + (node.end_col_offset or node.col_offset),
            isinstance(node, ast.Name),
        )
        for node, kind in _labels(body, columns)
        if kind is label and _label(node) == old
    ]

    # Each replaced from the end, so the earlier places stay right.
    data: bytes = text.encode()
    start: int
    end: int
    bare: bool
    for start, end, bare in sorted(spans, reverse=True):
        data = data[:start] + _spelled(new, bare=bare).encode() + data[end:]
    return data.decode()


# Function `_labels()`:
def _labels(
    node: ast.expr, columns: set[str]
) -> Iterator[tuple[ast.expr, Label]]:
    """Yield every label a formula names, with what it names.

    Arguments:
    * `node` (`ast.expr`): The formula, or a part of it.
    * `columns` (`set[str]`): The column labels.

    Yields:
    * (`tuple[ast.expr, Label]`): A name or string, and whether it
      names a column or a row.
    """
    match node:
        # A column: a string, or a name that is not a constant.
        case ast.Constant(value=str()):
            yield node, Label.COLUMN
        case ast.Name(id=name):
            if name in columns or name not in CONSTANTS:
                yield node, Label.COLUMN

        # `COLUMN@ROW`.
        case ast.BinOp(left=left, op=ast.MatMult(), right=right):
            if isinstance(left, ast.Name | ast.Constant):
                yield left, Label.COLUMN
            if isinstance(right, ast.Name | ast.Constant):
                yield right, Label.ROW

        # A call's arguments (its function's name is no label), and
        # everything else's parts.
        case ast.Call(args=arguments):
            argument: ast.expr
            for argument in arguments:
                yield from _labels(argument, columns)
        case _:
            child: ast.AST
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.expr):
                    yield from _labels(child, columns)


# Function `_spelled()`:
def _spelled(label: str, *, bare: bool) -> str:
    """Write a label in a formula.

    Arguments:
    * `label` (`str`): The label.
    * `bare` (`bool`): True to write it as a bare name when it is a
      plain word.

    Returns:
    * (`str`): The bare name, or the label quoted.
    """
    if bare and label.isidentifier() and not keyword.iskeyword(label):
        return label
    if '"' not in label:
        return f'"{label}"'
    return repr(label)
