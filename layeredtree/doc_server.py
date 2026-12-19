"""The sources' pages, served to the user's own browser (`T.d~3` #S3).

The GUI answers on a port of this machine: a page's Markdown is made
HTML as it is asked for, so that what is read is what was last saved.
Each source is at its own name (`/guide/shops.html`), wherever it is
on disk; a link to a page of another source (`neighbor_links`) goes to
that source's own place here, or to its published address when it is
not shown.  `/` is the application's front page.

It only reads, only answers this machine, and only serves pages,
drawings and text files inside the sources switched on (`Site`), never
a hidden file, nor one's notes.  Pages are followed from other people
too: no page may run a script (`POLICY`).  No Qt here.
"""

import html
import os
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from . import identity, launches, neighbor_pages
from .doc_contents import first_heading
from .doc_links import SCHEME
from .doc_tutorials import is_tutorial, with_box
from .docs_html import PAGE, README, navigation, reading_order, to_html
from .layers import Layer
from .overrides import override

# Only this machine may connect.
HOST: str = "127.0.0.1"

# What a page may do in the browser: show its style and our drawings.
POLICY: str = (
    "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:"
)

# What is served, by suffix; a page's `.md` is made HTML.
HTML: str = "text/html; charset=utf-8"
TEXT: str = "text/plain; charset=utf-8"
TYPES: dict[str, str] = {
    ".svg": "image/svg+xml",
    ".toml": TEXT,
    ".txt": TEXT,
    ".py": TEXT,
}

# The files beside the front page served with it.
FRONT_FILES: frozenset[str] = frozenset(("LICENSE",))


# Class `Site`:
@dataclass(frozen=True, slots=True)
class Site:
    """What is served: replaced whole when the workspace changes, so
    that a request never sees half a change.

    Attributes:
    * `sources` (`tuple[tuple[str, Path], ...]`): Each source's name
      and top, resolved, in the tree's order.
    * `front` (`Path | None`): The front page, `None` for a list of
      the sources.

    Constructor:
    * `Site(sources, front=None)`
    """

    # Constructor arguments:
    sources: tuple[tuple[str, Path], ...] = field(init=True)
    front: Path | None = field(init=True, default=None)

    def place_of(self, file: Path) -> str:
        """Return where a file is served.

        Arguments:
        * `file` (`Path`): The file, resolved.

        Returns:
        * (`str`): Its path on the server, quoted, a page's ending
          `.html`, a directory's `/`; "" when it is not served.
        """
        if self.front is not None:
            if file == self.front:
                return "/"
            if file.parent == self.front.parent and file.name in FRONT_FILES:
                return f"/{file.name}"
        name: str
        top: Path
        for name, top in sorted(
            self.sources, key=lambda each: -len(each[1].parts)
        ):
            if file.is_relative_to(top):
                inside: Path = file.relative_to(top)
                if any(part.startswith(".") for part in inside.parts):
                    return ""
                if inside.suffix == ".md":
                    inside = inside.with_suffix(".html")
                rest: str = "" if file == top else inside.as_posix()
                if rest and file.is_dir():
                    rest += "/"
                return quote(f"/{name}/{rest}")
        return ""

    def file_at(self, path: str) -> Path | None:
        """Return the file a path on the server names.

        Arguments:
        * `path` (`str`): The path, unquoted, from `/`.

        Returns:
        * (`Path | None`): The file or directory, resolved, which may
          not exist; `None` outside every source.
        """
        name: str
        rest: str
        name, _slash, rest = path.lstrip("/").partition("/")
        if self.front is not None and name in FRONT_FILES and not rest:
            return self.front.parent / name
        top: Path | None = dict(self.sources).get(name)
        if top is None or "\0" in rest:
            return None
        if any(part.startswith(".") for part in rest.split("/")):
            return None
        file: Path = (top / rest.lstrip("/")).resolve()
        return file if file.is_relative_to(top) else None


# Class `Answer`:
@dataclass(frozen=True, slots=True)
class Answer:
    """What a request is answered with.

    Attributes:
    * `status` (`HTTPStatus`): Found, not found, or elsewhere.
    * `body` (`bytes`): What is sent.
    * `kind` (`str`): Its `Content-Type`.
    * `location` (`str`): Where to go instead, "" for here.

    Constructor:
    * `Answer(status, body=b"", kind=HTML, location="")`
    """

    # Constructor arguments:
    status: HTTPStatus = field(init=True)
    body: bytes = field(init=True, default=b"")
    kind: str = field(init=True, default=HTML)
    location: str = field(init=True, default="")


# Function `not_found()`:
def not_found(why: str) -> Answer:
    """Return the page saying that there is no such page.

    Arguments:
    * `why` (`str`): What is wrong.

    Returns:
    * (`Answer`): The answer, with a link to the front page.
    """
    body: str = (
        f"<h1>Not here</h1>\n<p>{html.escape(why)}</p>\n"
        '<p><a href="/">The front page</a></p>\n'
    )
    page: str = PAGE.format(title="Not here", nav="", body=body)
    return Answer(HTTPStatus.NOT_FOUND, page.encode())


