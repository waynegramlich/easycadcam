"""Make a release of the application, one system for GitHub and PyPI
(`T.ge~4` #o25).

```
python3 -m APPLICATION release VERSION --dry-run [--worktree] [--into DIR]
```

A release is one commit on top of `main`, never merged into it,
tagged `vVERSION`, built and uploaded unchanged (`T.d~3` #d01).  The
commit sets the version and adds the PyPI copy of the front page
(`PYPI.md`, named by `pyproject.toml`'s `readme`), whose links are
complete URLs to the tag, made from `[project.urls]`'s `Homepage`: no
hand-written document names the repository (#o08).

Only the dry run is built (the design is not settled: the split, the
PyPI name, versions, tokens).  It works on a scratch clone and checks
what a release would hold:

* the generated documents are current (`docs_html` changes nothing);
* every link of the PyPI copy names a file of the commit;
* every file of the wheel and the sdist is the commit's, byte for
  byte, and the description is the PyPI copy;
* PyPI's own renderer (`readme_renderer`) takes the description.

Nothing is tagged, pushed or uploaded.  `--worktree` releases the
working tree (what `git add -A` would
commit) rather than `HEAD`, for the tests.
"""

import argparse
import importlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from collections.abc import Callable, Sequence
from email.parser import Parser
from pathlib import Path
from typing import Any

from . import doc_links, identity, packages
from .neighbor_links import lengthen, neighbors_of

# The application, whose checkout is released.
APP: identity.Identity = identity.current()

# The PyPI copy of the front page, at the release commit's top.
PYPI_COPY: str = "PYPI.md"

# Who makes the scratch commits.
GIT_USER: tuple[str, ...] = (
    "-c",
    "user.name=release dry run",
    "-c",
    "user.email=release@localhost",
)

# The files a build adds of its own, not in the commit.
BUILD_FILES: re.Pattern[str] = re.compile(
    r"(^|/)(PKG-INFO|setup\.cfg)$|\.egg-info/|\.dist-info/"
)


