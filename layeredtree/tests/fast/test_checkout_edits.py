"""Shipped files editable in a git checkout, on the clone's own side
(`T.ge~4` #o66a, #o68a)."""

import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import application, clone, identity, page_locks
from layeredtree.overrides import override


class CheckoutEditsTest(unittest.TestCase):
    """A scratch checkout with two parts, each shipping a guide."""

    @override
    def setUp(self) -> None:
        """The checkout (`.git/`, `.clone.toml` for `layeredtree`), its
        two guides, the application's identity pointing at it, and
        checkout edits allowed (the suites turn them off)."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        (self.top / ".git").mkdir()
        (self.top / clone.CLONE_FILE).write_text(
            'side = "layeredtree"\nport = 8766\n', encoding="utf-8"
        )
        self.ours: Path = self.top / "layeredtree" / "guide" / "page.md"
        self.theirs: Path = self.top / "easycadcam" / "guide" / "page.md"
        page: Path
        for page in (self.ours, self.theirs):
            page.parent.mkdir(parents=True)
            page.write_text("# Page\n", encoding="utf-8")

        # The application ships both guides, from the checkout.
        shipped: identity.Identity = dataclasses.replace(
            identity.current(),
            project=self.top,
            shipped=(
                identity.Shipped("ours", self.ours.parent),
                identity.Shipped("theirs", self.theirs.parent),
            ),
        )
        self.enterContext(
            mock.patch.object(identity, "current", return_value=shipped)
        )
        clone.allow_checkout_edits(True)
        self.addCleanup(clone.allow_checkout_edits, False)

    def test_own_side(self) -> None:
        """This clone's side may be changed; the other side's not."""
        self.assertTrue(clone.editable_in_checkout(self.ours, self.top))
        self.assertFalse(clone.editable_in_checkout(self.theirs, self.top))

    def test_no_clone_file(self) -> None:
        """A checkout of one part: all of it may be changed."""
        (self.top / clone.CLONE_FILE).unlink()
        self.assertTrue(clone.editable_in_checkout(self.theirs, self.top))

    def test_bad_clone_file(self) -> None:
        """A clone file that can not be read allows nothing."""
        (self.top / clone.CLONE_FILE).write_text("side = 3\n")
        self.assertFalse(clone.editable_in_checkout(self.ours, self.top))

    def test_installed(self) -> None:
        """No `.git`: an installed package, read only."""
        (self.top / ".git").rmdir()
        self.assertFalse(clone.editable_in_checkout(self.ours, self.top))

    def test_outside(self) -> None:
        """A file outside the checkout is not its to allow, even with
        no clone file."""
        (self.top / clone.CLONE_FILE).unlink()
        self.assertFalse(clone.editable_in_checkout(self.top.parent, self.top))

    def test_turned_off(self) -> None:
        """The test suites' switch keeps everything read only."""
        clone.allow_checkout_edits(False)
        self.assertFalse(clone.editable_in_checkout(self.ours, self.top))

    def test_read_only(self) -> None:
        """The application's hook: ours editable, theirs read only."""
        hooks: application.Application = application.Application()
        self.assertEqual(hooks.read_only(self.ours), "")
        self.assertIn("Read only", hooks.read_only(self.theirs))

    def test_page_lock(self) -> None:
        """A page's [Edit]: greyed only on the other side."""
        with mock.patch.object(
            application, "current", return_value=application.Application()
        ):
            self.assertEqual(page_locks.page_lock(self.ours), "")
            self.assertIn("Read only", page_locks.page_lock(self.theirs))


if __name__ == "__main__":
    unittest.main()
