"""User interface strings use English source text and external locale catalogs."""
import json
import sys
import re
from pathlib import Path
from PySide6.QtCore import QLocale, QLibraryInfo, QTranslator
from PySide6.QtWidgets import QApplication

ROOT = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]
CHINESE = json.loads((ROOT / "resources/locales/zh-CN.json").read_text(encoding="utf-8"))
language = "en"
qt_translator = None


def set_language(code):
    global language, qt_translator
    language = code if code in ("zh-CN", "en") else "en"
    app = QApplication.instance()
    if app is not None:
        if qt_translator is not None:
            app.removeTranslator(qt_translator)
        qt_translator = QTranslator()
        if language == "zh-CN" and qt_translator.load("qtbase_zh_CN", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(qt_translator)
    QLocale.setDefault(QLocale(language))


def tr(text, *values):
    translated = CHINESE.get(text, text) if language == "zh-CN" else text
    return translated.format(*values) if values else translated


def shard_key(filename, count):
    # Versions before 0.2 persisted this display name as the database key.
    return CHINESE["{0} ({1} parts)"].format(filename, count)


def display_version(value):
    template = CHINESE["{0} ({1} parts)"]
    pattern = re.escape(template).replace(re.escape("{0}"), r"(.+)").replace(re.escape("{1}"), r"([0-9]+)")
    match = re.fullmatch(pattern, value)
    return tr("{0} ({1} parts)", *match.groups()) if match else value
