"""The shops' dialogs (`T.g~6` #141, #j89): [New Machine] and [New
Catalog], opened by the application's `open_dialog()`.
"""

from pathlib import Path

from layeredtree.gui import prompt

# Only for its type: imported when a catalog is opened (#68), since it
# fetches the PDF packages.
from layeredtree.gui.app import App
from layeredtree.gui.window import Window, cancel_row, say_problem
from layeredtree.packages import require

from .shop_app import (
    NEW_MACHINE_KINDS,
    add_ignores,
    controller_templates,
    ignores_needed,
    pdf_pages,
)

# The answers to which pages a source checkout shows (`T.d~8` #e17).

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QObject,
)
from PySide6.QtWidgets import (  # noqa: E402
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Function `offer_ignores()`:
def offer_ignores(window: Window) -> None:
    """Offer to keep catalogs' `pages/` out of version control (#51;
    moved from `Window`, `T.t~5` #q15).

    Arguments:
    * `window` (`Window`): The window asking.
    """
    if window.model.shop is None:
        return
    needed: list[tuple[Path, str]] = ignores_needed(window.model.shop.parent)
    if not needed:
        return
    lines: str = "\n".join(f"{path}:  {line}" for path, line in needed)
    if not prompt.ask_yes_no(
        window.here(),
        "Keep the PDFs out of version control?",
        "A catalog's PDF and its pages are never under version "
        f"control.  Add these lines?\n\n{lines}",
    ):
        window.model.say("Not added: " + lines.replace("\n", "; "))
        return
    try:
        add_ignores(needed)
    except OSError as error:
        window.model.say(str(error), problem=True)


# Class `NewCatalogDialog`:
# A form: its widgets, its model and its shop.
class NewCatalogDialog(QDialog):  # pylint: disable=too-many-instance-attributes
    """The questions for a new catalog (`T.c~6.3` #61).

    Its vendor, its edition, its PDF, and whether the PDF is copied
    into the catalog's `pages/` or linked to.  [Create] stays grey
    until all three are given.

    Attributes:
    * `model` (`App`): What every window shows.
    * `shop` (`Path | None`): The shop's `shop.toml` it acts on.
    * `vendor` (`QLineEdit`): Who publishes it.
    * `edition` (`QLineEdit`): Which edition.
    * `pdf` (`QLineEdit`): The PDF's file.
    * `how` (`QComboBox`): Link or copy (its data: True to link).
    * `make_button` (`QPushButton`): [Create].
    * `buttons` (`QDialogButtonBox`): [Cancel].
    """

    def __init__(
        self, parent: "Window", model: App, *, shop: Path | None = None
    ) -> None:
        """Make the dialog; `open()` shows it.

        Arguments:
        * `parent` (`Window`): The window it belongs to.
        * `model` (`App`): What every window shows.
        * `shop` (`Path | None`): The shop's `shop.toml` it acts on,
          `None` for the one shown first (#G2).
        """
        super().__init__(parent)
        self.model: App = model
        self.shop: Path | None = model.shop if shop is None else shop
        self.setWindowTitle("New Catalog")
        form: QFormLayout = QFormLayout(self)

        # The vendor, with [Create] beside it, and the edition.
        self.vendor: QLineEdit = QLineEdit()
        self.vendor.setPlaceholderText("e.g. Shars")
        self.vendor.textChanged.connect(self.check)
        self.make_button: QPushButton = QPushButton("Create")
        self.make_button.setDefault(True)
        self.make_button.clicked.connect(self.make_catalog)
        named: QHBoxLayout = QHBoxLayout()
        named.addWidget(self.vendor, 1)
        named.addWidget(self.make_button)
        form.addRow("Vendor:", named)
        self.edition: QLineEdit = QLineEdit()
        self.edition.setPlaceholderText("e.g. 2026")
        self.edition.textChanged.connect(self.check)
        form.addRow("Edition:", self.edition)

        # The PDF, with [Choose...], and how it gets into `pages/`.
        self.pdf: QLineEdit = QLineEdit()
        self.pdf.setPlaceholderText("The catalog's PDF")
        self.pdf.textChanged.connect(self.check)
        choose: QPushButton = QPushButton("Choose...")
        choose.clicked.connect(self.choose_pdf)
        chosen: QHBoxLayout = QHBoxLayout()
        chosen.addWidget(self.pdf, 1)
        chosen.addWidget(choose)
        form.addRow("PDF:", chosen)
        self.how: QComboBox = QComboBox()
        self.how.addItem("Link to it", True)
        self.how.addItem("Copy it", False)
        form.addRow("Into pages/:", self.how)

        # [Cancel].
        self.buttons: QDialogButtonBox = cancel_row(self, form)
        self.check()

    def pdf_path(self) -> Path:
        """Return the PDF as typed or chosen.

        Returns:
        * (`Path`): Its file, `~` expanded.
        """
        return Path(self.pdf.text().strip()).expanduser()

    def check(self) -> None:
        """Grey [Create], saying why, until all three are given."""
        pdf: bool = bool(self.pdf.text().strip()) and self.pdf_path().is_file()
        missing: list[str] = [
            what
            for what, given in (
                ("a vendor", bool(self.vendor.text().strip())),
                ("an edition", bool(self.edition.text().strip())),
                ("a PDF", pdf),
            )
            if not given
        ]
        self.make_button.setEnabled(not missing)
        self.make_button.setToolTip(
            "Give it " + ", ".join(missing) + "." if missing else ""
        )

    def choose_pdf(self) -> None:
        """Choose the PDF ([Choose...]), with Qt's own dialog (#117)."""
        chosen: str = prompt.ask_open_file(
            self,
            "The catalog's PDF",
            "PDF files (*.pdf *.PDF)",
            str(Path.home()),
        )
        if chosen:
            self.pdf.setText(chosen)

    def make_catalog(self) -> None:
        """Make the catalog ([Create]); on a problem, say so and stay."""
        try:
            pdf: Path = self.pdf_path()
            path: Path = self.model.new_catalog(
                self.vendor.text(),
                self.edition.text(),
                pdf,
                link=bool(self.how.currentData()),
                pages=pdf_pages(pdf),
                shop=self.shop,
            )
        except (ValueError, OSError) as error:
            say_problem(self, self.model, error)
            return
        self.accept()
        parent: QObject | None = self.parent()
        if isinstance(parent, Window):
            offer_ignores(parent)
            parent.show_created(path)


# Class `NewMachineDialog`:
class NewMachineDialog(QDialog):
    """The questions for a new machine (#141).

    Its name, its kind, and the controller template it gets its own
    copy of.  [Create] stays grey until there is a name.

    Attributes:
    * `model` (`App`): What every window shows.
    * `shop` (`Path | None`): The shop's `shop.toml` it acts on.
    * `name` (`QLineEdit`): The machine's name.
    * `kind` (`QComboBox`): Its kind (`NEW_MACHINE_KINDS`).
    * `template` (`QComboBox`): The controller template.
    * `make_button` (`QPushButton`): [Create].
    * `buttons` (`QDialogButtonBox`): [Cancel].
    """

    def __init__(
        self, parent: "Window", model: App, *, shop: Path | None = None
    ) -> None:
        """Make the dialog; `open()` shows it.

        Arguments:
        * `parent` (`Window`): The window it belongs to.
        * `model` (`App`): What every window shows.
        * `shop` (`Path | None`): The shop's `shop.toml` it acts on,
          `None` for the one shown first (#G2).
        """
        super().__init__(parent)
        self.model: App = model
        self.shop: Path | None = model.shop if shop is None else shop
        self.setWindowTitle("New Machine")
        form: QFormLayout = QFormLayout(self)

        # The name, with [Create] beside it, grey until there is one.
        self.name: QLineEdit = QLineEdit()
        self.name.setPlaceholderText("e.g. Shop lathe")
        self.name.textChanged.connect(self.check)
        self.make_button: QPushButton = QPushButton("Create")
        self.make_button.setDefault(True)
        self.make_button.clicked.connect(self.make_machine)
        named: QHBoxLayout = QHBoxLayout()
        named.addWidget(self.name, 1)
        named.addWidget(self.make_button)
        form.addRow("Name:", named)

        # The kind, and the template.
        self.kind: QComboBox = QComboBox()
        kind: str
        for kind in NEW_MACHINE_KINDS:
            self.kind.addItem(kind, kind)
        form.addRow("Kind:", self.kind)
        self.template: QComboBox = QComboBox()
        if self.shop is not None:
            name: str
            for name in controller_templates(self.shop):
                self.template.addItem(name, name)
        form.addRow("Controller template:", self.template)

        # [Cancel].
        self.buttons: QDialogButtonBox = cancel_row(self, form)
        self.check()

    def check(self) -> None:
        """Grey [Create], saying why, until there is a name."""
        named: bool = bool(self.name.text().strip())
        self.make_button.setEnabled(named)
        self.make_button.setToolTip(
            "" if named else "Give the machine a name."
        )

    def make_machine(self) -> None:
        """Make the machine ([Create]); on a problem, say so and stay."""
        try:
            path: Path = self.model.new_machine(
                self.name.text(),
                str(self.kind.currentData()),
                str(self.template.currentData()),
                shop=self.shop,
            )
        except (ValueError, OSError) as error:
            say_problem(self, self.model, error)
            return
        self.accept()
        parent: QObject | None = self.parent()
        if isinstance(parent, Window):
            parent.show_created(path)


# Function `open_dialog()`:
def open_dialog(name: str, window: Window) -> bool:
    """Open one of the shops' dialogs in a window.

    Arguments:
    * `name` (`str`): `new_machine` or `new_catalog`.
    * `window` (`Window`): The window.

    Returns:
    * (`bool`): True when it is one of these.
    """
    dialog: QWidget
    match name:
        case "new_machine":
            dialog = NewMachineDialog(
                window, window.model, shop=window.selected_shop()
            )
        case "new_catalog":
            dialog = NewCatalogDialog(
                window, window.model, shop=window.selected_shop()
            )
        case _:
            return False
    prompt.float_in(window.here(), dialog)
    return True
