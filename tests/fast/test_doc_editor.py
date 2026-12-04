"""Tests for `scraftcam.doc_editor`: the user's editor (#c63)."""

import subprocess
import time
import unittest
from collections.abc import Callable
from pathlib import Path

from scraftcam import doc_editor


def installed(*names: str) -> Callable[[str], str | None]:
    """Return a `which()` that finds only the programs named."""

    def which(program: str) -> str | None:
        """Find a program among those named."""
        return f"/usr/bin/{program}" if program in names else None

    return which


class ChoicesTest(unittest.TestCase):
    """The editors offered, in order."""

    def test_order(self) -> None:
        """The running Emacs first (#e42), then `$VISUAL`, `$EDITOR`,
        gvim, VS Code; once each."""
        found: list[doc_editor.Choice] = doc_editor.choices(
            {"VISUAL": "code", "EDITOR": "vim"},
            installed(
                "emacs", "emacsclient", "gvim", "vim", "code", "konsole"
            ),
        )
        self.assertEqual(
            [choice.command for choice in found],
            [
                "emacsclient --reuse-frame --no-wait -a emacs {file}",
                "code {file}",
                "konsole -e vim {file}",
                "gvim {file}",
            ],
        )

    def test_vim_in_a_terminal(self) -> None:
        """Without gvim, Vim runs in the first terminal found."""
        found: list[doc_editor.Choice] = doc_editor.choices(
            {}, installed("vim", "gnome-terminal")
        )
        self.assertEqual(
            [choice.command for choice in found],
            ["gnome-terminal -- vim {file}"],
        )
        self.assertEqual(doc_editor.choices({}, installed()), [])


class ArgumentsTest(unittest.TestCase):
    """The words that edit a page."""

    def test_arguments(self) -> None:
        """`{file}` replaced, or the page added; empty refused."""
        page: Path = Path("/shop/my page.md")
        self.assertEqual(
            doc_editor.arguments("code --wait {file}", page),
            ["code", "--wait", "/shop/my page.md"],
        )
        self.assertEqual(
            doc_editor.arguments("emacs", page), ["emacs", "/shop/my page.md"]
        )
        with self.assertRaises(ValueError):
            doc_editor.arguments("  ", page)


if __name__ == "__main__":
    unittest.main()


class EditorWaitTest(unittest.TestCase):
    """The editor is waited for (#e58) and Emacs brought forward
    (#e57)."""

    def test_names(self) -> None:
        """The top line names the editor, not its terminal."""
        self.assertEqual(
            doc_editor.editor_name(
                "emacsclient --reuse-frame --no-wait -a emacs {file}"
            ),
            "Emacs",
        )
        self.assertEqual(
            doc_editor.editor_name("konsole -e vim {file}"), "Vim"
        )
        self.assertEqual(doc_editor.editor_name("kate {file}"), "kate")
        self.assertEqual(doc_editor.editor_name("'"), "your editor")

    def test_follow_up(self) -> None:
        """Only `emacsclient` is told to raise its frame."""
        self.assertEqual(
            doc_editor.follow_up("emacsclient -n {file}"),
            doc_editor.EMACS_RAISE,
        )
        self.assertEqual(doc_editor.follow_up("code {file}"), ())

    def test_no_zombie(self) -> None:
        """A finished editor is reaped without anyone calling `wait`."""
        process: subprocess.Popen[bytes] = doc_editor.edit(
            "true {file}", Path("page.md")
        )
        deadline: float = time.monotonic() + 5
        while process.returncode is None and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual(process.returncode, 0)
