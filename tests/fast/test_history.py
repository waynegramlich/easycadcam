"""Tests for `overlay_tree_gui.history`: recording, undo, redo, merging."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from overlay_tree_gui import history
from overlay_tree_gui.history import History, Source
from overlay_tree_gui.overrides import override


class HistoryTest(unittest.TestCase):
    """Undo and redo of recorded actions."""

    @override
    def setUp(self) -> None:
        """Make a scratch shop with one file and a fresh History."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.shop: Path = Path(scratch)
        self.drill: Path = self.shop / "tools" / "drill.toml"
        self.drill.parent.mkdir(parents=True)
        self.drill.write_text("d = 1\n", encoding="utf-8", newline="\n")
        self.history: History = History()
        self.told: int = 0
        self.history.listen(self.count)

    def count(self) -> None:
        """Count the History's changes."""
        self.told += 1

    def edit(self, text: str, *, key: str = "") -> None:
        """Change the drill's file as one action."""
        with self.history.action("changed d", key=key) as action:
            action.touch(self.drill)
            self.drill.write_text(text, encoding="utf-8", newline="\n")

    def test_undo_redo(self) -> None:
        """An edit is undone and redone, and listeners are told."""
        self.assertEqual(self.history.undo_problem(), "Nothing to undo.")
        self.edit("d = 2\n")
        self.assertEqual(self.history.undo_text(), "Undo: changed d")
        self.history.undo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 1\n")
        self.assertEqual(self.history.redo_text(), "Redo: changed d")
        self.history.redo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 2\n")
        self.assertEqual(self.told, 3)

    def test_unchanged_is_not_recorded(self) -> None:
        """An action that changes nothing makes no entry."""
        self.edit("d = 1\n")
        self.assertEqual(self.history.done, [])

    def test_merge_until_sealed(self) -> None:
        """A field's visit is one entry; sealing starts the next."""
        self.edit("d = 2\n", key="drill d")
        self.edit("d = 3\n", key="drill d")
        self.assertEqual(len(self.history.done), 1)
        self.history.seal()
        self.edit("d = 4\n", key="drill d")
        self.assertEqual(len(self.history.done), 2)
        self.history.undo()
        self.history.undo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 1\n")

    def test_merge_back_to_start_drops_entry(self) -> None:
        """Typing a value back to what it was leaves no entry."""
        self.edit("d = 2\n", key="drill d")
        self.edit("d = 1\n", key="drill d")
        self.assertEqual(self.history.done, [])

    def test_new_change_drops_redo(self) -> None:
        """A new change after an undo drops what could be redone."""
        self.edit("d = 2\n")
        self.history.undo()
        self.edit("d = 5\n")
        self.assertEqual(self.history.redo_problem(), "Nothing to redo.")

    def test_changed_outside(self) -> None:
        """An entry whose file changed outside the GUI is refused."""
        self.edit("d = 2\n")
        self.drill.write_text("d = 9\n", encoding="utf-8", newline="\n")
        self.assertIn("changed outside", self.history.undo_problem())

    def test_copy_tree(self) -> None:
        """A directory copied in, with new parents, is undone whole."""
        target: Path = self.shop / "tooling" / "vise" / "kurt"
        with self.history.action("copied kurt") as action:
            action.touch(target)
            target.mkdir(parents=True)
            (target / "vise.toml").write_text(
                "v\n", encoding="utf-8", newline="\n"
            )
        self.history.undo()
        self.assertFalse((self.shop / "tooling").exists())
        self.history.redo()
        self.assertEqual(
            (target / "vise.toml").read_text(encoding="utf-8"), "v\n"
        )

    def test_delete_and_mcp_label(self) -> None:
        """A delete is undone; an MCP change is marked so."""
        self.history.source = Source.MCP
        with self.history.action("deleted drill") as action:
            action.touch(self.drill)
            self.drill.unlink()
        self.assertEqual(self.history.undo_text(), "Undo: deleted drill (MCP)")
        self.history.undo()
        self.assertTrue(self.drill.is_file())

    def test_made_by(self) -> None:
        """`made_by()` marks a block's changes, then restores."""
        with self.history.made_by(Source.MCP):
            self.edit("d = 2\n")
        self.edit("d = 3\n")
        self.assertEqual(self.history.done[0].source, Source.MCP)
        self.assertEqual(self.history.done[1].source, Source.GUI)

    def test_failed_action_recorded(self) -> None:
        """What an action that raises did change can be undone."""
        with (
            self.assertRaises(OSError),
            self.history.action("broke") as action,
        ):
            action.touch(self.drill)
            self.drill.write_text("x\n", encoding="utf-8", newline="\n")
            raise OSError("disk full")
        self.history.undo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 1\n")

    def test_kept_through_a_restart(self) -> None:
        """Saved and read back, an edit can still be undone and redone;
        a delete keeps no contents after."""
        self.edit("d = 2\n")
        self.history.undo()
        self.edit("d = 3\n")
        kept: Path = self.shop / "kept"
        history.save_history(self.history, kept)
        again: History = History()
        history.load_history(again, kept)
        self.assertEqual(again.undo_text(), "Undo: changed d")
        again.undo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 1\n")
        again.redo()
        self.assertEqual(self.drill.read_text(encoding="utf-8"), "d = 3\n")

        # Another format is left out quietly.
        toml: Path = kept / "history.toml"
        toml.write_text(toml.read_text().replace("format = 1", "format = 9"))
        other: History = History()
        history.load_history(other, kept)
        self.assertEqual(other.done, [])

    def test_too_big(self) -> None:
        """A change over the size kept is recorded, not undoable, and
        says why (#a39)."""
        with mock.patch.object(history, "MOST_KEPT", 4):
            self.edit("d = 12345\n")
        self.assertIn("too big to keep", self.history.undo_problem())
        self.assertEqual(self.history.done[0].changes, [])

    def test_limit(self) -> None:
        """Only the last `LIMIT` entries are kept."""
        for number in range(history.LIMIT + 5):
            self.edit(f"d = {number + 2}\n")
        self.assertEqual(len(self.history.done), history.LIMIT)


if __name__ == "__main__":
    unittest.main()
