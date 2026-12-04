"""Tests for `scraftcam.emacs_link`: pages sent to the user's Emacs,
which comes to the front (`T.d~8` #f40-#f49).  No Emacs or KWin is
needed: a fake runner answers and records each command."""

import unittest
from collections.abc import Callable
from pathlib import Path

from scraftcam import emacs_link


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


class SendTest(unittest.TestCase):
    """The whole send: server, frame, raise."""

    def test_running_on_kde(self) -> None:
        """A running Emacs opens the page in a shown frame, and KWin
        brings it forward."""
        runner: FakeRunner = FakeRunner(
            {"loadScript": (0, "7"), "find-file": (0, "t")}
        )
        problem: str = emacs_link.send(
            "emacsclient",
            PAGE,
            runner=runner,
            environment=KDE,
            which=installed("qdbus6"),
        )
        self.assertEqual(problem, "")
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
        emacs_link.send("emacsclient", PAGE, runner=runner, environment={})
        self.assertEqual(len(runner.commands), 2)

    def test_starts_a_daemon(self) -> None:
        """No server: `emacs --daemon` is started, then the page sent
        (#f43)."""
        started: list[list[str]] = []
        answers: list[tuple[int, str]] = [(1, ""), (1, ""), (0, "t")]

        def runner(words: list[str]) -> tuple[int, str]:
            """No server at first, then one."""
            del words
            return answers.pop(0) if answers else (0, "t")

        problem: str = emacs_link.send(
            "/opt/bin/emacsclient",
            PAGE,
            runner=runner,
            environment={},
            starter=started.append,
            which=installed("emacs"),
        )
        self.assertEqual(problem, "")
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0], ["/usr/bin/emacs", "--daemon"])

    def test_no_emacs(self) -> None:
        """No server and no Emacs installed: said, nothing sent."""
        started: list[list[str]] = []
        runner: FakeRunner = FakeRunner({"--eval": (1, "")})
        problem: str = emacs_link.send(
            "emacsclient",
            PAGE,
            runner=runner,
            environment={},
            starter=started.append,
            which=installed(),
        )
        self.assertEqual(problem, "Emacs did not start")
        self.assertEqual(started, [])
        self.assertEqual(len(runner.commands), 1)

    def test_no_frame_makes_one(self) -> None:
        """No frame on the screen: a new one for the page (#f41)."""
        runner: FakeRunner = FakeRunner({"find-file": (0, "nil")})
        self.assertTrue(emacs_link.open_page("emacsclient", PAGE, runner))
        self.assertEqual(
            runner.commands[-1],
            ["emacsclient", "--create-frame", "--no-wait", str(PAGE)],
        )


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

    def test_daemon_command(self) -> None:
        """`emacs --daemon`, found by `which` when not beside the
        client."""
        self.assertEqual(
            emacs_link.daemon_command("emacsclient", installed("emacs")),
            ["/usr/bin/emacs", "--daemon"],
        )
        self.assertEqual(
            emacs_link.daemon_command("emacsclient", installed()), []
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
