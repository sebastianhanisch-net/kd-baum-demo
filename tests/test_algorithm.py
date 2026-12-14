"""Einheitentests mit Handrechnung (DEMO-PLAYBOOK §1b): das Handbeispiel mit den sechs Punkten A bis F, Zähler in allen Einheiten, Höhe, Aufbauelemente, Quickselect.

Handbeispiel: A (2|3), B (5|4), C (9|6), D (4|7), E (8|1), F (7|2); Teilungsregel zyklisch, ein Punkt je Knoten.
Wurzel F (x = 7); links B (y = 4) mit den Blättern A und D, rechts C (y = 6) mit dem Blatt E (links), rechts leer."""

import numpy as np
import pytest

import kdb_algorithm as A
import kdb_scenario as S
from kdb_rng import SplitMix64


@pytest.fixture(scope="module")
def hand():
    P = S.step_points(6, 35)
    return P, A.build_tree(P, "zyklisch", 1), S.point_names(6)


def test_handpunkte(hand):
    P, _t, names = hand
    assert P.tolist() == [[2.0, 3.0], [5.0, 4.0], [9.0, 6.0], [4.0, 7.0], [8.0, 1.0], [7.0, 2.0]]
    assert names == ["A", "B", "C", "D", "E", "F"]


def test_hand_baumform(hand):
    _P, t, names = hand
    assert names[t.pt[t.root]] == "F" and t.dim[t.root] == 0
    b, c = t.left[t.root], t.right[t.root]
    assert names[t.pt[b]] == "B" and t.dim[b] == 1 and names[t.pt[c]] == "C" and t.dim[c] == 1
    assert [t.pts[t.left[b]], t.pts[t.right[b]]] == [[0], [3]]      # A und D
    assert t.pts[t.left[c]] == [4] and t.right[c] == -1               # E, rechts leer
    assert t.height() == 3 and t.size == 6
    assert (t.touch_all, t.touch_inner) == (14, 11)


# Anfrage -> (Name des nächsten Punkts, Abstand², Knotenbesuche, Teilungsvergleiche, Koordinatenschritte ohne Abbruch, mit Abbruch, lineare Suche mit Abbruch, Besuchsreihenfolge)
HAND_FAELLE = [
    ((9.0, 2.0), "E", 2.0, 3, 2, 8, 8, 10, "FCE"),
    ((3.0, 6.0), "D", 2.0, 3, 2, 8, 8, 9, "FBD"),
    ((6.0, 4.0), "B", 1.0, 4, 2, 10, 8, 9, "FBDA"),
    ((8.5, 4.0), "C", 4.25, 6, 3, 15, 12, 11, "FCEBDA"),
]


@pytest.mark.parametrize("q,name,d2,visits,splits,full,abort,lin_abort,order", HAND_FAELLE)
def test_hand_suche(hand, q, name, d2, visits, splits, full, abort, lin_abort, order):
    P, t, names = hand
    r = A.nearest(t, q)
    assert (names[r.index], r.dist2, r.visits, r.dists, r.splits) == (name, d2, visits, visits, splits)
    assert (r.steps_full, r.steps_abort) == (full, abort)
    idx, dd, lin_full, lin_ab = A.linear_nearest(P, q)
    assert (names[idx], dd, lin_full, lin_ab) == (name, d2, 12, lin_abort)
    r2, events = A.nearest_trace(t, q)
    assert r2 == r
    assert "".join(names[p] for e in events if e["art"] == "besuch" for p in e["punkte"]) == order


def test_hand_gleichstand_schneidet_ab(hand):
    """Anfrage (9|2) schneidet die Gegenseite der Wurzel F bei t² = 4 gegen den besten Abstand² 2 ab (4 ≥ 2)."""
    _P, t, names = hand
    _r, events = A.nearest_trace(t, (9.0, 2.0))
    cuts = [e for e in events if e["art"] == "schnitt"]
    assert [names[e["von"]] if e["von"] is not None else None for e in cuts] == ["F"] and cuts[0]["t2"] == 4.0 and cuts[0]["best"] == 2.0


