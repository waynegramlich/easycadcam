"""The `~/.NAME/` directory, where the application keeps what it caches.

`NAME` is the application's (`identity.current().name`, `easycadcam`
for `easycadcam`).  The package itself is treated as read only, so
everything that the program writes for itself (models of tools,
fetched packages, ...) goes into a directory under `~/.NAME/`.  The
first time that directory is needed it is created (hidden, on
Windows), with a message on standard error.

When the application had another name before (`identity.old_name`),
its `~/.OLD_NAME/` and `~/OLD_NAME/` are moved to `~/.NAME/` and
`~/NAME/` once, when this module is first imported, and the paths
into `~/OLD_NAME/` written in the cache's settings and layouts are
rewritten (`move_old_directories()`, `T.g~6` #l09).
"""

import re
import subprocess
import sys
from pathlib import Path

from . import clone, identity

# The application, which names the directories.
APP: identity.Identity = identity.current()

# The directory that holds everything the application caches.
HOME_DIRECTORY: Path = APP.cache_directory()

# The program's own state (settings, layouts, Undo, `drive/`,
# recordings, screenshots): the clone's, in a clone with a
# `.clone.toml`, so two clones' GUIs run at once (`T.g~6` #m25); else
# `HOME_DIRECTORY`.
CLONE: clone.Clone | None = clone.read(APP.checkout())
STATE_DIRECTORY: Path = clone.state_directory(APP.checkout(), HOME_DIRECTORY)

# Where pictures of the screen are saved, to look at while debugging
# (#567, `T.g~6` #c35).
SCREENSHOTS: Path = STATE_DIRECTORY / "screenshots"

# The same directory under the application's old name ("": none).
OLD_HOME_DIRECTORY: Path = (
    Path.home() / f".{APP.old_name}" if APP.old_name else Path()
)

# The directory that holds the user's trees, and the same directory
# under the application's old name ("": none).
USER_DIRECTORY: Path = APP.user_directory()
OLD_USER_DIRECTORY: Path = (
    Path.home() / APP.old_name if APP.old_name else Path()
)

# The cache's files that may hold paths into the user's directory.
PATH_FILES: tuple[str, ...] = ("*.toml", "*.json", "layouts/*.json")


# Function `rewrite_paths()`:
def rewrite_paths(directory: Path, old: Path, new: Path) -> int:
    """Rewrite the paths into `old` as paths into `new`.

    Only the files of `directory` matched by `PATH_FILES` are looked
    at.  A path is rewritten only where `old` ends at a path
    separator or a quote, so that `~/old_name2/` is left alone.

    Arguments:
    * `directory` (`Path`):
      The directory whose files are rewritten.
    * `old` (`Path`):
      The directory the paths pointed into.
    * `new` (`Path`):
      The directory they point into now.

    Returns:
    * (`int`): How many files were rewritten.
    """
    # Each file that mentions `old`, rewritten in place.
    pattern: re.Pattern[str] = re.compile(
        re.escape(str(old)) + r"(?=[/\\\"'])"
    )
    rewritten: int = 0
    for glob in PATH_FILES:
        for path in sorted(directory.glob(glob)):
            try:
                text: str = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            new_text: str = pattern.sub(str(new).replace("\\", "\\\\"), text)
            if new_text != text:
                path.write_text(new_text, encoding="utf-8")
                rewritten += 1
    return rewritten


# Function `move_old_directories()`:
def move_old_directories() -> list[str]:
    """Move the old name's directories to the new name's, once.

    `OLD_HOME_DIRECTORY` goes to `HOME_DIRECTORY` and
    `OLD_USER_DIRECTORY` to `USER_DIRECTORY`, each only when the old
    one is there and the new one is not.  Once the old ones are gone,
    the cache's paths into them are rewritten (each time, which costs
    a few small files and finds nothing after the first).  Each move
    is said on standard error.

    Returns:
    * (`list[str]`): The messages, one per move.
    """
    # Each directory moved only when the new name is still free.
    messages: list[str] = []
    pairs: tuple[tuple[Path, Path], ...] = (
        (OLD_HOME_DIRECTORY, HOME_DIRECTORY),
        (OLD_USER_DIRECTORY, USER_DIRECTORY),
    )
    for old, new in pairs:
        if old != Path() and old.is_dir() and not new.exists():
            old.rename(new)
            messages.append(
                f"Moved ~/{old.name}/ to ~/{new.name}/ "
                "(the application's new name)."
            )

    # The cache's paths into a moved user directory.
    if (
        OLD_USER_DIRECTORY != Path()
        and USER_DIRECTORY.is_dir()
        and not OLD_USER_DIRECTORY.exists()
        and HOME_DIRECTORY.is_dir()
    ):
        rewrite_paths(HOME_DIRECTORY, OLD_USER_DIRECTORY, USER_DIRECTORY)
    if (
        OLD_HOME_DIRECTORY != Path()
        and HOME_DIRECTORY.is_dir()
        and not OLD_HOME_DIRECTORY.exists()
    ):
        rewrite_paths(HOME_DIRECTORY, OLD_HOME_DIRECTORY, HOME_DIRECTORY)
    for message in messages:
        print(message, file=sys.stderr)
    return messages


# Function `make_directory()`:
def make_directory(directory: Path) -> Path:
    """Create `directory`, and its parents, if they are not there yet.

    When `directory` is inside `HOME_DIRECTORY`, and `HOME_DIRECTORY`
    does not exist yet, a message on standard error says that it was
    created.

    Arguments:
    * `directory` (`Path`):
      The directory to create.

    Returns:
    * (`Path`): `directory`.

    Raises:
    * `OSError`: If the directory can not be created.
    """
    # Say so when `~/.NAME/` itself is new.
    if (
        directory.is_relative_to(HOME_DIRECTORY)
        and not HOME_DIRECTORY.is_dir()
    ):
        HOME_DIRECTORY.mkdir(parents=True, exist_ok=True)

        # Hide it on Windows, as a leading `.` hides it elsewhere.
        if sys.platform == "win32":
            subprocess.run(
                ["attrib", "+h", str(HOME_DIRECTORY)],
                capture_output=True,
                check=False,
            )
        print(
            f"Created ~/{HOME_DIRECTORY.name}/ directory to cache "
            "information.",
            file=sys.stderr,
        )

    # Then the directory asked for.
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# The old name's directories, moved when the program first runs under
# the new name (#l09).
move_old_directories()
