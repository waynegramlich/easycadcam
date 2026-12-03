"""Tests of `pyproject.toml`: the package PyPI is given (`T.d~8`
#D13)."""

import tomllib
import unittest
from pathlib import Path

# The repository's top.
TOP: Path = Path(__file__).resolve().parent.parent.parent


def places(root: Path, prefix: tuple[str, ...]) -> list[str]:
    """Return a directory and those in it, as package names.

    Arguments:
    * `root` (`Path`): The directory.
    * `prefix` (`tuple[str, ...]`): The package name it has.

    Returns:
    * (`list[str]`): the names; caches and hidden ones left out, and
      those whose names are no package's (a shop item's directory,
      `T.d~8` #L1, may start with a digit): their files ship as the
      data of the package above.
    """
    return [
        ".".join((*prefix, *place.relative_to(root).parts))
        for place in (root, *root.rglob("*"))
        if place.is_dir()
        and "__pycache__" not in place.parts
        and not any(
            part.startswith(".") for part in place.relative_to(root).parts
        )
        and all(part.isidentifier() for part in place.relative_to(root).parts)
    ]


class PackagesTest(unittest.TestCase):
    """Every code package is listed, and `docs/` ships inside."""

    def test_every_package_listed(self) -> None:
        """The listed packages are every directory of `scraftcam/`,
        and of the top-level `docs/` as `scraftcam.docs`, so that the
        build gives no warnings (#d02b)."""
        project: dict[str, object] = tomllib.loads(
            (TOP / "pyproject.toml").read_text(encoding="utf-8")
        )
        tool: object = project["tool"]
        assert isinstance(tool, dict)
        setup: dict[str, object] = tool["setuptools"]
        found: list[str] = [
            *places(TOP / "scraftcam", ("scraftcam",)),
            *places(TOP / "docs", ("scraftcam", "docs")),
        ]
        self.assertEqual(setup["packages"], sorted(found))
        self.assertEqual(setup["package-dir"], {"scraftcam.docs": "docs"})

    def test_version_and_command(self) -> None:
        """The version comes from the package; `scraftcam` runs the
        GUI."""
        project: dict[str, object] = tomllib.loads(
            (TOP / "pyproject.toml").read_text(encoding="utf-8")
        )
        table: object = project["project"]
        assert isinstance(table, dict)
        self.assertEqual(table["dynamic"], ["version"])
        self.assertEqual(
            table["scripts"], {"scraftcam": "scraftcam.run:console"}
        )


if __name__ == "__main__":
    unittest.main()
