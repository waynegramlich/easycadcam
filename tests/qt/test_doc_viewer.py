"""Tests of `layeredtree.gui.doc_viewer`: documents (`T.d~8`)."""

import os
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QUrl
from PySide6.QtGui import QImage, QTextBlock, QTextCursor, QTextDocument

from layeredtree import (
    application,
    books,
    doc_check,
    doc_server,
    launches,
    notes,
    page_locks,
)
from layeredtree.gui import doc_viewer, tree
from layeredtree.layers import Layer, Mode, package_layers
from layeredtree.overrides import override
from tests import qt_app

# A drawing 1000 by 200 points: shrunk to fit any panel.
WIDE_SVG: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="200">'
    '<rect width="1000" height="200" fill="white"/></svg>'
)

# A drawing 100 by 50 points: never enlarged.
SMALL_SVG: str = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">'
    '<rect width="100" height="50" fill="white"/></svg>'
)


def heading_anchors(document: QTextDocument) -> list[list[str]]:
    """Return each heading's anchor names, in order."""
    found: list[list[str]] = []
    block: QTextBlock = document.begin()
    while block.isValid():
        if block.blockFormat().headingLevel() > 0:
            names: list[str] = []
            fragments: QTextBlock.iterator = block.begin()
            while not fragments.atEnd():
                names += fragments.fragment().charFormat().anchorNames()
                fragments += 1
            found.append(names)
        block = block.next()
    return found


