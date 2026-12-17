"""Tests of the hang guard (`layeredtree/hang_guard.py`, `T.ge~4`
#S14, #u39h)."""

import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from layeredtree import hang_guard

# A test module that passes, and one that hangs (it waits for an
# event never set: a hang, not a sleep).
PASSING: str = """import unittest


class Passing(unittest.TestCase):
    def test_passes(self) -> None:
        self.assertTrue(True)
"""
HANGING: str = """import threading
import unittest


class Hanging(unittest.TestCase):
    def test_hangs(self) -> None:
        threading.Event().wait()
"""

# Fixtures writing their order, to show a module is torn down within
# its own run.
ORDERED: str = """import unittest
from pathlib import Path

LOG = Path(__file__).parent.parent / "order.txt"


def setUpModule() -> None:
    with LOG.open("a") as log:
        log.write("up {name}\\n")


def tearDownModule() -> None:
    with LOG.open("a") as log:
        log.write("down {name}\\n")


class Ordered(unittest.TestCase):
    def test_runs(self) -> None:
        with LOG.open("a") as log:
            log.write("run {name}\\n")
"""


class LimitTest(unittest.TestCase):
    """Each module's limit and when it is slow."""

    def test_never_timed(self) -> None:
        """A module never timed gets the default limit."""
        self.assertEqual(hang_guard.limit([]), hang_guard.DEFAULT_LIMIT)
        self.assertEqual(hang_guard.limit([], floor=400.0), 400.0)

    def test_factor_and_floor(self) -> None:
        """Five times the median, never under the floor."""
        self.assertEqual(hang_guard.limit([10.0, 20.0, 100.0]), 100.0)
        self.assertEqual(hang_guard.limit([1.0]), hang_guard.FLOOR)
        self.assertEqual(hang_guard.limit([1.0], floor=2.0), 5.0)

    def test_slow(self) -> None:
        """Slow: over twice the typical time and over five seconds."""
        self.assertTrue(hang_guard.slow(21.0, [10.0]))
        self.assertFalse(hang_guard.slow(20.0, [10.0]))
        self.assertFalse(hang_guard.slow(5.0, [1.0]))
        self.assertTrue(hang_guard.slow(5.1, [1.0]))
        self.assertFalse(hang_guard.slow(500.0, []))


class TimesFileTest(unittest.TestCase):
    """The times kept per host."""

    def test_round_trip(self) -> None:
        """What is written reads back the same."""
        times: hang_guard.Times = {
            'host "1"': {"tests.fast.test_a": [1.25, 2.5]},
            "other": {"tests.qt.test_b": [3.0]},
        }
        with tempfile.TemporaryDirectory() as scratch:
            path: Path = Path(scratch) / "times.toml"
            path.write_text(hang_guard.times_text(times), encoding="utf-8")
            self.assertEqual(hang_guard.read_times(path), times)

    def test_unreadable(self) -> None:
        """A missing, broken or newer file reads as no times."""
        with tempfile.TemporaryDirectory() as scratch:
            path: Path = Path(scratch) / "times.toml"
            self.assertEqual(hang_guard.read_times(path), {})
            self.assertEqual(hang_guard.read_times(None), {})
            path.write_text("[broken", encoding="utf-8")
            self.assertEqual(hang_guard.read_times(path), {})
            path.write_text('format = "2.0"\n[h]\nm = [1.0]\n', "utf-8")
            self.assertEqual(hang_guard.read_times(path), {})
            path.write_text('format = "1.3"\n[h]\nm = [1.0]\n', "utf-8")
            self.assertEqual(hang_guard.read_times(path), {"h": {"m": [1.0]}})

    def test_updated_keeps_last(self) -> None:
        """A run adds its time, keeping the last few, on its host only."""
        old: list[float] = [float(each) for each in range(hang_guard.KEPT)]
        suite: hang_guard.GuardedSuite = hang_guard.GuardedSuite(
            [], {"me": {"m": old}, "you": {"m": [9.0]}}, host="me"
        )
        suite.ran["m"] = 99.0
        suite.ran["n"] = 1.0
        updated: hang_guard.Times = suite.updated()
        self.assertEqual(updated["me"]["m"], [*old[1:], 99.0])
        self.assertEqual(updated["me"]["n"], [1.0])
        self.assertEqual(updated["you"], {"m": [9.0]})
        self.assertEqual(suite.times["me"]["m"], old)

    def test_slow_lines(self) -> None:
        """Only modules much slower than usual are reported."""
        suite: hang_guard.GuardedSuite = hang_guard.GuardedSuite(
            [], {"me": {"m": [10.0], "n": [10.0]}}, host="me"
        )
        suite.ran.update({"m": 30.0, "n": 12.0, "new": 60.0})
        self.assertEqual(
            suite.slow_lines(),
            ["hang guard: slow: m 30.0 s (typical 10.0 s)"],
        )


class HungTest(unittest.TestCase):
    """Where a run hung, from `faulthandler`'s report."""

    REPORT: str = (
        "test_x ... ok\n"
        "Timeout (0:00:30)!\n"
        "Thread 0x1 (most recent call first):\n"
        '  File "/usr/lib/python3.13/threading.py", line 359 in wait\n'
        '  File "/top/tests/qt/test_slow.py", line 42 in test_waits\n'
        '  File "/usr/lib/python3.13/unittest/case.py", line 606 in run\n'
    )

    def test_not_hung(self) -> None:
        """No report, no hang."""
        self.assertEqual(hang_guard.hung("OK\n"), "")

    def test_test_frame(self) -> None:
        """The innermost test file's frame is named."""
        self.assertEqual(
            hang_guard.hung(self.REPORT),
            "hung in test_slow.py:42 (test_waits)",
        )

    def test_other_frame(self) -> None:
        """With no test file's frame, the innermost frame."""
        report: str = self.REPORT.replace("test_slow", "helper")
        self.assertEqual(
            hang_guard.hung(report), "hung in threading.py:359 (wait)"
        )
        self.assertEqual(hang_guard.hung("Timeout (0:00:01)!\n"), "hung")


