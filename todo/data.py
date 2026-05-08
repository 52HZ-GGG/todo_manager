import json
import os

from .constants import TODOS_FILE, CATEGORIES_FILE, SETTINGS_FILE, SCORE_FILE, DEFAULT_CATEGORIES, RANK_THRESHOLDS


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_todos():
    todos = load_json(TODOS_FILE, [])
    for td in todos:
        td.setdefault("important", True)
        td.setdefault("urgent", True)
    return todos


def save_todos(todos):
    save_json(TODOS_FILE, todos)


def load_categories():
    cats = load_json(CATEGORIES_FILE, None)
    if cats is None:
        cats = list(DEFAULT_CATEGORIES)
        save_json(CATEGORIES_FILE, cats)
    return cats


def save_categories(cats):
    save_json(CATEGORIES_FILE, cats)


def load_settings():
    from .settings import get_sections
    saved = load_json(SETTINGS_FILE, {})
    for section in get_sections():
        for k, v in section.get_defaults().items():
            if k not in saved:
                saved[k] = v
    return saved


def save_settings(settings):
    save_json(SETTINGS_FILE, settings)


def load_score():
    data = load_json(SCORE_FILE, {"score": 0, "penalized_ids": []})
    data.setdefault("score", 0)
    data.setdefault("penalized_ids", [])
    return data


def save_score(data):
    save_json(SCORE_FILE, data)


def get_rank(score):
    rank_key = RANK_THRESHOLDS[0][1]
    for threshold, key in RANK_THRESHOLDS:
        if score >= threshold:
            rank_key = key
        else:
            break
    return rank_key
