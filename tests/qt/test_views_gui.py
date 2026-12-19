"""The Views section of the tree: the active view, its filters, the
marks and the Important switch (`T.g~6` #S5, #k51-#k64).

Run alone with `python3 -m unittest tests.qt.test_views_gui`.
"""

import os
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QScrollBar, QTreeWidgetItem

import layeredtree.application
import layeredtree.example
from layeredtree import GUIDE, identity, pictures, schema
from layeredtree.exposed import exposed, steps
from layeredtree.exposed.exposed import ExposedError
from layeredtree.exposed.steps import Recording, Step
from layeredtree.filters import (
    Catalog,
    Filter,
    Mark,
    Verb,
    View,
    read_catalog,
)
from layeredtree.gui import (
    editor_exposed,
    gui_recorder,
    tree_preview,
    views,
    window,
    window_exposed,
)
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.doc_viewer import DocBrowser, EditButton
from layeredtree.gui.geometry_editor import SHOW_WORD, GeometryEditor
from layeredtree.gui.page_find import descendants
from layeredtree.gui.tree import (
    ROOT_PATH,
    TREE_PATH,
    VIEWS_PATH,
    Box,
    Node,
)
from layeredtree.gui.tree_preview import PreviewPane
from layeredtree.gui.views import UNDERLINE_ROLE
from layeredtree.overlay.checks import Issue, Severity
from layeredtree.overrides import override
from layeredtree.seen import Fresh
from tests import qt_app

# Tidy's filters, in order (`layeredtree/shipped/views/tidy`).
TIDY: list[str] = [
    "Show all",
    "Hide Bookkeeping",
    "Hide Pages",
    "Hide Diagram Drawings",
]

# The GUI's guide (the tests' frozen copy, #s42) as a link from the
# example's front page, the Guide node's (its schema's `front`, the
# package's `README.md`, `T.d~3` #u84).
FRONT: Path | None = schema.front_page(layeredtree.example.GUIDE)
TO_GUIDE: str = Path(
    os.path.relpath(
        GUIDE, layeredtree.example.GUIDE if FRONT is None else FRONT.parent
    )
).as_posix()


def item(top: window.Window, path: Path) -> QTreeWidgetItem:
    """Return a path's item in a window's tree.

    Arguments:
    * `top` (`window.Window`): The window.
    * `path` (`Path`): The path.

    Returns:
    * (`QTreeWidgetItem`): Its item.
    """
    found: QTreeWidgetItem | None = top.tree.nodes_item(str(path))
    assert found is not None, path
    return found


class BackForwardTest(ActingTest):
    """◀ Back and Forward ▶ over what the Preview showed (`T.ge~4`
    #o29-#o38)."""

    def test_back_and_forward(self) -> None:
        """From the first start's front page, two pages followed; Back
        twice finds the front page at its scroll spot, Forward the
        page after; greyed at the ends, and while Preview is off."""
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            top: window.Window = qt_app.example_window(self)[1]
        qt_app.process_events()
        front: str = str(ROOT_PATH)
        self.assert_shown("window 0 > preview", node=front)
        self.assertFalse(top.preview_pane.back.isEnabled())
        self.assertEqual(
            top.preview_pane.back.toolTip(), "Nothing to go back to"
        )

        # The front page scrolled a little, then two pages followed.
        scroll: QScrollBar = top.preview.page.verticalScrollBar()
        spot: int = scroll.maximum() // 2
        scroll.setValue(spot)
        branches: list[str] = sorted(top.tree.opened())
        window_exposed.preview_link(f"{TO_GUIDE}/README.md")
        # A page that is no top section's.
        window_exposed.preview_link("using/views.md")
        views_page: str = str(GUIDE / "using" / "views.md")
        self.assert_shown("window 0 > preview", node=views_page)

        # Back, Back: the front page as it was, selected; Back greyed.
        # The guide's `README.md`, though the Tree section shows it
        # too, is its own node's (`T.ge~4` #s50b).
        self.assertEqual(window_exposed.preview_back()["node"], str(GUIDE))
        said: dict[str, object] = window_exposed.preview_back()
        self.assertEqual(said, {"node": front, "back": False, "forward": True})
        self.assertEqual(scroll.value(), spot)
        self.assertEqual(sorted(top.tree.opened()), branches)
        current: QTreeWidgetItem | None = top.tree.currentItem()
        assert current is not None
        self.assertEqual(current.data(0, views.PATH_ROLE), front)
        with self.assertRaises(exposed.ExposedError):
            window_exposed.preview_back()

        # Forward: the page after; a new page drops what was forward.
        self.assertEqual(window_exposed.preview_forward()["node"], str(GUIDE))
        window_exposed.preview_link("building/schemas.md")
        self.assertFalse(top.preview_pane.forward.isEnabled())

        # A page only a top section shows: that section (#s50b).
        readme: Path = (GUIDE / "README.md").resolve()
        alone: dict[str, object] = {
            path: node
            for path, node in top.tree.nodes.items()
            if path.startswith("/(")
        }
        with mock.patch.object(top.tree, "nodes", alone):
            self.assertEqual(top.page_node(readme), str(TREE_PATH))

        # Preview off: the buttons leave with its tab, Alt+← does
        # nothing; on again, the history as it was (#o37, #o40).
        self.act("preview_toggle", on=False)
        self.assertTrue(top.preview_pane.isHidden())
        place: int = top.view_history.place
        top.preview_back()  # Alt+←, as its shortcut would.
        self.assertEqual(top.view_history.place, place)
        with self.assertRaises(exposed.ExposedError):
            window_exposed.preview_back()
        self.act("preview_toggle", on=True)
        self.assertTrue(top.preview_pane.back.isEnabled())

    def test_no_stray_images(self) -> None:
        """Back from a page with a drawing asks for no image where
        there is none: the old page's drawings are not looked for at
        the new page's place (`T.ge~4` #u54)."""
        # Patched before the window is made: Qt finds the override then.
        missing: list[str] = []
        real = DocBrowser.loadResource

        def load(browser: DocBrowser, kind: int, name: QUrl | str) -> object:
            """Note an image asked for where there is none."""
            local: str = QUrl(name).toLocalFile()
            if local.endswith(".svg") and not Path(local).is_file():
                missing.append(local)
            return real(browser, kind, name)

        self.enterContext(mock.patch.object(DocBrowser, "loadResource", load))
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            qt_app.example_window(self)
        qt_app.process_events()
        window_exposed.preview_link(f"{TO_GUIDE}/README.md")
        window_exposed.preview_link("using/views.md")
        qt_app.process_events()
        window_exposed.preview_back()
        qt_app.process_events()
        self.assertEqual(missing, [])
        self.assert_shown("window 0 > preview", node=str(GUIDE))


