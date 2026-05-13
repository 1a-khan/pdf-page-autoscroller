#!/bin/bash

# Script to keep mouse moving to prevent laptop sleep
# Checks mouse position every 5 seconds
# If mouse hasn't moved for 60 seconds, moves it slightly

INTERVAL=5  # Check interval in seconds
TIMEOUT=60  # Timeout before moving mouse in seconds

timer=0
last_x=
last_y=
fail_timer=0

log() {
    # ISO-8601 timestamp in local time
    printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

get_pos() {
    # Prints "X Y" to stdout, returns 0 on success
    local out rc
    out=$(xdotool getmouselocation --shell 2>&1)
    rc=$?
    if [ $rc -ne 0 ]; then
        printf '%s\n' "${out:-xdotool failed}" >&2
        return 1
    fi
    eval "$out"
    printf '%s %s\n' "$X" "$Y"
}

if ! command -v xdotool >/dev/null 2>&1; then
    log "ERROR: xdotool not found. Install it first (e.g. apt install xdotool)."
    exit 1
fi

if [ -z "${DISPLAY:-}" ]; then
    log "ERROR: DISPLAY is not set. This script needs an X11 display to control the mouse."
    log "Tip: If you're on Wayland, xdotool often won't work. Try logging into an Xorg/X11 session."
    exit 1
fi

if [ "${XDG_SESSION_TYPE:-}" = "wayland" ]; then
    log "WARNING: XDG_SESSION_TYPE=wayland. xdotool may not work under Wayland."
fi

log "Env: DISPLAY=${DISPLAY:-<unset>} XDG_SESSION_TYPE=${XDG_SESSION_TYPE:-<unset>} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-<unset>}"

while true; do
    # Get current mouse position
    if cur_xy=$(get_pos 2>/dev/null); then
        cur_x=${cur_xy% *}
        cur_y=${cur_xy#* }

        if [ -z "$last_x" ] || [ -z "$last_y" ]; then
            last_x=$cur_x
            last_y=$cur_y
            log "Starting. Current mouse position: X=$cur_x Y=$cur_y (check every ${INTERVAL}s, move after ${TIMEOUT}s idle)"
            fail_timer=0
        elif [ "$cur_x" = "$last_x" ] && [ "$cur_y" = "$last_y" ]; then
            timer=$((timer + INTERVAL))
            if [ $timer -ge $TIMEOUT ]; then
                # Move mouse slightly relative to current position
                old_x=$cur_x
                old_y=$cur_y
                if ! xdotool mousemove_relative 1 1 2>/dev/null; then
                    log "ERROR: xdotool mousemove_relative failed."
                fi
                timer=0
                if new_xy=$(get_pos); then
                    new_x=${new_xy% *}
                    new_y=${new_xy#* }
                    log "Moved mouse (idle ${TIMEOUT}s): X=$old_x Y=$old_y -> X=$new_x Y=$new_y"
                    last_x=$new_x
                    last_y=$new_y
                else
                    log "Moved mouse (idle ${TIMEOUT}s), but couldn't read new position (xdotool failed)"
                fi
            fi
        else
            timer=0
            log "Mouse position changed: X=$last_x Y=$last_y -> X=$cur_x Y=$cur_y"
            last_x=$cur_x
            last_y=$cur_y
        fi
    else
        # xdotool getmouselocation failed. Don't spam: log at most once per TIMEOUT window.
        fail_timer=$((fail_timer + INTERVAL))
        if [ $fail_timer -ge $TIMEOUT ]; then
            err_msg=$(get_pos 2>&1 >/dev/null || true)
            log "ERROR: can't read mouse position via xdotool. ${err_msg:-}"
            fail_timer=0
        fi
    fi
    sleep $INTERVAL
done
