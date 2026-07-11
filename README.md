# Work Meter

A tiny, local-only tool that tracks how much time you actually spend in
work apps and sites you choose — and nothing else. It only counts time
while the frontmost app matches your whitelist (e.g. Excel, Mail) or, for
browsers, while the active tab's domain matches your whitelist (e.g.
`linkedin.com`, `mail.google.com`). Everything else — YouTube, random
browsing, other apps — doesn't count.

**macOS only.** It uses AppleScript to read the frontmost app and the
active browser tab, and a menu bar icon (via `rumps`) to run in the
background without a terminal window.

## Quickstart

```bash
cd workmeter
python3 -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python3 app.py
```

That's it — one command starts the tracker, the dashboard, and puts a
🕒 icon in your menu bar. Click it → **Open Dashboard** to see your
progress at `http://localhost:8787`.

The first time it runs, macOS will prompt you for **Accessibility** and
**Automation** permissions (see below) — approve those and you're set.

To stop everything: click the menu bar icon → **Quit**.

### Prefer no menu bar / two terminals instead?

That still works, if you'd rather run things separately (e.g. on a
headless setup, or for debugging):

```bash
python3 -m tracker.main     # terminal 1: background tracker
python3 dashboard.py         # terminal 2: dashboard server
```

## Permissions (macOS will prompt you)

The first time the tracker runs, macOS will ask you to grant:

1. **Accessibility** access (to read the frontmost app), and
2. **Automation** access to control Chrome/Safari/etc. (to read the
   active tab's URL) — you'll get a separate prompt per browser the
   first time it's frontmost.

If you skip a prompt, go to **System Settings → Privacy & Security →
Accessibility** (and **Automation**) and enable it for your terminal
app (or for `app.py`'s Python process), then relaunch.

Firefox does not support AppleScript tab URLs, so LinkedIn/Gmail-in-Firefox
won't be detected — Chrome, Safari, Edge, Brave, and Arc are supported.

## Managing what counts as "work"

Open the dashboard (`http://localhost:8787`) and scroll to **Tracked
apps & sites**:

- **Apps** — type the exact app name, or pick from the dropdown of
  apps you currently have open (no need to guess capitalization).
- **Sites** — type a domain like `notion.so`; it matches any URL
  containing that domain.
- Click the **×** on a chip to remove it.

Changes apply within a few seconds — no restart needed. The daily
goal can be adjusted with the **+ / −** buttons next to the timer.

Everything is stored in `~/.workmeter/config.json` if you'd rather edit
it by hand; the dashboard just reads and writes that same file. (It's
seeded from this project's `config.json` the first time you run it --
editing the project's `config.json` afterward has no effect, since
your live settings live in your home folder from then on.)

## Run automatically at login (optional)

A LaunchAgent template is in `launchd/com.workmeter.tracker.plist`,
useful if you want the tracker running in the background without
opening `app.py` yourself each time.

1. Open it and replace the two `/REPLACE/WITH/FULL/PATH/TO/...` paths
   with the absolute path to this project on your machine.
2. Copy it into place and load it:

```bash
cp launchd/com.workmeter.tracker.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.workmeter.tracker.plist
```

To stop it: `launchctl unload ~/Library/LaunchAgents/com.workmeter.tracker.plist`.
Logs go to `/tmp/workmeter-tracker.log` / `.err`.

Note: the plist runs `tracker/main.py` only (no menu bar, no
dashboard) — pair it with `python3 dashboard.py` run manually, or
adapt the plist to launch `app.py` instead if you want the icon too.

## Packaging as a real double-clickable .app

For a true double-click experience without any terminal, `app.py` can
be packaged into a standalone `.app` bundle using
[`py2app`](https://py2app.readthedocs.io/). A `setup.py` is already
included.

**1. Install the build tool** (inside your virtualenv, if you're using one):
```bash
pip install py2app
```

**2. Build in alias mode first** (fast -- good for checking it works
before doing a full build):
```bash
python3 setup.py py2app -A
```
This creates `dist/Work Meter.app`. Alias mode is a thin wrapper that
runs your actual source files in place, so keep the project folder
where it is.

**3. Try launching it:**
```bash
open "dist/Work Meter.app"
```
You should see the 🕒 icon appear in the menu bar, same as running
`python3 app.py` directly. Check Console.app (search for "Work Meter")
if it doesn't appear, or run it from Terminal to see errors directly:
```bash
"dist/Work Meter.app/Contents/MacOS/Work Meter"
```

**4. If macOS blocks it** with an "app is damaged" / unidentified
developer warning (expected for an unsigned, un-notarized app -- this
is normal for a project not yet distributed through the App Store or
signed with an Apple Developer certificate), clear the quarantine flag:
```bash
xattr -cr "dist/Work Meter.app"
```

**5. Once alias mode works**, build the real standalone bundle (slower,
but self-contained -- can be moved to `/Applications` or zipped up to
share):
```bash
python3 setup.py py2app
```

Config still lives at `~/.workmeter/config.json` regardless of build
mode (see above), so switching between alias/standalone builds, or
between running `python3 app.py` and the packaged `.app`, all share
the same settings and history.

**This hasn't been verified end-to-end on a real machine** (built and
reasoned through carefully, but I don't have a Mac to run it on) --
if you hit build errors, share the exact error output and we'll work
through it. Common py2app gotchas: missing packages in the `packages`
list in `setup.py` (add whatever's missing to that list and rebuild),
and the Gatekeeper warning in step 4.

## Project layout

```
workmeter/
  app.py                # one-command launcher: menu bar icon + both background threads
  setup.py              # py2app packaging script (builds a double-clickable .app)
  tracker/
    main.py             # the polling loop (reusable: standalone or embedded)
    activity_mac.py     # macOS-specific: frontmost app, browser URL, running apps
    classify.py          # pure logic: decides what counts as tracked time
    storage.py            # SQLite read/write
    paths.py               # resolves config/static paths in dev mode vs. packaged .app
  static/index.html       # dashboard frontend (timer, history, settings panel)
  dashboard.py              # Flask server + config-management API
  config.json                # default whitelist + goal, copied to ~/.workmeter/config.json on first run
  launchd/                    # optional auto-start-at-login template
```

`classify.py` and `storage.py` have no macOS-specific code, so a
Windows/Linux backend could reuse them.

## Extending to other platforms

`activity_mac.py` only needs to expose these functions to plug into a
new OS:

- `get_frontmost_app() -> str`
- `get_browser_url(app_name: str) -> str`
- `get_idle_seconds() -> float`
- `get_running_apps() -> list[str]`

On **Windows**, `get_frontmost_app` can use `pywin32`
(`GetForegroundWindow` + `GetWindowText`/process name), and browser
URLs are harder — one option is a small browser extension that writes
the current URL to a local file the tracker reads. The menu bar icon
would need a Windows equivalent (e.g. `pystray`) instead of `rumps`.

On **Linux (X11)**, `xdotool getactivewindow getwindowname` covers the
app/title; Wayland compositors vary and generally need a
compositor-specific approach.

Contributions for either welcome.

## License

MIT — see `LICENSE`.
