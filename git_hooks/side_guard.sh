#!/bin/sh
# Refuse a commit that stages a file outside this clone's side (the
# Split Project Rules, `T.g~6` #m29, #m30).  The side is `side` in
# `.clone.toml` at the clone's top; with no such file nothing is
# checked.  The `easycadcam` clone may change only `easycadcam/` and
# the top-level `README.md` (its front page's copy, `T.ge~4` #o21);
# the `layeredtree` clone (the base) anything else, unless `BOTH=1` is
# set for an interface change, which changes both.
top=$(git rev-parse --show-toplevel) || exit 0
[ -f "$top/.clone.toml" ] || exit 0
side=$(sed -n 's/^side *= *"\(.*\)".*/\1/p' "$top/.clone.toml" | head -n 1)
[ -n "$side" ] || exit 0
other=""
case "$side" in
    easycadcam) other="" ;;
    layeredtree) other="easycadcam/" ;;
    *) exit 0 ;;
esac
refused=$(git -C "$top" diff --cached --name-only --no-renames | while read -r path; do
    case "$side" in
        easycadcam)
            case "$path" in easycadcam/*|README.md) ;; *) echo "$path" ;; esac ;;
        layeredtree)
            if [ -z "$BOTH" ]; then
                case "$path" in "$other"*|README.md) echo "$path" ;; esac
            fi ;;
    esac
done)
[ -z "$refused" ] && exit 0
echo "This is the $side clone; these staged files are not its to change:" >&2
echo "$refused" | sed 's/^/  /' >&2
if [ "$side" = layeredtree ]; then
    echo "For an interface change, which changes both: BOTH=1 git commit ..." >&2
else
    echo "Make that change in the layeredtree clone (the Split Project Rules)." >&2
fi
exit 1