class PreviewBarTest(ActingTest):
    """The Preview's page bar, as a page tab's (`T.ge~4` #o40-#o48)."""

    def test_bar(self) -> None:
        """[Next Page] and [Up] move as links do (the node selected,
        the step in the history); [Edit] edits the page shown, greyed
        on a page that is no file of a page; [Open in Browser] greyed
        off a page."""
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            top: window.Window = qt_app.example_window(self)[1]
        qt_app.process_events()
        pane: PreviewPane = top.preview_pane
        window_exposed.preview_link(f"{TO_GUIDE}/README.md")
        self.assertEqual(pane.where.copied, str(GUIDE / "README.md"))

        # [Next Page]: the book's next page, its node selected; each
        # button named for what it steps through (#o45).
        self.assertEqual(
            [pane.book.previous.text(), pane.book.following.text()],
            ["Prev Page", "Next Page"],
        )
        self.assertTrue(pane.book.following.isEnabled())
        self.act("preview_button", label="Next Page")
        shown: str = top.preview.node
        self.assertNotEqual(shown, str(GUIDE))
        current: QTreeWidgetItem | None = top.tree.currentItem()
        assert current is not None
        self.assertEqual(current.data(0, views.PATH_ROLE), shown)
        self.assertTrue(pane.back.isEnabled())

        # [Edit]: greyed on a shipped page, saying why; in its author's
        # checkout (`T.ge~4` #o66a), the page shown, in the editor
        # chosen.
        self.assertFalse(pane.edit_button.isEnabled())
        self.assertIn("Read only", pane.edit_button.toolTip())
        with mock.patch.object(
            layeredtree.application, "editable_in_checkout", return_value=True
        ):
            pane.show_state()
            self.assertTrue(pane.edit_button.isEnabled())
            with mock.patch.object(top, "edit_page") as edit:
                pane.edit_button.click()
        edit.assert_called_once_with(top.preview.shown_file())

        # A node with no page (a filter's file): [Edit] and [Open in
        # Browser] greyed, saying why (#o48).
        top.preview_click(str(GUIDE / "SCHEMA.toml"))
        self.assertFalse(pane.edit_button.isEnabled())
        self.assertEqual(
            pane.edit_button.toolTip(), tree_preview.NO_PAGE_TO_EDIT
        )
        self.assertFalse(pane.browse.isEnabled())

        # A file shown as text is no page either, though it is a file.
        top.preview.file = GUIDE / "SCHEMA.toml"
        pane.show_state()
        self.assertEqual(
            pane.edit_button.toolTip(), tree_preview.NO_PAGE_TO_EDIT
        )

        # A page no node shows (`SUMMARY.md`): the bar follows it.
        summary: Path = GUIDE / "SUMMARY.md"
        top.preview_link(QUrl.fromLocalFile(str(summary)).toString())
        self.assertEqual(pane.where.copied, str(summary))
        self.assertIn("Read only", pane.edit_button.toolTip())


