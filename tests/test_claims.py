"""Zahlen der README und der App-Texte, nachgerechnet (DEMO-PLAYBOOK §4/§11a): jede Zahl der Befunde-Tabelle, der Lesart und der Korrekturen wird aus den eingefrorenen Tabellen
bzw. aus dem Kern neu berechnet, formatiert und als Teilsatz in der README gefunden. Ändert sich eine Messung oder ein Text, bricht genau dieser Test."""

from pathlib import Path

import numpy as np
import pytest

import kdb_algorithm as A
import kdb_constants as C
import kdb_evaluation as ev
import kdb_scenario as S
import kdb_tables as TB
import kdb_texts as TX
from kdb_stats import de, de_int, mean

ROOT = Path(__file__).resolve().parent.parent


def _norm(s):
    """Tausendertrenner (geschützte und schmale Leerzeichen) als gewöhnliches Leerzeichen."""
    return s.replace(" ", " ").replace(" ", " ")


README = _norm((ROOT / "README.md").read_text(encoding="utf-8")).replace("\\*", "*")      # Markdown-Maskierung Q\* wie in der App lesen
T = TB.load()


def has(snippet):
    snippet = _norm(snippet)
    assert snippet in README, f"nicht in der README: {snippet!r}"


def pc(x, digits=1):
    """Anteil als Prozentzahl mit Komma und Minuszeichen U+2212 (wie in der README), ohne Prozentzeichen."""
    return _norm(de(100.0 * x, digits)).replace("-", "−")


def num(x, digits=1):
    return _norm(de(x, digits)).replace("-", "−")


def N(n):
    return _norm(de_int(n))


@pytest.fixture(scope="module")
def Q():
    return ev.q_star_table(T)


# ----------------------------------------------------------------------------------------------------------------------- Handbeispiel
def test_handbeispiel():
    P = S.step_points(6, 35)
    t = A.build_tree(P, "zyklisch", 1)
    r = A.nearest(t, (6.0, 4.0))
    lin = A.linear_nearest(P, (6.0, 4.0))
    _r, ev_ = A.nearest_trace(t, (6.0, 4.0))
    order = ", ".join("ABCDEF"[p] for e in ev_ if e["art"] == "besuch" for p in e["punkte"])
    has(f"der Baum besucht {r.visits} von 6 Punkten ({order}), Abstand {int(r.dist2 ** 0.5)}; Koordinatenschritte {r.steps_full} ohne und {r.steps_abort} mit Abbruch gegen {lin[2]} und {lin[3]} der linearen Suche")
    r = A.nearest(t, (8.5, 4.0))
    lin = A.linear_nearest(P, (8.5, 4.0))
    has(f"alle {r.visits} Punkte besucht, Koordinatenschritte {r.steps_full} und {r.steps_abort} gegen {lin[2]} und {lin[3]}")
    assert (t.touch_all, t.touch_inner) == (14, 11)
    has("Aufbauelemente 14 und 11")


# ----------------------------------------------------------------------------------------------------------------------- Schwelle
def test_schwelle_erstes_d():
    rows, first = ev.schwelle_table(T)
    has("; ".join(f"n = {N(n)}: d = {first[n]}" for n in T["schwelle"]["n"]))
    ds = T["schwelle"]["d"]
    r2000 = rows[2000]
    has("; ".join(f"d = {d}: {pc(r2000[ds.index(d)])} %" for d in (2, 8, 10, 16)))
    assert [T["schwelle"]["draws"][str(n)] for n in T["schwelle"]["n"]] == [10, 6, 4, 3]
    assert [T["schwelle"]["q"][str(n)] for n in T["schwelle"]["n"]] == [100, 60, 40, 30]
    # Planzahl der Vormessung (erstes d bei 10, 12, 14, 14): innerhalb eines Rasterschritts
    assert list(first.values()) == [10, 12, 14, 14]
    # Wiederkehrende Zahlen der Lesart
    has("n = 2000 schon 67,2 %")


