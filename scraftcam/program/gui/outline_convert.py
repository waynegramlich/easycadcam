"""Convert outline files from format 6 to format 7 (`T.sa~6.11` #883).

Format 7 makes shapes 2D (#879): a polygon's or circle's `role`,
`parent` and `z` move into `[[levels]]` (a flat outline, #905, #906)
or `[[revolved]]` (#907).  Siblings whose `z` formulas are the same
text share a level (#908); equal values written differently stay
apart, as two design intents.  Each file is rewritten in place:
```
python3 -m scraftcam.program.gui.outline_convert FILE...
```
"""

import sys
import tomllib
from pathlib import Path

from overlay_tree_gui import formats

from .outline_file import (
    FORMAT,
    Outline,
    outline_from_data,
    outline_text,
)


# Function `converted()`:
def converted(data: dict[str, object]) -> dict[str, object]:
    """Return a format 6 file's tables as format 7's.

    Arguments:
    * `data` (`dict[str, object]`): The format 6 tables (changed).

    Returns:
    * (`dict[str, object]`): The format 7 tables.

    Raises:
    * `ValueError`: If it is not format 6.
    """
    if data.get("version") != 6:
        raise ValueError(f"version = {data.get('version')!r}: is not 6")
    revolve: bool = data.get("revolve", False) is True
    levels: list[dict[str, object]] = []
    revolved: list[dict[str, object]] = []
    key: str
    for key in ("polygons", "circles"):
        tables: object = data.get(key, [])
        assert isinstance(tables, list)
        table: dict[str, object]
        for table in tables:
            role: object = table.pop("role", "other")
            parent: object = table.pop("parent", "")
            z: object = table.pop("z", "")
            if revolve:
                revolved.append({"shape": table["name"], "role": role})
                continue
            if not z and not parent and role == "other":
                continue  # Nothing to keep.
            region: dict[str, object] = {"shape": table["name"]}
            if parent:
                region["on"] = parent
            if role != "other":
                region["role"] = role
            _level(levels, z).append(region)
    del data["version"]
    data[formats.KEY] = str(FORMAT)
    data["levels"] = levels
    data["revolved"] = revolved
    return data


# Function `_level()`:
def _level(
    levels: list[dict[str, object]], z: object
) -> list[dict[str, object]]:
    """Return the regions of the level whose `z` is this text, made
    if need be (`L1`, `L2`, ...).

    Arguments:
    * `levels` (`list[dict[str, object]]`): The levels so far.
    * `z` (`object`): The height's formula.

    Returns:
    * (`list[dict[str, object]]`): That level's regions.
    """
    level: dict[str, object]
    for level in levels:
        if level["z"] == z:
            regions: object = level["regions"]
            assert isinstance(regions, list)
            return regions
    found: list[dict[str, object]] = []
    levels.append({"name": f"L{len(levels) + 1}", "z": z, "regions": found})
    return found


# Function `convert_text()`:
def convert_text(text: str, source: str = "") -> str:
    """Return a format 6 file's text as format 7's.

    Arguments:
    * `text` (`str`): The format 6 text.
    * `source` (`str`): Where it came from, for messages.

    Returns:
    * (`str`): The format 7 text.

    Raises:
    * `ValueError`: If it is not format 6 or does not read as 7.
    """
    outline: Outline = outline_from_data(
        converted(tomllib.loads(text)), source
    )
    return outline_text(outline)


# Function `main()`:
def main(arguments: list[str]) -> int:
    """Convert each file named, in place.

    Arguments:
    * `arguments` (`list[str]`): The files.

    Returns:
    * (`int`): 0, or 1 when one could not be converted.
    """
    status: int = 0
    name: str
    for name in arguments:
        path: Path = Path(name)
        try:
            path.write_text(
                convert_text(path.read_text(encoding="utf-8"), name),
                encoding="utf-8",
                newline="\n",
            )
        except ValueError as error:
            print(f"{name}: {error}", file=sys.stderr)
            status = 1
            continue
        print(f"{name}: converted")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
