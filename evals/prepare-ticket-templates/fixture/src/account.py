"""Account page settings."""
SETTINGS = ["name", "email", "legacy_theme", "language"]


def account_page(user):
    return {key: user.settings.get(key) for key in SETTINGS}