def test_anteil_bei_n20000():
    ein = T["einheiten"]
    n = ein["n"]
    sh = {int(d): mean(c["visits"]) / n for d, c in ein["cells"].items()}
    span = (min(ein["cells"]["10"]["visits"]) / n, max(ein["cells"]["10"]["visits"]) / n)
    has(f"d = 2: {pc(sh[2])} %; d = 5: {pc(sh[5])} %; d = 10: {pc(sh[10])} % (je Ziehung {pc(span[0])} bis {pc(span[1])} %); d = 14: {pc(sh[14])} %; d = 20: {pc(sh[20])} %")
    has(f"liegt bei {pc(sh[10])} % ({pc(span[0])} bis {pc(span[1])} % je Ziehung; Planung und Vormessung nannten 18,7 % und 18,1 %)")
    has(f"0,1 % der Knoten bei d = 2), bei mittlerer wenig (d = 10: {pc(sh[10])} %")
    has(f"bei hoher nichts (d = 20: {pc(sh[20])} %)")
    assert ein["draws"] == 8 and ein["q"] == 60 and n == 20000


# ----------------------------------------------------------------------------------------------------------------------- Zähleinheiten, Abbruch
def test_schritte_beide_mit_abbruch(Q):
    has("; ".join(f"d = {d}: {pc(Q[d]['steps_abort'] / Q[d]['lin_abort'])} %" for d in (2, 5, 10, 14, 20)))


def test_schritte_beide_ohne_abbruch(Q):
    has("; ".join(f"d = {d}: {pc(Q[d]['steps_full'] / Q[d]['lin_full'])} %" for d in (10, 14, 20)))


def test_vorsprung_n20000_d10():
    c = T["einheiten"]["cells"]["10"]
    a = ev.vorsprung(c, "steps_full")
    b = ev.vorsprung(c, "steps_abort")
    has(f"Mittel {pc(mean(a))} % (je Ziehung {pc(min(a))} bis {pc(max(a))} %)")
    has(f"Mittel {pc(mean(b))} % ({pc(min(b))} bis {pc(max(b))} %)")
    has(f"Vorsprung bei n = 20 000, d = 10 im Mittel {pc(mean(a))} % (nur die lineare Suche bricht ab; je Ziehung {pc(min(a))} bis {pc(max(a))} %) und {pc(mean(b))} % (beide)")
    has(f"{pc(mean(a))} % (nur die lineare Suche bricht ab")
    # 13 % der Planung war eine Ziehung: die Spanne umfasst 13 %
    assert min(a) < 0.13 < max(a)


def test_vorsprung_n2000_d10():
    c = T["kleinn"]["cells"]["2000|10"]
    fac = mean(c["steps_full"]) / mean(c["lin_abort"])
    b = ev.vorsprung(c, "steps_abort")
    has(f"der Baum braucht das {num(fac, 1)}-Fache; beide brechen ab: Vorsprung {pc(mean(b))} % ({pc(min(b))} bis {pc(max(b))} %)")
    has(f"bei n = 2000, d = 10 um das {num(fac, 1)}-Fache; darf auch der Baum abbrechen, gewinnt er um {pc(mean(b))} %")
    has(f"bei n = 2000, d = 10 verliert der Baum im ersten Fall und gewinnt {pc(mean(b))} % im zweiten")
    assert len(c["share"]) == 5


def test_vorsprung_n20000_d14_d20():
    b14 = ev.vorsprung(T["einheiten"]["cells"]["14"], "steps_abort")
    b20 = ev.vorsprung(T["einheiten"]["cells"]["20"], "steps_abort")
    has(f"d = 14: Vorsprung {pc(mean(b14))} % ({pc(min(b14))} bis {pc(max(b14))} %); d = 20: {pc(mean(b20))} % ({pc(min(b20))} bis {pc(max(b20))} %): gleichauf bis schlechter")
    has(f"bei d = 14 liegen beide gleichauf ({pc(mean(b14))} %)")


