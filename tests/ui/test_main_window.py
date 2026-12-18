"""The QML main window loads (offscreen) with the Theme singleton resolved."""

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from rasp_telemetria.ui.app import load_main_window


def test_main_window_loads(qt_app: QGuiApplication) -> None:
    engine = QQmlApplicationEngine()
    warnings: list[str] = []
    engine.warnings.connect(lambda errors: warnings.extend(e.toString() for e in errors))

    load_main_window(engine, fullscreen=False)

    root = engine.rootObjects()[0]
    assert root.property("title") == "rasp-telemetria"
    assert warnings == []
    engine.deleteLater()
