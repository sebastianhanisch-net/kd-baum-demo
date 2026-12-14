"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier. Ein Verdikt ist eine reine Funktion (Art, Text)."""

import pytest

import kdb_constants as C
import kdb_evaluation as ev

NAMES = list("ABCDEF")


def _norm(text):
    """Tausendertrenner (geschützte und schmale Leerzeichen) auf gewöhnliche Leerzeichen."""
    return text.replace(" ", " ").replace(" ", " ")


# --- Experiment 1 -----------------------------------------------------------------------------------------------------------------------------
def test_verdikt_eine_anfrage_vorteil():
    kind, text = ev.verdict_one_query(6, 4, 1.0, 1, 1, NAMES)
    assert kind == "success"
    assert "4 von 6 Punkten" in text and "Abstand 1,00" in text and "denselben Punkt wie die lineare Suche" in text and "Knotenbesuche" in text


def test_verdikt_eine_anfrage_alle_besucht_ist_kein_vorteil():
    kind, text = ev.verdict_one_query(6, 6, 4.25, 2, 2, NAMES)
    assert kind == "warning" and "alle 6 Punkte" in text and "kein Vorteil" in text and "Abstand 2,06" in text


def test_verdikt_eine_anfrage_gleichstand_nennt_beide_punkte():
    kind, text = ev.verdict_one_query(6, 3, 2.0, 4, 2, NAMES)
    assert "Punkt E statt C" in text and "Gleichstand" in text and "denselben Punkt" not in text


# --- Q*-Lesarten ------------------------------------------------------------------------------------------------------------------------------
def test_qstar_lesarten_handwerte():
    r = ev.q_star_readings(n=100, d=2, visits=20, steps_full=100, steps_abort=140, lin_abort=150, comps=60, moved_all=300)
    assert r == {"A": pytest.approx(300 / 80), "B": pytest.approx(60 / 100), "C": pytest.approx(60 / 50), "D": pytest.approx(60 / 10)}


def test_qstar_nie_wenn_der_baum_nicht_billiger_ist():
    r = ev.q_star_readings(n=100, d=2, visits=100, steps_full=300, steps_abort=150, lin_abort=150, comps=60, moved_all=300)
    assert r["A"] is None and r["B"] is None and r["C"] is None and r["D"] is None
    r = ev.q_star_readings(n=100, d=2, visits=99, steps_full=199, steps_abort=149, lin_abort=150, comps=60, moved_all=300)
    assert r["A"] == pytest.approx(300.0) and r["B"] == pytest.approx(60.0) and r["C"] is None and r["D"] == pytest.approx(60.0)


def _qrow(**kw):
    base = {"draws": 5}
    for k in "ABCD":
        base[k] = {"nie": 0, "mean": None, "lo": None, "hi": None}
    base.update(kw)
    return base


def test_verdikt_qstar_spanne_und_nie():
    row = _qrow(A={"nie": 0, "mean": 3.0, "lo": 2.5, "hi": 3.5}, B={"nie": 0, "mean": 50.0, "lo": 40.0, "hi": 60.0}, C={"nie": 5, "mean": None, "lo": None, "hi": None}, D={"nie": 0, "mean": 12.0, "lo": 10.0, "hi": 14.0})
    kind, text = ev.verdict_qstar(10, row)
    assert kind == "info" and "zwischen 3,0 und 50,0 Anfragen" in text and "in Lesart C nie" in text and "n = 20 000" in _norm(text)
    assert "A: 3,0 (je Ziehung 2,5 bis 3,5)" in text and "C: nie" in text and "gemittelt über 5 Ziehungen" in text


def test_verdikt_qstar_teilweise_nie_wird_benannt():
    row = _qrow(B={"nie": 2, "mean": 40.0, "lo": 30.0, "hi": 50.0})
    kind, text = ev.verdict_qstar(14, row)
    assert "B: 40,0 (je Ziehung 30,0 bis 50,0; in 2 von 5 Ziehungen nie)" in text and "Q* = 40,0 Anfragen" in text and "in Lesart A, C, D nie" in text