def test_gegenprobe_kleines_d():
    ks = ev.kleinn_summary(T)
    klein = [r for r in ks if r["d"] in (2, 5)]
    assert len(klein) == 6 and sum(r["wins_abort"] for r in klein) == sum(r["draws"] for r in klein) == 30
    voraus = {(r["n"], r["d"]): mean(ev.vorsprung(T["kleinn"]["cells"][f"{r['n']}|{r['d']}"], "steps_abort")) for r in klein}
    lo, hi = min(voraus, key=voraus.get), max(voraus, key=voraus.get)
    has(f"in allen 6 Zellen und 30 von 30 Ziehungen braucht der Baum weniger Schritte; kleinster Vorsprung {pc(voraus[lo])} % (n = {lo[0]}, d = {lo[1]}), größter {pc(voraus[hi])} % (n = {N(hi[0])}, d = {hi[1]})")
    r = next(x for x in ks if (x["n"], x["d"]) == (100, 5))
    v = mean(ev.vorsprung(T["kleinn"]["cells"]["100|5"], "steps_full"))
    has(f"Baum {num(r['steps_full'], 0)} gegen {num(r['lin_abort'], 0)} Schritte: in {r['wins_full_vs_abort']} von {r['draws']} Ziehungen vorn, Vorsprung im Mittel {pc(v)} %")
    has(f"n = 100, d = 5 kein Vorteil mehr nachweisbar ({num(r['steps_full'], 0)} gegen {num(r['lin_abort'], 0)} Schritte)")
    vor = ev.vorsprung(T["kleinn"]["cells"]["100|5"], "steps_full")
    has(f"Vorsprung im Mittel {pc(v)} % (Ziehungen {pc(min(vor))} bis +{pc(max(vor))} %): von null nicht unterscheidbar")
    r = next(x for x in ks if (x["n"], x["d"]) == (100, 10))
    has(f"Baum {num(r['steps_abort'], 1)} gegen {num(r['lin_abort'], 1)} Schritte der linearen Suche: gleichauf (in {r['wins_abort']} von {r['draws']} Ziehungen vorn)")
    has("in allen 30 Ziehungen der 6 Zellen n = 100, 400, 2000 × d = 2, 5")
    # Absolutwort: „gewinnt der Baum immer“ steht in der README genau einmal, als zitierte Planaussage mit ihrer Korrektur
    assert README.count("gewinnt der Baum immer") == 1


# ----------------------------------------------------------------------------------------------------------------------- Aufbau und Q*
def test_aufbauelemente():
    assert (A.build_elements(20000, 1, True), A.build_elements(20000, 1, False)) == (267248, 259056)
    assert (A.build_elements(2000, 1, True), A.build_elements(2000, 1, False)) == (19964, 18987)
    has("267 248 mit Blättern, 259 056 nur Teilmengen mit mehr als einem Punkt; n = 2000: 19 964 und 18 987")
    assert T["einheiten"]["moved_all"] == 267248 and T["einheiten"]["moved_inner"] == 259056
    has("Aufbauelemente 19 964 und 267 248")


def test_aufbauvergleiche(Q):
    comps = {d: Q[d]["comps"] for d in Q}
    lo, hi = min(comps, key=comps.get), max(comps, key=comps.get)
    has(f"{N(comps[lo])} (d = {lo}) bis {N(comps[hi])} (d = {hi})")


def test_qstar_lesarten(Q):
    def q(d, k):
        return "nie" if Q[d][k]["mean"] is None else num(Q[d][k]["mean"], 1)

    r10 = Q[10]
    has(f"d = 10 (aus den gemittelten Kosten) | A {q(10, 'A')}; B {q(10, 'B')}; C {q(10, 'C')} (in {r10['C']['nie']} von {r10['draws']} Ziehungen nie); D {q(10, 'D')} Anfragen".replace("d = 10 (aus den gemittelten Kosten) | ", ""))
    has(f"d = 2: A {q(2, 'A')}; B {q(2, 'B')}; C {q(2, 'C')}; D {q(2, 'D')}; d = 5: A {q(5, 'A')}; B {q(5, 'B')}; C {q(5, 'C')}; D {q(5, 'D')}")
    n_fin = Q[20]["D"]["n_fin"]
    has(f"d = 14: A {q(14, 'A')}; B {q(14, 'B')}; C {q(14, 'C')}; D {q(14, 'D')}; d = 20: A {q(20, 'A')}; B und C nie, D nie (nur {n_fin} von {Q[20]['draws']} Ziehungen mit Q*)")
    assert q(20, "B") == q(20, "C") == q(20, "D") == "nie" and q(14, "C") == "nie"
    has(f"nach {q(10, 'B')} bis {q(10, 'C')} Anfragen (d = 10)")
    has(f"in den anderen bei {num(r10['C']['lo'], 1)} bis {num(r10['C']['hi'], 1)}")
    # die Lesarten stimmen mit den Definitionen überein (Handwerte stehen in test_verdicts)
    n = T["einheiten"]["n"]
    assert Q[10]["A"]["mean"] == pytest.approx(T["einheiten"]["moved_all"] / (n - Q[10]["visits"]))


