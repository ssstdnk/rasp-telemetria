import QtQuick
import QtQuick.Controls

ApplicationWindow {
    id: window

    property bool startFullScreen: false

    width: 800
    height: 480
    visible: true
    visibility: startFullScreen ? Window.FullScreen : Window.Windowed
    title: "rasp-telemetria"
    color: Theme.background

    Label {
        anchors.centerIn: parent
        text: "rasp-telemetria"
        color: Theme.textMuted
        font.pixelSize: Theme.fontTitle
    }
}
