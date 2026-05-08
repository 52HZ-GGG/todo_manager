import os

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODOS_FILE = os.path.join(APP_DIR, "todos.json")
CATEGORIES_FILE = os.path.join(APP_DIR, "categories.json")
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")

DEFAULT_CATEGORIES = ["Work", "Study", "Life", "Other"]
DEFAULT_CATEGORIES_ZH = ["工作", "学习", "生活", "其他"]

FONT_SIZE_MAP = {"small": 9, "medium": 11, "large": 14}
