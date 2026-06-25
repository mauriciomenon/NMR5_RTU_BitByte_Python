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
#elif __cplusplus >= 201703L
    return QStringLiteral("C++17");
#else
    return QStringLiteral("C++");
#endif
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

    AppBackend backend;
    TableProvider tables;
    QQmlApplicationEngine engine;
    auto context = engine.rootContext();
    context->setContextProperty(QStringLiteral("backend"), &backend);
    context->setContextProperty(QStringLiteral("tables"), &tables);
    context->setContextProperty(QStringLiteral("aboutAuthor"), QStringLiteral("Menon"));
    context->setContextProperty(QStringLiteral("aboutAppVersion"), QGuiApplication::applicationVersion());
    context->setContextProperty(QStringLiteral("aboutQtVersion"), QStringLiteral(QT_VERSION_STR));
    context->setContextProperty(QStringLiteral("aboutCppStandard"), cppStandardLabel());
    engine.loadFromModule(QStringLiteral("NMR5"), QStringLiteral("Main"));

    if (engine.rootObjects().isEmpty()) {
        return 1;
    }
    return app.exec();
}
