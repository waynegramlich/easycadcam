"""Tests of the user's copies of the pages we ship (`T.d~8` #S1,
#S2)."""

import dataclasses
import unittest
from pathlib import Path

from scraftcam.program import books, doc_pages, page_copies
from scraftcam.program.copying import (
    COPIES,
    CopyState,
    Origin,
    copies_text,
    origins,
)
from scraftcam.program.settings import (
    Settings,
    SettingsError,
    ShownPages,
    read_settings,
    write_settings,
)
from tests.scratch_dir import ScratchDirTest


class PageCopiesTest(ScratchDirTest):
    """`copy_pages()`, `page_roots()` and the library's pages."""

    def setUp(self) -> None:
        """Make a scratch home; the library is put back after."""
        super().setUp()
        self.settings: Path = self.top / ".scraftcam" / "settings.toml"
        self.addCleanup(doc_pages.use_library, doc_pages.SHIPPED_SHOP)

    def test_copy_pages(self) -> None:
        """Everything copied once, pages only, the root page's links
        to the example shop pointed at the library's copy."""
        copies: page_copies.PageRoots = page_copies.copy_roots(self.settings)
        self.assertGreater(page_copies.copy_pages(self.settings), 0)
        self.assertTrue((copies.documents / "README.md").is_file())
        self.assertTrue((copies.library / "tools" / "README.md").is_file())
        text: str = copies.root_page.read_text(encoding="utf-8")
        self.assertNotIn("](example_shop/", text)
        self.assertIn("](library/", text)

        # Pages only: no item `.toml`, no `.html`.
        suffixes: set[str] = {
            path.suffix for path in copies.library.rglob("*") if path.is_file()
        }
        self.assertLessEqual(suffixes, {".md", ".svg", ".toml"})
        self.assertFalse(list(copies.library.rglob("shop.toml")))

        # A second start copies nothing, and keeps the user's edits.
        copies.root_page.write_text("# Mine\n", encoding="utf-8", newline="\n")
        self.assertEqual(page_copies.copy_pages(self.settings), 0)
        self.assertEqual(
            copies.root_page.read_text(encoding="utf-8"), "# Mine\n"
        )

    def test_page_roots(self) -> None:
        """The package's pages until copied or when chosen; else the
        copies."""
        package: page_copies.PageRoots = page_copies.package_roots()
        unasked: ShownPages = ShownPages.UNASKED
        self.assertEqual(page_copies.page_roots(None, unasked), package)
        self.assertEqual(
            page_copies.page_roots(self.settings, unasked), package
        )
        page_copies.copy_pages(self.settings)
        self.assertEqual(
            page_copies.page_roots(self.settings, unasked),
            page_copies.copy_roots(self.settings),
        )
        self.assertEqual(
            page_copies.page_roots(self.settings, ShownPages.PACKAGE),
            package,
        )

    def test_library_pages(self) -> None:
        """The library's nodes show the copy, which maps back to ours
        for [Copy to my shop]."""
        page_copies.copy_pages(self.settings)
        library: Path = page_copies.copy_roots(self.settings).library
        shop: Path = doc_pages.SHIPPED_SHOP
        tools: Path = shop / "tools"
        self.assertEqual(doc_pages.node_page(tools, shop), tools / "README.md")
        doc_pages.use_library(library)
        shown: Path = doc_pages.node_page(tools, shop)
        self.assertEqual(shown, library / "tools" / "README.md")
        self.assertEqual(
            doc_pages.shipped_page(shown).resolve(),
            (tools / "README.md").resolve(),
        )
        self.assertFalse(doc_pages.page_state(tools, shop).ours)

    def test_source_checkout(self) -> None:
        """A package beside `.git` or `.hg` is a source checkout."""
        top: Path = self.top
        package: Path = top / "scraftcam"
        package.mkdir()
        self.assertFalse(page_copies.is_source_checkout(package))
        (top / ".hg").mkdir()
        self.assertTrue(page_copies.is_source_checkout(package))

    def test_settings(self) -> None:
        """The answer is kept in the settings; a wrong one refused."""
        self.assertEqual(
            read_settings(self.settings).pages, ShownPages.UNASKED
        )
        write_settings(Settings(pages=ShownPages.PACKAGE), self.settings)
        self.assertEqual(
            read_settings(self.settings).pages, ShownPages.PACKAGE
        )
        self.settings.write_text(
            'pages = "all"\n', encoding="utf-8", newline="\n"
        )
        with self.assertRaises(SettingsError):
            read_settings(self.settings)


