# Trial A recovery: the part that runs on Jacinto. POSIX sh, sent on stdin by
# trial_a_recovery.py ("ssh ... /bin/sh -s MODE [CONFIRMED_PATH]"). Owner-run only.
#
# Acts on exactly one folder: /net/hu-omap/var/opt/hmi/data/rw/Plugins/NbtAadXmlOnlyCheck
# and only on the five file names it can legitimately hold. Never uses -f or -r.
# Modes:
#   selftest       read-only: report which utilities this shell can find
#   check          read-only: classify the entry ABSENT / ARMED / DISARMED / REFUSE
#   remove PATH    PATH must equal the entry path; re-checks, then disarms (rename the
#                  manifest), removes the known files one by one, rmdirs the folder.
#                  Stops at the first failure. Does not restart anything.
#   verify-absent  read-only: confirm the folder is gone (run after the knob restart)
#
# NBT_FIXTURE_ROOT is for offline tests only (prefixes every path, printed loudly).
# The wrapper never sets it on the car.

set -u
MODE=${1:-}
CONFIRMED=${2:-}
PREFIX=${NBT_FIXTURE_ROOT:-}
NAME=NbtAadXmlOnlyCheck
BASE="$PREFIX/net/hu-omap/var/opt/hmi/data/rw/Plugins"
ENTRY="$BASE/$NAME"
LIFECYCLE="$PREFIX/net/hu-omap/fs/sda1/dump/save/Lifecycle.log"
MAN="$NAME.manifest"
USED="$NAME.manifest.used"

say() { printf '%s\n' "$*"; }
result() { say "RESULT $*"; }

[ -n "$PREFIX" ] && say "FIXTURE MODE: paths prefixed with $PREFIX (offline test, not the car)"

expected_size() {
    case "$1" in
        "$MAN"|"$USED") say 549 ;;
        NbtAad.xml) say 10951 ;;
        NbtAad_ALL_Texts.zip) say 7487 ;;
        NbtAad_ALL_Images.zip) say 55671 ;;
        *) say '' ;;
    esac
}

lifecycle() {
    if [ -r "$LIFECYCLE" ]; then
        say "LIFECYCLE $(grep 'Current Lifecycle' "$LIFECYCLE" 2>/dev/null | head -n 1)"
    else
        say "LIFECYCLE unreadable at $LIFECYCLE (informational only)"
    fi
}

# Sets STATE to ABSENT, ARMED, DISARMED or REFUSE (with REASON). Read-only.
classify() {
    STATE=REFUSE; REASON=''
    if [ ! -d "$BASE" ]; then REASON="scan root not reachable as a directory: $BASE"; return; fi
    if [ -L "$ENTRY" ]; then REASON="entry is a symbolic link; refusing"; return; fi
    if [ ! -e "$ENTRY" ]; then STATE=ABSENT; return; fi
    if [ ! -d "$ENTRY" ]; then REASON="entry exists but is not a directory"; return; fi
    have_man=0; have_used=0
    for f in "$ENTRY"/* "$ENTRY"/.[!.]* "$ENTRY"/..?*; do
        [ -e "$f" ] || [ -L "$f" ] || continue   # unmatched glob
        n=${f##*/}
        want=$(expected_size "$n")
        if [ -z "$want" ]; then REASON="unexpected name in entry: $n"; return; fi
        if [ -L "$f" ] || [ ! -f "$f" ]; then REASON="not a regular file: $n"; return; fi
        got=$(wc -c < "$f" | tr -d ' ')
        if [ "$got" != "$want" ]; then REASON="$n is $got bytes, expected $want"; return; fi
        [ "$n" = "$MAN" ] && have_man=1
        [ "$n" = "$USED" ] && have_used=1
    done
    if [ $have_man = 1 ] && [ $have_used = 1 ]; then REASON="both $MAN and $USED present"; return; fi
    for m in "$MAN" "$USED"; do
        if [ -f "$ENTRY/$m" ]; then
            grep "<name>$NAME</name>" "$ENTRY/$m" >/dev/null 2>&1 || { REASON="$m lacks <name>$NAME</name>"; return; }
            grep '<file>{xmlOnly}</file>' "$ENTRY/$m" >/dev/null 2>&1 || { REASON="$m lacks the {xmlOnly} marker"; return; }
        fi
    done
    if [ $have_man = 1 ]; then STATE=ARMED; else STATE=DISARMED; fi
}

show() {
    say "ENTRY $ENTRY"
    ls -la "$BASE" 2>&1 | sed 's/^/  root: /'
    [ -d "$ENTRY" ] && ls -la "$ENTRY" 2>&1 | sed 's/^/  entry: /'
    return 0
}

step() {  # step DESCRIPTION COMMAND...; stop on failure, never retry
    desc=$1; shift
    if "$@"; then say "DONE $desc"; else
        say "FAILED $desc (exit $?); stopping, nothing further attempted"
        classify; show; result "state=$STATE stopped_at=\"$desc\" ${REASON:+reason=\"$REASON\"}"
        exit 4
    fi
}

case "$MODE" in
selftest)
    missing=''
    for tool in ls rm rmdir mv wc grep tr sed head; do
        command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
    done
    [ -d "$PREFIX/net/hu-omap" ] && say "QNET /net/hu-omap reachable" || say "QNET /net/hu-omap NOT reachable"
    lifecycle
    if [ -n "$missing" ]; then result "selftest=fail missing=$missing"; exit 3; fi
    result "selftest=ok"
    ;;
check)
    classify; show; lifecycle
    result "state=$STATE ${REASON:+reason=\"$REASON\"}"
    [ "$STATE" = REFUSE ] && exit 3
    exit 0
    ;;
remove)
    if [ "$CONFIRMED" != "$ENTRY" ]; then
        result "state=NOT_TOUCHED reason=\"confirmed path does not equal $ENTRY\""; exit 2
    fi
    classify; show
    case "$STATE" in
        REFUSE) result "state=REFUSE reason=\"$REASON\" (nothing touched)"; exit 3 ;;
        ABSENT) result "state=ABSENT (nothing to remove)"; exit 0 ;;
    esac
    # 1. Disarm first: a single rename takes .manifest off the tail, so the next scan skips it.
    if [ "$STATE" = ARMED ]; then step "rename $MAN -> $USED" mv "$ENTRY/$MAN" "$ENTRY/$USED"; fi
    # 2. Remove only the known files that are present, one at a time.
    for n in NbtAad_ALL_Images.zip NbtAad_ALL_Texts.zip NbtAad.xml "$USED"; do
        if [ -f "$ENTRY/$n" ]; then step "rm $n" rm "$ENTRY/$n"; fi
    done
    # 3. rmdir fails on a non-empty folder; that is intended.
    step "rmdir $NAME" rmdir "$ENTRY"
    classify; show
    if [ "$STATE" = ABSENT ]; then
        result "state=ABSENT removed=yes next=\"owner knob restart, then verify-absent\""; exit 0
    fi
    result "state=$STATE reason=\"entry still present after removal\""; exit 4
    ;;
verify-absent)
    classify; show; lifecycle
    if [ "$STATE" = ABSENT ]; then result "state=ABSENT verified=yes"; exit 0; fi
    result "state=$STATE verified=no ${REASON:+reason=\"$REASON\"}"; exit 5
    ;;
*)
    result "state=NOT_TOUCHED reason=\"unknown mode: $MODE\""; exit 2
    ;;
esac
