"""A workspace's sources: missing ones said, a shop's listed sources
followed only once chosen, and renaming (`T.was~7` #w33, #w55,
#w69).

Run alone with `python3 -m unittest tests.qt.test_source_choices`.
"""

import dataclasses
import shutil
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import application, sources
from layeredtree.exposed.exposed import ExposedError
from layeredtree.gui import prompt, views, window, window_exposed
from layeredtree.gui.acting import ActingTest
from layeredtree.gui.app import App
from layeredtree.gui.tree import ERROR, Node
from layeredtree.overlay.switches import DO_NOT_FOLLOW, FOLLOW
from layeredtree.overrides import override
from layeredtree.workspace import Workspace, read_workspace, write_workspace
from tests import qt_app
from tests.pat import NAME


class SourceChoicesTest(ActingTest):
    """The example tree, with Pat's tree to follow."""

    @override
    def setUp(self) -> None:
        """The example tree, its workspace and sources scratch, Pat."""
        self.place: Path
        self.top: window.Window
        self.shop: Path
        self.notes: Path
        self.place, self.top, self.shop, self.notes = qt_app.pat_tree(self)
        self.model: App = self.top.model
        assert self.model.workspace is not None
        self.workspace: Path = self.model.workspace
        self.addCleanup(prompt.ANSWERS.clear)
        self.addCleanup(prompt.ASKED.clear)

    def listed_by_shop(self) -> str:
        """List Pat's tree in the example's `sources.toml`, as a clone
        of someone else's shop brings it, undecided; return its URL."""
        url: str = str(self.shop.resolve())
        sources.fetch(url, self.model.sources_directory, "directory")
        (self.place / sources.SOURCES_FILE).write_text(
            sources.sources_text([sources.Source(NAME, url, (), "directory")]),
            encoding="utf-8",
        )
        self.model.reload_tree()
        return url

    def missing(self) -> list[Node]:
        """Return the missing sources' nodes."""
        return self.model.missing

    def test_missing_shop(self) -> None:
        """A shop of one's own listed but gone is a top node saying so,
        its hover text why (#w33)."""
        gone: Path = self.place.parent / "gone_shop"
        write_workspace(
            dataclasses.replace(read_workspace(self.workspace), shops=(gone,)),
            self.workspace,
        )
        self.model.reload_tree()
        found: list[Node] = self.missing()
        self.assertEqual(
            [node.shown for node in found], ["gone_shop (source missing)"]
        )
        self.assertEqual(found[0].kind, ERROR)
        self.assertIn(str(gone), found[0].about)
        self.assertIn("[Remove Shop]", found[0].about)
        assert self.model.root is not None
        self.assertIn(found[0], self.model.root.children)

    def test_not_fetched(self) -> None:
        """A followed shop not in the cache is said, not dropped."""
        url: str = self.listed_by_shop()
        self.model.decide_source(url, follow=True)
        cache: Path = sources.cache_of(url, self.model.sources_directory)
        for path in sorted(cache.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
        self.model.reload_tree()
        self.assertEqual(
            [node.shown for node in self.missing()],
            [f"{NAME} (source missing)"],
        )
        self.assertIn("Not fetched", self.missing()[0].about)

    def test_undecided_not_followed(self) -> None:
        """A shop's listed source is not followed until chosen (#w69);
        [Don't follow] keeps it out, and it is asked no more."""
        url: str = self.listed_by_shop()
        self.assertEqual(
            [source.url for _, source in self.model.undecided()], [url]
        )
        self.assertEqual(self.model.followed(), [])
        self.assertEqual(self.model.source_roots, [])
        window_exposed.source_follow(url, False)
        self.assertEqual(self.model.undecided(), [])
        self.assertEqual(self.model.followed(), [])
        self.assertEqual(read_workspace(self.workspace).do_not_follow, (url,))
        with self.assertRaisesRegex(ExposedError, "undecided"):
            window_exposed.source_follow(url, True)

        # [Undo] asks again.
        self.act("history_button", label="Undo")
        self.assertEqual(len(self.model.undecided()), 1)

        # Refused, then followed after all: no longer refused.
        self.model.decide_source(url, follow=False)
        self.model.decide_source(url, follow=True)
        kept: Workspace = read_workspace(self.workspace)
        self.assertEqual((kept.follow, kept.do_not_follow), ((url,), ()))

    def test_follow(self) -> None:
        """[Follow] fetches nothing more but shows it, kept."""
        url: str = self.listed_by_shop()
        message: str = window_exposed.source_follow(url, True)
        self.assertIn(f"Following {NAME}", message)
        self.assertEqual([each.url for each in self.model.followed()], [url])
        self.assertEqual(len(self.model.source_roots), 1)
        self.assertEqual(read_workspace(self.workspace).follow, (url,))

    def test_asked_at_start(self) -> None:
        """Asked in the tree, each undecided one; unanswered, asked
        again next time (#w69)."""
        url: str = self.listed_by_shop()
        prompt.ANSWERS.extend([FOLLOW])
        self.top.ask_undecided()
        self.assertEqual(len(prompt.ASKED), 1)
        self.assertIn(url, prompt.ASKED[0])
        self.assertEqual(read_workspace(self.workspace).follow, (url,))

        # Refused, then unanswered: still undecided.
        self.act("history_button", label="Undo")
        prompt.ANSWERS.extend([DO_NOT_FOLLOW])
        self.top.ask_undecided()
        self.assertEqual(read_workspace(self.workspace).do_not_follow, (url,))
        self.act("history_button", label="Undo")
        prompt.ANSWERS.extend(["neither"])
        self.top.ask_undecided()
        self.assertEqual(len(self.model.undecided()), 1)

    def test_two_asked(self) -> None:
        """Each undecided source is asked once, though listed twice; one
        unanswered does not stop the next being asked."""
        url: str = str(self.shop.resolve())
        other: Path = self.shop.parent / "lee"
        shutil.copytree(self.shop, other)
        second: str = str(other.resolve())
        (self.place / sources.SOURCES_FILE).write_text(
            sources.sources_text(
                [
                    sources.Source(NAME, url, (), "directory"),
                    sources.Source("Lee", second, (), "directory"),
                    sources.Source("Pat again", url, (), "directory"),
                ]
            ),
            encoding="utf-8",
        )
        self.model.reload_tree()
        self.assertEqual(
            [source.url for _, source in self.model.undecided()],
            [url, second],
        )
        prompt.ANSWERS.extend(["neither", FOLLOW])
        self.top.ask_undecided()
        self.assertEqual(read_workspace(self.workspace).follow, (second,))

    def test_add_source_decides(self) -> None:
        """[Add Source] is one's own choice: followed, not asked."""
        self.model.add_source(self.place, "", str(self.shop), "directory")
        self.assertEqual(self.model.undecided(), [])
        self.assertEqual(len(self.model.followed()), 1)

    def test_rename(self) -> None:
        """Renamed in its list; its switch follows it; a bad name or
        another source's refused (#w55)."""
        url: str = str(self.shop.resolve())
        self.model.add_source(self.place, "", url, "directory")
        window_exposed.source_switch(NAME, False)
        window_exposed.source_action(NAME, "Rename", "Lee")
        self.assertEqual(
            [each.name for each in sources.read_sources(self.place)], ["Lee"]
        )
        kept: Workspace = read_workspace(self.workspace)
        self.assertIn("Lee", kept.hidden_layers)
        self.assertNotIn(NAME, kept.hidden_layers)
        for bad, why in (("a:b", "not allowed"), ("guide", "another")):
            with self.subTest(bad=bad):
                window_exposed.source_action("Lee", "Rename", bad)
                self.assertIn(why, self.message_shown())
        self.act("history_button", label="Undo")
        self.assertEqual(
            [each.name for each in sources.read_sources(self.place)], [NAME]
        )

    def test_rename_button(self) -> None:
        """[Rename Source] on its root's panel asks the name there."""
        # The buttons go by where sources are kept: the scratch one.
        self.enterContext(
            mock.patch.object(
                views, "SOURCES_DIRECTORY", self.model.sources_directory
            )
        )
        url: str = str(self.shop.resolve())
        self.model.add_source(self.place, "", url, "directory")
        self.top.redraw()
        cache: Path = next(iter(self.model.source_urls))
        window_exposed.select(str(cache / application.current().root_file()))
        prompt.ANSWERS.extend(["Lee"])
        window_exposed.panel_button("Rename Source")
        self.assertEqual(
            [each.name for each in sources.read_sources(self.place)], ["Lee"]
        )


if __name__ == "__main__":
    unittest.main()
