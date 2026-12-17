"""Run only the tests that the changed files affect (`T.ge~4` #S16,
#u39m; `R.ltr`).

```
python3 -m layeredtree.example affected [--list] [FILE...]
python3 -m easycadcam affected [--list] [FILE...]
```

The files are those named, else the part's Python files changed
since the last commit (`git`, new ones included).  A changed test
module is affected itself; a changed module of the part is affected
through the tests that ran its lines in the last coverage run (`python3
-m APPLICATION coverage`, which records each line's test), or, when
that run did not reach it (or there was none), through the test
modules that name it.  The affected modules run under the hang guard,
each group's at once (`coverage_run.run_parallel()`); `--list` only
lists them.
"""

import argparse
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterable, Sequence
from pathlib import Path

from . import coverage_run, identity
from .packages import require


# Function `changed_files()`:
def changed_files(top: Path) -> list[Path]:
    """Return the part's Python files changed since the last commit.

    Arguments:
    * `top` (`Path`): The part's top.

    Returns:
    * (`list[Path]`): Each file changed, staged or new (not ignored),
      under `top`, in name order; none outside a `git` checkout.
    """
    names: set[str] = set()
    command: list[str]
    for command in (
        ["git", "diff", "--name-only", "--relative", "HEAD", "--", "."],
        ["git", "ls-files", "--others", "--exclude-standard", "--", "."],
    ):
        # Outside a checkout, `git` fails, printing nothing.
        done: subprocess.CompletedProcess[str] = subprocess.run(
            command, cwd=top, capture_output=True, text=True, check=False
        )
        names.update(done.stdout.split())
    return sorted(
        (top / name).resolve()
        for name in names
        if name.endswith(".py") and (top / name).is_file()
    )


# Function `test_modules()`:
def test_modules(top: Path) -> dict[str, Path]:
    """Return the part's test modules by their dotted names.

    Arguments:
    * `top` (`Path`): The part's top (its `tests/` there).

    Returns:
    * (`dict[str, Path]`): `tests.GROUP.test_NAME` and its file, for
      every group's `test_*.py`.
    """
    found: dict[str, Path] = {}
    group: coverage_run.Group
    for group in coverage_run.groups(coverage_run.tests_of(top)):
        path: Path
        for path in sorted(group.directory.glob("test_*.py")):
            found[f"tests.{group.name}.{path.stem}"] = path.resolve()
    return found


# Function `tests_by_file()`:
def tests_by_file(data_file: Path) -> dict[Path, set[str]]:
    """Return, per measured file, the tests that ran its lines.

    Arguments:
    * `data_file` (`Path`): A combined coverage data file whose run
      recorded each line's test (`dynamic_context = test_function`).

    Returns:
    * (`dict[Path, set[str]]`): Each file and its tests' ids (an
      import's lines, run by no test, give none); empty when there is
      no data.
    """
    if not data_file.is_file():
        return {}
    require("coverage")
    # pylint: disable-next=import-outside-toplevel
    import coverage

    data: coverage.CoverageData = coverage.CoverageData(
        basename=str(data_file)
    )
    data.read()
    found: dict[Path, set[str]] = {}
    name: str
    for name in data.measured_files():
        tests: set[str] = {
            context
            for contexts in data.contexts_by_lineno(name).values()
            for context in contexts
            if context
        }
        found[Path(name).resolve()] = tests
    return found


# Function `module_of()`:
def module_of(test: str, modules: Iterable[str]) -> str:
    """Return the test module holding a test.

    Arguments:
    * `test` (`str`): The test's id (`tests.qt.test_x.Case.test_y`).
    * `modules` (`Iterable[str]`): The test modules' names.

    Returns:
    * (`str`): The longest of `modules` that `test` is in; `""` for
      none.
    """
    holding: list[str] = [
        module for module in modules if test.startswith(module + ".")
    ]
    return max(holding, key=len, default="")


# Function `naming()`:
def naming(path: Path, modules: dict[str, Path]) -> set[str]:
    """Return the test modules whose text names a module.

    Arguments:
    * `path` (`Path`): The module's file.
    * `modules` (`dict[str, Path]`): The test modules and their files.

    Returns:
    * (`set[str]`): Those naming its stem as a word.
    """
    word: re.Pattern[str] = re.compile(rf"\b{re.escape(path.stem)}\b")
    return {
        module
        for module, file in modules.items()
        if word.search(file.read_text(encoding="utf-8"))
    }


