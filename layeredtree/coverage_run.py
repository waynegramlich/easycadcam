"""Measure how much of a part its own suites cover (`T.t~5` #S1, #S2).

```
python3 -m layeredtree.example coverage [--groups G,...] [--out DIR]
python3 -m easycadcam coverage [--groups G,...] [--out DIR]
python3 -m layeredtree.example coverage --worklist OTHER.cov
```

The part is the application's package (`layeredtree` for its
example, `easycadcam`).  Each of its test groups (`tests/GROUP/` at
the part's top, beside its package, `T.pr~6` #s88; the table editor's
is `tests/table_editor/`) runs in its own process under
`coverage.py`, offscreen, with no-op stand-ins for the editors and
browsers first on `PATH`; the groups' data are combined into
`DIR/PART.cov`, and the report counts only the part's own modules,
least covered first.  The SolidCraft and LinuxCNC groups can not run
here: every group runs, and one whose tests all skip themselves (no
SolidCraft, no LinuxCNC) is reported as not run, with why (`T.t~5`
#S7, #q24); skips in a group that ran are listed too.

Every run measures both parts, so that `--worklist` can list, for
each module of this part, the lines it misses that the other part's
suites reach: what is to be tested on this side.
"""

import argparse
import os
import re
import subprocess
import sys
import time
import tomllib
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import hang_guard, identity
from .packages import PACKAGES_DIRECTORY, require

# The programs the tests may start, replaced by ones doing nothing.
FAKES: tuple[str, ...] = (
    "code",
    "emacs",
    "firefox",
    "gvim",
    "kate",
    "konsole",
    "vim",
    "xdg-open",
)


