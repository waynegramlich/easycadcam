"""The daily release check: does a release of this part run, on every
path the design rules' Running section promises (`T.pr~6` #S6, #s89d,
#s98)?

```
python3 -m layeredtree.example release_check [--worktree] [--groups G,...]
python3 -m easycadcam release_check [--worktree] [--groups G,...]
```

Run from the part's top.  It works on the part as its own repository
(`release.part_copy()`, as the split will make it, #s97; without
its guests, the parts that will split off from it, #u15), `HEAD` or,
with `--worktree`, the working tree, and:

1. builds its sdist and wheel (`uv build`, the wheel from the sdist)
   and checks them (`uvx twine check`); for an application,
   `layeredtree`'s too, from the checkout it runs from, since
   `layeredtree` is not on PyPI (#s98, #k81);
2. `venv`: installs the wheel into a fresh virtual environment, from
   the wheels just built alone (`--no-index --find-links`), and runs
   the test groups against it;
3. `zip`: unpacks the `.zip` GitHub would serve (`git archive`, inside
   `NAME-main/`) and runs the test groups there with plain `python3`,
   an application finding `layeredtree` as the wheel just built
   (`$LAYEREDTREE_WHEELS`, `easycadcam/bootstrap.py`);
4. `pyz`: generates `NAME.pyz` from there (`python3 NAME.py
   --generate-zipapp=FILE`), runs it once, and runs the test groups on the
   package it copied out (`layeredtree.zipapps`).

The test groups (`fast` and `qt` unless `--groups` names others) run
offscreen, from a copy of the part without its package where the
package is installed, so that they import the installed one.  Nothing
is uploaded.  The files go to the part's home, `~/.NAME/release_check/`
(`--out DIR`: `DIR/PART/`): `report.txt`, `steps.log`, a log per path
and group.  A group that fails is said, and the check returns 1.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
import tomllib
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import layeredtree

from . import coverage_run, identity, release

# The groups run on each path unless others are named.
DEFAULT_GROUPS: tuple[str, ...] = ("fast", "qt")


# Class `Install`:
@dataclass(frozen=True, slots=True)
class Install:
    """One way a release is run, and where its tests run from.

    Attributes:
    * `name` (`str`): `venv`, `zip` or `pyz`.
    * `python` (`Path`): The Python that runs the tests.
    * `top` (`Path`): Where they run from, holding `tests/`.
    * `path` (`str`): What goes first on `PYTHONPATH` (or `""`).

    Constructor:
    * `Install(name, python, top, path)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    python: Path = field(init=True)
    top: Path = field(init=True)
    path: str = field(init=True)


# Function `run()`:
def run(
    command: Sequence[str | Path],
    where: Path,
    log: Path,
    settings: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a command, its output kept in a log, failing on an error.

    Arguments:
    * `command` (`Sequence[str | Path]`): The command.
    * `where` (`Path`): Where it runs.
    * `log` (`Path`): The file its output is added to.
    * `settings` (`dict[str, str] | None`): Its environment (`None`:
      this one).

    Returns:
    * (`subprocess.CompletedProcess[str]`): How it ended.

    Raises:
    * `subprocess.CalledProcessError`: When it fails.
    """
    done: subprocess.CompletedProcess[str] = subprocess.run(
        [str(word) for word in command],
        cwd=where,
        env=settings,
        capture_output=True,
        text=True,
        check=False,
    )
    with log.open("a", encoding="utf-8") as written:
        written.write(f"$ {' '.join(str(word) for word in command)}\n")
        written.write(done.stdout + done.stderr)
    done.check_returncode()
    return done


# Function `built()`:
def built(repository: Path, dist: Path, log: Path) -> Path:
    """Build a repository's sdist and wheel (`uv build`) and check them
    (`uvx twine check`).

    Arguments:
    * `repository` (`Path`): The repository (a scratch copy).
    * `dist` (`Path`): Where they go.
    * `log` (`Path`): The log.

    Returns:
    * (`Path`): The wheel.

    Raises:
    * `subprocess.CalledProcessError`: When either fails.
    """
    with (repository / "pyproject.toml").open("rb") as file:
        name: str = tomllib.load(file)["project"]["name"]
    run(["uv", "build", "--out-dir", dist, "."], repository, log)
    wheels: list[Path] = sorted(dist.glob(f"{name}-*.whl"))
    sdists: list[Path] = sorted(dist.glob(f"{name}-*.tar.gz"))
    run(["uvx", "twine", "check", wheels[-1], sdists[-1]], repository, log)
    return wheels[-1]


# Function `base_checkout()`:
def base_checkout() -> Path:
    """Return the checkout of the `layeredtree` running, whose wheel an
    application's check needs.

    Returns:
    * (`Path`): Its top, holding `layeredtree`'s `pyproject.toml`.

    Raises:
    * `OSError`: When `layeredtree` does not run from a checkout.
    """
    top: Path = Path(layeredtree.__file__).resolve().parents[1]
    project: Path = top / "pyproject.toml"
    if project.is_file():
        with project.open("rb") as file:
            if tomllib.load(file)["project"]["name"] == "layeredtree":
                return top
    raise OSError(f"layeredtree does not run from a checkout ({top})")


# Function `tests_only()`:
def tests_only(repository: Path, package: str, into: Path) -> Path:
    """Copy a part without its package (nor its launcher `NAME.py`,
    nor what a build left), for tests that must import the package
    installed elsewhere.

    Arguments:
    * `repository` (`Path`): The part's repository.
    * `package` (`str`): Its package's name.
    * `into` (`Path`): The copy, made afresh.

    Returns:
    * (`Path`): The copy.
    """
    shutil.rmtree(into, ignore_errors=True)

    # Function `left_out()`:
    def left_out(directory: str, names: list[str]) -> set[str]:
        """Return what `copytree()` passes over in a directory."""
        top: bool = Path(directory) == repository
        return {
            name
            for name in names
            if name == ".git"
            or name.endswith(".egg-info")
            or (top and name in (package, f"{package}.py", "build"))
        }

    shutil.copytree(repository, into, ignore=left_out)
    return into


# Function `unzipped()`:
def unzipped(repository: Path, package: str, into: Path, log: Path) -> Path:
    """Unpack the `.zip` GitHub would serve of a repository.

    Arguments:
    * `repository` (`Path`): The repository.
    * `package` (`str`): Its package's name (`NAME-main/` inside).
    * `into` (`Path`): Where it is unpacked, made afresh.
    * `log` (`Path`): The log.

    Returns:
    * (`Path`): Its top, `NAME-main/`.
    """
    shutil.rmtree(into, ignore_errors=True)
    into.mkdir(parents=True)
    archive: Path = into / f"{package}-main.zip"
    run(
        [
            "git",
            "archive",
            "--format=zip",
            f"--prefix={package}-main/",
            "-o",
            archive,
            "HEAD",
        ],
        repository,
        log,
    )
    # Each file's mode kept, as `unzip` keeps it (`zipfile` does not):
    # the launcher `NAME.py` is executable.
    with zipfile.ZipFile(archive) as unpacked:
        unpacked.extractall(into)
        member: zipfile.ZipInfo
        for member in unpacked.infolist():
            mode: int = member.external_attr >> 16 & 0o777
            if mode and not member.is_dir():
                (into / member.filename).chmod(mode)
    return into / f"{package}-main"


# Function `group_lines()`:
def group_lines(
    install: Install,
    chosen: Sequence[str],
    settings: dict[str, str],
    out: Path,
) -> list[str]:
    """Run test groups on one install.

    Arguments:
    * `install` (`Install`): The install.
    * `chosen` (`Sequence[str]`): The groups' names.
    * `settings` (`dict[str, str]`): The environment.
    * `out` (`Path`): Where each group's log goes.

    Returns:
    * (`list[str]`): One line per group, `PATH GROUP: SECONDS s,
      ENDING` (`coverage_run.outcome()`).
    """
    changed: dict[str, str] = dict(settings)
    if install.path:
        changed["PYTHONPATH"] = os.pathsep.join(
            [install.path, changed.get("PYTHONPATH", "")]
        )
    # The groups at once, each under the hang guard (`R.ltr`).
    found: list[coverage_run.Group] = coverage_run.groups(
        install.top / "tests", chosen
    )
    runs: list[coverage_run.Run] = coverage_run.run_parallel(
        [
            coverage_run.Job(
                group.name,
                coverage_run.guarded_command(
                    str(install.python),
                    group.directory,
                    install.top,
                    coverage_run.times_file(f"{install.name}_{group.name}"),
                ),
                install.top,
                changed,
            )
            for group in found
        ]
    )
    lines: list[str] = []
    each: coverage_run.Run
    for each in runs:
        (out / f"{install.name}_{each.name}.log").write_text(
            each.output + each.errors, encoding="utf-8"
        )
        ending: str = coverage_run.outcome(each.errors, each.code)
        lines.append(
            f"{install.name} {each.name}: {each.seconds:.0f} s, {ending}"
        )
    return lines


# Function `installs()`:
def installs(
    repository: Path, package: str, dist: Path, work: Path, log: Path
) -> list[Install]:
    """Make the three installs of a part: a virtual environment, the
    `.zip` unpacked, and the `.pyz`.

    Arguments:
    * `repository` (`Path`): The part's repository.
    * `package` (`str`): Its package's name.
    * `dist` (`Path`): The wheels just built (and `layeredtree`'s).
    * `work` (`Path`): The scratch directory.
    * `log` (`Path`): The log.

    Returns:
    * (`list[Install]`): The installs.

    Raises:
    * `subprocess.CalledProcessError`: When one can not be made.
    """
    # A fresh virtual environment, from the wheels just built alone:
    # never `uv`'s cache, which keeps an older build of the same
    # version under the same name (#u15).
    venv: Path = work / "venv"
    shutil.rmtree(venv, ignore_errors=True)
    run(["uv", "venv", "--quiet", "-p", sys.executable, venv], work, log)
    python: Path = venv / "bin" / "python"
    run(
        [
            "uv",
            "pip",
            "install",
            "--quiet",
            "--no-cache",
            "-p",
            python,
            "--no-index",
            "--find-links",
            dist,
            package,
        ],
        work,
        log,
    )
    bare: Path = tests_only(repository, package, work / "bare")

    # The `.zip`, run with plain `python3`; its `.pyz`, copied out.
    top: Path = unzipped(repository, package, work / "zip", log)
    pyz: Path = work / f"{package}.pyz"
    settings: dict[str, str] = dict(os.environ)
    settings[WHEELS] = str(dist)
    run(
        [sys.executable, f"{package}.py", f"--generate-zipapp={pyz}"],
        top,
        log,
        settings,
    )
    place: str = run(
        [sys.executable, pyz, "--zipapp-path"], work, log, settings
    ).stdout.strip()
    return [
        Install("venv", python, bare, ""),
        Install("zip", Path(sys.executable), top, ""),
        Install("pyz", Path(sys.executable), bare, place),
    ]


# The environment variable naming the wheels an application's
# bootstrap takes `layeredtree` from (`easycadcam/bootstrap.py`).
WHEELS: str = "LAYEREDTREE_WHEELS"


# Function `prepared()`:
def prepared(
    package: str, work: Path, log: Path, *, worktree: bool
) -> list[Install]:
    """Build the part's wheel (and the base's, for an application) and
    make its installs.

    Arguments:
    * `package` (`str`): The part's package.
    * `work` (`Path`): The scratch directory, empty; the wheels go to
      its `dist/`.
    * `log` (`Path`): The log.
    * `worktree` (`bool`): True for the working tree, not `HEAD`.

    Returns:
    * (`list[Install]`): The installs (`installs()`).

    Raises:
    * `OSError`, `subprocess.CalledProcessError`: When a step fails.
    """
    (work / "part").mkdir()
    (work / "base").mkdir()
    repository: Path = release.part_copy(work / "part", worktree=worktree)
    built(repository, work / "dist", log)
    if package != "layeredtree":
        base: Path = release.scratch_copy(
            base_checkout(), work / "base", worktree=worktree
        )
        built(base, work / "dist", log)
    return installs(repository, package, work / "dist", work, log)


# Function `check()`:
def check(out: Path, chosen: Sequence[str], *, worktree: bool) -> list[str]:
    """Check this part's release on every path.

    Arguments:
    * `out` (`Path`): Where its files go.
    * `chosen` (`Sequence[str]`): The test groups.
    * `worktree` (`bool`): True for the working tree, not `HEAD`.

    Returns:
    * (`list[str]`): One line per step and per path and group.
    """
    # Afresh each time.
    application: identity.Identity = identity.current()
    package: str = application.main_module.split(".")[0]
    work: Path = out / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    log: Path = out / "steps.log"
    log.unlink(missing_ok=True)
    dist: Path = work / "dist"
    lines: list[str] = []

    # The part's repository, its wheel, and the base's for an
    # application.
    start: float = time.monotonic()
    try:
        made: list[Install] = prepared(package, work, log, worktree=worktree)
    except (OSError, subprocess.CalledProcessError) as error:
        return [f"build: failed, {error} (see {log})"]
    lines.append(
        f"build: {time.monotonic() - start:.0f} s, OK"
        " (uv build, twine check, venv, zip, pyz)"
    )

    # The groups on each install, offscreen, with the editors faked.
    settings: dict[str, str] = coverage_run.environment(
        coverage_run.fakes(work)
    )
    settings[WHEELS] = str(dist)
    install: Install
    for install in made:
        lines += group_lines(install, chosen, settings, out)
    return lines


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Run the command.

    Arguments:
    * `arguments` (`Sequence[str]`): Its command line, without the
      program's name.

    Returns:
    * (`int`): 0; 1 when a step or a group failed.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="release_check",
        description="Check that a release runs on every path.",
    )
    parser.add_argument("--groups", default=",".join(DEFAULT_GROUPS))
    parser.add_argument("--out", default="", help="where files go")
    parser.add_argument("--worktree", action="store_true")
    options: argparse.Namespace = parser.parse_args(list(arguments))
    application: identity.Identity = identity.current()
    package: str = application.main_module.split(".")[0]
    # In the part's home, never where it runs (#s85), and outside any
    # repository: a tree inside one hides what a user's install shows
    # (`gui.app.version_control_hint()`).
    out: Path = (
        Path(options.out) / package
        if options.out
        else application.cache_directory() / "release_check"
    )
    out.mkdir(parents=True, exist_ok=True)

    # The check, its lines kept and said.
    chosen: list[str] = [name for name in options.groups.split(",") if name]
    lines: list[str] = check(out, chosen, worktree=options.worktree)
    (out / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"Logs in {out}")
    failed: list[str] = [
        line
        for line in lines
        if not coverage_run.passed(line) and not coverage_run.not_run(line)
    ]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
