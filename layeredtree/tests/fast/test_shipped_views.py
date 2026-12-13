"""The views and filters `layeredtree` ships to every application
(`T.ge~4` #m97), read under its example's identity."""

import unittest
from pathlib import Path

from layeredtree import GUIDE, filters, page_locks


class BaseShippedTest(unittest.TestCase):
    """Everything and Tidy, and their filters, from `layeredtree`."""

    def test_catalog(self) -> None:
        """The example ships none of its own: it gets the base's."""
        catalog: filters.Catalog = filters.read_catalog()
        self.assertEqual(
            [view.name for view in catalog.views],
            ["Documentation", "Everything", "Tidy"],
        )
        self.assertEqual(
            sorted(each.name for each in catalog.filters),
            [
                "Hide Bookkeeping",
                "Hide Diagram Drawings",
                "Hide Pages",
                "Keep Documentation",
                "Keep New and Changed",
                "Show all",
            ],
        )
        self.assertIsNotNone(catalog.view(filters.FIRST_VIEW))

    def test_layer_keeper(self) -> None:
        """A Keep picking by what a node is keeps only the layers whose
        top it picks; one picking by state, or a Show, keeps every one
        (`T.ge~4` #m92)."""
        catalog: filters.Catalog = filters.read_catalog()
        view: filters.View | None = catalog.view(filters.DOCUMENTATION)
        assert view is not None
        running: tuple[filters.Filter, ...] = filters.resolve(
            view, catalog.filters
        )
        self.assertEqual(filters.layer_keeper(GUIDE, running), "")
        self.assertEqual(
            filters.layer_keeper(GUIDE.parent / "example", running),
            "Keep Documentation",
        )
        others: list[filters.Filter] = [
            each
            for each in catalog.filters
            if each.name in ("Keep New and Changed", "Show all")
        ]
        self.assertEqual(
            filters.layer_keeper(GUIDE.parent / "example", others), ""
        )

    def test_generic(self) -> None:
        """No application's own file is named in the base's filters."""
        catalog: filters.Catalog = filters.read_catalog()
        hide: filters.Filter = next(
            each for each in catalog.filters if each.name == "Hide Bookkeeping"
        )
        self.assertNotIn("*.kind.toml", hide.glob)

    def test_new_and_changed(self) -> None:
        """The generic mark is the base's own (`T.t~5` #o104): read
        from `layeredtree/shipped/marks/`, on at first."""
        marks: list[filters.Mark] = filters.read_marks(
            [filters.BASE / str(filters.Kind.MARKS)]
        )
        self.assertEqual([mark.name for mark in marks], ["New and Changed"])
        self.assertTrue(marks[0].on_at_first)

    def test_read_only(self) -> None:
        """The base's are shipped: read only, copied to change; their
        pages are the base's."""
        tidy: Path = filters.BASE / "views" / "tidy" / "tidy.view.toml"
        self.assertEqual(filters.shipped_kind(tidy), filters.Kind.VIEWS)
        self.assertIn("shipped views", page_locks.page_lock(tidy))
        self.assertEqual(
            filters.shipped_page(filters.Kind.VIEWS),
            filters.BASE / "views" / "README.md",
        )
        self.assertTrue(filters.shipped_page(filters.Kind.VIEWS).is_file())
        self.assertEqual(
            filters.mine_place(tidy, "My Tidy").parent.parent,
            filters.places(filters.Kind.VIEWS)[-1],
        )


if __name__ == "__main__":
    unittest.main()
