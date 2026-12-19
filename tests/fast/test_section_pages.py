"""Tests of the top sections' pages, named by a guide's schema
(`[sections]`, `layeredtree.schema.section_page()`, `T.ge~4` #s22,
#s24, #q47)."""

import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import identity, schema
from layeredtree.gui import node_pages
from layeredtree.gui.tree import (
    DESIGNS_PATH,
    DIRECTORY,
    LAYERS_PATH,
    TREE_PATH,
    VIEWS_PATH,
    Node,
)
from layeredtree.layers import SOURCE_FILE
from layeredtree.overrides import override


class SectionPagesTest(unittest.TestCase):
    """Each top section shows the page a guide's schema names."""

    @override
    def setUp(self) -> None:
        """Two guides, the application's first, and a notes layer."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mine: Path = self.top / "guide"
        self.base: Path = self.top / "base_guide"
        self.notes: Path = self.top / "notes"
        directory: Path
        for directory in (self.mine, self.base / "using", self.notes):
            directory.mkdir(parents=True)
        page: str
        for page in ("README.md", "using/views.md", "using/trees.md"):
            (self.base / page).write_text("# A page\n", encoding="utf-8")
        (self.mine / "README.md").write_text("# Mine\n", encoding="utf-8")
        (self.notes / "README.md").write_text("# Notes\n", encoding="utf-8")
        (self.notes / SOURCE_FILE).write_text(
            'format = "1.1"\nflavor = "notes"\n', encoding="utf-8"
        )
        self.enterContext(
            mock.patch(
                "layeredtree.identity.current",
                return_value=types.SimpleNamespace(
                    project=self.top,
                    name="example",
                    shipped=(
                        identity.Shipped("guide", self.mine),
                        identity.Shipped("notes", self.notes),
                        identity.Shipped("gui_guide", self.base),
                    ),
                ),
            )
        )

        # The generic hooks: no application's own page for a node.
        hooks: mock.Mock = mock.Mock()
        hooks.page_state.return_value = None
        self.enterContext(
            mock.patch("layeredtree.application.current", return_value=hooks)
        )

    @staticmethod
    def name(guide: Path, sections: str) -> None:
        """Write a guide's schema with a `[sections]` table.

        Arguments:
        * `guide` (`Path`): The guide.
        * `sections` (`str`): The table's lines.
        """
        (guide / schema.SCHEMA_FILE).write_text(
            f'format = "1.0"\n[sections]\n{sections}\n', encoding="utf-8"
        )

    @staticmethod
    def page(path: Path) -> Path | None:
        """Return a top section's page for its [Page] tab.

        Arguments:
        * `path` (`Path`): The section's path.

        Returns:
        * (`Path | None`): Its page; `None` for none.
        """
        return node_pages.own_page(Node("section", DIRECTORY, path))

    def test_read(self) -> None:
        """The table is read; an unknown section or a bad value is a
        problem, left out."""
        self.name(
            self.base,
            'tree = "README.md"\nshelf = "x.md"\nviews = 3\ndesigns = " "',
        )
        found: schema.Schema = schema.read_schema(
            self.base / schema.SCHEMA_FILE
        )
        self.assertEqual(found.sections, (("tree", "README.md"),))
        self.assertEqual(
            found.problems,
            (
                "[sections]: unknown section `shelf`",
                "[sections]: `views` is not a page",
                "[sections]: `designs` is not a page",
            ),
        )

    def test_base_guide(self) -> None:
        """With only the base's guide naming them, its pages."""
        self.name(
            self.base,
            'tree = "README.md"\nviews = "using/views.md"\n'
            'layers = "using/trees.md"',
        )
        self.assertEqual(self.page(TREE_PATH), self.base / "README.md")
        self.assertEqual(self.page(VIEWS_PATH), self.base / "using/views.md")
        self.assertEqual(self.page(LAYERS_PATH), self.base / "using/trees.md")

    def test_none_named(self) -> None:
        """A section no guide names has no page, and no document
        icon: never a red "?" for a page nobody can write (#q47)."""
        self.name(self.base, 'tree = "README.md"')
        self.assertIsNone(self.page(DESIGNS_PATH))
        self.assertIsNone(
            node_pages.node_state(Node("Designs", DIRECTORY, DESIGNS_PATH))
        )

    def test_given_page_wins(self) -> None:
        """A section given a page of its own (Views') keeps it."""
        self.name(self.base, 'views = "using/views.md"')
        node: Node = Node("Views", DIRECTORY, VIEWS_PATH)
        node.page = self.base / "README.md"
        self.assertEqual(node_pages.own_page(node), self.base / "README.md")
        self.assertEqual(node_pages.section_about(VIEWS_PATH, given=True), "")

    def test_application_wins(self) -> None:
        """The application's guide wins, section by section."""
        self.name(self.mine, 'tree = "README.md"')
        self.name(self.base, 'tree = "README.md"\nviews = "using/views.md"')
        self.assertEqual(self.page(TREE_PATH), self.mine / "README.md")
        self.assertEqual(self.page(VIEWS_PATH), self.base / "using/views.md")

    def test_refused(self) -> None:
        """A page missing, or outside its guide, is not taken; a
        notes layer's schema is never asked."""
        self.name(self.notes, 'tree = "README.md"')
        self.name(self.mine, 'tree = "../notes/README.md"')
        self.name(self.base, 'views = "gone.md"')
        self.assertIsNone(self.page(TREE_PATH))
        self.assertIsNone(self.page(VIEWS_PATH))

    def test_package_front_page(self) -> None:
        """A page above its guide but inside its package (the
        package's front page) is taken, and named in the tooltip;
        one outside the package is not (`T.d~3` #u76)."""
        package: Path = self.top / "package"
        guide: Path = package / "docs" / "guide"
        guide.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "README.md").write_text("# Front\n", encoding="utf-8")
        self.assertEqual(schema.package_top(guide), package.resolve())
        self.assertEqual(schema.package_top(self.mine), self.mine.resolve())
        self.name(guide, 'tree = "../../README.md"')
        self.assertEqual(
            schema.section_page(schema.Section.TREE, [guide]),
            guide / "../../README.md",
        )
        self.enterContext(
            mock.patch.object(node_pages, "guides", return_value=[guide])
        )
        self.assertEqual(
            node_pages.section_about(TREE_PATH),
            "Its page: package's README.md.",
        )
        self.name(guide, 'tree = "../../../guide/README.md"')
        self.assertIsNone(schema.section_page(schema.Section.TREE, [guide]))

    def test_about(self) -> None:
        """A section's tooltip says whose page it shows."""
        self.name(self.base, 'tree = "README.md"')
        self.assertEqual(
            node_pages.section_about(TREE_PATH),
            "Its page: gui_guide's README.md.",
        )
        self.assertEqual(node_pages.section_about(DESIGNS_PATH), "")
        self.assertEqual(node_pages.section_about(self.base), "")


if __name__ == "__main__":
    unittest.main()
