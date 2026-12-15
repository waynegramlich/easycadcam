* Run everything from the top directory with `python3 -m`; nothing
  is installed.  `~/.easycadcam/` holds all we write (the package is
  read only).  Tests: `python3 -m unittest PART.tests.GROUP.test_NAME`, `PART`
  being `layeredtree` or `easycadcam`, `GROUP` being `fast`, `qt`,
  `solidcraft`, `lcnc` or `release` (what they need; `layeredtree`
  has `fast` and `qt`; `release`, the release's dry run, runs with
  the full suites).
* `easycadcam/layers/guide/README.md` ("The Files") maps the package;
  read it when needed.  The generic GUI is `layeredtree/`, beside
  `easycadcam/` (`layeredtree/TASKS/1_GUI/Context.md`, The Split).
* The daily run (`T.t~5` #q32b, #q36): in the `layeredtree` clone,
  at the first session of each new day in California time (see
  `layeredtree/TASKS/5_Testing/Context.md`, "Last daily run"), before
  other work: fetch SolidCraft if a newer release is out, then run
  every group of both parts with coverage in the background
  (`python3 -m layeredtree.example coverage`, `python3 -m easycadcam
  coverage`), report the groups that did not run, and note the
  result and the date there.

Two parts, each with its own `TASKS/` and `ISSUES/` (run `aic` from
inside the part's directory; `RULES/` is at the top): the Split
Project Rules say who edits what.  `.clone.toml` at the top (not in
git) says this clone's `side`: edit only that part's directory (the
`layeredtree` clone also the top level; `BOTH=1 git commit` for an
interface change), the `pre-commit` hook refuses the rest.  The GUI
keeps this clone's state in its `.state/` and serves MCP on its
`port`.  A new clone: `sh git_hooks/setup_clone.sh SIDE PORT`.
`./easycadcam.py` (or `./layeredtree.py`) starts the program.

`~/public_html/SHARED_NOTES.md` (imported below) is where the two
clones' sessions leave each other notes: read it again before each
commit, and add a note when the other side must act.

@easycadcam/TASKS/AI_Contexts_Rules.md
@~/public_html/SHARED_NOTES.md
@RULES/Active_Rules.md
@layeredtree/TASKS/Startup.md
@layeredtree/TASKS/Issue_Counter.md
@easycadcam/TASKS/Issue_Counter.md

While `easycadcam` is paused, its `TASKS/Startup.md` and
`table_editor/TASKS/Startup.md` are left out of the lines above, to
keep the startup context small (`T.ge~4` #s64, the user, 2026-12-15;
an exception to the Split Project Rules): put them back after
`@layeredtree/TASKS/Issue_Counter.md` when it resumes.
