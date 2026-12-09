"""A view rule's `where`: a small, read only expression language over
an item's data (`T.g~6` Details.md, "Schemas and Views", #k29).

```toml
[[rule]]
type = "instance"
where = "kind == 'end_mill' and D < '1/4 in'"
effect = "highlight"
colour = "yellow"
```

It is read with Python's own parser, keeping only:

* comparisons, chained or not: `==`, `!=`, `<`, `<=`, `>`, `>=`,
  `in`, `not in`;
* `and`, `or`, `not`, and parentheses;
* names: the item's own keys (`D`, `kind`, `flutes`), and `file`,
  the node's file name;
* values: text in quotes, numbers, `true`/`false` (or `True`/`False`),
  and lists of them for `in`.

Nothing else (calls, attributes, arithmetic, indexing) is allowed: an
expression only reads, and its result is only true or false.  A name
the item lacks is missing: every comparison with it is false.  Two
texts are compared as quantities when the application reads both
(`Application.quantity()`, lengths with their units in easycadcam:
`'1/4 in' < '7 mm'`), else as text.
"""

import ast
from collections.abc import Callable, Mapping
from enum import Enum, StrEnum
from typing import assert_never

# The comparisons allowed, by their `ast` class.
COMPARISONS: tuple[type[ast.cmpop], ...] = (
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
)


class Op(StrEnum):
    """The comparisons, by what they test.

    Attributes:
    * `EQ`: Equal (`==`).
    * `NE`: Not equal (`!=`).
    * `LT`: Less (`<`).
    * `LE`: Less or equal (`<=`).
    * `GT`: Greater (`>`).
    * `GE`: Greater or equal (`>=`).
    """

    EQ = "=="
    NE = "!="
    LT = "<"
    LE = "<="
    GT = ">"
    GE = ">="

    @staticmethod
    def of(op: ast.cmpop) -> "Op":
        """Return a comparison's `Op` (not `in`, which is apart).

        Arguments:
        * `op` (`ast.cmpop`): The comparison, as parsed.

        Returns:
        * (`Op`): Its `Op`.
        """
        found: dict[type[ast.cmpop], Op] = {
            ast.Eq: Op.EQ,
            ast.NotEq: Op.NE,
            ast.Lt: Op.LT,
            ast.LtE: Op.LE,
            ast.Gt: Op.GT,
            ast.GtE: Op.GE,
        }
        return found[type(op)]


# What `true` and `false` mean, as TOML spells them.
NAMED: dict[str, bool] = {"true": True, "false": False}


class Missing(Enum):
    """A name the item lacks: never equal to, or ordered with, any
    value (see the module).

    Attributes:
    * `MISSING`: The one missing value.
    """

    MISSING = "missing"


# The one missing value.
MISSING: Missing = Missing.MISSING


def parse(text: str) -> ast.expr:
    """Read an expression, refusing what the language does not have.

    Arguments:
    * `text` (`str`): The expression.

    Returns:
    * (`ast.expr`): Its tree, every node one the language allows.

    Raises:
    * `ValueError`: When it can not be read, or holds something not
      allowed (named).
    """
    try:
        tree: ast.Expression = ast.parse(text.strip(), mode="eval")
    except SyntaxError as error:
        raise ValueError(f"where {text!r}: {error.msg}") from error
    node: ast.AST
    for node in ast.walk(tree.body):
        problem: str = _refused(node)
        if problem:
            raise ValueError(f"where {text!r}: {problem}")
    return tree.body


def _refused(node: ast.AST) -> str:
    """Return why a node is not allowed, "" when it is.

    Arguments:
    * `node` (`ast.AST`): A node of the expression's tree.

    Returns:
    * (`str`): Why not; "" for allowed.
    """
    allowed: tuple[type[ast.AST], ...] = (
        ast.BoolOp,
        ast.And,
        ast.Or,
        ast.UnaryOp,
        ast.Not,
        ast.Compare,
        ast.Name,
        ast.Load,
        ast.Constant,
        ast.List,
        ast.Tuple,
        *COMPARISONS,
    )
    if not isinstance(node, allowed):
        return f"{type(node).__name__} is not allowed"
    if isinstance(node, ast.UnaryOp) and not isinstance(node.op, ast.Not):
        return "only `not` is allowed before a value"
    if isinstance(node, ast.Constant) and not isinstance(
        node.value, str | int | float | bool
    ):
        return f"{node.value!r} is not a value"
    return ""


def evaluate(
    tree: ast.expr,
    data: Mapping[str, object],
    quantity: Callable[[str], float | None],
) -> bool:
    """Return whether an item meets an expression.

    Arguments:
    * `tree` (`ast.expr`): The expression, as `parse()` gives it.
    * `data` (`Mapping[str, object]`): The item's values by name.
    * `quantity` (`Callable[[str], float | None]`): A text's value as
      a quantity, `None` when it is not one.

    Returns:
    * (`bool`): True when it does.
    """
    return _value(tree, data, quantity) is True


