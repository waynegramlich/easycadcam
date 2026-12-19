"""The workspace tab's sub-tabs (`T.was~7` #w75, #w76, #w82): one open,
each showing its section of the one tree alone.

Run alone with `python3 -m unittest tests.qt.test_workspace_tabs`.
"""

import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QTreeWidgetItem, QWidget

from layeredtree.gui import window
from layeredtree.gui.acting import Acted, ActingTest
from layeredtree.gui.tree import (
    DIRECTORY,
    LAYERS_PATH,
    TREE_PATH,
    VIEWS_PATH,
    Node,
)
from layeredtree.gui.views import PATH_ROLE
from layeredtree.overrides import override
from layeredtree.workspace import (
    Preferences,
    preferences_file,
    read_preferences,
    write_preferences,
)
from tests import qt_app

# The window's workspace tab, as `gui_state` names it.
AREA: str = "window 0 > workspace"


class WorkspaceTabsTest(ActingTest):
    """The example tree's window."""

    @override
    def setUp(self) -> None:
        """The example tree in a window."""
        self.top: window.Window
        _, self.top = qt_app.example_window(self)

    def rows(self) -> list[str]:
        """Return the paths of the tree's top rows that show."""
        found: list[str] = []
        place: int
        for place in range(self.top.tree.topLevelItemCount()):
            item: QTreeWidgetItem | None = self.top.tree.topLevelItem(place)
            if item is not None and not item.isHidden():
                found.append(str(item.data(0, PATH_ROLE)))
        return found

    def test_tree_first(self) -> None:
        """[Tree] is open at first, its section alone, opened."""
        self.assert_shown(
            AREA, tabs=["Sources", "Views", "Tree", "Preferences"], open="Tree"
        )
        self.assertEqual(self.rows(), [str(TREE_PATH)])
        item: QTreeWidgetItem | None = self.top.tree.item_at_path(TREE_PATH)
        assert item is not None
        self.assertTrue(item.isExpanded())

    def test_each_page(self) -> None:
        """Each sub-tab shows its section; Preferences, no tree."""
        cases: list[tuple[str, Path]] = [
            ("Sources", LAYERS_PATH),
            ("Views", VIEWS_PATH),
            ("Tree", TREE_PATH),
        ]
        name: str
        path: Path
        for name, path in cases:
            with self.subTest(name=name):
                self.assertEqual(
                    self.act("workspace_tab", name=name).result,
                    f"showing {name}",
                )
                self.assertEqual(self.rows(), [str(path)])
                self.assertFalse(self.top.tree.isHidden())
                self.assertTrue(self.top.preferences_page.isHidden())

        # Preferences: the tree hides, its page shows.
        self.act("workspace_tab", name="Preferences")
        self.assertTrue(self.top.tree.isHidden())
        self.assertFalse(self.top.preferences_page.isHidden())

        # Kept through a redraw of the tree.
        self.act("workspace_tab", name="Sources")
        self.top.model.reload_tree()
        self.top.redraw()
        self.assertEqual(self.rows(), [str(LAYERS_PATH)])

    def test_tree_controls(self) -> None:
        """Search, [Prev New] [Next New] [Clear New] and Preview show
        only with [Tree] (#w83)."""
        self.assertFalse(self.top.tree_controls.isHidden())
        for name in ("Sources", "Views", "Preferences"):
            with self.subTest(name=name):
                self.act("workspace_tab", name=name)
                self.assertTrue(self.top.tree_controls.isHidden())
        self.act("workspace_tab", name="Tree")
        self.assertFalse(self.top.tree_controls.isHidden())

    def test_sources_page(self) -> None:
        """[Sources] holds [Add Tree] and [Add Source] (#w79); a
        source's row opens its top page (#w77)."""
        controls: QWidget = self.top.sources_controls
        self.assertTrue(controls.isHidden())
        self.act("workspace_tab", name="Sources")
        self.assertFalse(controls.isHidden())
        for label in ("Add Tree", "Add Source"):
            self.assertIs(self.top.buttons[label].parentWidget(), controls)
        self.act("workspace_tab", name="Tree")
        self.assertTrue(controls.isHidden())
        self.act("workspace_tab", name="Sources")

        # A source's row: its top page in the panel.
        section: QTreeWidgetItem | None = self.top.tree.item_at_path(
            LAYERS_PATH
        )
        assert section is not None
        rows: list[QTreeWidgetItem] = [
            child
            for place in range(section.childCount())
            if (child := section.child(place)) is not None
        ]
        pages: list[QTreeWidgetItem | None] = [
            self.top.source_page(self.top.tree.node_of(each)) for each in rows
        ]
        # Each row's page is its own source's, matched by switch (two
        # sources may share a label); a node under [Tree] is no row.
        each: QTreeWidgetItem
        found: QTreeWidgetItem | None
        for each, found in zip(rows, pages, strict=True):
            assert found is not None
            mine: Node | None = self.top.tree.node_of(each)
            theirs: Node | None = self.top.tree.node_of(found)
            assert mine is not None and theirs is not None
            self.assertEqual(theirs.switch, mine.switch)
            self.assertIsNone(self.top.source_page(theirs))
        row: QTreeWidgetItem = rows[0]
        page: QTreeWidgetItem | None = pages[rows.index(row)]
        assert page is not None
        row_node: Node | None = self.top.tree.node_of(row)
        assert row_node is not None
        self.act("select", path=str(row_node.path))
        shown: Node | None = self.top.panels[self.top.current].node
        assert shown is not None
        self.assertEqual(shown, self.top.tree.node_of(page))

    def test_preferences(self) -> None:
        """[Preferences] shows the editor command; a change is kept at
        once, recorded as `preference_set`, and [Undo] puts it back
        (#w75)."""
        place: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.top.model.workspace = place / "workspaces" / "default.toml"
        file: Path = preferences_file(self.top.model.workspace)
        file.parent.mkdir(parents=True, exist_ok=True)
        write_preferences(Preferences("kate {file}"), file)
        self.act("workspace_tab", name="Preferences")
        self.assert_shown(AREA, editor="kate {file}")

        # Typed and left: kept.
        self.top.editor_field.setText("  emacs {file} ")
        self.top.editor_field.editingFinished.emit()
        self.assertEqual(read_preferences(file).editor, "emacs {file}")
        self.act("history_button", label="Undo")
        self.assertEqual(read_preferences(file).editor, "kate {file}")

        # The open page follows [Undo] and [Redo] (`T.mi~2` #y23).
        self.assert_shown(AREA, editor="kate {file}")
        self.act("history_button", label="Redo")
        self.assert_shown(AREA, editor="emacs {file}")

        # Over MCP; an unknown one refused.
        did: Acted = self.act(
            "preference_set", name="editor", value="ed {file}"
        )
        self.assertEqual(read_preferences(file).editor, "ed {file}")
        self.assertEqual(
            did.lines(AREA), ["editor: 'emacs {file}' -> 'ed {file}'"]
        )
        did = self.act("preference_set", name="colour", value="red")
        self.assertIn("No preference", str(did.result))
        self.assertEqual(did.lines(AREA), [])

    def test_let_go(self) -> None:
        """Chosen sub-tabs stay chosen where they are dropped; the empty
        space beside them lets them go (`#w95`)."""
        self.act("workspace_tab_choose", name="Sources", on=True)
        self.act("workspace_tab_choose", name="Views", on=True)
        self.act("workspace_tab_move", names=["Sources", "Views"], to=4)
        self.assert_shown(
            AREA,
            tabs=["Tree", "Preferences", "Sources", "Views"],
            chosen=["Sources", "Views"],
        )
        self.act("workspace_tabs_let_go")
        self.assert_shown(AREA, chosen=[])
        again: Acted = self.act("workspace_tabs_let_go")
        self.assertEqual(again.lines(AREA), [])

    def test_kept(self) -> None:
        """The layout keeps the open sub-tab and each one's place;
        restored, they come back (#w78, #w84); an older layout's
        unknown sub-tab is skipped."""
        self.top.resize(300, 120)
        self.top.tree.expandAll()
        self.act("workspace_tab", name="Views")
        self.top.tree.expandAll()
        bar = self.top.tree.verticalScrollBar()
        bar.setValue(bar.maximum())
        kept: int = bar.value()
        self.assertGreater(kept, 0)  # The page really scrolled.
        # Kept live while shown, too.
        live: object = self.top.snapshot()["scrolls"]
        assert isinstance(live, dict)
        self.assertEqual(live["Views"], kept)
        self.act("workspace_tab", name="Sources")
        row: dict[str, object] = self.top.snapshot()
        self.assertEqual(row["sub_tab"], "Sources")
        scrolls: object = row["scrolls"]
        assert isinstance(scrolls, dict)
        self.assertEqual(scrolls["Views"], kept)

        # Back to Views: its place again.
        self.act("workspace_tab", name="Views")
        self.assertEqual(bar.value(), kept)

        # Restored in a fresh state.
        self.act("workspace_tab", name="Tree")
        self.top.scrolls = {}
        self.top.restore_sub_tab(
            {**row, "sub_tab": "Views", "scrolls": {**scrolls, "Tree": 7}}
        )
        # The layout's place for the page left stands (no overwrite).
        self.assertEqual(self.top.scrolls["Tree"], 7)
        self.assert_shown(AREA, open="Views")
        self.assertEqual(bar.value(), kept)
        self.top.restore_sub_tab({"sub_tab": "Designs"})
        self.assert_shown(AREA, open="Views")

    def test_first_sub_tab(self) -> None:
        """With no layout: [Tree], unless a source is missing or waits
        for [Follow], then [Sources] (#w80)."""
        self.top.first_sub_tab()
        self.assert_shown(AREA, open="Tree")
        self.top.model.missing = [Node("gone", DIRECTORY, Path("/gone"))]
        self.top.first_sub_tab()
        self.assert_shown(AREA, open="Sources")

    def test_old_layout(self) -> None:
        """An older layout's `(tree)` tab comes back as the workspace
        tab, its eye kept (#w85)."""
        self.top.restore(
            {
                "tabs": [
                    {"node": "(tree)", "eye": False},
                    {"node": "(preview)", "eye": True},
                ]
            }
        )
        self.assertEqual(
            [(tab.node, tab.eye) for tab in self.top.tab_holder.tabs][:1],
            [("(workspace)", False)],
        )

    def test_open_one_quiet(self) -> None:
        """A click on the open sub-tab changes nothing (#w76); an
        unknown name is refused."""
        self.assertEqual(self.act("workspace_tab", name="Tree").lines(), [])
        self.assert_shown(AREA, open="Tree")
        self.assert_refused("Designs", "workspace_tab", name="Designs")

    def test_choose_and_move(self) -> None:
        """Its circle chooses it; a drag moves it, as every row's."""
        did: Acted = self.act("workspace_tab_choose", name="Views", on=True)
        self.assertEqual(did.lines(), [f"{AREA}: chosen: [] -> ['Views']"])
        did = self.act("workspace_tab_move", names=["Views"], to=0)
        self.assertEqual(did.result, "Views, Sources, Tree, Preferences")
        self.assert_shown(
            AREA,
            tabs=["Views", "Sources", "Tree", "Preferences"],
            chosen=["Views"],
            open="Tree",
        )

    def test_state_wanted(self) -> None:
        """A choice names which way it goes, and a move every tab it
        takes, whatever is chosen (`T.mi~2` #y07, #y08)."""
        on: bool
        for on in (True, True, False, False):
            self.act("workspace_tab_choose", name="Views", on=on)
            self.assert_shown(AREA, chosen=["Views"] if on else [])
        self.act("workspace_tab_choose", name="Tree", on=True)
        self.act("workspace_tab_move", names=["Views", "Sources"], to=4)
        self.assert_shown(
            AREA,
            tabs=["Tree", "Preferences", "Sources", "Views"],
            chosen=["Tree"],
        )
        self.assert_refused(
            "no tab is named", "workspace_tab_move", names=[], to=0
        )


if __name__ == "__main__":
    unittest.main()
