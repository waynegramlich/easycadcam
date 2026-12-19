"""Tests of `layeredtree.doc_server`: the pages served to the user's
browser (`T.d~3` #S3)."""

import http.client
import tempfile
import unittest
from http import HTTPStatus
from pathlib import Path

from layeredtree import doc_server, neighbor_pages
from layeredtree.doc_server import Answer, Site, answer
from layeredtree.overrides import override

URL: str = "https://example.com/lt"


class DocServerTest(unittest.TestCase):
    """Two sources in different places, and a front page."""

    @override
    def setUp(self) -> None:
        """`mine` links to `their guide`, in a hidden directory."""
        # pylint: disable-next=consider-using-with
        top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.mine: Path = top.resolve() / "package" / "guide"
        self.theirs: Path = top.resolve() / ".hidden" / "lt"
        for source in (self.mine, self.theirs):
            (source / "deep").mkdir(parents=True)
        (self.mine / "SOURCE.toml").write_text(
            f'format = "1.2"\nflavor = "guide"\n[neighbors]\nLT = "{URL}"\n'
            'GONE = "https://example.com/gone"\n'
        )
        (self.mine / "SCHEMA.toml").write_text(
            '[sections]\ntree = "../README.md"\n'
        )
        (self.theirs / "SOURCE.toml").write_text(
            f'format = "1.2"\nflavor = "guide"\nurl = "{URL}"\n'
        )
        self.front: Path = self.mine.parent / "README.md"
        self.front.write_text(
            "# Front\n\n[g](guide/README.md) [v](/LT/deep/views.md#far)\n"
            "[l](LICENSE) [s](secret.txt)\n"
        )
        (self.mine.parent / "LICENSE").write_text("free <b>\n")
        (self.mine.parent / "secret.txt").write_text("secret\n")
        (self.mine / "README.md").write_text("# Mine\n")
        (self.mine / "deep" / "README.md").write_text("# Deep\n")
        (self.mine / "empty").mkdir()
        (self.mine / "deep" / "page.md").write_text(
            f"# Page\n\n[a](../README.md#mine) [b](/LT/deep/views.md)\n"
            f"[c]({URL}/deep/views.md) [d](/GONE/x.md) [e](#page)\n"
            "[f](https://example.com/) [g](tool.toml) ![i](i.svg)\n"
            "[h]() [j](../deep)\n"
        )
        (self.mine / "deep" / "tool.toml").write_text("a = 1\n")
        (self.mine / "deep" / "i.svg").write_text("<svg/>\n")
        (self.mine / "deep" / "data.bin").write_text("x")
        (self.mine / ".git").mkdir()
        (self.mine / ".git" / "x.toml").write_text("")
        (self.theirs / "README.md").write_text("# Theirs\n")
        (self.theirs / "deep" / "views.md").write_text("# Views\n\n## Far\n")
        self.addCleanup(neighbor_pages.show_sources, [])
        neighbor_pages.show_sources([self.theirs])
        self.site: Site = Site(
            (("guide", self.mine), ("their guide", self.theirs)), self.front
        )

    def text(self, path: str) -> str:
        """Return a page that is there."""
        found: Answer = answer(path, self.site)
        self.assertEqual(found.status, 200, path)
        return found.body.decode()

    def test_front(self) -> None:
        """`/` is the front page, its links to each source's place."""
        page: str = self.text("/")
        self.assertIn('href="/guide/README.html"', page)
        self.assertIn('href="/their%20guide/deep/views.html#far"', page)
        self.assertIn('href="/LICENSE"', page)
        self.assertEqual(
            answer("/LICENSE", self.site),
            Answer(HTTPStatus.OK, b"free <b>\n", doc_server.TEXT),
        )
        self.assertEqual(answer("/secret.txt", self.site).status, 404)

    def test_page(self) -> None:
        """A page's links: its own source's, a neighbor's in both
        forms, one whose source is not shown, and the web's."""
        page: str = self.text("/guide/deep/page.html")
        self.assertIn("<title>Page</title>", page)
        self.assertIn('href="/guide/README.html#mine"', page)
        self.assertEqual(
            page.count('href="/their%20guide/deep/views.html"'), 2
        )
        self.assertIn('href="https://example.com/gone/x.md"', page)
        self.assertIn('href="#page"', page)
        self.assertIn('href="https://example.com/"', page)
        self.assertIn('href="/guide/deep/tool.toml"', page)
        self.assertIn('src="i.svg"', page)
        self.assertIn('<a href="">h</a>', page)
        self.assertIn('<a href="/guide/deep/">j</a>', page)
        self.assertIn('<nav class="bar">', page)
        self.assertEqual(self.text("/guide/deep/page.md?x=1"), page)

    def test_switched_off(self) -> None:
        """A neighbor switched off: its published address."""
        site: Site = Site((("guide", self.mine),), self.front)
        page: str = answer("/guide/deep/page.html", site).body.decode()
        self.assertIn(f'href="{URL}/deep/views.md"', page)
        self.assertEqual(answer("/their%20guide/", site).status, 404)

    def test_fresh(self) -> None:
        """What is read is what was last saved."""
        self.assertNotIn("Changed", self.text("/guide/README.html"))
        (self.mine / "README.md").write_text("# Changed\n")
        self.assertIn("Changed", self.text("/guide/README.html"))

    def test_files(self) -> None:
        """Drawings and text as they are; a directory its README."""
        self.assertEqual(
            answer("/guide/deep/i.svg", self.site).kind, "image/svg+xml"
        )
        self.assertEqual(
            answer("/guide/deep/tool.toml", self.site).kind, doc_server.TEXT
        )
        self.assertIn("Theirs", self.text("/their%20guide/"))
        moved: Answer = answer("/their%20guide", self.site)
        self.assertEqual(
            (moved.status, moved.location), (301, "/their%20guide/")
        )

    def test_refused(self) -> None:
        """Nothing outside the sources, hidden, or of another kind."""
        for path in (
            "/guide/../secret.txt",
            "/guide/%2e%2e/secret.txt",
            "/guide//etc/hosts.txt",
            "/guide/.git/x.toml",
            "/guide/deep/data.bin",
            "/guide/empty/",
            "/guide/no.html",
            "/guide/%00.html",
            "/no/page.html",
        ):
            with self.subTest(path=path):
                self.assertEqual(answer(path, self.site).status, 404)
        (self.mine / "out.txt").symlink_to(self.mine.parent / "secret.txt")
        self.assertEqual(answer("/guide/out.txt", self.site).status, 404)

    def test_no_front(self) -> None:
        """Without a front page, `/` lists the sources."""
        page: str = answer("/", Site(self.site.sources)).body.decode()
        self.assertIn('<a href="/their%20guide/">their guide</a>', page)

    def test_served(self) -> None:
        """Over HTTP: a page, only for this machine's name, nothing
        posted; a second server takes another port."""
        server: doc_server.DocServer = doc_server.serve(self.site, 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.assertEqual(
            server.page_url(self.theirs / "deep" / "views.md"),
            f"{server.url}/their%20guide/deep/views.html",
        )
        self.assertEqual(server.page_url(Path("/elsewhere/x.md")), "")
        self.assertEqual(server.page_url(self.front), f"{server.url}/")

        def ask(method: str, host: str) -> tuple[int, str, bytes]:
            """Ask for the front page."""
            asked: http.client.HTTPConnection = http.client.HTTPConnection(
                "127.0.0.1", server.server_port, timeout=10
            )
            asked.request(method, "/", headers={"Host": host})
            got: http.client.HTTPResponse = asked.getresponse()
            body: bytes = got.read()
            asked.close()
            policy: str = got.getheader("Content-Security-Policy", "")
            return got.status, policy, body

        own: str = f"127.0.0.1:{server.server_port}"
        status: int
        policy: str
        body: bytes
        status, policy, body = ask("GET", own)
        self.assertEqual((status, policy), (200, doc_server.POLICY))
        self.assertIn(b"Front", body)
        self.assertEqual(ask("HEAD", own)[::2], (200, b""))
        self.assertEqual(ask("GET", "evil.example")[0], 403)
        self.assertEqual(ask("POST", own)[0], 501)
        other: doc_server.DocServer = doc_server.serve(
            self.site, server.server_port
        )
        self.addCleanup(other.server_close)
        self.addCleanup(other.shutdown)
        self.assertNotEqual(other.server_port, server.server_port)


if __name__ == "__main__":
    unittest.main()
