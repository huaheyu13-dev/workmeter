"""
Resolves paths for config/static files in a way that works both:
  - in dev mode (running `python3 app.py` from the project folder), and
  - inside a packaged .app built with py2app (see setup.py)

The *editable* config always lives at ~/.workmeter/config.json, in the
user's home directory -- never inside the app bundle itself, since
writing into a packaged .app is fragile (permissions, code signing).
On first run, it's seeded from the bundled default config.json.
"""

import os
import shutil

USER_DIR = os.path.expanduser("~/.workmeter")
USER_CONFIG_PATH = os.path.join(USER_DIR, "config.json")


def _bundle_base():
    """
    Directory containing bundled resources: the project root in dev
    mode, or Contents/Resources inside a py2app .app bundle (py2app
    sets the RESOURCEPATH env var at launch).
    """
    if "RESOURCEPATH" in os.environ:
        return os.environ["RESOURCEPATH"]
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_config_path():
    return os.path.join(_bundle_base(), "config.json")


def static_dir():
    return os.path.join(_bundle_base(), "static")


def ensure_user_config():
    """
    Make sure ~/.workmeter/config.json exists, seeding it from the
    bundled default the first time this runs. Returns its path.
    """
    os.makedirs(USER_DIR, exist_ok=True)
    if not os.path.exists(USER_CONFIG_PATH):
        shutil.copy(default_config_path(), USER_CONFIG_PATH)
    return USER_CONFIG_PATH
