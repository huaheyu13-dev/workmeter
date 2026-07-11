"""
Decides whether the current frontmost app/URL counts as "tracked work time",
and what label to log it under (e.g. 'Microsoft Excel', 'linkedin.com').

Kept separate from activity_mac.py so it's easy to unit test without a Mac,
and so a Windows/Linux backend could plug in later with the same interface.
"""


def classify(app_name, get_browser_url_fn, get_domain_fn, config):
    """
    app_name: frontmost app name, e.g. "Microsoft Excel" or "Google Chrome"
    get_browser_url_fn: callable(app_name) -> url string ('' if unavailable)
    get_domain_fn: callable(url) -> domain string
    config: dict with tracked_apps / tracked_domains / browser_apps

    Returns a label string to log time under, or None if this moment
    shouldn't be counted.
    """
    if not app_name:
        return None

    tracked_apps = config.get("tracked_apps", [])
    tracked_domains = config.get("tracked_domains", [])
    browser_apps = config.get("browser_apps", [])

    if app_name in browser_apps:
        url = get_browser_url_fn(app_name)
        domain = get_domain_fn(url)
        if not domain:
            return None
        for tracked in tracked_domains:
            if tracked in domain:
                return tracked
        return None

    if app_name in tracked_apps:
        return app_name

    return None
