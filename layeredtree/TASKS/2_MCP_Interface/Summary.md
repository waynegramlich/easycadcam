# Summary of `T.mi` MCP Interface

Done: the GUI is driven over MCP (`@exposed` calls, the `find`,
`describe`, `call` tools, gestures through Qt, one port per clone,
`python3 -m easycadcam drive ...`), every GUI action has an MCP call
(`test_mcp_audit`), and runs are recorded (`NAME.steps.md`, replayed
as tests).  Closed 2026-12-15 (#s68, to trim the startup context)
with these left, not lost: #569, #571, #559, #650, #539, #715; later
#542-#561, #501 `--update`.  Details in `Context.md`; tutorials go on
in `T.tawg~1.9`.

Tags: `T.tawg~1.9`, `T.ge~4`, `T.t~5`.
