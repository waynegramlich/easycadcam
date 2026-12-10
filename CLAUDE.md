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
Project Rules say who edits what.  `.clone.toml` at the top (not in
git) says this clone's `side`: edit only that part's directory (the
`layeredtree` clone also the top level; `BOTH=1 git commit` for an
interface change), the `pre-commit` hook refuses the rest.  The GUI
keeps this clone's state in its `.state/` and serves MCP on its
`port`.  A new clone: `sh git_hooks/setup_clone.sh SIDE PORT`.
`./easycadcam.py` (or `./layeredtree.py`) starts the program.

@easycadcam/TASKS/AI_Contexts_Rules.md
@RULES/Active_Rules.md
@layeredtree/TASKS/Startup.md
@layeredtree/TASKS/Issue_Counter.md
@easycadcam/TASKS/Startup.md
@easycadcam/table_editor/TASKS/Startup.md
@easycadcam/TASKS/Issue_Counter.md
