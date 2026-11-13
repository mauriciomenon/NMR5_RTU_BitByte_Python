#include "TableData.h"

#include <QFile>
#include <QString>
#include <QTextStream>
#include <QVariantMap>

#include <functional>

namespace {

QVariantMap makeRtuRow(
    const QString& utr,
    const QString& som,
    const QString& logic,
    const QString& link,
    const QString& localizacao,
    const QString& unidade,
    const QString& cota,
    const QString& eixo)
{
    const QString text = QStringList{utr, som, logic, link, localizacao, unidade, cota, eixo}
        .join(QStringLiteral(" "))
        .toLower();
    return {
        {QStringLiteral("utr"), utr},
        {QStringLiteral("som"), som},
        {QStringLiteral("logic"), logic},
        {QStringLiteral("link"), link},
        {QStringLiteral("localizacao"), localizacao},
        {QStringLiteral("unidade"), unidade},
        {QStringLiteral("cota"), cota},
        {QStringLiteral("eixo"), eixo},
        {QStringLiteral("text"), text},
    };
}

QVariantMap makeCableRow(
    const QString& cor,
    const QString& pb,
    const QString& par,
    const QString& fio,
    const QString& anilha,
    const QString& corAnilha)
{
    const QString text = QStringList{cor, pb, par, fio, anilha, corAnilha}
        .join(QStringLiteral(" "))
        .toLower();
    return {
        {QStringLiteral("cor"), cor},
        {QStringLiteral("pb"), pb},
        {QStringLiteral("par"), par},
        {QStringLiteral("fio"), fio},
        {QStringLiteral("anilha"), anilha},
        {QStringLiteral("corAnilha"), corAnilha},
        {QStringLiteral("text"), text},
    };
}

QStringList splitCsvLine(const QString& line)
{
    QStringList fields;
    QString field;
    bool quoted = false;
    for (qsizetype i = 0; i < line.size(); ++i) {
        const QChar ch = line.at(i);
        if (ch == QLatin1Char('"')) {
            if (quoted && i + 1 < line.size() && line.at(i + 1) == QLatin1Char('"')) {
                field.append(ch);
                ++i;
            } else {
                quoted = !quoted;
            }
        } else if (ch == QLatin1Char(',') && !quoted) {
            fields.append(field.trimmed());
            field.clear();
        } else {
            field.append(ch);
        }
    }
    fields.append(field.trimmed());
    return fields;
}

bool validateHeader(const QStringList& actual, const QStringList& expected)
{
    if (actual.size() != expected.size()) {
        return false;
    }
    for (qsizetype i = 0; i < actual.size(); ++i) {
        if (actual.at(i) != expected.at(i)) {
            return false;
        }
    }
    return true;
}

QVariantList rowsFromCsv(
    const QString& filePath,
    const QStringList& expectedHeader,
    const std::function<QVariantMap(const QStringList&)>& makeRow,
    QString* error)
{
    QFile file(filePath);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        if (error != nullptr) {
            *error = file.errorString();
        }
        return {};
    }

    QTextStream stream(&file);
    if (stream.atEnd()) {
        if (error != nullptr) {
            *error = QStringLiteral("CSV vazio");
        }
        return {};
    }

    const QStringList header = splitCsvLine(stream.readLine());
    if (!validateHeader(header, expectedHeader)) {
        if (error != nullptr) {
            *error = QStringLiteral("Cabecalho CSV invalido");
        }
        return {};
    }

    QVariantList rows;
    int lineNumber = 1;
    while (!stream.atEnd()) {
        ++lineNumber;
        const QString line = stream.readLine();
        if (line.trimmed().isEmpty()) {
            continue;
        }
        const QStringList fields = splitCsvLine(line);
        if (fields.size() != expectedHeader.size()) {
            if (error != nullptr) {
                *error = QStringLiteral("Linha CSV invalida: %1").arg(lineNumber);
            }
            return {};
        }
        rows.append(makeRow(fields));
    }

    if (rows.isEmpty() && error != nullptr) {
        *error = QStringLiteral("CSV sem dados");
    }
    return rows;
}

} // namespace

