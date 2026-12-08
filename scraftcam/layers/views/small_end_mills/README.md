<!-- Created by Claude 2026-12-08 (`T.g~6` #S8); the user's to
revise. -->

# Small End Mills

A sample of a view's `where`: every end mill under 1/4 in is shown in
yellow, with a ◆ before it.  Its rule reads each tool's own values:

```toml
[[rule]]
type = "instance"
where = "kind == 'end_mill' and D < '1/4 in'"
effect = "highlight"
colour = "yellow"
mark = "◆"
```

Lengths are compared with their units, so `'6 mm' < '1/4 in'` is
true.  Off at first.  Switch Hide Instances off to see the tools.
