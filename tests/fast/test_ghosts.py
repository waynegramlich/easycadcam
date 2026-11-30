"""Tests for `scraftcam.ghosts`: the library's items a shop lacks."""

import tempfile
import unittest
from pathlib import Path

from scraftcam import ghosts

# A small library: a drill kind, one drill, its material, a vise.
LIBRARY: dict[str, str] = {
    "tools/drills/drill.outline.toml": "# outline\n",
    "tools/drills/drill.outline.svg": "<svg/>\n",
    "tools/drills/drill.kind.toml": "# declaration\n",
    "tools/drills/a_drill.toml": 'kind = "drill"\nmaterial = "HSS"\n',
    "tools/drills/a_drill.svg": "<svg/>\n",
    "tools/materials/hss.toml": 'name = "HSS"\n',
    "tooling/vises/vise.assembly.toml": "# assembly\n",
    "tooling/vises/jaw.outline.toml": "# jaw\n",
    "machines/mill.toml": "# not ghosted\n",
}

# The drill and what it needs, as copied in.
DRILL_FILES: list[str] = [
    "tools/drills/a_drill.svg",
    "tools/drills/a_drill.toml",
    "tools/drills/drill.kind.toml",
    "tools/drills/drill.outline.svg",
    "tools/drills/drill.outline.toml",
    "tools/materials/hss.toml",
]


class GhostsTest(unittest.TestCase):
    """Missing items, needs, adopting and dropping."""

    def setUp(self) -> None:
        """Write the library and an empty shop."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.library: Path = Path(scratch) / "library"
        self.home: Path = Path(scratch) / "home"
        self.home.mkdir()
        name: str
        text: str
        for name, text in LIBRARY.items():
            path: Path = self.library / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def files(self) -> list[str]:
        """Return the shop's files, relative, sorted."""
        return sorted(
            str(path.relative_to(self.home))
            for path in self.home.rglob("*")
            if path.is_file()
        )

    def test_missing_and_needs(self) -> None:
        """Every tool and tooling item is a ghost, machines not; a
        drill needs its kind and material, an assembly its parts."""
        self.assertEqual(
            [str(item) for item in ghosts.missing(self.home, self.library)],
            [
                "tooling/vises/jaw.outline.toml",
                "tooling/vises/vise.assembly.toml",
                "tools/drills/a_drill.toml",
                "tools/drills/drill.kind.toml",
                "tools/drills/drill.outline.toml",
                "tools/materials/hss.toml",
            ],
        )
        drill: Path = Path("tools/drills/a_drill.toml")
        self.assertEqual(
            [str(need) for need in ghosts.needs(drill, self.library)],
            [
                "tools/drills/drill.kind.toml",
                "tools/drills/drill.outline.toml",
                "tools/materials/hss.toml",
            ],
        )
        vise: Path = Path("tooling/vises/vise.assembly.toml")
        self.assertEqual(
            [str(need) for need in ghosts.needs(vise, self.library)],
            ["tooling/vises/jaw.outline.toml"],
        )

    def test_adopt_and_drop(self) -> None:
        """Adopting copies what is needed, never over the shop's own;
        dropping refuses a needed or changed item (#967)."""
        drill: Path = Path("tools/drills/a_drill.toml")
        material: Path = Path("tools/materials/hss.toml")
        (self.home / "tools" / "materials").mkdir(parents=True)
        (self.home / material).write_text('name = "Mine"\n')
        ghosts.adopt(drill, self.home, self.library)
        self.assertEqual(self.files(), DRILL_FILES)
        self.assertEqual((self.home / material).read_text(), 'name = "Mine"\n')

        # Needed, then changed, then removed.
        template: Path = Path("tools/drills/drill.outline.toml")
        self.assertIn(
            "needed by a_drill.toml",
            ghosts.drop_problem(template, self.home, self.library),
        )
        (self.home / drill).write_text('kind = "drill"\nmaterial = "HSS"\n#\n')
        self.assertIn(
            "has changed", ghosts.drop(drill, self.home, self.library)
        )
        (self.home / drill).write_text(LIBRARY[str(drill)])
        self.assertEqual(ghosts.drop(drill, self.home, self.library), "")
        self.assertNotIn("tools/drills/a_drill.toml", self.files())
        self.assertNotIn("tools/drills/a_drill.svg", self.files())


if __name__ == "__main__":
    unittest.main()
