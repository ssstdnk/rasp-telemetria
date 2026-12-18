pragma Singleton
import QtQuick

// Design tokens for the touchscreen. Every screen reads these; never hard-code colors or sizes.
QtObject {
    readonly property color background: "#101214"
    readonly property color surface: "#1c1f23"
    readonly property color text: "#f2f2f2"
    readonly property color textMuted: "#9aa0a6"
    readonly property color accent: "#2ecc71"
    readonly property color danger: "#e74c3c"

    readonly property int fontBody: 24
    readonly property int fontTitle: 36
    readonly property int fontStopwatch: 120

    // Minimum touch target: large enough for gloved fingers.
    readonly property int touchTarget: 72
    readonly property int spacing: 16
}
