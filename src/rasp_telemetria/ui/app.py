"""Qt application setup: loads the QML main window (ADR-0002)."""

from pathlib import Path

from PySide6.QtQml import QQmlApplicationEngine

QML_DIR = Path(__file__).parent / "qml"
MAIN_QML = QML_DIR / "Main.qml"


def load_main_window(engine: QQmlApplicationEngine, *, fullscreen: bool) -> None:
    """Load ``Main.qml`` into ``engine``; raise if it fails to load."""
    engine.setInitialProperties({"startFullScreen": fullscreen})
    engine.load(MAIN_QML)
    if not engine.rootObjects():
        raise RuntimeError(f"Failed to load {MAIN_QML}")