QVariantList TableData::rtuRows()
{
    return {
        makeRtuRow("UTR501", "A01R01", "1", "1", "Casa de Forca", "U01", "108", "C-D"),
        makeRtuRow("UTR502", "A02R01", "2", "2", "Casa de Forca", "U02", "108", "C-D"),
        makeRtuRow("UTR503", "A03R01", "3", "3", "Casa de Forca", "U03", "108", "C-D"),
        makeRtuRow("UTR504", "A04R01", "4", "4", "Casa de Forca", "U04", "108", "C-D"),
        makeRtuRow("UTR505", "A05R01", "5", "5", "Casa de Forca", "U05", "108", "C-D"),
        makeRtuRow("UTR506", "A06R01", "6", "1", "Casa de Forca", "U06", "108", "C-D"),
        makeRtuRow("UTR507", "A07R01", "7", "7", "Casa de Forca", "U07", "108", "C-D"),
        makeRtuRow("UTR508", "A08R01", "8", "8", "Casa de Forca", "U08", "108", "C-D"),
        makeRtuRow("UTR509", "A09R01", "9", "9", "Casa de Forca", "U09", "108", "C-D"),
        makeRtuRow("UTR610", "B10R01", "10", "10", "Casa de Forca", "U10", "108", "C-D"),
        makeRtuRow("UTR611", "B11R01", "11", "11", "Casa de Forca", "U11", "108", "C-D"),
        makeRtuRow("UTR612", "B12R01", "12", "12", "Casa de Forca", "U12", "108", "C-D"),
        makeRtuRow("UTR613", "B13R01", "13", "13", "Casa de Forca", "U13", "108", "C-D"),
        makeRtuRow("UTR614", "B14R01", "14", "14", "Casa de Forca", "U14", "108", "C-D"),
        makeRtuRow("UTR615", "B15R01", "15", "15", "Casa de Forca", "U15", "108", "C-D"),
        makeRtuRow("UTR616", "B16R01", "16", "16", "Casa de Forca", "U16", "108", "C-D"),
        makeRtuRow("UTR617", "B17R01", "17", "17", "Casa de Forca", "U17", "108", "C-D"),
        makeRtuRow("UTR618", "B18R01", "18", "18", "Casa de Forca", "U18", "108", "C-D"),
        makeRtuRow("UTR520", "C45A01", "20", "19", "GIS", "U02", "124", "A-B"),
        makeRtuRow("UTR520-1", "C45A02", "21", "20", "GIS", "U03", "124", "A-B"),
        makeRtuRow("UTR521", "C45A03", "22", "21", "GIS", "U05", "124", "A-B"),
        makeRtuRow("UTR522", "C45A04", "23", "22", "GIS", "U08", "124", "A-B"),
        makeRtuRow("UTR620", "D45A01", "24", "23", "GIS", "U12", "124", "A-B"),
        makeRtuRow("UTR621", "D45A02", "25", "24", "GIS", "U14", "124", "A-B"),
        makeRtuRow("UTR622", "D45A03", "26", "25", "GIS", "U16", "124", "A-B"),
        makeRtuRow("UTR622-1", "D45A04", "27", "26", "GIS", "U17", "124", "A-B"),
        makeRtuRow("UTR530", "J61A01", "30", "27", "Casa de Forca", "U3", "115", "C-D"),
        makeRtuRow("UTR531", "J61A02", "31", "28", "Casa de Forca", "U8", "115", "C-D"),
        makeRtuRow("UTR532", "J61A03", "32", "29", "Casa de Forca", "AMD2", "127.6", "C-D"),
        makeRtuRow("UTR533", "J61A04", "33", "30", "Casa de Forca", "AMD3", "144.5", "A-B"),
        makeRtuRow("UTR534", "J61A05", "34", "31", "Casa de Forca", "U7", "127.6", "C-D"),
        makeRtuRow("UTR534-1", "J61A06", "35", "32", "GIS", "U9A", "132", "A-B"),
        makeRtuRow("UTR630", "K61A01", "36", "33", "Casa de Forca", "U12", "115", "C-D"),
        makeRtuRow("UTR631", "K61A02", "37", "34", "Casa de Forca", "AMC2", "127.6", "C-D"),
        makeRtuRow("UTR632", "K61A03", "38", "35", "Casa de Forca", "U16", "115", "C-D"),
        makeRtuRow("UTR633", "K61A04", "39", "36", "Casa de Forca", "AMC1", "144.5", "A-B"),
        makeRtuRow("UTR634", "K61A05", "40", "37", "Casa de Forca", "U15", "115", "C-D"),
        makeRtuRow("UTR540", "J61A07", "41", "38", "Barragem", "U3", "214", ""),
        makeRtuRow("UTR541", "J61A08", "42", "39", "Barragem", "U9", "144.5", ""),
        makeRtuRow("UTR640", "K61A06", "43", "40", "Barragem", "U13", "214", ""),
        makeRtuRow("UTR641", "K61A07", "44", "41", "Barragem", "U16", "214", ""),
        makeRtuRow("UTR501-1", "A01R02", "51", "43", "Casa de Forca", "U01", "98", "A-B"),
        makeRtuRow("UTR502-1", "A02R02", "52", "44", "Casa de Forca", "U02", "98", "A-B"),
        makeRtuRow("UTR503-1", "A03R02", "53", "45", "Casa de Forca", "U03", "98", "A-B"),
        makeRtuRow("UTR504-1", "A04R02", "54", "46", "Casa de Forca", "U04", "98", "A-B"),
        makeRtuRow("UTR505-1", "A05R02", "55", "47", "Casa de Forca", "U05", "98", "A-B"),
        makeRtuRow("UTR506-1", "A06R02", "56", "48", "Casa de Forca", "U06", "98", "A-B"),
        makeRtuRow("UTR507-1", "A07R02", "57", "49", "Casa de Forca", "U07", "98", "A-B"),
        makeRtuRow("UTR508-1", "A08R02", "58", "50", "Casa de Forca", "U08", "98", "A-B"),
        makeRtuRow("UTR509-1", "A09R02", "59", "51", "Casa de Forca", "U09", "98", "A-B"),
        makeRtuRow("UTR610-1", "B10R02", "60", "52", "Casa de Forca", "U10", "98", "A-B"),
        makeRtuRow("UTR611-1", "B11R02", "61", "53", "Casa de Forca", "U11", "98", "A-B"),
        makeRtuRow("UTR612-1", "B12R02", "62", "54", "Casa de Forca", "U12", "98", "A-B"),
        makeRtuRow("UTR613-1", "B13R02", "63", "55", "Casa de Forca", "U13", "98", "A-B"),
        makeRtuRow("UTR614-1", "B14R02", "64", "56", "Casa de Forca", "U14", "98", "A-B"),
        makeRtuRow("UTR615-1", "B15R02", "65", "57", "Casa de Forca", "U15", "98", "A-B"),
        makeRtuRow("UTR616-1", "B16R02", "66", "58", "Casa de Forca", "U16", "98", "A-B"),
        makeRtuRow("UTR617-1", "B17R02", "67", "59", "Casa de Forca", "U17", "98", "A-B"),
        makeRtuRow("UTR618-1", "B18R02", "68", "60", "Casa de Forca", "U18", "98", "A-B"),
        makeRtuRow("UTR550", "H20A01", "80", "62", "Vertedouro", "", "214", ""),
        makeRtuRow("UTR570-2", "T75A04", "81", "63", "Casa de Forca", "U10", "131", "C-D"),
        makeRtuRow("UTR670-1", "T75A05", "82", "64", "Casa de Forca", "U9A", "131", "C-D"),
        makeRtuRow("UTR570-1", "T75A03", "84", "70", "Casa de Forca", "U9A", "131", "C-D"),
        makeRtuRow("UTR670-2", "T75A06", "87", "71", "Casa de Forca", "U10", "131", "C-D"),
    };
}

