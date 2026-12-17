"""Tests of a directory's front page named by its schema (`front`,
`layeredtree.gui.schema.front_page()`, `T.ge~4` #o23a)."""

import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import layeredtree
from layeredtree import schema
from layeredtree.gui import node_pages
from layeredtree.gui.tree import DIRECTORY, Node, guide_node
from layeredtree.overrides import override


class FrontPageTest(unittest.TestCase):
    """A layer's page kept elsewhere in the repository."""

    @override
    def setUp(self) -> None:
        """A scratch repository: `top/front.md`, `top/layers/guide/`."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.guide: Path = self.top / "layers" / "guide"
        self.guide.mkdir(parents=True)
        (self.guide / "README.md").write_text("# Old\n", encoding="utf-8")
        (self.top / "front.md").write_text("# Front\n", encoding="utf-8")
        self.enterContext(
            mock.patch(
                "layeredtree.identity.current",
                return_value=types.SimpleNamespace(
                    project=self.top, name="example"
                ),
            )
        )

        # The generic hooks: no application's own page for a node.
        hooks: mock.Mock = mock.Mock()
        hooks.page_state.return_value = None
        self.enterContext(
            mock.patch("layeredtree.application.current", return_value=hooks)
        )

    def name(self, front: str) -> None:
        """Write the guide's schema, naming a front page.

        Arguments:
        * `front` (`str`): The page, relative to the guide.
        """
        (self.guide / schema.SCHEMA_FILE).write_text(
            f'format = "1.0"\nfront = "{front}"\n', encoding="utf-8"
        )

    def test_named(self) -> None:
        """The page named is the directory's, in place of its
        `README.md`."""
        self.name("../../front.md")
        self.assertEqual(
            schema.read_schema(self.guide / schema.SCHEMA_FILE).front,
            "../../front.md",
        )
        node: Node = Node("guide", DIRECTORY, self.guide)
        self.assertEqual(
            node_pages.own_page(node), (self.top / "front.md").resolve()
        )

    def test_guide_node(self) -> None:
        """The Guide's node takes the page its schema names, before
        the front page it is given."""
        self.name("../../front.md")
        node: Node = guide_node(self.guide / "README.md", self.guide)
        self.assertEqual(node.page, (self.top / "front.md").resolve())

    def test_not_named(self) -> None:
        """With none named, the directory's `README.md`."""
        node: Node = Node("guide", DIRECTORY, self.guide)
        self.assertEqual(node_pages.own_page(node), self.guide / "README.md")

    def test_refused(self) -> None:
        """A page above the repository's top, or missing, is not
        taken."""
        outside: Path = self.top.parent / f"{self.top.name}_outside.md"
        outside.write_text("# Outside\n", encoding="utf-8")
        self.addCleanup(outside.unlink)
        self.name(f"../../../{outside.name}")
        self.assertIsNone(schema.front_page(self.guide))
        self.name("../../gone.md")
        self.assertIsNone(schema.front_page(self.guide))


class ShippedFrontPageTest(unittest.TestCase):
    """The example's Guide node shows the package's front page,
    `layeredtree/README.md`, the one GitHub and PyPI show and the
    real guide names for the Tree (`T.d~3` #u84; the tests' frozen
    guide keeps its own Tree page)."""

    def test_guide_front_page(self) -> None:
        """The Guide node's page is the package's front page."""
        package: Path = Path(layeredtree.__file__).parent
        page: Path | None = guide_node().page
        assert page is not None
        self.assertEqual(page.resolve(), (package / "README.md").resolve())


if __name__ == "__main__":
    unittest.main()
