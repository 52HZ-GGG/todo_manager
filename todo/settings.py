_settings_sections = []


def register_section(section):
    """Register a settings section. Call at module import time."""
    _settings_sections.append(section)


def get_sections():
    """Return all registered sections, in registration order."""
    return list(_settings_sections)
