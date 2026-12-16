# Node Structure:

A Node is either a macOS/Linux directory or Windows folder.  Since it is tedious
to keep saying folder/directory the term "directory" is used.
The directory typicall contains:
* At least one `.toml` file.  By the way, TOML stands for "Tom's Obvious,
  Minimal Language".
* Possibly a documentation file (Frequently called `README.md`.)
* Sometimes there are further sub-directories containing more information:
  * `_diagrams/` 
* Additional files as needed.  For example:
  * `.md` files: Extra Markdown files are allowed in addition to `README.md`.
  * 
  * `.svg` files: contain Scalable Vector Graphics that can be included from
    by Markdown files

(Drafted by Claude, 2026-12-11, `T.ge~4` #S6; the user's to rewrite.)

Every node may have a page: its directory's `README.md`, written in
Markdown.  The same page is read in the GUI, on GitHub, and in any
browser (a `.html` is made besides each `.md`).

<picture>
<!-- Written from ![LABEL](pages.svg): edit only alt="..." -->
<source media="(prefers-color-scheme: dark)" srcset="pages.dark.svg">
<img alt="A page, the drawings it shows, and where it is read" src="pages.svg">
</picture>

* **Reading.**  Click a node: its tab shows its page.  With
  "Preview" ticked, a click shows it beside the tree instead.
* **Editing.**  [Edit] opens the page in your own editor (Emacs,
  Vim, VS Code, ...), chosen once.  Until you choose one, a plain
  text tab is offered.  The page shown is read again at each save,
  within a second.
* **Diagrams.**  A node's diagrams are in its `_diagrams/` directory,
  each `NAME.diagram.toml`; its drawing, `NAME.svg`, is written
  beside the pages.  A page shows one with `![text](NAME.svg)`; a
  diagram no page shows is reported as an issue.  (A directory whose
  name starts with `_` is the program's; names starting with a letter
  are yours.)  Each diagram has a dark drawing too,
  `NAME.dark.svg`, and each `![text](NAME.svg)` you type becomes a
  `<picture>` block (at the next save in the GUI, or commit), so
  that GitHub and browsers show the drawing of the reader's scheme;
  only its `alt=` is yours to edit, as its comment says.  The
  Preview shows your desktop's.  An
  image with no diagram is said in red over the Preview, with [New
  Diagram]; [Show in Page] in the editor shows the diagram's page.
* **Links** go only to the same directory or below, so that a
  directory copied elsewhere keeps working; going up is the tree's
  job.

## Books

A book is a directory of pages listed in its `SUMMARY.md`, as mdBook
and GitBook have them: a bulleted list of links in reading order, an
indented item nested under the one above.


From the top of the checkout (~/public_html/projects/layeredtree):

python3 -m layeredtree.example

Add --mcp 8766 if you want me to be able to see it:

python3 -m layeredtree.example --mcp 8766

The one I've been using starts it in the background and keeps a log in .state/drive/8766.log:

python3 -m layeredtree.example drive start --gui --shown --port 8766