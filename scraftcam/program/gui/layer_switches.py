"""The layer switches' row at the top of each window (`T.d~8` #i15,
#i16, #S4): a checkbox per layer in its colour, a ▾ on each followed
source (Update, Remove), and [Add Source] at its end.

The row only shows and reports; the window acts (`Window.switch_row`).
"""

import functools
from collections.abc import Callable

from ..overlay.switches import Switch, shown
from ..packages import require

require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import (  # noqa: E402
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QToolButton,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The ▾ menu's words.
UPDATE: str = "Update"
REMOVE: str = "Remove"

# The button that follows a source.
ADD_SOURCE: str = "Add Source"


# Class `SwitchRow`:
class SwitchRow(QWidget):
    """A row of layer switches.

    Attributes:
    * `boxes` (`dict[str, QCheckBox]`): Each layer's box, by name.
    * `menus` (`dict[str, QToolButton]`): Each followed source's ▾,
      by its layer's name.
    * `add_button` (`QPushButton`): [Add Source].
    * `switched` (`Callable[[str, bool], None]`): Called with a
      layer's name and whether it was switched on.
    * `source_action` (`Callable[[str, str], None]`): Called with a
      source's layer name and `UPDATE` or `REMOVE`.
    * `shown_switches` (`list[Switch]`): What the row shows.
    """

    def __init__(
        self,
        switched: Callable[[str, bool], None],
        source_action: Callable[[str, str], None],
    ) -> None:
        """Make the row, empty but for its label and [Add Source].

        Arguments:
        * `switched` (`Callable[[str, bool], None]`): What a box does.
        * `source_action` (`Callable[[str, str], None]`): What a ▾
          menu's choice does.
        """
        super().__init__()
        self.setObjectName("layerSwitches")
        self.switched: Callable[[str, bool], None] = switched
        self.source_action: Callable[[str, str], None] = source_action
        self.boxes: dict[str, QCheckBox] = {}
        self.menus: dict[str, QToolButton] = {}
        self.shown_switches: list[Switch] = []
        line: QHBoxLayout = QHBoxLayout(self)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(QLabel("Layers:"))
        line.addStretch(1)
        self.add_button: QPushButton = QPushButton(ADD_SOURCE)
        self.add_button.setObjectName("layerAddSource")
        self.add_button.setToolTip(
            "Follow a shop or someone's notes: an archive, a GitHub, git "
            "or hg repository, or a directory"
        )
        line.addWidget(self.add_button)
        self.line: QHBoxLayout = line

    def show_switches(self, switches: list[Switch]) -> None:
        """Show these switches, each ticked as it is on; the row is
        remade only when the layers change.

        Arguments:
        * `switches` (`list[Switch]`): Each layer's switch, in order.
        """
        if switches != self.shown_switches:
            self.remake(switches)
        name: str
        box: QCheckBox
        for name, box in self.boxes.items():
            box.blockSignals(True)
            box.setChecked(shown(name))
            box.blockSignals(False)

    def remake(self, switches: list[Switch]) -> None:
        """Make the row's boxes and menus again.

        Arguments:
        * `switches` (`list[Switch]`): Each layer's switch, in order.
        """
        widget: QWidget
        for widget in [*self.boxes.values(), *self.menus.values()]:
            self.line.removeWidget(widget)
            widget.deleteLater()
        self.boxes = {}
        self.menus = {}
        self.shown_switches = list(switches)
        place: int = 1  # After "Layers:".
        switch: Switch
        for switch in switches:
            box: QCheckBox = QCheckBox(switch.name)
            box.setObjectName(f"layerSwitch:{switch.name}")
            box.setStyleSheet(f"color: {switch.color}")
            box.setToolTip(
                f"Show or hide the layer {switch.name} "
                f"({switch.kind}, {switch.root})"
            )
            box.toggled.connect(functools.partial(self.switched, switch.name))
            self.line.insertWidget(place, box)
            self.boxes[switch.name] = box
            place += 1
            if switch.url:
                self.line.insertWidget(place, self.make_menu(switch))
                place += 1

    def make_menu(self, switch: Switch) -> QToolButton:
        """Return a followed source's ▾: [Update] and [Remove].

        Arguments:
        * `switch` (`Switch`): Its switch.

        Returns:
        * (`QToolButton`): The ▾ button.
        """
        button: QToolButton = QToolButton()
        button.setObjectName(f"layerSource:{switch.name}")
        button.setText("▾")
        button.setToolTip(f"Update or stop following {switch.url}")
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu: QMenu = QMenu(button)
        word: str
        for word in (UPDATE, REMOVE):
            menu.addAction(word).triggered.connect(
                functools.partial(self.choose, switch.name, word)
            )
        button.setMenu(menu)
        self.menus[switch.name] = button
        return button

    def choose(self, name: str, word: str, _checked: bool = False) -> None:
        """A ▾ menu's choice.

        Arguments:
        * `name` (`str`): The source's layer name.
        * `word` (`str`): `UPDATE` or `REMOVE`.
        * `_checked` (`bool`): Qt's (unused).
        """
        self.source_action(name, word)