def test_qstar_nie_zaehlung(Q):
    # der Text der Annahmen-Tabelle
    F = ev.facts(T)
    text = TX.assumptions_markdown(F)
    assert f"in Lesart D hat nur {Q[20]['D']['n_fin']} von {Q[20]['draws']} Ziehungen eines" in text


# ----------------------------------------------------------------------------------------------------------------------- Struktur
def test_struktur_anfragen():
    st = ev.struktur_summary(T)
    z = lambda key, kind: st[key]["zyklisch"][kind]  # noqa: E731
    has(f"20 Cluster: d = 10 {pc(z('20 Cluster|10', 'aus'))} %, d = 50 {pc(z('20 Cluster|50', 'aus'))} %; Mannigfaltigkeit (k = 2): d = 10 {pc(z('Mannigfaltigkeit|10', 'aus'))} %, d = 50 {pc(z('Mannigfaltigkeit|50', 'aus'))} %; gleichverteilt d = 10: {pc(z('gleichverteilt|10', 'aus'))} %")
    has(f"20 Cluster: d = 10 {pc(z('20 Cluster|10', 'abs'))} %, d = 50 {pc(z('20 Cluster|50', 'abs'))} %; Mannigfaltigkeit: d = 10 {pc(z('Mannigfaltigkeit|10', 'abs'))} %, d = 50 {pc(z('Mannigfaltigkeit|50', 'abs'))} %; gleichverteilt d = 10: {pc(z('gleichverteilt|10', 'abs'))} % (kein Unterschied)")
    assert abs(z("gleichverteilt|10", "aus") - z("gleichverteilt|10", "abs")) < 0.03
    sp = lambda key, kind: st[key]["Spannweite"][kind]  # noqa: E731
    has(f"20 Cluster d = 50: Spannweite {pc(sp('20 Cluster|50', 'aus'))} % ({pc(sp('20 Cluster|50', 'aus_lo'))} bis {pc(sp('20 Cluster|50', 'aus_hi'))} %), zyklisch {pc(z('20 Cluster|50', 'aus'))} % ({pc(z('20 Cluster|50', 'aus_lo'))} bis {pc(z('20 Cluster|50', 'aus_hi'))} %)")
    has(f"Mannigfaltigkeit d = 50: Spannweite {pc(sp('Mannigfaltigkeit|50', 'aus'))} % ({pc(sp('Mannigfaltigkeit|50', 'aus_lo'))} bis {pc(sp('Mannigfaltigkeit|50', 'aus_hi'))} %), zyklisch {pc(z('Mannigfaltigkeit|50', 'aus'))} % ({pc(z('Mannigfaltigkeit|50', 'aus_lo'))} bis {pc(z('Mannigfaltigkeit|50', 'aus_hi'))} %)")
    has(f"Spannweite {pc(sp('20 Cluster|50', 'aus'))} % und {pc(sp('Mannigfaltigkeit|50', 'aus'))} %, zyklisch {pc(z('20 Cluster|50', 'aus'))} % und {pc(z('Mannigfaltigkeit|50', 'aus'))} %")
    # Anfragen abseits: bei Struktur im Mittel mindestens 70 % der Knoten (beide Regeln), kleinster Einzelwert 65,9 %
    abseits = [st[k][rule]["abs"] for k in st if not k.startswith("gleich") for rule in C.REGELN]
    assert min(abseits) >= 0.70
    has(f"besuchen wieder {pc(min(z(k, 'abs') for k in st if not k.startswith('gleich')))} bis 100 % der Knoten (Regel zyklisch)")
    assert max(z(k, "abs") for k in st if not k.startswith("gleich")) == 1.0
    assert st["20 Cluster|10"]["Spannweite"]["abs_lo"] < 0.66      # Einzelwert der Zelle (Regel Spannweite): kein Absolutwort „mindestens 66 %“ in der README
    assert "mindestens 66 %" not in README
    assert T["struktur"]["draws"] == 8 and T["struktur"]["q"] == 40 and T["struktur"]["k"] == 2


