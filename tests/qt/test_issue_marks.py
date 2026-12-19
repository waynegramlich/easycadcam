"""Issue marks in the tree, the press on one, and the lines at a
panel's top (`T.d~8` #S6, #i08-#i12).

Run alone with `python3 -m unittest tests.qt.test_issue_marks`.
"""

import unittest
from pathlib import Path, PurePosixPath

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from layeredtree import identity
from layeredtree.gui import window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.tree import DIRECTORY, FILE, ROOT_PATH, Node
from layeredtree.gui.views import MARK_MARGIN, Panel, TreeView
from layeredtree.overlay.checks import Issue, Severity
from layeredtree.overrides import override
from tests import qt_app


def node(path: str, kind: str = DIRECTORY) -> Node:
    """Return a node at a made-up path, shown by its name."""
    made: Node = Node(
        Path(path).name, DIRECTORY if kind == DIRECTORY else FILE, Path(path)
    )
    made.shown = Path(path).name
    return made


class MarksTest(unittest.TestCase):
    """Marks on a bare tree: counted, summed while closed, pressed."""

    @override
    def setUp(self) -> None:
        """A tree: top > tools > drill (2 issues), top > a (1)."""
        qt_app.process_events()
        self.top: Node = node("/s/top")
        tools: Node = node("/s/top/tools")
        drill: Node = node("/s/top/tools/drill", FILE)
        tools.children.append(drill)
        self.top.children = [tools, node("/s/top/a", FILE)]
        self.tree: TreeView = TreeView()
        self.addCleanup(self.tree.close)
        self.tree.fill([self.top], 1)
        self.tree.show_issues(
            {
                "/s/top/tools/drill": {"Important": 1, "Other": 1},
                "/s/top/a": {"Other": 1},
            }
        )
        self.tree.show()
        qt_app.process_events()

    def text(self, path: str) -> str:
        """Return an item's text."""
        found = self.tree.item_at_path(Path(path))
        assert found is not None
        return found.text(0)

    def test_closed_sums(self) -> None:
        """A closed node shows what is under it; open, its own only;
        none, no mark."""
        top = self.tree.item_at_path(Path("/s/top"))
        assert top is not None
        top.setExpanded(False)
        self.tree.remark(top)
        self.assertEqual(self.text("/s/top"), "top (Important:1, Other:2)!")
        top.setExpanded(True)
        self.tree.remark(top)
        self.assertEqual(self.text("/s/top"), "top")
        self.assertEqual(self.text("/s/top/a"), "a (Other:1)!")
        self.assertEqual(
            self.text("/s/top/tools"), "tools (Important:1, Other:1)!"
        )

    def test_press_opens_down(self) -> None:
        """A press on a closed node's mark opens down to the nodes with
        issues; a press on its name selects it, opening nothing."""
        top = self.tree.item_at_path(Path("/s/top"))
        tools = self.tree.item_at_path(Path("/s/top/tools"))
        assert top is not None and tools is not None
        tools.setExpanded(False)
        top.setExpanded(False)
        self.tree.remark(top)
        self.assertFalse(tools.isExpanded())
        rect = self.tree.visualItemRect(top)
        QTest.mouseClick(
            self.tree.viewport(),
            Qt.MouseButton.LeftButton,
            pos=QPoint(rect.left() + 30, rect.center().y()),
        )
        self.assertFalse(top.isExpanded())
        where: int = self.tree.mark_left(top, self.top) + 2 * MARK_MARGIN
        QTest.mouseClick(
            self.tree.viewport(),
            Qt.MouseButton.LeftButton,
            pos=QPoint(where, rect.center().y()),
        )
        self.assertTrue(top.isExpanded())
        self.assertTrue(tools.isExpanded())
        self.assertEqual(
            self.text("/s/top/tools/drill"), "drill (Important:1, Other:1)!"
        )


