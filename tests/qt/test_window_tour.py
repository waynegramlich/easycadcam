"""A tour of the window on the example tree, over MCP (`T.t~5` #S7):
search and its hits, the tree's icons, a node's page, choosing
several and dragging them, What's New, a page to edit.  Before, only
`easycadcam`'s shop tests reached these."""

import contextlib
import time
import unittest
from collections.abc import Callable
from pathlib import Path
from unittest import mock

from PySide6.QtWidgets import QPushButton

from layeredtree import application, doc_contents
from layeredtree.doc_editor import BUILT_IN
from layeredtree.docs_html import TOPS
from layeredtree.example import TREE
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import app as gui_app
from layeredtree.gui import prompt, views, window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import FIRST_SHOP, Message, copy_problem
from layeredtree.gui.note_bar import ELSEWHERE
from layeredtree.gui.tree import Node
from layeredtree.gui.views import TreeWatcher
from layeredtree.history import Focus, History
from layeredtree.notes import notes_file
from layeredtree.overrides import override
from layeredtree.seen import Fresh
from layeredtree.workspace import copies_home
from tests import qt_app


def read(path: Path) -> str:
    """Return a file's text.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its text.
    """
    return path.read_text(encoding="utf-8")


class ExampleWindow(ActingTest):
    """A window on a scratch copy of the example tree."""

    @override
    def setUp(self) -> None:
        """The copy, in a wide window."""
        self.place: Path
        self.top: window.Window
        self.place, self.top = qt_app.example_window(self)
        self.act("window_resize", width=1200, height=800)
        qt_app.process_events()
        self.apple: Path = self.place / "fruit" / "apple.md"
        self.carrot: Path = self.place / "vegetables" / "carrot.md"


