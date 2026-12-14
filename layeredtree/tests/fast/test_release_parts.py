"""The release dry run's parts that need no build (`T.t~5` #S7):
setting the version, reading a wheel and an sdist, comparing a
package's files with the commit's.  The whole dry run is tested by
`easycadcam`'s release group."""

import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from layeredtree import release
from layeredtree.overrides import override

# `pyproject.toml`, read: the version from a module's `__version__`.
PROJECT: dict[str, object] = {
    "tool": {
        "setuptools": {
            "dynamic": {"version": {"attr": "pkg.version.__version__"}}
        }
    }
}


class ReleasePartsTest(unittest.TestCase):
    """Each against a scratch repository."""

    @override
    def setUp(self) -> None:
        """A scratch repository with `pkg/version.py`."""
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.top / "pkg").mkdir()
        self.version: Path = self.top / "pkg" / "version.py"
        self.version.write_text(
            '"""The version."""\n\n__version__: str = "0.0.0"\n',
            encoding="utf-8",
        )

    def test_set_version(self) -> None:
        """The version written into its module; a version read from
        anything but `__version__`, or a module without one, refused."""
        release.set_version(self.top, PROJECT, "1.2.3")
        self.assertIn('__version__: str = "1.2.3"', self.version.read_text())
        other: dict[str, object] = {
            "tool": {
                "setuptools": {
                    "dynamic": {"version": {"attr": "pkg.version.VERSION"}}
                }
            }
        }
        with self.assertRaisesRegex(ValueError, "VERSION"):
            release.set_version(self.top, other, "1.2.4")
        self.version.write_text("# none\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no `__version__`"):
            release.set_version(self.top, PROJECT, "1.2.5")

    def test_wheel_and_sdist(self) -> None:
        """A wheel's files and its `METADATA`; an sdist's files from
        its top, directories left out."""
        wheel: Path = self.top / "pkg.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr("pkg/", "")
            archive.writestr("pkg/version.py", "x = 1\n")
            archive.writestr("pkg-1.dist-info/METADATA", "Name: pkg\n")
        files, metadata = release.wheel_files(wheel)
        self.assertEqual(
            sorted(files), ["pkg-1.dist-info/METADATA", "pkg/version.py"]
        )
        self.assertEqual(metadata, "Name: pkg\n")
        sdist: Path = self.top / "pkg.tar.gz"
        with tarfile.open(sdist, "w:gz") as archive:
            data: bytes = b"x = 1\n"
            entry: tarfile.TarInfo = tarfile.TarInfo("pkg-1/pkg/version.py")
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
            folder: tarfile.TarInfo = tarfile.TarInfo("pkg-1/pkg")
            folder.type = tarfile.DIRTYPE
            archive.addfile(folder)
        self.assertEqual(release.sdist_files(sdist), {"pkg/version.py": data})

    def test_different_files(self) -> None:
        """A packaged file as the commit has it: no problem; changed or
        added: one each; the build's own files passed over."""
        same: bytes = self.version.read_bytes()
        problems: list[str] = release.different_files(
            self.top,
            {
                "pkg/version.py": same,
                "pkg/other.py": b"y = 2\n",
                "pkg-1.dist-info/RECORD": b"r\n",
            },
            "wheel",
        )
        self.assertEqual(problems, ["the wheel adds `pkg/other.py`"])
        changed: list[str] = release.different_files(
            self.top, {"pkg/version.py": b"z\n"}, "sdist"
        )
        self.assertEqual(changed, ["the sdist changes `pkg/version.py`"])


if __name__ == "__main__":
    unittest.main()
