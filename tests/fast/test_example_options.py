"""The example's command line (`T.ge~4` #s21): `-h` says its options
and the GUI's commands, and an unknown option is refused, the GUI not
opened."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import commands, early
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

    def test_clone_port(self) -> None:
        """The clone's port, in `layeredtree`'s own clone only."""
        cases: list[tuple[str, int]] = [
            ("", 0),
            ('side = "layeredtree"\nport = 8766\n', 8766),
            ('side = "easycadcam"\nport = 8767\n', 0),
            ('side = "layeredtree"\nport = 0\n', 0),
            ('side = "layeredtree"\n', 0),
        ]
        text: str
        port: int
        for text, port in cases:
            with self.subTest(text=text):
                top: Path = Path(
                    self.enterContext(tempfile.TemporaryDirectory())
                )
                if text:
                    (top / ".clone.toml").write_text(text, encoding="utf-8")
                self.assertEqual(example.clone_port(top), port)

    def test_open_port(self) -> None:
        """`--mcp` is used as asked; without it, the clone's port, only
        when shown; a taken one is said, and the GUI goes on."""
        server: early.EarlyServer = early.EarlyServer()
        cases: list[tuple[list[str], bool, list[str] | None, int]] = [
            (["--mcp", "9001"], False, ["--mcp", "9001"], 9001),
            ([], False, ["--mcp", "8766"], 8766),
            (["--headless"], True, ["--headless"], 0),
            (["--mcp", "0"], False, ["--mcp", "0"], 0),
        ]
        arguments: list[str]
        headless: bool
        opened: list[str] | None
        port: int
        with mock.patch.object(example, "clone_port", return_value=8766):
            for arguments, headless, opened, port in cases:
                with (
                    self.subTest(arguments=arguments),
                    mock.patch.object(
                        early,
                        "open_early",
                        return_value=server if port else None,
                    ) as opens,
                ):
                    self.assertEqual(
                        example.open_port(
                            arguments, headless=headless, top=Path()
                        ),
                        (server if port else None, port),
                    )
                    opens.assert_called_once_with(opened)
            said: io.StringIO = io.StringIO()
            with (
                mock.patch.object(
                    early, "open_early", side_effect=SystemExit("taken")
                ),
                contextlib.redirect_stderr(said),
            ):
                self.assertEqual(
                    example.open_port([], headless=False, top=Path()),
                    (None, 0),
                )
                self.assertEqual(said.getvalue(), "taken; no MCP\n")
                with self.assertRaises(SystemExit):
                    example.open_port(
                        ["--mcp", "9001"], headless=False, top=Path()
                    )

    def test_layout_kept(self) -> None:
        """Shown on the screen, the windows' layout is kept; drawn
        offscreen, as by a test, it is not (`T.mi~2` #y11)."""
        arguments: list[str]
        kept: bool
        for arguments, kept in ([], True), (["--headless"], False):
            with (
                self.subTest(arguments=arguments),
                mock.patch.object(example, "convert"),
                mock.patch.object(
                    example, "open_port", return_value=(None, 0)
                ),
                mock.patch("layeredtree.gui.app.App"),
                mock.patch(
                    "layeredtree.gui.window.run", return_value=0
                ) as run,
            ):
                self.assertEqual(example.main(arguments), 0)
                self.assertIs(run.call_args.args[0].keep_layout, kept)

    def test_epilog(self) -> None:
        """The commands' line names an option's command with its
        value."""
        self.assertIn("--generate-zipapp=FILE", commands.epilog())
        self.assertTrue(commands.epilog().endswith("."))


if __name__ == "__main__":
    unittest.main()
