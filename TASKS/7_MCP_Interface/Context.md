# LLM Agent Context Log

Made 2026-11-23 from `T.oe~6.2` (#485-#505); squeezed again
2026-12-02 (history in `hg` and `git`: `git show
9b863cc:TASKS/7_MCP_Interface/Context.md`).  Issue numbers are
shared by every task; the next is in `TASKS/Issue_Counter.md`.

## Decided

* A command layer of `@exposed.reads` / `.changes` functions (their
  type hints and docstrings document them), three MCP tools `find`,
  `describe`, `call`, also called from `unittest`; gestures go
  through Qt (`QTest`) so hit testing is tested; live objects by
  counted handles (#485-#488).  Nothing that moves a real machine
  (#489).  Our own stdlib server (#492).  One port for the whole
  GUI (`scraftcam.run --mcp PORT`, #577, #585).
* A recording is the tutorial and the test; tests never need Claude
  (#517, #518).  Recordings are Markdown (`NAME.steps.md`), each
  step a `* ` bullet with `<!-- do: CALL -->`, one closing
  `<!-- recording ... -->` TOML (#520, #527); only a human edits the
  prose.  A step is one mouse operation (#545).  The finished
  tutorial is script first (#544); Whisper stays for notes (#562).
* The whole GUI's runs are recorded too (`T.g~6` #b94,
  `/tmp/scraftcam_*.rec`, TOML), the person's presses in panels and
  forms included (`T.d~8` #d39).

## Built

* `scraftcam/exposed/`: `exposed.py`, `server.py`, `qt_runner.py`,
  `handles.py`, `client.py` (`start`, `call`, `stop`; PID and log in
  `~/.scraftcam/drive/`), `steps.py` (`Player`, `mismatches()`).
* `gui/outline_exposed.py` (`editors`, `state`, `click`, `drag`,
  `press`, `button`, `screenshot`, `tab`, `wheel`);
  `gui/recorder.py`, `gui/narration.py`, `gui/tutorial.py`,
  `gui/tutorial_mouse.py`; `scraftcam/speech.py`
  (`faster-whisper`; the user's USB mic needs Auto Gain Control on,
  #536).
* `gui/window_exposed.py` and `hmi/hmi_exposed.py`: the GUI's and
  the HMI's calls on the same port.

## Driving

```
export OVERLAY_TREE_GUI_APP=scraftcam
python3 -m overlay_tree_gui.exposed.client start --gui --shown [SHOP]
python3 -m overlay_tree_gui.exposed.client call select path=...
python3 -m overlay_tree_gui.exposed.client stop
```
Use copies in the scratchpad (editors save every change).  Never
`pkill -f` an editor (it matches its own shell); `ls` is aliased to
`ls -l`, use `\ls` in scripts.

## Open

* #569 `find corner` finds nothing; #571 two old recordings no
  longer load (record again); #559 the wheel, edges, dimensions and
  letters as targets; #650 pseudo time for runs that wait on a
  machine; #539 `mypy.ini` and `faster_whisper`.
* Later: #542, #543, #546, #553-#556 (expects per step, failure
  pictures, unused buttons, recordings as bug reports), #561, #501
  `--update`, #508, #514, #516.  Adding a line to `state()` breaks
  every recording (they compare its text).
* #715/#764: a stray traceback from a machine panel's timer that
  outlives `test_machine_panel` (tests pass); #753 [Allow Changes]
  over MCP (moot: it is gone).
