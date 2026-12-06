"""Tests for `scraftcam.program.emacs_link`: pages sent to the user's Emacs,
which comes to the front (`T.d~8` #f40-#f49).  No Emacs or KWin is
needed: a fake runner answers and records each command."""

import sys
import unittest
from collections.abc import Callable
from pathlib import Path

from scraftcam.program import emacs_link


class FakeRunner:  # pylint: disable=too-few-public-methods  # A callable.
    """Answers commands as a script says, recording them.

    Attributes:
    * `answers` (`dict[str, tuple[int, str]]`): The answer for a
      command whose words contain the key, the first key found.
    * `commands` (`list[list[str]]`): The commands run, in order.
    """

    def __init__(self, answers: dict[str, tuple[int, str]]) -> None:
        """Make the runner.

        Arguments:
        * `answers` (`dict[str, tuple[int, str]]`): See the class.
        """
        self.answers: dict[str, tuple[int, str]] = answers
        self.commands: list[list[str]] = []

    def __call__(self, words: list[str]) -> tuple[int, str]:
        """Record a command and answer it (0, "" when not scripted)."""
        self.commands.append(words)
        key: str
        for key, answer in self.answers.items():
            if any(key in word for word in words):
                return answer
        return 0, ""


def installed(*names: str) -> Callable[[str], str | None]:
    """Return a `which()` that finds only the programs named."""

    def which(program: str) -> str | None:
        """Find a program among those named."""
        return f"/usr/bin/{program}" if program in names else None

    return which


PAGE: Path = Path('/shop/my "odd" page.md')
KDE: dict[str, str] = {"XDG_CURRENT_DESKTOP": "KDE"}


def nobody(_server: int) -> list[int]:
    """No other Emacs runs."""
    return []


def outside(
    runner: emacs_link.Runner,
    *names: str,
    started: list[list[str]] | None = None,
    others: list[int] | None = None,
) -> emacs_link.Outside:
    """Return a world for `send()`: the runner, the programs named
    installed, starts noted (never run), and the other Emacses."""
    noted: list[list[str]] = [] if started is None else started

    def found(_server: int) -> list[int]:
        """The other Emacses given."""
        return [] if others is None else others

    return emacs_link.Outside(
        runner=runner,
        starter=noted.append,
        which=installed(*names),
        others=found,
    )


class SendTest(unittest.TestCase):
    """The whole send: an Emacs started or reached, the frame, the
    raise."""

    # KDE (and its KWin scripts) is Linux only.
    @unittest.skipIf(sys.platform == "win32", "KDE runs on Linux")
    def test_running_on_kde(self) -> None:
        """A running Emacs opens the page in a shown frame, and KWin
        brings it forward."""
        runner: FakeRunner = FakeRunner(
            {"loadScript": (0, "7"), "find-file": (0, "t")}
        )
        said: str = emacs_link.send(
            "emacsclient",
            PAGE,
            environment=KDE,
            outside=outside(runner, "qdbus6"),
        )
        self.assertEqual(said, "")
        firsts: list[str] = [command[1] for command in runner.commands[:2]]
        self.assertEqual(firsts, ["--eval", "--eval"])
        self.assertEqual(runner.commands[0][2], "t")
        self.assertIn('"/shop/my \\"odd\\" page.md"', runner.commands[1][2])
        self.assertIn(
            "/Scripting/Script7", [word for c in runner.commands for word in c]
        )

    def test_not_on_kde(self) -> None:
        """Elsewhere KWin is never asked."""
        runner: FakeRunner = FakeRunner({"find-file": (0, "t")})
        emacs_link.send(
            "emacsclient", PAGE, environment={}, outside=outside(runner)
        )
        self.assertEqual(len(runner.commands), 2)

    def test_starts_emacs(self) -> None:
        """No server: an ordinary Emacs is started on the page, which
        makes itself the server, never a daemon; nothing more is sent
        to it (#g32)."""
        started: list[list[str]] = []
        answers: list[tuple[int, str]] = [(1, ""), (1, ""), (0, "t")]
        sent: list[list[str]] = []

        def runner(words: list[str]) -> tuple[int, str]:
            """No server at first, then one."""
            sent.append(words)
            return answers.pop(0) if answers else (0, "t")

        said: str = emacs_link.send(
            "/opt/bin/emacsclient",
            PAGE,
            environment={},
            outside=outside(runner, "emacs", started=started),
        )
        self.assertEqual(said, "")
        self.assertEqual(
            started,
            [["/usr/bin/emacs", "--eval", emacs_link.SERVER_LISP, str(PAGE)]],
        )
        self.assertNotIn("--daemon", started[0])
        self.assertFalse(any("find-file" in " ".join(w) for w in sent))

    def test_no_emacs(self) -> None:
        """No server and no Emacs installed: said, nothing started."""
        started: list[list[str]] = []
        runner: FakeRunner = FakeRunner({"--eval": (1, "")})
        said: str = emacs_link.send(
            "emacsclient",
            PAGE,
            environment={},
            outside=outside(runner, started=started),
        )
        self.assertEqual(said, "Emacs did not start")
        self.assertEqual(started, [])
        self.assertEqual(len(runner.commands), 1)

    def test_no_frame_makes_one(self) -> None:
        """No frame on the screen: a new one for the page (#f41)."""
        runner: FakeRunner = FakeRunner({"find-file": (0, "nil")})
        self.assertIs(
            emacs_link.open_page("emacsclient", PAGE, runner),
            emacs_link.Opened.NEW_FRAME,
        )
        self.assertEqual(
            runner.commands[-1],
            ["emacsclient", "--create-frame", "--no-wait", str(PAGE)],
        )

    def test_new_frame_beside_another_emacs(self) -> None:
        """A new window made while another Emacs runs: the top line
        names both (#g33); alone, nothing is said."""
        runner: FakeRunner = FakeRunner(
            {"find-file": (0, "nil"), "(emacs-pid)": (0, "74118")}
        )
        said: str = emacs_link.send(
            "emacsclient",
            PAGE,
            environment={},
            outside=outside(runner, others=[76669]),
        )
        self.assertIn("PID 76669", said)
        self.assertIn("PID 74118", said)
        alone: str = emacs_link.send(
            "emacsclient",
            PAGE,
            environment={},
            outside=emacs_link.Outside(
                runner=runner, starter=print, which=installed(), others=nobody
            ),
        )
        self.assertEqual(alone, "")