# Function `git()`:
def git(repository: Path, *arguments: str) -> str:
    """Run `git` in a repository and return what it prints.

    Arguments:
    * `repository` (`Path`):
      The repository.
    * `arguments` (`str`):
      The command's words.

    Returns:
    * (`str`): Its standard output.

    Raises:
    * `subprocess.CalledProcessError`: when it fails.
    """
    done: subprocess.CompletedProcess[str] = subprocess.run(
        ["git", *GIT_USER, *arguments],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout


# Function `part_copy()`:
def part_copy(into: Path, *, worktree: bool) -> Path:
    """Make the scratch repository of the application's part.

    Arguments:
    * `into` (`Path`):
      The scratch directory; the repository is its `repository/`.
    * `worktree` (`bool`):
      True for the working tree, False for `HEAD`.

    Returns:
    * (`Path`): The scratch repository, the part at its top.
    """
    checkout: Path = APP.checkout()
    return scratch_copy(
        checkout,
        into,
        worktree=worktree,
        part=APP.project.relative_to(checkout),
    )


# Function `scratch_copy()`:
def scratch_copy(
    top: Path, into: Path, *, worktree: bool, part: Path = Path()
) -> Path:
    """Make the scratch repository a release is made in.

    A part below the checkout's top (two parts sharing one checkout
    before they split) becomes a repository of its own, its files
    moved up to the top, as the split will make it (`T.pr~6` #s97).
    Its guests, the parts below it that will split off (`guests()`),
    are left out, so that the part is checked as if they were gone
    (#u15).

    Arguments:
    * `top` (`Path`):
      The checkout's top.
    * `into` (`Path`):
      The scratch directory; the repository is its `repository/`.
    * `worktree` (`bool`):
      True for the working tree's files that `git add -A` would
      commit, committed once;
      False for `HEAD`'s.
    * `part` (`Path`):
      The part's directory, relative to `top`; `Path()` for all.

    Returns:
    * (`Path`): The scratch repository.
    """
    # The whole of `HEAD`: a clone, less its guests.
    repository: Path = into / "repository"
    if not worktree and part == Path():
        git(into, "clone", "--quiet", str(top), str(repository))
        left_out: list[str] = guests(
            git(repository, "ls-files", "-z").split("\0"), part
        )
        if left_out:
            git(repository, "rm", "-r", "--quiet", "--", *left_out)
            git(
                repository,
                *GIT_USER,
                "commit",
                "--quiet",
                "-m",
                "Without the parts that will split off",
            )
        return repository

    # The files to copy: `HEAD`'s (from a clone), or every file
    # `git add -A` would commit, as it is now.
    source: Path = top
    listed: str
    if worktree:
        listed = git(
            top, "ls-files", "-z", "--cached", "--others", "--exclude-standard"
        )
    else:
        source = into / "head"
        git(into, "clone", "--quiet", str(top), str(source))
        listed = git(source, "ls-files", "-z")

    # The part's files, but its guests', moved up to the repository's
    # top.
    names: list[str] = listed.split("\0")
    away: list[str] = guests(names, part)
    repository.mkdir()
    name: str
    for name in names:
        path: Path = source / name
        if (
            name
            and path.is_file()
            and Path(name).is_relative_to(part)
            and not any(Path(name).is_relative_to(guest) for guest in away)
        ):
            target: Path = repository / Path(name).relative_to(part)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    git(repository, "init", "--quiet")
    git(repository, "add", "-A")
    git(repository, "commit", "--quiet", "-m", "The working tree")
    return repository


# Function `guests()`:
def guests(names: list[str], part: Path) -> list[str]:
    """Return a part's guests: the directories below it holding a
    `pyproject.toml` of their own, parts that will split off into
    repositories of their own (`easycadcam/` in `layeredtree`'s,
    `T.pr~6` #u15).

    Arguments:
    * `names` (`list[str]`): The checkout's files, from its top.
    * `part` (`Path`): The part's directory, from the top.

    Returns:
    * (`list[str]`): The guests' directories, from the top, sorted.
    """
    return sorted(
        str(Path(name).parent)
        for name in names
        if Path(name).name == "pyproject.toml"
        and Path(name).parent != part
        and Path(name).parent.is_relative_to(part)
    )


# Function `set_version()`:
def set_version(
    repository: Path, project: dict[str, Any], version: str
) -> None:
    """Write the version into the module `pyproject.toml` reads it from.

    Arguments:
    * `repository` (`Path`):
      The scratch repository.
    * `project` (`dict[str, Any]`):
      `pyproject.toml`, read.
    * `version` (`str`):
      The release's version.

    Raises:
    * `ValueError`: when the version is not read from a module's
      `__version__`, or the module has none.
    """
    attribute: str = project["tool"]["setuptools"]["dynamic"]["version"][
        "attr"
    ]
    module: str
    name: str
    module, _dot, name = attribute.rpartition(".")
    if name != "__version__":
        raise ValueError(f"the version is read from `{attribute}`")
    base: Path = repository / module.replace(".", "/")
    path: Path = (
        base / "__init__.py" if base.is_dir() else base.with_suffix(".py")
    )
    text: str = path.read_text(encoding="utf-8")
    new: str
    count: int
    new, count = re.subn(
        r'^(__version__(?:: str)? = )"[^"]*"',
        rf'\g<1>"{version}"',
        text,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError(f"`{path.name}` has no `__version__` line")
    path.write_text(new, encoding="utf-8", newline="\n")


# Function `pypi_copy()`:
def pypi_copy(
    text: str, directory: str, homepage: str, version: str
) -> tuple[str, list[str]]:
    """Make the PyPI copy of a front page: its relative links complete
    URLs to the release's tag (pages `blob/`, images `raw/`).

    Arguments:
    * `text` (`str`):
      The front page.
    * `directory` (`str`):
      Its directory, from the top (`""` for the top).
    * `homepage` (`str`):
      The repository's URL.
    * `version` (`str`):
      The release's version, tagged `vVERSION`.

    Returns:
    * (`tuple[str, list[str]]`): The copy, and the paths from the top
      that its links name (fragments dropped).
    """
    paths: list[str] = []

    # Each link to the tag's file.
    def change(target: str, image: bool) -> str:
        path: str = doc_links.from_top(directory, target)
        paths.append(path.partition("#")[0])
        kind: str = "raw" if image else "blob"
        return f"{homepage.rstrip('/')}/{kind}/v{version}/{path}"

    copy: str = doc_links.rewrite(text, change)[0]
    return copy, paths


# Function `release_commit()`:
def release_commit(repository: Path, version: str) -> list[str]:
    """Make the release commit in the scratch repository.

    Arguments:
    * `repository` (`Path`):
      The scratch repository.
    * `version` (`str`):
      The release's version.

    Returns:
    * (`list[str]`): The problems found (none: it is made).
    """
    # The front page and the repository's URL, from `pyproject.toml`.
    pyproject: Path = repository / "pyproject.toml"
    project: dict[str, Any] = tomllib.loads(
        pyproject.read_text(encoding="utf-8")
    )
    readme: str = project["project"]["readme"]
    homepage: str = project["project"]["urls"]["Homepage"]
    set_version(repository, project, version)

    # The PyPI copy, and `readme` naming it.
    front: Path = repository / readme
    directory: str = str(Path(readme).parent).replace(".", "")
    copy: str
    paths: list[str]
    try:
        copy, paths = pypi_copy(
            lengthen(front.read_text(encoding="utf-8"), neighbors_of(front)),
            directory,
            homepage,
            version,
        )
    except ValueError as error:
        return [f"`{readme}`: {error}"]
    (repository / PYPI_COPY).write_text(copy, encoding="utf-8", newline="\n")
    text: str = pyproject.read_text(encoding="utf-8")
    pyproject.write_text(
        re.sub(
            r'^readme = "[^"]*"',
            f'readme = "{PYPI_COPY}"',
            text,
            count=1,
            flags=re.MULTILINE,
        ),
        encoding="utf-8",
        newline="\n",
    )
    git(repository, "add", "-A")
    git(repository, "commit", "--quiet", "-m", f"Release {version}")

    # Every link names a file of the commit.
    tracked: set[str] = set(git(repository, "ls-files").splitlines())
    return [
        f"`{readme}` links to `{path}`, not in the release"
        for path in paths
        if path not in tracked
        and not any(name.startswith(f"{path}/") for name in tracked)
    ]


# Function `stale_documents()`:
def stale_documents(repository: Path) -> list[str]:
    """Remake the generated documents and say which were stale.

    Arguments:
    * `repository` (`Path`):
      The scratch repository, committed.

    Returns:
    * (`list[str]`): A problem per stale file.
    """
    # The `layeredtree` this runs with, last on the path: an
    # application's part alone has none beside it (`T.pr~6` #s97).
    base: str = str(Path(__file__).resolve().parent.parent)
    environment: dict[str, str] = dict(os.environ)
    environment["PYTHONPATH"] = os.pathsep.join(
        path for path in (environment.get("PYTHONPATH", ""), base) if path
    )
    subprocess.run(
        [sys.executable, "-m", APP.main_module, "docs_html"],
        cwd=repository,
        env=environment,
        check=True,
        capture_output=True,
    )
    return [
        f"`{line[3:]}` is stale (`docs_html` remade it)"
        for line in git(repository, "status", "--porcelain").splitlines()
    ]


# Function `build()`:
def build(repository: Path, output: Path) -> tuple[Path, Path]:
    """Build the wheel and the sdist with setuptools' own hooks.

    Arguments:
    * `repository` (`Path`):
      The scratch repository.
    * `output` (`Path`):
      Where they go.

    Returns:
    * (`tuple[Path, Path]`): The wheel and the sdist.
    """
    # Each in a process of its own: a wheel's build in the same
    # process leaves no sdist.  Setuptools is fetched, never assumed
    # in Python (the design rules' Running, `T.pr~6` #S6).
    output.mkdir(parents=True, exist_ok=True)
    packages.require("setuptools")
    settings: dict[str, str] = dict(os.environ)
    settings["PYTHONPATH"] = os.pathsep.join(
        part
        for part in [
            str(packages.PACKAGES_DIRECTORY / "setuptools"),
            settings.get("PYTHONPATH", ""),
        ]
        if part
    )
    built: list[Path] = []
    hook: str
    for hook in ("build_wheel", "build_sdist"):
        done: subprocess.CompletedProcess[str] = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys\n"
                    "from setuptools import build_meta\n"
                    f"print('BUILT', build_meta.{hook}(sys.argv[1]))\n"
                ),
                str(output),
            ],
            cwd=repository,
            env=settings,
            check=True,
            capture_output=True,
            text=True,
        )
        line: str = done.stdout.strip().splitlines()[-1]
        built.append(output / line.removeprefix("BUILT "))
    return built[0], built[1]


