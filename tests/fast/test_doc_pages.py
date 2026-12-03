"""Tests for `scraftcam.doc_pages`: each node's page (#c48, #c49)."""

import unittest
from pathlib import Path

from scraftcam import doc_contents, doc_pages
from scraftcam.item_dirs import tool_at
from scraftcam.shops import EXAMPLE_SHOP
from tests.scratch_dir import ScratchDirTest

SHIPPED_SHOP: Path = doc_pages.SHIPPED_SHOP


class NodePageTest(ScratchDirTest):
    """Where a node's page is."""

    def test_places(self) -> None:
        """Own page first; else its template's (`T.d~8` #L2)."""
        shop: Path = self.top
        self.write("shop.toml", 'name = "Home"\n')
        drill: Path = self.write(
            tool_at("tools", "drill", "a"), 'kind = "drill"\n'
        )
        own: Path = self.write(
            tool_at("tools", "drill", "b"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/b/README.md", "# B\n")
        rounding: Path = self.write(
            tool_at("tools", "corner_rounding_mill", "c"),
            'kind = "corner_rounding_mill"\n',
        )
        odd: Path = self.write("tools/d.toml", "x = \n")
        cases: dict[Path, Path] = {
            drill: SHIPPED_SHOP / "tools/drill/README.md",
            own: shop / "tools/drill/instances/b/README.md",
            rounding: SHIPPED_SHOP / "tools/corner_rounding_mill/README.md",
            odd: SHIPPED_SHOP / "tools/README.md",
            shop / "tools/drill": SHIPPED_SHOP / "tools/drill/README.md",
            shop / "shop.toml": SHIPPED_SHOP / "README.md",
            shop: SHIPPED_SHOP / "README.md",
            Path("/elsewhere/x.toml"): SHIPPED_SHOP / "README.md",
        }
        path: Path
        page: Path
        for path, page in cases.items():
            self.assertEqual(doc_pages.node_page(path, shop), page, path)

    def test_every_place_has_its_page(self) -> None:
        """Every place of the example shop has its page (#c48)."""
        place: Path
        for place in doc_pages.places(EXAMPLE_SHOP):
            self.assertTrue(
                (SHIPPED_SHOP / place / "README.md").is_file(), place
            )

    def test_kinds(self) -> None:
        """A kind directory by its outline; a loose kind; the top."""
        self.assertEqual(
            doc_pages.kinds_at(Path("tools/drill"), EXAMPLE_SHOP), ["drill"]
        )
        self.assertEqual(
            doc_pages.kinds_at(
                Path("tools/corner_rounding_mill"), EXAMPLE_SHOP
            ),
            ["corner_rounding_mill"],
        )
        self.assertEqual(doc_pages.kinds_at(Path("."), EXAMPLE_SHOP), ["shop"])
        self.assertEqual(
            doc_pages.kinds_at(Path("machines"), EXAMPLE_SHOP), ["machine"]
        )


class PageStateTest(ScratchDirTest):
    """What a node's document icon shows (#c61)."""

    def test_states(self) -> None:
        """Ours or the user's; written or not; the icon to match."""
        shop: Path = self.top
        drill: Path = self.write(
            tool_at("tools", "drill", "a"), 'kind = "drill"\n'
        )
        own: Path = self.write(
            tool_at("tools", "drill", "b"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/b/README.md", "# B\n\nMine.\n")
        bare: Path = self.write(
            tool_at("tools", "drill", "c"), 'kind = "drill"\n'
        )
        self.write("tools/drill/instances/c/README.md", "# C\n")
        state: doc_pages.PageState = doc_pages.page_state(drill, shop)
        self.assertEqual(state.page, SHIPPED_SHOP / "tools/drill/README.md")
        self.assertTrue(state.ours)
        self.assertEqual(
            doc_pages.page_state(own, shop),
            doc_pages.PageState(
                shop / "tools/drill/instances/b/README.md", True, False
            ),
        )
        self.assertFalse(doc_pages.page_state(bare, shop).written)

    def test_icons(self) -> None:
        """Lines or a red "?"; a shut or open lock; all four differ."""
        icons: set[str] = set()
        written: bool
        ours: bool
        for written in (True, False):
            for ours in (True, False):
                svg: str = doc_pages.icon_svg(
                    doc_pages.PageState(Path("x"), written, ours)
                )
                self.assertTrue(svg.startswith("<svg "))
                self.assertEqual("#d00" in svg, not written)
                icons.add(svg)
        self.assertEqual(len(icons), 4)


class ItemPageTest(ScratchDirTest):
    """An item's own page, made from its file (#c42, #c43)."""

    def test_item_page(self) -> None:
        """Title, description, notes, values (long keys), no link up;
        an existing page is never overwritten."""
        item: Path = self.write(
            tool_at("tools", "drill", "a"),
            'kind = "drill"\nname = "Little drill"\n'
            'description = "For holes."\nnotes = "Keep sharp."\n'
            'D = "1/8 in"\nholder = ["r8", "er32"]\n',
        )
        page: Path = doc_pages.make_item_page(item)
        self.assertEqual(page, item.parent / "README.md")
        text: str = page.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Little drill\n"))
        self.assertNotIn("](", text)  # No link up (#d19, #L3).
        for wanted in (
            "For holes.",
            "## Notes\n\nKeep sharp.",
            "| `diameter` | 1/8 in |",
        ):
            self.assertIn(wanted, text)
        self.assertNotIn("| `description` |", text)
        page.write_text("# Mine\n", encoding="utf-8")
        doc_pages.make_item_page(item)
        self.assertEqual(page.read_text(encoding="utf-8"), "# Mine\n")
        self.assertIn(
            "| `holder` | r8, er32 |", doc_pages.item_page_text(item)
        )


class GeneratedTest(unittest.TestCase):
    """The generated part, and whether a page is written."""

    def test_made_again(self) -> None:
        """Added at the end, then replaced in place."""
        text: str = doc_pages.with_generated("# Drills\n\nMine.\n", ["drill"])
        self.assertTrue(text.startswith("# Drills\n\nMine.\n\n"))
        self.assertIn("| `diameter` | D | yes |", text)
        again: str = doc_pages.with_generated(
            text.replace("| `diameter` |", "| `old` |"), ["drill"]
        )
        self.assertEqual(again, text)
        self.assertEqual(doc_pages.with_generated("# X\n", []), "# X\n")

    def test_written(self) -> None:
        """Only hand text outside the title and generated parts."""
        stub: str = doc_pages.with_generated("# Drills\n", ["drill"])
        listed: str = doc_contents.with_contents(
            SHIPPED_SHOP / "tools/README.md", "# Tools\n"
        )[0]
        self.assertFalse(doc_pages.is_written(stub))
        self.assertFalse(doc_pages.is_written(listed))
        self.assertFalse(doc_pages.is_written("# T\n\n<!-- a note -->\n"))
        self.assertTrue(doc_pages.is_written(stub + "\nMine.\n"))
        self.assertTrue(doc_pages.is_written("Mine.\n# T\n"))


if __name__ == "__main__":
    unittest.main()
