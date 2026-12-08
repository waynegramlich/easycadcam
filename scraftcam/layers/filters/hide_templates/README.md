<!-- Created by Claude 2026-12-07_16:20 -->

# Hide Templates

Hides a template's own files: its outlines and their drawings
(`*.outline.toml`, `*.outline.svg`), its assembly, its
`.kind.toml`, and its page.  The `instances/` directory goes too,
and its tools move up into the template's directory, so that
`tools/drill/` lists the drills directly.

Use it when you care about your tools, not how their kinds are
defined.  Unticked at first.
