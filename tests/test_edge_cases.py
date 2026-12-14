"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): n = 1, n = 2, d = 1, gleiche Punkte, Abstand 0, Gleichstand, Blattgröße über n, falsche Eingaben."""

import numpy as np
import pytest

import kdb_algorithm as A
import kdb_evaluation as ev
import kdb_scenario as S


def test_ein_punkt():
    for leaf in (1, 4):
        t = A.build_tree(np.array([[1.0, 2.0]]), "zyklisch", leaf)
        r = A.nearest(t, (0.0, 0.0))
        assert (r.index, r.dist2, r.visits) == (0, 5.0, 1) and t.height() == 1


def test_genau_zwei_punkte():
    """n = 2: Wurzel = der zweite der sortierten Punkte (Index m // 2 = 1), der erste ist das linke Blatt."""
    P = np.array([[3.0], [1.0]])
    t = A.build_tree(P, "zyklisch", 1)
    assert t.pt[t.root] == 0 and t.height() == 2 and t.pts[t.left[t.root]] == [1] and t.right[t.root] == -1
    assert A.nearest(t, (0.9,)).index == 1 and A.nearest(t, (2.9,)).index == 0


def test_eindimensional_gegen_sortierte_folge():
    rng = np.random.default_rng(1)
    for _ in range(30):
        P = np.round(rng.random((int(rng.integers(1, 50)), 1)), 3)
        q = float(np.round(rng.random(), 3))
        r = A.nearest(A.build_tree(P, "Spannweite", 1), (q,))
        assert r.dist2 == pytest.approx(float(np.min((P[:, 0] - q) ** 2)))


def test_alle_punkte_gleich():
    P = np.ones((50, 3))
    for rule in ("zyklisch", "Spannweite"):
        t = A.build_tree(P, rule, 1)
        r = A.nearest(t, (1.0, 1.0, 1.0))
        assert r.dist2 == 0.0 and t.height() == 50 .bit_length()


def test_doppelte_punkte_und_anfrage_gleich_datenpunkt():
    P = np.array([[0.0, 0.0], [1.0, 1.0], [1.0, 1.0], [2.0, 0.0]])
    t = A.build_tree(P, "zyklisch", 1)
    r = A.nearest(t, (1.0, 1.0))
    assert r.dist2 == 0.0 and r.index in (1, 2)


def test_blattgroesse_ueber_n_ist_ein_blatt():
    P = np.random.default_rng(2).random((10, 4))
    t = A.build_tree(P, "zyklisch", 64)
    assert t.size == 1 and t.kind[t.root] == 1
    r = A.nearest(t, P[3])
    assert (r.index, r.visits, r.dists, r.splits) == (3, 1, 10, 0)
    assert r.steps_full == 40


def test_unbekannte_regel_und_falsche_form():
    with pytest.raises(ValueError):
        A.build_tree(np.zeros((3, 2)), "diagonal", 1)
    with pytest.raises(ValueError):
        A.build_tree(np.zeros((0, 2)), "zyklisch", 1)
    with pytest.raises(ValueError):
        A.build_tree(np.zeros((3, 2)), "zyklisch", 0)
    with pytest.raises(ValueError):
        A.nearest(A.build_tree(np.zeros((3, 2)), "zyklisch", 1), (1.0,))
    with pytest.raises(ValueError):
        A.build_by_insertion(np.zeros((3, 2)), [0, 1, 1])


def test_einfuegen_sortierte_folge_gibt_pfad_in_einer_dimension():
    P = np.arange(10.0).reshape(10, 1)
    t = A.build_by_insertion(P, list(range(10)))
    assert t.height() == 10
    t2 = A.build_by_insertion(P, [5, 2, 8, 1, 3, 7, 9, 0, 4, 6])
    assert t2.height() < 10


def test_abbruch_aendert_nie_die_besuche():
    """Mit und ohne Abbruch dieselben Knoten: die Zähler hängen nur im Schritt-Zähler am Abbruch (steps_abort ≤ steps_full)."""
    rng = np.random.default_rng(3)
    P = rng.random((300, 6))
    t = A.build_tree(P, "zyklisch", 1)
    for _ in range(20):
        r = A.nearest(t, rng.random(6))
        assert r.steps_abort <= r.steps_full and r.dists == r.visits


def test_linear_n1():
    idx, d2, full, ab = A.linear_nearest(np.array([[1.0, 2.0, 3.0]]), (0.0, 0.0, 0.0))
    assert (idx, d2, full, ab) == (0, 14.0, 3, 3)


def test_einfuegen_zelle_und_zellen_widersprechen_nicht():
    c = ev.run_cell("gleichverteilt", 3, 300, "zyklisch", 4, "aus den Daten", 10, 35)
    assert c["size"] < 300 and c["dists"] >= c["visits"]
    r = ev.insertion_cell(2, 200, "zufällig", 10, 35)
    assert r["median"]["height"] == 8 and r["einfuegen"]["height"] >= 8


def test_zelle_wirft_bei_widerspruch_nicht_im_normalfall_und_ist_deterministisch():
    a = ev.run_cell("20 Cluster", 5, 400, "Spannweite", 1, "gleichverteilt im Würfel", 10, 7)
    b = ev.run_cell("20 Cluster", 5, 400, "Spannweite", 1, "gleichverteilt im Würfel", 10, 7)
    assert a == b


def test_handpunkte_sind_unabhaengig_vom_seed():
    assert S.step_points(6, 1).tolist() == S.step_points(6, 999).tolist()
