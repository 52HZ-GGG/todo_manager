import json
import os
import tempfile

from todo.data import load_json, save_json, get_rank
from todo.i18n import get_translator, get_quadrant_key
from todo.constants import DEFAULT_CATEGORIES, FONT_SIZE_MAP, RANK_THRESHOLDS
from todo.settings import register_section, get_sections, _settings_sections


# ── data.py: load_json / save_json ──

def test_save_and_load_json():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        path = f.name
    try:
        save_json(path, {"key": "value", "num": 42})
        result = load_json(path, {})
        assert result == {"key": "value", "num": 42}
    finally:
        os.unlink(path)


def test_load_json_missing_file():
    result = load_json("/tmp/nonexistent_12345.json", {"default": True})
    assert result == {"default": True}


def test_save_json_unicode():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        path = f.name
    try:
        save_json(path, {"title": "待办事项"})
        result = load_json(path, {})
        assert result["title"] == "待办事项"
    finally:
        os.unlink(path)


# ── data.py: get_rank ──

def test_get_rank_newcomer():
    assert get_rank(0) == "rank_newcomer"


def test_get_rank_beginner():
    assert get_rank(10) == "rank_beginner"


def test_get_rank_achiever():
    assert get_rank(30) == "rank_achiever"


def test_get_rank_time_manager():
    assert get_rank(60) == "rank_time_manager"


def test_get_rank_guardian():
    assert get_rank(100) == "rank_guardian"


def test_get_rank_legend():
    assert get_rank(150) == "rank_legend"


def test_get_rank_king():
    assert get_rank(250) == "rank_king"


def test_get_rank_between_thresholds():
    assert get_rank(5) == "rank_newcomer"
    assert get_rank(50) == "rank_achiever"
    assert get_rank(200) == "rank_legend"


def test_get_rank_negative():
    assert get_rank(-10) == "rank_newcomer"


# ── i18n.py: get_translator ──

def test_translator_en():
    t = get_translator("en")
    assert t("app_title") == "Todo App"
    assert t("add") == "Add"


def test_translator_zh():
    t = get_translator("zh")
    assert t("app_title") == "待办事项"
    assert t("add") == "添加"


def test_translator_unknown_lang_fallback():
    t = get_translator("fr")
    assert t("app_title") == "Todo App"


def test_translator_missing_key():
    t = get_translator("en")
    assert t("nonexistent_key_xyz") == "nonexistent_key_xyz"


# ── i18n.py: get_quadrant_key ──

def test_quadrant_q1():
    assert get_quadrant_key(True, True) == "q1_label"


def test_quadrant_q2():
    assert get_quadrant_key(True, False) == "q2_label"


def test_quadrant_q3():
    assert get_quadrant_key(False, True) == "q3_label"


def test_quadrant_q4():
    assert get_quadrant_key(False, False) == "q4_label"


# ── constants.py ──

def test_default_categories():
    assert len(DEFAULT_CATEGORIES) == 4
    assert "Work" in DEFAULT_CATEGORIES


def test_font_size_map():
    assert FONT_SIZE_MAP["small"] < FONT_SIZE_MAP["medium"] < FONT_SIZE_MAP["large"]


def test_rank_thresholds_ascending():
    thresholds = [t[0] for t in RANK_THRESHOLDS]
    assert thresholds == sorted(thresholds)


# ── settings.py ──

def test_register_and_get_sections():
    original_count = len(_settings_sections)

    class DummySection:
        def get_defaults(self):
            return {"test_key": "test_val"}

    section = DummySection()
    register_section(section)
    try:
        sections = get_sections()
        assert len(sections) == original_count + 1
        assert sections[-1] is section
    finally:
        _settings_sections.pop()


def test_get_sections_returns_copy():
    sections = get_sections()
    sections.clear()
    assert len(get_sections()) > 0
