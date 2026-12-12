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

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QFontDatabase, QWheelEvent
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QLabel, QPlainTextEdit, QStackedWidget, QWidget

from ..overrides import override
from .doc_viewer import DocBrowser

# Shown for a node with no page (#g88r).
NO_PAGE: str = "No documentation present"

# Shown before a node is clicked.
NO_NODE: str = "Click a tree node to preview it."


def _no_lines(_node: str) -> list[str]:
    """Return no issue lines (until the window gives its own).

    Arguments:
    * `_node` (`str`): The node's path (unused).

    Returns:
    * (`list[str]`): None.
    """
    return []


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
        self.page.anchorClicked.connect(self.link_clicked)

    def link_clicked(self, url: QUrl) -> None:
        """Follow a link clicked in the page (`T.ge~4` #o28).

        Arguments:
        * `url` (`QUrl`): The link as written, resolved here against
          the page.
        """
        self.follow_link(self.page.page.resolved(url).toString())

    def show_page(self, page: Path) -> None:
        """Show a page that is no node's (a link to one the view
        hides, or outside every layer, `T.ge~4` #o28).

        Arguments:
        * `page` (`Path`): The page.
        """
        self.page.show_file(page)
        self.setCurrentWidget(self.page)

    def show_node(self, node: str) -> None:
        """Show a node's page, or "No documentation present"; "" shows
        no node (a new preview, after Keep, `T.d~8` #i62).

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
