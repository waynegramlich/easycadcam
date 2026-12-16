"""Run tests with a hang guard (`T.ge~4` #S14, #u39h; `R.ltr`).

```
python3 -B -P hang_guard.py [-v] [--times FILE] [--floor S] -s DIR -t TOP
python3 -B -P hang_guard.py [-v] [--times FILE] [--floor S] NAME...
```

Like `python3 -m unittest discover -s DIR -t TOP` (or `unittest
NAME...`), but each test module runs under a time limit: 5 times its
typical run time on this machine (`--floor`, 30 seconds, at least;
`DEFAULT_LIMIT` for a module never timed).  A module over its limit
is stopped, `faulthandler` printing where every thread was, after a
line starting `HUNG_START` (`hung()` reads it).  A module much
slower than usual is reported at the end (`SLOW_LINE`).

The typical times are kept in `--times FILE` (the part's home,
`~/.NAME/test_times.toml`), by host, as the median of the last
`KEPT` runs.  This module uses only the standard library and is run
as a file (`-P`: its directory is not put on `sys.path`), so that
every install of a part, even before anything is fetched, runs it.
"""

import argparse
import faulthandler
import re
import socket
import statistics
import sys
import time
import tomllib
import unittest
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import override

# The limit of a module never timed here, in seconds.
DEFAULT_LIMIT: float = 300.0

# The least limit, in seconds, and how many typical runs make it.
FLOOR: float = 30.0
FACTOR: float = 5.0

# How many recent run times are kept per module.
KEPT: int = 5

# A module is slow at twice its typical time, if over this many
# seconds.
SLOW_FACTOR: float = 2.0
SLOW_LEAST: float = 5.0

# A hang, as `faulthandler` starts its report: `Timeout (0:00:30)!`.
HUNG_START: str = "Timeout ("

# A module much slower than usual, written to standard error.
SLOW_LINE: str = (
    "hang guard: slow: {module} {seconds:.1f} s (typical {typical:.1f} s)"
)

# Times: `{host: {module: [seconds, ...]}}`.
Times = dict[str, dict[str, list[float]]]


# Function `read_times()`:
def read_times(path: Path | None) -> Times:
    """Return the run times kept in `path`.

    Arguments:
    * `path` (`Path | None`): The file; `None` for none.

    Returns:
    * (`Times`): By host, each module's recent times; empty when the
      file is missing, unreadable, or of a newer format.
    """
    if path is None or not path.is_file():
        return {}
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    if not str(data.get("format", "")).startswith("1."):
        return {}
    times: Times = {}
    host: str
    found: object
    for host, found in data.items():
        if isinstance(found, dict):
            times[host] = {
                str(module): [float(each) for each in seconds]
                for module, seconds in found.items()
                if isinstance(seconds, list)
            }
    return times


# Function `times_text()`:
def times_text(times: Times) -> str:
    """Return `times` as the file's TOML text.

    Arguments:
    * `times` (`Times`): By host, each module's recent times.

    Returns:
    * (`str`): The text, hosts and modules in name order.
    """
    lines: list[str] = [
        "# Each test module's recent run times, in seconds, by host",
        "# (`layeredtree/hang_guard.py`); written by each run.",
        'format = "1.0"',
    ]
    host: str
    for host in sorted(times):
        lines.append(f"\n[{quoted(host)}]")
        module: str
        for module in sorted(times[host]):
            seconds: str = ", ".join(
                f"{each:.2f}" for each in times[host][module]
            )
            lines.append(f"{quoted(module)} = [{seconds}]")
    return "\n".join(lines) + "\n"


# Function `quoted()`:
def quoted(key: str) -> str:
    """Return `key` as a TOML basic string.

    Arguments:
    * `key` (`str`): The key.

    Returns:
    * (`str`): It in double quotes, `\\` and `"` escaped.
    """
    return '"' + key.replace("\\", "\\\\").replace('"', '\\"') + '"'


# Function `typical()`:
def typical(seconds: Sequence[float]) -> float | None:
    """Return a module's typical run time.

    Arguments:
    * `seconds` (`Sequence[float]`): Its recent times.

    Returns:
    * (`float | None`): Their median; `None` when never timed.
    """
    return statistics.median(seconds) if seconds else None


# Function `limit()`:
def limit(seconds: Sequence[float], floor: float = FLOOR) -> float:
    """Return a module's time limit.

    Arguments:
    * `seconds` (`Sequence[float]`): Its recent times.
    * `floor` (`float`): The least limit.

    Returns:
    * (`float`): `FACTOR` times its typical time, at least `floor`;
      `DEFAULT_LIMIT` (at least `floor`) when never timed.
    """
    usual: float | None = typical(seconds)
    if usual is None:
        return max(DEFAULT_LIMIT, floor)
    return max(FACTOR * usual, floor)


