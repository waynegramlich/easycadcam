"""MCP first (`T.g~6` #a48): the port answers before the GUI exists."""

import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from scraftcam.program.exposed import client


def free_port() -> int:
    """Return a port nothing listens on."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return port


def call(port: int, name: str, **arguments: object) -> str:
    """Call an exposed function over MCP."""
    return client.tool(port, "call", {"name": name, "arguments": arguments})


class EarlyTest(unittest.TestCase):
    """The port first; `--wait` until `start`; then the GUI."""

    def test_port_first_then_start(self) -> None:
        """The port answers within a second of the process starting,
        before Qt; GUI calls are refused until `start`; the home sent
        is where the GUI writes for itself."""
        port: int = free_port()
        with tempfile.TemporaryDirectory() as scratch:
            home: Path = Path(scratch) / "home"
            began: float = time.monotonic()
            # Closed by the cleanup below, not a `with`.
            # pylint: disable-next=consider-using-with
            process: subprocess.Popen[bytes] = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "scraftcam",
                    "--headless",
                    "--mcp",
                    str(port),
                    "--wait",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.addCleanup(process.wait, 20)
            self.addCleanup(process.kill)

            # The port, long before a GUI could be up.
            answered: str = ""
            while time.monotonic() - began < 5 and not answered:
                try:
                    answered = call(port, "startup")
                except (client.ClientError, OSError):
                    time.sleep(0.01)
            elapsed: float = time.monotonic() - began
            self.assertIn("waiting for start", answered)
            self.assertLess(elapsed, 1.0)
            with self.assertRaises(client.ClientError):
                call(port, "status")

            # `start` with a scratch home; then the GUI answers.
            call(port, "start", home=str(home))
            while time.monotonic() - began < 60:
                if call(port, "startup") == "ready":
                    break
                time.sleep(0.1)
            self.assertEqual(call(port, "startup"), "ready")
            self.assertIn("windows", call(port, "status"))
            call(port, "quit_all")


class NoWaitTest(unittest.TestCase):
    """Without `--wait`, a GUI call made as soon as the port answers
    waits for the GUI (clients that only wait for the port)."""

    def test_call_waits_for_gui(self) -> None:
        """`status` at once: answered once the GUI is up."""
        port: int = free_port()
        # Closed by the cleanup below, not a `with`.
        # pylint: disable-next=consider-using-with
        process: subprocess.Popen[bytes] = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "scraftcam",
                "--headless",
                "--mcp",
                str(port),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(process.wait, 20)
        self.addCleanup(process.kill)
        began: float = time.monotonic()
        answered: str = ""
        while time.monotonic() - began < 60 and not answered:
            try:
                answered = call(port, "status")
            except (client.ClientError, OSError):
                time.sleep(0.02)
        self.assertIn("windows", answered)
        call(port, "quit_all")


if __name__ == "__main__":
    unittest.main()