# Function `link_from()`:
def link_from(page: Path, site: Site) -> Callable[[str], str]:
    """Return what turns the links of a page into the server's.

    Arguments:
    * `page` (`Path`): The page, resolved.
    * `site` (`Site`): What is served.

    Returns:
    * (`Callable[[str], str]`): Gives the link for the one written: a
      page here, else a web address, else as written.
    """

    def link(target: str) -> str:
        """Return one link."""
        # A neighbor's page: here when its source is shown.
        place: neighbor_pages.Place | None = neighbor_pages.find(target, page)
        if place is not None:
            here: str = "" if place.file is None else site.place_of(place.file)
            if not here:
                return place.url or target
            return here + (f"#{place.anchor}" if place.anchor else "")
        if not target or SCHEME.match(target) or target.startswith("#"):
            return target

        # A file of its own source, or beside the front page.
        path: str
        mark: str
        anchor: str
        path, mark, anchor = target.partition("#")
        file: Path = (page.parent / unquote(path)).resolve()
        here = site.place_of(file)
        return here + mark + anchor if here else target

    return link


# Function `page_html()`:
def page_html(page: Path, site: Site) -> str:
    """Return a page's HTML, its links the server's.

    Arguments:
    * `page` (`Path`): The `.md` page, resolved.
    * `site` (`Site`): What is served.

    Returns:
    * (`str`): The HTML, with the bar of its source's pages when the
      source has a first page.

    Raises:
    * `OSError`: When it can not be read.
    * `UnicodeDecodeError`: When it is not UTF-8.
    """
    markdown: str = page.read_text(encoding="utf-8")
    if is_tutorial(page):
        markdown = with_box(markdown)
    return to_html(
        markdown,
        first_heading(page),
        bar_html(page, site),
        link_from(page, site),
    )


# Function `bar_html()`:
def bar_html(page: Path, site: Site) -> str:
    """Return a page's bar: its source's pages before and after it.

    Arguments:
    * `page` (`Path`): The `.md` page, resolved.
    * `site` (`Site`): What is served.

    Returns:
    * (`str`): The bar's HTML; "" when its source has no first page, or
      a page whose title can not be read (that page alone is wrong).
    """
    top: Path
    for _name, top in site.sources:
        if page.is_relative_to(top) and (top / README).is_file():
            try:
                order: list[tuple[Path, int]] = [
                    (top / README, 0),
                    *reading_order(top, top, 0, []),
                ]
                return navigation(top, order).get(page, "")
            except (OSError, UnicodeDecodeError):
                return ""
    return ""


# Function `list_html()`:
def list_html(site: Site) -> str:
    """Return the page listing the sources, for an application with no
    front page.

    Arguments:
    * `site` (`Site`): What is served.

    Returns:
    * (`str`): The HTML.
    """
    items: str = "".join(
        f'<li><a href="{quote(f"/{name}/")}">{html.escape(name)}</a></li>\n'
        for name, _top in site.sources
    )
    return PAGE.format(
        title="Sources", nav="", body=f"<h1>Sources</h1>\n<ul>\n{items}</ul>\n"
    )


# Function `answer()`:
def answer(asked: str, site: Site) -> Answer:
    """Answer a request.

    Arguments:
    * `asked` (`str`): The path asked for, quoted, with any `?...`.
    * `site` (`Site`): What is served.

    Returns:
    * (`Answer`): The page, drawing or file; or why there is none.
    """
    # The front page, or the list of the sources.
    path: str = unquote(urlsplit(asked).path)
    found: Path | None
    if path == "/":
        if site.front is None or not site.front.is_file():
            return Answer(HTTPStatus.OK, list_html(site).encode())
        found = site.front
    else:
        found = site.file_at(path)
    if found is None:
        return not_found(f"{path} is in no source that is switched on.")

    # A directory is its `README.md`, its own address ending in `/`, so
    # that the page's drawings are found.
    if found.is_dir():
        if not path.endswith("/"):
            return Answer(
                HTTPStatus.MOVED_PERMANENTLY, location=quote(f"{path}/")
            )
        found = found / README
    try:
        return file_answer(found, site) or not_found(
            f"There is no page {path}."
        )
    except (OSError, UnicodeDecodeError) as error:
        return not_found(f"{path} can not be read: {error}")


# Function `file_answer()`:
def file_answer(file: Path, site: Site) -> Answer | None:
    """Answer with a file of a source.

    Arguments:
    * `file` (`Path`): The file, resolved; a page's as `.html` or
      `.md`.
    * `site` (`Site`): What is served.

    Returns:
    * (`Answer | None`): It, a page made HTML; `None` when it is not
      there, or of a kind that is not served.

    Raises:
    * `OSError`: When it can not be read.
    * `UnicodeDecodeError`: When a page is not UTF-8.
    """
    page: Path = file.with_suffix(".md")
    if file.suffix in (".html", ".md") and page.is_file():
        return Answer(HTTPStatus.OK, page_html(page, site).encode())
    kind: str = (
        TEXT if file.name in FRONT_FILES else TYPES.get(file.suffix, "")
    )
    if kind and file.is_file():
        return Answer(HTTPStatus.OK, file.read_bytes(), kind)
    return None


