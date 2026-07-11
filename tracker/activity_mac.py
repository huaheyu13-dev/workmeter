"""
macOS activity detection.

Uses AppleScript (via `osascript`) to find the frontmost application, and,
if it's a browser, the URL of the active tab. This requires the user to
grant Accessibility + Automation permissions the first time each command
runs (macOS will prompt automatically).

No third-party dependencies -- everything here is stdlib + osascript,
which ships with macOS.
"""

import subprocess
from urllib.parse import urlparse


def _run_osascript(script: str) -> str:
    """Run an AppleScript snippet and return stdout, stripped. Empty string on failure."""
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def get_frontmost_app() -> str:
    """Return the name of the frontmost application, e.g. 'Microsoft Excel'."""
    script = (
        'tell application "System Events" '
        'to get name of first process whose frontmost is true'
    )
    return _run_osascript(script)


def get_idle_seconds() -> float:
    """
    Return seconds since the last keyboard/mouse input, using ioreg's
    HIDIdleTime (nanoseconds). Returns 0 if it can't be determined.
    """
    try:
        result = subprocess.run(
            ["ioreg", "-c", "IOHIDSystem"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        for line in result.stdout.splitlines():
            if "HIDIdleTime" in line:
                # line looks like: "HIDIdleTime" = 123456789
                ns = int(line.split("=")[-1].strip())
                return ns / 1_000_000_000
    except Exception:
        pass
    return 0.0


# --- per-browser URL lookups -------------------------------------------------

_CHROME_LIKE = {
    "Google Chrome": "Google Chrome",
    "Microsoft Edge": "Microsoft Edge",
    "Brave Browser": "Brave Browser",
    "Arc": "Arc",
}


def _get_chrome_like_url(app_name: str) -> str:
    script = f'tell application "{app_name}" to get URL of active tab of front window'
    return _run_osascript(script)


def _get_safari_url() -> str:
    script = 'tell application "Safari" to get URL of front document'
    return _run_osascript(script)


def _get_window_title(app_name: str) -> str:
    """Generic fallback: read the frontmost window's title via System Events."""
    script = (
        f'tell application "System Events" to tell process "{app_name}" '
        'to get name of front window'
    )
    return _run_osascript(script)


def get_browser_url(app_name: str) -> str:
    """
    Best-effort URL of the active tab for a known browser.
    Falls back to '' if the browser doesn't support AppleScript URL queries
    (e.g. Firefox) or the user hasn't granted Automation permission yet.
    """
    if app_name in _CHROME_LIKE:
        return _get_chrome_like_url(app_name)
    if app_name == "Safari":
        return _get_safari_url()
    return ""


def get_running_apps() -> list:
    """
    Return names of currently running apps that have a visible UI
    (roughly what shows up in Cmd+Tab). Used to power the "add an app"
    picker in the dashboard, so users don't have to guess exact names.
    """
    script = (
        'tell application "System Events" to get name of every process '
        'whose background only is false'
    )
    raw = _run_osascript(script)
    if not raw:
        return []
    # osascript returns a comma-separated list like "Finder, Safari, Mail"
    return [name.strip() for name in raw.split(",") if name.strip()]


def get_domain(url: str) -> str:
    if not url:
        return ""
    try:
        netloc = urlparse(url).netloc.lower()
        return netloc[4:] if netloc.startswith("www.") else netloc
    except Exception:
        return ""