def test_regel_verhaeltnisse():
    st = ev.struktur_summary(T)
    teile = []
    for key, label in (("20 Cluster|10", "20 Cluster d = 10"), ("20 Cluster|50", "d = 50"), ("Mannigfaltigkeit|10", "Mannigfaltigkeit d = 10"), ("Mannigfaltigkeit|50", "d = 50"), ("gleichverteilt|10", "gleichverteilt d = 10")):
        r = st[key]["ratios"]
        k = sum(1 for x in r if x > 1.0)
        zusatz = f"in {k} von 8 größer als 1" if key == "20 Cluster|10" else f"{k} von 8"       # die erste Angabe der Zeile erklärt die Zählung
        teile.append(f"{label}: {num(min(r), 2)} bis {num(max(r), 2)} ({zusatz})")
    has("; ".join(teile))
    has(f"{num(min(st['20 Cluster|10']['ratios']), 2)} bis {num(max(st['20 Cluster|10']['ratios']), 2)} bzw. {num(min(st['gleichverteilt|10']['ratios']), 2)} bis {num(max(st['gleichverteilt|10']['ratios']), 2)}")
    assert all(x > 1.0 for x in st["Mannigfaltigkeit|10"]["ratios"] + st["Mannigfaltigkeit|50"]["ratios"])


def test_k_versteckt():
    rows, g = ev.k_summary(T)
    by = {r["k"]: r for r in rows}
    has(f"k = 1: {pc(by[1]['share'])} %; k = 2: {pc(by[2]['share'])} %; k = 3: {pc(by[3]['share'])} %; k = 5: {pc(by[5]['share'])} %; k = 8: {pc(by[8]['share'])} %; k = 12 und 20: {pc(by[12]['share'])} %")
    assert by[12]["share"] == by[20]["share"] == 1.0
    has(f"{pc(g['share'])} % ({pc(g['lo'])} bis {pc(g['hi'])} %) gegen {pc(by[8]['share'])} % bei k = 8")
    has(f"(k = 8 von 50: {pc(by[8]['share'])} %, gleichverteilt d = 8: {pc(g['share'])} %)")
    has(f"gemessen (n = 20 000, Regel Spannweite): {pc(by[8]['share'])} % gegen {pc(g['share'])} %")
    assert T["k_versteckt"]["d"] == 50 and T["k_versteckt"]["n"] == 20000 and T["k_versteckt"]["draws"] == 4


# ----------------------------------------------------------------------------------------------------------------------- Blattgröße
def test_blattgroesse():
    bs = ev.blatt_summary(T)
    for key, rr in bs.items():
        v = [r["visits"] for r in rr]
        dd = [r["dists"] for r in rr]
        assert v == sorted(v, reverse=True) and dd == sorted(dd), key
    g = bs["gleichverteilt|10"]
    has(f"Besuche {num(g[0]['visits'], 1)} → {num(g[-1]['visits'], 1)}; Abstandsberechnungen {num(g[0]['dists'], 1)} → {num(g[-1]['dists'], 1)}")
    argmin = lambda rr, k: min(rr, key=lambda r: r[k])["leaf"]  # noqa: E731
    assert [argmin(bs[k], "steps_full") for k in bs] == [2, 2, 1]
    assert [argmin(bs[k], "steps_abort") for k in bs] == [4, 16, 2]
    red = max(1 - min(r["steps_abort"] for r in rr) / rr[0]["steps_abort"] for rr in bs.values())
    has(f"höchstens {pc(red)} % unter Blattgröße 1")
    has("ohne Abbruch liegt das Minimum bei Blattgröße 2 (gleichverteilt d = 10, 20 Cluster d = 20) bzw. 1 (Mannigfaltigkeit d = 50); mit Abbruch bei 4, 16 und 2")
    assert T["blatt"]["draws"] == 3 and T["blatt"]["q"] == 50