# Class `DocServer`:
class DocServer(ThreadingHTTPServer):
    """The server, with what it serves now.

    Attributes:
    * `site` (`Site`): What is served, replaced whole by the GUI.
    """

    daemon_threads = True
    # On Windows, reusing an address would share another GUI's port.
    allow_reuse_address = os.name != "nt"

    def __init__(self, port: int, site: Site) -> None:
        """Open the port.

        Arguments:
        * `port` (`int`): The port, 0 for any free one.
        * `site` (`Site`): What is served.

        Raises:
        * `OSError`: When the port is taken.
        """
        self.site: Site = site
        super().__init__((HOST, port), Handler)

    @property
    def url(self) -> str:
        """The server's own address, without a last `/`."""
        return f"http://{HOST}:{self.server_port}"

    def page_url(self, page: Path) -> str:
        """Return a page's address.

        Arguments:
        * `page` (`Path`): The `.md` page.

        Returns:
        * (`str`): The address; "" when it is not served.
        """
        place: str = self.site.place_of(page.resolve())
        return self.url + place if place else ""


# Class `Handler`:
class Handler(BaseHTTPRequestHandler):
    """Answers the browser: only `GET` and `HEAD`, so nothing can be
    changed."""

    def send(self, *, body: bool) -> None:
        """Answer one request.

        Arguments:
        * `body` (`bool`): False for `HEAD`, which wants no body.
        """
        # Only asked for by this machine's own name: another site's
        # page can not read ours through a name of its own.
        assert isinstance(self.server, DocServer)
        port: int = self.server.server_port
        if self.headers.get("Host") not in (
            f"{HOST}:{port}",
            f"localhost:{port}",
        ):
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        found: Answer = answer(self.path, self.server.site)
        self.send_response(found.status)
        if found.location:
            self.send_header("Location", found.location)
        self.send_header("Content-Type", found.kind)
        self.send_header("Content-Length", str(len(found.body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if body:
            self.wfile.write(found.body)

    # `http.server` calls these by their names.
    def do_GET(self) -> None:  # pylint: disable=invalid-name
        """Send a page."""
        self.send(body=True)

    def do_HEAD(self) -> None:  # pylint: disable=invalid-name
        """Send a page's headers."""
        self.send(body=False)

    @override
    def log_message(self, format: str, *args: object) -> None:
        """Keep quiet: the GUI's terminal is the user's."""
        del format, args


# Function `front_page()`:
def front_page() -> Path | None:
    """Return the application's front page.

    Returns:
    * (`Path | None`): The page, resolved; `None` for none.
    """
    app: identity.Identity = identity.current()
    page: Path = app.project / app.front_page
    return page.resolve() if app.front_page and page.is_file() else None


# Function `serve()`:
def serve(site: Site, port: int) -> DocServer:
    """Serve the pages in a thread of their own.

    Arguments:
    * `site` (`Site`): What is served.
    * `port` (`int`): The port wanted, the same each run so that
      bookmarks go on working; another when it is taken (a second
      GUI), 0 for any.

    Returns:
    * (`DocServer`): The server (`shutdown()` stops it).

    Raises:
    * `OSError`: When no port can be opened.
    """
    made: DocServer
    try:
        made = DocServer(port, site)
    except OSError:
        made = DocServer(0, site)
    threading.Thread(
        target=made.serve_forever, name="pages", daemon=True
    ).start()
    return made


# What is served, and the server once it is open (lists, so that they
# are set without `global`).
SITE: list[Site] = [Site(())]
RUNNING: list[DocServer] = []


# Function `show()`:
def show(layers: Iterable[Layer]) -> None:
    """Serve these sources from now on, and follow the links between
    them (`neighbor_pages`); one's notes are never served.

    Arguments:
    * `layers` (`Iterable[Layer]`): The sources switched on.
    """
    sources: tuple[tuple[str, Path], ...] = tuple(
        (layer.name, layer.root.resolve())
        for layer in layers
        if not layer.notes
    )
    neighbor_pages.show_sources([top for _name, top in sources])
    SITE[0] = Site(sources, front_page())
    server: DocServer
    for server in RUNNING:
        server.site = SITE[0]


# Function `running()`:
def running() -> DocServer:
    """Return the pages' server, opened the first time: on the
    application's own port, but where no browser is started (the
    tests, a headless run) on any free one.

    Returns:
    * (`DocServer`): The server.

    Raises:
    * `OSError`: When no port can be opened.
    """
    if not RUNNING:
        port: int = identity.current().pages_port
        RUNNING.append(serve(SITE[0], 0 if launches.BLOCKED[0] else port))
    return RUNNING[0]


# Function `page_problem()`:
def page_problem(page: Path) -> str:
    """Return why a page can not be opened in the browser.

    Arguments:
    * `page` (`Path`): The `.md` page.

    Returns:
    * (`str`): Why not, "" when it can.
    """
    if SITE[0].place_of(page.resolve()):
        return ""
    return "Only a page of a source that is switched on opens in a browser"
