#include "AnalogCalculator.h"

#include <QtMath>

#include <cmath>
#include <limits>

namespace {

AnalogResult errorResult(const QString& message)
{
    return {.ok = false, .error = message};
}

} // namespace

AnalogResult AnalogCalculator::calculate(
    double limInfValue,
    double limSupValue,
    double rangeInfValue,
    double rangeSupValue,
    double inputValue,
    AnalogInputMode inputMode)
{
    const double rangeSpan = rangeSupValue - rangeInfValue;
    const double currentSpan = limSupValue - limInfValue;
    if (qFuzzyIsNull(rangeSpan)) {
        return errorResult(QStringLiteral("Range superior deve ser diferente do inferior"));
    }
    if (qFuzzyIsNull(limSupValue)) {
        return errorResult(QStringLiteral("Limite superior deve ser diferente de zero"));
    }
    if (qFuzzyIsNull(currentSpan)) {
        return errorResult(QStringLiteral("Limites de corrente invalidos"));
    }

    double measuredValue = 0.0;
    double currentMa = 0.0;
    if (inputMode == AnalogInputMode::Measured) {
        measuredValue = inputValue;
        currentMa = ((measuredValue - rangeInfValue) * currentSpan / rangeSpan) + limInfValue;
    } else if (inputMode == AnalogInputMode::CurrentMa) {
        currentMa = inputValue;
    } else {
        currentMa = (inputValue * limSupValue) / RawMax;
    }
    if (inputMode != AnalogInputMode::Measured) {
        measuredValue = ((currentMa - limInfValue) * rangeSpan / currentSpan) + rangeInfValue;
    }

    const double scale = (limSupValue * rangeSpan) / currentSpan;
    const double bias = rangeSupValue - scale;
    const double scaledRaw = std::trunc((currentMa / limSupValue) * RawMax);
    if (!std::isfinite(scaledRaw)) {
        return errorResult(QStringLiteral("Valor raw fora do intervalo representavel"));
    }
    const int rawInt = static_cast<int>(qBound(
        static_cast<double>(std::numeric_limits<int>::min()),
        scaledRaw,
        static_cast<double>(std::numeric_limits<int>::max())));
    const double currentLow = qMin(limInfValue, limSupValue);
    const double currentHigh = qMax(limInfValue, limSupValue);

    return {
        .ok = true,
        .measured = measuredValue,
        .current = currentMa,
        .bias = bias,
        .scale = scale,
        .rawInt = rawInt,
        .rangePercent = ((measuredValue - rangeInfValue) / rangeSpan) * 100.0,
        .rawPercent = (static_cast<double>(rawInt) / RawMax) * 100.0,
        .outOfScale = currentMa < currentLow || currentMa > currentHigh
            || rawInt < 0 || rawInt > RawMax,
    };
}