def test_schnitt_bei_gleichheit():
    """t² == bester Abstand²: die Gegenseite wird nicht besucht (strikte Ungleichung). Eindimensional: Punkte 0, 2, 1 (Wurzel = Punkt 2 mit x = 1), Anfrage 0,5:
    der Wurzelpunkt hat Abstand² 0,25, die Nähe-Seite (x = 0) ebenfalls (kein Ersatz), die Gegenseite (x = 2) liegt bei t² = 0,25: abgeschnitten."""
    t = A.build_tree(np.array([[0.0], [2.0], [1.0]]), "zyklisch", 1)
    r, events = A.nearest_trace(t, (0.5,))
    assert (r.index, r.dist2, r.visits) == (2, 0.25, 2)
    assert [e["art"] for e in events] == ["besuch", "besuch", "schnitt"] and events[2]["t2"] == events[2]["best"] == 0.25


def test_hoehe_ist_log2_plus_eins():
    rng = np.random.default_rng(1)
    for n in list(range(1, 80)) + [127, 128, 129, 255, 256, 300]:
        P = rng.random((n, 3))
        assert A.build_tree(P, "zyklisch", 1).height() == n.bit_length() == int(np.floor(np.log2(n))) + 1
        assert A.expected_levels(n) == n.bit_length()


def test_aufbauelemente_rekursion():
    assert A.build_elements(1) == 1 and A.build_elements(2) == 3 and A.build_elements(3) == 5     # 1+1+... von Hand: S(3) = 3 + S(1) + S(1) = 5
    assert (A.build_elements(2000, 1, True), A.build_elements(2000, 1, False)) == (19964, 18987)
    assert (A.build_elements(20000, 1, True), A.build_elements(20000, 1, False)) == (267248, 259056)
    # der Baum zählt dieselben Elemente beim Aufbau
    rng = np.random.default_rng(2)
    t = A.build_tree(rng.random((2000, 4)), "zyklisch", 1)
    assert (t.touch_all, t.touch_inner) == (19964, 18987)


def test_quickselect_m3_erwartung_8_drittel():
    """Quickselect auf 3 Werten, gesucht das mittlere: Pivot Minimum (2 Vergleiche, dann 2 Werte, Rang 0 im Rest: 1 Vergleich) = 3, Pivot Median = 2, Pivot Maximum = 3: Mittel 8/3."""
    vals = [10.0, 20.0, 30.0]
    total = 0
    for piv in range(3):
        class Fest:
            def __init__(self, first):
                self.first = first
                self.calls = 0

            def below(self, m):
                self.calls += 1
                return self.first if self.calls == 1 else 0

        total += A.qselect_comparisons(vals, 1, Fest(piv))
    assert total == 8


def test_quickselect_zufallsstrom_nahe_erwartung():
    """Mittel über 400 zufällige Läufe liegt bei 8/3 (Standardfehler etwa 0,03; Band 5 Standardfehler)."""
    rng = SplitMix64(7)
    vals = [10.0, 20.0, 30.0]
    xs = [A.qselect_comparisons(vals, 1, rng) for _ in range(400)]
    m = sum(xs) / len(xs)
    sd = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5
    assert abs(m - 8 / 3) < 5 * sd / len(xs) ** 0.5


def test_linear_abbruch_gegen_schleife():
    rng = np.random.default_rng(3)
    for _ in range(50):
        n, d = int(rng.integers(1, 40)), int(rng.integers(1, 9))
        P = np.round(rng.random((n, d)), 2)
        q = np.round(rng.random(d), 2)
        best, steps = float("inf"), 0
        for row in P.tolist():
            s = 0.0
            for a, b in zip(row, q.tolist()):
                steps += 1
                s += (a - b) ** 2
                if s > best:
                    break
            else:
                best = min(best, s)
        idx, dd, full, ab = A.linear_nearest(P, q)
        assert (full, ab) == (n * d, steps)


def test_teilungskoordinaten_bei_zyklisch_min_d_und_ebenen():
    rng = np.random.default_rng(4)
    P = rng.random((300, 5))
    t = A.build_tree(P, "zyklisch", 1)
    benutzt = {t.dim[i] for i in range(t.size) if t.kind[i] == 0}
    assert benutzt == set(range(min(5, t.height() - 1)))
    P2 = rng.random((10, 8))
    t2 = A.build_tree(P2, "zyklisch", 1)
    assert {t2.dim[i] for i in range(t2.size) if t2.kind[i] == 0} == set(range(min(8, t2.height() - 1)))