QVariantList TableData::cableRows()
{
    return {
        makeCableRow("Azul", "Preto", "1", "11", "I", "Rosa"),
        makeCableRow("Vermelho", "Branco", "1", "12", "I", "Rosa"),
        makeCableRow("Cinza", "Preto", "2", "13", "I", "Rosa"),
        makeCableRow("Amarelo", "Branco", "2", "14", "I", "Rosa"),
        makeCableRow("Verde", "Preto", "3", "15", "I", "Rosa"),
        makeCableRow("Marrom", "Branco", "3", "16", "I", "Rosa"),
        makeCableRow("Preto", "Preto", "4", "17", "I", "Rosa"),
        makeCableRow("Branco", "Branco", "4", "18", "I", "Rosa"),
        makeCableRow("Ciano", "-", "-", "19", "I", "Rosa"),
        makeCableRow("Azul", "Preto", "5", "21", "II", "Rosa"),
        makeCableRow("Vermelho", "Branco", "5", "22", "II", "Rosa"),
        makeCableRow("Cinza", "Preto", "6", "23", "II", "Rosa"),
        makeCableRow("Amarelo", "Branco", "6", "24", "II", "Rosa"),
        makeCableRow("Verde", "Preto", "7", "25", "II", "Rosa"),
        makeCableRow("Marrom", "Branco", "7", "26", "II", "Rosa"),
        makeCableRow("Preto", "Preto", "8", "27", "II", "Rosa"),
        makeCableRow("Branco", "Branco", "8", "28", "II", "Rosa"),
        makeCableRow("Ciano", "-", "-", "29", "II", "Rosa"),
        makeCableRow("Azul", "Preto", "9", "31", "III", "Rosa"),
        makeCableRow("Vermelho", "Branco", "9", "32", "III", "Rosa"),
        makeCableRow("Cinza", "Preto", "10", "33", "III", "Rosa"),
        makeCableRow("Amarelo", "Branco", "10", "34", "III", "Rosa"),
        makeCableRow("Verde", "Preto", "11", "35", "III", "Rosa"),
        makeCableRow("Marrom", "Branco", "11", "36", "III", "Rosa"),
        makeCableRow("Preto", "Preto", "12", "37", "III", "Rosa"),
        makeCableRow("Branco", "Branco", "12", "38", "III", "Rosa"),
        makeCableRow("Ciano", "-", "-", "39", "III", "Rosa"),
        makeCableRow("Azul", "Preto", "13", "41", "IV", "Rosa"),
        makeCableRow("Vermelho", "Branco", "13", "42", "IV", "Rosa"),
        makeCableRow("Cinza", "Preto", "14", "43", "IV", "Rosa"),
        makeCableRow("Amarelo", "Branco", "14", "44", "IV", "Rosa"),
        makeCableRow("Verde", "Preto", "15", "45", "IV", "Rosa"),
        makeCableRow("Marrom", "Branco", "15", "46", "IV", "Rosa"),
        makeCableRow("Preto", "Preto", "16", "47", "IV", "Rosa"),
        makeCableRow("Branco", "Branco", "16", "48", "IV", "Rosa"),
        makeCableRow("Ciano", "-", "-", "49", "IV", "Rosa"),
        makeCableRow("-", "-", "17-20", "51-59", "I", "Laranja"),
        makeCableRow("-", "-", "21-24", "61-69", "II", "Laranja"),
        makeCableRow("-", "-", "25-28", "71-79", "III", "Laranja"),
        makeCableRow("-", "-", "29-32", "81-89", "IV", "Laranja"),
        makeCableRow("-", "-", "33-36", "91-99", "I", "Violeta"),
        makeCableRow("-", "-", "37-40", "01-09", "II", "Violeta"),
    };
}