# Function `affected()`:
def affected(
    changed: Iterable[Path],
    modules: dict[str, Path],
    by_file: dict[Path, set[str]],
) -> dict[str, str]:
    """Return the test modules that changed files affect, and why.

    Arguments:
    * `changed` (`Iterable[Path]`): The changed files (resolved).
    * `modules` (`dict[str, Path]`): The test modules and their files.
    * `by_file` (`dict[Path, set[str]]`): Each measured file's tests.

    Returns:
    * (`dict[str, str]`): Each affected test module, in name order,
      and the first changed file that made it so (`FILE (how)`).
    """
    files: dict[Path, str] = {file: module for module, file in modules.items()}
    found: dict[str, str] = {}
    path: Path
    for path in changed:
        reached: set[str]
        how: str
        if path in files:
            reached, how = {files[path]}, "changed"
        else:
            tests: set[str] = by_file.get(path, set())
            reached = {module_of(test, modules) for test in tests} - {""}
            how = "covered"
            if not reached:
                reached, how = naming(path, modules), "named"
        module: str
        for module in reached:
            found.setdefault(module, f"{path.name} ({how})")
    return dict(sorted(found.items()))


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """List or run the affected tests.

    Arguments:
    * `arguments` (`Sequence[str]`): The command line, without the
      program's name.

    Returns:
    * (`int`): 0 when every affected group passed (or only listed);
      1 when one failed, or the part is not a checkout.
    """
    # What changed, and what that reaches.
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="affected",
        description="Run only the tests the changed files affect.",
    )
    parser.add_argument("--list", action="store_true", help="only list")
    parser.add_argument("files", nargs="*", type=Path)
    options: argparse.Namespace = parser.parse_args(list(arguments))
    top: Path = identity.current().project

    # Only a checkout has tests to run, coverage data and a place to
    # keep logs: an installed part has none of them (#u90).
    if not (top / "tests").is_dir():
        print(
            f"affected needs a checkout of the part: no `tests/` at {top}",
            file=sys.stderr,
        )
        return 1
    part: str = coverage_run.part_name()
    changed: list[Path] = (
        [file.resolve() for file in options.files]
        if options.files
        else changed_files(top)
    )
    data_file: Path = top / "scratch" / "coverage" / part / f"{part}.cov"
    found: dict[str, str] = affected(
        changed, test_modules(top), tests_by_file(data_file)
    )
    module: str
    why: str
    for module, why in found.items():
        print(f"{module}: {why}")
    if not data_file.is_file():
        print(f"No coverage data ({data_file}): only names were used.")
    if options.list or not found:
        return 0

    return run_affected(top, found)


# Function `run_affected()`:
def run_affected(top: Path, found: Iterable[str]) -> int:
    """Run test modules under the hang guard, each group's in one
    process, the groups at once.

    Arguments:
    * `top` (`Path`): The part's top.
    * `found` (`Iterable[str]`): The test modules (`tests.GROUP.NAME`).

    Returns:
    * (`int`): 0 when every group passed, else 1.
    """
    # Each group's modules together.
    by_group: dict[str, list[str]] = {}
    module: str
    for module in found:
        by_group.setdefault(module.split(".")[1], []).append(module)
    settings: dict[str, str] = coverage_run.environment(
        coverage_run.fakes(top / "scratch" / "affected")
    )
    runs: list[coverage_run.Run] = coverage_run.run_parallel(
        [
            coverage_run.Job(
                group,
                coverage_run.guarded_command(
                    sys.executable,
                    None,
                    top,
                    # Their own times: a few modules alone run much
                    # faster than in a whole group (`T.ge~4` #u55).
                    coverage_run.times_file(f"affected_{group}"),
                    names,
                ),
                top,
                settings,
            )
            for group, names in by_group.items()
        ]
    )
    # Each run's output kept, so that a failure seen once can be read
    # (`T.ge~4` #u53).
    logs: Path = keep_logs(top / "scratch" / "affected" / "logs", runs)
    run: coverage_run.Run
    failed: bool = False
    for run in runs:
        ending: str = coverage_run.outcome(run.errors, run.code)
        print(f"{run.name}: {run.seconds:.0f} s, {ending}")
        if not ending.startswith("OK"):
            failed = True
            print(run.errors[-4000:], file=sys.stderr)
    print(f"Logs: {logs}")
    return 1 if failed else 0


# How many runs' logs `affected` keeps (`T.ge~4` #u53).
KEPT_RUNS: int = 5


# Function `keep_logs()`:
def keep_logs(
    logs: Path, runs: Sequence[coverage_run.Run], *, stamp: str = ""
) -> Path:
    """Write a run's groups' output into a directory of its own under
    `logs`, and remove all but the newest `KEPT_RUNS` runs' (#u53).

    Arguments:
    * `logs` (`Path`): Where the runs' directories are.
    * `runs` (`Sequence[coverage_run.Run]`): The groups' runs.
    * `stamp` (`str`): The directory's name; "" for the time now
      (`YYYY-MM-DD_HH-MM-SS`, so that names sort by time).

    Returns:
    * (`Path`): The run's directory.
    """
    # This run's, each group's output and errors in one file.
    made: Path = logs / (stamp or time.strftime("%Y-%m-%d_%H-%M-%S"))
    made.mkdir(parents=True, exist_ok=True)
    run: coverage_run.Run
    for run in runs:
        (made / f"{run.name}.log").write_text(
            run.output + run.errors, encoding="utf-8"
        )

    # The oldest purged.
    old: Path
    for old in sorted(path for path in logs.iterdir() if path.is_dir())[
        :-KEPT_RUNS
    ]:
        shutil.rmtree(old)
    return made


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