# Function `slow()`:
def slow(seconds: float, recent: Sequence[float]) -> bool:
    """Say whether a run was much slower than usual.

    Arguments:
    * `seconds` (`float`): This run's time.
    * `recent` (`Sequence[float]`): The module's recent times, before
      this run.

    Returns:
    * (`bool`): Over `SLOW_FACTOR` times its typical time and over
      `SLOW_LEAST` seconds.
    """
    usual: float | None = typical(recent)
    return (
        usual is not None
        and seconds > SLOW_LEAST
        and seconds > SLOW_FACTOR * usual
    )


# Function `modules()`:
def modules(suite: unittest.TestSuite) -> list[tuple[str, unittest.TestSuite]]:
    """Return a suite's tests as one suite per module, in order.

    Arguments:
    * `suite` (`unittest.TestSuite`): The tests found.

    Returns:
    * (`list[tuple[str, unittest.TestSuite]]`): Each module's name
      and its tests; a test that failed to load (`unittest.loader.
      _FailedTest`) counts as its own module, named by its id.
    """
    found: list[tuple[str, unittest.TestSuite]] = []
    test: unittest.TestCase
    for test in flat(suite):
        name: str = type(test).__module__
        if name == "unittest.loader":
            name = test.id()
        if not found or found[-1][0] != name:
            found.append((name, unittest.TestSuite()))
        found[-1][1].addTest(test)
    return found


# Function `flat()`:
def flat(suite: unittest.TestSuite) -> Iterator[unittest.TestCase]:
    """Yield a suite's tests, depth first.

    Arguments:
    * `suite` (`unittest.TestSuite`): The suite.

    Yields:
    * (`unittest.TestCase`): Each test.
    """
    each: unittest.TestSuite | unittest.TestCase
    for each in suite:
        if isinstance(each, unittest.TestSuite):
            yield from flat(each)
        else:
            yield each


# Class `GuardedSuite`:
class GuardedSuite(unittest.TestSuite):
    """A suite running each module under its time limit.

    Attributes:
    * `floor` (`float`): The least limit.
    * `host` (`str`): This machine's name.
    * `parts` (`list[tuple[str, unittest.TestSuite]]`): Each
      module's name and its tests.
    * `ran` (`dict[str, float]`): Each module run, its seconds.
    * `times` (`Times`): The recent times read, by host.
    """

    def __init__(
        self,
        parts: list[tuple[str, unittest.TestSuite]],
        times: Times,
        *,
        floor: float = FLOOR,
        host: str = "",
    ) -> None:
        """Make the suite.

        Arguments:
        * `parts` (`list[tuple[str, unittest.TestSuite]]`): Each
          module's name and its tests (`modules()`).
        * `times` (`Times`): The recent times read.
        * `floor` (`float`): The least limit.
        * `host` (`str`): This machine's name (default: its own).
        """
        super().__init__([suite for _name, suite in parts])
        self.parts: list[tuple[str, unittest.TestSuite]] = parts
        self.times: Times = times
        self.floor: float = floor
        self.host: str = host or socket.gethostname()
        self.ran: dict[str, float] = {}

    def recent(self, module: str) -> list[float]:
        """Return a module's recent times on this host.

        Arguments:
        * `module` (`str`): The module's name.

        Returns:
        * (`list[float]`): Its times, oldest first.
        """
        return self.times.get(self.host, {}).get(module, [])

    @override
    def run(
        self, result: unittest.TestResult, debug: bool = False
    ) -> unittest.TestResult:
        """Run each module, its own top-level run (so its classes and
        module are torn down within its time), under its limit.

        Arguments:
        * `result` (`unittest.TestResult`): Where results go.
        * `debug` (`bool`): Unused (`unittest.TestSuite`'s).

        Returns:
        * (`unittest.TestResult`): `result`.
        """
        del debug
        module: str
        suite: unittest.TestSuite
        for module, suite in self.parts:
            if result.shouldStop:
                break
            most: float = limit(self.recent(module), self.floor)
            sys.stderr.flush()
            faulthandler.dump_traceback_later(most, exit=True, file=sys.stderr)
            start: float = time.monotonic()
            # Private to `unittest`: unset, the module's run is a
            # top-level one, tearing its classes and module down.
            result._testRunEntered = False  # type: ignore[attr-defined]  # pylint: disable=protected-access
            suite.run(result)
            faulthandler.cancel_dump_traceback_later()
            # The module is torn down; the next one must not do it again.
            result._previousTestClass = None  # type: ignore[attr-defined]  # pylint: disable=protected-access
            self.ran[module] = time.monotonic() - start
        return result

    def updated(self) -> Times:
        """Return the recent times with this run's added.

        Returns:
        * (`Times`): Each module run keeps its last `KEPT` times.
        """
        times: Times = {host: dict(kept) for host, kept in self.times.items()}
        mine: dict[str, list[float]] = times.setdefault(self.host, {})
        module: str
        seconds: float
        for module, seconds in self.ran.items():
            mine[module] = [*mine.get(module, []), seconds][-KEPT:]
        return times

    def slow_lines(self) -> list[str]:
        """Return a line for each module much slower than usual.

        Returns:
        * (`list[str]`): `SLOW_LINE`s, in run order.
        """
        return [
            SLOW_LINE.format(
                module=module,
                seconds=seconds,
                typical=typical(self.recent(module)) or 0.0,
            )
            for module, seconds in self.ran.items()
            if slow(seconds, self.recent(module))
        ]