# ----------------------------------------------------------------------------------------------------------------------- Einfügen
def test_einfuegen():
    es = ev.einfuegen_summary(T)

    def zeile(d, name, with_range=True):
        v = es[d][name]
        h = num(v["height"], 1)
        if with_range:
            h += f" ({int(v['height_lo'])} bis {int(v['height_hi'])})"
        return h, num(v["visits"], 1)

    m2 = es["2"]["median"]
    z, x, s = zeile("2", "zufällig"), zeile("2", "sortiert nach x₀"), zeile("2", "sortiert nach Summe")
    has(f"Median {int(m2['height'])} und {num(m2['visits'], 1)}; zufällig {z[0]} und {z[1]}; nach x₀ sortiert {x[0]} und {x[1]}; nach Summe sortiert {s[0]} und {s[1]}")
    m5 = es["5"]["median"]
    z, x, s = zeile("5", "zufällig"), zeile("5", "sortiert nach x₀"), zeile("5", "sortiert nach Summe")
    has(f"Median {int(m5['height'])} und {num(m5['visits'], 1)}; zufällig {z[0]} und {z[1]}; nach x₀ {x[0]} und {x[1]}; nach Summe {s[0]} und {s[1]}")
    zuf = [es[d]["zufällig"]["height"] for d in es]
    sor = [es[d][name]["height"] for d in es for name in ("sortiert nach x₀", "sortiert nach Summe")]
    assert max(sor) == es["2"]["sortiert nach Summe"]["height"]
    has(f"höher als die {int(es['2']['median']['height'])} Ebenen des Median-Aufbaus: zufällig {num(min(zuf), 1)} bis {num(max(zuf), 1)}, sortiert {num(min(sor), 1)} bis {num(max(sor), 1)} "
        f"(n = 3000, d = 2 und 5; der Höchstwert {num(max(sor), 1)} gilt für d = 2, nach der Koordinatensumme sortiert)")
    assert T["einfuegen"]["n"] == 3000 and T["einfuegen"]["draws"] == 5 and T["einfuegen"]["q"] == 100
    # die Höhe wächst stärker als die Zahl der Besuche (in beiden d und in beiden sortierten Reihenfolgen)
    for d in es:
        for name in ("sortiert nach x₀", "sortiert nach Summe"):
            assert es[d][name]["height"] / es[d]["median"]["height"] > es[d][name]["visits"] / es[d]["median"]["visits"]


# ----------------------------------------------------------------------------------------------------------------------- Texte der App
def test_lesart_q_spanne(Q):
    qs = [Q[10][k]["mean"] for k in "ABCD"]
    has(f"nach {num(min(qs), 1)} bis {num(max(qs), 1)} Anfragen (d = 10); bei d = 20 ergeben die gemittelten Kosten der Lesarten B, C und D kein Q* (Lesart A, Einheiten gemischt: {num(Q[20]['A']['mean'], 1)})")


def test_assumptions_table_numbers_come_from_tables():
    F = ev.facts(T)
    text = _norm(TX.assumptions_markdown(F))
    st = F["struktur"]
    assert f"{de(100 * st['Mannigfaltigkeit|50']['Spannweite']['aus'], 1)} % der Knoten bei Anfragen aus den Daten gegen {de(100 * st['Mannigfaltigkeit|50']['Spannweite']['abs'], 0)} % abseits" in text
    assert f"bei k = 8 {de(100 * F['k_rows'][8]['share'], 1)} %" in text
    assert f"{de(F['einf']['2']['sortiert nach Summe']['height'], 0)} Ebenen gegen {de(F['einf']['2']['median']['height'], 0)} beim Median-Aufbau" in text
    assert "n = 2000: d = 10, n = 8000: d = 12, n = 32 000: d = 14, n = 128 000: d = 14" in text


