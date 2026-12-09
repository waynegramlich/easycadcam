* Run everything from the top directory with `python3 -m`; nothing
  is installed.  `~/.easycadcam/` holds all we write (the package is
  read only).  Tests: `python3 -m unittest PART.tests.GROUP.test_NAME`, `PART`
  being `layeredtree` or `easycadcam`, `GROUP` being `fast`, `qt`,
  `solidcraft` or `lcnc` (what they need; `layeredtree` has only
  `fast` so far).
* `easycadcam/layers/guide/README.md` ("The Files") maps the package;
  read it when needed.  The generic GUI is `layeredtree/`, beside
  `easycadcam/` (`layeredtree/TASKS/1_GUI/Context.md`, The Split).

Two parts, each with its own `TASKS/` and `ISSUES/` (run `aic` from
inside the part's directory; `RULES/` is at the top): the Split
Project Rules say who edits what.

@easycadcam/TASKS/AI_Contexts_Rules.md
@RULES/Active_Rules.md
@layeredtree/TASKS/Startup.md
@layeredtree/TASKS/Issue_Counter.md
@easycadcam/TASKS/Startup.md
@easycadcam/TASKS/Issue_Counter.md
