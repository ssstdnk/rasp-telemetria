"""One QGuiApplication per test session (Qt allows only one), offscreen."""

from collections.abc import Iterator

import pytest
from PySide6.QtGui import QGuiApplication


@pytest.fixture(scope="session")
def qt_app() -> Iterator[QGuiApplication]:
    existing = QGuiApplication.instance()
    app = existing if isinstance(existing, QGuiApplication) else QGuiApplication([])
    yield app
