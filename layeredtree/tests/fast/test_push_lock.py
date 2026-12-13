"""Trees whose `git push` goes nowhere are read only (`T.ge~4`
#o71-#o73): the remote `git push` would use, set to `no_push`."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from layeredtree import application, push_lock
from layeredtree.overrides import override


class PushLockTest(unittest.TestCase):
    """A scratch repository on `main`, with `origin` and `upstream`."""

    @override
    def setUp(self) -> None:
        """The repository, the user's own git settings left out, and
        nothing remembered from another test."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.top: Path = Path(scratch).resolve()
        self.enterContext(
            mock.patch.dict(
                os.environ,
                {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
            )
        )
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", "https://example.com/mine.git")
        self.git("remote", "add", "upstream", "https://example.com/theirs.git")
        self.page: Path = self.top / "guide" / "page.md"
        self.page.parent.mkdir()
        self.page.write_text("# Page\n", encoding="utf-8")
        push_lock.forget()
        self.addCleanup(push_lock.forget)

    def git(self, *arguments: str) -> None:
        """Run `git` in the repository.

        Arguments:
        * `arguments` (`str`): Its arguments.
        """
        subprocess.run(
            ["git", "-C", str(self.top), *arguments],
            check=True,
            capture_output=True,
        )

    def no_push(self, remote: str) -> None:
        """Set a remote never to push.

        Arguments:
        * `remote` (`str`): Its name.
        """
        self.git("remote", "set-url", "--push", remote, push_lock.NO_PUSH)

    def test_pushed(self) -> None:
        """Pushes go somewhere: editable."""
        self.assertEqual(push_lock.path_lock(self.page), "")

    def test_origin(self) -> None:
        """`origin`, the default, never pushed: read only, saying
        which remote."""
        self.no_push("origin")
        why: str = push_lock.path_lock(self.page)
        self.assertIn("`origin`", why)
        self.assertIn(push_lock.NO_PUSH, why)

    def test_fork(self) -> None:
        """A fork: `upstream` never pushed, `origin` pushed to."""
        self.no_push("upstream")
        self.assertEqual(push_lock.path_lock(self.page), "")

    def test_push_default(self) -> None:
        """`remote.pushDefault` names the remote."""
        self.no_push("upstream")
        self.git("config", "remote.pushDefault", "upstream")
        self.assertIn("`upstream`", push_lock.path_lock(self.page))

    def test_last_wins(self) -> None:
        """A setting given twice: the last, as git takes it."""
        self.no_push("upstream")
        self.git("config", "remote.pushDefault", "upstream")
        self.git("config", "--add", "remote.pushDefault", "origin")
        self.assertEqual(push_lock.path_lock(self.page), "")

    def test_branch_push_remote(self) -> None:
        """The branch's own push remote comes before the default."""
        self.no_push("upstream")
        self.git("config", "remote.pushDefault", "upstream")
        self.git("config", "branch.main.pushRemote", "origin")
        self.assertEqual(push_lock.path_lock(self.page), "")

    def test_branch_remote(self) -> None:
        """With no push remote set, the branch's remote."""
        self.no_push("upstream")
        self.git("config", "branch.main.remote", "upstream")
        self.assertIn("`upstream`", push_lock.path_lock(self.page))

    def test_no_remote(self) -> None:
        """A repository with no remotes is one's own: editable."""
        self.git("remote", "remove", "origin")
        self.git("remote", "remove", "upstream")
        self.assertEqual(push_lock.path_lock(self.page), "")

    def test_not_in_git(self) -> None:
        """A tree in no repository: editable."""
        # `enterContext()` is the `with`; pylint does not know it.
        # pylint: disable-next=consider-using-with
        other: str = self.enterContext(tempfile.TemporaryDirectory())
        self.assertEqual(push_lock.path_lock(Path(other)), "")

    def test_remembered(self) -> None:
        """Asked once per repository, until forgotten."""
        self.assertEqual(push_lock.path_lock(self.page), "")
        self.no_push("origin")
        self.assertEqual(push_lock.path_lock(self.page), "")
        push_lock.forget()
        self.assertNotEqual(push_lock.path_lock(self.page), "")

    def test_no_git(self) -> None:
        """`git` missing: nothing locked."""
        self.no_push("origin")
        with mock.patch.object(subprocess, "run", side_effect=OSError):
            self.assertEqual(push_lock.path_lock(self.page), "")

    def test_read_only(self) -> None:
        """The application's hook says it."""
        self.no_push("origin")
        hooks: application.Application = application.Application()
        self.assertIn(push_lock.NO_PUSH, hooks.read_only(self.page))


if __name__ == "__main__":
    unittest.main()
