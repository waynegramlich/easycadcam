"""Tests of the affected tests (`layeredtree/affected_tests.py`,
`T.ge~4` #S16, #u39m)."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import affected_tests, coverage_run, identity
from layeredtree.overrides import override
from layeredtree.packages import require
from tests import INSTALLED


class AffectedTest(unittest.TestCase):
    """Which test modules changed files reach."""

    @override
    def setUp(self) -> None:
        """A scratch part: a module and two groups of tests."""
        made: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        self.addCleanup(made.cleanup)
        self.top: Path = Path(made.name).resolve()
        (self.top / "part").mkdir()
        self.source: Path = self.top / "part" / "widget.py"
        self.source.write_text("X = 1\n", encoding="utf-8")
        files: dict[str, str] = {
            "fast/test_widget.py": "from part import widget\n",
            "fast/test_other.py": "widgets = 2\n",
            "qt/test_view.py": "import os\n",
            "qt/helper.py": "from part import widget\n",
        }
        name: str
        text: str
        for name, text in files.items():
            path: Path = self.top / "tests" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.modules: dict[str, Path] = affected_tests.test_modules(self.top)

    def test_modules(self) -> None:
        """Every group's `test_*.py`, by dotted name."""
        self.assertEqual(
            list(self.modules),
            [
                "tests.fast.test_other",
                "tests.fast.test_widget",
                "tests.qt.test_view",
            ],
        )
        self.assertEqual(
            self.modules["tests.qt.test_view"],
            self.top / "tests" / "qt" / "test_view.py",
        )

    def test_module_of(self) -> None:
        """A test's module is the longest holding it."""
        modules: list[str] = ["tests.fast.test_a", "tests.fast.test_ab"]
        self.assertEqual(
            affected_tests.module_of("tests.fast.test_ab.C.test_x", modules),
            "tests.fast.test_ab",
        )
        self.assertEqual(
            affected_tests.module_of("tests.fast.test_a.C.test_x", modules),
            "tests.fast.test_a",
        )
        self.assertEqual(affected_tests.module_of("other.C.t", modules), "")
        self.assertEqual(
            affected_tests.module_of(
                "tests.fast.test_ab.C.t", ["tests.fast.test_a"]
            ),
            "",
        )
        self.assertEqual(
            affected_tests.module_of(
                "tests.fast.test_a.C.t", ["tests", "tests.fast.test_a"]
            ),
            "tests.fast.test_a",
        )

    def test_changed_test(self) -> None:
        """A changed test module is affected itself."""
        path: Path = self.modules["tests.qt.test_view"]
        self.assertEqual(
            affected_tests.affected([path], self.modules, {}),
            {"tests.qt.test_view": "test_view.py (changed)"},
        )

    def test_covered(self) -> None:
        """A module reached by tests affects their modules only."""
        by_file: dict[Path, set[str]] = {
            self.source: {
                "tests.qt.test_view.ViewTest.test_a",
                "tests.qt.test_view.ViewTest.test_b",
                "not.a.test",
            }
        }
        self.assertEqual(
            affected_tests.affected([self.source], self.modules, by_file),
            {"tests.qt.test_view": "widget.py (covered)"},
        )

    def test_named(self) -> None:
        """A module no test reached affects the modules naming it, as
        a word."""
        by_file: dict[Path, set[str]] = {self.source: set()}
        expected: dict[str, str] = {
            "tests.fast.test_widget": "widget.py (named)"
        }
        self.assertEqual(
            affected_tests.affected([self.source], self.modules, by_file),
            expected,
        )
        self.assertEqual(
            affected_tests.affected([self.source], self.modules, {}),
            expected,
        )

    def test_first_reason_kept(self) -> None:
        """A module affected twice keeps its first reason."""
        path: Path = self.modules["tests.fast.test_widget"]
        self.assertEqual(
            affected_tests.affected([path, self.source], self.modules, {}),
            {"tests.fast.test_widget": "test_widget.py (changed)"},
        )

    def test_tests_by_file(self) -> None:
        """Each measured file's tests, an import's empty context
        dropped; no data, none."""
        require("coverage")
        # pylint: disable-next=import-outside-toplevel
        import coverage

        data_file: Path = self.top / "run.cov"
        self.assertEqual(affected_tests.tests_by_file(data_file), {})
        data: coverage.CoverageData = coverage.CoverageData(
            basename=str(data_file)
        )
        data.set_context("")
        data.add_lines({str(self.source): [1]})
        data.set_context("tests.fast.test_widget.W.test_a")
        data.add_lines({str(self.source): [2]})
        data.write()
        self.assertEqual(
            affected_tests.tests_by_file(data_file),
            {self.source: {"tests.fast.test_widget.W.test_a"}},
        )

    def test_changed_files(self) -> None:
        """Python files changed or new since the last commit, under
        the part's top."""

        def git(*words: str) -> None:
            subprocess.run(
                ["git", "-c", "user.name=t", "-c", "user.email=t@t", *words],
                cwd=self.top,
                check=True,
                capture_output=True,
            )

        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "first")
        self.assertEqual(affected_tests.changed_files(self.top), [])
        self.source.write_text("X = 2\n", encoding="utf-8")
        (self.top / "part" / "new.py").write_text("", encoding="utf-8")
        (self.top / "part" / "notes.md").write_text("", encoding="utf-8")
        self.assertEqual(
            affected_tests.changed_files(self.top / "part"),
            [self.top / "part" / "new.py", self.source],
        )
        self.assertEqual(affected_tests.changed_files(self.top / "tests"), [])

    def test_main_lists(self) -> None:
        """`--list` prints each affected module and why, and runs
        nothing."""
        out: io.StringIO = io.StringIO()
        with (
            mock.patch.object(
                identity,
                "current",
                return_value=mock.Mock(project=self.top),
            ),
            mock.patch.object(coverage_run, "part_name", return_value="part"),
            mock.patch.object(affected_tests, "run_affected") as running,
            contextlib.redirect_stdout(out),
        ):
            code: int = affected_tests.main(["--list", str(self.source)])
        self.assertEqual(code, 0)
        running.assert_not_called()
        self.assertEqual(
            out.getvalue().splitlines(),
            [
                "tests.fast.test_widget: widget.py (named)",
                (
                    f"No coverage data ({self.top}/scratch/coverage/part/"
                    "part.cov): only names were used."
                ),
            ],
        )

    def test_main_not_a_checkout(self) -> None:
        """An installed part (no `tests/` beside it) is refused, saying
        why, with nothing listed, run or written (#u90)."""
        bare: Path = self.top / "site-packages"
        bare.mkdir()
        out: io.StringIO = io.StringIO()
        error: io.StringIO = io.StringIO()
        with (
            mock.patch.object(
                identity, "current", return_value=mock.Mock(project=bare)
            ),
            mock.patch.object(affected_tests, "run_affected") as running,
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(error),
        ):
            code: int = affected_tests.main(["--list", str(self.source)])
        self.assertEqual(code, 1)
        running.assert_not_called()
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(
            error.getvalue(),
            f"affected needs a checkout of the part: no `tests/` at {bare}\n",
        )
        self.assertEqual(list(bare.iterdir()), [])

    def test_main_nothing_affected(self) -> None:
        """With nothing affected, nothing runs."""
        with (
            mock.patch.object(
                identity,
                "current",
                return_value=mock.Mock(project=self.top),
            ),
            mock.patch.object(coverage_run, "part_name", return_value="part"),
            mock.patch.object(affected_tests, "run_affected") as running,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code: int = affected_tests.main(
                [str(self.top / "part" / "nothing.py")]
            )
        self.assertEqual(code, 0)
        running.assert_not_called()

    def test_run_affected(self) -> None:
        """Each group's modules run in one guarded process."""
        done: coverage_run.Run = coverage_run.Run("fast", 1.0, 0, "", "OK\n")
        with (
            mock.patch.object(
                coverage_run, "run_parallel", return_value=[done]
            ) as running,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code: int = affected_tests.run_affected(
                self.top,
                ["tests.fast.test_a", "tests.fast.test_b", "tests.qt.test_c"],
            )
        self.assertEqual(code, 0)
        jobs: list[coverage_run.Job] = running.call_args.args[0]
        self.assertEqual([job.name for job in jobs], ["fast", "qt"])
        self.assertEqual(
            jobs[0].command[-2:], ["tests.fast.test_a", "tests.fast.test_b"]
        )
        times: str = jobs[0].command[jobs[0].command.index("--times") + 1]
        self.assertEqual(Path(times).name, "affected_fast.toml")
        failed: coverage_run.Run = coverage_run.Run(
            "qt", 1.0, 1, "", "FAILED\n"
        )
        with (
            mock.patch.object(
                coverage_run, "run_parallel", return_value=[done, failed]
            ),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(
                affected_tests.run_affected(self.top, ["tests.fast.test_a"]),
                1,
            )


class CommandTest(unittest.TestCase):
    """The command itself, as the application runs it."""

    @unittest.skipIf(INSTALLED, "the package is installed, not here")
    def test_lists(self) -> None:
        """`affected --list FILE` names the tests a file reaches."""
        top: Path = Path(__file__).resolve().parents[2]
        done: subprocess.CompletedProcess[str] = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "layeredtree.example",
                "affected",
                "--list",
                str(top / "layeredtree" / "tree_paths.py"),
            ],
            cwd=top,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("tests.fast.test_tree_paths: tree_paths.py", done.stdout)


class KeepLogsTest(unittest.TestCase):
    """Each run's output kept, the oldest purged (`T.ge~4` #u53)."""

    def test_kept_and_purged(self) -> None:
        """Each run's groups in a directory of their own; only the
        newest `KEPT_RUNS` runs stay."""
        # pylint: disable-next=consider-using-with
        logs: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        runs: list[coverage_run.Run] = [
            coverage_run.Run("fast", 1.0, 0, "out\n", "OK\n"),
            coverage_run.Run("qt", 1.0, 1, "", "FAILED\n"),
        ]
        count: int = affected_tests.KEPT_RUNS + 2
        made: Path = logs
        index: int
        for index in range(count):
            made = affected_tests.keep_logs(
                logs, runs, stamp=f"2026-12-16_17-00-{index:02d}"
            )
        self.assertEqual(
            (made / "fast.log").read_text(encoding="utf-8"), "out\nOK\n"
        )
        self.assertEqual(
            (made / "qt.log").read_text(encoding="utf-8"), "FAILED\n"
        )
        kept: list[str] = sorted(path.name for path in logs.iterdir())
        self.assertEqual(
            kept,
            [f"2026-12-16_17-00-{index:02d}" for index in range(2, count)],
        )
        self.assertTrue(
            affected_tests.keep_logs(logs, runs).name.startswith("20")
        )


if __name__ == "__main__":
    unittest.main()
