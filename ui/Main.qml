import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    width: 1120
    height: 720
    minimumWidth: 920
    minimumHeight: 620
    visible: true
    title: "FlashTudy"
    color: "#f5f5f7"

    property int page: 0
    property int editingId: 0
    property bool editing: false
    property var editingCard: ({})

    QtObject {
        id: theme
        property color bg: "#f5f5f7"
        property color sidebar: "#ececf0"
        property color surface: "#ffffff"
        property color surfaceSoft: "#f8f8fa"
        property color border: "#d9d9df"
        property color text: "#1d1d1f"
        property color muted: "#6e6e73"
        property color accent: "#0a84ff"
        property color accentSoft: "#e8f2ff"
        property color green: "#30d158"
        property color greenSoft: "#eaf8ee"
        property color orange: "#ff9f0a"
        property color orangeSoft: "#fff4df"
        property color red: "#ff453a"
    }

    FontLoader {
        id: systemFont
        source: ""
    }

    Connections {
        target: backend
        function onToastRequested(message, tone) {
            toast.message = message
            toast.tone = tone
            toast.open()
        }
    }

    component PlainButton: Button {
        id: control
        property color fill: theme.surfaceSoft
        property color hoverFill: theme.border
        property color labelColor: theme.text
        implicitHeight: 34
        padding: 12
        font.pixelSize: 13
        font.weight: Font.DemiBold
        background: Rectangle {
            radius: 8
            color: control.down ? Qt.darker(control.fill, 1.08) : control.hovered ? control.hoverFill : control.fill
            border.color: control.fill === theme.surfaceSoft ? theme.border : "transparent"
        }
        contentItem: Text {
            text: control.text
            color: control.labelColor
            font: control.font
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }

    component NavItem: Button {
        id: control
        property bool selected: false
        implicitHeight: 38
        Layout.fillWidth: true
        padding: 10
        font.pixelSize: 14
        font.weight: selected ? Font.DemiBold : Font.Medium
        background: Rectangle {
            radius: 8
            color: control.selected ? "#ffffff" : control.hovered ? "#f7f7f9" : "transparent"
            border.color: control.selected ? "#d6d6dc" : "transparent"
        }
        contentItem: Text {
            text: control.text
            color: control.selected ? theme.text : theme.muted
            font: control.font
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }

    component Metric: Rectangle {
        property string label
        property string value
        Layout.fillWidth: true
        height: 72
        radius: 8
        color: theme.surface
        border.color: theme.border
        Column {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 6
            Text {
                text: label
                color: theme.muted
                font.pixelSize: 12
            }
            Text {
                text: value
                color: theme.text
                font.pixelSize: 22
                font.weight: Font.DemiBold
            }
        }
    }

    component CardShell: Rectangle {
        radius: 8
        color: theme.surface
        border.color: theme.border
    }

    component FieldLabel: Text {
        color: theme.muted
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }

    component TextAreaBox: TextArea {
        id: area
        wrapMode: TextEdit.Wrap
        selectByMouse: true
        font.pixelSize: 14
        color: theme.text
        placeholderTextColor: "#9a9aa0"
        background: Rectangle {
            radius: 8
            color: theme.surfaceSoft
            border.color: area.activeFocus ? theme.accent : theme.border
        }
        leftPadding: 12
        rightPadding: 12
        topPadding: 10
        bottomPadding: 10
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: 236
            Layout.fillHeight: true
            color: theme.sidebar
            border.color: "#d1d1d6"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 18
                spacing: 18

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Rectangle {
                        Layout.preferredWidth: 32
                        Layout.preferredHeight: 32
                        radius: 8
                        color: theme.accent
                        Text {
                            anchors.centerIn: parent
                            text: "F"
                            color: "white"
                            font.pixelSize: 17
                            font.weight: Font.Bold
                        }
                    }
                    ColumnLayout {
                        spacing: 1
                        Text {
                            text: "FlashTudy"
                            color: theme.text
                            font.pixelSize: 18
                            font.weight: Font.DemiBold
                        }
                        Text {
                            text: "DP-900"
                            color: theme.muted
                            font.pixelSize: 12
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    NavItem {
                        text: "Banco de cartas"
                        selected: root.page === 0
                        onClicked: root.page = 0
                    }
                    NavItem {
                        text: "Sessao de estudo"
                        selected: root.page === 1
                        onClicked: root.page = 1
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 1
                    color: "#d6d6dc"
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Text {
                        text: "Progresso"
                        color: theme.muted
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: "Nivel " + backend.progress.level
                        color: theme.text
                        font.pixelSize: 26
                        font.weight: Font.DemiBold
                    }
                    ProgressBar {
                        id: xpProgress
                        Layout.fillWidth: true
                        value: backend.progress.xp_ratio
                        background: Rectangle {
                            radius: 3
                            color: "#d9d9df"
                        }
                        contentItem: Item {
                            Rectangle {
                                width: parent.width * xpProgress.value
                                height: parent.height
                                radius: 3
                                color: theme.accent
                            }
                        }
                    }
                    Text {
                        text: backend.progress.xp + " / " + backend.progress.xp_needed + " XP"
                        color: theme.muted
                        font.pixelSize: 12
                    }
                }

                Item {
                    Layout.fillHeight: true
                }

                Text {
                    Layout.fillWidth: true
                    text: backend.progress.cards_count + " cartas cadastradas"
                    color: theme.muted
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: root.page

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 28
                    spacing: 18

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "Banco de cartas"
                            color: theme.text
                            font.pixelSize: 28
                            font.weight: Font.DemiBold
                        }
                        Item {
                            Layout.fillWidth: true
                        }
                        PlainButton {
                            text: root.editing ? "Cancelar edicao" : "Nova carta"
                            onClicked: {
                                root.editing = false
                                root.editingId = 0
                                questionInput.text = ""
                                answerInput.text = ""
                                questionInput.forceActiveFocus()
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Metric {
                            label: "Cartas"
                            value: backend.progress.cards_count
                        }
                        Metric {
                            label: "Dominadas"
                            value: backend.progress.mastered_count
                        }
                        Metric {
                            label: "Melhor sequencia"
                            value: backend.progress.best_streak
                        }
                    }

                    CardShell {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 232
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 16
                            spacing: 10
                            FieldLabel {
                                text: root.editing ? "EDITANDO CARTA" : "NOVA CARTA"
                            }
                            TextAreaBox {
                                id: questionInput
                                Layout.fillWidth: true
                                Layout.preferredHeight: 70
                                placeholderText: "Pergunta"
                            }
                            TextAreaBox {
                                id: answerInput
                                Layout.fillWidth: true
                                Layout.preferredHeight: 70
                                placeholderText: "Resposta"
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                PlainButton {
                                    text: root.editing ? "Salvar alteracoes" : "Criar carta"
                                    fill: theme.accent
                                    hoverFill: "#0071e3"
                                    labelColor: "white"
                                    onClicked: {
                                        if (root.editing) {
                                            backend.updateQuestion(root.editingId, questionInput.text, answerInput.text)
                                            root.editing = false
                                            root.editingId = 0
                                        } else {
                                            backend.addQuestion(questionInput.text, answerInput.text)
                                        }
                                        questionInput.text = ""
                                        answerInput.text = ""
                                    }
                                }
                                PlainButton {
                                    text: "Limpar"
                                    onClicked: {
                                        root.editing = false
                                        root.editingId = 0
                                        questionInput.text = ""
                                        answerInput.text = ""
                                    }
                                }
                                Item {
                                    Layout.fillWidth: true
                                }
                            }
                        }
                    }

                    ListView {
                        id: cardsList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 10
                        model: backend.questions
                        ScrollBar.vertical: ScrollBar {}
                        delegate: CardShell {
                            width: cardsList.width - 12
                            height: Math.max(118, contentColumn.implicitHeight + 28)
                            ColumnLayout {
                                id: contentColumn
                                anchors.fill: parent
                                anchors.margins: 14
                                spacing: 8
                                RowLayout {
                                    Layout.fillWidth: true
                                    Rectangle {
                                        radius: 8
                                        color: modelData.mastered ? theme.greenSoft : theme.surfaceSoft
                                        border.color: modelData.mastered ? "#b9e8c4" : theme.border
                                        implicitHeight: 26
                                        implicitWidth: badgeText.implicitWidth + 18
                                        Text {
                                            id: badgeText
                                            anchors.centerIn: parent
                                            text: modelData.mastered ? "Dominada" : "Em estudo"
                                            color: modelData.mastered ? "#187c33" : theme.muted
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                        }
                                    }
                                    Item {
                                        Layout.fillWidth: true
                                    }
                                    PlainButton {
                                        text: "Editar"
                                        onClicked: {
                                            root.editing = true
                                            root.editingId = modelData.id
                                            questionInput.text = modelData.question
                                            answerInput.text = modelData.answer
                                            questionInput.forceActiveFocus()
                                        }
                                    }
                                    PlainButton {
                                        text: "Excluir"
                                        fill: theme.red
                                        hoverFill: "#d9362e"
                                        labelColor: "white"
                                        onClicked: backend.deleteQuestion(modelData.id)
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: modelData.question
                                    color: theme.text
                                    font.pixelSize: 14
                                    font.weight: Font.DemiBold
                                    wrapMode: Text.WordWrap
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: modelData.answer
                                    color: theme.muted
                                    font.pixelSize: 14
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }
                }
            }

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 28
                    spacing: 18

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "Sessao de estudo"
                            color: theme.text
                            font.pixelSize: 28
                            font.weight: Font.DemiBold
                        }
                        Item {
                            Layout.fillWidth: true
                        }
                        PlainButton {
                            text: "Iniciar"
                            fill: theme.accent
                            hoverFill: "#0071e3"
                            labelColor: "white"
                            onClicked: backend.startSession()
                        }
                    }

                    CardShell {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 74
                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 14
                            Text {
                                text: backend.session.active ? "Carta " + backend.session.position + " de " + backend.session.total : "Pronto para estudar"
                                color: theme.text
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                            }
                            ProgressBar {
                                id: sessionProgress
                                Layout.fillWidth: true
                                value: backend.session.ratio
                                background: Rectangle {
                                    radius: 4
                                    color: theme.surfaceSoft
                                    border.color: theme.border
                                }
                                contentItem: Item {
                                    Rectangle {
                                        width: parent.width * sessionProgress.value
                                        height: parent.height
                                        radius: 4
                                        color: theme.accent
                                    }
                                }
                            }
                            Text {
                                text: backend.session.correct + " acertos  " + backend.session.review + " revisar  " + backend.session.streak + " sequencia"
                                color: theme.muted
                                font.pixelSize: 12
                            }
                        }
                    }

                    CardShell {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        color: backend.session.answer_visible ? theme.greenSoft : theme.surface
                        border.color: backend.session.answer_visible ? "#b9e8c4" : theme.border
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 28
                            spacing: 18
                            Rectangle {
                                radius: 8
                                color: backend.session.answer_visible ? "#dff5e5" : theme.accentSoft
                                implicitWidth: badgeStudy.implicitWidth + 20
                                implicitHeight: 28
                                Text {
                                    id: badgeStudy
                                    anchors.centerIn: parent
                                    text: backend.session.active ? backend.session.label : "Flashcard"
                                    color: backend.session.answer_visible ? "#187c33" : theme.accent
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                text: backend.session.active ? backend.session.body : "Clique em Iniciar para abrir uma sessao com suas cartas."
                                color: theme.text
                                font.pixelSize: 24
                                lineHeight: 1.15
                                wrapMode: Text.WordWrap
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        PlainButton {
                            text: "Anterior"
                            onClicked: backend.moveCard(-1)
                        }
                        PlainButton {
                            text: backend.session.answer_visible ? "Ver pergunta" : "Virar carta"
                            fill: theme.accent
                            hoverFill: "#0071e3"
                            labelColor: "white"
                            onClicked: backend.toggleAnswer()
                        }
                        PlainButton {
                            text: "Proxima"
                            onClicked: backend.moveCard(1)
                        }
                        Item {
                            Layout.fillWidth: true
                        }
                        PlainButton {
                            text: "Acertei"
                            fill: theme.green
                            hoverFill: "#28bd4d"
                            labelColor: "#08240f"
                            onClicked: backend.markCorrect()
                        }
                        PlainButton {
                            text: "Revisar"
                            fill: theme.orange
                            hoverFill: "#e88e00"
                            labelColor: "#261600"
                            onClicked: backend.markReview()
                        }
                    }
                }
            }
        }
    }

    Popup {
        id: toast
        property string message: ""
        property string tone: "neutral"
        x: Math.round((root.width - width) / 2)
        y: 22
        width: Math.max(260, toastText.implicitWidth + 36)
        height: 44
        modal: false
        closePolicy: Popup.NoAutoClose
        background: Rectangle {
            radius: 8
            color: toast.tone === "success" ? theme.greenSoft : toast.tone === "warning" ? theme.orangeSoft : theme.surface
            border.color: toast.tone === "success" ? "#b9e8c4" : toast.tone === "warning" ? "#ffd89a" : theme.border
        }
        contentItem: Text {
            id: toastText
            text: toast.message
            color: theme.text
            font.pixelSize: 13
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        onOpened: toastTimer.restart()
        Timer {
            id: toastTimer
            interval: 1600
            onTriggered: toast.close()
        }
    }
}
