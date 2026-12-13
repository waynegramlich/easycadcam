"""Trees whose `git push` goes nowhere are read only (`T.ge~4` #o71-#o73).

A clone kept only to follow someone else's work is marked so by
setting its remote's push URL to `no_push` (`git remote set-url
--push REMOTE no_push`).  A tree in such a clone may not be changed
by the GUI: what it changed could never leave the machine.  The remote
that counts is the one `git push` would use for the current branch
(#o72a): `branch.NAME.pushRemote`, else `remote.pushDefault`, else
`branch.NAME.remote`, else `origin`; so a fork, whose `upstream` is
`no_push` but whose `origin` is pushed to, stays editable.  Only
`no_push` counts (#o73a).  No Qt here.

Each repository is asked once; `forget()` asks again (a reload).
"""

import functools
import subprocess
from pathlib import Path

# The push URL that marks a remote never pushed to.
NO_PUSH: str = "no_push"

# How long `git` may take to answer, in seconds.
GIT_SECONDS: float = 5.0


# Function `repository_top()`:
@functools.cache
def repository_top(directory: Path) -> Path | None:
    """Return the top of the git repository holding a directory.

    Arguments:
    * `directory` (`Path`): A directory, resolved.

    Returns:
    * (`Path | None`): The directory holding `.git` (a directory, or
      a file in a worktree); `None` outside any.
    """
    place: Path
    for place in (directory, *directory.parents):
        if (place / ".git").exists():
            return place
    return None


# Function `git_lines()`:
def git_lines(top: Path, *arguments: str) -> list[str]:
    """Return what a read only `git` command prints, line by line.

    Arguments:
    * `top` (`Path`): The repository.
    * `arguments` (`str`): The command's arguments.

    Returns:
    * (`list[str]`): Its lines; none when it fails or is missing.
    """
    try:
        done: subprocess.CompletedProcess[str] = subprocess.run(
            ["git", "-C", str(top), *arguments],
            capture_output=True,
            text=True,
            timeout=GIT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    return done.stdout.splitlines() if done.returncode == 0 else []


# Function `push_remote()`:
def push_remote(settings: dict[str, list[str]], branch: str) -> str:
    """Return the remote `git push` would use for a branch (#o72a).

    Arguments:
    * `settings` (`dict[str, list[str]]`): The repository's settings
      (`git config --list`), keys in lower case, each key's values.
    * `branch` (`str`): The current branch ("" when detached).

    Returns:
    * (`str`): The remote's name.
    """
    # The first set of: the branch's push remote, the default, the
    # branch's remote; else `origin`.
    keys: list[str] = []
    if branch:
        keys.append(f"branch.{branch}.pushremote")
    keys.append("remote.pushdefault")
    if branch:
        keys.append(f"branch.{branch}.remote")
    key: str
    for key in keys:
        if settings.get(key):
            return settings[key][-1]
    return "origin"


# Function `push_lock()`:
@functools.cache
def push_lock(top: Path) -> str:
    """Return why a repository's files may not be changed: its push
    goes to a remote set never to push; "" when they may.

    Arguments:
    * `top` (`Path`): The repository's top.

    Returns:
    * (`str`): Why not, or "".
    """
    # Every setting (the user's own too), and the current branch.
    settings: dict[str, list[str]] = {}
    line: str
    for line in git_lines(top, "config", "--list"):
        key: str
        value: str
        key, _equals, value = line.partition("=")
        settings.setdefault(key.lower(), []).append(value)
    found: list[str] = git_lines(top, "symbolic-ref", "--short", "-q", "HEAD")
    branch: str = found[0] if found else ""

    # The push remote's push URL (a remote's own name is kept as
    # written, but git compares its section names without case).
    remote: str = push_remote(settings, branch)
    if NO_PUSH in settings.get(f"remote.{remote.lower()}.pushurl", []):
        return (
            f"Read only: `git push` goes to `{remote}`, set never to "
            f"push (`{NO_PUSH}`)"
        )
    return ""


# Function `path_lock()`:
def path_lock(path: Path) -> str:
    """Return why a file (or directory) may not be changed because its
    repository's push goes nowhere; "" when it may.

    Arguments:
    * `path` (`Path`): The file or directory.

    Returns:
    * (`str`): Why not, or "".
    """
    where: Path = path.resolve()
    top: Path | None = repository_top(
        where if where.is_dir() else where.parent
    )
    return "" if top is None else push_lock(top)


# Function `forget()`:
def forget() -> None:
    """Ask every repository again (the trees read again)."""
    repository_top.cache_clear()
    push_lock.cache_clear()