class WindowTourTest(ExampleWindow):
    """A tour of the window: search, icons, pages, drags."""

    def test_search_and_hits(self) -> None:
        """A word in two pages, twice in one: both counted, stepped to
        in turn, back again within a page; a glob matching nothing
        finds nothing."""
        (self.place / "fruit" / "pear.md").write_text(
            "# Pear\n\nA crisp zebra of a fruit.\n", encoding="utf-8"
        )
        self.apple.write_text(
            "# Apple\n\nZebra stripes, zebra spots.\n", encoding="utf-8"
        )
        self.top.model.reload_tree()
        self.top.redraw()
        found: dict[str, object] = window_exposed.search("zebra")
        counts: object = found["counts"]
        assert isinstance(counts, dict)
        self.assertEqual(len(counts), 2)
        window_exposed.top_button("Next Hit")
        first: dict[str, object] = window_exposed.search_hit()
        self.assertIn(str(first["node"]), counts)
        window_exposed.top_button("Next Hit")
        second: dict[str, object] = window_exposed.search_hit()
        self.assertNotEqual(
            (first["node"], first["start"]), (second["node"], second["start"])
        )
        window_exposed.top_button("Prev Hit")
        back: dict[str, object] = window_exposed.search_hit()
        self.assertEqual(
            (back["node"], back["start"]), (first["node"], first["start"])
        )
        nothing: dict[str, object] = window_exposed.search("quokka")
        self.assertEqual(nothing["counts"], {})

    def test_icons(self) -> None:
        """The tree's rows with their icons, as many as without."""
        plain: list[object] = window_exposed.tree()
        with_icons: list[object] = window_exposed.tree(icons=True)
        self.assertEqual(len(with_icons), len(plain))
        self.assertNotEqual(with_icons, plain)

    def test_doc_page(self) -> None:
        """A group's page opened as its icon did: written, the user's."""
        shown: dict[str, object] = window_exposed.doc_page(
            str(self.place / "fruit")
        )
        self.assertTrue(shown["written"])
        self.assertEqual(
            Path(str(shown["page"])), self.place / "fruit" / "README.md"
        )

    def test_choose_and_drag(self) -> None:
        """Two foods chosen together, dragged onto the other group:
        the drop says what it did, and [Undo] puts back what it
        changed."""
        said: str = window_exposed.select_many(
            [str(self.apple), str(self.carrot)]
        )
        self.assertEqual(said, "selected 2")
        before: set[Path] = set(self.place.rglob("*.md"))
        dropped: str = window_exposed.tree_drag(str(self.place / "fruit"))
        self.assertTrue(dropped.startswith(("dropped", "refused")), dropped)
        if dropped.startswith("dropped"):
            self.act("history_button", label="Undo")
            self.assertEqual(set(self.place.rglob("*.md")), before)

    def test_whats_new(self) -> None:
        """Nothing New: [Prev New], [Next New] and [Clear New] greyed,
        each saying why."""
        self.top.show_new_buttons()
        label: str
        for label in ("Prev New", "Next New", "Clear New"):
            button: QPushButton = self.top.buttons[label]
            self.assertFalse(button.isEnabled(), label)
            self.assertIn("othing new", button.toolTip())

    def test_edit_page(self) -> None:
        """A page edited in the editor chosen: started on that page."""
        started: list[tuple[str, Path]] = []

        def edit(command: str, page: Path, said: Callable[[str], None]) -> str:
            """Note what the editor would be started on."""
            del said
            started.append((command, page))
            return f"Opened {page.name}."

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            self.top.edit_page(self.apple)
        self.assertEqual(started, [("ed {file}", self.apple)])

    def test_reveal(self) -> None:
        """A copy's landing place shown: the way to it opened and it
        highlighted; then put back as it was."""
        tree = self.top.tree
        group = tree.item_at_path(self.place / "vegetables")
        assert group is not None
        group.setExpanded(False)
        shown = tree.reveals.show(str(self.carrot))
        assert shown is not None
        self.assertTrue(group.isExpanded())
        self.assertEqual(tree.reveals.path, str(self.carrot))
        tree.reveals.done()
        self.assertEqual(tree.reveals.path, "")
        self.assertFalse(group.isExpanded())

    def test_watched(self) -> None:
        """A file added to the tree is read again, once the burst of
        changes is over."""
        watcher: TreeWatcher = TreeWatcher(self.top.model)
        self.addCleanup(watcher.deleteLater)
        self.assertIn(str(self.place / "fruit"), watcher.directories())
        before: int = self.top.model.tree_version
        (self.place / "fruit" / "pear.md").write_text(
            "# Pear\n", encoding="utf-8"
        )
        watcher.changed(str(self.place / "fruit"))
        self.assertTrue(watcher.timer.isActive())
        watcher.reload()
        self.assertGreater(self.top.model.tree_version, before)

    def test_guide_saved(self) -> None:
        """A page of an editable guide saved as Emacs saves (a new file
        renamed over it): the guide is watched, and its contents take
        the page's new title once the burst is over (`T.ge~4` #s30)."""
        guide: Path = self.place.parent / "guide"
        (guide / "using").mkdir(parents=True)
        (guide / "README.md").write_text(
            f"# Guide\n\n{doc_contents.START}\n{doc_contents.END}\n",
            encoding="utf-8",
        )
        (guide / "README.html").write_text("", encoding="utf-8")
        using: Path = guide / "using" / "README.md"
        using.write_text(
            f"# Using\n\n{doc_contents.START}\n{doc_contents.END}\n",
            encoding="utf-8",
        )
        page: Path = guide / "using" / "trees.md"
        page.write_text("# Trees\n", encoding="utf-8")
        self.enterContext(mock.patch.object(views, "TOPS", (guide,)))
        watcher: TreeWatcher = TreeWatcher(self.top.model)
        self.addCleanup(watcher.deleteLater)
        self.assertIn(str(guide / "using"), watcher.directories())
        self.assertIn(str(page), watcher.files())
        watcher.reload()
        self.assertIn("[Using](using/README.md)", read(guide / "README.md"))
        self.assertIn("[Trees](trees.md)", read(using))

        # Saved as Emacs saves; Qt's signal starts the timer.
        saved: Path = guide / "using" / "trees.md.new"
        saved.write_text("# Trees: Hierarchical\n", encoding="utf-8")
        saved.replace(page)
        deadline: float = time.monotonic() + 5
        while not watcher.timer.isActive() and time.monotonic() < deadline:
            qt_app.process_events()
            time.sleep(0.01)
        self.assertTrue(watcher.timer.isActive())
        watcher.timer.stop()
        watcher.reload()
        self.assertIn("[Trees: Hierarchical](trees.md)", read(using))

        # Read only (an installed package): not watched.
        with mock.patch.object(
            application.current(), "read_only", return_value="Read only"
        ):
            watcher.watch()
        self.assertNotIn(str(guide / "using"), watcher.directories())

    def test_watched_pages_refreshed(self) -> None:
        """After a save, the editable pages are made again; a problem
        is said, in red (`T.ge~4` #s30)."""
        watcher: TreeWatcher = TreeWatcher(self.top.model)
        self.addCleanup(watcher.deleteLater)
        with mock.patch(
            "layeredtree.gui.views.refresh_pages", return_value=([], [])
        ) as refresh:
            watcher.reload()
        refresh.assert_called_once_with(TOPS)
        said: list[Message] = self.top.model.messages
        self.assertNotIn(True, [message.problem for message in said])
        failure: list[str] | Exception
        for failure, words in (
            (["README.md: edited by hand"], "README.md: edited by hand"),
            (OSError("disk full"), "disk full"),
        ):
            # An exception is raised; a list, the problems returned.
            effect: object = (
                failure if isinstance(failure, Exception) else [([], failure)]
            )
            with mock.patch(
                "layeredtree.gui.views.refresh_pages", side_effect=effect
            ):
                watcher.reload()
            self.assertIn(
                Message(f"Contents not made again: {words}", True),
                self.top.model.messages,
            )

    def test_clear_new(self) -> None:
        """With a place for what was seen, the first sight is the
        baseline; a page changed after is Changed; [Clear New] on the
        tree marks it seen, kept in a file; [Undo] brings the mark
        back."""
        model = self.top.model
        model.seen_directory = self.place.parent / "seen"
        root: Node | None = model.shop_root
        assert root is not None
        model.flag_fresh(root)
        self.apple.write_text("# Apple\n\nRed.\n", encoding="utf-8")

        def state() -> Fresh:
            """Return the apple's mark, as the seen record says."""
            return model.seen_of(self.place).fresh(self.apple)

        self.assertEqual(state(), Fresh.CHANGED)
        root = model.shop_root
        assert root is not None
        model.flag_fresh(root)
        model.clear_new(root)
        self.assertEqual(state(), Fresh.SEEN)
        self.assertTrue(any(model.seen_directory.rglob("*")))
        self.act("history_button", label="Undo")
        self.assertEqual(state(), Fresh.CHANGED)

    def test_hide_library_item(self) -> None:
        """An item of the library (the shipped example) hidden, kept
        with what was seen; [Undo], which takes the seen file away
        again, shows it (#o106: the record cached before stayed)."""
        model = self.top.model
        model.seen_directory = self.place.parent / "seen"
        shipped: Path = TREE / "fruit" / "apple.md"
        self.assertTrue(model.can_hide(shipped))
        model.set_hidden(shipped, True)
        self.assertTrue(model.is_hidden(shipped))
        self.assertTrue(any(model.seen_directory.rglob("*")))
        self.act("history_button", label="Undo")
        self.assertFalse(model.is_hidden(shipped))

    def branches(self) -> list[str]:
        """Return the tree's open branches, the lines between its
        sections left out (they are no branches)."""
        return sorted(
            path
            for path in self.top.tree.opened()
            if not path.startswith("/(rule)")
        )

    def test_undo_redraws(self) -> None:
        """A library item hidden, then [Undo] on the top line: the tree
        read again, the item shown, the tree's open branches kept."""
        model = self.top.model
        model.seen_directory = self.place.parent / "seen"
        shipped: Path = TREE / "fruit" / "apple.md"
        window_exposed.select(str(self.carrot))
        opened: list[str] = self.branches()
        model.set_hidden(shipped, True)
        self.top.redraw()
        said: str = window_exposed.history_button("Undo")
        self.assertTrue(said.startswith("pressed Undo"), said)
        self.assertFalse(model.is_hidden(shipped))
        self.assertEqual(self.branches(), opened)

    def test_add_source_form(self) -> None:
        """[Add Source]: its form floats, [Follow] refuses a place that
        is not there, saying so in the form; [Cancel] puts it away."""
        model = self.top.model
        model.workspace = (
            self.place.parent / ".tree_example" / "workspaces" / "default.toml"
        )
        model.sources_directory = self.place.parent / "sources"
        window_exposed.source_add()
        shown: dict[str, object] = window_exposed.form()
        self.assertTrue(shown["title"])
        with self.assertRaises(ExposedError):
            window_exposed.form_press("Follow")  # Greyed with no URL.
        window_exposed.form_fill("URL", "/no/such/place")
        window_exposed.form_press("Follow")
        after: dict[str, object] = window_exposed.form()
        lines: object = after["lines"]
        assert isinstance(lines, list)
        self.assertTrue(any("/no/such/place" in str(line) for line in lines))
        window_exposed.form_press("Cancel")

    def test_panel_calls_refused(self) -> None:
        """A panel's button or menu that is not there is refused,
        naming what is."""
        window_exposed.select(str(self.apple))
        with self.assertRaisesRegex(ExposedError, "no button `Nope`"):
            window_exposed.panel_button("Nope")
        with self.assertRaisesRegex(ExposedError, "no menu button `Nope`"):
            window_exposed.panel_menu("Nope", "anything")
        buttons: list[str] = [
            button.text()
            for button in self.top.panels[self.top.current].findChildren(
                QPushButton
            )
            if button.menu() is not None
        ]
        label: str
        for label in buttons:
            with self.assertRaisesRegex(ExposedError, "no `nothing here`"):
                window_exposed.panel_menu(label, "nothing here")

    def test_path_line(self) -> None:
        """A panel says where its item is on disk, under its title, as
        [Copy Path] copies it; the base panel never showed it (only
        `easycadcam`'s shop panel did)."""
        window_exposed.select(str(self.apple))
        panel = self.top.panels[self.top.current]
        self.assertTrue(panel.path_line.isVisibleTo(panel))
        self.assertEqual(panel.path_line.copied, str(self.apple.resolve()))