# Function `arguments_of()`:
def arguments_of(arguments: Sequence[str]) -> argparse.Namespace:
    """Return the command line's settings.

    Arguments:
    * `arguments` (`Sequence[str]`): The arguments.

    Returns:
    * (`argparse.Namespace`): `verbose`, `times`, `floor`, `start`,
      `top`, `names`.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="hang_guard", description=__doc__.split("\n", 1)[0]
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--times", type=Path, default=None)
    parser.add_argument("--floor", type=float, default=FLOOR)
    parser.add_argument("-s", "--start", type=Path, default=None)
    parser.add_argument("-t", "--top", type=Path, default=Path.cwd())
    parser.add_argument("names", nargs="*")
    return parser.parse_args(list(arguments))


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Run the tests named, or found, under the hang guard.

    Arguments:
    * `arguments` (`Sequence[str]`): The command line's arguments.

    Returns:
    * (`int`): 0 when every test passed, else 1.
    """
    # The tests, imported from the top.
    settings: argparse.Namespace = arguments_of(arguments)
    top: Path = settings.top.resolve()
    sys.path.insert(0, str(top))
    loader: unittest.TestLoader = unittest.TestLoader()
    found: unittest.TestSuite = (
        loader.loadTestsFromNames(settings.names)
        if settings.names
        else loader.discover(str(settings.start), top_level_dir=str(top))
    )

    # Run, each module guarded; then the times kept and slow ones said.
    times: Times = read_times(settings.times)
    guarded: GuardedSuite = GuardedSuite(
        modules(found), times, floor=settings.floor
    )
    faulthandler.enable(file=sys.stderr)
    runner: unittest.TextTestRunner = unittest.TextTestRunner(
        verbosity=2 if settings.verbose else 1
    )
    result: unittest.TestResult = runner.run(guarded)
    line: str
    for line in guarded.slow_lines():
        print(line, file=sys.stderr)
    if settings.times is not None and guarded.ran:
        settings.times.parent.mkdir(parents=True, exist_ok=True)
        settings.times.write_text(
            times_text(guarded.updated()), encoding="utf-8"
        )
    return 0 if result.wasSuccessful() else 1


# A frame of `faulthandler`'s report: `  File "PATH", line N in NAME`.
FRAME: re.Pattern[str] = re.compile(r'File "(.*)", line (\d+) in (\S+)')


# Function `hung()`:
def hung(errors: str) -> str:
    """Say where a run hung, from what it wrote to standard error.

    Arguments:
    * `errors` (`str`): The run's standard error.

    Returns:
    * (`str`): `hung in FILE:LINE (NAME)`, the innermost frame of a
      test file (`test_*.py`) in the main thread's report, else of any
      file; `""` when it did not hang.
    """
    if HUNG_START not in errors:
        return ""
    report: str = errors[errors.rindex(HUNG_START) :]
    frames: list[re.Match[str]] = list(FRAME.finditer(report))
    tests: list[re.Match[str]] = [
        frame
        for frame in frames
        if Path(frame.group(1)).name.startswith("test_")
    ]
    chosen: list[re.Match[str]] = tests or frames
    if not chosen:
        return "hung"
    frame: re.Match[str] = chosen[0]
    return (
        f"hung in {Path(frame.group(1)).name}:{frame.group(2)}"
        f" ({frame.group(3)})"
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
