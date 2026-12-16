"""`easycadcam`'s files editable in its own git checkout (`T.ge~4`
#o66a, #o68a): its read only rule asks the checkout first."""

# The scratch checkout is set up as in `layeredtree`'s own test of
# the rule: the two parts' tests can not share code (each stands
# alone when the packages split).
# pylint: disable=duplicate-code

import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import clone, identity
from layeredtree.overrides import override

from easycadcam.program import application, shops


class CheckoutEditsTest(unittest.TestCase):
    """A scratch checkout whose clone edits `easycadcam`."""

    @override
    def setUp(self) -> None:
        """The checkout, its two parts' files, the identity pointing
        at it, every file the package's (read only by
        `shops.is_read_only()`), and checkout edits allowed."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        (self.top / ".git").mkdir()
        (self.top / clone.CLONE_FILE).write_text(
            'side = "easycadcam"\nport = 8767\n', encoding="utf-8"
        )
        self.ours: Path = self.top / "easycadcam" / "page.md"
        self.theirs: Path = self.top / "layeredtree" / "page.md"
        self.enterContext(
            mock.patch.object(
                identity,
                "current",
                return_value=dataclasses.replace(
                    identity.current(), project=self.top
                ),
            )
        )
        self.enterContext(
            mock.patch.object(shops, "is_read_only", return_value=True)
        )
        clone.allow_checkout_edits(True)
        self.addCleanup(clone.allow_checkout_edits, False)

    def test_own_side(self) -> None:
        """Its own side may be changed; the other side stays read
        only."""
        hooks: application.EasycadcamApplication = (
            application.EasycadcamApplication()
        )
        self.assertEqual(hooks.read_only(self.ours), "")
        self.assertIn("Read only", hooks.read_only(self.theirs))

    def test_no_push(self) -> None:
        """A checkout whose `git push` goes nowhere is read only, its
        own side too (`T.ge~4` #o71)."""
        hooks: application.EasycadcamApplication = (
            application.EasycadcamApplication()
        )
        with mock.patch.object(
            application, "path_lock", return_value="Read only: no_push"
        ):
            self.assertEqual(hooks.read_only(self.ours), "Read only: no_push")

    def test_turned_off(self) -> None:
        """With checkout edits off, the package is read only."""
        clone.allow_checkout_edits(False)
        hooks: application.EasycadcamApplication = (
            application.EasycadcamApplication()
        )
        self.assertIn("Read only", hooks.read_only(self.ours))


if __name__ == "__main__":
    unittest.main()
