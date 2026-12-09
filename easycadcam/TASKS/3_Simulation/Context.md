# LLM Agent Context Log

Squeezed 2026-12-05 (the October notes, with programs since renamed
or gone, are in `hg` and `git`: `git show 4feed61:TASKS/3_Simulation/
Context.md`).

## Where It Stands (2026-12-05)

* Suspended 2026-12-05 with `T.cps~3.5` (its notes hold the state)
  while the user writes the tree document.
* Reopened for `T.cps~3.5`, the cross platform simulator: the GUI's
  machines now run on `easycadcam/sim_controller.py` by default;
  LinuxCNC (`T.il~3.1`-`T.mlcp~3.4`, closed) stays for `--linuxcnc`,
  `show_demo.py` and `tests.lcnc`.
* Bringing LinuxCNC up: `podman start lcnc` (the box may be stopped),
  then `python3 -m easycadcam.lcnc.serve_linuxcnc`; tests with
  `EASYCADCAM_LINUXCNC=1 python3 -m unittest tests.lcnc.test_NAME`.
* `I.phpsa~1` (a hidden path shown again) was closed for lack of a
  test case.
