#!/usr/bin/env python3
"""
Scroll (and optionally click) periodically when the mouse has been idle,
to prevent sleep.

Uses the `pyautogui` library (no xdotool).

Note: On Linux Wayland sessions, mouse control may be restricted depending on
your compositor/security settings.
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import dataclass
from datetime import datetime


def log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


@dataclass(frozen=True)
class Point:
    x: int
    y: int


def _import_pyautogui():
    try:
        import pyautogui  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "pyautogui is not available. Install it with:\n"
            "  python3 -m pip install --user pyautogui\n"
            "On some Linux distros you may also need:\n"
            "  sudo apt install python3-tk python3-dev scrot\n"
            f"Original import error: {e}"
        ) from e
    return pyautogui


def get_pos(pyautogui) -> Point:
    p = pyautogui.position()
    return Point(int(p.x), int(p.y))


def move_relative(pyautogui, dx: int, dy: int) -> None:
    # duration=0 avoids animation/latency
    pyautogui.moveRel(dx, dy, duration=0)


def scroll_page(pyautogui, amount: int, horizontal: int = 0) -> None:
    if horizontal:
        pyautogui.hscroll(horizontal)
    if amount:
        pyautogui.scroll(amount)


def click_after_move(pyautogui, click_mode: str | None) -> None:
    if not click_mode:
        return
    if click_mode == "double":
        pyautogui.doubleClick(button="left")
        return
    pyautogui.click(button=click_mode)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Move/scroll (and optionally click) periodically when idle."
    )
    p.add_argument("--interval", type=int, default=5, help="Check interval in seconds (default: 5)")
    p.add_argument("--timeout", type=int, default=60, help="Idle timeout before scrolling (default: 60)")
    p.add_argument("--dx", type=int, default=0, help="Relative X move after idle (default: 0)")
    p.add_argument("--dy", type=int, default=0, help="Relative Y move after idle (default: 0)")
    p.add_argument(
        "--scroll",
        type=int,
        default=-1,
        help="Vertical scroll amount (negative=down, positive=up; default: -1). Note: value is wheel 'steps', not pixels.",
    )
    p.add_argument(
        "--hscroll",
        type=int,
        default=0,
        help="Horizontal scroll amount (negative=left, positive=right; default: 0). Note: value is wheel 'steps', not pixels.",
    )
    p.add_argument(
        "--click",
        choices=["left", "right", "middle", "double"],
        default=None,
        help="Optional click before the idle-scroll (default: no click). 'double' = double left click.",
    )
    p.add_argument("--failsafe", action="store_true", help="Enable PyAutoGUI failsafe (move to corner to abort)")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    if args.interval <= 0 or args.timeout <= 0:
        log("ERROR: --interval and --timeout must be positive integers.")
        return 2

    display = os.environ.get("DISPLAY")
    xdg_session = os.environ.get("XDG_SESSION_TYPE")
    wayland_display = os.environ.get("WAYLAND_DISPLAY")
    log(f"Env: DISPLAY={display or '<unset>'} XDG_SESSION_TYPE={xdg_session or '<unset>'} WAYLAND_DISPLAY={wayland_display or '<unset>'}")

    if xdg_session == "wayland":
        log("Note: Wayland sessions may restrict programmatic mouse control; if this doesn't work, tell me your compositor (GNOME/KDE/Sway/Hyprland).")

    try:
        pyautogui = _import_pyautogui()
    except Exception as e:
        log(f"ERROR: {e}")
        return 1

    # Default to no failsafe so we don't crash if the pointer hits (0,0).
    pyautogui.FAILSAFE = bool(args.failsafe)
    # Reduce pauses between actions.
    pyautogui.PAUSE = 0

    timer = 0
    last: Point | None = None

    try:
        while True:
            try:
                cur = get_pos(pyautogui)
            except Exception as e:
                log(f"ERROR: can't read mouse position: {e}")
                time.sleep(args.interval)
                continue

            if last is None:
                last = cur
                log(
                    f"Starting. Current mouse position: X={cur.x} Y={cur.y} "
                    f"(check every {args.interval}s, scroll after {args.timeout}s idle)"
                )
            elif cur == last:
                timer += args.interval
                if timer >= args.timeout:
                    try:
                        if args.dx or args.dy:
                            move_relative(pyautogui, args.dx, args.dy)
                        click_after_move(pyautogui, args.click)
                        scroll_page(pyautogui, args.scroll, horizontal=args.hscroll)
                        move_suffix = f", move=({args.dx},{args.dy})" if (args.dx or args.dy) else ""
                        click_suffix = f", click={args.click}" if args.click else ""
                        hscroll_suffix = f", hscroll={args.hscroll}" if args.hscroll else ""
                        log(
                            f"Action (idle {args.timeout}s): scroll={args.scroll}{hscroll_suffix}{move_suffix}{click_suffix}"
                        )
                    except Exception as e:
                        log(f"ERROR: tried to scroll but failed: {e}")
                    timer = 0
            else:
                log(f"Mouse position changed: X={last.x} Y={last.y} -> X={cur.x} Y={cur.y}")
                last = cur
                timer = 0

            time.sleep(args.interval)
    except KeyboardInterrupt:
        log("Stopped.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
