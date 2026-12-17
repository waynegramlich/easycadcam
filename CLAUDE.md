* Run each part from its own top with `python3 -m`; nothing is
  installed.  `layeredtree` from the top directory (`python3 -m
  layeredtree.example ...`; tests `python3 -m unittest
  tests.GROUP.test_NAME`, `GROUP` `fast` or `qt`);
  `easycadcam` from `easycadcam/`, its own repository's top once the
  parts split (`T.pr~6` #s88; the package is
  `easycadcam/easycadcam/`, `layeredtree` found beside it by
  `easycadcam/easycadcam/bootstrap.py`; tests `python3 -m unittest
  tests.GROUP.test_NAME`, `GROUP` `fast`, `qt`, `solidcraft`,
  `lcnc`, `release` or `table_editor`, as they need).  Paths in a
  part's files count from that part's top (#s94).  Each part
  writes only into its home, `~/.easycadcam/` or `~/.tree_example/`
  (the example's), never where it runs (#s85); the packages are read
  only.
* `easycadcam/easycadcam/README.md` ("The Files", in its comment) maps
  that package; read it when needed.  The generic GUI is
  `layeredtree/` (`TASKS/1_GUI/Context.md`, The Split).
* The daily run (`T.t~5` #q32b, #q36): in the `layeredtree` clone,
  at the first session of each new day in California time (see
  `TASKS/5_Testing/Context.md`, "Last daily run"), before
  other work: fetch SolidCraft if a newer release is out, then run
  every group of both parts with coverage in the background
  (`python3 -m layeredtree.example coverage` at the top, `python3 -m
  easycadcam coverage` in `easycadcam/`), and each part's release
  check (`release_check`, the same way; `T.pr~6` #S6: its wheel, a
  fresh venv, GitHub's `.zip`, its `.pyz`), report the groups that
  did not run, and note the result and the date there.

Two parts, each with its own `TASKS/` and `ISSUES/` at its top:
`layeredtree`'s beside `RULES/` at the top, `easycadcam`'s in
`easycadcam/` (run `aic` from the part's top; `T.pr~6` #s76): the
Split Project Rules say who edits what.  `.clone.toml` at the top
(not in git) says this clone's `side`: the `easycadcam` clone edits
only `easycadcam/`, the `layeredtree` clone the rest (`BOTH=1 git
commit` for an interface change); the `pre-commit` hook refuses the
rest.  The GUI keeps this clone's state in its `.state/` and serves
MCP on its `port`, named by its side in `.mcp.json` (not in git,
#s99).  A new clone: `sh git_hooks/setup_clone.sh SIDE PORT`.
`easycadcam/easycadcam.py` starts `easycadcam`, `./layeredtree.py`
the example.

`~/public_html/SHARED_NOTES.md` (imported below) is where the two
clones' sessions leave each other notes: read it again before each
commit, and add a note when the other side must act.

@easycadcam/TASKS/AI_Contexts_Rules.md
@~/public_html/SHARED_NOTES.md
@RULES/Active_Rules.md
@layeredtree/guide/building/design_rules.md
@layeredtree/guide/building/documentation_rules.md
@layeredtree/guide/building/testing_rules.md
@TASKS/Startup.md
@TASKS/Issue_Counter.md
@easycadcam/TASKS/Issue_Counter.md

While `easycadcam` is paused, its `TASKS/Startup.md` and
`table_editor/TASKS/Startup.md` are left out of the lines above, to
keep the startup context small (`T.ge~4` #s64, the user, 2026-12-15;
an exception to the Split Project Rules): put them back after
`@TASKS/Issue_Counter.md` when it resumes.