class PartsTest(unittest.TestCase):
    """The small parts."""

    def test_is_emacsclient(self) -> None:
        """`emacsclient` by its program, wherever it is."""
        self.assertTrue(emacs_link.is_emacsclient(["/usr/bin/emacsclient"]))
        self.assertTrue(emacs_link.is_emacsclient(["emacsclientw.exe"]))
        self.assertFalse(emacs_link.is_emacsclient(["emacs"]))
        self.assertFalse(emacs_link.is_emacsclient([]))

    def test_on_kde(self) -> None:
        """KDE among the desktops named."""
        self.assertTrue(emacs_link.on_kde({"XDG_CURRENT_DESKTOP": "KDE"}))
        self.assertTrue(emacs_link.on_kde({"XDG_CURRENT_DESKTOP": "X:KDE"}))
        self.assertFalse(emacs_link.on_kde({"XDG_CURRENT_DESKTOP": "GNOME"}))
        self.assertFalse(emacs_link.on_kde({}))

    def test_emacs_command(self) -> None:
        """An ordinary Emacs on the page, found by `which` when not
        beside the client; none found, no command."""
        self.assertEqual(
            emacs_link.emacs_command("emacsclient", PAGE, installed("emacs")),
            ["/usr/bin/emacs", "--eval", emacs_link.SERVER_LISP, str(PAGE)],
        )
        self.assertEqual(
            emacs_link.emacs_command("emacsclient", PAGE, installed()), []
        )

    def test_kwin_raise(self) -> None:
        """The script is loaded, run and unloaded; refused when KWin
        gives no number."""
        runner: FakeRunner = FakeRunner({"loadScript": (0, "3")})
        self.assertTrue(
            emacs_link.kwin_raise(PAGE, runner, installed("qdbus6"))
        )
        methods: list[str] = [command[3] for command in runner.commands]
        self.assertEqual(
            methods,
            [
                "org.kde.kwin.Scripting.unloadScript",
                "org.kde.kwin.Scripting.loadScript",
                "org.kde.kwin.Script.run",
                "org.kde.kwin.Scripting.unloadScript",
            ],
        )
        refused: FakeRunner = FakeRunner({"loadScript": (0, "-1")})
        self.assertFalse(
            emacs_link.kwin_raise(PAGE, refused, installed("qdbus6"))
        )
        self.assertFalse(emacs_link.kwin_raise(PAGE, runner, installed()))


if __name__ == "__main__":
    unittest.main()
