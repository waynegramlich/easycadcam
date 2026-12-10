"""Tests of the table, its formulas, checkers and moves (no Qt)."""

import tempfile
import unittest
from pathlib import Path

from easycadcam.table_editor.formulas import (
    FormulaError,
    Label,
    Reference,
    evaluate,
    parse,
    renamed,
)
from easycadcam.table_editor.table import LABELS, History, Table, moved

# A small table of end mills: D and its half, LOC, a total.
TEXT: str = (
    "size,D,R,LOC,Note\n"
    "small,0.25,=D/2,0.75,\n"
    'big,0.5,=D/2,=LOC@small*2,"a, b"\n'
)


def positive(value: float) -> str:
    """A checker: the value is above zero."""
    return "" if value > 0 else "Must be above zero"


class FormulaTest(unittest.TestCase):
    """The formula reader and evaluator."""

    def value(self, text: str, cells: dict[Reference, float]) -> float:
        """Evaluate `text` with `cells` as the named cells."""
        return evaluate(
            parse(text), lambda reference: cells[reference], {"D", "pi"}
        )

    def test_arithmetic(self) -> None:
        """Numbers, operators, functions and constants."""
        self.assertAlmostEqual(self.value("1 + 2 * 3 ** 2 / 6", {}), 4.0)
        self.assertAlmostEqual(self.value("-sqrt(16) + max(1, 2)", {}), -2.0)
        self.assertAlmostEqual(self.value("cos(e - e)", {}), 1.0)

    def test_references(self) -> None:
        """Bare names and strings are columns; `@` names a row; a
        column label wins over a constant."""
        cells: dict[Reference, float] = {
            Reference("D", None): 2.0,
            Reference("pi", None): 3.0,
            Reference("D", "1/4 in"): 5.0,
            Reference("Overall Length", "big"): 7.0,
        }
        self.assertEqual(self.value("D * pi", cells), 6.0)
        self.assertEqual(self.value('D@"1/4 in"', cells), 5.0)
        self.assertEqual(self.value('"Overall Length"@big', cells), 7.0)

    def test_refused(self) -> None:
        """What is not allowed says why."""
        bad: str
        for bad in (
            "",
            "1 +",
            "__import__('os')",
            "D.real",
            "1 // 2",
            "True",
            "D@(1+2)",
            "1 / 0",
            "sqrt(-1)",
        ):
            with self.subTest(bad=bad), self.assertRaises(FormulaError):
                self.value(bad, {Reference("D", None): 1.0})

    def test_renamed(self) -> None:
        """A rename changes only the names; a name that is not a plain
        word is quoted; quoted stays quoted; others are kept."""
        columns: set[str] = {"D", "LOC", "pi"}
        cases: list[tuple[str, Label, str, str, str]] = [
            ("D/2", Label.COLUMN, "D", "Dia", "Dia/2"),
            (
                " LOC@small * 2 +D",
                Label.COLUMN,
                "D",
                "Flute count",
                ' LOC@small * 2 +"Flute count"',
            ),
            ("LOC@small*2", Label.ROW, "small", "1/4 in", 'LOC@"1/4 in"*2'),
            ('"D" + D@"D"', Label.COLUMN, "D", "xy", '"xy" + xy@"D"'),
            ("LOC@small", Label.ROW, "small", "if", 'LOC@"if"'),
            ('LOC@"D" + D', Label.ROW, "D", "if", 'LOC@"if" + D'),
            ("é + D", Label.COLUMN, "D", "ü", "é + ü"),
            ("pi*D", Label.COLUMN, "pi", "P", "P*D"),
            ("e*D", Label.COLUMN, "e", "E", "e*D"),
            ("sqrt(D)", Label.COLUMN, "sqrt", "q", "sqrt(D)"),
            ("D/2", Label.ROW, "D", "x", "D/2"),
            ("D +", Label.COLUMN, "D", "x", "D +"),
            ("D + 1", Label.COLUMN, "D", 'a "b"', "'a \"b\"' + 1"),
        ]
        for text, label, old, new, expected in cases:
            with self.subTest(text=text, new=new):
                self.assertEqual(
                    renamed(text, label, old, new, columns), expected
                )