# Function `different_files()`:
def different_files(
    repository: Path, files: dict[str, bytes], kind: str
) -> list[str]:
    """Compare a built package's files with the commit's.

    Arguments:
    * `repository` (`Path`):
      The scratch repository.
    * `files` (`dict[str, bytes]`):
      Each packaged file, by its path from the top, and its bytes.
    * `kind` (`str`):
      "wheel" or "sdist", for the problems.

    Returns:
    * (`list[str]`): A problem per file that differs or is not the
      commit's.
    """
    problems: list[str] = []
    name: str
    data: bytes
    for name, data in sorted(files.items()):
        if BUILD_FILES.search(name):
            continue
        source: Path = repository / name
        if not source.is_file():
            problems.append(f"the {kind} adds `{name}`")
        elif source.read_bytes() != data:
            problems.append(f"the {kind} changes `{name}`")
    return problems


# Function `wheel_files()`:
def wheel_files(wheel: Path) -> tuple[dict[str, bytes], str]:
    """Read a wheel's files and its `METADATA`.

    Arguments:
    * `wheel` (`Path`):
      The wheel.

    Returns:
    * (`tuple[dict[str, bytes], str]`): Its files, and its metadata.
    """
    files: dict[str, bytes] = {}
    metadata: str = ""
    with zipfile.ZipFile(wheel) as archive:
        name: str
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            files[name] = archive.read(name)
            if name.endswith(".dist-info/METADATA"):
                metadata = files[name].decode("utf-8")
    return files, metadata