class LinksOutTest(unittest.TestCase):
    """Links from a page (`T.g~6` #b08c)."""

    def test_links_out(self) -> None:
        """A link to a page stays in the viewer; one to another file
        (a tool) opens its own tab; web links go to the browser."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary).resolve()
            (top / "a.md").write_text("[B](b.md) [Drill](drill.toml)\n")
            (top / "b.md").write_text("# B\n")
            (top / "drill.toml").write_text('name = "Drill"\n')
            left: list[str] = []
            browser: doc_viewer.DocBrowser = doc_viewer.DocBrowser()
            browser.leave = left.append
            browser.show_file(top / "a.md")
            browser.setSource(QUrl("drill.toml"))
            self.assertEqual(left, [str(top / "drill.toml")])
            self.assertEqual(browser.page.toLocalFile(), str(top / "a.md"))
            browser.setSource(QUrl("b.md"))
            self.assertEqual(browser.page.toLocalFile(), str(top / "b.md"))
            self.assertEqual(len(left), 1)
            self.assertTrue(browser.openExternalLinks())


class DocViewTest(unittest.TestCase):
    """A page, its anchors, drawings and history."""

    @override
    def setUp(self) -> None:
        """Write two pages and two drawings in a scratch directory; no
        notes kept (an earlier test's App may have turned them on, and
        their buttons widen the page's row, `T.d~8` #S6)."""
        notes.use_notes(None)
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.top / "wide.svg").write_text(
            WIDE_SVG, encoding="utf-8", newline="\n"
        )
        (self.top / "small.svg").write_text(
            SMALL_SVG, encoding="utf-8", newline="\n"
        )
        (self.top / "page.md").write_text(
            "# Top Page\n\n[other](other.md#far-away)\n\n"
            "## Notes\n\n![w](wide.svg)\n\n## Notes\n\n![s](small.svg)\n",
            encoding="utf-8",
            newline="\n",
        )
        (self.top / "other.md").write_text(
            "# Other\n\n" + "text\n\n" * 200 + "## Far Away\n",
            encoding="utf-8",
            newline="\n",
        )
        # A page we ship (read only), its buttons fitting the width
        # the drawings are measured in.
        with mock.patch.object(
            application.current(), "read_only", return_value="Read only"
        ):
            self.view: doc_viewer.DocView = doc_viewer.DocView(
                self.top / "page.md"
            )
        self.view.resize(500, 300)
        self.view.show()
        qt_app.process_events()

    @override
    def tearDown(self) -> None:
        """Close the view."""
        self.view.close()
        self.view.deleteLater()
        qt_app.process_events()

    def image(self, name: str) -> QImage:
        """Return a drawing as the page holds it."""
        browser: doc_viewer.DocBrowser = self.view.browser
        url: QUrl = browser.source().resolved(QUrl(name))
        image: object = browser.document().resource(
            QTextDocument.ResourceType.ImageResource.value, url
        )
        assert isinstance(image, QImage)
        return image

    def test_anchors(self) -> None:
        """Headings are named by GitHub's rule, repeats numbered."""
        self.assertEqual(
            heading_anchors(self.view.browser.document()),
            [["top-page"], ["notes"], ["notes-1"]],
        )

    def test_drawings(self) -> None:
        """A wide drawing shrinks to fit, but not below `MIN_SCALE`;
        a small one keeps its size; Ctrl+wheel zoom grows both."""
        wide: QImage = self.image("wide.svg")
        ratio: float = wide.devicePixelRatio()
        self.assertAlmostEqual(
            wide.width() / ratio, 1000 * doc_viewer.MIN_SCALE, delta=1
        )
        small: QImage = self.image("small.svg")
        self.assertAlmostEqual(small.width() / ratio, 100, delta=1)
        self.view.browser.zoom = 2.0
        self.view.browser.redraw()
        self.assertAlmostEqual(
            self.image("small.svg").width() / ratio, 200, delta=1
        )

    def test_edit_button(self) -> None:
        """[Edit] shows on every page; one's own page is edited, a
        shipped page's [Edit] is greyed, saying why (`T.d~8` #d58,
        #j46)."""
        self.assertFalse(self.view.edit_button.isHidden())
        mine: doc_viewer.DocView = doc_viewer.DocView(self.top / "page.md")
        self.addCleanup(mine.deleteLater)
        self.assertFalse(mine.edit_button.isHidden())
        self.assertTrue(mine.edit_button.isEnabled())
        pressed: list[str] = []
        mine.edit.connect(pressed.append)
        mine.edit_button.click()
        self.assertEqual(pressed, [str(self.top / "page.md")])

        # A page the application ships: greyed, saying why.
        shipped: doc_viewer.DocView = doc_viewer.DocView(
            books.DOCS / "README.md"
        )
        self.addCleanup(shipped.deleteLater)
        self.assertFalse(shipped.edit_button.isEnabled())
        self.assertIn("Read only", shipped.edit_button.toolTip())

        # A locked tree's page: greyed, its own why.
        self.addCleanup(page_locks.LOCKED_TREES.clear)
        page_locks.LOCKED_TREES[self.top] = "Read only: written by the checker"
        locked: doc_viewer.DocView = doc_viewer.DocView(self.top / "page.md")
        self.addCleanup(locked.deleteLater)
        self.assertFalse(locked.edit_button.isEnabled())
        self.assertEqual(
            locked.edit_button.toolTip(), "Read only: written by the checker"
        )

    def test_history(self) -> None:
        """A link goes to the other page's heading; [Back] and
        [Home] come back."""
        browser: doc_viewer.DocBrowser = self.view.browser
        self.assertFalse(self.view.back.isEnabled())
        browser.setSource(QUrl("other.md#far-away"))
        qt_app.process_events()
        self.assertEqual(browser.source().fileName(), "other.md")
        self.assertGreater(browser.verticalScrollBar().value(), 0)
        self.assertTrue(self.view.back.isEnabled())
        self.view.home.click()
        qt_app.process_events()
        self.assertEqual(browser.source().fileName(), "page.md")

    def test_read_again(self) -> None:
        """A save is shown, its new headings named (#956)."""
        browser: doc_viewer.DocBrowser = self.view.browser
        (self.top / "page.md").write_text(
            "# New Top\n\nchanged\n",
            encoding="utf-8",
            newline="\n",
        )
        browser.read_again()
        qt_app.process_events()
        self.assertIn("changed", browser.toPlainText())
        self.assertEqual(heading_anchors(browser.document()), [["new-top"]])
        page: str = str(self.top / "page.md")
        self.assertEqual(browser.watched, page)
        self.assertIn(page, doc_viewer.shared().watcher.files())

    def test_comments_hidden(self) -> None:
        """A comment over several lines shows none of its words
        (`T.ge~4` #s29: Qt dropped only its first line)."""
        browser: doc_viewer.DocBrowser = self.view.browser
        (self.top / "page.md").write_text(
            "<!-- Created by\nClaude -->\n\n# Top\n\nshown\n\n"
            "<!-- one\n\ntwo\n-->\n\nlast\n",
            encoding="utf-8",
            newline="\n",
        )
        browser.read_again()
        qt_app.process_events()
        self.assertEqual(
            browser.toPlainText().split(), ["Top", "shown", "last"]
        )

    def test_one_watcher_for_all(self) -> None:
        """Every viewer shares one file watcher, one inotify instance
        however many pages are open; a change reaches each viewer of
        the file; a viewer gone is forgotten (`T.d~8` #g45)."""

        def instances() -> int:
            """Count this process's inotify instances."""
            fds: Path = Path("/proc/self/fd")
            return sum(
                "inotify" in os.readlink(fd)
                for fd in fds.iterdir()
                if fd.is_symlink()
            )

        page: str = str(self.top / "page.md")
        doc_viewer.shared()
        before: int = instances()
        viewers: list[doc_viewer.DocBrowser] = []
        for _ in range(20):
            viewer: doc_viewer.DocBrowser = doc_viewer.DocBrowser()
            viewer.setSource(QUrl.fromLocalFile(page))
            viewers.append(viewer)
        qt_app.process_events()
        self.assertEqual(instances(), before)

        # A change: each viewer of the file reads it again.
        doc_viewer.shared().changed(page)
        self.assertTrue(all(viewer.reread.isActive() for viewer in viewers))

        # Gone, they are forgotten; the view's own viewer still watches.
        for viewer in viewers:
            viewer.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(
            list(doc_viewer.shared().viewers[page]),
            [id(self.view.browser)],
        )

    def test_poll(self) -> None:
        """A save inotify missed is seen by its modification time: an
        editor's save by renaming too; seen once, not again; the poll
        stops with the last viewer (`T.ge~4` #m89)."""
        page: Path = self.top / "page.md"
        watcher: doc_viewer.SharedWatcher = doc_viewer.SharedWatcher()
        self.addCleanup(watcher.deleteLater)
        viewer: doc_viewer.DocBrowser = doc_viewer.DocBrowser()
        self.addCleanup(viewer.deleteLater)
        watcher.watch(viewer, str(page))
        self.assertTrue(watcher.poll.isActive())

        # Nothing changed: nothing read again.
        watcher.look()
        self.assertFalse(viewer.reread.isActive())

        # Saved by renaming a new file over it (as Emacs and Vim do).
        made: Path = self.top / "page.md.new"
        made.write_text("# Renamed\n", encoding="utf-8", newline="\n")
        os.utime(made, ns=(1, page.stat().st_mtime_ns + 10**9))
        os.replace(made, page)
        watcher.look()
        self.assertTrue(viewer.reread.isActive())

        # Seen once: not passed on again.
        viewer.reread.stop()
        watcher.look()
        self.assertFalse(viewer.reread.isActive())

        # The last viewer gone: the poll stops.
        watcher.drop(id(viewer))
        self.assertFalse(watcher.poll.isActive())
        self.assertEqual(watcher.stamps, {})

    def test_watcher_gone_first(self) -> None:
        """At quit Qt may delete the watcher before the viewers; a
        viewer gone after it is forgotten quietly (#g67)."""
        page: str = str(self.top / "page.md")
        watcher: doc_viewer.SharedWatcher = doc_viewer.SharedWatcher()
        self.addCleanup(watcher.deleteLater)
        viewer: doc_viewer.DocBrowser = doc_viewer.DocBrowser()
        self.addCleanup(viewer.deleteLater)
        watcher.watch(viewer, page)
        # (`shiboken6` is compiled: pylint cannot see its members.)
        shiboken6.delete(watcher.watcher)  # pylint: disable=no-member
        watcher.drop(id(viewer))
        watcher.changed(page)
        self.assertEqual(watcher.viewers, {})

    def test_where(self) -> None:
        """The page's file is shown, following links."""
        self.assertEqual(
            self.view.where.toolTip(), str((self.top / "page.md").resolve())
        )
        self.view.browser.setSource(QUrl("other.md"))
        qt_app.process_events()
        self.assertTrue(self.view.where.full.endswith("other.md"))

    def test_broken_links(self) -> None:
        """A broken link is marked once, red, why in its tooltip; a
        good one is not; a jump within the page marks nothing again
        (#957)."""
        browser: doc_viewer.DocBrowser = self.view.browser
        (self.top / "page.md").write_text(
            "# Top Page\n\n[bad](#nowhere) [good](#top-page) "
            "[gone](gone.md)\n",
            encoding="utf-8",
            newline="\n",
        )
        browser.read_again()
        qt_app.process_events()
        browser.setSource(QUrl("#top-page"))
        qt_app.process_events()
        text: str = browser.toPlainText()
        self.assertIn(
            f"bad{doc_viewer.BROKEN} good gone{doc_viewer.BROKEN}", text
        )
        self.assertEqual(text.count(doc_viewer.BROKEN), 2)
        cursor: QTextCursor = QTextCursor(browser.document())
        cursor.setPosition(text.index("bad") + 1)
        self.assertEqual(
            cursor.charFormat().toolTip(), "`#nowhere`: no such heading"
        )

    def test_book_buttons(self) -> None:
        """In a book, [Next], [Prev] and [Up] move through it; out of
        one they are hidden (#S9)."""
        self.assertTrue(self.view.book.isHidden())
        view: doc_viewer.DocView = doc_viewer.DocView(books.GUIDE)
        self.addCleanup(view.deleteLater)
        view.show()
        qt_app.process_events()
        self.assertFalse(view.book.isHidden())
        self.assertFalse(view.book.previous.isEnabled())
        self.assertFalse(view.book.up.isEnabled())
        first: books.Chapter = books.chapters(books.GUIDE)[0]
        view.book.following.click()
        qt_app.process_events()
        self.assertEqual(Path(view.browser.page.toLocalFile()), first.path)
        self.assertTrue(view.book.up.isEnabled())
        view.book.up.click()
        qt_app.process_events()
        self.assertEqual(
            Path(view.browser.page.toLocalFile()), books.GUIDE.resolve()
        )

    def test_path_fits(self) -> None:
        """The path is shortened in the middle to the room given, the
        file's name kept, and never sets the view's width (#970)."""
        where: doc_viewer.PathLabel = self.view.where
        where.resize(120, where.height())
        self.assertIn("…", where.text())
        self.assertTrue(where.text().endswith("page.md"))
        self.assertTrue(where.copied.endswith("page.md"))
        self.view.resize(150, 300)
        qt_app.process_events()
        self.assertEqual(where.minimumWidth(), 0)

    def test_root_page(self) -> None:
        """The root page exists and passes the checker."""
        self.assertTrue(books.ROOT_PAGE.is_file())
        self.assertEqual(doc_check.check([books.ROOT_PAGE]), [])

    def test_tree(self) -> None:
        """A shop's `.md` file is a document in the tree."""
        nodes: list[tree.Node] = tree.shop_children(self.top)
        documents: list[str] = [
            node.name for node in nodes if node.kind == tree.DOCUMENT
        ]
        self.assertEqual(documents, ["other", "page"])

    def test_book_tree(self) -> None:
        """A directory with `SUMMARY.md` is a book, its chapters under
        it by their titles (#S9)."""
        (self.top / "guide").mkdir()
        (self.top / "guide" / "SUMMARY.md").write_text(
            "# My Guide\n\n* [First](first.md)\n",
            encoding="utf-8",
            newline="\n",
        )
        (self.top / "guide" / "first.md").write_text(
            "# First\n",
            encoding="utf-8",
            newline="\n",
        )
        nodes: list[tree.Node] = tree.shop_children(self.top)
        book: tree.Node = nodes[0]
        self.assertEqual((book.kind, book.label()), (tree.BOOK, "My Guide"))
        self.assertEqual([child.label() for child in book.children], ["First"])