class PageUpdateTest(ScratchDirTest):
    """Copied pages update as copies do (`T.d~8` #S2)."""

    def setUp(self) -> None:
        """Copy the pages to a scratch home, then point one copy's
        origin at a scratch "package" that the tests change."""
        super().setUp()
        self.settings: Path = self.top / ".scraftcam" / "settings.toml"
        page_copies.copy_pages(self.settings)
        self.home: Path = page_copies.copies_home(self.settings)
        self.page: Path = self.home / "docs" / "basics.md"
        found: dict[str, Origin] = origins(self.home)
        origin: Origin = found["docs/basics.md"]
        self.ours: Path = self.write(
            "package/guide/basics.md",
            (books.DOCS / "guide" / "basics.md").read_text(encoding="utf-8"),
        )
        found[origin.path] = dataclasses.replace(
            origin, from_place=str(self.top / "package")
        )
        (self.home / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )

    def state(self) -> CopyState:
        """Return the page's state."""
        return page_copies.page_state(self.page, self.settings)

    def test_states(self) -> None:
        """Same; ours changed: [Update]; both: compared, then kept."""
        self.assertEqual(self.state(), CopyState.SAME)
        self.assertEqual(
            page_copies.page_state(self.home / "README.md", self.settings),
            CopyState.SAME,
        )
        self.assertEqual(
            page_copies.page_state(self.top / "x.md", self.settings),
            CopyState.NOT_COPIED,
        )

        # Ours changed: [Update] takes it.
        self.ours.write_text(
            "# Basics\n\nNew.\n", encoding="utf-8", newline="\n"
        )
        self.assertEqual(self.state(), CopyState.UPDATE)
        self.assertTrue(page_copies.page_comparison(self.page, self.settings))
        page_copies.settle_page(self.page, self.settings, theirs=True)
        self.assertEqual(self.state(), CopyState.SAME)
        self.assertIn("New.", self.page.read_text(encoding="utf-8"))

        # Both changed: kept, ours counted as seen.
        self.ours.write_text(
            "# Basics\n\nNewer.\n", encoding="utf-8", newline="\n"
        )
        self.page.write_text(
            "# Basics\n\nMine.\n", encoding="utf-8", newline="\n"
        )
        self.assertEqual(self.state(), CopyState.BOTH)
        page_copies.settle_page(self.page, self.settings, theirs=False)
        self.assertEqual(self.state(), CopyState.EDITED)
        self.assertIn("Mine.", self.page.read_text(encoding="utf-8"))

    def test_generated_parts_ignored(self) -> None:
        """A regenerated table of contents is no change (#e21.1)."""
        self.ours.write_text(
            "# Basics\n\n"
            "<!-- Auto generated table of contents starts here. -->\n"
            "* changed\n"
            "<!-- Auto generated table of contents ends here. -->\n",
            encoding="utf-8",
            newline="\n",
        )
        self.page.write_text("# Basics\n", encoding="utf-8", newline="\n")
        page_copies.settle_page(self.page, self.settings, theirs=False)
        self.assertEqual(self.state(), CopyState.SAME)

    def test_lost(self) -> None:
        """Ours gone: the copy is kept, its origin lost."""
        self.ours.unlink()
        self.assertEqual(self.state(), CopyState.LOST)
        self.assertFalse(
            page_copies.settle_page(self.page, self.settings, theirs=True)
        )


if __name__ == "__main__":
    unittest.main()