QVariantList TableData::rtuRowsFromCsv(const QString& filePath, QString* error)
{
    static const QStringList expectedHeader{
        QStringLiteral("utr"),
        QStringLiteral("som"),
        QStringLiteral("logic"),
        QStringLiteral("link"),
        QStringLiteral("localizacao"),
        QStringLiteral("unidade"),
        QStringLiteral("cota"),
        QStringLiteral("eixo"),
    };
    return rowsFromCsv(filePath, expectedHeader, [](const QStringList& fields) {
        return makeRtuRow(
            fields.at(0),
            fields.at(1),
            fields.at(2),
            fields.at(3),
            fields.at(4),
            fields.at(5),
            fields.at(6),
            fields.at(7));
    }, error);
}

QVariantList TableData::cableRowsFromCsv(const QString& filePath, QString* error)
{
    static const QStringList expectedHeader{
        QStringLiteral("cor"),
        QStringLiteral("pb"),
        QStringLiteral("par"),
        QStringLiteral("fio"),
        QStringLiteral("anilha"),
        QStringLiteral("corAnilha"),
    };
    return rowsFromCsv(filePath, expectedHeader, [](const QStringList& fields) {
        return makeCableRow(
            fields.at(0),
            fields.at(1),
            fields.at(2),
            fields.at(3),
            fields.at(4),
            fields.at(5));
    }, error);
}
