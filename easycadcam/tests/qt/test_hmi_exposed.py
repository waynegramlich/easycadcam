"""The HMI's MCP calls (`hmi_exposed.py`), each called through
`exposed.call()` on a headless HMI over a dry run (`T.g~6` #j41).

Run alone with `python3 -m unittest tests.qt.test_hmi_exposed`.
"""

import json
import tempfile
import unittest
from pathlib import Path

from easycadcam.program.hmi import hmi_exposed, hmi_machine, machine_panel
from easycadcam.tests.qt_app import make_hmi
from layeredtree.exposed import exposed
from layeredtree.overrides import override


class HmiExposedTest(unittest.TestCase):
    """Every HMI call reaches the HMI and answers as its line did."""

    @override
    def setUp(self) -> None:
        """A headless HMI on a dry run, its handle, and a program."""
        self.machine: hmi_machine.HMIMachine = hmi_machine.HMIMachine(True)
        self.panel: machine_panel.HMI = make_hmi(self.machine)
        hmi_exposed.HMIS.add(self.panel)
        self.addCleanup(hmi_exposed.HMIS.discard, self.panel)
        handles: list[str] = hmi_exposed.hmis()
        self.assertEqual(len(handles), 1)
        self.hmi: str = handles[0]

        # The program, removed when the test ends (`enterContext()`
        # is the `with`; pylint does not know it).
        # pylint: disable-next=consider-using-with
        scratch: str = self.enterContext(tempfile.TemporaryDirectory())
        self.file: Path = Path(scratch, "part.ngc")
        self.file.write_text(
            "G20\nT1 M6\nG0 X1\nM2\n", encoding="utf-8", newline="\n"
        )

    def call(self, call: str, /, **arguments: object) -> object:
        """Call an HMI call by name, on this test's HMI.

        Arguments:
        * `call` (`str`): The call's short name.
        * `arguments` (`object`): Its arguments, `hmi` left out.

        Returns:
        * (`object`): Its answer.
        """
        return exposed.call(call, {"hmi": self.hmi, **arguments})

    def test_open_answer_press(self) -> None:
        """`hmi_open`, `hmi_answer` and `hmi_press` set the origin, and
        the reads show it."""
        self.assertEqual(self.call("hmi_open", path=str(self.file)), "ok")
        self.assertEqual(self.call("hmi_answer", answer="yes"), "ok")
        self.assertEqual(self.call("hmi_press", label="Set Origin"), "ok")
        self.panel.poll()
        shown: object = self.call("hmi_show")
        assert isinstance(shown, dict)
        self.assertTrue(shown["origin_set"])
        self.assertIn(str(self.file), str(self.call("hmi_log")))
        self.assertIsInstance(self.call("hmi_status"), str)
        self.assertIsInstance(self.call("hmi_messages"), str)

    def test_greyed_press_refused(self) -> None:
        """A greyed button is an `ExposedError`; `hmi_line` gives the
        answer as it is."""
        self.call("hmi_open", path=str(self.file))
        with self.assertRaisesRegex(exposed.ExposedError, "greyed"):
            self.call("hmi_press", label="Pause")
        self.assertTrue(
            str(self.call("hmi_line", line="press Pause")).startswith(
                "error: "
            )
        )
        shown: object = json.loads(str(self.call("hmi_line", line="show")))
        self.assertIsInstance(shown, dict)

    def test_tab_type_speed_origin(self) -> None:
        """`hmi_tab`, `hmi_type`, `hmi_speed` and `hmi_origin` are
        taken; a bad tab is refused."""
        self.assertEqual(self.call("hmi_tab", name="Execute"), "ok")
        self.assertEqual(self.call("hmi_type", text="G0 X1"), "ok")
        self.assertEqual(self.call("hmi_speed", speed=0.5), "ok")
        self.assertEqual(self.call("hmi_origin", axis="X", value="1"), "ok")
        with self.assertRaises(exposed.ExposedError):
            self.call("hmi_tab", name="No Such Tab")

    def test_unknown_handle(self) -> None:
        """A missing handle, or one that is no HMI, is refused."""
        with self.assertRaisesRegex(exposed.ExposedError, "not a handle"):
            exposed.call("hmi_status", {"hmi": "HMI 999"})
        other: str = hmi_exposed.HANDLES.handle(self.machine)
        with self.assertRaisesRegex(exposed.ExposedError, "not an HMI"):
            exposed.call("hmi_status", {"hmi": other})


if __name__ == "__main__":
    unittest.main()