# ----------------------------------------------------------------------------------------------------------------------- Presets (Hilfetexte)
def _share(preset, kind=None):
    p = C.PRESETS[preset]
    art = p.get("daten", C.DEFAULT_DATEN)
    kind = kind or p.get("anfragen", C.DEFAULT_ANFRAGEN)
    return ev.run_cell(art, p.get("d_dim", C.DEFAULT_D), p.get("n_dim", C.DEFAULT_N), "zyklisch", 1, kind, C.DEFAULT_Q_ANZ, C.DEFAULT_SEED, 0, p.get("k_versteckt", C.DEFAULT_K))["share"]


def test_preset_hilfetexte():
    h = C.PRESET_HELP
    # Sechs Punkte von Hand: 4 von 6, Gleichstand bei der Wurzel
    P = S.step_points(6, 35)
    t = A.build_tree(P, "zyklisch", 1)
    res, events = A.nearest_trace(t, (6.0, 4.0))
    assert res.visits == 4 and "besucht 4 von 6 Punkten" in h["Sechs Punkte von Hand"]
    assert any(e["art"] == "schnitt" and e["t2"] == e["best"] for e in events) and "bei Gleichstand abgeschnitten" in h["Sechs Punkte von Hand"]
    assert C.DEFAULT_D == 5 and C.DEFAULT_N == 2000 and "d = 5, n = 2 000" in h["Sechs Punkte von Hand"]
    assert _share("Karte mit Depots (d=2)") < 0.05 and "weniger als 5 %" in h["Karte mit Depots (d=2)"]
    assert _share("Tour-Kennzahlen (d=10)") > 0.5 and "mehr als die Hälfte" in h["Tour-Kennzahlen (d=10)"]
    assert _share("Hohe Dimension, gleichverteilt (d=30)") > 0.99 and "mehr als 99 %" in h["Hohe Dimension, gleichverteilt (d=30)"]
    assert _share("Zwanzig Tourtypen (d=50)") < 0.10 and "weniger als 10 %" in h["Zwanzig Tourtypen (d=50)"]
    assert _share("Zwei Treiber (d=50)") < 0.03 and "weniger als 3 %" in h["Zwei Treiber (d=50)"]
    assert _share("Anfrage abseits der Daten") > 0.90 and "mehr als 90 %" in h["Anfrage abseits der Daten"]
    assert C.PRESETS["Karte mit Depots (d=2)"]["n_schritt"] == 60 and "60 erfundene Depots" in h["Karte mit Depots (d=2)"]


# ----------------------------------------------------------------------------------------------------------------------- Verbotene Wörter, Pflichtangaben
def test_verbotene_woerter_in_readme_und_texten():
    alles = README + _norm(TX.INTRO_MARKDOWN + TX.HOW_MARKDOWN + TX.FORMULAS_MARKDOWN + TX.ZEIT_HINWEIS + "".join(C.PRESET_HELP.values()))
    for wort in ("trägt", "tragen", "Schwanz", "läuft lokal", "Saatwert", "baut auf"):
        assert wort not in alles, wort
    assert "Zufalls-Seed" in README and "erfunden" in README and "keine Beratung" in README


def test_zeit_text_benennt_den_bibliotheksbaum():
    assert "scipy cKDTree" in TX.ZEIT_HINWEIS and "nicht der gezeigte Python-Baum" in TX.ZEIT_HINWEIS
    assert "obwohl" not in TX.ZEIT_HINWEIS


def test_raster_der_tabellen():
    assert T["einheiten"]["d"] == list(C.D_EINHEITEN) and T["schwelle"]["d"] == list(C.D_SCHWELLE)
    assert np.isclose(C.CLUSTER_STREUUNG, 0.03)
    has("Streuung 0,03 je Koordinate")
