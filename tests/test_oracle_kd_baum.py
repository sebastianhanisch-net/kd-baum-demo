"""Orakel-Tests (DEMO-PLAYBOOK §1b/§12): unabhängige Bezugsgrößen, die nicht dieselben Funktionen wie der Code benutzen.

* Vollsuche (math.fsum) gegen die Suche im Baum: kleinster Abstand² (Punktnummer bei Gleichstand: einer aus der Gleichstandsmenge).
* Aufzählung: ALLE 4 368 Fünf-Punkt-Teilmengen des Gitters {0, 1/8, 2/8, 3/8}², beide Teilungsregeln, mehrere Blattgrößen, Anfragen auf einem feineren Gitter (Gleichstände und Randfälle kommen vor).
* Zwei absichtlich falsche Suchen („Gegenseite nie“, „|t| statt t²“) müssen von genau diesem Test erkannt werden (sonst wäre der Test zu schwach).
* Die rekursive Fassung (tests/reference_trees.py) und die Stapel-Fassung besuchen dieselben Knoten in derselben Reihenfolge.
* scipy cKDTree als dritter Bezug (kleinster Abstand)."""

import itertools

import numpy as np
import pytest

import kdb_algorithm as A
import reference_trees as R

GITTER = [(i / 8.0, j / 8.0) for i in range(4) for j in range(4)]
ANFRAGEN = [(i / 16.0, j / 16.0) for i in range(-1, 8, 2) for j in range(-1, 8, 3)]


def _alle_teilmengen():
    return list(itertools.combinations(range(16), 5))


def test_aufzaehlung_umfang():
    assert len(_alle_teilmengen()) == 4368


@pytest.mark.parametrize("rule,leaf", [("zyklisch", 1), ("Spannweite", 1), ("zyklisch", 2), ("Spannweite", 3)])
def test_alle_fuenf_punkt_mengen_gegen_vollsuche(rule, leaf):
    for sub in _alle_teilmengen():
        P = [GITTER[i] for i in sub]
        t = A.build_tree(np.array(P), rule, leaf)
        for q in ANFRAGEN:
            best, who = R.brute_force(P, q)
            r = A.nearest(t, q)
            assert r.dist2 == best and r.index in who, (rule, leaf, sub, q)
            i2, d2, _order = R.recursive_nearest(t, q)
            assert d2 == best and i2 in who


def _fehler_der_falschen_suche(far_rule):
    """Zählt Teilmengen/Anfragen, bei denen die falsche Suche nicht den kleinsten Abstand findet (Vollsuche als Bezug)."""
    fehler = 0
    for sub in _alle_teilmengen():
        P = [GITTER[i] for i in sub]
        t = A.build_tree(np.array(P), "zyklisch", 1)
        for q in ANFRAGEN:
            best, _who = R.brute_force(P, q)
            if R.recursive_nearest(t, q, far_rule)[1] != best:
                fehler += 1
    return fehler


@pytest.mark.parametrize("far_rule", ["nie", "betrag"])
def test_falsche_suchen_werden_erkannt(far_rule):
    assert _fehler_der_falschen_suche(far_rule) > 0


def test_richtige_rekursive_suche_hat_keinen_fehler():
    assert _fehler_der_falschen_suche("richtig") == 0


def test_rekursive_und_stapelsuche_besuchen_gleich():
    rng = np.random.default_rng(5)
    for rule in ("zyklisch", "Spannweite"):
        for leaf in (1, 4):
            for d in (2, 5):
                P = np.round(rng.random((200, d)), 2)
                t = A.build_tree(P, rule, leaf)
                for _ in range(20):
                    q = np.round(rng.random(d), 2).tolist()
                    _i, _d2, order = R.recursive_nearest(t, q)
                    res, events = A.nearest_trace(t, q)
                    assert [e["knoten"] for e in events if e["art"] == "besuch"] == order
                    assert res.visits == len(order)


def test_gegen_scipy_ckdtree_und_vollsuche_zufaellig():
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(6)
    for _ in range(250):
        n, d = int(rng.integers(1, 60)), int(rng.integers(1, 7))
        P = rng.random((n, d))
        q = rng.random(d)
        kd = cKDTree(P)
        dist, _ = kd.query(q)
        for rule in ("zyklisch", "Spannweite"):
            for leaf in (1, 5):
                r = A.nearest(A.build_tree(P, rule, leaf), q)
                assert abs(r.dist2 ** 0.5 - dist) < 1e-12
                assert r.dist2 == pytest.approx(R.brute_force(P.tolist(), q.tolist())[0], abs=1e-12)


def test_einfuegebaum_findet_richtigen_nachbarn():
    rng = np.random.default_rng(7)
    for _ in range(40):
        n, d = int(rng.integers(1, 80)), int(rng.integers(1, 5))
        P = rng.random((n, d))
        order = rng.permutation(n).tolist()
        t = A.build_by_insertion(P, order)
        q = rng.random(d)
        r = A.nearest(t, q)
        assert r.dist2 == pytest.approx(R.brute_force(P.tolist(), q.tolist())[0], abs=1e-12)
        assert t.size == n