class OpenInBrowserTest(unittest.TestCase):
    """[Open in Browser] on a page in a scratch directory (`T.d~3`
    #S4)."""

    @override
    def setUp(self) -> None:
        """A page, its source served or not."""
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.top: Path = top.resolve()
        self.page: Path = self.top / "a b.md"
        self.page.write_text("# Page\n", encoding="utf-8")
        self.addCleanup(doc_server.show, package_layers())

    def button(self) -> tuple[doc_viewer.BrowseButton, list[str]]:
        """Return a new view's button, and what it goes on to say."""
        view: doc_viewer.DocView = doc_viewer.DocView(self.page)
        self.addCleanup(view.deleteLater)
        said: list[str] = []
        view.told.connect(said.append)
        view.problem.connect(said.append)
        return view.findChildren(doc_viewer.BrowseButton)[0], said

    def test_opened(self) -> None:
        """The page's address is opened (browsers are blocked in the
        tests), the view saying so, and the page is there."""
        doc_server.show([Layer("my src", self.top, "guide", Mode.READ_ONLY)])
        browse: doc_viewer.BrowseButton
        said: list[str]
        browse, said = self.button()
        self.assertTrue(browse.isEnabled())
        browse.click()
        address: str = f"{doc_server.running().url}/my%20src/a%20b.html"
        self.assertEqual(said, [f"Opened {address} in your browser."])
        self.assertEqual(launches.LAUNCHES[-1].what, ("open", address))
        with urllib.request.urlopen(address, timeout=10) as got:
            self.assertIn(b"Page</h1>", got.read())

    def test_not_opened(self) -> None:
        """No port, or no browser: said as a problem."""
        doc_server.show([Layer("s", self.top, "guide", Mode.READ_ONLY)])
        browse: doc_viewer.BrowseButton
        said: list[str]
        browse, said = self.button()
        self.assertIn("your own browser", browse.toolTip())
        with mock.patch.object(
            doc_server, "running", side_effect=OSError("no port")
        ):
            browse.click()
        self.assertEqual(said, ["Not opened: no port"])
        opened: bool
        for opened in (False, True):
            with (
                mock.patch.object(launches, "blocked", return_value=False),
                mock.patch(
                    "layeredtree.gui.doc_viewer.QDesktopServices.openUrl",
                    return_value=opened,
                ),
            ):
                browse.click()
            self.assertTrue(
                said[-1].startswith("Opened" if opened else "No browser")
            )

    def test_greyed(self) -> None:
        """A page of no source served, or of one's notes: greyed, its
        hover text saying why, and nothing opened."""
        doc_server.show([Layer("n", self.top, "notes", Mode.READ_WRITE)])
        browse: doc_viewer.BrowseButton
        said: list[str]
        browse, said = self.button()
        self.assertFalse(browse.isEnabled())
        self.assertIn("switched on", browse.toolTip())
        browse.open_page()
        self.assertEqual(said, [browse.toolTip()])


