"""The example driven over MCP (`T.t~5` #S10, #q09): `python3 -m
layeredtree.example --mcp PORT [--wait]`, started by
`exposed.client.start()` as `easycadcam` is."""

import os
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

from layeredtree import early
from layeredtree.example import TREE
from layeredtree.example.__main__ import start_tree
from layeredtree.exposed import client
from tests.fast.test_early import free_port
from tests.scratch_dir import ScratchDirTest

# How long a started example may take to answer, in seconds.
PATIENCE: float = 30.0


class StartTreeTest(ScratchDirTest):
    """The tree shown: the one `start` named, else the example's."""

    def test_trees(self) -> None:
        """No server or no tree: the example's; a directory: its
        `tree.toml`; a file: itself."""
        self.assertEqual(start_tree(None), TREE / "tree.toml")
        server: early.EarlyServer = early.EarlyServer()
        self.assertEqual(start_tree(server), TREE / "tree.toml")
        root: Path = self.write("mine/tree.toml", 'name = "Mine"\n')
        server.shop = str(self.top / "mine")
        self.assertEqual(start_tree(server), root.resolve())
        server.shop = str(root)
        self.assertEqual(start_tree(server), root.resolve())


class StartTest(ScratchDirTest):
    """The example as a program of its own, driven over MCP."""

    def test_start_and_stop(self) -> None:
        """`client.start()` starts it headless; it answers; `stop()`
        stops it."""
        port: int = free_port()
        with mock.patch.object(client, "DRIVE", self.top / "drive"):
            said: str = client.start(port, None, gui=True)
            try:
                self.assertIn("Example tree", said)
                self.assertIn(
                    "Example tree",
                    client.tool(port, "call", {"name": "status"}),
                )
                told: list[str] = client.state(
                    port, "window 0 > workspace"
                ).splitlines()
                self.assertEqual(told[0], "window 0 > workspace")
                self.assertIn("  open: Tree", told)
                with self.assertRaisesRegex(client.ClientError, "no area `x`"):
                    client.state(port, "x")
            finally:
                client.stop(port)
        self.assertFalse((self.top / "drive" / f"{port}.pid").exists())

    def test_start_a_tree(self) -> None:
        """`client.start()` with a tree shows it (MCP `open_shop`, the
        base's since `T.t~5` #S11)."""
        self.write("mine/tree.toml", 'format = "1.0"\nname = "Mine"\n')
        port: int = free_port()
        with mock.patch.object(client, "DRIVE", self.top / "drive"):
            client.start(port, self.top / "mine", gui=True)
            try:
                self.assertIn(
                    '"Mine"', client.tool(port, "call", {"name": "status"})
                )
            finally:
                client.stop(port)

    def test_wait_for_start(self) -> None:
        """With `--wait`, it waits for `start`, then shows the tree
        `start` named."""
        mine: Path = self.top / "mine"
        self.write("mine/tree.toml", 'format = "1.0"\nname = "Mine"\n')
        port: int = free_port()
        environment: dict[str, str] = {
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "LAYEREDTREE_CHECKOUT_EDITS": "0",
        }
        command: list[str] = [
            sys.executable,
            "-m",
            "layeredtree.example",
            "--headless",
            "--mcp",
            str(port),
            "--wait",
        ]
        with subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=environment,
        ) as process:
            try:
                self.assertEqual(
                    self.answer(port, "startup"), "waiting for start"
                )
                client.tool(
                    port,
                    "call",
                    {
                        "name": "start",
                        "arguments": {
                            "home": str(self.top / "home"),
                            "shop": str(mine),
                        },
                    },
                )
                self.assertEqual(self.ready(port), "ready")
                self.assertIn(
                    '"Mine"', client.tool(port, "call", {"name": "status"})
                )

                # It has its settings, in that home: its layers are
                # checked (`T.d~3` #w01).
                self.assertIn(
                    "Important (source notes",
                    client.tool(port, "call", {"name": "tree"}),
                )
            finally:
                process.terminate()
                process.wait(PATIENCE)

    def answer(self, port: int, name: str) -> str:
        """Return a call's answer once the port answers.

        Arguments:
        * `port` (`int`): The port.
        * `name` (`str`): The call.

        Returns:
        * (`str`): Its answer.
        """
        deadline: float = time.monotonic() + PATIENCE
        while True:
            try:
                return client.tool(port, "call", {"name": name})
            except client.ClientError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.2)

    def ready(self, port: int) -> str:
        """Return the start-up phase once it is "ready" (or the last
        seen when it never is).

        Arguments:
        * `port` (`int`): The port.

        Returns:
        * (`str`): The phase.
        """
        deadline: float = time.monotonic() + PATIENCE
        phase: str = self.answer(port, "startup")
        while phase != "ready" and time.monotonic() < deadline:
            time.sleep(0.2)
            phase = self.answer(port, "startup")
        return phase