class PanelLinesTest(ActingTest):
    """The app's issues on its nodes: marks, panel lines, MCP."""

    def test_lines_and_press(self) -> None:
        """A backup (hidden: the root's) and a badly named file (its
        own) in the example tree: Other on its root, a line at its
        panel's top, Important on the file; `issue_mark` opens."""
        place: Path
        top: window.Window
        place, top, _, _ = qt_app.pat_tree(self)
        # Wide enough that the root's mark shows after its label, which
        # says "editable" (`T.ge~4` #S3; a narrower tree hides it, #o74).
        self.act("window_resize", width=1200, height=800)
        (place / "notes.md~").write_text("x", encoding="utf-8")
        (place / "bad?.md").write_text("= x", encoding="utf-8")

        # Off at first, no marks; switched on, they show (#j48, #j49).
        top.model.reload_tree()
        top.redraw()
        root: str = str((place / "tree.toml").resolve())
        self.assertEqual(top.issue_lines(root), [])
        window_exposed.source_switch("Important", True)
        window_exposed.source_switch("Other", True)
        lines: list[str] = top.issue_lines(root)
        self.assertEqual(
            [line.split(":")[0] for line in lines],
            ["Other"],
        )

        self.assertIn("Other: An editor's backup file.", lines)
        bad = top.tree.item_at_path((place / "bad?.md").resolve())
        assert bad is not None
        self.assertTrue(bad.text(0).endswith(" (Important:1)!"))

        # A node with no page: its lines above its own file's text
        # (`T.d~8` #j59), or under "No documentation" with no file.
        def no_page(_node: str) -> Path | None:
            """Return no page, as for a node with none."""
            return None

        top.preview.page_of = no_page
        bad_path: str = str((place / "bad?.md").resolve())
        top.preview.show_node(bad_path)
        self.assertIs(top.preview.currentWidget(), top.preview.text)
        shown: str = top.preview.text.toPlainText()
        self.assertTrue(shown.startswith("Important: Bad name"), shown)
        self.assertIn("= x", shown)
        top.preview.file_of = no_page
        top.preview.show_node(bad_path)
        self.assertIn("Important: Bad name", top.preview.empty.text())
        window_exposed.select(root)
        panel: Panel = top.panels[top.current]
        self.assertFalse(panel.issue_lines.isHidden())
        self.assertIn("An editor's backup file.", panel.issue_lines.text())
        item = top.tree.item_at_path(Path(root))
        assert item is not None
        self.assertTrue(item.text(0).endswith(")!"))
        item.setExpanded(False)
        window_exposed.issue_mark(root)
        self.assertTrue(item.isExpanded())

    def test_nags(self) -> None:
        """What a tree's `[contents]` asks for is marked from the
        start, the issues layers still off (`T.d~3` #u95), and goes
        when it is written."""
        place: Path
        top: window.Window
        place, top, _, _ = qt_app.pat_tree(self)
        page: Path = place / "stub.md"
        page.write_text("# Stub\n", encoding="utf-8")
        (place / "notes.md~").write_text("x", encoding="utf-8")
        (place / "SCHEMA.toml").write_text(
            "[contents]\nenable = true\nnag_stub = true\n", encoding="utf-8"
        )
        top.model.reload_tree()
        top.redraw()
        item = top.tree.item_at_path(page.resolve())
        assert item is not None
        self.assertTrue(item.text(0).endswith(" (Other:1)!"), item.text(0))
        self.assertEqual(
            top.issue_lines(str(page.resolve())),
            ["Other: Nothing written yet: the page has only a title."],
        )

        # The backup, an issue but no nag, waits for its layer.
        every: list[str] = [
            issue.text
            for found in top.model.node_issues().values()
            for issue in found
        ]
        self.assertNotIn("An editor's backup file.", every)
        page.write_text("# Stub\n\nText.\n", encoding="utf-8")
        top.model.reload_tree()
        top.redraw()
        self.assertEqual(top.issue_lines(str(page.resolve())), [])

    def test_guide_top(self) -> None:
        """An issue on the page of a layer whose top node is no
        file's (the Guide's) is on that node (`T.d~3` #u95)."""
        top: window.Window = qt_app.pat_tree(self)[1]
        guide: Path = identity.current().guide.resolve()
        issue: Issue = Issue(
            "guide", PurePosixPath("README.md"), Severity.OTHER, "X.", True
        )
        top.model.issue_places = [(guide / "README.md", issue)]
        self.assertEqual(top.model.node_issues(), {str(ROOT_PATH): [issue]})


if __name__ == "__main__":
    unittest.main()
