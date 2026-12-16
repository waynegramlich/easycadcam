"""Tests of `easycadcam.bootstrap`: `layeredtree` found, beside the
part, or unpacked from a wheel (`T.pr~6` #s89b, #s98)."""

import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any
from unittest import mock

from layeredtree.overrides import override

from easycadcam import bootstrap


# Function `make_wheel()`:
def make_wheel(path: Path, text: str = "") -> bytes:
    """Write a wheel holding a `layeredtree` package.

    Arguments:
    * `path` (`Path`): The wheel's file.
    * `text` (`str`): Its `__init__.py`'s text.

    Returns:
    * (`bytes`): The wheel's bytes.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as wheel:
        wheel.writestr("layeredtree/__init__.py", text)
    return path.read_bytes()


class BootstrapTest(unittest.TestCase):
    """Each way `layeredtree` is found, in a scratch directory."""

    @override
    def setUp(self) -> None:
        """A scratch part with no `layeredtree` beside it, a scratch
        cache, nothing importable, and `sys.path` restored after."""
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        self.package: Path = self.top / "checkout" / "part" / "easycadcam"
        (self.package / "data").mkdir(parents=True)
        self.pins: Path = self.package / "data" / "pins.toml"
        self.pins.write_text("[pdfplumber]\n", encoding="utf-8")
        self.unpacked: Path = self.top / "cache" / "layeredtree"
        self.asked: list[str] = []
        patches: list[Any] = [
            mock.patch.object(bootstrap, "PACKAGE", self.package),
            mock.patch.object(bootstrap, "PART", self.package.parent),
            mock.patch.object(
                bootstrap, "CHECKOUT", self.package.parent.parent
            ),
            mock.patch.object(bootstrap, "UNPACKED", self.unpacked),
            mock.patch("importlib.util.find_spec", return_value=None),
            mock.patch.object(sys, "path", list(sys.path)),
            mock.patch.dict(os.environ),
        ]
        patch: Any
        for patch in patches:
            self.enterContext(patch)
        os.environ.pop(bootstrap.WHEELS, None)

    def test_importable(self) -> None:
        """Already importable: nothing changes."""
        before: list[str] = list(sys.path)
        with mock.patch("importlib.util.find_spec", return_value=object()):
            bootstrap.find()
        self.assertEqual(sys.path, before)

    def test_sibling(self) -> None:
        """`layeredtree/` beside the part: the checkout goes last on the
        path."""
        sibling: Path = self.top / "checkout" / "layeredtree"
        sibling.mkdir()
        (sibling / "__init__.py").write_text("", encoding="utf-8")
        bootstrap.find()
        self.assertEqual(sys.path[-1], str(self.top / "checkout"))

    def test_sibling_not_a_package(self) -> None:
        """A `layeredtree/` beside the part with no `__init__.py` is no
        package: not used."""
        (self.top / "checkout" / "layeredtree").mkdir()
        with self.assertRaises(SystemExit):
            bootstrap.find()

    def test_wheels_directory(self) -> None:
        """A directory of wheels: the newest unpacked, and on the
        path; unpacked again only when another wheel is used."""
        wheels: Path = self.top / "wheels"
        make_wheel(wheels / "layeredtree-0.1.0-py3-none-any.whl", "old = 1")
        make_wheel(wheels / "layeredtree-0.2.0-py3-none-any.whl", "new = 1")
        os.environ[bootstrap.WHEELS] = str(wheels)
        bootstrap.find()
        self.assertEqual(sys.path[-1], str(self.unpacked))
        init: Path = self.unpacked / "layeredtree" / "__init__.py"
        self.assertEqual(init.read_text(encoding="utf-8"), "new = 1")
        newest: Path = wheels / "layeredtree-0.2.0-py3-none-any.whl"
        self.assertEqual(
            (self.unpacked / bootstrap.STAMP).read_text(encoding="utf-8"),
            f"{newest.name} {hashlib.sha256(newest.read_bytes()).hexdigest()}",
        )

        # The same wheel: left as it is.
        init.write_text("kept", encoding="utf-8")
        bootstrap.find()
        self.assertEqual(init.read_text(encoding="utf-8"), "kept")

        # A wheel of the same name, built anew: unpacked again
        # (`T.pr~6` #S6, the daily check's wheel).
        make_wheel(newest, "rebuilt = 1")
        bootstrap.find()
        self.assertEqual(init.read_text(encoding="utf-8"), "rebuilt = 1")

        # Another wheel: unpacked afresh, nothing of the old left.
        (wheels / "layeredtree-0.2.0-py3-none-any.whl").unlink()
        (self.unpacked / "stray.txt").write_text("x", encoding="utf-8")
        bootstrap.find()
        self.assertEqual(init.read_text(encoding="utf-8"), "old = 1")
        self.assertFalse((self.unpacked / "stray.txt").exists())
        self.assertFalse(self.unpacked.with_name("layeredtree.new").exists())

    def test_half_unpacked(self) -> None:
        """A fresh directory left by a run that stopped is replaced."""
        wheels: Path = self.top / "wheels"
        make_wheel(wheels / "layeredtree-0.1.0-py3-none-any.whl")
        left: Path = self.unpacked.with_name("layeredtree.new")
        (left / "sub").mkdir(parents=True)
        (left / "sub" / "old.txt").write_text("x", encoding="utf-8")
        os.environ[bootstrap.WHEELS] = str(wheels)
        bootstrap.find()
        self.assertTrue((self.unpacked / "layeredtree").is_dir())
        self.assertFalse(left.exists())

    def test_empty_wheels_directory(self) -> None:
        """A directory with no wheel stops the program, saying so."""
        os.environ[bootstrap.WHEELS] = str(self.top)
        with self.assertRaises(SystemExit) as stopped:
            bootstrap.find()
        self.assertIn("holds no layeredtree wheel", str(stopped.exception))
        self.assertIn("not beside", str(stopped.exception))

    def test_bad_wheel(self) -> None:
        """A wheel that is no zip stops the program."""
        wheels: Path = self.top / "wheels"
        wheels.mkdir()
        (wheels / "layeredtree-0.1.0-py3-none-any.whl").write_text("x")
        os.environ[bootstrap.WHEELS] = str(wheels)
        with self.assertRaises(SystemExit):
            bootstrap.find()

    def test_nothing_pinned(self) -> None:
        """No pinned release: the program stops, naming the file."""
        with self.assertRaises(SystemExit) as stopped:
            bootstrap.find()
        self.assertIn("no release is pinned", str(stopped.exception))
        self.assertIn(str(self.pins), str(stopped.exception))

    def test_pinned(self) -> None:
        """The pinned release and its digests, from `[layeredtree]`."""
        self.assertEqual(bootstrap.pinned(), ("", []))
        self.pins.write_text(
            '[layeredtree]\n"layeredtree == 1.2.3" = ["aa", "bb"]\n',
            encoding="utf-8",
        )
        self.assertEqual(bootstrap.pinned(), ("1.2.3", ["aa", "bb"]))
        self.pins.write_text(
            '[layeredtree]\n"layeredtree>=1" = []\n', encoding="utf-8"
        )
        self.assertEqual(bootstrap.pinned(), ("", []))
        self.pins.write_text(
            '[layeredtree]\n"other==1" = []\n', encoding="utf-8"
        )
        self.assertEqual(bootstrap.pinned(), ("", []))
        self.pins.write_text(
            '[layeredtree]\n"layeredtree" = ["aa"]\n', encoding="utf-8"
        )
        self.assertEqual(bootstrap.pinned(), ("", []))

    def answers(self, data: bytes, entries: list[object]) -> Any:
        """Return a stand-in for `urlopen()`: PyPI's description of the
        release, then the wheel's bytes.

        Arguments:
        * `data` (`bytes`): The wheel.
        * `entries` (`list[object]`): The release's `urls`.

        Returns:
        * (`Any`): The stand-in, recording the URLs asked for.
        """
        self.asked.clear()

        def urlopen(url: str, **_: object) -> io.BytesIO:
            """Answer as PyPI would."""
            self.asked.append(url)
            if url.endswith("/json"):
                return io.BytesIO(json.dumps({"urls": entries}).encode())
            return io.BytesIO(data)

        return urlopen

    def test_fetched(self) -> None:
        """The pinned release's wheel fetched from PyPI, checked by its
        digest, unpacked; kept for the next time."""
        data: bytes = make_wheel(self.top / "built.whl", "fetched = 1")
        digest: str = hashlib.sha256(data).hexdigest()
        self.pins.write_text(
            f'[layeredtree]\n"layeredtree==1.2.3" = ["{digest}"]\n',
            encoding="utf-8",
        )
        entries: list[object] = [
            "junk",
            {"filename": "layeredtree-1.2.3.tar.gz", "url": "u/sdist"},
            {"filename": "layeredtree-1.2.3-py3-none-any.whl", "url": "u/w"},
        ]
        with mock.patch(
            "urllib.request.urlopen",
            self.answers(data, entries),
        ):
            bootstrap.find()
        self.assertEqual(
            self.asked,
            ["https://pypi.org/pypi/layeredtree/1.2.3/json", "u/w"],
        )
        init: Path = self.unpacked / "layeredtree" / "__init__.py"
        self.assertEqual(init.read_text(encoding="utf-8"), "fetched = 1")
        kept: Path = self.top / "cache" / "layeredtree-1.2.3-py3-none-any.whl"
        self.assertEqual(kept.read_bytes(), data)

        # Kept: only the description is asked for again.
        with mock.patch("urllib.request.urlopen", self.answers(b"", entries)):
            bootstrap.find()
        self.assertEqual(len(self.asked), 1)

    def test_wrong_digest(self) -> None:
        """A wheel whose digest is not pinned is refused, not kept."""
        data: bytes = make_wheel(self.top / "built.whl")
        self.pins.write_text(
            '[layeredtree]\n"layeredtree==1.2.3" = ["00"]\n',
            encoding="utf-8",
        )
        entries: list[object] = [
            {"filename": "layeredtree-1.2.3-py3-none-any.whl", "url": "u/w"}
        ]
        with (
            mock.patch(
                "urllib.request.urlopen",
                self.answers(data, entries),
            ),
            self.assertRaises(SystemExit) as stopped,
        ):
            bootstrap.find()
        self.assertIn("digest is not pinned", str(stopped.exception))
        self.assertFalse((self.top / "cache").exists())

    def test_no_wheel_on_pypi(self) -> None:
        """A release with no wheel stops the program, saying so."""
        self.pins.write_text(
            '[layeredtree]\n"layeredtree==1.2.3" = ["00"]\n',
            encoding="utf-8",
        )
        with (
            mock.patch("urllib.request.urlopen", self.answers(b"", [])),
            self.assertRaises(SystemExit) as stopped,
        ):
            bootstrap.find()
        self.assertIn("PyPI has no wheel", str(stopped.exception))


if __name__ == "__main__":
    unittest.main()
