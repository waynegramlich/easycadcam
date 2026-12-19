# Recording and Replaying

(Drafted by Claude, 2026-12-18, `T.mi~2` #S16; the user's to
rewrite.)

Every run of the GUI shown on the screen is recorded: each action as
the MCP call that does the same, with what it changed.  A recording
shows what happened when something went wrong, and can be replayed to
see whether it still does.

## What a Recording Holds

A recording is a TOML file, `/tmp/NAME_YYYY-MM-DD_HH:MM.rec`; the
program prints its name when it starts, and the call `recording_file`
tells it.  It holds:

* `layout`: the windows and tabs kept from the run before, "" for
  none.
* `[start]` and `[end]`: all that the GUI showed as the first action
  began, and when the recording ended.
* One `[[steps]]` for each action: its `call` and `arguments`, and its
  `changes`, or `no_change = true` when nothing changed.  When the
  input focus went to another area, `left` and `entered` say what both
  then showed.

```toml
[[steps]]
time = 0.57
call = "workspace_tab"
arguments = { name = "Views", window_number = 0 }
no_change = true

[[steps]]
time = 0.84
call = "workspace_tab_choose"
arguments = { name = "Views", on = true, window_number = 0 }
changes = [{ area = "window 0 > workspace", field = "chosen", from = [], to = ["Views"] }]
```

A step whose call is `observed` is something the program did by
itself, such as a search that finished; a replay does not make it.

## Seeing the State

What the GUI shows is told area by area: `gui`, `window 0`,
`window 0 > workspace`, `window 0 > preview`, `window 0 > tab NODE`,
and `editor NAME` for a drawing editor.  The call `gui_state` gives
them all, or one; from a shell, with the program serving MCP on a
port:

```sh
python3 -m layeredtree.example --mcp 8871
python3 -m layeredtree.example drive state "window 0" --port 8871
python3 -m layeredtree.example drive call workspace_tab name=Views --port 8871
```

A call that may change something ends by telling what it changed.

## Replaying

A replay should start where the recording did, so it is given a
directory of its own to keep its state in, with the recording's layout
put there first:

```sh
python3 -m layeredtree.example recording layout FILE.rec /tmp/replay
python3 -m layeredtree.example --mcp 8871 --wait
python3 -m layeredtree.example drive call start home=/tmp/replay --port 8871
python3 -m layeredtree.example drive call replay file=FILE.rec --port 8871
```

The second command keeps running, so the last two go in another
shell.  Copy the recording first: the new run is recorded too, and one
started in the same minute takes the same name.

Each step is made again, and what it changed is compared with the
recording.  The answer says `as recorded` for each step that matches.
The first that differs, or is refused, ends the replay, with the lines
only recorded after `-`, and those only seen now after `+`.  Widths,
heights and scrolling are compared only when the windows started as
large as they were recorded.

## In Tests

A GUI test acts and checks the same way (the
[Testing Rules](testing_rules.md)): an `ActingTest`
(`layeredtree/gui/acting.py`) makes a call, and checks what it changed
and what the GUI then shows.

```python
class SubTabTest(ActingTest):
    def test_views(self) -> None:
        self.act("workspace_tab", name="Views")
        self.assert_shown("window 0 > workspace", open="Views")
```
