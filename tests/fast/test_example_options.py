"""The example's command line (`T.ge~4` #s21): `-h` says its options
and the GUI's commands, and an unknown option is refused, the GUI not
opened."""

import contextlib
import io
import unittest
from unittest import mock

from layeredtree import commands
from layeredtree.example import __main__ as example


class OptionsTest(unittest.TestCase):
    """`main()`'s options, the GUI never started."""

    def run_main(self, arguments: list[str]) -> tuple[int, str, str]:
        """Run `main()`, the GUI stubbed, and return how it ended.

        Arguments:
        * `arguments` (`list[str]`): The command line.

        Returns:
        * (`tuple[int, str, str]`): Its exit status, what it printed
          and what it printed as errors.
        """
        out: io.StringIO = io.StringIO()
        err: io.StringIO = io.StringIO()
        status: int = -1
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
            mock.patch.object(example, "check", return_value=7),
            mock.patch("layeredtree.early.open_early") as early,
        ):
            try:
                status = example.main(arguments)
            except SystemExit as stop:
                status = int(stop.code or 0)
            early.assert_not_called()
        return status, out.getvalue(), err.getvalue()

    def test_help(self) -> None:
        """`-h` says the options and every command, then stops."""
        status: int
        out: str
        status, out, _ = self.run_main(["-h"])
        self.assertEqual(status, 0)
        option: str
        for option in ("--headless", "--mcp PORT", "--wait", "--check"):
            self.assertIn(option, out)
        word: str
        for word in commands.COMMANDS:
            self.assertIn(word, " ".join(out.split()))

    def test_unknown_refused(self) -> None:
        """An unknown option is refused, saying which."""
        status: int
        err: str
        status, _, err = self.run_main(["--bogus"])
        self.assertEqual(status, 2)
        self.assertIn("--bogus", err)

    def test_check(self) -> None:
        """`--check` runs the check, not the GUI."""
        self.assertEqual(self.run_main(["--check"])[0], 7)

    def test_epilog(self) -> None:
        """The commands' line names an option's command with its
        value."""
        self.assertIn("--generate-zipapp=FILE", commands.epilog())
        self.assertTrue(commands.epilog().endswith("."))


if __name__ == "__main__":
    unittest.main()
