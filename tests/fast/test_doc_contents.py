"""Tests for `layeredtree.doc_contents`: tables of contents (#c67)."""

import unittest
from pathlib import Path

from layeredtree import doc_contents
from layeredtree.overrides import override
from layeredtree.schema import NO_CONTENTS, Contents
from tests.scratch_dir import ScratchDirTest

START: str = doc_contents.START
END: str = doc_contents.END

# Lists wanted, whole; and only what is not linked yet.
ENABLED: Contents = Contents(enable=True)
MISSING: Contents = Contents(enable=True, missing_only=True)


def mark(items: list[str]) -> str:
    """Return the fingerprint line for a list's lines."""
    return f"<!-- Fingerprint: {doc_contents.fingerprint(items)} -->"


class ContentsTest(ScratchDirTest):
    """A scratch tree's `README.md` lists."""

    @override
    def setUp(self) -> None:
        """Make a scratch tree, removed after each test."""
        super().setUp()
        self.write("README.md", "# Top\n\nText.\n")
        self.write("b.md", "# B\n")
        self.write("a.md", "# A\n")
        self.write("tools/README.md", "# Tools\n")
        self.write("tools/one.md", "# One\n")
        self.write("tools/drill/README.md", "# Drills\n")
        self.write("tools/drill/two.md", "# Two\n")
        self.write("tools/drill/three.md", "# Three\n")
        self.write("tools/mills/README.md", "# Mills\n")
        self.write("tools/mills/deep/README.md", "# Deep\n")
        self.write("tools/mills/deep/four.md", "# Four\n")
        self.write("tools/pictures/drill.svg", "<svg/>\n")

    def contents(self, name: str, text: str) -> tuple[str, str]:
        """Return `with_contents()` for a scratch `README.md`."""
        return doc_contents.with_contents(self.top / name, text, ENABLED)

    def test_inserted_after_title(self) -> None:
        """One level, sizes counted below, after the title."""
        text: str
        problem: str
        text, problem = self.contents("README.md", "# Top\n\nText.\n")
        self.assertEqual(problem, "")
        items: list[str] = [
            "* [Tools](tools/README.md) (3 sections, 4 pages)",
            "* [A](a.md)",
            "* [B](b.md)",
        ]
        self.assertEqual(
            text.splitlines(),
            [
                "# Top",
                "",
                START,
                "",
                *items,
                "",
                mark(items),
                END,
                "",
                "Text.",
            ],
        )

    def test_made_again_in_place(self) -> None:
        """An old list is replaced where it is; nothing to list
        leaves the comments empty, and a page with none alone."""
        old: str = f"# Mills\n\nIntro.\n\n{START}\n* [Gone](gone.md)\n{END}\n"
        text: str
        problem: str
        text, problem = self.contents("tools/mills/README.md", old)
        self.assertEqual(problem, "")
        self.assertIn(f"{START}\n\n* [Deep](deep/README.md) (1 page)\n", text)
        self.assertTrue(text.startswith("# Mills\n\nIntro.\n\n"))
        self.assertEqual(self.contents("tools/mills/README.md", text)[0], text)
        empty: Path = self.write("empty/README.md", "# Empty\n")
        self.assertEqual(
            doc_contents.with_contents(empty, "# Empty\n", ENABLED),
            ("# Empty\n", ""),
        )
        self.assertEqual(
            doc_contents.with_contents(
                empty, f"# E\n{START}\n* [X](x.md)\n{END}\n"
            ),
            (f"# E\n{START}\n{mark([])}\n{END}\n", ""),
        )

    def test_not_enabled(self) -> None:
        """Without `[contents]` no list is added; one there is kept
        up to date (`T.d~3` #u97)."""
        readme: Path = self.top / "README.md"
        self.assertEqual(
            doc_contents.with_contents(readme, "# Top\n"), ("# Top\n", "")
        )
        text: str = doc_contents.with_contents(
            readme, f"# Top\n{START}\n{END}\n", NO_CONTENTS
        )[0]
        self.assertIn("* [A](a.md)\n* [B](b.md)\n", text)

    def test_missing_only(self) -> None:
        """What the page links to itself is left out, its list not
        counted; all linked, no list (an old one emptied)."""
        readme: Path = self.top / "README.md"
        text: str = "# Top\n\nSee [a](./a.md#part).\n"
        listed: str = doc_contents.with_contents(readme, text, MISSING)[0]
        self.assertNotIn("* [A](a.md)", listed)
        self.assertIn("* [B](b.md)", listed)
        self.assertIn("* [Tools](tools/README.md)", listed)
        self.assertEqual(
            doc_contents.with_contents(readme, listed, MISSING), (listed, "")
        )
        rest: str = "[b](b.md) [tools](tools/)\n"
        self.assertEqual(
            doc_contents.with_contents(readme, text + rest, MISSING),
            (text + rest, ""),
        )
        self.assertIn(
            f"{START}\n{mark([])}\n{END}",
            doc_contents.with_contents(readme, listed + rest, MISSING)[0],
        )

    def test_linked(self) -> None:
        """Links seen: over a line's end, defined apart, escaped; not
        images, code, comments or other sites."""
        page: Path = self.top / "README.md"
        seen: dict[str, str] = {
            "[over\nlines](a.md)": "a.md",
            "[a][x]\n\n[x]: a.md\n": "a.md",
            "[a](a%2Emd?x=1)": "a.md",
            "[t](tools)": "tools/README.md",
            "[up](../a.md)": "../a.md",
        }
        text: str
        name: str
        for text, name in seen.items():
            self.assertEqual(
                doc_contents.linked(page, text),
                {(self.top / name).resolve()},
                text,
            )
        for text in (
            "![a](a.md)",
            "`[a](a.md)`",
            "```\n[a](a.md)\n```\n",
            "<!-- [a]\n(a.md) [a](a.md) -->",
            "[a](https://example.com/a.md)",
            "[a](#part)",
            f"{START}\n* [A](a.md)\n{END}\n",
        ):
            self.assertEqual(doc_contents.linked(page, text), set(), text)

    def test_front_page(self) -> None:
        """A page elsewhere lists a directory's children, its links
        from where it is (#u87)."""
        front: Path = self.write("pkg/README.md", "# Front\n")
        self.write("pkg/guide/README.md", "# Guide\n")
        self.write("pkg/guide/a.md", "# A\n")
        self.write("pkg/guide/b.md", "# B\n")
        text: str = doc_contents.with_contents(
            front,
            "# Front\n\n[a](guide/a.md)\n",
            MISSING,
            self.top / "pkg/guide",
        )[0]
        self.assertIn("* [B](guide/b.md)\n", text)
        self.assertNotIn("* [A]", text)

    def test_fingerprint(self) -> None:
        """A fingerprinted list edited in any way is refused; one
        made again is not (#c80a)."""
        text: str = self.contents("README.md", "# Top\n")[0]
        self.assertEqual(self.contents("README.md", text), (text, ""))
        self.write("a.md", "# A, retitled\n")
        self.assertEqual(self.contents("README.md", text)[1], "")
        edited: str = text.replace("* [A](a.md)", "* [Ay](a.md)")
        self.assertIn(
            "no longer matches its fingerprint",
            self.contents("README.md", edited)[1],
        )

    def test_sizes(self) -> None:
        """A count of 0 is left out; nothing at all shows nothing."""
        self.write("bare/README.md", "# Bare\n")
        self.write("outer/README.md", "# Outer\n")
        self.write("outer/inner/README.md", "# Inner\n")
        self.assertEqual(doc_contents.size(self.top / "bare"), "")
        self.assertEqual(doc_contents.size(self.top / "outer"), "(1 section)")
        text: str = self.contents("README.md", "# Top\n")[0]
        self.assertIn("* [Bare](bare/README.md)\n", text)
        self.assertIn("* [Outer](outer/README.md) (1 section)\n", text)
        self.assertEqual(self.contents("README.md", text), (text, ""))

    def test_refused(self) -> None:
        """A list edited by hand, or broken comments, is refused."""
        cases: dict[str, str] = {
            f"# T\n{START}\n* [A](a.md) is good\n{END}\n": "edited by hand",
            f"# T\n{START}\nA note.\n{END}\n": "edited by hand",
            f"# T\n{START}\n": "not one pair",
            f"# T\n{END}\n{START}\n": "not one pair",
            f"# T\n{START}\n{END}\n{START}\n{END}\n": "not one pair",
        }
        old: str
        why: str
        for old, why in cases.items():
            text: str
            problem: str
            text, problem = self.contents("README.md", old)
            self.assertIn(why, problem, old)
            self.assertEqual(text, old)


if __name__ == "__main__":
    unittest.main()
