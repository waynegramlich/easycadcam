"""[Add Tree] in the base (`T.t~5` #S11, #q04): an empty tree made,
named, shown first; no units in an application without them."""

import unittest
from pathlib import Path

from layeredtree.gui import window
from layeredtree.gui.app import App
from layeredtree.overrides import override
from tests import qt_app
from tests.qt_app import TREE_FILE, example_window


class NewTreeTest(unittest.TestCase):
    """`App.new_shop()` and its dialog, on the example."""

    @override
    def setUp(self) -> None:
        """The example's window, its settings in its scratch home."""
        place: Path
        place, self.top = example_window(self)
        self.model: App = self.top.model
        self.model.workspace = (
            place.parent / "home" / "workspaces" / "default.toml"
        )

    def test_dialog_makes_a_tree(self) -> None:
        """[Add Tree]'s dialog has no units; [Add Tree] makes the tree,
        its root file naming it, shown first; [Undo] takes it away."""
        dialog: window.AddShopDialog = window.AddShopDialog(
            self.top, self.model
        )
        self.addCleanup(dialog.close)
        self.assertEqual(self.model.UNITS_CHOICES, ())
        self.assertFalse(dialog.units.isVisibleTo(dialog))
        dialog.name.setText("garden")
        self.assertEqual(dialog.copy_button.text(), "Add Tree")
        self.assertIn("Makes a new, empty shop", dialog.target.text())
        dialog.copy_button.click()
        qt_app.process_events()

        # Made and shown first, its root file naming it.
        made: Path = self.model.shops_place() / "garden" / TREE_FILE
        self.assertEqual(self.model.shop, made)
        self.assertEqual(
            made.read_text(encoding="utf-8"),
            'format = "1.0"\nname = "garden"\n',
        )
        self.assertEqual(self.model.shop_title, "garden")
        self.assertEqual(
            sorted(p.name for p in made.parent.iterdir()), [TREE_FILE]
        )

        # [Undo] takes it away.
        self.model.history.undo()
        self.assertFalse(made.parent.exists())

    def test_refused(self) -> None:
        """A used place is refused; units are ignored without
        choices."""
        made: Path = self.model.new_shop("garden", "cm")
        self.assertNotIn("units", made.read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            self.model.new_shop("garden", "")

    def test_units_checked(self) -> None:
        """An application with units: the first is the default, any
        other refused."""

        # Class `Measured`:
        # Only its units differ; the shop model's actions stay the
        # base's refusals.
        class Measured(App):  # pylint: disable=abstract-method
            """An `App` with units."""

            UNITS_CHOICES = ("in", "mm")

        model: App = Measured(self.model.shop, None)
        model.workspace = self.model.workspace
        with self.assertRaises(ValueError):
            model.new_shop("garden", "cm")
        self.assertTrue(model.new_shop("garden", "").is_file())


if __name__ == "__main__":
    unittest.main()
