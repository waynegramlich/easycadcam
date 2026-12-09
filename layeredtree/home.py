"""The `~/.NAME/` directory, where the application keeps what it caches.

`NAME` is the application's (`identity.current().name`, `scraftcam`
for `scraftcam`).  The package itself is treated as read only, so
everything that the program writes for itself (models of tools,
fetched packages, ...) goes into a directory under `~/.NAME/`.  The
first time that directory is needed it is created (hidden, on
Windows), with a message on standard error; or, when the
application's old name left a `~/.OLD_NAME/`, that one is moved to
`~/.NAME/` instead.
"""

import subprocess
import sys
from pathlib import Path

from . import identity

# The application, which names the directories.
APP: identity.Identity = identity.current()

# The directory that holds everything the application caches.
HOME_DIRECTORY: Path = APP.cache_directory()

# Where pictures of the screen are saved, to look at while debugging
# (#567, `T.g~6` #c35).
SCREENSHOTS: Path = HOME_DIRECTORY / "screenshots"

# The same directory under the application's old name ("": none).
OLD_HOME_DIRECTORY: Path = (
    Path.home() / f".{APP.old_name}" if APP.old_name else Path()
)


# Function `make_directory()`:
def make_directory(directory: Path) -> Path:
    """Create `directory`, and its parents, if they are not there yet.

    When `directory` is inside `HOME_DIRECTORY`, and `HOME_DIRECTORY`
    does not exist yet, a message on standard error says that it was
    created, or that `OLD_HOME_DIRECTORY` was moved there.

    Arguments:
    * `directory` (`Path`):
      The directory to create.

    Returns:
    * (`Path`): `directory`.

    Raises:
    * `OSError`: If the directory can not be created.
    """
    # Move `~/.OLD_NAME/` from the application's old name, once.
    if (
        directory.is_relative_to(HOME_DIRECTORY)
        and not HOME_DIRECTORY.is_dir()
        and OLD_HOME_DIRECTORY != Path()
        and OLD_HOME_DIRECTORY.is_dir()
    ):
        OLD_HOME_DIRECTORY.rename(HOME_DIRECTORY)
        print(
            f"Moved ~/{OLD_HOME_DIRECTORY.name}/ to ~/{HOME_DIRECTORY.name}/ "
            "(the application's new name).",
            file=sys.stderr,
        )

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
