# LLM Agent Context Log

Made 2026-12-18 from `T.d~3`'s discussion (#w10-#w64).  Started
11:35 with an 8 hour limit (the user), watched with `date`.

## Steps

| Step | What | Estimate |
|---|---|---|
| #S1 | This task and its notes | 15 min |
| #S2 | `layers.py`: `SOURCE.toml`, flavors, modes (#w65, #w68a) | 45 min |
| #S3 | A `SOURCE.toml` for every shipped source | 40 min |
| #S4 | `workspace.py`: preferences, workspace, conversion | 60 min |
| #S5 | GUI, notes and checker read the workspace | 90 min |
| #S6 | Missing sources shown; rename moves notes; the [Follow] prompt (#w69) | 90 min |
| #S7 | "Source" in labels, guide, MCP calls | 90 min |
| #S8 | Sub-tabs (dropped for now) | 0 min |
| #S9 | All tests, mutation checks, shared note | 60 min |

## Where the Code Is (before)

* `layeredtree/layers.py` (`Layer`, `LayerKind`, `package_layers()`),
  `settings.py` (`Settings`, `settings.toml`), `notes.py`
  (`FOLLOWED_NOTES`), `check_layers.py`, `nags.py`, `issues.py`,
  `identity.py` (`Shipped`), `overlay/switches.py`;
  `gui/app.py` (`listed_shops()`, `checked_layers()`, `switches()`),
  `gui/note_bar.py`, `gui/window.py`.
* `easycadcam`: `program/gui/shop_app.py`, `program/shop_checks.py`,
  `program/run.py`.

## Progress (2026-12-18, clock restarted 14:18, limit ~22:15)

* #S2-#S3 done: `layers.py` (`Flavor`, `Mode`, `SourceFile`,
  `read_source_file()`, `incompatible()`, `flavor_of()`), `SOURCE.toml`
  in every shipped source and the tests' copies, `Application.flavors()`,
  `application.tree_flavor()`, `all_checks()` (the source check gets
  the flavors passed: `overlay/checks.py` may not import
  `application`); `sources.layer_in()` reads `SOURCE.toml`; the dead
  layer union (`union()`, `Entry`, `files()`, `key()`) removed (#w61).
* #S4-#S5 done together: `layeredtree/workspace.py` replaces
  `settings.py`; the anchor is the workspace file
  (`HOME/.NAME/workspaces/default.toml`), `App.workspace`; the editor
  in `preferences.toml`; `[[notes]]` in the workspace replaces
  `_followed_notes.toml` (`App.write_list()`); `convert()` at start
  (`run.py`, the example's `__main__.py`).
* Found: notes are keyed by the source's *directory* name
  (`notes.page_key()`), never its shown name, so a rename (#w55)
  orphans no notes; only its switch (`switched_off`, by shown name)
  follows it.
* An accident, undone: a stray start of the example GUI converted
  `~/.tree_example/settings.toml` (correctly); put back as it was.
* #S6 done (2026-12-18 14:52): missing sources are top nodes saying
  "(source missing)", hover text why (`tree.missing_node()`,
  `App.read_followed()`); `Workspace.follow`, `do_not_follow`;
  `App.followed()` keeps only those chosen (all, without a
  workspace); `undecided()`, `decide_source()`, `keep_decision()`;
  [Add Source] decides; `Window.ask_undecided()` asks in the tree at
  start (`prompt.ask_choice`, [Follow] [Don't follow]); [Rename
  Source] (`App.rename_source()`, its switch follows; notes are kept
  by directory name, so stay).  Tests: `tests/qt/test_source_choices.py`.
* #S7 done (15:00): labels `NAME (source TYPE)`, the section
  `Sources (N of M enabled)` (path `/(sources)`); MCP calls
  `source_switches`, `source_switch`, `source_action` (Update, Remove,
  Rename), `source_follow`, `source_add`; `source_switch` returns
  `sources`; the command `check_sources` (module still
  `check_layers.py`, #w64b); Claude's guide pages updated
  (`using/trees.md`, `building/trees.md`, ...).  No recording named
  the old calls.
  * Left for the user: `layeredtree/guide/using/README.md` is the
    user's own text ("Layered Tree Concepts", "Layers: ..."); the
    diagrams `layers.svg` still say "Layers" (redraw in the diagram
    editor, or keep); the frozen test copies (`tests/guide/`,
    `easycadcam/tests/layeredtree_guide/`) unchanged on purpose.
  * Draft for the documentation rules (`R.ldr2`, the user's to
    rewrite; not applied), its "## Layers" becoming:

    ```
    ## Workspaces and Sources

    * What the Tree tab shows is a workspace: one file,
      `~/.NAME/workspaces/NAME.toml` (`default` for most users),
      naming its sources and their switches; the person's
      preferences are in `~/.NAME/preferences.toml`.
    * A source is one directory tree with `SOURCE.toml` at its top
      (`format`, `flavor`, `flavor_format`, `mode`, an optional
      suggested `name`): the package's (guides, examples), the
      user's own trees and notes, and sources followed.  Each is its
      own top node, nothing merged or mixed; each switched on or off
      in the tree's Sources section.  One missing or incompatible is
      shown as such, never a failure at start.
    * A source says the most it allows (`read-only` or
      `read/write`); a workspace may ask for less, never more.  Only
      the user's own trees and notes are written; the rest is read
      only, the refused action greyed saying why; changing it means
      copying it into one's own tree first, never silently.
    * A source one's tree lists but one has not chosen to follow is
      asked about in the tree, at every start until answered; nothing
      is fetched before [Follow].
    ```

    and "Notes and Issues": "per layer" -> "per source", "each
    followed layer" -> "each followed source", "in the Important and
    Other layers" -> "sources"; "Readers": unchanged; `check_layers`
    -> `check_sources`.
* #S9 (15:10): every group of both parts run with coverage:
  `layeredtree` fast and qt OK, 90% (mark 90); `easycadcam` fast,
  qt (one stale message, fixed) and table_editor OK, lcnc not run,
  solidcraft failing (#q46, known).  29 mutations of the new code, 8
  survived at first, each given a case; one showed a real bug
  (`App.undecided()` listed a URL twice from one `sources.toml`),
  fixed.  Shared note written.
* Done When, as it stands: met, except the user-visible words in the
  user's own `guide/using/README.md` and the `layers.svg` diagrams
  (the user's), and the rules' draft above (the user's to apply).
