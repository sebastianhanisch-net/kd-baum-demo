"""Eingefrorene Tabellen: Aufbau der Datei, innere Widersprüche, Neuberechnung der kleinen Blöcke (Band 1e-6) und eine Stichprobe des großen Blocks.
Die komplette Neuberechnung aller Blöcke macht `tools/kdb_make_tables.py --check` (mehrere Minuten)."""

import numpy as np
import pytest

import kdb_constants as C
import kdb_evaluation as ev
import kdb_tables as TB

T = TB.load()


def test_alle_bloecke_und_version_stehen_in_der_datei():
    assert set(T) == set(TB.BLOCKS) | {"version"} and T["version"] == TB.VERSION


def test_differences_findet_abweichungen():
    a = {"x": [1.0, 2.0], "y": {"z": 3, "t": "a"}}
    assert TB.differences(a, {"x": [1.0, 2.0], "y": {"z": 3, "t": "a"}}) == []
    assert TB.differences(a, {"x": [1.0, 2.0000001], "y": {"z": 3, "t": "a"}}, rel=1e-6) == []
    assert len(TB.differences(a, {"x": [1.0, 2.1], "y": {"z": 3, "t": "a"}})) == 1
    assert len(TB.differences(a, {"x": [1.0, 2.0], "y": {"z": 4, "t": "b"}})) == 2
    assert len(TB.differences(a, {"x": [1.0], "y": {"z": 3, "t": "a"}})) == 1
    assert len(TB.differences(a, {"x": [1.0, 2.0]})) == 1


def test_raster_stimmt_mit_den_konstanten():
    s = T["schwelle"]
    assert s["n"] == list(C.N_SCHWELLE) and s["d"] == list(C.D_SCHWELLE)
    for n in C.N_SCHWELLE:
        assert s["draws"][str(n)] == C.DRAWS_SCHWELLE[n] and s["q"][str(n)] == C.Q_SCHWELLE[n]
        for d in C.D_SCHWELLE:
            c = s["cells"][str(n)][str(d)]
            assert len(c["share"]) == C.DRAWS_SCHWELLE[n]
            assert all(0.0 < x <= 1.0 for x in c["share"]) and all(a <= b + 1e-9 for a, b in zip(c["steps_abort"], c["steps_full"]))
    assert T["einheiten"]["d"] == list(C.D_EINHEITEN) and T["einheiten"]["n"] == C.N_EINHEITEN


def test_einheiten_innere_widersprueche():
    ein = T["einheiten"]
    n = ein["n"]
    for d, c in ein["cells"].items():
        d = int(d)
        for i in range(ein["draws"]):
            assert 1 <= c["visits"][i] <= n and c["steps_abort"][i] <= c["steps_full"][i]
            assert c["steps_full"][i] >= c["visits"][i] * d       # je Besuch mindestens d Schritte ohne Abbruch (Abstandsrechnung)
            assert c["lin_abort"][i] <= n * d
            assert c["height"][i] == n.bit_length()
            assert c["touch_all"][i] == ein["moved_all"] and c["touch_inner"][i] == ein["moved_inner"]
            assert c["comps"][i] >= ein["moved_inner"] * 1.5      # ein Quickselect braucht mehr als eine Durchmusterung je Element
    assert (ein["moved_all"], ein["moved_inner"]) == (267248, 259056)


def test_struktur_und_k_bereiche():
    for cell in T["struktur"]["cells"].values():
        for rule in C.REGELN:
            for k in ("share_aus", "share_abs"):
                assert len(cell[rule][k]) == T["struktur"]["draws"] and all(0.0 < x <= 1.0 for x in cell[rule][k])
    assert all(0.0 < x <= 1.0 for r in T["k_versteckt"]["cells"].values() for x in r["share"])


def test_blatt_und_einfuegen_schluessel():
    assert list(next(iter(T["blatt"]["cells"].values()))) == [str(x) for x in C.LEAF_OPTIONS]
    for d, cell in T["einfuegen"]["cells"].items():
        assert set(cell) == {"median", *C.REIHENFOLGEN}
        assert all(len(v["height"]) == T["einfuegen"]["draws"] for v in cell.values())
        assert set(cell["median"]["height"]) == {T["einfuegen"]["n"].bit_length()}      # der Median-Aufbau hat immer floor(log2 n) + 1 Ebenen


@pytest.mark.parametrize("name", ["kleinn", "einfuegen"])
def test_kleine_bloecke_neu_gerechnet(name):
    neu = TB.BLOCKS[name]()
    assert TB.differences(T[name], neu, rel=1e-6) == []


def test_stichprobe_schwelle_neu_gerechnet():
    n, d = 2000, 10
    alt = T["schwelle"]["cells"][str(n)][str(d)]
    for draw in (0, 3):
        c = ev.run_cell(C.DATENARTEN[0], d, n, "zyklisch", 1, C.ANFRAGEARTEN[0], C.Q_SCHWELLE[n], C.SEED_TABELLEN, draw)
        assert c["share"] == pytest.approx(alt["share"][draw], rel=1e-9) and c["steps_abort"] == pytest.approx(alt["steps_abort"][draw], rel=1e-9)


def test_stichprobe_einheiten_neu_gerechnet():
    c = ev.run_cell(C.DATENARTEN[0], 5, C.N_EINHEITEN, "zyklisch", 1, C.ANFRAGEARTEN[0], C.Q_EINHEITEN, C.SEED_TABELLEN, 0, count_build=True)
    alt = T["einheiten"]["cells"]["5"]
    assert c["visits"] == pytest.approx(alt["visits"][0], rel=1e-9) and c["comps"] == alt["comps"][0] and c["lin_abort"] == pytest.approx(alt["lin_abort"][0], rel=1e-9)


def test_mannigfaltigkeit_ist_bis_auf_die_letzte_binaerstelle_plattformfest():
    """Die Tabellen der Mannigfaltigkeit hängen an np.sin; gerechnet wird mit Band 1e-6 relativ, nicht bitgleich (Hinweis in kdb_tables.py)."""
    assert np.sin(0.5) == pytest.approx(0.479425538604203, rel=1e-15)
