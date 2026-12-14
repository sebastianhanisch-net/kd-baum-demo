"""Kleine Hilfen: Mittel, Standardfehler (ohne numpy, Summen von links nach rechts: auf jeder Plattform dieselben Bits) und deutsche Zahlenschreibweise."""

import math


def mean(values) -> float:
    vals = list(values)
    if not vals:
        raise ValueError("leere Liste")
    total = 0.0
    for v in vals:
        total += v
    return total / len(vals)


def sd(values) -> float:
    """Stichproben-Standardabweichung (Nenner k - 1); 0.0 bei weniger als zwei Werten."""
    vals = list(values)
    if len(vals) < 2:
        return 0.0
    m = mean(vals)
    ss = 0.0
    for v in vals:
        ss += (v - m) * (v - m)
    return math.sqrt(ss / (len(vals) - 1))


def se(values) -> float:
    """Standardfehler des Mittels: sd / sqrt(k); 0.0 bei weniger als zwei Werten (dann steht keine ± Angabe)."""
    vals = list(values)
    if len(vals) < 2:
        return 0.0
    return sd(vals) / math.sqrt(len(vals))


def de(x, digits=2) -> str:
    """Zahl mit Dezimalkomma und festen Nachkommastellen, Tausender mit geschütztem Leerzeichen getrennt (ab 10 000)."""
    s = f"{abs(x):.{digits}f}"
    whole, _, frac = s.partition(".")
    if len(whole) >= 5:
        groups = []
        while whole:
            groups.append(whole[-3:])
            whole = whole[:-3]
        whole = " ".join(reversed(groups))
    sign = "-" if x < 0 and float(s) != 0.0 else ""
    return sign + whole + ("," + frac if frac else "")


def de_int(x) -> str:
    """Ganze Zahl, ab 10 000 mit schmalem geschütztem Leerzeichen als Tausendertrenner."""
    return de(float(x), 0)
