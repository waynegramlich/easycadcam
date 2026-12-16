"""Tests of `layeredtree.gui.app`."""

import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import identity
from layeredtree.gui import app


class FindShopTest(unittest.TestCase):
    """Tests of `shop_name()` and `design_name()`."""

    def test_names(self) -> None:
        """A shop's `name`, else its directory; a design's file name."""
        with tempfile.TemporaryDirectory() as temporary:
            shop: Path = Path(temporary) / "garage" / "shop.toml"
            shop.parent.mkdir()
            shop.write_text('name = "  Home shop "\n')
            self.assertEqual(app.shop_name(shop), "Home shop")
            shop.write_text("units = 'in'\n")
            self.assertEqual(app.shop_name(shop), "garage")
            self.assertEqual(app.design_name(Path("x/plate.py")), "plate")
            self.assertEqual(app.design_name(shop.parent), "garage")


class VersionControlTest(unittest.TestCase):
    """Tests of `in_repository()` and `version_control_hint()`."""

    def test_hints(self) -> None:
        """No hint in a repository; otherwise what to install or run."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            with mock.patch("shutil.which", return_value=None):
                self.assertIn(
                    "install git or hg", app.version_control_hint(top)
                )
            with mock.patch("shutil.which", return_value="/usr/bin/hg"):
                self.assertIn("`git init`", app.version_control_hint(top))
            (top / ".hg").mkdir()
            (top / "shop").mkdir()
            self.assertTrue(app.in_repository(top / "shop"))
            self.assertEqual(app.version_control_hint(top / "shop"), "")

    def test_shipped(self) -> None:
        """A tree shipped with the program (the example, installed or
        a zipapp's copy, `T.pr~6` #S6) gets no hint: it is not the
        user's to keep."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "example" / "tree").mkdir(parents=True)
            shipped: identity.Shipped = identity.Shipped(
                "example_tree", top / "example"
            )
            with mock.patch("shutil.which", return_value="/usr/bin/git"):
                self.assertIn("`git init`", app.version_control_hint(top))
                with mock.patch.object(
                    identity,
                    "current",
                    return_value=dataclasses.replace(
                        identity.current(), shipped=(shipped,)
                    ),
                ):
                    self.assertEqual(
                        app.version_control_hint(top / "example" / "tree"),
                        "",
                    )
                    self.assertIn("`git init`", app.version_control_hint(top))


class AppTest(unittest.TestCase):
    """Tests of `App`."""

    def test_listeners_and_messages(self) -> None:
        """Every listener hears every change, until it is forgotten."""
        model: app.App = app.App(None, None)
        heard: list[int] = []

        def redraw() -> None:
            heard.append(len(model.messages))

        model.listen(redraw)
        model.say("one\n  two")
        self.assertEqual(model.latest(), app.Message("one two", False))
        model.forget(redraw)
        model.say("three")
        self.assertEqual(heard, [2])

    def test_machines(self) -> None:
        """[Stop All] with any machine; closing refused while one runs."""
        model: app.App = app.App(None, None)
        self.assertFalse(model.any_running())
        model.start_machine("shop mill")
        self.assertTrue(model.any_running())
        self.assertEqual(
            model.close_refusal({"shop mill"}), "Stop the shop mill first"
        )
        self.assertEqual(model.close_refusal({"router"}), "")
        model.start_machine("router")
        self.assertTrue(model.any_running())
        model.stop_all()
        self.assertFalse(model.any_running())
        self.assertEqual(model.close_refusal({"shop mill"}), "")


class CopyShopTest(unittest.TestCase):
    """[Copy Shop]: where a copy may go, and the copy (#709, #710)."""

    def test_problems(self) -> None:
        """Names and places refused, and one allowed."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "full").mkdir()
            (top / "full" / "x").write_text("")
            (top / "file").write_text("")
            (top / "empty").mkdir()
            self.assertIn("name", app.copy_problem(str(top), ""))
            self.assertIn("letters", app.copy_problem(str(top), "a/b"))
            self.assertIn("directory", app.copy_problem("", "mine"))
            self.assertIn("not empty", app.copy_problem(str(top), "full"))
            self.assertIn("a file", app.copy_problem(str(top), "file"))
            self.assertIn(
                "not a directory", app.copy_problem(str(top / "file"), "a")
            )
            self.assertEqual(app.copy_problem(str(top), "empty"), "")
            self.assertIn("start or end", app.copy_problem(str(top), "_a"))
            self.assertIn("taken", app.copy_problem(str(top), "Empty"))
            self.assertEqual(app.copy_problem(str(top / "new"), "mine"), "")


if __name__ == "__main__":
    unittest.main()
