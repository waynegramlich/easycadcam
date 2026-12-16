"""A filter's glob: a file name, or a path's last names (`T.ge~4`
#m91)."""

import unittest
from pathlib import Path

from layeredtree import filters


class GlobTest(unittest.TestCase):
    """`filters.glob_matches()` and Hide Diagram Drawings."""

    def test_names(self) -> None:
        """A glob without `/` matches the name; with `/`, as many of
        the last names; case ignored."""
        cases: dict[tuple[str, str], bool] = {
            ("*.svg", "/a/diagrams/x.svg"): True,
            ("*.SVG", "/a/logo.svg"): True,
            ("diagrams/*.svg", "/a/diagrams/x.svg"): True,
            ("diagrams/*.svg", "/a/Diagrams/X.SVG"): True,
            ("diagrams/*.svg", "/a/logo.svg"): False,
            ("diagrams/*.svg", "/a/diagrams/x.diagram.toml"): False,
            ("diagrams/*.svg", "/a/other/x.svg"): False,
            ("a/b/c/d/e", "d/e"): False,
        }
        glob: str
        path: str
        for (glob, path), expected in cases.items():
            with self.subTest(glob=glob, path=path):
                self.assertEqual(
                    filters.glob_matches(glob, Path(path)), expected
                )

    def test_tidy_hides_drawings(self) -> None:
        """Tidy and Documentation hide a diagram's drawing; Everything
        shows it."""
        catalog: filters.Catalog = filters.read_catalog()
        hide: filters.Filter = next(
            each
            for each in catalog.filters
            if each.name == "Hide Diagram Drawings"
        )
        self.assertEqual(hide.verb, filters.Verb.HIDE)
        name: str
        for name in ("Tidy", "Documentation"):
            view: filters.View | None = catalog.view(name)
            assert view is not None
            self.assertIn(hide.name, view.filters, name)
        everything: filters.View | None = catalog.view("Everything")
        assert everything is not None
        self.assertNotIn(hide.name, everything.filters)


if __name__ == "__main__":
    unittest.main()
