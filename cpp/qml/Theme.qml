pragma Singleton

import QtQuick

QtObject {
    id: theme

    property string currentName: "gruvbox"
    property var colors: gruvbox

    readonly property var dark: ({
        window: "#202224",
        text: "#f1f3f5",
        labelText: "#e1e5e9",
        mutedText: "#9aa3ab",
        resultText: "#dce3e8",
        summaryText: "#b8c0c7",
        warning: "#ffb454",
        inputBg: "#151719",
        inputBorder: "#d5d8db",
        readOnlyBg: "#17191b",
        readOnlyBorder: "#2f353a",
        sectionBg: "#2b2e31",
        labelBg: "#1b1e20",
        tableBg: "#151719",
        tableBorder: "#343a40",
        tableHeaderBg: "#2f3438",
        tableHeaderBorder: "#4c535a",
        rowEven: "#151719",
        rowOdd: "#1b1e20",
        scrollbar: "#6f7a84",
        buttonBg: "#2f3438",
        accent: "#7aa2f7",
        activeBg: "#28435f",
        activeText: "#d7eaff"
    })

    readonly property var light: ({
        window: "#f3f5f7",
        text: "#1f2933",
        labelText: "#26323f",
        mutedText: "#5b6673",
        resultText: "#1f2933",
        summaryText: "#2f3b47",
        warning: "#b45309",
        inputBg: "#ffffff",
        inputBorder: "#64748b",
        readOnlyBg: "#eef2f6",
        readOnlyBorder: "#a7b0ba",
        sectionBg: "#e4e8ed",
        labelBg: "#d8dee6",
        tableBg: "#ffffff",
        tableBorder: "#a7b0ba",
        tableHeaderBg: "#dce3ea",
        tableHeaderBorder: "#8792a0",
        rowEven: "#ffffff",
        rowOdd: "#f0f4f8",
        scrollbar: "#697586",
        buttonBg: "#dce3ea",
        accent: "#2563eb",
        activeBg: "#dbeafe",
        activeText: "#1d4ed8"
    })

    readonly property var gray: ({
        window: "#d8dde2",
        text: "#20252b",
        labelText: "#252b32",
        mutedText: "#59636e",
        resultText: "#20252b",
        summaryText: "#303942",
        warning: "#9a4f00",
        inputBg: "#f1f3f5",
        inputBorder: "#66727e",
        readOnlyBg: "#e7ebef",
        readOnlyBorder: "#9aa4ae",
        sectionBg: "#cbd2d9",
        labelBg: "#bcc5ce",
        tableBg: "#f1f3f5",
        tableBorder: "#98a3ad",
        tableHeaderBg: "#c2cad3",
        tableHeaderBorder: "#828d98",
        rowEven: "#f1f3f5",
        rowOdd: "#e6ebf0",
        scrollbar: "#6f7b86",
        buttonBg: "#c2cad3",
        accent: "#4b6f8f",
        activeBg: "#cbd5df",
        activeText: "#26445f"
    })

    readonly property var blue: ({
        window: "#dcecff",
        text: "#102033",
        labelText: "#102a43",
        mutedText: "#526b85",
        resultText: "#102033",
        summaryText: "#19344f",
        warning: "#a65300",
        inputBg: "#f7fbff",
        inputBorder: "#4b6f93",
        readOnlyBg: "#e8f3ff",
        readOnlyBorder: "#8aa8c7",
        sectionBg: "#c8def5",
        labelBg: "#b7d2ec",
        tableBg: "#f7fbff",
        tableBorder: "#87a6c7",
        tableHeaderBg: "#b9d5f0",
        tableHeaderBorder: "#6e91b5",
        rowEven: "#f7fbff",
        rowOdd: "#eaf4ff",
        scrollbar: "#5f82a6",
        buttonBg: "#b9d5f0",
        accent: "#1d64b7",
        activeBg: "#b9d5f0",
        activeText: "#0f3f73"
    })

    readonly property var gruvbox: ({
        window: "#282828",
        text: "#fbf1c7",
        labelText: "#ebdbb2",
        mutedText: "#a89984",
        resultText: "#fbf1c7",
        summaryText: "#d5c4a1",
        warning: "#fabd2f",
        inputBg: "#1d2021",
        inputBorder: "#d5c4a1",
        readOnlyBg: "#1d2021",
        readOnlyBorder: "#665c54",
        sectionBg: "#32302f",
        labelBg: "#1d2021",
        tableBg: "#1d2021",
        tableBorder: "#504945",
        tableHeaderBg: "#3c3836",
        tableHeaderBorder: "#665c54",
        rowEven: "#1d2021",
        rowOdd: "#282828",
        scrollbar: "#928374",
        buttonBg: "#3c3836",
        accent: "#fe8019",
        activeBg: "#3c3836",
        activeText: "#fabd2f"
    })

    readonly property var dracula: ({
        window: "#282a36",
        text: "#f8f8f2",
        labelText: "#f8f8f2",
        mutedText: "#bfbfbf",
        resultText: "#f8f8f2",
        summaryText: "#d7d7e0",
        warning: "#ffb86c",
        inputBg: "#191a21",
        inputBorder: "#f8f8f2",
        readOnlyBg: "#21222c",
        readOnlyBorder: "#44475a",
        sectionBg: "#343746",
        labelBg: "#21222c",
        tableBg: "#191a21",
        tableBorder: "#44475a",
        tableHeaderBg: "#343746",
        tableHeaderBorder: "#6272a4",
        rowEven: "#191a21",
        rowOdd: "#21222c",
        scrollbar: "#6272a4",
        buttonBg: "#343746",
        accent: "#bd93f9",
        activeBg: "#44475a",
        activeText: "#f1fa8c"
    })

    function setTheme(name) {
        if (name === "light") {
            colors = light
            currentName = name
            return
        }
        if (name === "gray") {
            colors = gray
            currentName = name
            return
        }
        if (name === "blue") {
            colors = blue
            currentName = name
            return
        }
        if (name === "gruvbox") {
            colors = gruvbox
            currentName = name
            return
        }
        if (name === "dracula") {
            colors = dracula
            currentName = name
            return
        }
        colors = dark
        currentName = "dark"
    }
}