class TableTest(unittest.TestCase):
    """The table."""

    def test_csv_round_trip(self) -> None:
        """A file is read and written back unchanged."""
        table: Table = Table.from_csv(TEXT)
        self.assertEqual(table.columns, ["D", "R", "LOC", "Note"])
        self.assertEqual(table.rows, ["small", "big"])
        self.assertEqual(table.text((1, 3)), "a, b")
        self.assertEqual(table.to_csv(), TEXT)
        with tempfile.TemporaryDirectory() as directory:
            path: Path = Path(directory) / "t.csv"
            table.save(path)
            self.assertEqual(Table.load(path).to_csv(), TEXT)

    def test_short_rows_filled(self) -> None:
        """Short rows get empty cells."""
        table: Table = Table.from_csv("x,A,B\nr,1\n")
        self.assertEqual(table.cells, [["1", ""]])
        self.assertEqual(Table.from_csv("").columns, [])

    def test_values(self) -> None:
        """Formulas are worked out; empty cells have no value."""
        values, problems = Table.from_csv(TEXT).values()
        self.assertEqual(problems, {})
        self.assertEqual(values[(0, 1)], 0.125)
        self.assertEqual(values[(1, 2)], 1.5)
        self.assertNotIn((0, 3), values)

    def test_problems(self) -> None:
        """Bad cells, loops and twice-used labels are problems."""
        table: Table = Table.from_csv("s,A,B,A\nr,x,=B,1\nq,=A@nowhere,=C,2\n")
        table.check_column("A", positive)
        problems: dict[tuple[int, int], str] = table.values()[1]
        self.assertIn("Not a number", problems[(0, 0)])
        self.assertIn("uses itself", problems[(0, 1)])
        self.assertIn("used twice", problems[(LABELS, 2)])
        self.assertIn("No row nowhere", problems[(1, 0)])
        self.assertIn("No column C", problems[(1, 1)])

    def test_checkers(self) -> None:
        """Checkers apply to their row or column, never the labels."""
        table: Table = Table.from_csv(TEXT)
        table.check_column("D", positive)
        table.check_row("small", lambda value: "" if value < 2 else "Big")
        self.assertEqual(table.values()[1], {})
        self.assertEqual(table.problem((0, 0), "-1"), "Must be above zero")
        self.assertEqual(table.problem((0, 0), "3"), "Big")
        self.assertEqual(table.problem((1, LABELS), "-1"), "")

    def test_problem_elsewhere(self) -> None:
        """A change that breaks another cell is refused, naming it;
        the table is left as it was."""
        table: Table = Table.from_csv(TEXT)
        table.check_column("R", positive)
        self.assertEqual(
            table.problem((0, 0), "-0.25"),
            'Makes R@"small" wrong: Must be above zero',
        )
        self.assertEqual(table.problem((LABELS, 0), "Dia"), "")
        self.assertIn("used twice", table.problem((LABELS, 0), "LOC"))
        self.assertEqual(table.problem((0, 0), "0.3"), "")
        self.assertEqual(table.to_csv(), TEXT)

    def test_rename(self) -> None:
        """A label renamed is renamed in the formulas naming it; the
        values stay; other places have no changes."""
        table: Table = Table.from_csv(TEXT)
        values: dict[tuple[int, int], float] = table.values()[0]
        self.assertEqual(
            table.rename_changes((LABELS, 0), "Dia"),
            {(0, 1): "=Dia/2", (1, 1): "=Dia/2"},
        )
        self.assertEqual(table.rename_changes((LABELS, 0), "D"), {})
        self.assertEqual(table.rename_changes((LABELS, 1), "Radius"), {})
        self.assertEqual(table.rename_changes((LABELS, LABELS), "x"), {})
        self.assertEqual(table.rename_changes((0, 0), "x"), {})
        self.assertEqual(table.rename((0, LABELS), "1/4 in"), 1)
        self.assertEqual(table.text((1, 2)), '=LOC@"1/4 in"*2')
        self.assertEqual(table.rename((LABELS, 0), "Dia"), 2)
        self.assertEqual(table.columns, ["Dia", "R", "LOC", "Note"])
        self.assertEqual(table.values(), (values, {}))
        self.assertEqual(
            Table.from_csv("s,D\nr, = D\n").rename_changes((LABELS, 0), "E"),
            {(0, 0): " = E"},
        )
        self.assertEqual(
            Table.from_csv("D,D\nr,=D\n").rename_changes(
                (LABELS, LABELS), "E"
            ),
            {},
        )

    def test_text(self) -> None:
        """Text is a note, a problem only where a number is checked
        for, or named by a formula."""
        table: Table = Table.from_csv(TEXT)
        self.assertEqual(table.problem((0, 3), "a note"), "")
        self.assertIn("is not a number", table.problem((0, 3), "=Note@big"))
        table.check_column("Note", positive)
        self.assertEqual(table.problem((0, 3), "x"), "Not a number: x")

    def test_old_problems_do_not_block(self) -> None:
        """A problem already there does not refuse other changes."""
        table: Table = Table.from_csv("s,A,B\nr,=C,1\n")
        self.assertEqual(table.problem((0, 1), "2"), "")

    def test_moved(self) -> None:
        """Picked ones land together at the gap, in their order."""
        self.assertEqual(moved(5, [3, 1], 0), [1, 3, 0, 2, 4])
        self.assertEqual(moved(5, [0, 2, 3], 5), [1, 4, 0, 2, 3])
        self.assertEqual(moved(5, [1, 3], 3), [0, 2, 1, 3, 4])
        self.assertEqual(moved(3, [1], 1), [0, 1, 2])

    def test_move_columns_keeps_formulas(self) -> None:
        """Moving columns and rows changes no value."""
        table: Table = Table.from_csv(TEXT)
        before: dict[tuple[int, int], float] = table.values()[0]
        self.assertEqual(table.move_columns([2, 1], 0), [0, 1])
        self.assertEqual(table.columns, ["R", "LOC", "D", "Note"])
        self.assertEqual(table.move_rows([1], 0), [0])
        self.assertEqual(table.rows, ["big", "small"])
        after: dict[tuple[int, int], float] = table.values()[0]
        self.assertEqual(after[(1, 0)], before[(0, 1)])
        self.assertEqual(after[(0, 1)], before[(1, 2)])

    def test_history(self) -> None:
        """Undo and Redo go back and forth."""
        table: Table = Table.from_csv(TEXT)
        history: History = History(table)
        self.assertFalse(history.undo())
        history.record()
        table.set_text((0, 0), "9")
        history.record()
        table.move_rows([1], 0)
        self.assertTrue(history.undo())
        self.assertEqual(table.rows, ["small", "big"])
        self.assertTrue(history.undo())
        self.assertEqual(table.to_csv(), TEXT)
        self.assertTrue(history.redo())
        self.assertEqual(table.text((0, 0)), "9")
        history.record()
        self.assertFalse(history.redo())


if __name__ == "__main__":
    unittest.main()
