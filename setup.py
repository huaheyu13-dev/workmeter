"""
py2app build script -- produces a standalone Work Meter.app that can
be double-clicked, no terminal required.

Install the build tool first (only needed once):
    pip install py2app

Then build. Two modes:

  Alias mode (recommended first -- fast, good for testing):
      python3 setup.py py2app -A
    This creates dist/Work Meter.app as a thin wrapper that runs your
    actual source files in place. Fast to build, easy to iterate on,
    but the project folder must stay where it is for the app to work.

  Standalone mode (slower, produces a self-contained bundle you can
  move to /Applications or share with someone else who has no Python
  set up... though they'll still need to grant the same macOS
  permissions on first run):
      python3 setup.py py2app

After building, if macOS refuses to open it ("app is damaged" /
Gatekeeper warning -- expected for an unsigned, un-notarized app),
clear the quarantine flag:
    xattr -cr "dist/Work Meter.app"
"""

from setuptools import setup

APP = ["app.py"]

DATA_FILES = [
    ("static", ["static/index.html"]),
    (".", ["config.json"]),
]

OPTIONS = {
    "argv_emulation": False,
    # Build for the native arm64 architecture only, instead of a
    # universal2 (arm64 + x86_64) bundle. rumps/pyobjc's compiled
    # extension appears to only be available for arm64 in this
    # environment, and py2app was silently dropping it when trying to
    # assemble a universal2 bundle it couldn't fully build.
    "arch": "arm64",
    # Bundle the entire venv site-packages directory wholesale, instead
    # of relying on py2app's static import scanner to correctly guess
    # every dependency (it kept missing rumps, markupsafe, itsdangerous,
    # click, werkzeug, blinker, flask one at a time). This is slower and
    # produces a bigger bundle, but is far more reliable.
    "site_packages": True,
    "packages": [
        "tracker",
    ],
    "includes": [
        "rumps",
        "objc",
        "Foundation",
        "AppKit",
        "flask",
    ],
    "plist": {
        "CFBundleName": "Work Meter",
        "CFBundleDisplayName": "Work Meter",
        "CFBundleShortVersionString": "0.1.0",
        "CFBundleIdentifier": "com.workmeter.app",
        "NSHumanReadableCopyright": "MIT License",
        # Menu-bar-only app: hides the Dock icon and app switcher entry.
        "LSUIElement": True,
    },
}

setup(
    app=APP,
    name="Work Meter",
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