def test_verdikt_qstar_gemittelte_kosten_ohne_q_aber_einzelne_ziehungen():
    row = _qrow(D={"nie": 4, "mean": None, "lo": 100.0, "hi": 100.0, "n_fin": 1}, A={"nie": 0, "mean": 5.0, "lo": 4.0, "hi": 6.0})
    kind, text = ev.verdict_qstar(20, row)
    assert "D: nie (nur 1 von 5 Ziehungen mit Q*: 100,0 bis 100,0)" in text


def test_verdikt_qstar_nie_in_allen_lesarten():
    kind, text = ev.verdict_qstar(20, _qrow())
    assert kind == "warning" and "Q* = nie" in text and "d = 20" in text


# --- Zeit -------------------------------------------------------------------------------------------------------------------------------------
def test_verdikt_zeit_schwellen_und_benennung():
    k, t = ev.verdict_zeit([0.4, 0.5, 0.99], 10, 5000)
    assert k == "success" and "scipy cKDTree" in t and "nicht der gezeigte" in t and "in jeder Wiederholung schneller" in t
    k, t = ev.verdict_zeit([1.0, 0.5], 10, 5000)       # größter Wert genau 1: nicht unter 1
    assert k == "info" and "Nicht unterscheidbar" in t
    k, t = ev.verdict_zeit([1.6, 2.0, 3.0], 30, 5000)
    assert k == "warning" and "langsamer" in t
    k, t = ev.verdict_zeit([1.5, 2.0], 30, 5000)       # kleinster Wert genau 1,5: nicht darüber
    assert k == "info"
    k, t = ev.verdict_zeit([0.7, 1.3], 30, 5000)
    assert k == "info" and "kleinster Wert 0,70" in t and "größter 1,30" in t and "über 2 Wiederholungen" in t


# --- Struktur ---------------------------------------------------------------------------------------------------------------------------------
def _cell(share, visits, n=1000):
    return {"share": share, "visits": visits, "visits_se": 0.02 * visits}


def test_verdikt_struktur_gleichverteilt_kein_unterschied():
    kind, text = ev.verdict_structure(_cell(0.30, 300), _cell(0.31, 310), "gleichverteilt", 10, 1000, "zyklisch", 30)
    assert kind == "info" and "kein Unterschied" in text and "30,0 %" in text and "31,0 %" in text and "Teilungsregel zyklisch" in text and "Knotenbesuche" in text


def test_verdikt_struktur_abseits_warnt():
    kind, text = ev.verdict_structure(_cell(0.01, 10), _cell(0.90, 900), "Mannigfaltigkeit", 50, 1000, "Spannweite", 30)
    assert kind == "warning" and "hilft nur Anfragen aus den Daten" in text and "1,0 %" in text and "90,0 %" in text and "Datenart Mannigfaltigkeit" in text


def test_verdikt_struktur_ohne_warnung_bei_mittleren_werten():
    kind, text = ev.verdict_structure(_cell(0.20, 200), _cell(0.60, 600), "20 Cluster", 10, 1000, "zyklisch", 30)
    assert kind == "info" and "hilft nur" not in text


# --- Regel -------------------------------------------------------------------------------------------------------------------------------------
def test_verdikt_regel_mit_und_ohne_verteilung():
    live = {("zyklisch", 1): {"visits": 12.0}, ("Spannweite", 1): {"visits": 10.0}}
    kind, text = ev.verdict_tuning(live, "20 Cluster", 10, 2000, "aus den Daten", [1.1, 1.2, 0.9, 1.3])
    assert kind == "info" and "zyklisch ÷ Spannweite = 1,20" in text and "in 3 von 4" in text and "Faktor 0,90 bis 1,30" in text and "Blattgröße 1" in text
    kind, text = ev.verdict_tuning(live, "20 Cluster", 10, 2000, "aus den Daten", None)
    assert "keine Verteilung über Ziehungen" in text
    live = {("zyklisch", 1): {"visits": 10.4}, ("Spannweite", 1): {"visits": 10.0}}
    assert "Kein Unterschied" in ev.verdict_tuning(live, "gleichverteilt", 5, 2000, "aus den Daten", None)[1]


