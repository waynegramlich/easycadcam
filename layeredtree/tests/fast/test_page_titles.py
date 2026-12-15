"""No two pages of one directory of the GUI's guide share a title
(#k76: "The Tree" was listed twice, a stub and the user's page).
"""

import unittest
from pathlib import Path

from layeredtree import dir_order, doc_contents

# The GUI's own guide.
GUIDE: Path = Path(__file__).resolve().parents[2] / "guide"


class PageTitlesTest(unittest.TestCase):
    """Each directory's pages have titles of their own."""

    def test_titles_differ(self) -> None:
        """No title is used by two pages of one directory."""
        twice: list[str] = []
        directory: Path
        for directory in sorted({GUIDE, *GUIDE.rglob("*/")}):
            seen: dict[str, Path] = {}
            page: Path
            for page in sorted(directory.glob("*.md")):
                # An editor's lock or backup is no page (`#s40`).
                if page.name == "SUMMARY.md" or dir_order.editors_own(page):
                    continue
                title: str = doc_contents.first_heading(page)
                if title in seen:
                    twice.append(f"{title!r}: {seen[title].name}, {page.name}")
                seen[title] = page
        self.assertEqual(twice, [])


if __name__ == "__main__":
    unittest.main()
