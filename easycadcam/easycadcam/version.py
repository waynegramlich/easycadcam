"""The release number, in a module of its own, which `pyproject.toml`
reads (`T.ge~4` #o25): `easycadcam.__version__` would be looked for
in the top-level launcher `easycadcam.py` first."""

# The release number, written into each `.nc` file's setup comments.
__version__: str = "0.1.0"