def test_blattsatz():
    s = ev.leaf_sentence({"visits": 12.34, "dists": 100.0, "steps_full": 1234.0, "steps_abort": 456.0}, 8)
    assert "Blattgröße 8" in s and "Knotenbesuche 12,3" in s and "Abstandsberechnungen 100,0" in s and "ohne Abbruch 1234" in s and "mit Abbruch 456" in s


# --- Einfügen ---------------------------------------------------------------------------------------------------------------------------------
def test_verdikt_einfuegen_schwelle_zwei():
    r = {"draws": 3, "ins_height": 20.0, "median_height": 10.0, "ins_visits": 30.0, "median_visits": 15.0}
    kind, text = ev.verdict_insertion(r, 2, 1000, "sortiert nach x₀")
    assert kind == "warning" and "2,0-fach" in text and "Höhe (Ebenen) 20,0 gegen 10,0" in text and "30,0 gegen 15,0" in text and "Mittel über 3 Ziehungen" in text
    r["ins_height"] = 19.9
    assert ev.verdict_insertion(r, 2, 1000, "zufällig")[0] == "info"


# --- Dimension --------------------------------------------------------------------------------------------------------------------------------
def _tables_klein():
    cells = {str(n): {str(d): {"share": [0.2 if d < 6 else 0.8] * 2} for d in (2, 4, 6, 8)} for n in (2000, 8000)}
    return {"schwelle": {"n": [2000, 8000], "d": [2, 4, 6, 8], "draws": {"2000": 2, "8000": 2}, "q": {"2000": 5, "8000": 5}, "cells": cells}}


def test_schwelle_erstes_d_und_text():
    T = _tables_klein()
    rows, first = ev.schwelle_table(T)
    assert first == {2000: 6, 8000: 6} and rows[2000][0] == pytest.approx(0.2)
    assert ev.first_d_at_least([2, 4, 6], [0.1, 0.4, 0.5]) == 6 and ev.first_d_at_least([2, 4], [0.1, 0.49]) is None
    cell = {"share": 0.5, "visits_se": 10.0}
    kind, text = ev.verdict_dimension(cell, 10, 2000, "zyklisch", 30, T)
    assert kind == "warning" and "50,0 % der Punkte" in text and "Standardfehler 0,5 Prozentpunkte" in text and "n = 2000: d = 6" in text and "n = 8000: d = 6" in text
    kind, text = ev.verdict_dimension({"share": 0.499, "visits_se": 0.0}, 10, 2000, "zyklisch", 30, T)
    assert kind == "info" and "Koordinatenschritte" not in text      # ohne die Schrittzähler kein zweiter Satz
    cell = {"share": 0.25, "visits_se": 4.0, "steps_abort": 300.0, "lin_abort": 1200.0}
    kind, text = ev.verdict_dimension(cell, 5, 2000, "Spannweite", 30, T)
    assert "Teilungsregel Spannweite" in text and "Baum 300, lineare Suche 1200" in text and "beide Verfahren mit Abbruch" in text and "Baum = 25,0 % der linearen Suche" in text


def test_median_gerade_und_ungerade_anzahl():
    assert ev.median([3.0, 1.0, 2.0]) == 2.0 and ev.median([1.0, 2.0, 3.0, 10.0]) == 2.5 and ev.median([5.0]) == 5.0
    k, t = ev.verdict_zeit([0.7, 1.3], 30, 5000)
    assert "Median 1,00" in t


def test_teilungsebenen():
    assert ev.levels_split(2000) == 10 and ev.levels_split(1) == 0 and ev.levels_split(2) == 1


def test_formatierung():
    assert ev.pct(0.1234) == "12,3" and ev.fnum(None) == "nie" and ev.fnum(3.456, 2) == "3,46"
