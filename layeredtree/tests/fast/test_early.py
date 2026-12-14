"""The MCP port opened before Qt, `early.open_early()` (`T.t~5` #S7;
`easycadcam`'s `test_early_mcp` runs it in a program of its own)."""

import socket
import unittest

from layeredtree import early
from layeredtree.exposed import client
from layeredtree.overrides import override


# Function `free_port()`:
def free_port() -> int:
    """Return a port nothing listens on.

    Returns:
    * (`int`): The port.
    """
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return port


class EarlyTest(unittest.TestCase):
    """`open_early()` in this process."""

    @override
    def setUp(self) -> None:
        """No early server kept after a test."""
        self.addCleanup(setattr, early, "EARLY", None)

    def test_no_port(self) -> None:
        """No `--mcp` (or port 0): no server."""
        self.assertIsNone(early.open_early([]))
        self.assertIsNone(early.open_early(["--mcp", "0"]))

    def test_port(self) -> None:
        """A free port: the server, saying where, past its wait (no
        `--wait`), answering calls before any GUI exists."""
        port: int = free_port()
        said: list[str] = []
        opened: early.EarlyServer | None = early.open_early(
            ["--mcp", str(port)], said.append
        )
        assert opened is not None
        self.assertIs(early.EARLY, opened)
        self.assertEqual(said, [f"MCP on http://127.0.0.1:{port}/mcp"])
        self.assertEqual(opened.phase, "importing the GUI")
        self.assertTrue(opened.wanted.is_set())
        answered: str = client.tool(
            port, "call", {"name": "startup", "arguments": {}}
        )
        self.assertIn("importing the GUI", answered)

    def test_port_taken(self) -> None:
        """A port already in use: the program stops, saying so."""
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            port: int = taken.getsockname()[1]
            with self.assertRaisesRegex(SystemExit, "Can not open port"):
                early.open_early(["--mcp", str(port)], print)


if __name__ == "__main__":
    unittest.main()
