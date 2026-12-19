"""Tests for `layeredtree.nags`: what a collection's owner is told is
missing (`T.d~3` #u93-#u99)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import application, check_layers, identity
from layeredtree.application import tree_flavor
from layeredtree.issues import Checker
from layeredtree.layers import Flavor, Layer, Mode
from layeredtree.nags import contents_nags
from layeredtree.overlay.checks import Severity
from layeredtree.overrides import override
from tests.scratch_dir import ScratchDirTest

EVERY: str = """\
[contents]
enable = true
nag_unlinked = true
nag_missing_readme = true
nag_stub = true
"""


class NagsTest(ScratchDirTest):
    """A scratch collection with a gap of each kind."""

    @override
    def setUp(self) -> None:
        """A page linked, one not, a stub, a directory with no page."""
        super().setUp()
        self.write("SCHEMA.toml", EVERY)
        self.write("README.md", "# Top\n\nSee [a](a.md), [c](c/d/e.md).\n")
        self.write("a.md", "# A\n\nText.\n")
        self.write("b.md", "# B\n")
        self.write("c/d/README.md", "# D\n\nText, [e](e.md).\n")
        self.write("c/d/e.md", "# E\n\nText.\n")
        self.write("empty/x.txt", "x")
        self.write("SUMMARY.md", "# Summary\n")
        self.layer: Layer = Layer(
            "top", self.top, tree_flavor(), Mode.READ_WRITE
        )

    def found(self) -> list[tuple[str, str]]:
        """Return each nag's node and its text's start."""
        return [
            (each.path.as_posix(), each.text.split(":")[0])
            for each in contents_nags(self.layer)
        ]

    def test_every(self) -> None:
        """Each gap once, on the page (or directory) to mend."""
        self.assertEqual(
            self.found(),
            [
                ("README.md", "Not linked"),
                ("c", "No page"),
                ("b.md", "Nothing written yet"),
            ],
        )
        self.assertIn("`b.md`", contents_nags(self.layer)[0].text)
        self.assertTrue(
            all(
                each.nag and each.severity == Severity.OTHER
                for each in contents_nags(self.layer)
            )
        )

    def test_each_alone(self) -> None:
        """Each key asks for its own; not enabled, none."""
        key: str
        why: str
        for key, why in (
            ("nag_unlinked", "Not linked"),
            ("nag_missing_readme", "No page"),
            ("nag_stub", "Nothing written yet"),
        ):
            self.write("SCHEMA.toml", f"[contents]\nenable=true\n{key}=true\n")
            self.assertEqual([text for _, text in self.found()], [why])
        self.write("SCHEMA.toml", EVERY.replace("enable = true", ""))
        self.assertEqual(self.found(), [])

    def test_top_without_page(self) -> None:
        """The collection's own page counts too."""
        (self.top / "README.md").unlink()
        self.assertIn((".", "No page"), self.found())

    def test_deeper_ignored(self) -> None:
        """A `[contents]` further down is said to do nothing."""
        self.write("c/d/SCHEMA.toml", "[contents]\nenable = false\n")
        self.assertIn(
            ("c/d", "`[contents]` in its `SCHEMA.toml` is ignored"),
            self.found(),
        )
        self.write("SCHEMA.toml", 'label = "x"\n')
        self.assertEqual(self.found(), [])

    def test_command(self) -> None:
        """`check_sources` prints them too; none is Important."""
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertEqual(check_layers.main([str(self.top)]), 0)
        self.assertIn("b.md: Other: Nothing written yet", printed.getvalue())

    def test_only_who_can_edit(self) -> None:
        """None in a collection that may not be changed, nor in
        notes (#u94)."""
        with mock.patch.object(
            application.current(), "read_only", return_value="Read only"
        ):
            self.assertEqual(self.found(), [])
        self.layer = Layer("top", self.top, Flavor.NOTES, Mode.READ_WRITE)
        self.assertEqual(self.found(), [])

    def test_shipped_guide(self) -> None:
        """Our own guides, installed, nag nobody."""
        shipped: identity.Shipped
        for shipped in identity.current().shipped:
            with mock.patch(
                "layeredtree.application.editable_in_checkout",
                return_value=False,
            ):
                self.assertEqual(
                    contents_nags(
                        Layer(
                            "guide",
                            shipped.path,
                            tree_flavor(),
                            Mode.READ_ONLY,
                        )
                    ),
                    [],
                )

    def test_checked_again(self) -> None:
        """A layer checked once (shipped) is nagged of afresh at
        each run, as its pages are written."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        home: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        shipped: Layer = Layer("top", self.top, tree_flavor(), Mode.READ_ONLY)
        checker: Checker = Checker(home, ())
        checker.run([shipped])
        before: int = sum(each.nag for each in checker.last)
        self.write("b.md", "# B\n\nText.\n")
        checker.run([shipped])
        self.assertEqual(sum(each.nag for each in checker.last), before - 1)


if __name__ == "__main__":
    unittest.main()