class WindowActionsTest(ExampleWindow):
    """The window's actions, each a step of `T.t~5` #S4-#S6."""

    def test_next_new(self) -> None:
        """The library seen but for two pages: from its root, [Next
        New] shows each in turn, each then seen, so that nothing new is
        left either way (`T.t~5` #S4)."""
        model = self.top.model
        model.seen_directory = self.place.parent / "seen"
        fresh: list[Path] = [
            TREE / "fruit" / "apple.md",
            TREE / "vegetables" / "carrot.md",
        ]
        model.seen_of(TREE).look(
            [
                path
                for path in TREE.rglob("*")
                if path.is_file() and path not in fresh
            ]
        )
        model.reload_tree()
        self.top.redraw()
        root: Node | None = model.library_root
        assert root is not None
        window_exposed.select(str(root.path))

        def shown() -> Path | None:
            """Return the node the current panel shows."""
            node: Node | None = self.top.panels[self.top.current].node
            return None if node is None else node.path

        window_exposed.top_button("Next New")
        first: Path | None = shown()
        self.assertIn(first, fresh)
        current = self.top.tree.currentItem()
        assert current is not None
        walked: Node | None = self.top.tree.node_of(current)
        assert walked is not None
        self.assertEqual(walked.path, first)
        window_exposed.top_button("Next New")
        second: Path | None = shown()
        self.assertEqual({first, second}, set(fresh))

        # Each shown is seen: nothing new left either way, said.
        label: str
        for label in ("Prev New", "Next New"):
            with self.assertRaisesRegex(ExposedError, "not showing"):
                window_exposed.top_button(label)
            self.assertEqual(
                self.top.buttons[label].toolTip(),
                "Nothing new that way under the item clicked",
            )

    def test_undone_focus(self) -> None:
        """After an undo, the focus put back (`T.t~5` #S4): an item
        gone, the nearest above it still there; no focus kept, what
        changed, a notes file passed over for the page."""

        def shown() -> str:
            """Return the path of the tree's current item."""
            item = self.top.tree.currentItem()
            node: Node | None = (
                None if item is None else self.top.tree.node_of(item)
            )
            return "" if node is None else str(node.path)

        fruit: Path = self.place / "fruit"
        self.top.show_undone([], Focus(str(fruit / "gone.md"), (str(fruit),)))
        self.assertEqual(shown(), str(fruit))
        branch = self.top.tree.item_at_path(fruit)
        assert branch is not None
        self.assertTrue(branch.isExpanded())
        self.top.show_undone([self.carrot], Focus())
        self.assertEqual(shown(), str(self.carrot))
        self.top.show_undone([fruit / "gone.md"], Focus())
        self.assertEqual(shown(), str(fruit))

        # A note's file changed: the page stays, not its notes file.
        settings: Path = (
            self.place.parent / ".tree_example" / "workspaces" / "default.toml"
        )
        self.top.model.workspace = settings
        notes: Path = notes_file(copies_home(settings))
        self.top.show_undone([notes, self.apple], Focus())
        self.assertEqual(shown(), str(self.apple))

    def test_edit_toml(self) -> None:
        """[Edit TOML File] on the root's `tree.toml` (`T.t~5` #S4):
        the editor chosen started on it; one that fails to start said;
        none chosen, the desktop's own, said."""
        root: Path = self.place / "tree.toml"
        window_exposed.select(str(root))
        started: list[tuple[str, Path]] = []

        def edit(command: str, page: Path, said: Callable[[str], None]) -> str:
            """Note what the editor would be started on."""
            del said
            started.append((command, page))
            return f"Opened {page.name}."

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            said: str = window_exposed.panel_button("Edit TOML File")
        self.assertEqual(started, [("ed {file}", root)])
        self.assertEqual(said, "pressed Edit TOML File; Opened tree.toml.")

        def broken(*_: object) -> str:
            """Fail as an editor that is not there."""
            raise OSError("no such program")

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", broken),
        ):
            said = window_exposed.panel_button("Edit TOML File")
        self.assertIn("The editor did not start: no such program", said)

        # None kept: asked for, the one chosen started.
        started.clear()
        with (
            mock.patch.object(self.top, "editor_command", return_value=""),
            mock.patch.object(
                self.top, "choose_editor", return_value="ed2 {file}"
            ),
            mock.patch.object(window, "edit", edit),
        ):
            window_exposed.panel_button("Edit TOML File")
        self.assertEqual(started, [("ed2 {file}", root)])

        # None chosen, or the built-in tab (pages only): the desktop's
        # own (blocked in the suites).
        chosen: str
        for chosen in ("", BUILT_IN):
            with (
                mock.patch.object(self.top, "editor_command", return_value=""),
                mock.patch.object(
                    self.top, "choose_editor", return_value=chosen
                ),
                mock.patch.object(window, "edit", edit),
            ):
                said = window_exposed.panel_button("Edit TOML File")
            self.assertIn("Opened tree.toml in the desktop's editor.", said)
        self.assertEqual(len(started), 1)

    def test_first_tree(self) -> None:
        """The first drop on the empty first tree (`T.t~5` #S4): asked
        where; the place offered, or one chosen; made there, under
        `git`, the drop landing in it; no answer, nothing made."""
        holder: Path = self.place.parent / "trees"
        holder.mkdir()
        offered: Path = holder / FIRST_SHOP
        drop: list[Path] = [TREE / "fruit" / "apple.md"]
        self.addCleanup(prompt.ANSWERS.clear)
        # Run from a scratch directory: nothing is made where it runs.
        here: Path = self.place.parent / "here"
        here.mkdir()
        self.enterContext(contextlib.chdir(here))

        # No answer, or another place not chosen: nothing made.
        prompt.ANSWERS.append("neither")
        self.top.copy_items(drop, offered)
        prompt.ANSWERS.extend([ELSEWHERE, ""])
        self.top.copy_items(drop, offered)
        self.assertEqual(list(holder.iterdir()), [])
        self.assertEqual(list(here.iterdir()), [])
        self.assertEqual(prompt.ANSWERS, [])

        # Another place chosen.
        other: Path = self.place.parent / "elsewhere"
        other.mkdir()
        prompt.ANSWERS.extend([ELSEWHERE, str(other)])
        self.top.copy_items(drop, offered)
        self.assertTrue((other / FIRST_SHOP / "fruit" / "apple.md").is_file())

        # The place offered.
        prompt.ANSWERS.append(str(offered))
        self.top.copy_items(drop, offered)
        self.assertTrue((offered / "fruit" / "apple.md").is_file())
        self.assertTrue((offered / ".git").is_dir())

    def test_edit_page_cases(self) -> None:
        """A page to edit (`T.t~5` #S4): no editor chosen, said; one
        that does not start, said; the built-in tab on a page other
        than the one shown, its node shown and that page in [Edit]
        (it showed the directory's `README.md`)."""
        said: list[str] = []

        def latest() -> str:
            """Return the top line's message."""
            return self.message_shown()

        with (
            mock.patch.object(self.top, "editor_command", return_value=""),
            mock.patch.object(self.top, "choose_editor", return_value=""),
        ):
            self.top.edit_page(self.apple)
        said.append(latest())

        def broken(*_: object) -> str:
            """Fail as an editor that is not there."""
            raise ValueError("bad command")

        with (
            mock.patch.object(
                self.top, "editor_command", return_value="ed {file}"
            ),
            mock.patch.object(window, "edit", broken),
        ):
            self.top.edit_page(self.apple)
        said.append(latest())
        self.assertEqual(
            said,
            [
                "Made apple.md; no editor is chosen yet.",
                "The editor did not start: bad command",
            ],
        )

        # The built-in tab: the carrot's page, the apple shown.
        window_exposed.select(str(self.apple))
        with mock.patch.object(
            self.top, "editor_command", return_value=BUILT_IN
        ):
            self.top.edit_page(self.carrot)
        panel = self.top.panels[self.top.current]
        assert panel.node is not None and panel.page_edit is not None
        self.assertEqual(panel.node.path, self.carrot)
        self.assertEqual(panel.page_edit.path, self.carrot)

    def test_unwritten_page(self) -> None:
        """A group's page not written (`T.t~5` #S4): its red "?" says
        so; a page that is no node shown, or shows no page, said."""
        group: Path = self.place / "vegetables"
        (group / "README.md").unlink()
        self.top.model.reload_tree()
        self.top.redraw()
        shown: dict[str, object] = window_exposed.doc_page(str(group))
        self.assertFalse(shown["written"])
        self.assertEqual(
            shown["message"],
            f"Its page is not written yet: {group / 'README.md'}.",
        )

        # Shown by its page: a node not in the tree, or with no page.
        self.top.show_page_of(self.place / "nowhere", editing=False)
        self.assertEqual(
            self.message_shown(),
            f"{self.place / 'nowhere'} is not shown in the tree.",
        )
        self.top.show_page_of(group, editing=False)
        self.assertEqual(
            self.message_shown(), "vegetables has no page to show."
        )

    def test_close_refused(self) -> None:
        """A window whose machine is busy is not closed, the refusal
        said (`T.t~5` #S4); once idle, it closes."""
        with mock.patch.object(
            self.top, "busy", return_value="Machine 1 is running"
        ):
            self.assertFalse(self.top.close())
        self.assertIn(self.top, window.WINDOWS)
        self.assertTrue(self.shown("gui")["problem"])
        self.assertTrue(self.message_shown().startswith("Stop first"))
        self.assertTrue(self.top.close())
        self.assertNotIn(self.top, window.WINDOWS)

    def test_new_diagram(self) -> None:
        """[New Diagram] on a group (`T.t~5` #S5): `diagram1` made in
        its `_diagrams/` and shown; a second press, `diagram2`; one that
        can not be written, said."""
        fruit: Path = self.place / "fruit"
        window_exposed.select(str(fruit))
        window_exposed.panel_button("New Diagram")
        made: Path = fruit / "_diagrams" / "diagram1.diagram.toml"
        self.assertTrue(made.is_file())
        self.assertTrue((fruit / "diagram1.svg").is_file())
        self.assertIn(str(made), str(window_exposed.tabs()))
        window_exposed.select(str(fruit))
        window_exposed.panel_button("New Diagram")
        self.assertTrue(
            (fruit / "_diagrams" / "diagram2.diagram.toml").is_file()
        )

        # Not written: said on the top line.
        window_exposed.select(str(fruit))
        with mock.patch.object(
            views, "new_diagram", side_effect=OSError("disk full")
        ):
            said: str = window_exposed.panel_button("New Diagram")
        self.assertTrue(said.endswith("disk full"), said)

    def test_copy_and_remove_tree(self) -> None:
        """[Copy Shop] over MCP on the example (`T.t~5` #S6): the tree
        copied into the user's trees, renamed, shown; the name again
        refused; with no settings, refused.  Removed from the tree:
        its files kept, the next one shown; [Undo] lists it again."""
        model = self.top.model
        with self.assertRaisesRegex(ExposedError, "no workspace file"):
            window_exposed.copy_shop("mine")
        model.workspace = (
            self.place.parent / ".tree_example" / "workspaces" / "default.toml"
        )
        file: Path = Path(window_exposed.copy_shop("mine"))
        self.assertEqual(file.parent.name, "mine")
        self.assertIn('name = "mine"', file.read_text(encoding="utf-8"))
        self.assertTrue((file.parent / "fruit" / "apple.md").is_file())
        assert model.shop is not None
        self.assertEqual(model.shop.resolve(), file.resolve())
        self.assertTrue(self.message_shown().startswith("Copied to "))
        why: str = copy_problem(str(file.parent.parent), "mine")
        self.assertTrue(why)
        with self.assertRaises(ExposedError) as refused:
            window_exposed.copy_shop("mine")
        self.assertEqual(str(refused.exception), why)

        # Removed from the tree: kept on disk, not listed.
        model.remove_shop(file.parent)
        self.assertEqual(
            self.message_shown(),
            "Removed mine from the tree; its files are kept.",
        )
        self.assertTrue(file.is_file())
        listed: list[Path] = [
            place.resolve() for place in model.listed_shops()
        ]
        self.assertNotIn(file.parent.resolve(), listed)
        assert model.shop is not None
        self.assertNotEqual(model.shop.resolve(), file.resolve())
        self.act("history_button", label="Undo")
        listed = [place.resolve() for place in model.listed_shops()]
        self.assertIn(file.parent.resolve(), listed)

    def test_history_kept(self) -> None:
        """The History kept (`T.t~5` #S6): written after a change, read
        back by the next run; one that can not be written, said."""
        model = self.top.model
        model.seen_directory = self.place.parent / "seen"
        kept: Path = self.place.parent / "history"
        model.keep_history(kept)
        shipped: Path = TREE / "fruit" / "apple.md"
        model.set_hidden(shipped, True)
        self.assertTrue(any(kept.rglob("*")))
        labels: list[str] = [entry.label() for entry in model.history.done]
        self.assertTrue(labels)

        # The next run: a new History, read back from what was kept.
        model.history = History()
        model.keep_history(kept)
        self.assertEqual(
            [entry.label() for entry in model.history.done], labels
        )
        with mock.patch.object(
            gui_app, "save_history", side_effect=OSError("disk full")
        ):
            model.set_hidden(shipped, False)
        self.assertEqual(self.message_shown(), "History not kept: disk full")


if __name__ == "__main__":
    unittest.main()