class PreviewPlayTest(unittest.TestCase):
    """[▶ Play] on the Preview's bar, over MCP (`T.t~5` #S3): the base
    plays nothing, and says so, rather than nothing happening."""

    def test_play(self) -> None:
        """No tutorial: refused.  A tutorial: handed to the
        application, whose base player refuses, said on the top line;
        a broken one said before that."""
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            top: window.Window = qt_app.example_window(self)[1]
        qt_app.process_events()
        with self.assertRaisesRegex(ExposedError, "no tutorial"):
            window_exposed.preview_play()

        # A tutorial the base can not play.
        # pylint: disable-next=consider-using-with
        scratch: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        page: Path = scratch / "first.steps.md"
        recording: Recording = Recording(
            "First", "", "", (Step("", {}, narration="Look."),), "1.0", (1, 1)
        )
        page.write_text(steps.recording_markdown(recording), encoding="utf-8")
        window_exposed.preview_link(QUrl.fromLocalFile(str(page)).toString())
        qt_app.process_events()
        self.assertTrue(top.preview_pane.player.isVisibleTo(top.preview_pane))
        played: dict[str, object] = window_exposed.preview_play()
        self.assertEqual(played["page"], str(page))
        self.assertEqual(
            played["said"], "Not played: nothing here plays first.steps.md"
        )

        # An application that plays it: no problem said.
        with mock.patch.object(
            layeredtree.application.current(),
            "play_tutorial",
            return_value=True,
        ) as player:
            window_exposed.preview_play()
        player.assert_called_once_with(top, page)

        # A broken tutorial: said before any player is asked.
        page.write_text("* No trailer.\n", encoding="utf-8")
        with mock.patch.object(
            layeredtree.application.current(), "play_tutorial"
        ) as player:
            said: str = str(window_exposed.preview_play()["said"])
        player.assert_not_called()
        self.assertTrue(said.startswith("Not played: "), said)
        self.assertNotIn("nothing here plays", said)


class PreviewImagesTest(ActingTest):
    """The yellow circles of a page's images in the Preview (`T.ge~4`
    #o65a), over MCP."""

    def check_show_in_page(
        self, top: window.Window, editor: GeometryEditor, source: Path
    ) -> None:
        """[Show in Page] (`T.ge~4` #u16): with the Preview gone and
        another page chosen, the diagram's page is chosen again and
        "Preview" ticked.

        Arguments:
        * `top` (`window.Window`): The window.
        * `editor` (`GeometryEditor`): The diagram's editor.
        * `source` (`Path`): Its `.diagram.toml`.
        """
        self.act("select", path=str(GUIDE / "using" / "views.md"))
        self.assertNotEqual(
            top.preview.shown_file(), pictures.owning_page(source)
        )
        self.act("preview_toggle", on=False)
        editor.button_actions[SHOW_WORD].trigger()
        qt_app.process_events()
        self.assert_shown("window 0 > workspace", preview=True)
        self.assertEqual(
            top.preview.shown_file(), pictures.owning_page(source)
        )

    def test_circles(self) -> None:
        """The guide's `trees.md`: each drawing once (#o64), each with
        its circle; a click chooses one, another lets it go."""
        with mock.patch.object(window, "FIRST_VIEW", "Documentation"):
            top: window.Window = qt_app.example_window(self)[1]
        self.act("window_resize", width=1000, height=900)
        qt_app.process_events()
        window_exposed.preview_link(f"{TO_GUIDE}/using/trees.md")
        qt_app.process_events()
        images: list[dict[str, object]] = window_exposed.preview_images()
        self.assertEqual(
            [image["image"] for image in images],
            ["trees.svg", "layers.svg"],
        )
        self.assertFalse(any(image["chosen"] for image in images))
        chosen: list[dict[str, object]] = window_exposed.preview_image_click(1)
        self.assertEqual([image["chosen"] for image in chosen], [False, True])
        self.assertEqual(
            top.preview.page.chosen_image(),
            GUIDE / "using" / "layers.svg",
        )

        # [Edit]: Diagram: greyed on the shipped guide, saying why; in
        # its author's checkout, the diagram's editor in a tab beside
        # the Preview.
        button: EditButton = top.preview_pane.edit_button
        self.assertEqual(button.what.text(), ": Diagram")
        self.assertFalse(button.isEnabled())
        self.assertIn("Read only", button.toolTip())
        with self.assertRaisesRegex(ExposedError, "Read only"):
            window_exposed.preview_edit()
        source: Path = GUIDE / "using" / "_diagrams" / "layers.diagram.toml"
        with mock.patch.object(
            layeredtree.application, "editable_in_checkout", return_value=True
        ):
            button.show_state()
            self.assertTrue(button.isEnabled())
            self.assertEqual(
                window_exposed.preview_edit(),
                {"what": "Diagram", "opened": str(source)},
            )
            qt_app.process_events()
            self.assertIsNotNone(top.model.tabs.find(str(source)))
            panel: views.Panel = top.tab_panel(str(source))
            self.assertIsNotNone(panel.diagram)
            assert panel.diagram is not None
            self.assertFalse(panel.diagram.read_only)
            self.check_show_in_page(top, panel.diagram, source)

            # Named in calls and recordings by its tree path, the same
            # on every machine (`T.ge~4` #u38h).
            name: str = "/(gui_guide)/using/_diagrams/layers.diagram.toml"
            self.assertEqual(editor_exposed.editor_name(panel.diagram), name)
            self.assertIn(name, editor_exposed.editors())
            self.assertIs(editor_exposed.editor_of(name), panel.diagram)
            with self.assertRaisesRegex(ExposedError, "no drawing editor"):
                editor_exposed.editor_of("/(gui_guide)/none.diagram.toml")

        # A node of the whole tree is found as it is there; a file no
        # tree holds gets its own; nothing for no file.
        some: str = str(GUIDE / "using" / "trees.md")
        self.assertIs(top.model_node(some), top.tree.nodes[some])
        self.assertIsNone(top.model_node(str(source.with_name("none"))))

        # Clicked again, the circle keeps the image (#o80); a click
        # anywhere else on the page lets it go: [Edit]: Markdown.
        chosen = window_exposed.preview_image_click(1)
        self.assertEqual([image["chosen"] for image in chosen], [False, True])
        spot: object = chosen[1]["at"]
        assert isinstance(spot, list)
        QTest.mouseClick(
            top.preview.page.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            QPoint(spot[0] + 300, spot[1] + 40),
        )
        qt_app.process_events()
        self.assertFalse(
            any(image["chosen"] for image in window_exposed.preview_images())
        )
        self.assertEqual(button.what.text(), ": Markdown")
        with self.assertRaises(ExposedError):
            window_exposed.preview_image_click(2)


