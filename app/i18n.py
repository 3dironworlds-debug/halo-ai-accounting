"""Presentation-only localization; never translate record IDs or user-entered data."""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path
from app.config import DATA_DIR

CATALOG = json.loads((Path(__file__).parent / 'translations' / 'en.json').read_text(encoding='utf-8'))
LANG_PATH = DATA_DIR / 'language.json'


def preferred_language() -> str:
    try:
        lang = json.loads(LANG_PATH.read_text(encoding='utf-8')).get('language')
        return lang if lang in ('fa', 'en') else 'fa'
    except (OSError, ValueError, AttributeError):
        return 'fa'


def _resolve_language() -> str:
    for i, arg in enumerate(sys.argv):
        if arg == '--lang' and i + 1 < len(sys.argv) and sys.argv[i + 1] in ('fa', 'en'):
            return sys.argv[i + 1]
    lang = os.getenv('HALO_LANGUAGE')
    return lang if lang in ('fa', 'en') else preferred_language()


_ACTIVE_LANGUAGE = _resolve_language()

def get_language() -> str:
    return _ACTIVE_LANGUAGE

def save_language(lang: str) -> None:
    if lang not in ('fa', 'en'):
        raise ValueError('Unsupported language')
    LANG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = LANG_PATH.with_suffix('.tmp')
    temp.write_text(json.dumps({'language': lang}), encoding='utf-8')
    temp.replace(LANG_PATH)


def tr(text: str) -> str:
    return CATALOG.get(text, text) if get_language() == 'en' else text


def tr_message(message: object) -> str:
    """Translate known diagnostic fragments; preserve unknown diagnostic details."""
    text = str(message)
    if get_language() != 'en':
        return text
    if text in CATALOG:
        return CATALOG[text]
    # Match complete or long diagnostic fragments, not isolated words within data.
    for source in _DIAGNOSTICS:
        text = text.replace(source, CATALOG[source])
    return text


_DIAGNOSTICS = sorted((key for key in CATALOG if (len(key.strip()) >= 8 or key in ('ردیف ', ' بستانکار=', ' پیدا نشد.')) and '<' not in key and '\n' not in key), key=len, reverse=True)


def layout_direction():
    from PySide6.QtCore import Qt
    return Qt.RightToLeft if get_language() == 'fa' else Qt.LeftToRight