class NeighborLinksTest(unittest.TestCase):
    """Links from one source's page to another's (`T.d~3` #S5)."""

    @override
    def setUp(self) -> None:
        """`mine`, linking to `theirs` elsewhere."""
        url: str = "https://example.com/lt"
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mine: Path = top.resolve() / "mine"
        self.theirs: Path = top.resolve() / "far" / "theirs"
        self.mine.mkdir()
        self.theirs.mkdir(parents=True)
        (self.mine / "SOURCE.toml").write_text(
            f'flavor = "guide"\n[neighbors]\nLT = "{url}"\n'
            'GONE = "https://example.com/gone"\n'
        )
        (self.theirs / "SOURCE.toml").write_text(
            f'flavor = "guide"\nurl = "{url}"\n'
        )
        self.page: Path = self.mine / "a.md"
        self.page.write_text(
            f"[s](/LT/b.md#far) [l]({url}/b.md) [no](/LT/no.md) "
            "[g](/GONE/x.md) `[c](/LT/b.md)` [x](/XX/a.md)\n"
        )
        (self.theirs / "b.md").write_text("# B\n\n## Far\n")
        doc_server.show([Layer("t", self.theirs, "guide", Mode.READ_ONLY)])
        self.addCleanup(doc_server.show, package_layers())
        self.browser: doc_viewer.DocBrowser = doc_viewer.DocBrowser()
        self.addCleanup(self.browser.deleteLater)
        self.browser.show_file(self.page)

    def test_shown(self) -> None:
        """Both forms lead to the page here, one whose source is not
        here to the web; a missing page is said to be broken."""
        there: str = QUrl.fromLocalFile(str(self.theirs / "b.md")).toString()
        shown: str = self.browser.document().toHtml()
        self.assertIn(f'href="{there}#far"', shown)
        self.assertIn(f'href="{there}"', shown)
        self.assertIn('href="https://example.com/gone/x.md"', shown)
        self.assertIn("[c](/LT/b.md)", self.browser.document().toPlainText())
        self.assertEqual(
            [why for _start, _end, why in self.browser.broken_links()],
            [
                "`/LT/no.md`: no such file",
                "`/XX/a.md`: no neighbor `XX` in its `SOURCE.toml`",
            ],
        )

    def test_followed(self) -> None:
        """A click goes to the page and its heading."""
        self.browser.setSource(
            QUrl(doc_viewer.here("/LT/b.md#far", self.page))
        )
        self.assertEqual(
            self.browser.page.toLocalFile(), str(self.theirs / "b.md")
        )
        self.assertEqual(self.browser.page.fragment(), "far")


if __name__ == "__main__":
    unittest.main()
