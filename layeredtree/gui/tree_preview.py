"""The preview tab's view (`T.g~6` #g88, `T.d~8` #i39-#i70).

While "Preview ☐" is ticked, the preview tab, glued right of the tree
tab, shows the `README.md` of the node clicked in the tree, a `.md`
node itself, else the node's own file as text (a `.toml`, `T.d~8`
#j58, #j59), or "No documentation present" (#i78: a click,
not the pointer resting, which changed the view whenever the mouse
moved).  It is read only: the wheel scrolls it, and a link followed
shows what it names here (`T.ge~4` #o28), but nothing else works in
it (#g88s, #g88w).  A click in the tree, not here, opens a node's own
tab (#g88q).
"""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QFontDatabase, QWheelEvent
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..drawing.diagram_file import DIAGRAMS, SUFFIX
from ..overrides import override
from ..page_locks import page_lock
from ..pictures import missing_diagrams
from .doc_viewer import (
    BookButtons,
    BrowseButton,
    DocBrowser,
    EditButton,
    PathLabel,
    PlayButton,
    button_row,
    here,
    home_shown,
)
from .theme import colors
from .views import new_diagram

# The Preview's page bar's history buttons (`T.ge~4` #o29, #o40).
BACK: str = "◀ Back"
FORWARD: str = "Forward ▶"

# [Edit]'s tooltip when the Preview shows no page (#o48).
NO_PAGE_TO_EDIT: str = "Not a page: nothing to edit here"

# Shown for a node with no page (#g88r).
NO_PAGE: str = "No documentation present"

# Shown before a node is clicked.
NO_NODE: str = "Click a tree node to preview it."

# The button making a page's missing diagram (`T.ge~4` #s45c, #u24).
NEW_DIAGRAM: str = "New Diagram"


def _no_lines(_node: str) -> list[str]:
    """Return no issue lines (until the window gives its own).

    Arguments:
    * `_node` (`str`): The node's path (unused).

    Returns:
    * (`list[str]`): None.
    """
    return []


def _nothing() -> None:
    """Do nothing (the default `shown`)."""


def _no_link(_url: str) -> None:
    """Follow no link (the default `follow_link`).

    Arguments:
    * `_url` (`str`): The link, resolved.
    """


def _no_page(_node: str) -> Path | None:
    """Return no page (the default `page_of`).

    Arguments:
    * `_node` (`str`): The node's path.

    Returns:
    * (`Path | None`): Always `None`.
    """
    return None


