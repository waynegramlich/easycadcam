# Downloading *easycadcam*

<!-- Drafted by Claude 2026-12-09 (from GitHub only, for now); the
user's to rewrite.  The PyPI version comes later. -->

For now *easycadcam* comes straight from GitHub:

1. Install [Python](https://www.python.org/downloads/), 3.13 or
   later, and [git](https://git-scm.com/downloads).

2. Get the source:
   ```
   git clone https://github.com/waynegramlich/easycadcam.git
   cd easycadcam
   ```

3. Start it, from that directory:
   ```
   python3 -m easycadcam
   ```
   The first start needs the internet: it fetches the packages it
   uses (PySide6, for its windows, about 250 MB) into
   `~/.easycadcam/packages/`.  Later starts use them.

4. To bring it up to date later, from the same directory:
   ```
   git pull
   ```

Nothing else is needed to start: *easycadcam* runs machines on its
own simulator.  [SolidCraft](https://solidcraft.io/) and
[LinuxCNC](https://linuxcnc.org/) are optional.
