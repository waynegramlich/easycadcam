"""An assembly file's panel tab (`T.sa~6.11` #S6): its parts and how
each stands on another, a slider per motion letter (#891), and
[Solid], which shows it in SolidCraft.
"""

import math
from collections.abc import Callable
from pathlib import Path

# `require()` must run between `layeredtree.packages` and the Qt
# modules, which splits `layeredtree`'s imports (C0412).
# pylint: disable=ungrouped-imports
from layeredtree.packages import require

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractItemView,
    QApplication,
    QGridLayout,
    QLabel,
    QLayoutItem,
    QPushButton,
    QSlider,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from layeredtree.drawing.letters import Letter  # noqa: E402
from layeredtree.drawing.values import letter_values  # noqa: E402

from ..model import MM_PER, Placement  # noqa: E402
from ..shops import ASSEMBLY_SUFFIX  # noqa: E402
from .assembly_file import (  # noqa: E402
    Assembly,
    Body,
    Part,
    assembly_cacheable,
    assembly_from_text,
    assembly_placements,
    letter_range,
    motion_letters,
)
from .assembly_motion import AssemblyMotion  # noqa: E402
from .outline_file import OutlineError  # noqa: E402
from .solid_viewer import VIEWER, ViewerError  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The parts table's columns.
PART_COLUMNS: tuple[str, ...] = ("Part", "Outline", "On", "At", "Face")

# A slider's steps from one end of its letter's range to the other.
SLIDER_STEPS: int = 1000


