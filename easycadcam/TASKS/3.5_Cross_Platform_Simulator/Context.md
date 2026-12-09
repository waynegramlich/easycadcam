# LLM Agent Context Log

Squeezed 2026-12-05 14:00 (first time; the day's notes step by step
are in `hg`: `hg log TASKS/3.5_Cross_Platform_Simulator/Context.md`).
Suspended with `T.s2~3` after the commit, while the user writes the
tree document (`easycadcam/docs/tree.md`).

## Why (the user, 2026-12-05)

LinuxCNC runs only on Linux (Windows through WSL).  We read our own
G-code and know the feeds and the lengths, so we simulate the
machine ourselves, in Python, on every platform.

## Decided

* #g60, #0: a base class `Controller` (`controller.py`, abstract
  `call`, `stat`, `close`) and two kinds: `LinuxCNCController` (the
  bridge to real LinuxCNC) and `SimulatedController` (ours).  The GUI
  talks only to `Controller`; real machines still run LinuxCNC.
* #g65: LinuxCNC's vocabulary (`call`, `stat`, its constants).
* #g61: the G-code `easycadcam` writes, drilling cycles included;
  anything else stops the program, naming the line.
* #g66a, #g68a, #g83b: the machine file is the source: the
  controller's `max_velocity` ("20 in/s") and `max_acceleration`
  ("200 in/s^2"), set to match `lcnc_sim.ini`; the axes' own 10
  in/s^2 left alone (the user may want to settle which is right).
* #g63, #g82: LinuxCNC stays as a cross-check: `tests.lcnc`, run
  about once a week.
* GitHub Actions only now and then, by hand (#g72): `gh workflow run
  probe_linuxcnc.yml [--ref BRANCH]` (Linux and Windows: `tests.fast`,
  then the LinuxCNC install and demo).

## As Built (committed 2026-12-05)

* `easycadcam/sim_controller.py`: `SimulatedController(SimMachine,
  clock)`, its own interpreter (words, modes, G0-G3, G73/G81/G83 with
  pecks, G4, G10 L2/L20, G43/G49, M0-M9, M30, MSG); a line's effects
  happen when its moves are reached.  Time: `Move.duration` set as
  each move starts (`_plan()`): `move_seconds()` (trapezoid or
  triangle), entry = the move before's exit, exit = `corner_factor()`
  (cosine of the turn, a stop at 90 degrees or more) times the slower
  speed; `_read_ahead()` reads `only_motion()` lines early, an error
  so found held until its turn.  Every move capped at
  `max_velocity`; arcs: speed <= sqrt(sqrt(3)/2 a r), a/2 along them
  (as LinuxCNC's `tp.h`, from memory).  Out of travel says "invalid
  params in linear command" (the HMI's note on work Z fires).
  `MACHINES`/`for_machine()`: one simulator per machine name;
  `serve()`/`SimServer`: the bridge's JSON protocol, for a watcher.
* GUI: `machine_panel.make_hmi(kind=ControllerKind)`; `easycadcam.run`
  defaults to the simulator, `--linuxcnc` for LinuxCNC, `--dry-run`
  none, `--sim-port PORT` serves the simulator.
* `show_demo.py --controller {linuxcnc,simulated}` (default
  linuxcnc): simulated needs no box; the GUI serves its simulator on
  5008 and `sim_linuxcnc --watch PROGRAM --bridge 5008` runs on the
  host (`import linuxcnc` optional; `BridgeStat`, `BridgeCommand`,
  `BridgeErrors`, `connect_bridge()`).
* `easycadcam/lcnc/time_compare.py`: the test square
  (`square_program()`), each line's start sampled on both
  controllers, summed by kind; `python3 -m easycadcam.lcnc.time_compare
  [--speed 1 10] [--program FILE]`.
* Tests: `tests.fast.test_sim_controller` (25),
  `tests.fast.test_time_compare_table`, `tests.lcnc.test_time_compare`
  (weekly, ~75 s), `tests.lcnc.test_sim_cross_check`,
  `tests.qt.test_machine_panel.TestMakeSimulated`.  LinuxCNC tests:
  `podman start lcnc` if the box is stopped, then
  `EASYCADCAM_LINUXCNC=1 python3 -m unittest tests.lcnc.test_NAME`.
* Windows (CI green on both): every text write `newline="\n"`,
  `.gitattributes` `eol=lf`; shown and stored paths `as_posix()`; path
  sorts keyed `Path.as_posix`; no symbolic link (`.pylintrc` uses
  `cache_tag`, `mypy.ini` lists `cpython-314`..`311`); Linux-only tests
  skipped there.  `packages.only_warnings()` (a pip retry warning
  failed CI).  `doc_viewer.SharedWatcher.alive()` (#g67).

## Measured (2026-12-05)

* Test square: 1x 61.5 vs 62.0 s; 10x 8.0 vs 8.2 s (ours vs
  LinuxCNC; 20% apart before acceleration).
* The show's demo at 10x: 80.8 vs 88.1 s (8%; was 54 vs 78).

## Open

* #g85 (the user: "excellent"; left): the demo's rapids +22%, arcs
  +17% on LinuxCNC; probably its blending where rapids meet feeds and
  arcs meet lines; reading LinuxCNC's planner, ~20-30 min.
* #g81: the LinuxCNC headless demo said "Setup not drawn: ... another
  feature is called `Mikini 1610L plate`"; not looked into.
* #g79: pre-existing pylint findings: `gui/page_edit.py:61` (51/50
  statements); duplicate block `copying.py:705` / `page_copies.py:374`.
* #g69: the user tries the GUI's machine panel on the simulator, and
  `show_demo.py` both ways.
* Run `tests.lcnc.test_time_compare` about weekly.
