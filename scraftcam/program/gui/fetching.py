"""Fetching missing followed shops in the background (`T.g~6` #a46).

At start, a followed shop not in the cache is fetched after the
windows are open, on a thread of its own, so a slow or dead URL
never holds the GUI up.  The top line says "Fetching NAME..."; each
shop appears in the tree when it arrives, or a problem is said.
"""

import threading

from overlay_tree_gui.packages import require
from overlay_tree_gui.sources import Source, SourcesError, fetch, missing

from .app import App

# `PySide6` lives in `~/.scraftcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QObject, Qt, Signal  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Class `Fetcher`:
class Fetcher(QObject):
    """Fetches followed shops on a thread, telling the GUI on Qt's.

    Attributes:
    * `arrived` (`Signal`): Carries a source's name and its problem
      ("" when fetched) to Qt's main thread.
    * `model` (`App`): What every window shows.
    * `worker` (`threading.Thread | None`): The fetching thread.
    """

    arrived: Signal = Signal(str, str)

    def __init__(self, model: App) -> None:
        """Make the fetcher; call it on Qt's main thread.

        Arguments:
        * `model` (`App`): What every window shows.
        """
        super().__init__()
        self.model: App = model
        self.worker: threading.Thread | None = None
        self.arrived.connect(self.tell, Qt.ConnectionType.QueuedConnection)

    def start(self) -> bool:
        """Fetch each followed shop not in the cache, in the background.

        Returns:
        * (`bool`): True when there was any to fetch.
        """
        wanted: list[Source] = missing(
            self.model.followed(), self.model.sources_directory
        )
        if not wanted:
            return False
        self.model.say(
            "Fetching " + ", ".join(source.name for source in wanted) + "..."
        )
        self.worker = threading.Thread(
            target=self.fetch_all, args=(wanted,), name="fetch", daemon=True
        )
        self.worker.start()
        return True

    def fetch_all(self, wanted: list[Source]) -> None:
        """Fetch each one (on the thread), telling Qt's thread of each.

        Arguments:
        * `wanted` (`list[Source]`): The sources to fetch.
        """
        for source in wanted:
            problem: str = ""
            try:
                fetch(source.url, self.model.sources_directory)
            except SourcesError as error:
                problem = str(error)
            self.arrived.emit(source.name, problem)

    def tell(self, name: str, problem: str) -> None:
        """Show a fetched shop, or say why it was not (Qt's thread).

        Arguments:
        * `name` (`str`): The source's name.
        * `problem` (`str`): Why it was not fetched, "" when it was.
        """
        if problem:
            self.model.say(f"{name} not fetched: {problem}", problem=True)
            return
        self.model.reload_tree()
        self.model.say(f"Fetched {name}.")