class ShippedViewsTest(ActingTest):
    """Garage in a window, with the shipped views."""

    @override
    def setUp(self) -> None:
        """Garage, a page and a `_` file in it."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.page: Path = self.place / "machines" / "README.md"
        self.page.parent.mkdir(exist_ok=True)
        self.page.write_text("# Machines\n", encoding="utf-8")
        # Something else in it, so that it is not emptied (#j06).
        (self.page.parent / "notes.txt").write_text("x\n", encoding="utf-8")
        self.order: Path = self.place / "_order.toml"
        self.order.write_text("first = []\n", encoding="utf-8")
        self.top.model.reload_tree()
        self.top.redraw()

    def in_tree(self, path: Path) -> bool:
        """Return whether the tree shows a path."""
        return str(path) in self.top.tree.nodes

    def test_diagram_drawings(self) -> None:
        """Tidy hides a diagram's drawing beside the pages, not its
        source in `_diagrams/`, nor an `.svg` with no diagram;
        Everything shows it (`T.ge~4` #m91, #u32)."""
        place: Path = self.place / "machines" / "_diagrams"
        place.mkdir()
        drawing: Path = place.parent / "overview.svg"
        drawing.write_text("<svg/>\n", encoding="utf-8")
        source: Path = place / "overview.diagram.toml"
        source.write_text('kind = "diagram"\nformat = "1.1"\n', "utf-8")
        logo: Path = self.page.parent / "logo.svg"
        logo.write_text("<svg/>\n", encoding="utf-8")
        self.top.model.reload_tree()
        self.act("view_choose", name="Tidy")
        self.assertFalse(self.in_tree(drawing))
        self.assertTrue(self.in_tree(source))
        self.assertTrue(self.in_tree(logo))
        self.act("view_choose", name="Everything")
        self.assertTrue(self.in_tree(drawing))

    def test_at_first(self) -> None:
        """Tidy active, its filters all running, the marks on at first
        on, the Important switch on; "WORKSPACE (Tidy)" on the tree tab;
        what Tidy hides not shown, each node saying why."""
        found: dict[str, object] = window_exposed.views()
        self.assertEqual(found["view"], "Tidy")
        self.assertEqual(
            [each["name"] for each in found["views"]],  # type: ignore[attr-defined]
            [each.name for each in read_catalog().views],
        )
        self.assertEqual(
            [
                (each["name"], each["on"])
                for each in found["filters"]  # type: ignore[attr-defined]
            ],
            [(name, True) for name in TIDY],
        )
        self.assertEqual(
            [
                each["name"]
                for each in found["marks"]  # type: ignore[attr-defined]
                if each["on"]
            ],
            ["New and Changed"],
        )
        self.assertTrue(found["important"])
        self.assertEqual(self.top.tab_bar.names[0].text(), "WORKSPACE (Tidy)")
        self.assertEqual(
            self.top.tree.nodes[str(VIEWS_PATH)].label(), "Views (Tidy)"
        )
        self.assertFalse(self.in_tree(self.page))
        self.assertFalse(self.in_tree(self.order))
        notes: QTreeWidgetItem = item(self.top, self.page.parent / "notes.txt")
        self.assertIn("shown by Show all", notes.toolTip(0))

    def test_views_are_radio(self) -> None:
        """Every view's box is a radio button, drawn as one, the active
        one taking no click; the filters' and marks' stay check boxes
        (#k77)."""
        # The views are on [Views] (`T.was~7` #w75).
        window_exposed.workspace_tab("Views")
        self.top.tree.expandAll()
        radios: dict[str, QTreeWidgetItem] = {}
        key: str
        node: Node
        for key, node in self.top.tree.nodes.items():
            found: QTreeWidgetItem = item(self.top, Path(key))
            if node.box == Box.VIEW:
                radios[node.name] = found
            elif node.box:
                self.assertFalse(found.data(0, views.RADIO_ROLE), key)
        self.assertIn("Tidy", radios)
        self.assertIn("Everything", radios)
        name: str
        each: QTreeWidgetItem
        for name, each in radios.items():
            self.assertTrue(each.data(0, views.RADIO_ROLE), name)
            checkable: bool = bool(
                each.flags() & Qt.ItemFlag.ItemIsUserCheckable
            )
            self.assertEqual(checkable, name != "Tidy", name)
        self.assertIn(views.ACTIVE_VIEW_TIP, radios["Tidy"].toolTip(0))

        # Drawn as radio buttons, and only the views.
        with mock.patch.object(
            views, "draw_radio", wraps=views.draw_radio
        ) as drawn:
            self.top.tree.viewport().grab()
        rows: set[str] = {
            str(call.args[2].data(views.PATH_ROLE))
            for call in drawn.call_args_list
        }
        self.assertTrue(rows)
        self.assertLessEqual(
            rows,
            {str(each.data(0, views.PATH_ROLE)) for each in radios.values()},
        )

    def test_choose_and_switch(self) -> None:
        """Everything shows the page; in Tidy, Hide Pages left out
        shows it, put back hides it; an unknown name is refused."""
        window_exposed.view_choose("Everything")
        self.assertTrue(self.in_tree(self.page))
        self.assertTrue(self.in_tree(self.order))
        self.assertEqual(
            self.top.tab_bar.names[0].text(), "WORKSPACE (Everything)"
        )
        window_exposed.view_choose("Tidy")
        self.assertFalse(self.in_tree(self.page))
        after: dict[str, object] = window_exposed.filter_switch(
            "Hide Pages", False
        )
        self.assertTrue(self.in_tree(self.page))
        self.assertFalse(self.in_tree(self.order))
        self.assertIn(
            {"name": "Hide Pages", "verb": "hide", "on": False},
            [
                {key: each[key] for key in ("name", "verb", "on")}
                for each in after["filters"]  # type: ignore[attr-defined]
            ],
        )
        window_exposed.filter_switch("Hide Pages", True)
        self.assertFalse(self.in_tree(self.page))
        with self.assertRaisesRegex(exposed.ExposedError, "no view"):
            window_exposed.view_choose("Nothing")
        with self.assertRaisesRegex(exposed.ExposedError, "no filter"):
            window_exposed.filter_switch("Show tools", False)

    def test_kept_with_the_layout(self) -> None:
        """A window's view, filter order, filters left out, marks and
        Important switch are kept with its layout, and restored; a
        layout of the old views gets Tidy (`T.g~6` #S5)."""
        window_exposed.filter_switch("Hide Pages", False)
        window_exposed.filter_rank("Hide Pages", "Hide Bookkeeping")
        window_exposed.mark_switch("New and Changed", False)
        window_exposed.important_switch(False)
        window_exposed.view_choose("Everything")
        kept: dict[str, object] = self.top.snapshot()
        self.assertEqual(kept["view"], "Everything")
        self.assertEqual(
            kept["view_filters"],
            {
                "Tidy": [
                    "Show all",
                    "Hide Pages",
                    "Hide Bookkeeping",
                    "Hide Diagram Drawings",
                ]
            },
        )
        self.assertEqual(kept["filters_off"], {"Tidy": ["Hide Pages"]})
        self.assertEqual(kept["marks"], [])
        self.assertIs(kept["important"], False)
        other: window.Window = window.Window(self.top.model)
        self.addCleanup(other.close)
        self.assertEqual(other.view, "Tidy")
        other.restore(kept)
        self.assertEqual(other.snapshot()["view"], "Everything")
        other.choose_view("Tidy")
        self.assertEqual(
            [(each.name, on) for each, on in other.active_filters()],
            [
                ("Show all", True),
                ("Hide Pages", False),
                ("Hide Bookkeeping", True),
                ("Hide Diagram Drawings", True),
            ],
        )
        self.assertFalse(other.show_important)

        # A layout of the old views: Tidy, the marks it ticked.
        old: dict[str, object] = {
            key: value
            for key, value in kept.items()
            if key
            not in (
                "view",
                "view_filters",
                "filters_off",
                "marks",
                "important",
            )
        }
        old["views"] = ["Hide Pages", "Small End Mills"]
        fresh: window.Window = window.Window(self.top.model)
        self.addCleanup(fresh.close)
        fresh.restore(old)
        self.assertEqual(
            (fresh.view, fresh.marks_on, fresh.show_important),
            ("Tidy", set(), False),
        )

    def test_search_hidden(self) -> None:
        """A hit in a hidden node is not stepped to; the search says
        which filter hides it, a link leaving it out (#j13, #k49); a
        node no filter shows says so, with no link."""
        tool: Path = self.place / "fruit" / "t"
        tool.mkdir(parents=True)
        (tool / "README.md").write_text("# T\n\nZebra.\n", encoding="utf-8")
        hide: Filter = Filter(
            "Hide t",
            "",
            Verb.HIDE,
            glob=("t",),
            path=self.place.parent / "hide_t.filter.toml",
        )
        shipped: Catalog = read_catalog()
        self.top.model.reload_tree()
        self.top.use_catalog(
            Catalog(
                (
                    *shipped.views,
                    View(
                        "No t",
                        "",
                        ("Show all", "Hide t"),
                        self.place.parent / "no_t.view.toml",
                    ),
                    View("Only toml", "", ("Show toml",)),
                ),
                (
                    *shipped.filters,
                    hide,
                    Filter("Show toml", "", Verb.SHOW, glob=("*.toml",)),
                ),
                shipped.marks,
            )
        )
        window_exposed.view_choose("No t")
        self.act("search", text="zebra")
        found = self.top.search.found
        assert found is not None
        self.assertEqual(found.order, [])
        label: str = self.top.search.hidden.text()
        self.assertIn('1 hidden by <a href="Hide t">', label)
        with self.assertRaisesRegex(exposed.ExposedError, "no link"):
            exposed.call("search_untick", {"name": "Show all"})
        after: object = exposed.call("search_untick", {"name": "Hide t"})
        assert isinstance(after, dict)
        self.assertEqual(after["hidden"], "")
        self.assertEqual(after["on"], ["Show all"])
        found = self.top.search.found
        assert found is not None
        self.assertEqual(found.order, [str(tool)])

        # A view showing none of it: no filter to leave out.
        window_exposed.view_choose("Only toml")
        self.assertIn(
            "1 hidden: no filter of Only toml shows them",
            self.top.search.hidden.text(),
        )

    def test_fresh_moves_up(self) -> None:
        """A hidden page that is New is counted on its directory
        (#j18)."""
        root = self.top.model.root
        assert root is not None
        node = next(
            each for each in descendants(root) if each.path == self.page
        )
        node.fresh = Fresh.NEW
        self.top.tree_views = None  # Filled again.
        self.top.redraw()
        self.assertIn(
            "(1 new)", self.top.tree.nodes[str(self.page.parent)].label()
        )

    def test_recorded(self) -> None:
        """Each switch is recorded as its call, with its arguments."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        window_exposed.filter_switch("Hide Pages", False)
        window_exposed.view_choose("Everything")
        window_exposed.mark_switch("New and Changed", False)
        window_exposed.important_switch(False)
        gui_recorder.end()
        recorded: list[dict[str, object]] = gui_recorder.steps(path)
        self.assertEqual(
            [(step["call"], step["arguments"]) for step in recorded],
            [
                (
                    "filter_switch",
                    {"name": "Hide Pages", "on": False, "window_number": 0},
                ),
                ("view_choose", {"name": "Everything", "window_number": 0}),
                (
                    "mark_switch",
                    {
                        "name": "New and Changed",
                        "on": False,
                        "window_number": 0,
                    },
                ),
                ("important_switch", {"on": False, "window_number": 0}),
            ],
        )

    def test_old_recording_refused(self) -> None:
        """A recording of the old format is refused, saying so
        (#k65)."""
        old: Path = self.place.parent / "old.rec"
        old.write_text("format = 1\nsteps = []\n", encoding="utf-8")
        with self.assertRaisesRegex(exposed.ExposedError, "format 1"):
            window_exposed.replay(str(old))

    def test_issue_marks_move_up(self) -> None:
        """A hidden node's issues are counted on its nearest shown
        ancestor (#j14); an Important one is shown whatever the view
        hides while the switch is on (#k35)."""
        relative: PurePosixPath = PurePosixPath("machines/README.md")
        found: dict[str, list[Issue]] = {
            str(self.page): [
                Issue("mine", relative, Severity.OTHER, "b"),
            ],
        }
        with mock.patch.object(App, "node_issues", return_value=found):
            self.top.tree_views = None
            self.top.redraw()
            self.assertEqual(
                self.top.issue_counts(),
                {str(self.page.parent): {"Other": 1}},
            )
            found[str(self.page)].append(
                Issue("mine", relative, Severity.IMPORTANT, "a")
            )
            self.top.tree_views = None
            self.top.redraw()
            self.assertTrue(self.in_tree(self.page))
            self.assertIn(
                "shown: it has an Important issue",
                item(self.top, self.page).toolTip(0),
            )
            window_exposed.important_switch(False)
            self.assertFalse(self.in_tree(self.page))
            self.assertEqual(
                self.top.issue_counts(),
                {str(self.page.parent): {"Important": 1, "Other": 1}},
            )


class CopyToMineTest(ActingTest):
    """[Copy to Mine] on a shipped view's panel (`T.g~6` #S6, #k58)."""

    @override
    def setUp(self) -> None:
        """Garage in a window; the user's home a scratch directory."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.home: Path = self.place.parent / "home"
        self.home.mkdir()
        patch = mock.patch.object(Path, "home", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)
        self.tidy: Path = next(
            each.path for each in self.top.catalog.views if each.name == "Tidy"
        )

    def test_copy(self) -> None:
        """The shipped view's panel offers [Copy to Mine] under "My
        Tidy"; a name taken greys it, saying why; pressed, the copy is
        the user's own view, chosen like any; [Undo] takes it away."""
        window_exposed.view_choose("Tidy")
        self.act("select", path=str(self.tidy))
        qt_app.process_events()
        panel = self.top.tab_panels[str(self.tidy)]
        self.assertFalse(panel.mine_button.isHidden())
        self.assertEqual(panel.mine_name.text(), "My Tidy")
        self.assertTrue(panel.mine_button.isEnabled())
        panel.mine_name.setText("Everything")
        self.assertFalse(panel.mine_button.isEnabled())
        self.assertIn("already one named", panel.mine_button.toolTip())
        panel.mine_name.setText("My Tidy")
        panel.mine_button.click()
        qt_app.process_events()
        copied: Path = (
            self.home
            / identity.current().name
            / "views"
            / "my_tidy"
            / "my_tidy.view.toml"
        )
        self.assertTrue(copied.is_file())
        self.assertIn("yours to change", self.message_shown())
        self.assertIsNotNone(self.top.catalog.view("My Tidy"))
        window_exposed.view_choose("My Tidy")
        self.assertEqual(
            self.top.tab_bar.names[0].text(), "WORKSPACE (My Tidy)"
        )

        # The copy's own panel offers no copy: it is the user's.
        self.act("select", path=str(copied))
        qt_app.process_events()
        self.assertTrue(
            self.top.tab_panels[str(copied)].mine_button.isHidden()
        )

        # [Undo] takes it away.
        window_exposed.history_button("Undo")
        self.assertFalse(copied.exists())

    def test_over_mcp(self) -> None:
        """`copy_to_mine` copies, or refuses saying why."""
        with self.assertRaisesRegex(exposed.ExposedError, "already one"):
            window_exposed.copy_to_mine(str(self.tidy), "Everything")
        found: dict[str, object] = window_exposed.copy_to_mine(
            str(self.tidy), "Mine"
        )
        self.assertIn(
            "Mine",
            [each["name"] for each in found["views"]["views"]],  # type: ignore[index]
        )


class MadeUpViewsTest(ActingTest):
    """Garage in a window with made-up views and marks."""

    @override
    def setUp(self) -> None:
        """Garage with `machines/notes.txt` and `more.txt`; the view
        "Order" (Hide notes, then Show all), "Hiding" (Show all, Hide
        notes); marks "Red" (`*.txt`, "!") and "Blue" (`notes.txt`)."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.notes: Path = self.place / "machines" / "notes.txt"
        self.notes.parent.mkdir()
        self.notes.write_text("x\n", encoding="utf-8")
        self.more: Path = self.place / "machines" / "more.txt"
        self.more.write_text("y\n", encoding="utf-8")
        made: Path = self.place.parent / "made"
        hide: Filter = Filter(
            "Hide notes",
            "",
            Verb.HIDE,
            glob=("notes.txt",),
            path=made / "hide.filter.toml",
        )
        show: Filter = Filter(
            "Show all", "", Verb.SHOW, path=made / "show.filter.toml"
        )
        red: Mark = Mark(
            Filter(
                "Red", "", Verb.SHOW, glob=("*.txt",), path=made / "r.mark"
            ),
            "!",
            "red",
            True,
        )
        blue: Mark = Mark(
            Filter(
                "Blue",
                "",
                Verb.SHOW,
                glob=("notes.txt",),
                path=made / "b.mark",
            ),
            "",
            "blue",
            True,
        )
        new: Mark = next(
            each
            for each in read_catalog().marks
            if each.name == "New and Changed"
        )
        self.top.marks_on = {"Red", "Blue"}
        self.top.model.reload_tree()
        self.top.use_catalog(
            Catalog(
                (
                    View(
                        "Order",
                        "",
                        ("Hide notes", "Show all"),
                        made / "order.view.toml",
                    ),
                    View(
                        "Hiding",
                        "",
                        ("Show all", "Hide notes"),
                        made / "hiding.view.toml",
                    ),
                    View(
                        "Idle",
                        "",
                        ("Show all", "Hide xyz"),
                        made / "idle.view.toml",
                    ),
                ),
                (
                    hide,
                    show,
                    Filter(
                        "Hide xyz",
                        "",
                        Verb.HIDE,
                        glob=("*.xyz",),
                        path=made / "xyz.filter.toml",
                    ),
                ),
                (red, blue, new),
            )
        )
        self.act("view_choose", name="Hiding")

    def test_look(self) -> None:
        """A mark's sign before the label, its colour behind it, the
        next colour as the underline, the reasons in its tooltip; a
        hidden node's marks on its directory."""
        more: QTreeWidgetItem = item(self.top, self.more)
        self.assertEqual(more.text(0), "! more.txt (other)")
        self.assertEqual(more.background(0).color(), QColor("red"))
        self.assertIn("!: Red picks it", more.toolTip(0))
        self.assertNotIn(str(self.notes), self.top.tree.nodes)
        machines: QTreeWidgetItem = item(self.top, self.notes.parent)
        self.assertEqual(machines.data(0, UNDERLINE_ROLE), "blue")
        self.assertIn("Blue picks under it, hidden", machines.toolTip(0))

    def test_focused_tab_revealed(self) -> None:
        """A hidden node whose tab is focused is shown, saying why;
        focus another tab and it is hidden again (#k35)."""
        window_exposed.filter_switch("Hide notes", False)
        self.act("select", path=str(self.notes))
        qt_app.process_events()
        window_exposed.filter_switch("Hide notes", True)
        self.assertIn(
            "shown: its tab is focused", item(self.top, self.notes).toolTip(0)
        )
        self.act("select", path=str(self.more))
        qt_app.process_events()
        self.assertNotIn(str(self.notes), self.top.tree.nodes)

    def test_new_marked(self) -> None:
        """A New node gets its ● from the "New and Changed" mark, and
        none with the mark off (#k59)."""
        root: Node | None = self.top.model.root
        assert root is not None
        node: Node = next(
            each for each in descendants(root) if each.path == self.more
        )
        node.fresh = Fresh.NEW
        window_exposed.mark_switch("New and Changed", True)
        self.assertEqual(
            item(self.top, self.more).text(0), "! ● more.txt (other)"
        )
        window_exposed.mark_switch("New and Changed", False)
        self.assertEqual(
            item(self.top, self.more).text(0), "! more.txt (other)"
        )

    def test_picks_nothing(self) -> None:
        """A running filter picking no node in the shops shown says so
        in its label (#k50); one picking something does not; one left
        out says nothing."""
        window_exposed.view_choose("Idle")
        self.assertEqual(
            self.filter_labels(), ["Show all", "Hide xyz (picks nothing here)"]
        )
        window_exposed.filter_switch("Hide xyz", False)
        self.assertEqual(self.filter_labels(), ["Show all", "Hide xyz"])

    def filter_labels(self) -> list[str]:
        """Return the active view's filters' labels in the tree."""
        return [
            child.label()
            for each in self.top.tree.nodes[str(VIEWS_PATH)].children
            if each.view_on
            for child in each.children
        ]

    def test_rank(self) -> None:
        """The last filter to speak decides: in Order, Show all after
        Hide notes shows it; run Show all first and it is hidden; the
        order is recorded and kept with the layout."""
        window_exposed.view_choose("Order")
        self.assertIn(str(self.notes), self.top.tree.nodes)
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.place.parent
        )
        window_exposed.filter_rank("Show all", "Hide notes")
        gui_recorder.end()
        self.assertEqual(
            [step["arguments"] for step in gui_recorder.steps(path)],
            [{"name": "Show all", "before": "Hide notes", "window_number": 0}],
        )
        self.assertNotIn(str(self.notes), self.top.tree.nodes)
        self.assertEqual(
            self.top.snapshot()["view_filters"],
            {"Order": ["Show all", "Hide notes"]},
        )
        window_exposed.filter_rank("Show all", "")
        self.assertIn(str(self.notes), self.top.tree.nodes)
        with self.assertRaises(exposed.ExposedError):
            window_exposed.filter_rank("Nothing", "Show all")


if __name__ == "__main__":
    unittest.main()