# Class `AssemblyView`:
# A widget: its children and its sliders' state, each used by its
# methods.
class AssemblyView(QWidget):  # pylint: disable=too-many-instance-attributes
    """An assembly's parts, read only, and [Solid].

    Attributes:
    * `path` (`Path`): The assembly file.
    * `assembly` (`Assembly | None`): What it holds; `None` when it
      can not be read.
    * `table` (`QTableWidget`): A row per part.
    * `solid_button` (`QPushButton`): [Solid].
    * `message` (`QLabel`): What [Solid] or reading said.
    * `sliders` (`dict[str, QSlider]`): A slider per motion letter
      (#891), by letter.
    * `slider_grid` (`QGridLayout`): The sliders, each with its
      letter's name and value.
    * `ranges` (`dict[str, tuple[float, float]]`): Each motion
      letter's least and most value (mm or radians).
    * `bodies` (`dict[str, Body]`): The parts' outlines and
      assemblies, read once: no motion letter changes an outline.
    * `placements` (`list[Placement]`): Where each part sits now.
    * `moved` (`Callable[[list[Placement]], None] | None`): Told each
      part's new place when a slider moves (SolidCraft's, #892).
    * `motion` (`AssemblyMotion | None`): The assembly shown a part
      at a time, once [Solid] shows one with sliders.
    * `move_due` (`bool`): True while a move to SolidCraft waits to
      be sent: slider moves before it is sent are one move.
    """

    # Method `AssemblyView.__init__()`:
    def __init__(self, path: Path) -> None:
        """Make the view of an assembly file.

        Arguments:
        * `path` (`Path`): The `KIND.assembly.toml`.
        """
        super().__init__()
        self.path: Path = path
        self.assembly: Assembly | None = None
        self.table: QTableWidget = QTableWidget(0, len(PART_COLUMNS))
        self.table.setHorizontalHeaderLabels(list(PART_COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.solid_button: QPushButton = QPushButton("Solid")
        self.solid_button.setToolTip("Show this as a solid in SolidCraft")
        self.solid_button.clicked.connect(self.show_solid)
        self.message: QLabel = QLabel("")
        self.message.setWordWrap(True)
        self.sliders: dict[str, QSlider] = {}
        self.slider_grid: QGridLayout = QGridLayout()
        self.ranges: dict[str, tuple[float, float]] = {}
        self.bodies: dict[str, Body] = {}
        self.placements: list[Placement] = []
        self.moved: Callable[[list[Placement]], None] | None = None
        self.motion: AssemblyMotion | None = None
        self.move_due: bool = False
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(self.slider_grid)
        layout.addWidget(self.solid_button)
        layout.addWidget(self.message)
        self.read()

    # Method `AssemblyView.read()`:
    def read(self) -> None:
        """Read the file and show its parts, or what is wrong."""
        try:
            self.assembly = assembly_from_text(
                self.path.read_text(encoding="utf-8"), str(self.path)
            )
        except (OSError, OutlineError) as error:
            self.assembly = None
            self.message.setText(str(error))
            self.solid_button.setEnabled(False)
            return
        self.table.setRowCount(len(self.assembly.parts))
        row: int
        part: Part
        for row, part in enumerate(self.assembly.parts):
            column: int
            text: str
            for column, text in enumerate(
                (part.name, part.outline, part.on, part.at, part.face)
            ):
                self.table.setItem(row, column, QTableWidgetItem(text))
        self.make_sliders()

    # Method `AssemblyView.make_sliders()`:
    def make_sliders(self) -> None:
        """Make a slider per motion letter (#891), set to its value
        within its range; one whose range can not be worked out is
        named below instead."""
        if self.assembly is None:
            return
        letter: str
        for letter in motion_letters(self.assembly, self.path.parent):
            try:
                self.ranges[letter] = letter_range(
                    self.assembly, letter, self.path.parent
                )
            except (KeyError, OSError, ValueError) as error:
                self.message.setText(f"{letter}: {error}")
                continue
            slider: QSlider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, SLIDER_STEPS)
            slider.setValue(self.step_of(letter))
            slider.valueChanged.connect(self.slid(letter))
            row: int = len(self.sliders)
            self.sliders[letter] = slider
            self.slider_grid.addWidget(
                QLabel(self.letter(letter).name or letter), row, 0
            )
            self.slider_grid.addWidget(slider, row, 1)
            self.slider_grid.addWidget(
                QLabel(self.letter(letter).default), row, 2
            )

    # Method `AssemblyView.letter()`:
    def letter(self, name: str) -> Letter:
        """Return one of the assembly's letters.

        Arguments:
        * `name` (`str`): The letter.

        Returns:
        * (`Letter`): It.
        """
        assert self.assembly is not None  # Sliders only when read.
        return next(
            each for each in self.assembly.letters if each.letter == name
        )

    # Method `AssemblyView.step_of()`:
    def step_of(self, letter: str) -> int:
        """Return where a letter's value sits on its slider.

        Arguments:
        * `letter` (`str`): The motion letter.

        Returns:
        * (`int`): The slider's step, 0 to `SLIDER_STEPS`.
        """
        assert self.assembly is not None  # Sliders only when read.
        low: float
        high: float
        low, high = self.ranges[letter]
        value: float = letter_values(self.assembly.letters)[letter]
        share: float = (value - low) / (high - low) if high > low else 0.0
        return round(min(max(share, 0.0), 1.0) * SLIDER_STEPS)

    # Method `AssemblyView.slid()`:
    def slid(self, letter: str) -> Callable[[int], None]:
        """Return what moving a letter's slider does.

        Arguments:
        * `letter` (`str`): The motion letter.

        Returns:
        * (`Callable[[int], None]`): Sets the letter (not saved), places
          the parts again and tells `moved`.
        """

        # Function `moved()`:
        def moved(step: int) -> None:
            """Move the letter to a step of its range.

            Arguments:
            * `step` (`int`): The slider's step.
            """
            low: float
            high: float
            low, high = self.ranges[letter]
            value: float = low + (high - low) * step / SLIDER_STEPS
            self.letter(letter).default = _as_text(
                value, self.letter(letter).default
            )
            label: QLabel | None = self.value_label(letter)
            if label is not None:
                label.setText(self.letter(letter).default)
            self.place()

        return moved

    # Method `AssemblyView.value_label()`:
    def value_label(self, letter: str) -> QLabel | None:
        """Return the label showing a slider's value.

        Arguments:
        * `letter` (`str`): The motion letter.

        Returns:
        * (`QLabel | None`): The label right of its slider.
        """
        row: int = list(self.sliders).index(letter)
        item: QLayoutItem | None = self.slider_grid.itemAtPosition(row, 2)
        widget: QWidget | None = item.widget() if item is not None else None
        return widget if isinstance(widget, QLabel) else None

    # Method `AssemblyView.place()`:
    def place(self) -> None:
        """Place the parts again for the letters' values (no solid is
        made) and tell `moved`; a problem is named below."""
        if self.assembly is None:
            return
        try:
            self.placements = assembly_placements(
                self.assembly, self.path.parent, self.bodies
            )
        except (OutlineError, ValueError) as error:
            self.message.setText(str(error))
            return
        if self.moved is not None:
            self.moved(self.placements)

    # Method `AssemblyView.name()`:
    def name(self) -> str:
        """Return the solid's name: the file's, before its suffix.

        Returns:
        * (`str`): The name.
        """
        return self.path.name.removesuffix(ASSEMBLY_SUFFIX)

    # Method `AssemblyView.show_solid()`:
    def show_solid(self) -> None:
        """[Solid]: show the assembly in SolidCraft, started if need
        be, saying so below."""
        if self.assembly is None:
            return
        self.message.setText("Building the solid...")
        QApplication.processEvents()
        if self.sliders:
            self.show_moving()
            return
        try:
            VIEWER.show(
                assembly_cacheable(
                    self.assembly, self.name(), self.path.parent
                )
            )
        except (OutlineError, ValueError, ViewerError) as error:
            self.message.setText(f"No solid: {error}")
        else:
            self.message.setText("")

    # Method `AssemblyView.show_moving()`:
    def show_moving(self) -> None:
        """Show the assembly a part at a time, so that its sliders move
        its parts smoothly in SolidCraft (#892)."""
        assert self.assembly is not None  # Sliders only when read.
        if self.motion is None:
            self.motion = AssemblyMotion(
                VIEWER, self.assembly, self.path.parent, self.name()
            )
            self.motion.bodies = self.bodies
        try:
            self.motion.show()
        except (OutlineError, ValueError, ViewerError) as error:
            self.message.setText(f"No solid: {error}")
            return
        self.moved = self.move_soon
        self.message.setText("")

    # Method `AssemblyView.move_soon()`:
    def move_soon(self, _placements: list[Placement]) -> None:
        """Send the parts' new places to SolidCraft once Qt's events
        are done: slider moves until then are one move (#892).

        Arguments:
        * `_placements` (`list[Placement]`): The parts' places (the
          motion works them out again, through assembly parts).
        """
        if self.move_due:
            return
        self.move_due = True
        QTimer.singleShot(0, self.send_move)

    # Method `AssemblyView.send_move()`:
    def send_move(self) -> None:
        """Move the parts in SolidCraft to where the letters put them."""
        self.move_due = False
        if self.motion is None:
            return
        try:
            self.motion.move()
        except (OutlineError, ValueError, ViewerError) as error:
            self.message.setText(str(error))


# Function `_as_text()`:
def _as_text(value: float, like: str) -> str:
    """Return a value as a letter's text, in the unit of another.

    Arguments:
    * `value` (`float`): Millimeters, or radians for an angle.
    * `like` (`str`): The letter's text before (`2 in`, `90 deg`).

    Returns:
    * (`str`): The value in that unit (millimeters when it has none).
    """
    unit: str = like.split()[-1] if like.split() else "mm"
    if unit == "deg":
        return f"{math.degrees(value):.6g} deg"
    if unit not in MM_PER:
        unit = "mm"
    return f"{value / float(MM_PER[unit]):.6g} {unit}"
