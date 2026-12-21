#!/usr/bin/env bash
# Lays the session out the same way: (NOT started automatically since 2026-12-02,
# when the owner chose an empty session at login; run it by hand, or see "Startup"
# in 02-desktop/hyprland/README.md to hook it back into config/autostart.lua):
#
#   1  Google Chrome                       3  Zed
#   2  Terminal (Alacritty)                4  Spotify (native)
#
# Each app is started on its own workspace and the script waits for its window
# before moving on, so a window cannot land on the wrong workspace.
#
# Apps that are already open are left where they are, so running this by hand is
# safe. Log: $XDG_RUNTIME_DIR/hypr-workspace-layout.log

set -u
LOG="${XDG_RUNTIME_DIR:-/tmp}/hypr-workspace-layout.log"
exec >"$LOG" 2>&1
log() { printf '%s %s\n' "$(date +%T)" "$*"; }

# Hyprland 0.57 runs a Lua config: dispatchers are called through `hyprctl eval`.
hl()        { hyprctl eval "$1" >/dev/null 2>&1; }
goto_ws()   { hl "hl.dispatch(hl.dsp.focus({ workspace = $1 }))"; }
focus_win() { hl "hl.dispatch(hl.dsp.focus({ window = 'address:$1' }))"; }
move_win()  { hl "hl.dispatch(hl.dsp.window.move({ workspace = $2, follow = false, window = 'address:$1' }))"; }
preselect() { hl "hl.dispatch(hl.dsp.layout('preselect $1'))"; }

# "<address> <workspace id>" for every mapped window whose class matches $1
windows() { hyprctl clients -j | jq -r --arg re "$1" '.[] | select(.mapped and (.class | test($re; "i"))) | "\(.address) \(.workspace.id)"'; }
addrs()   { windows "$1" | cut -d' ' -f1; }

# Under uwsm, start apps through `uwsm app` so each gets its own systemd scope instead
# of inheriting the compositor's service cgroup (Chromium crashed inside a service
# cgroup before, see the noctalia-watchdog note in autostart.conf).
LAUNCH=()
if command -v uwsm >/dev/null 2>&1 && uwsm check is-active >/dev/null 2>&1; then LAUNCH=(uwsm app --); fi

NEW=""
# wait_new REGEX SECONDS "known addresses": sets NEW to the first matching window not in the list
wait_new() {
    local re=$1 secs=$2 known=$3 a i
    NEW=""
    for ((i = 0; i < secs * 4; i++)); do
        for a in $(addrs "$re"); do
            case " $known " in *" $a "*) ;; *) NEW=$a; return 0 ;; esac
        done
        sleep 0.25
    done
    return 1
}

# settle REGEX SECONDS: wait until the number of matching windows stops changing
# (Chrome and Zed restore several windows, which map one after another)
settle() {
    local re=$1 secs=$2 n last=-1 stable=0 loops=0
    while ((stable < secs && loops < 20)); do
        n=$(addrs "$re" | wc -l)
        if [ "$n" = "$last" ]; then stable=$((stable + 1)); else stable=0; last=$n; fi
        loops=$((loops + 1)); sleep 1
    done
}

# open_on WORKSPACE REGEX COMMAND...: start the app on that workspace, wait for its window.
# Sets NEW to the window address (empty when skipped or timed out).
open_on() {
    local ws=$1 re=$2 known cur
    shift 2
    NEW=""
    if [ -n "$(addrs "$re")" ]; then log "skip, already open: $re"; return 2; fi
    known=$(addrs "$re" | tr '\n' ' ')
    goto_ws "$ws"
    log "launch on $ws: $*"
    setsid -f "${LAUNCH[@]}" "$@" >/dev/null 2>&1
    if wait_new "$re" 40 "$known"; then
        cur=$(windows "$re" | awk -v a="$NEW" '$1 == a { print $2 }')
        if [ "$cur" != "$ws" ]; then log "moved $NEW from workspace $cur to $ws"; move_win "$NEW" "$ws"; fi
        log "ok: $re -> $NEW on workspace $ws"
        return 0
    fi
    log "TIMEOUT waiting for a window matching $re"
    return 1
}

START_WS=$(hyprctl activeworkspace -j | jq -r .id)
sleep "${LAYOUT_DELAY:-3}"   # let the compositor, bar and portals finish starting

# 1: Google Chrome
open_on 1 '^google-chrome$' google-chrome-stable && settle '^google-chrome$' 3

# 2: Terminal (Alacritty)
open_on 2 '^alacritty$' alacritty

# 3: Zed
open_on 3 '^(dev\.zed\.Zed|zed)$' zeditor && settle '^(dev\.zed\.Zed|zed)$' 3

# 4: Spotify (native)
open_on 4 '^spotify$' spotify

# Some apps (Mailspring, ZapZap, Chrome app windows) show or activate their window a
# moment after it first maps, and Hyprland follows that activation to their workspace.
# Wait for that to pass, then switch back until it sticks.
sleep 3
for _ in 1 2 3 4 5; do
    goto_ws "$START_WS"
    sleep 1.5
    [ "$(hyprctl activeworkspace -j | jq -r .id)" = "$START_WS" ] && break
    log "focus was pulled away; returning to workspace $START_WS"
done
log "done"
