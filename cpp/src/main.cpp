#include "AppBackend.h"
#include "TableProvider.h"

#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include <QtGlobal>

namespace
{

QString cppStandardLabel()
{
#if __cplusplus >= 202002L
    return QStringLiteral("C++20");
#else
    return QStringLiteral("C++");
#endif
}

QString buildToolsLabel()
{
    return QStringLiteral("CMake, Ninja/CTest, macdeployqt/windeployqt");
}

} // namespace

int main(int argc, char* argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setOrganizationName(QStringLiteral("NMR5"));
    QGuiApplication::setApplicationName(QStringLiteral("NMR5 RTU"));
    QGuiApplication::setApplicationDisplayName(QStringLiteral("NMR5 RTU"));
    QGuiApplication::setApplicationVersion(QStringLiteral("0.2.0"));
    QQuickStyle::setStyle(QStringLiteral("Fusion"));

    AppBackend backend;
    TableProvider tables;
    QQmlApplicationEngine engine;
    auto context = engine.rootContext();
    context->setContextProperty(QStringLiteral("backend"), &backend);
    context->setContextProperty(QStringLiteral("tables"), &tables);
    context->setContextProperty(QStringLiteral("aboutAuthor"), QStringLiteral("Mauricio Menon"));
    context->setContextProperty(QStringLiteral("aboutAppVersion"), QGuiApplication::applicationVersion());
    context->setContextProperty(QStringLiteral("aboutQtVersion"), QStringLiteral(QT_VERSION_STR));
    context->setContextProperty(QStringLiteral("aboutCppStandard"), cppStandardLabel());
    context->setContextProperty(QStringLiteral("aboutBuildTools"), buildToolsLabel());
    engine.loadFromModule(QStringLiteral("NMR5"), QStringLiteral("Main"));

    if (engine.rootObjects().isEmpty()) {
        return 1;
    }
    return app.exec();
}