class PreviewPage(DocBrowser):
    """A page shown read only: the wheel scrolls it and a link may be
    clicked (`T.ge~4` #o28), and nothing else works in it, text
    selection and Ctrl+wheel zoom included (#g88s, #g88w).

    Attributes: those of `DocBrowser`.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make an empty, read only page.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # No text selection, no focus, no menu; a link's click is the
        # preview's to follow (`anchorClicked`), not Qt's.
        super().__init__(parent)
        self.setOpenExternalLinks(False)
        self.setOpenLinks(False)
        self.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
        )
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        """Scroll, never zoom (Qt's override).

        Arguments:
        * `event` (`QWheelEvent`):
          The wheel's turn.
        """
        # Ctrl+wheel is dropped: the wheel only scrolls (#g88s).
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.accept()
            return
        super().wheelEvent(event)


# One widget for each thing it may show, and the window's three
# callbacks: no fewer will do.
class TreePreview(QStackedWidget):  # pylint: disable=too-many-instance-attributes
    """The preview tab's view: a page, a file's text, a drawing, or
    "No documentation present".

    Attributes:
    * `drawing` (`QSvgWidget`):
      An `.svg` node, drawn in proportion (`T.g~6` #k05).
    * `page` (`PreviewPage`):
      The page shown.
    * `empty` (`QLabel`):
      "No documentation present", and the node's issues.
    * `shown` (`Callable[[], None]`):
      Called after each change of what is shown (the page bar's,
      `T.ge~4` #o43a).
    * `file` (`Path | None`): The file shown as text or drawn; `None`
      for a page or nothing.
    * `follow_link` (`Callable[[str], None]`):
      Follows a link clicked in the page, given as a URL resolved
      against the page (`T.ge~4` #o28; the window's).
    * `file_of` (`Callable[[str], Path | None]`):
      Returns a node's own file, shown as text with no page; `None`
      for none (#j59).
    * `text` (`QPlainTextEdit`):
      A file's text, read only, the node's issues above it.
    * `lines_of` (`Callable[[str], list[str]]`):
      A node's issues, one line each (`T.d~8` #i09; the window's).
    * `node` (`str`):
      The node shown; "" before the first.
    * `page_of` (`Callable[[str], Path | None]`):
      Returns a node's page, `None` for none.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make the view, showing no node yet.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # The page and the words for none.
        super().__init__(parent)
        self.page: PreviewPage = PreviewPage(self)
        self.empty: QLabel = QLabel(NO_NODE, self)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.text: QPlainTextEdit = QPlainTextEdit(self)
        self.text.setReadOnly(True)
        self.text.setTextInteractionFlags(
            Qt.TextInteractionFlag.NoTextInteraction
        )
        self.text.setFont(
            QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        )
        self.drawing: QSvgWidget = QSvgWidget(self)
        self.drawing.renderer().setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio
        )
        self.addWidget(self.page)
        self.addWidget(self.drawing)
        self.addWidget(self.empty)
        self.addWidget(self.text)
        self.setCurrentWidget(self.empty)
        self.node: str = ""

        # The window's part.
        self.page_of: Callable[[str], Path | None] = _no_page
        self.file_of: Callable[[str], Path | None] = _no_page
        self.lines_of: Callable[[str], list[str]] = _no_lines
        self.follow_link: Callable[[str], None] = _no_link
        self.shown: Callable[[], None] = _nothing
        self.file: Path | None = None
        self.page.anchorClicked.connect(self.link_clicked)

    def shown_file(self) -> Path | None:
        """Return the file shown: the page, or the file shown as text
        or drawn.

        Returns:
        * (`Path | None`): The file; `None` for none.
        """
        if self.currentWidget() is self.page:
            return Path(self.page.page.toLocalFile())
        return self.file

    def link_clicked(self, url: QUrl) -> None:
        """Follow a link clicked in the page (`T.ge~4` #o28).

        Arguments:
        * `url` (`QUrl`): The link as written, resolved here against
          the page.
        """
        # A link between sources leads to the page here (`T.d~3` #S5).
        target: str = here(
            url.toString(QUrl.ComponentFormattingOption.FullyEncoded),
            Path(self.page.page.toLocalFile()),
        )
        self.follow_link(self.page.page.resolved(QUrl(target)).toString())

    def show_page(self, page: Path) -> None:
        """Show a page that is no node's (a link to one the view
        hides, or outside every layer, `T.ge~4` #o28).

        Arguments:
        * `page` (`Path`): The page.
        """
        self.page.show_file(page)
        self.setCurrentWidget(self.page)
        self.shown()

    def show_node(self, node: str) -> None:
        """Show a node's page, or "No documentation present"; "" shows
        no node (a new preview, after Keep, `T.d~8` #i62); then tell
        the page bar (`shown`).

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.file = self.file_of(node) if node else None
        self._show_node(node)
        self.shown()

    def _show_node(self, node: str) -> None:
        """Show a node's page, or what stands for it (`show_node()`).

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.node = node
        if not node:
            self.empty.setText(NO_NODE)
            self.setCurrentWidget(self.empty)
            return
        page: Path | None = self.page_of(node)

        # A drawing with no page of its own: drawn (`T.g~6` #k05).
        file: Path | None = self.file_of(node)
        if (
            (page is None or not page.is_file())
            and file is not None
            and file.suffix == ".svg"
        ):
            self.drawing.load(str(file))
            if self.drawing.renderer().isValid():
                self.setCurrentWidget(self.drawing)
                return
        if page is None or not page.is_file():
            # No page: its own file's text, its issues above it
            # (`T.d~8` #j59); else the words, its issues under them
            # (#i09).
            text: str = self.file_text(node)
            if text:
                self.text.setPlainText(
                    "\n\n".join([*self.lines_of(node), text])
                )
                self.setCurrentWidget(self.text)
                return
            self.empty.setText("\n\n".join([NO_PAGE, *self.lines_of(node)]))
            self.setCurrentWidget(self.empty)
            return
        self.page.show_file(page)
        self.setCurrentWidget(self.page)

    def file_text(self, node: str) -> str:
        """Return a node's own file's text, "" when it has none or it
        is not text (`T.d~8` #j59).

        Arguments:
        * `node` (`str`): The node's path.

        Returns:
        * (`str`): The text.
        """
        file: Path | None = self.file_of(node)
        if file is None or not file.is_file():
            return ""
        try:
            return file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ""


class PreviewBook(BookButtons):
    """[Prev Page] [Up] [Next Page] in the Preview: a page reached is
    shown as a link to it would be, its node selected, the step in the
    history (`T.ge~4` #o46).

    Attributes: those of `BookButtons`, and
    * `follow` (`Callable[[str], None]`):
      Follows a link (the Preview's `follow_link`).
    """

    def __init__(self, view: TreePreview) -> None:
        """Make the buttons for the Preview's page.

        Arguments:
        * `view` (`TreePreview`):
          The Preview.
        """
        super().__init__(view.page)
        self.view: TreePreview = view

    @override
    def go(self, path: Path | None) -> None:
        """Show a page of the book as a link to it would.

        Arguments:
        * `path` (`Path | None`):
          The page, or `None` (nothing is done).
        """
        if path is not None:
            self.view.follow_link(QUrl.fromLocalFile(str(path)).toString())


# The bar's buttons, one each: no fewer will do.
class PreviewPane(QWidget):  # pylint: disable=too-many-instance-attributes
    """The preview tab: the page bar above the Preview, the same as a
    page tab's (`T.ge~4` #o43a, #o44): ◀ Back and Forward ▶ (#o40),
    [Prev Page] [Up] [Next Page] in a book, [▶ Play] on a tutorial,
    [Edit]: WHAT (#o41, #o75-#o80), [Open in Browser], and where the
    page is.

    Attributes:
    * `back` (`QPushButton`): ◀ Back (the window's to wire).
    * `book` (`PreviewBook`): [Prev Page] [Up] [Next Page].
    * `browse` (`BrowseButton`): [Open in Browser].
    * `browser` (`DocBrowser`): The page (as a `DocView`'s, for
      [Open in Browser] and [▶ Play]).
    * `edit_button` (`EditButton`): [Edit]: WHAT, the page or the
      chosen image's source, greyed with why.
    * `forward` (`QPushButton`): Forward ▶ (the window's to wire).
    * `player` (`PlayButton`): [▶ Play], shown on a tutorial's page.
    * `view` (`TreePreview`): The Preview.
    * `where` (`PathLabel`): The file shown, shortened to fit.
    * `missing` (`QWidget`): Shown while the page shows an image with
      no diagram (`T.ge~4` #s45c): `missing_line`, red, then
      `new_button`.
    * `missing_line` (`QLabel`): "No diagram NAME", red.
    * `new_button` (`QPushButton`): [New Diagram]: makes it and opens
      its editor; greyed, saying why, on a page that may not change.
    * `missing_name` (`str`): The first image with no diagram; "" for
      none.
    * `edit` (`Signal`): Asks for a page to be edited (`str`).
    * `drawing` (`Signal`): Asks for a drawing's source to be opened
      in its tab (`str`).
    * `play` (`Signal`): Asks for a tutorial to be played (`str`).
    * `problem` (`Signal`): What went wrong, for the top line.
    * `told` (`Signal`): What was done, for the top line.
    """

    # As a `DocView`'s.
    problem: Signal = Signal(str)
    told: Signal = Signal(str)
    play: Signal = Signal(str)
    edit: Signal = Signal(str)
    drawing: Signal = Signal(str)

    def __init__(self, view: TreePreview) -> None:
        """Put the bar above the Preview.

        Arguments:
        * `view` (`TreePreview`):
          The Preview.
        """
        super().__init__()
        self.view: TreePreview = view
        self.browser: DocBrowser = view.page
        self.back: QPushButton = QPushButton(BACK)
        self.forward: QPushButton = QPushButton(FORWARD)
        self.book: PreviewBook = PreviewBook(view)
        # [▶ Play] and [Open in Browser] need only a `DocView`'s
        # `browser` and signals, which this pane has too.
        self.player: PlayButton = PlayButton(self)  # type: ignore[arg-type]
        self.edit_button: EditButton = EditButton(self.browser, self.page_file)
        self.edit_button.page.connect(self.edit)
        self.edit_button.drawing.connect(self.drawing)
        self.browse: BrowseButton = BrowseButton(self)  # type: ignore[arg-type]
        self.where: PathLabel = PathLabel()

        # An image with no diagram: said in red, with [New Diagram]
        # (`T.ge~4` #s45c, #u24).
        self.missing: QWidget = QWidget()
        missing_row: QHBoxLayout = QHBoxLayout(self.missing)
        missing_row.setContentsMargins(0, 0, 0, 0)
        self.missing_line: QLabel = QLabel()
        self.missing_line.setStyleSheet(f"color: {colors().problem}")
        self.new_button: QPushButton = QPushButton(NEW_DIAGRAM)
        self.new_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.new_button.clicked.connect(self.make_missing)
        missing_row.addWidget(self.missing_line)
        missing_row.addWidget(self.new_button)
        missing_row.addStretch(1)
        self.missing_name: str = ""

        # The buttons wrap onto more lines when the tab is narrow, as
        # a page tab's (`T.d~8` #e48); the path on its own line.
        widgets: tuple[QWidget, ...] = (
            self.back,
            self.forward,
            self.book,
            self.player,
            self.browse,
            self.edit_button,
            self.edit_button.what,
        )
        widget: QWidget
        for widget in widgets:
            widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        row: QWidget = button_row(widgets)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(row)
        layout.addWidget(self.where)
        layout.addWidget(self.missing)
        layout.addWidget(view, 1)
        view.shown = self.show_state
        self.show_state()

    def show_state(self) -> None:
        """Show what the Preview shows: a page's path, its book's
        buttons and [Edit] (greyed on a read only page, saying why);
        for no page, [Edit] greyed (#o48) and the book's buttons
        hidden."""
        file: Path | None = self.view.shown_file()
        page: bool = self.view.currentWidget() is self.view.page
        self.where.set_path(
            "" if file is None else home_shown(file),
            "" if file is None else str(file),
        )
        if page and file is not None:
            self.book.show_book(file)
            self.browse.show_state()
        else:
            self.book.show_book(Path())
            self.browse.setEnabled(False)
            self.browse.setToolTip("Not a page: nothing to open in a browser")
        self.edit_button.show_state()
        self.show_missing(file if page else None)

    def show_missing(self, file: Path | None) -> None:
        """Say the page's first image with no diagram, in red, with
        [New Diagram] (`T.ge~4` #s45c); hide them when there is none.

        Arguments:
        * `file` (`Path | None`): The page shown; `None` for none.
        """
        names: list[str] = []
        if file is not None:
            try:
                names = missing_diagrams(
                    file, file.read_text(encoding="utf-8")
                )
            except (OSError, UnicodeDecodeError):
                names = []
        self.missing_name = names[0] if names else ""
        self.missing.setVisible(bool(names))
        if not names:
            return
        assert file is not None
        self.missing_line.setText(f"No diagram {self.missing_name}")
        why: str = page_lock(file)
        self.new_button.setEnabled(not why)
        self.new_button.setToolTip(
            why or f"Make {DIAGRAMS}/{self.missing_name}{SUFFIX} and draw it"
        )

    def make_missing(self) -> None:
        """[New Diagram]: make the missing diagram beside the page and
        open it in its tab; the page shows its drawing (#s45c)."""
        file: Path | None = self.view.shown_file()
        if file is None or not self.missing_name or page_lock(file):
            return
        try:
            made: Path = new_diagram(file.parent, self.missing_name)
        except OSError as error:
            self.problem.emit(str(error))
            return
        self.browser.read_again()
        self.show_state()
        self.drawing.emit(str(made))

    def page_file(self) -> tuple[Path | None, str]:
        """Return the page shown, for [Edit]: Markdown.

        Returns:
        * (`tuple[Path | None, str]`): Its file, and why it may not be
          edited ("" when it may); `None` and why when no page is
          shown (#o48).
        """
        file: Path | None = self.view.shown_file()
        if file is None or self.view.currentWidget() is not self.view.page:
            return None, NO_PAGE_TO_EDIT
        return file, page_lock(file)
