#include "AppBackend.h"
#include "TableProvider.h"

#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include <QProcess>

namespace
{

QString readVersionFromCommand(const QString& program, const QStringList& args, const QString& fallback)
{
    QProcess process;
    process.start(program, args);
    if (!process.waitForFinished(1200)) {
        process.kill();
        return fallback;
    }
    if (process.exitCode() != 0) {
        return fallback;
    }

    QString output = QString::fromLocal8Bit(process.readAllStandardOutput()).trimmed();
    if (output.isEmpty()) {
        output = QString::fromLocal8Bit(process.readAllStandardError()).trimmed();
    }
    if (output.isEmpty()) {
        return fallback;
    }
    return output;
}

QString normalizePythonVersion(const QString& output)
{
    if (output.startsWith("Python ")) {
        return output.mid(7);
    }
    return output;
}

QString detectPyQtVersion()
{
    const QString fallback = QStringLiteral("Nao encontrado");
    QString version = readVersionFromCommand(QStringLiteral("python3"),
                                            QStringList{
                                                QStringLiteral("-c"),
                                                QStringLiteral("from PyQt6.QtCore import PYQT_VERSION_STR; print(PYQT_VERSION_STR)")
                                            },
                                            fallback);
    if (version != fallback) {
        return version;
    }
    return readVersionFromCommand(QStringLiteral("python"),
                                 QStringList{
                                     QStringLiteral("-c"),
                                     QStringLiteral("from PyQt6.QtCore import PYQT_VERSION_STR; print(PYQT_VERSION_STR)")
                                 },
                                 fallback);
}

} // namespace

int main(int argc, char* argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setOrganizationName(QStringLiteral("NMR5"));
    QGuiApplication::setApplicationName(QStringLiteral("NMR5"));
    QGuiApplication::setApplicationDisplayName(QStringLiteral("NMR5 Qt/QML"));
    QGuiApplication::setApplicationVersion(QStringLiteral("0.1.0"));
    QQuickStyle::setStyle(QStringLiteral("Fusion"));

    const QString uvVersion = readVersionFromCommand(QStringLiteral("uv"),
                                                   {QStringLiteral("--version")},
                                                   QStringLiteral("Nao encontrado"));
    const QString pythonVersion = normalizePythonVersion(
        readVersionFromCommand(QStringLiteral("python3"),
                               {QStringLiteral("--version")},
                               readVersionFromCommand(QStringLiteral("python"),
                                                     {QStringLiteral("--version")},
                                                     QStringLiteral("Nao encontrado"))
        )
    );
    const QString pyqtVersion = detectPyQtVersion();

    AppBackend backend;
    TableProvider tables;
    QQmlApplicationEngine engine;
    auto context = engine.rootContext();
    context->setContextProperty(QStringLiteral("backend"), &backend);
    context->setContextProperty(QStringLiteral("tables"), &tables);
    context->setContextProperty(QStringLiteral("aboutAuthor"), QStringLiteral("Menon"));
    context->setContextProperty(QStringLiteral("aboutAppVersion"), QGuiApplication::applicationVersion());
    context->setContextProperty(QStringLiteral("aboutToolUvVersion"), uvVersion);
    context->setContextProperty(QStringLiteral("aboutPythonVersion"), pythonVersion);
    context->setContextProperty(QStringLiteral("aboutPyQtVersion"), pyqtVersion);
    engine.loadFromModule(QStringLiteral("NMR5"), QStringLiteral("Main"));

    if (engine.rootObjects().isEmpty()) {
        return 1;
    }
    return app.exec();
}
