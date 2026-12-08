"""Tests of `pyproject.toml`: the package PyPI is given (`T.d~8`
#D13)."""

import tomllib
import unittest
from collections.abc import Callable
from importlib import import_module
from pathlib import Path
from types import ModuleType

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

    def test_every_package_found(self) -> None:
        """setuptools finds every directory of `scraftcam/` (the
        documents are in it, `T.d~8` #L4) and of `overlay_tree_gui/`
        (the generic GUI, `T.g~6` The Split) and nothing else, from
        `[tool.setuptools.packages.find]`, with no hand-written list to
        fall out of date (#g21)."""
        project: dict[str, object] = tomllib.loads(
            (TOP / "pyproject.toml").read_text(encoding="utf-8")
        )
        tool: object = project["tool"]
        assert isinstance(tool, dict)
        setup: dict[str, object] = tool["setuptools"]
        self.assertNotIn(
            "packages",
            {
                key
                for key, value in setup.items()
                if not isinstance(value, dict)
            },
        )
        self.assertNotIn("package-dir", setup)
        packages: object = setup["packages"]
        assert isinstance(packages, dict)
        finding: object = packages["find"]
        assert isinstance(finding, dict)
        self.assertIs(finding["namespaces"], True)
        # setuptools by name: the checkers' own environments lack it.
        setuptools: ModuleType = import_module("setuptools")
        find: Callable[..., list[str]] = setuptools.find_namespace_packages
        found: list[str] = find(
            where=str(TOP),
            include=finding["include"],
            exclude=finding["exclude"],
        )
        expected: list[str] = [
            *places(TOP / "scraftcam", ("scraftcam",)),
            *places(TOP / "overlay_tree_gui", ("overlay_tree_gui",)),
        ]
        self.assertEqual(sorted(found), sorted(expected))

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
            table["scripts"], {"scraftcam": "scraftcam.__main__:console"}
        )


if __name__ == "__main__":
    unittest.main()