# Function `sdist_files()`:
def sdist_files(sdist: Path) -> dict[str, bytes]:
    """Read an sdist's files, by their paths from its top.

    Arguments:
    * `sdist` (`Path`):
      The sdist.

    Returns:
    * (`dict[str, bytes]`): Its files.
    """
    files: dict[str, bytes] = {}
    with tarfile.open(sdist) as archive:
        member: tarfile.TarInfo
        for member in archive.getmembers():
            if member.isfile():
                read = archive.extractfile(member)
                assert read is not None
                files[member.name.partition("/")[2]] = read.read()
    return files


# Function `description_problems()`:
def description_problems(repository: Path, metadata: str) -> list[str]:
    """Check the wheel's description: the PyPI copy, rendered by PyPI's
    own renderer.

    Arguments:
    * `repository` (`Path`):
      The scratch repository.
    * `metadata` (`str`):
      The wheel's `METADATA`.

    Returns:
    * (`list[str]`): The problems found.
    """
    message = Parser().parsestr(metadata)
    body: str = str(message.get_payload())
    problems: list[str] = []
    copy: str = (repository / PYPI_COPY).read_text(encoding="utf-8")
    if body.strip() != copy.strip():
        problems.append(f"the description is not `{PYPI_COPY}`")
    if message.get("Description-Content-Type", "") != "text/markdown":
        problems.append("the description is not `text/markdown`")
    # PyPI's renderer, fetched at run time (`packages.require()`), so
    # imported by name: the checkers do not see it.
    packages.require("readme_renderer")
    render: Callable[..., str | None] = importlib.import_module(
        "readme_renderer.markdown"
    ).render
    if render(body, variant="GFM") is None:
        problems.append("PyPI's renderer refuses the description")
    return problems


# Function `dry_run()`:
def dry_run(version: str, into: Path, *, worktree: bool = False) -> list[str]:
    """Make a release in a scratch clone, and check it, publishing
    nothing.

    Arguments:
    * `version` (`str`):
      The release's version.
    * `into` (`Path`):
      An empty scratch directory.
    * `worktree` (`bool`):
      True to release the working tree, not `HEAD`.

    Returns:
    * (`list[str]`): The problems found (none: it would release).
    """
    repository: Path = part_copy(into, worktree=worktree)
    problems: list[str] = stale_documents(repository)
    git(repository, "checkout", "--quiet", ".")
    problems += release_commit(repository, version)
    wheel: Path
    sdist: Path
    wheel, sdist = build(repository, into / "dist")
    files: dict[str, bytes]
    metadata: str
    files, metadata = wheel_files(wheel)
    problems += different_files(repository, files, "wheel")
    problems += different_files(repository, sdist_files(sdist), "sdist")
    problems += description_problems(repository, metadata)
    return problems


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Run the release command.

    Arguments:
    * `arguments` (`Sequence[str]`):
      The command line, without the program's name.

    Returns:
    * (`int`): 0 when the dry run found no problem, else 1.
    """
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog=f"python3 -m {APP.main_module} release",
        description="Make a release (only `--dry-run` is built).",
    )
    parser.add_argument("version")
    parser.add_argument("--dry-run", action="store_true", required=True)
    parser.add_argument("--worktree", action="store_true")
    parser.add_argument("--into", type=Path)
    options: argparse.Namespace = parser.parse_args(arguments)

    # A scratch directory of its own, unless one is given.
    into: Path = options.into or Path(tempfile.mkdtemp(prefix="release_"))
    problems: list[str] = dry_run(
        options.version, into, worktree=options.worktree
    )
    problem: str
    for problem in problems:
        print(problem)
    print(
        f"Release {options.version}: "
        + (f"{len(problems)} problems" if problems else "ready")
        + f" (in {into})"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
