"""Erfundene Daten: Punkte und Anfragen (alles Zufall über SplitMix64, getrennte Ströme je Zweck).

Die Ströme werden blockweise erzeugt (vektorisiert über uint64, bitgleich zu `kdb_rng.SplitMix64`; tests/test_scenario.py prüft das). Nur Addition, Multiplikation und `np.sin` kommen vor:
`np.sin` kann sich von Plattform zu Plattform in der letzten Binärstelle unterscheiden (Mannigfaltigkeit); eingefrorene Tabellen werden darum als Band geprüft.
Datenarten (alle erfunden; Vehikel: Depots auf einer Karte und Kennzahlen von Touren):
  gleichverteilt     jede Koordinate gleichverteilt in [0, 1).
  20 Cluster         20 Tourtypen mit gleichverteilten Mittelpunkten; ein Punkt = Mittelpunkt + Streuung 0,03 je Koordinate (Summe von 12 Gleichverteilten minus 6, ein Irwin-Hall-Näherungswert der Normalverteilung).
  Mannigfaltigkeit   k versteckte Parameter s in [0, 1)^k; Koordinate i = 0,5 + 0,5 · sin(Σ_j A_ij s_j + c_i), A_ij gleichverteilt in [1, 6], c_i in [0, 2π). Die Familie ist gekrümmt: k zählt Parameter, keine „intrinsische Dimension“."""

import math

import numpy as np

import kdb_constants as C
from kdb_rng import SplitMix64

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
HAND_POINTS = ((2.0, 3.0), (5.0, 4.0), (9.0, 6.0), (4.0, 7.0), (8.0, 1.0), (7.0, 2.0))   # A bis F, d = 2, von Hand gesetzt (Handbeispiel)
HAND_NAMES = "ABCDEF"


def stream_seed(zweck: int, *teile: int) -> int:
    """Zufalls-Seed eines Stroms aus Zweck und ganzen Zahlen (FNV-1a über die Zahlen, danach ein SplitMix64-Schritt); kein hash(), auf jeder Plattform gleich."""
    h = 0xCBF29CE484222325
    for x in (zweck,) + tuple(int(t) for t in teile):
        h = ((h ^ (x & MASK)) * 0x100000001B3) & MASK
    return SplitMix64(h).next_u64()


def u64_block(seed: int, count: int) -> np.ndarray:
    """Die ersten `count` Ausgaben von SplitMix64(seed) als uint64-Feld (Ausgabe i = Mischung von seed + i·GAMMA)."""
    idx = np.arange(1, count + 1, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = np.uint64(seed & MASK) + idx * np.uint64(GAMMA)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    return z


def to_unit(u64: np.ndarray) -> np.ndarray:
    """uint64 → Gleichverteilte in [0, 1) mit 53 Bit (wie SplitMix64.random())."""
    return (u64 >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def uniform_block(seed: int, count: int) -> np.ndarray:
    return to_unit(u64_block(seed, count))


class Sampler:
    """Verteilung der Punkte. Parameter der Verteilung (Clustermittelpunkte, Mannigfaltigkeit) kommen aus `param_seed`, die Punkte aus dem Strom `seed` von `sample`."""

    def __init__(self, art: str, d: int, k: int = 2, param_seed: int = 1):
        if art not in C.DATENARTEN:
            raise ValueError(f"Datenart {art!r} unbekannt")
        if d < 1 or k < 1:
            raise ValueError("d und k müssen mindestens 1 sein")
        self.art, self.d, self.k = art, d, k
        if art == "20 Cluster":
            self.centers = uniform_block(param_seed, C.CLUSTER_ANZAHL * d).reshape(C.CLUSTER_ANZAHL, d)
        elif art == "Mannigfaltigkeit":
            u = uniform_block(param_seed, d * k + d)
            self.A = (C.FREQ_LO + C.FREQ_SPAN * u[: d * k]).reshape(d, k)
            self.c = (2.0 * math.pi) * u[d * k:]

    def sample(self, m: int, seed: int) -> np.ndarray:
        d = self.d
        if m <= 0:
            return np.empty((0, d))
        if self.art == "gleichverteilt":
            return uniform_block(seed, m * d).reshape(m, d)
        if self.art == "20 Cluster":
            raw = u64_block(seed, m + 12 * m * d)
            choice = (raw[:m] % np.uint64(C.CLUSTER_ANZAHL)).astype(np.int64)
            u = to_unit(raw[m:]).reshape(m, d, 12)
            noise = u[:, :, 0]
            for j in range(1, 12):
                noise = noise + u[:, :, j]                    # Summe von links nach rechts (elementweise, plattformfest)
            return self.centers[choice] + C.CLUSTER_STREUUNG * (noise - 6.0)
        s = uniform_block(seed, m * self.k).reshape(m, self.k)
        acc = s[:, 0:1] * self.A[:, 0][None, :]
        for j in range(1, self.k):
            acc = acc + s[:, j:j + 1] * self.A[:, j][None, :]
        return 0.5 + 0.5 * np.sin(acc + self.c[None, :])


def make_queries(sampler: Sampler, kind: str, m: int, seed: int) -> np.ndarray:
    """Anfragen: 'aus den Daten' = frische Punkte derselben Verteilung; 'gleichverteilt im Würfel' = gleichverteilt in [0, 1)^d, egal wie die Daten liegen."""
    if kind == C.ANFRAGEARTEN[0]:
        return sampler.sample(m, seed)
    if kind == C.ANFRAGEARTEN[1]:
        return uniform_block(seed, m * sampler.d).reshape(m, sampler.d)
    raise ValueError(f"Anfrageart {kind!r} unbekannt")


def step_points(n: int, seed: int) -> np.ndarray:
    """Punkte der Karte in Experiment 1: n = 6 sind die sechs Punkte des Handbeispiels, sonst n Punkte gleichverteilt in [0, 10]², auf eine Nachkommastelle gerundet (Karten-Koordinaten)."""
    if n == 6:
        return np.array(HAND_POINTS)
    return np.round(C.HAND_BOX * uniform_block(stream_seed(C.ZWECK_PUNKTE_HAND, seed, n), 2 * n).reshape(n, 2), 1)


def point_names(n: int):
    """Beschriftung der Punkte: A bis F beim Handbeispiel, sonst Nummern ab 1."""
    return list(HAND_NAMES) if n == 6 else [str(i + 1) for i in range(n)]


def insertion_order(art: str, P: np.ndarray, seed: int):
    """Einfügereihenfolge für Experiment 6: zufällig (Fisher-Yates mit SplitMix64), sortiert nach der ersten Koordinate, sortiert nach der Koordinatensumme (Gleichstand: Punktnummer)."""
    n = len(P)
    if art == C.REIHENFOLGEN[0]:
        perm = list(range(n))
        rng = SplitMix64(stream_seed(C.ZWECK_REIHENFOLGE, seed, n))
        rng.shuffle(perm)
        return perm
    if art == C.REIHENFOLGEN[1]:
        return [int(i) for i in np.lexsort((np.arange(n), P[:, 0]))]
    if art == C.REIHENFOLGEN[2]:
        summe = P[:, 0].copy()
        for j in range(1, P.shape[1]):
            summe = summe + P[:, j]                          # Summe von links nach rechts (plattformfest)
        return [int(i) for i in np.lexsort((np.arange(n), summe))]
    raise ValueError(f"Reihenfolge {art!r} unbekannt")
