import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    property string title: ""
    property var headers: []
    property var keys: []
    property var widths: []
    property var rows: []
    property int indexWidth: 28
    property var columnWidths: []
    property int sortColumn: -1
    property bool sortAscending: true
    property int selectedRow: -1
    property int selectedColumn: -1
    property string selectedText: ""
    spacing: 8

    onWidthsChanged: recalculateColumnWidths()
    Component.onCompleted: recalculateColumnWidths()

    function recalculateColumnWidths() {
        if (typeof tableFrame === "undefined") {
            return
        }

        var total = 0
        for (var i = 0; i < widths.length; i += 1) {
            total += Number(widths[i])
        }

        var nextWidths = []
        var used = 0
        var available = Math.max(0, tableFrame.width - indexWidth)

        for (var columnIndex = 0; columnIndex < widths.length; columnIndex += 1) {
            if (total <= 0) {
                nextWidths.push(0)
            } else if (columnIndex === widths.length - 1) {
                nextWidths.push(Math.max(0, available - used))
            } else {
                var calculatedWidth = Math.max(0, Math.floor(available * Number(widths[columnIndex]) / total))
                nextWidths.push(calculatedWidth)
                used += calculatedWidth
            }
        }

        columnWidths = nextWidths
    }

    function columnPixelWidth(columnIndex) {
        if (columnIndex >= columnWidths.length) {
            return 0
        }
        return columnWidths[columnIndex]
    }

    function comparableValue(row, columnIndex) {
        var key = keys[columnIndex] || ""
        if (!row || key.length === 0 || row[key] === undefined) {
            return ""
        }

        var text = String(row[key])
        var numeric = Number(text.replace(",", "."))
        return Number.isNaN(numeric) ? text.toLocaleLowerCase() : numeric
    }

    function sortedRows() {
        var nextRows = rows ? rows.slice(0) : []
        if (sortColumn < 0) {
            return nextRows
        }

        nextRows.sort(function(left, right) {
            var leftValue = comparableValue(left, sortColumn)
            var rightValue = comparableValue(right, sortColumn)
            if (leftValue < rightValue) {
                return sortAscending ? -1 : 1
            }
            if (leftValue > rightValue) {
                return sortAscending ? 1 : -1
            }
            return 0
        })
        return nextRows
    }

    function toggleSort(columnIndex) {
        if (sortColumn === columnIndex) {
            sortAscending = !sortAscending
        } else {
            sortColumn = columnIndex
            sortAscending = true
        }
        selectedRow = -1
        selectedColumn = -1
        selectedText = ""
    }

    function copySelection() {
        if (selectedText.length > 0) {
            tables.copyText(selectedText)
        }
    }

    Button {
        text: parent.title
        Layout.fillWidth: true
        Layout.preferredHeight: 28
    }

    Rectangle {
        id: tableFrame
        Layout.fillWidth: true
        Layout.fillHeight: true
        color: Theme.colors.tableBg
        border.color: Theme.colors.tableBorder
        onWidthChanged: panel.recalculateColumnWidths()

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            Row {
                Layout.fillWidth: true
                height: 32

                Rectangle {
                    width: panel.indexWidth
                    height: parent.height
                    color: Theme.colors.tableHeaderBg
                    border.color: Theme.colors.tableHeaderBorder
                }

                Repeater {
                    model: headers.length
                    Rectangle {
                        property int columnIndex: index
                        width: panel.columnPixelWidth(index)
                        height: 32
                        color: Theme.colors.tableHeaderBg
                        border.color: Theme.colors.tableHeaderBorder

                        Text {
                            anchors.fill: parent
                            anchors.leftMargin: 4
                            anchors.rightMargin: 4
                            text: headers[index] + (panel.sortColumn === index ? (panel.sortAscending ? " ^" : " v") : "")
                            color: Theme.colors.text
                            font.pixelSize: 10
                            minimumPixelSize: 8
                            fontSizeMode: Text.HorizontalFit
                            font.bold: true
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideNone
                            clip: true
                        }

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: panel.toggleSort(parent.columnIndex)
                        }
                    }
                }
            }

            ListView {
                id: listView
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: panel.sortedRows()
                focus: true

                Shortcut {
                    sequences: [StandardKey.Copy]
                    onActivated: panel.copySelection()
                }

                delegate: Row {
                    id: rowDelegate
                    required property int index
                    required property var modelData
                    width: ListView.view.width
                    height: 28

                    Rectangle {
                        width: panel.indexWidth
                        height: 28
                        color: Theme.colors.tableHeaderBg
                        border.color: Theme.colors.tableHeaderBorder

                        Text {
                            anchors.centerIn: parent
                            text: index + 1
                            color: Theme.colors.text
                            font.pixelSize: 10
                            font.bold: true
                        }
                    }

                    Repeater {
                        model: headers.length
                        Rectangle {
                            property int columnIndex: index
                            property string columnKey: keys[columnIndex] || ""
                            property string cellText: rowDelegate.modelData && columnKey.length > 0
                                && rowDelegate.modelData[columnKey] !== undefined
                                ? String(rowDelegate.modelData[columnKey])
                                : ""
                            width: panel.columnPixelWidth(columnIndex)
                            height: 28
                            color: panel.selectedRow === rowDelegate.index && panel.selectedColumn === columnIndex
                                ? Theme.colors.activeBg
                                : (rowDelegate.index % 2 === 0) ? Theme.colors.rowEven : Theme.colors.rowOdd

                            Text {
                                anchors.fill: parent
                                anchors.leftMargin: 6
                                anchors.rightMargin: 4
                                verticalAlignment: Text.AlignVCenter
                                text: parent.cellText
                                color: panel.selectedRow === rowDelegate.index && panel.selectedColumn === parent.columnIndex
                                    ? Theme.colors.activeText
                                    : Theme.colors.text
                                font.pixelSize: 12
                                minimumPixelSize: 9
                                fontSizeMode: Text.HorizontalFit
                                elide: Text.ElideNone
                                clip: true
                            }

                            MouseArea {
                                anchors.fill: parent
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                onClicked: {
                                    panel.selectedRow = rowDelegate.index
                                    panel.selectedColumn = parent.columnIndex
                                    panel.selectedText = parent.cellText
                                    listView.forceActiveFocus()
                                    if (mouse.button === Qt.RightButton) {
                                        panel.copySelection()
                                    }
                                }
                                onDoubleClicked: panel.copySelection()
                            }
                        }
                    }
                }

                ScrollBar.vertical: ScrollBar {
                    policy: ScrollBar.AlwaysOn
                    width: 8
                    contentItem: Rectangle {
                        implicitWidth: 6
                        radius: 3
                        color: listView.contentHeight > listView.height + 1 ? Theme.colors.scrollbar : Theme.colors.tableBg
                    }
                    background: Rectangle {
                        color: Theme.colors.tableBg
                    }
                }
            }
        }
    }
}