# Class `Group`:
@dataclass(frozen=True, slots=True)
class Group:
    """A test group: a directory of test modules run as one process.

    Attributes:
    * `name` (`str`): Its name in the report (`fast`,
      `table_editor`).
    * `directory` (`Path`): Its directory.

    Constructor:
    * `Group(name, directory)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    directory: Path = field(init=True)


# Function `part_name()`:
def part_name() -> str:
    """Return the package of the application running.

    Returns:
    * (`str`): `layeredtree` or `easycadcam`.
    """
    return identity.current().main_module.split(".")[0]


# Function `sources()`:
def sources(top: Path, part: str) -> list[str]:
    """Return the directories every process measures: the part's
    package and `layeredtree`'s, so that the worklist can be made.

    Arguments:
    * `top` (`Path`): The part's top (`Identity.project`).
    * `part` (`str`): The part's package.

    Returns:
    * (`list[str]`): The directories, in name order, each once.
    """
    base: Path = Path(__file__).resolve().parent
    return sorted({str(base), str((top / part).resolve())})


# Function `tests_of()`:
def tests_of(top: Path) -> Path:
    """Return a part's `tests/`, beside its package at the part's top
    (`T.pr~6` #s88, #s77).

    Arguments:
    * `top` (`Path`): The part's top (`Identity.project`).

    Returns:
    * (`Path`): The directory.
    """
    return top / "tests"


# Function `groups()`:
def groups(tests: Path, chosen: Sequence[str] = ()) -> list[Group]:
    """Return a part's test groups, in name order.

    Arguments:
    * `tests` (`Path`): The part's `tests/` (`tests_of()`).
    * `chosen` (`Sequence[str]`): The groups to keep, by name; none
      for all (`T.t~5` #S7: those this computer can not run skip
      themselves, reported as not run).

    Returns:
    * (`list[Group]`): The groups holding test modules.
    """
    found: list[Group] = []
    directory: Path
    for directory in sorted(tests.iterdir()) if tests.is_dir() else []:
        if directory.is_dir() and any(directory.glob("test_*.py")):
            found.append(Group(directory.name, directory))
    if chosen:
        return [group for group in found if group.name in chosen]
    return found


# Function `fakes()`:
def fakes(out: Path) -> Path:
    """Make the directory of programs that do nothing.

    Arguments:
    * `out` (`Path`): Where the run's files go.

    Returns:
    * (`Path`): The directory, to go first on `PATH`.
    """
    directory: Path = out / "fakebin"
    directory.mkdir(parents=True, exist_ok=True)
    name: str
    for name in FAKES:
        fake: Path = directory / name
        fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        fake.chmod(0o755)
    return directory


# The data files every process writes, each with its own suffix.
DATA_NAME: str = "run.covdata"

# Started by every Python process of a run, so that the programs a
# test starts are measured too (`T.t~5` #S4, #o54): the `.pth` that
# `coverage` ships is not read from `PYTHONPATH`.
SITE_CUSTOMIZE: str = """\
# Written by `layeredtree.coverage_run`: every process measured.
import coverage

coverage.process_startup()
"""


# Function `measuring()`:
def measuring(out: Path, top: Path, part: str) -> tuple[Path, Path]:
    """Write what makes every process of a run measure itself.

    Arguments:
    * `out` (`Path`): Where the run's files go.
    * `top` (`Path`): The part's top.
    * `part` (`str`): The part's package.

    Returns:
    * (`tuple[Path, Path]`): The directory holding `sitecustomize.py`,
      and the settings (`COVERAGE_PROCESS_START`).
    """
    site: Path = out / "site"
    site.mkdir(parents=True, exist_ok=True)
    (site / "sitecustomize.py").write_text(SITE_CUSTOMIZE, encoding="utf-8")
    settings: Path = out / "coveragerc"
    settings.write_text(
        "\n".join(
            [
                "[run]",
                "parallel = True",
                # Which test reached each line: the affected tests
                # (`T.ge~4` #u39m).
                "dynamic_context = test_function",
                f"source = {','.join(sources(top, part))}",
                f"data_file = {out / 'groups' / DATA_NAME}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return site, settings


# Function `environment()`:
def environment(
    fake_directory: Path,
    site: Path | None = None,
    settings: Path | None = None,
) -> dict[str, str]:
    """Return the environment the groups run in.

    Arguments:
    * `fake_directory` (`Path`): The programs that do nothing.
    * `site` (`Path | None`): The directory of `sitecustomize.py`, to
      measure every process; `None` for the report alone.
    * `settings` (`Path | None`): The settings it reads.

    Returns:
    * (`dict[str, str]`): This one, with Qt offscreen (on a desktop
      the Qt suites may crash), the fakes first, and `coverage`
      importable.
    """
    changed: dict[str, str] = dict(os.environ)
    changed["QT_QPA_PLATFORM"] = "offscreen"
    changed["PATH"] = os.pathsep.join(
        [str(fake_directory), changed.get("PATH", "")]
    )
    changed["PYTHONPATH"] = os.pathsep.join(
        part
        for part in [
            "" if site is None else str(site),
            str(PACKAGES_DIRECTORY / "coverage"),
            changed.get("PYTHONPATH", ""),
        ]
        if part
    )
    if settings is not None:
        changed["COVERAGE_PROCESS_START"] = str(settings)
    return changed


# Function `group_command()`:
def group_command(group: Group, top: Path) -> list[str]:
    """Return the command line running one group; `sitecustomize.py`
    measures it (`measuring()`).

    Arguments:
    * `group` (`Group`): The group.
    * `top` (`Path`): The repository's top, where imports start.

    Returns:
    * (`list[str]`): The command.
    """
    # `-v`: each skip with its reason (`skips()`); under the hang
    # guard (`R.ltr`, `T.ge~4` #u39h).
    return guarded_command(
        sys.executable, group.directory, top, times_file(group.name)
    )


# Function `times_file()`:
def times_file(name: str) -> Path:
    """Return where the hang guard keeps a group's test times: one
    file per group, since the groups run at once.

    Arguments:
    * `name` (`str`): The group's name (`qt`; `venv_qt` for an
      install's).

    Returns:
    * (`Path`): `test_times/NAME.toml` in the part's home
      (`~/.NAME/`).
    """
    return identity.current().cache_directory() / "test_times" / f"{name}.toml"


# Class `Job`:
@dataclass(frozen=True, slots=True)
class Job:
    """A command to run beside others.

    Attributes:
    * `name` (`str`): Its name.
    * `command` (`list[str]`): Its command line.
    * `directory` (`Path`): Where it runs.
    * `settings` (`dict[str, str]`): Its environment.

    Constructor:
    * `Job(name, command, directory, settings)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    command: list[str] = field(init=True)
    directory: Path = field(init=True)
    settings: dict[str, str] = field(init=True)


# Class `Run`:
@dataclass(frozen=True, slots=True)
class Run:
    """How a `Job` ran.

    Attributes:
    * `name` (`str`): The job's name.
    * `seconds` (`float`): How long it ran.
    * `code` (`int`): Its exit status.
    * `output` (`str`): Its standard output.
    * `errors` (`str`): Its standard error.

    Constructor:
    * `Run(name, seconds, code, output, errors)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    seconds: float = field(init=True)
    code: int = field(init=True)
    output: str = field(init=True)
    errors: str = field(init=True)


# Function `run_job()`:
def run_job(job: Job) -> Run:
    """Run a job, timing it.

    Arguments:
    * `job` (`Job`): The job.

    Returns:
    * (`Run`): How it ran.
    """
    start: float = time.monotonic()
    done: subprocess.CompletedProcess[str] = subprocess.run(
        job.command,
        cwd=job.directory,
        env=job.settings,
        capture_output=True,
        text=True,
        check=False,
    )
    return Run(
        job.name,
        time.monotonic() - start,
        done.returncode,
        done.stdout,
        done.stderr,
    )


# Function `run_parallel()`:
def run_parallel(jobs: Sequence[Job]) -> list[Run]:
    """Run jobs at once, as many as the computer has processors
    (`R.ltr`, `T.ge~4` #u39l).

    Arguments:
    * `jobs` (`Sequence[Job]`): The jobs.

    Returns:
    * (`list[Run]`): How each ran, in the jobs' order.
    """
    if not jobs:
        return []
    workers: int = max(1, min(len(jobs), os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(run_job, jobs))


# Function `guarded_command()`:
def guarded_command(
    python: str,
    directory: Path | None,
    top: Path,
    times: Path,
    names: Sequence[str] = (),
) -> list[str]:
    """Return the command line running tests under the hang guard
    (`hang_guard.py`, run as a file, so that any install runs it).

    Arguments:
    * `python` (`str`): The Python to run.
    * `directory` (`Path | None`): The tests' directory, all found
      in it run; `None` to run `names`.
    * `top` (`Path`): Where imports start.
    * `times` (`Path`): The guard's times file.
    * `names` (`Sequence[str]`): The test modules to run, when no
      directory.

    Returns:
    * (`list[str]`): The command.
    """
    chosen: list[str] = (
        list(names) if directory is None else ["-s", str(directory)]
    )
    return [
        python,
        "-B",
        "-P",
        hang_guard.__file__,
        "-v",
        "--times",
        str(times),
        "-t",
        str(top),
        *chosen,
    ]


# Function `coverage_command()`:
def coverage_command(*words: str) -> list[str]:
    """Return a `coverage` command line.

    Arguments:
    * `words` (`str`): Its words after `coverage`.

    Returns:
    * (`list[str]`): The command.
    """
    return [sys.executable, "-m", "coverage", *words]


# Function `run_groups()`:
def run_groups(
    part: str, chosen: Sequence[str], out: Path
) -> tuple[Path, list[str]]:
    """Run a part's groups, combine their data, and report.

    Arguments:
    * `part` (`str`): The part's package.
    * `chosen` (`Sequence[str]`): The groups to run (none: all).
    * `out` (`Path`): Where the run's files go.

    Returns:
    * (`tuple[Path, list[str]]`): The combined data file, and one line
      per group: its name, seconds, and how it ended.
    """
    # Each group alone, its data apart.
    top: Path = identity.current().project
    data_directory: Path = out / "groups"
    data_directory.mkdir(parents=True, exist_ok=True)
    old: Path
    for old in data_directory.glob(f"{DATA_NAME}*"):
        old.unlink()
    site: Path
    rc_file: Path
    site, rc_file = measuring(out, top, part)
    settings: dict[str, str] = environment(fakes(out), site, rc_file)
    found: list[Group] = groups(tests_of(top), chosen)
    runs: list[Run] = run_parallel(
        [
            Job(group.name, group_command(group, top), top, settings)
            for group in found
        ]
    )
    lines: list[str] = []
    run: Run
    for run in runs:
        (out / f"{run.name}.log").write_text(
            run.output + run.errors, encoding="utf-8"
        )
        ending: str = outcome(run.errors, run.code)
        lines.append(f"{run.name}: {run.seconds:.0f} s, {ending}")

    # Combined, kept apart from the groups' files.
    combined: Path = out / f"{part}.cov"
    combined.unlink(missing_ok=True)
    subprocess.run(
        coverage_command(
            "combine",
            "--keep",
            f"--data-file={combined}",
            *sorted(
                str(each) for each in data_directory.glob(f"{DATA_NAME}.*")
            ),
        ),
        cwd=top,
        env=environment(fakes(out)),
        capture_output=True,
        check=False,
    )
    return combined, lines


# Function `ended()`:
def ended(errors: str, code: int) -> str:
    """Say how a group's run ended.

    Arguments:
    * `errors` (`str`): What it wrote to standard error.
    * `code` (`int`): Its exit status.

    Returns:
    * (`str`): Where it hung (`hang_guard.hung()`), else its last
      `OK` or `FAILED` line, else the status.
    """
    where: str = hang_guard.hung(errors)
    if where:
        return where
    line: str
    for line in reversed(errors.splitlines()):
        if line.startswith(("OK", "FAILED")):
            return line
    return f"no result (exit {code})"


# A skip as `unittest -v` writes it: `NAME (PLACE) ... skipped 'WHY'`.
SKIP_LINE: re.Pattern[str] = re.compile(r" \.\.\. skipped '(.*)'$")

# How many tests a run had: `Ran N tests in S`.
RAN_LINE: re.Pattern[str] = re.compile(r"^Ran (\d+) tests? in ", re.MULTILINE)

# The start of a group's ending when none of its tests ran.
NOT_RUN: str = "not run: "


# Function `skips()`:
def skips(errors: str) -> dict[str, int]:
    """Return why a group's tests were skipped, each with how many.

    Arguments:
    * `errors` (`str`): What `unittest -v` wrote to standard error.

    Returns:
    * (`dict[str, int]`): Each reason and its count, in the order
      first seen.
    """
    counts: dict[str, int] = {}
    line: str
    for line in errors.splitlines():
        found: re.Match[str] | None = SKIP_LINE.search(line)
        if found:
            counts[found.group(1)] = counts.get(found.group(1), 0) + 1
    return counts


# Function `outcome()`:
def outcome(errors: str, code: int) -> str:
    """Say how a group's run ended, its skips with why (`T.t~5` #S7):
    a group all of whose tests skipped is not run, never passed.

    Arguments:
    * `errors` (`str`): What `unittest -v` wrote to standard error.
    * `code` (`int`): Its exit status.

    Returns:
    * (`str`): `ended()`'s ending, then its skips; or `NOT_RUN` and
      why.
    """
    ending: str = ended(errors, code)
    counts: dict[str, int] = skips(errors)
    if not counts:
        return ending
    why: str = "; ".join(
        f"{reason} ({count})" for reason, count in counts.items()
    )
    ran: re.Match[str] | None = RAN_LINE.search(errors)
    total: int = int(ran.group(1)) if ran else 0
    if ending.startswith("OK") and sum(counts.values()) >= total:
        return NOT_RUN + why
    return f"{ending}; skipped: {why}"


# Function `ending_of()`:
def ending_of(line: str) -> str:
    """Return a group's ending from its line.

    Arguments:
    * `line` (`str`): `NAME: SECONDS s, ENDING` (`run_groups()`).

    Returns:
    * (`str`): Its `ENDING` (which may hold commas of its own).
    """
    return line.partition(" s, ")[2]


# Function `not_run()`:
def not_run(line: str) -> bool:
    """Tell whether a group's line says none of its tests ran.

    Arguments:
    * `line` (`str`): `NAME: SECONDS s, ENDING` (`run_groups()`).

    Returns:
    * (`bool`): Whether its ending starts `NOT_RUN`.
    """
    return ending_of(line).startswith(NOT_RUN)


# Function `passed()`:
def passed(line: str) -> bool:
    """Tell whether a group's line says it passed.

    Arguments:
    * `line` (`str`): `NAME: SECONDS s, ENDING` (`run_groups()`).

    Returns:
    * (`bool`): Whether its ending is `OK`, skips or not.
    """
    return ending_of(line).startswith("OK")


# Function `report()`:
def report(part: str, combined: Path, out: Path) -> str:
    """Report a part's own modules, least covered first, and write
    the HTML pages; its parked modules are left out (#q31).

    Arguments:
    * `part` (`str`): The part's package.
    * `combined` (`Path`): The combined data file.
    * `out` (`Path`): Where the run's files go.

    Returns:
    * (`str`): The report's text, the parked modules listed after it.
    """
    top: Path = identity.current().project
    settings: dict[str, str] = environment(fakes(out))
    parked: dict[str, str] = parked_of(tests_of(top))
    only: list[str] = [
        f"--include={part}/*",
        "--omit=" + ",".join(["*/tests/*", *parked]),
    ]
    done: subprocess.CompletedProcess[str] = subprocess.run(
        coverage_command(
            "report", f"--data-file={combined}", "--sort=cover", *only
        ),
        cwd=top,
        env=settings,
        capture_output=True,
        text=True,
        check=False,
    )
    subprocess.run(
        coverage_command(
            "html",
            f"--data-file={combined}",
            "-d",
            str(out / "html"),
            *only,
        ),
        cwd=top,
        env=settings,
        capture_output=True,
        check=False,
    )
    return done.stdout + parked_lines(parked)


# Function `parked_lines()`:
def parked_lines(parked: dict[str, str]) -> str:
    """Say which modules a report leaves out, and why.

    Arguments:
    * `parked` (`dict[str, str]`): Each parked module's path and why.

    Returns:
    * (`str`): A line per module after a heading; "" when none.
    """
    if not parked:
        return ""
    return "\nParked, left out of the numbers:\n" + "".join(
        f"* {module}: {why}\n" for module, why in sorted(parked.items())
    )


# Function `gaps()`:
def gaps(
    missed: dict[str, set[int]], reached: dict[str, set[int]]
) -> list[tuple[str, int, int]]:
    """Return, for each module, the lines this part's suites miss that
    the other part's reach, most first.

    Arguments:
    * `missed` (`dict[str, set[int]]`): Each module's statements this
      part's suites miss.
    * `reached` (`dict[str, set[int]]`): Each module's lines the other
      part's suites run.

    Returns:
    * (`list[tuple[str, int, int]]`): Each module with a gap: its
      name, the lines only the other part reaches, and those missed
      by both.
    """
    rows: list[tuple[str, int, int]] = []
    name: str
    lines: set[int]
    for name, lines in missed.items():
        other: set[int] = lines & reached.get(name, set())
        if other:
            rows.append((name, len(other), len(lines - other)))
    rows.sort(key=gap_order)
    return rows


# Function `gap_order()`:
def gap_order(row: tuple[str, int, int]) -> tuple[int, str]:
    """Order the worklist: the biggest gap first, then by name.

    Arguments:
    * `row` (`tuple[str, int, int]`): A module's row.

    Returns:
    * (`tuple[int, str]`): Its key.
    """
    return -row[1], row[0]


# Function `worklist()`:
def worklist(part: str, own: Path, other: Path) -> str:
    """Return the worklist: per module of this part, the statements
    only the other part's suites reach.

    Arguments:
    * `part` (`str`): This part's package.
    * `own` (`Path`): This part's combined data file.
    * `other` (`Path`): The other part's.

    Returns:
    * (`str`): A Markdown table, most first.
    """
    missed: dict[str, set[int]]
    reached: dict[str, set[int]]
    missed, reached = module_lines(part, own, other)
    rows: list[str] = [
        "| Module | Only the other side | Missed by both |",
        "|---|---|---|",
    ]
    found: list[tuple[str, int, int]] = gaps(missed, reached)
    name: str
    only: int
    both: int
    for name, only, both in found:
        rows.append(f"| `{name}` | {only} | {both} |")
    rows.append(f"| **all** | {sum(row[1] for row in found)} | |")
    return "\n".join(rows)


# Function `module_lines()`:
def module_lines(
    part: str, own: Path, other: Path
) -> tuple[dict[str, set[int]], dict[str, set[int]]]:
    """Return, per module of this part, the statements its suites
    miss, and the lines the other part's suites run.

    Arguments:
    * `part` (`str`): This part's package.
    * `own` (`Path`): This part's combined data file.
    * `other` (`Path`): The other part's.

    Returns:
    * (`tuple[dict[str, set[int]], dict[str, set[int]]]`): Both, by
      the module's path from the repository's top.
    """
    # Imported here: `coverage` is installed by `require()`.
    require("coverage")
    # pylint: disable-next=import-outside-toplevel
    import coverage

    top: Path = identity.current().project
    measured: coverage.Coverage = coverage.Coverage(data_file=str(own))
    measured.load()
    theirs: coverage.CoverageData = coverage.CoverageData(basename=str(other))
    theirs.read()
    missed: dict[str, set[int]] = {}
    reached: dict[str, set[int]] = {}
    path: Path
    for path in sorted((top / part).rglob("*.py")):
        if "tests" in path.relative_to(top).parts:
            continue
        name: str = str(path.relative_to(top))
        missed[name] = set(measured.analysis2(str(path))[3])
        reached[name] = set(theirs.lines(str(path)) or [])
    return missed, reached


# The file in a part's `tests/` holding the coverage its own suites
# must keep (`T.t~5` #S8): `mark = PERCENT`, raised as tests move.
MARK_FILE: str = "coverage.toml"


# Function `mark_of()`:
def mark_of(tests: Path) -> float:
    """Return the coverage a part's own suites must keep.

    Arguments:
    * `tests` (`Path`): The part's `tests/` (`tests_of()`).

    Returns:
    * (`float`): The percent; 0 when the part keeps none.
    """
    kept: Path = tests / MARK_FILE
    if not kept.is_file():
        return 0.0
    with kept.open("rb") as file:
        mark: object = tomllib.load(file).get("mark", 0)
    return float(mark) if isinstance(mark, (int, float)) else 0.0


# Function `parked_of()`:
def parked_of(tests: Path) -> dict[str, str]:
    """Return the modules a part keeps but leaves out of its numbers
    (#q31): `[[parked]]` entries of `tests/coverage.toml`, each a
    `module` (its path from the part's top) and `why`.

    Arguments:
    * `tests` (`Path`): The part's `tests/` (`tests_of()`).

    Returns:
    * (`dict[str, str]`): Each parked module's path and why.

    Raises:
    * `ValueError`: when an entry lacks its module or its reason.
    """
    kept: Path = tests / MARK_FILE
    if not kept.is_file():
        return {}
    with kept.open("rb") as file:
        entries: object = tomllib.load(file).get("parked", [])
    parked: dict[str, str] = {}
    entry: object
    for entry in entries if isinstance(entries, list) else []:
        module: object = (
            entry.get("module") if isinstance(entry, dict) else None
        )
        why: object = entry.get("why") if isinstance(entry, dict) else None
        if not (isinstance(module, str) and module):
            raise ValueError(f"{kept}: a parked entry has no `module`.")
        if not (isinstance(why, str) and why):
            raise ValueError(f"{kept}: parked `{module}` says no `why`.")
        parked[module] = why
    return parked


# Function `total_percent()`:
def total_percent(text: str) -> float:
    """Return the total coverage a report gives.

    Arguments:
    * `text` (`str`): `coverage report`'s text.

    Returns:
    * (`float`): Its `TOTAL` line's percent; -1 when it has none.
    """
    found: re.Match[str] | None = re.search(
        r"^TOTAL\s.*?(\d+(?:\.\d+)?)%\s*$", text, re.MULTILINE
    )
    return float(found.group(1)) if found else -1.0


# Function `under_mark()`:
def under_mark(text: str, mark: float) -> str:
    """Say why a run falls short of its part's mark (`T.t~5` #S8).

    Arguments:
    * `text` (`str`): `coverage report`'s text.
    * `mark` (`float`): The part's mark.

    Returns:
    * (`str`): Why; "" when the run keeps it.
    """
    total: float = total_percent(text)
    if total < 0:
        return "No total in the report: the run failed."
    if total < mark:
        return f"Coverage {total:g}% is under the mark, {mark:g}%."
    return ""


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Run the command.

    Arguments:
    * `arguments` (`Sequence[str]`): Its command line, without the
      program's name.

    Returns:
    * (`int`): 0; 1 when a group failed or the part's coverage is
      under its mark.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="coverage",
        description="Measure how much of a part its own suites cover.",
    )
    parser.add_argument("--groups", default="", help="G1,G2,...")
    parser.add_argument("--out", default="", help="where files go")
    parser.add_argument(
        "--worklist", default="", help="the other part's data file"
    )
    options: argparse.Namespace = parser.parse_args(list(arguments))
    part: str = part_name()
    top: Path = identity.current().project
    out: Path = (
        Path(options.out) if options.out else top / "scratch" / "coverage"
    ) / part
    out.mkdir(parents=True, exist_ok=True)

    # The worklist from data already made.
    if options.worklist:
        print(worklist(part, out / f"{part}.cov", Path(options.worklist)))
        return 0

    # A run: the groups, then the report.
    require("coverage")
    chosen: list[str] = [name for name in options.groups.split(",") if name]
    combined: Path
    lines: list[str]
    combined, lines = run_groups(part, chosen, out)
    text: str = report(part, combined, out)
    (out / "report.txt").write_text(
        "\n".join([*lines, "", text]), encoding="utf-8"
    )
    print("\n".join(lines))
    print(text)
    print(f"Data {combined}; pages {out / 'html' / 'index.html'}")

    # Groups this computer can not run, said, never a failure (#S7).
    absent: list[str] = [line for line in lines if not_run(line)]
    if absent:
        print("\n".join(f"Not run here: {line}" for line in absent))

    # The guard: every group passed, and the mark kept (#S8).
    failed: list[str] = [
        line for line in lines if not passed(line) and not not_run(line)
    ]
    short: str = under_mark(text, mark_of(tests_of(top)))
    if failed or short:
        print("\n".join([*(f"Failed: {line}" for line in failed), short]))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
