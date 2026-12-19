#!/bin/sh
# Set up a clone of the repository for one side (`T.g~6` #m24):
#     sh git_hooks/setup_clone.sh SIDE PORT
# SIDE is `layeredtree` or `easycadcam`, PORT its GUI's MCP port
# (8766, 8767).  Writes `.clone.toml` and `.mcp.json`, runs the hooks
# in `git_hooks/`, makes links to other sources' pages short here and
# long in git (`layeredtree.link_filter`, `T.d~3` #S6), and makes the
# `hg` repository Claude checkpoints into.
set -e
side=$1
port=$2
case "$side" in
    layeredtree|easycadcam) ;;
    *) echo "usage: sh git_hooks/setup_clone.sh layeredtree|easycadcam PORT" >&2; exit 2 ;;
esac
case "$port" in
    ''|*[!0-9]*) echo "PORT must be a number" >&2; exit 2 ;;
esac
top=$(git rev-parse --show-toplevel)
cd "$top"
cat > .clone.toml <<END
# This clone's side, its GUI's port and its own state (\`T.g~6\` #m25).
side = "$side"
port = $port
state = ".state"
END
# This clone's MCP server, named by its side, at its GUI's port
# (`T.pr~6` #s99); not in git, as each clone serves its own.
cat > .mcp.json <<END
{
  "mcpServers": {
    "$side": {
      "type": "http",
      "url": "http://127.0.0.1:$port/mcp"
    }
  }
}
END
git config core.hooksPath git_hooks
# Git runs these on each page `.gitattributes` names, with this clone's
# own code (`-P`: not that of the directory git is in, half written
# while a new `git worktree` is made); then the pages already here are
# made short.
filter="PYTHONPATH='$top' python3 -P -m layeredtree.link_filter"
git config filter.links.clean "$filter clean %f"
git config filter.links.smudge "$filter smudge %f"
if [ -f layeredtree/link_filter.py ]; then
    python3 -m layeredtree.link_filter shorten
fi
# The remote is called `github` here (the user's `remote.pushDefault`).
if git remote | grep -qx origin && ! git remote | grep -qx github; then
    git remote rename origin github
fi
if [ ! -d .hg ]; then
    hg init
fi
echo "$top: the $side clone, port $port, state in .state/"