def _value(
    node: ast.expr,
    data: Mapping[str, object],
    quantity: Callable[[str], float | None],
) -> object:
    """Return a node's value.

    Arguments:
    * `node` (`ast.expr`): The node.
    * `data` (`Mapping[str, object]`): The item's values.
    * `quantity` (`Callable[[str], float | None]`): Reads quantities.

    Returns:
    * (`object`): Its value; `MISSING` for a name the item lacks.
    """
    found: object = MISSING
    if isinstance(node, ast.BoolOp | ast.UnaryOp | ast.Compare):
        found = _truth(node, data, quantity)
    elif isinstance(node, ast.Name):
        found = data.get(node.id, NAMED.get(node.id, MISSING))
    elif isinstance(node, ast.Constant):
        found = node.value
    elif isinstance(node, ast.List | ast.Tuple):
        found = [_value(each, data, quantity) for each in node.elts]
    return found


def _truth(
    node: ast.BoolOp | ast.UnaryOp | ast.Compare,
    data: Mapping[str, object],
    quantity: Callable[[str], float | None],
) -> bool:
    """Return whether a test holds: `and`, `or`, `not`, a comparison.

    Arguments:
    * `node` (`ast.BoolOp | ast.UnaryOp | ast.Compare`): The test.
    * `data` (`Mapping[str, object]`): The item's values.
    * `quantity` (`Callable[[str], float | None]`): Reads quantities.

    Returns:
    * (`bool`): Whether it holds.
    """
    if isinstance(node, ast.BoolOp):
        values: list[bool] = [
            _value(each, data, quantity) is True for each in node.values
        ]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.UnaryOp):
        return _value(node.operand, data, quantity) is not True
    left: object = _value(node.left, data, quantity)
    op: ast.cmpop
    right_node: ast.expr
    for op, right_node in zip(node.ops, node.comparators, strict=True):
        right: object = _value(right_node, data, quantity)
        if not _compare(left, op, right, quantity):
            return False
        left = right
    return True


def _compare(
    left: object,
    op: ast.cmpop,
    right: object,
    quantity: Callable[[str], float | None],
) -> bool:
    """Return whether one comparison holds.

    Arguments:
    * `left` (`object`): The left value.
    * `op` (`ast.cmpop`): The comparison.
    * `right` (`object`): The right value.
    * `quantity` (`Callable[[str], float | None]`): Reads quantities.

    Returns:
    * (`bool`): Whether it holds; false with a missing value.
    """
    if left is MISSING or right is MISSING:
        return False
    if isinstance(op, ast.In | ast.NotIn):
        within: bool = isinstance(right, list) and any(
            _compare(left, ast.Eq(), each, quantity) for each in right
        )
        return within if isinstance(op, ast.In) else not within
    a: object = _comparable(left, quantity)
    b: object = _comparable(right, quantity)
    if type(a) is not type(b) and not (
        isinstance(a, int | float) and isinstance(b, int | float)
    ):
        return isinstance(op, ast.NotEq)
    kind: Op = Op.of(op)
    match kind:
        case Op.EQ:
            return a == b
        case Op.NE:
            return a != b
        case Op.LT | Op.LE | Op.GT | Op.GE:
            return _ordered(a, kind, b)
        case _:
            assert_never(kind)


def _comparable(
    value: object, quantity: Callable[[str], float | None]
) -> object:
    """Return a value as compared: a text that is a quantity as its
    number; a `bool` kept apart from numbers.

    Arguments:
    * `value` (`object`): The value.
    * `quantity` (`Callable[[str], float | None]`): Reads quantities.

    Returns:
    * (`object`): The value compared.
    """
    if isinstance(value, str):
        found: float | None = quantity(value)
        return value if found is None else found
    return value


def _ordered(a: object, kind: Op, b: object) -> bool:
    """Return whether two values of one type are in an order.

    Arguments:
    * `a` (`object`): The left value.
    * `kind` (`Op`): `LT`, `LE`, `GT` or `GE`.
    * `b` (`object`): The right value.

    Returns:
    * (`bool`): Whether they are; false for values with no order.
    """
    # The sign of `a - b`, for numbers or for texts.
    sign: int
    if isinstance(a, int | float) and isinstance(b, int | float):
        x: float = float(a)
        y: float = float(b)
        sign = (x > y) - (x < y)
    elif isinstance(a, str) and isinstance(b, str):
        sign = (a > b) - (a < b)
    else:
        return False
    match kind:
        case Op.LT:
            return sign < 0
        case Op.LE:
            return sign <= 0
        case Op.GT:
            return sign > 0
        case Op.GE:
            return sign >= 0
        case Op.EQ | Op.NE:
            return False
        case _:
            assert_never(kind)