class ModulesTest(unittest.TestCase):
    """A suite split by module."""

    def test_split(self) -> None:
        """Consecutive tests of one module make one part."""
        loader: unittest.TestLoader = unittest.TestLoader()
        suite: unittest.TestSuite = unittest.TestSuite(
            [
                loader.loadTestsFromTestCase(LimitTest),
                loader.loadTestsFromTestCase(HungTest),
                loader.loadTestsFromName("tests.fast.no_such_module"),
            ]
        )
        parts: list[tuple[str, unittest.TestSuite]] = hang_guard.modules(suite)
        self.assertEqual(
            [name for name, _suite in parts],
            [__name__, "unittest.loader._FailedTest.no_such_module"],
        )
        self.assertEqual(parts[0][1].countTestCases(), 6)

    def test_stopped(self) -> None:
        """A run told to stop (Ctrl+C) starts no further module."""
        loader: unittest.TestLoader = unittest.TestLoader()
        guarded: hang_guard.GuardedSuite = hang_guard.GuardedSuite(
            hang_guard.modules(loader.loadTestsFromTestCase(LimitTest)), {}
        )
        result: unittest.TestResult = unittest.TestResult()
        result.stop()
        guarded.run(result)
        self.assertEqual(result.testsRun, 0)
        self.assertEqual(guarded.ran, {})


class RunTest(unittest.TestCase):
    """The guard run as a file, on scratch test modules."""

    def run_guard(
        self, top: Path, *more: str
    ) -> subprocess.CompletedProcess[str]:
        """Run the guard on `top`'s `tests/`.

        Arguments:
        * `top` (`Path`): The scratch top.
        * `more` (`str`): More arguments.

        Returns:
        * (`subprocess.CompletedProcess[str]`): How it ran.
        """
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-P",
                hang_guard.__file__,
                "-v",
                "--times",
                str(top / "times.toml"),
                *more,
                "-s",
                str(top / "tests"),
                "-t",
                str(top),
            ],
            cwd=top,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def scratch(self, modules: dict[str, str]) -> Path:
        """Return a scratch top whose `tests/` holds `modules`.

        Arguments:
        * `modules` (`dict[str, str]`): Each module's name and text.

        Returns:
        * (`Path`): The top, removed after the test.
        """
        # Removed by the cleanup, not a `with`: it outlives this call.
        made: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        self.addCleanup(made.cleanup)
        top: Path = Path(made.name)
        (top / "tests").mkdir()
        (top / "tests" / "__init__.py").write_text("", encoding="utf-8")
        name: str
        text: str
        for name, text in modules.items():
            (top / "tests" / f"{name}.py").write_text(text, encoding="utf-8")
        return top

    def test_passing_times_kept(self) -> None:
        """A passing run exits 0 and keeps each module's time."""
        top: Path = self.scratch({"test_passing": PASSING})
        done: subprocess.CompletedProcess[str] = self.run_guard(top)
        self.assertEqual(done.returncode, 0, done.stderr)
        times: hang_guard.Times = hang_guard.read_times(top / "times.toml")
        self.assertEqual(len(times), 1)
        self.assertEqual(
            list(next(iter(times.values()))), ["tests.test_passing"]
        )

    def test_failing_exits_1(self) -> None:
        """A failing module makes the run exit 1."""
        top: Path = self.scratch(
            {"test_failing": PASSING.replace("True)", "False)")}
        )
        done: subprocess.CompletedProcess[str] = self.run_guard(top)
        self.assertEqual(done.returncode, 1, done.stderr)

    def test_nothing_run_no_times(self) -> None:
        """A run of no tests writes no times."""
        top: Path = self.scratch({})
        done: subprocess.CompletedProcess[str] = self.run_guard(top)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse((top / "times.toml").exists())

    def test_hang_stopped(self) -> None:
        """A module over its limit is stopped, saying where it hung."""
        top: Path = self.scratch(
            {"test_a_passing": PASSING, "test_hanging": HANGING}
        )
        (top / "times.toml").write_text(
            hang_guard.times_text(
                {socket.gethostname(): {"tests.test_hanging": [0.01]}}
            ),
            encoding="utf-8",
        )
        done: subprocess.CompletedProcess[str] = self.run_guard(
            top, "--floor", "1"
        )
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("test_passes", done.stderr)
        self.assertEqual(
            hang_guard.hung(done.stderr),
            "hung in test_hanging.py:7 (test_hangs)",
        )

    def test_module_torn_down_in_its_run(self) -> None:
        """Each module's fixtures end before the next module starts."""
        top: Path = self.scratch(
            {
                "test_one": ORDERED.replace("{name}", "one"),
                "test_two": ORDERED.replace("{name}", "two"),
            }
        )
        done: subprocess.CompletedProcess[str] = self.run_guard(top)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            (top / "order.txt").read_text(encoding="utf-8").split("\n"),
            [
                "up one",
                "run one",
                "down one",
                "up two",
                "run two",
                "down two",
                "",
            ],
        )


if __name__ == "__main__":
    unittest.main()
