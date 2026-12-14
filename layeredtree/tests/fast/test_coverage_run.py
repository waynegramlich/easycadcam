"""Tests of `layeredtree.coverage_run` (`T.t~5` #S1, #S2): what it
runs and how it reads the results, without running `coverage.py`."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import coverage_run
from layeredtree.coverage_run import Group
from layeredtree.overrides import override


class CoverageRunTest(unittest.TestCase):
    """A scratch repository with two parts and their tests."""

    @override
    def setUp(self) -> None:
        """Two parts; one with `fast`, `qt`, `lcnc` groups, a group
        with no tests, and a sub-package's own `tests/`."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch)
        name: str
        for name in ("alpha", "beta"):
            (self.top / name).mkdir()
            (self.top / name / "__init__.py").write_text("", encoding="utf-8")
        (self.top / "docs").mkdir()
        tests: Path = self.top / "alpha" / "tests"
        for name in ("fast", "qt", "lcnc", "empty"):
            (tests / name).mkdir(parents=True)
            if name != "empty":
                (tests / name / "test_one.py").write_text("", encoding="utf-8")
        (self.top / "alpha" / "table" / "tests").mkdir(parents=True)
        (self.top / "alpha" / "table" / "tests" / "test_t.py").write_text(
            "", encoding="utf-8"
        )

    def test_parts(self) -> None:
        """Every package at the top, nothing else."""
        self.assertEqual(coverage_run.parts(self.top), ["alpha", "beta"])

    def test_groups(self) -> None:
        """The groups with tests, a sub-package's `tests/` too, the
        ones this computer can not run left out unless named."""
        names: list[str] = [
            group.name for group in coverage_run.groups(self.top / "alpha")
        ]
        self.assertEqual(names, ["fast", "qt", "table"])
        chosen: list[Group] = coverage_run.groups(
            self.top / "alpha", ["lcnc", "fast"]
        )
        self.assertEqual([group.name for group in chosen], ["fast", "lcnc"])

    def test_command(self) -> None:
        """A group runs as `unittest` from the top."""
        group: Group = Group("fast", self.top / "alpha" / "tests" / "fast")
        command: list[str] = coverage_run.group_command(group, self.top)
        self.assertEqual(command[-6:-4], ["unittest", "discover"])
        self.assertEqual(
            command[command.index("-s") + 1], str(group.directory)
        )
        self.assertEqual(command[command.index("-t") + 1], str(self.top))

    def test_measuring(self) -> None:
        """Every process measures itself, every part, its data apart
        (#S4): `sitecustomize.py` and the settings it reads, both on
        the environment."""
        # Not as this run's own (a coverage run sets it).
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("COVERAGE_PROCESS_START", None)
        out: Path = self.top / "out"
        site: Path
        settings: Path
        site, settings = coverage_run.measuring(out, self.top)
        self.assertIn(
            "coverage.process_startup()",
            (site / "sitecustomize.py").read_text(encoding="utf-8"),
        )
        text: str = settings.read_text(encoding="utf-8")
        self.assertIn("parallel = True", text)
        self.assertIn("source = alpha,beta", text)
        self.assertIn(f"data_file = {out / 'groups' / 'run.covdata'}", text)
        environment: dict[str, str] = coverage_run.environment(
            coverage_run.fakes(out), site, settings
        )
        self.assertEqual(environment["COVERAGE_PROCESS_START"], str(settings))
        self.assertTrue(environment["PYTHONPATH"].startswith(str(site)))
        self.assertNotIn(
            "COVERAGE_PROCESS_START",
            coverage_run.environment(coverage_run.fakes(out)),
        )

    def test_environment(self) -> None:
        """Offscreen, the fakes first, `coverage` importable; the fakes
        do nothing."""
        fakes: Path = coverage_run.fakes(self.top)
        settings: dict[str, str] = coverage_run.environment(fakes)
        self.assertEqual(settings["QT_QPA_PLATFORM"], "offscreen")
        self.assertTrue(settings["PATH"].startswith(str(fakes)))
        self.assertIn("coverage", settings["PYTHONPATH"])
        self.assertEqual(
            (fakes / "emacs").read_text(encoding="utf-8"),
            "#!/bin/sh\nexit 0\n",
        )
        self.assertTrue((fakes / "xdg-open").stat().st_mode & 0o100)

    def test_ended(self) -> None:
        """The last result line, else the exit status."""
        self.assertEqual(
            coverage_run.ended("..\nRan 3 tests\n\nOK (skipped=1)\n", 0),
            "OK (skipped=1)",
        )
        self.assertEqual(
            coverage_run.ended("FAILED (failures=2)\nmore\n", 1),
            "FAILED (failures=2)",
        )
        self.assertEqual(
            coverage_run.ended("Segmentation fault\n", -11),
            "no result (exit -11)",
        )

    def test_mark(self) -> None:
        """The mark a part keeps in `tests/coverage.toml`; none, 0."""
        self.assertEqual(coverage_run.mark_of(self.top / "beta"), 0.0)
        (self.top / "alpha" / "tests" / "coverage.toml").write_text(
            'format = "1.0"\nmark = 68.5\n', encoding="utf-8"
        )
        self.assertEqual(coverage_run.mark_of(self.top / "alpha"), 68.5)

    def test_parked(self) -> None:
        """Parked modules and why (#q31); none without the file or
        the key; an entry without its reason refused; the report's
        lines naming each."""
        self.assertEqual(coverage_run.parked_of(self.top / "beta"), {})
        kept: Path = self.top / "alpha" / "tests" / "coverage.toml"
        kept.write_text('format = "1.0"\nmark = 1\n', encoding="utf-8")
        self.assertEqual(coverage_run.parked_of(self.top / "alpha"), {})
        kept.write_text(
            'mark = 1\n[[parked]]\nmodule = "alpha/b.py"\nwhy = "old"\n'
            '[[parked]]\nmodule = "alpha/a.py"\nwhy = "later"\n',
            encoding="utf-8",
        )
        parked: dict[str, str] = coverage_run.parked_of(self.top / "alpha")
        self.assertEqual(parked, {"alpha/b.py": "old", "alpha/a.py": "later"})
        self.assertEqual(
            coverage_run.parked_lines(parked),
            "\nParked, left out of the numbers:\n"
            "* alpha/a.py: later\n* alpha/b.py: old\n",
        )
        self.assertEqual(coverage_run.parked_lines({}), "")
        kept.write_text(
            '[[parked]]\nmodule = "alpha/a.py"\n', encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "says no `why`"):
            coverage_run.parked_of(self.top / "alpha")
        kept.write_text('[[parked]]\nwhy = "x"\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no `module`"):
            coverage_run.parked_of(self.top / "alpha")

    def test_report_omits_parked(self) -> None:
        """The report's `--omit` names every parked module, and its
        text lists them (#q31)."""
        (self.top / "alpha" / "tests" / "coverage.toml").write_text(
            '[[parked]]\nmodule = "alpha/a.py"\nwhy = "later"\n',
            encoding="utf-8",
        )
        commands: list[list[str]] = []

        def run(command: list[str], **_: object) -> mock.Mock:
            """Keep the command; answer as `coverage report` would."""
            commands.append(command)
            return mock.Mock(stdout="TOTAL 1 0 100%\n")

        project: mock.Mock = mock.Mock(project=self.top)
        where: str = "layeredtree.coverage_run"
        self.enterContext(
            mock.patch(f"{where}.identity.current", return_value=project)
        )
        self.enterContext(mock.patch(f"{where}.subprocess.run", run))
        text: str = coverage_run.report("alpha", self.top / "c", self.top)
        self.assertIn("--omit=*/tests/*,alpha/a.py", commands[0])
        self.assertIn("--omit=*/tests/*,alpha/a.py", commands[1])
        self.assertTrue(text.endswith("* alpha/a.py: later\n"))
        self.assertTrue(text.startswith("TOTAL"))

    def test_under_mark(self) -> None:
        """The report's total against the mark; no total, a failure."""
        text: str = (
            "Name    Stmts   Miss  Cover\n"
            "a.py       10      3    70%\n"
            "TOTAL      10      3    70%\n"
        )
        self.assertEqual(coverage_run.total_percent(text), 70.0)
        self.assertEqual(coverage_run.under_mark(text, 70.0), "")
        self.assertIn("under the mark", coverage_run.under_mark(text, 71.0))
        self.assertIn("run failed", coverage_run.under_mark("", 1.0))

    def test_passed(self) -> None:
        """A group passed when its line ends `OK`, with skips or not."""
        self.assertTrue(coverage_run.passed("fast: 8 s, OK"))
        self.assertTrue(coverage_run.passed("qt: 9 s, OK (skipped=11)"))
        self.assertFalse(coverage_run.passed("qt: 9 s, FAILED (errors=1)"))
        self.assertFalse(coverage_run.passed("qt: 9 s, no result (exit -11)"))

    def test_gaps(self) -> None:
        """Lines missed here that the other side reaches, most first;
        a module with none left out."""
        rows: list[tuple[str, int, int]] = coverage_run.gaps(
            {"a.py": {1, 2, 3}, "b.py": {4, 5}, "c.py": {6}, "d.py": {7}},
            {"a.py": {1}, "b.py": {4, 5, 9}, "c.py": {6}},
        )
        self.assertEqual(
            rows, [("b.py", 2, 0), ("a.py", 1, 2), ("c.py", 1, 0)]
        )


if __name__ == "__main__":
    unittest.main()
