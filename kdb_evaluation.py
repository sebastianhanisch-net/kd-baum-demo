"""Auswertung: Zellen (Daten + Anfragen + Baum + Zähler), Rechnung der Experimente, Q*-Lesarten und alle Verdikte als reine Funktionen `verdict_*(...) -> (Art, Text)`.

Entscheidungskriterien stehen vor den Läufen fest (README, „Befunde und Korrekturen“ und `tools/kdb_make_tables.py`): was die Läufe nicht reproduzieren, wird im Text geändert, nicht die Messung.
Jede Zahl in den Verdikten kommt aus der Rechnung oder aus der eingefrorenen Tabelle; jedes Verdikt nennt Zähleinheit, Teilungsregel, Datenart und Anfrageart im selben Satz (DEMO-PLAYBOOK 11a)."""

import math

import numpy as np

import kdb_algorithm as A
import kdb_constants as C
import kdb_scenario as S
from kdb_rng import SplitMix64
from kdb_stats import de, de_int, mean, se


# --------------------------------------------------------------------------------------------- Zellen
def _seeds(seed, draw, n, d, ai, k, ki=0):
    return (
        S.stream_seed(C.ZWECK_PARAMETER, seed, draw, d, ai, k),
        S.stream_seed(C.ZWECK_DATEN, seed, draw, n, d, ai, k),
        S.stream_seed(C.ZWECK_ANFRAGEN, seed, draw, n, d, ai, k, ki),
        S.stream_seed(C.ZWECK_PIVOT, seed, draw, n, d, ai, k),
    )


def _summarize(res, lins, n, d, size):
    """Kennzahlen je Anfrage, gemittelt über die Anfragen. `share` = Knotenbesuche ÷ Zahl der Knoten des Baums (bei Blattgröße 1 gleich n), `dist_share` = Abstandsberechnungen ÷ n."""
    visits = [r.visits for r in res]
    return {
        "visits": mean(visits), "visits_se": se(visits), "share": mean(visits) / size,
        "dists": mean([r.dists for r in res]), "dist_share": mean([r.dists for r in res]) / n, "splits": mean([r.splits for r in res]),
        "steps_full": mean([r.steps_full for r in res]), "steps_abort": mean([r.steps_abort for r in res]),
        "lin_full": n * d, "lin_abort": mean([lin[3] for lin in lins]),
        "all_visited": sum(1 for v in visits if v == n),
    }


def run_cells(art, d, n, rule, leaf, kinds, q, seed, draw=0, k=2, count_build=False):
    """Eine Ziehung: Daten, Baum (einmal), Anfragen je Anfrageart in `kinds`. Rückgabe {'height', 'size', 'touch_all', 'touch_inner', 'comps', 'kinds': {Art: Kennzahlen}}.
    Jede Suche wird gegen die lineare Suche geprüft (gleicher kleinster Abstand², sonst AssertionError): kein Ergebnis wird ungeprüft gezeigt."""
    ai = C.DATENARTEN.index(art)
    pseed, dseed, _q, pivseed = _seeds(seed, draw, n, d, ai, k)
    smp = S.Sampler(art, d, k, pseed)
    P = smp.sample(n, dseed)
    tree = A.build_tree(P, rule, leaf, count_rng=SplitMix64(pivseed) if count_build else None)
    out = {"height": tree.height(), "size": tree.size, "touch_all": tree.touch_all, "touch_inner": tree.touch_inner, "comps": tree.comps, "kinds": {}}
    for kind in kinds:
        ki = C.ANFRAGEARTEN.index(kind)
        Q = S.make_queries(smp, kind, q, _seeds(seed, draw, n, d, ai, k, ki)[2])
        res, lins = [], []
        for row in Q.tolist():
            r = A.nearest(tree, row)
            lin = A.linear_nearest(P, row)
            if r.dist2 != lin[1]:
                raise AssertionError(f"Baum und lineare Suche widersprechen sich ({r.dist2} gegen {lin[1]})")
            res.append(r)
            lins.append(lin)
        out["kinds"][kind] = _summarize(res, lins, n, d, tree.size)
    return out


def run_cell(art, d, n, rule="zyklisch", leaf=1, kind=None, q=C.DEFAULT_Q_ANZ, seed=C.DEFAULT_SEED, draw=0, k=2, count_build=False):
    """Eine Zelle mit einer Anfrageart: Kennzahlen als flaches Dict (siehe `_summarize`) samt Baumdaten."""
    kind = kind or C.ANFRAGEARTEN[0]
    r = run_cells(art, d, n, rule, leaf, (kind,), q, seed, draw, k, count_build)
    cell = dict(r["kinds"][kind])
    cell.update({key: r[key] for key in ("height", "size", "touch_all", "touch_inner", "comps")})
    return cell


def insertion_cell(d, n, art, q, seed, draw=0):
    """Experiment 6, eine Ziehung: Median-Aufbau (zyklisch) gegen Einfügen in der Reihenfolge `art`; gleichverteilte Daten, Anfragen aus derselben Verteilung.
    Rückgabe {'median': {'height', 'visits'}, 'einfuegen': {'height', 'visits'}} (Besuche = Mittel je Anfrage)."""
    smp = S.Sampler(C.DATENARTEN[0], d, 2, S.stream_seed(C.ZWECK_PARAMETER, seed, draw, d))
    P = smp.sample(n, S.stream_seed(C.ZWECK_DATEN, seed, draw, n, d, 0, 0))
    Q = S.make_queries(smp, C.ANFRAGEARTEN[0], q, S.stream_seed(C.ZWECK_ANFRAGEN, seed, draw, n, d, 0, 0, 0)).tolist()
    out = {}
    for name, tree in (("median", A.build_tree(P, "zyklisch", 1)), ("einfuegen", A.build_by_insertion(P, S.insertion_order(art, P, S.stream_seed(C.ZWECK_REIHENFOLGE, seed, draw, n, d))))):
        res = []
        for row in Q:
            r = A.nearest(tree, row)
            if r.dist2 != A.linear_nearest(P, row)[1]:
                raise AssertionError("Baum und lineare Suche widersprechen sich")
            res.append(r.visits)
        out[name] = {"height": tree.height(), "visits": mean(res)}
    return out


# --------------------------------------------------------------------------------------------- Q* (Experiment 5)
def q_star_readings(n, d, visits, steps_full, steps_abort, lin_abort, comps, moved_all):
    """Anfragen, ab denen sich der Aufbau lohnt (kleinste Zahl Q mit comps + Q·Baum < Q·linear), in vier Lesarten; None heißt „nie“ (Kosten je Anfrage im Baum nicht unter denen der Gegners).
    A  Vormessung V2: bewegte Elemente des Aufbaus ÷ (n − Knotenbesuche); die Einheiten sind gemischt (Elemente gegen eingesparte Besuche).
    B  Koordinatenschritte, beide ohne Abbruch: Aufbau-Vergleiche ÷ (n·d − Baum ohne Abbruch).
    C  Baum ohne Abbruch gegen lineare Suche mit Abbruch (nur die lineare Suche darf abbrechen; die Fassung der Vormessung): Aufbau-Vergleiche ÷ (lineare mit Abbruch − Baum ohne Abbruch).
    D  beide mit Abbruch: Aufbau-Vergleiche ÷ (lineare mit Abbruch − Baum mit Abbruch).
    Ein Quickselect-Vergleich zählt wie ein Koordinatenschritt (ein Koordinatenvergleich)."""

    def ratio(num, den):
        return num / den if den > 0 else None

    return {
        "A": ratio(moved_all, n - visits),
        "B": ratio(comps, n * d - steps_full),
        "C": ratio(comps, lin_abort - steps_full),
        "D": ratio(comps, lin_abort - steps_abort),
    }


LESARTEN = {
    "A": "A: bewegte Elemente ÷ eingesparte Knotenbesuche (Vormessung; Einheiten gemischt)",
    "B": "B: Koordinatenschritte, beide ohne Abbruch",
    "C": "C: Baum ohne, lineare Suche mit Abbruch",
    "D": "D: beide mit Abbruch",
}


def first_d_at_least(d_list, shares, threshold=0.5):
    """Erstes Raster-d mit Anteil ≥ threshold (None, wenn keines)."""
    for d, s in zip(d_list, shares):
        if s >= threshold:
            return d
    return None


# --------------------------------------------------------------------------------------------- Formatierung
def pct(x, digits=1):
    return de(100.0 * x, digits)


def fnum(x, digits=1):
    return "nie" if x is None else de(x, digits)


# --------------------------------------------------------------------------------------------- Experiment 1: eine Anfrage
def one_query(n, qx, qy, rule, seed):
    """Karte mit n Punkten (n = 6: Handbeispiel), Baum (Regel `rule`, ein Punkt je Knoten), Anfrage (qx | qy). Rückgabe alles, was Zeichnung und Tabelle brauchen."""
    P = S.step_points(n, seed)
    tree = A.build_tree(P, rule, 1)
    q = (float(qx), float(qy))
    res, events = A.nearest_trace(tree, q)
    lin = A.linear_nearest(P, q)
    if res.dist2 != lin[1]:
        raise AssertionError("Baum und lineare Suche widersprechen sich")
    names = S.point_names(n)
    visited_points = []
    for e in events:
        if e["art"] == "besuch":
            visited_points += e["punkte"]
    return {"P": P, "tree": tree, "q": q, "res": res, "events": events, "lin": lin, "names": names, "segments": A.splitting_segments(tree), "visited": visited_points, "n": n}


def verdict_one_query(n, visits, dist2, index_tree, index_lin, names):
    """Verdikt Experiment 1: Besuche gegen Punktzahl, Abstand, gleicher Punkt wie die lineare Suche."""
    dist = math.sqrt(dist2)
    same = "denselben Punkt wie die lineare Suche" if index_tree == index_lin else f"einen gleich nahen Punkt wie die lineare Suche (Punkt {names[index_tree]} statt {names[index_lin]}, Gleichstand)"
    if visits >= n:
        return "warning", f"Der Baum besuchte alle {de_int(n)} Punkte und fand {same} (Abstand {de(dist, 2)}): kein Vorteil gegen die lineare Suche."
    return "success", f"Der Baum besuchte {de_int(visits)} von {de_int(n)} Punkten (Zähleinheit: Knotenbesuche, ein Punkt je Knoten) und fand {same} (Abstand {de(dist, 2)})."


# --------------------------------------------------------------------------------------------- Experiment 2: Dimension und Punktzahl
def dimension_live(d, n, q, rule, seed):
    return run_cell(C.DATENARTEN[0], d, n, rule, 1, C.ANFRAGEARTEN[0], q, seed)


def levels_split(n):
    """Teilungsebenen des Baums mit einem Punkt je Knoten: L − 1 mit L = floor(log2 n) + 1."""
    return A.expected_levels(n) - 1


def schwelle_table(tables):
    """Tabelle 1 aus dem Block `schwelle`: {n: [Anteile je d in tables['schwelle']['d']]} (Mittel über die Ziehungen) und das erste Raster-d mit Anteil ≥ 0,5."""
    blk = tables["schwelle"]
    rows = {}
    for n in blk["n"]:
        rows[n] = [mean(blk["cells"][str(n)][str(d)]["share"]) for d in blk["d"]]
    first = {n: first_d_at_least(blk["d"], rows[n]) for n in blk["n"]}
    return rows, first


def verdict_dimension(cell, d, n, rule, q, tables):
    pcts = pct(cell["share"])
    se_pp = de(100.0 * cell["visits_se"] / n, 1)
    _rows, first = schwelle_table(tables)
    first_txt = ", ".join(f"n = {de_int(nn)}: {('d = ' + str(first[nn])) if first[nn] else 'kein d bis ' + str(max(tables['schwelle']['d']))}" for nn in tables["schwelle"]["n"])
    text = (
        f"Bei d = {d}, n = {de_int(n)} (gleichverteilte Daten, Anfragen aus derselben Verteilung, Teilungsregel {rule}, Zähleinheit Knotenbesuche) besucht der Baum {pcts} % der Punkte "
        f"(Mittel über {q} Anfragen, Standardfehler {se_pp} Prozentpunkte). Erstes Raster-d mit mindestens der Hälfte besuchter Punkte (eingefroren, Regel zyklisch): {first_txt}."
    )
    if "steps_abort" in cell and cell.get("lin_abort"):
        text += (
            f" Zähleinheit Koordinatenschritte, beide Verfahren mit Abbruch: Baum {de(cell['steps_abort'], 0)}, lineare Suche {de(cell['lin_abort'], 0)} "
            f"(Baum = {pct(cell['steps_abort'] / cell['lin_abort'])} % der linearen Suche)."
        )
    return ("warning" if cell["share"] >= 0.5 else "info"), text


# --------------------------------------------------------------------------------------------- Experiment 3: Struktur und Anfragen von woanders
def structure_live(art, d, k, n, rule, q, seed):
    r = run_cells(art, d, n, rule, 1, C.ANFRAGEARTEN, q, seed, 0, k)
    return r["kinds"][C.ANFRAGEARTEN[0]], r["kinds"][C.ANFRAGEARTEN[1]]


def verdict_structure(a, b, art, d, n, rule, q):
    """a = Anfragen aus den Daten, b = gleichverteilt im Würfel (Kennzahlen aus `_summarize`)."""
    head = f"Datenart {art}, d = {d}, n = {de_int(n)}, Teilungsregel {rule}, Zähleinheit Knotenbesuche, {q} Anfragen je Art"
    sa = a["visits_se"] / n
    sb = b["visits_se"] / n
    if art == C.DATENARTEN[0] and abs(a["share"] - b["share"]) <= 2.0 * math.hypot(sa, sb):
        return "info", f"{head}: Anfragen aus den Daten {pct(a['share'])} %, Anfragen aus dem Würfel {pct(b['share'])} %: kein Unterschied. Die Daten füllen den Würfel, beide Anfragearten haben dieselbe Verteilung."
    text = f"{head}: Anfragen aus den Daten {pct(a['share'])} % der Punkte besucht, Anfragen gleichverteilt im Würfel (abseits der Daten) {pct(b['share'])} %."
    if b["share"] >= 0.5 and a["share"] < 0.1:
        return "warning", text + " Der Baum hilft nur Anfragen aus den Daten."
    return "info", text


# --------------------------------------------------------------------------------------------- Experiment 4: Teilungsregel und Blattgröße
def tuning_live(art, d, k, n, kind, rule, leaf, q, seed):
    """Zwei Teilungsregeln bei Blattgröße 1 und die gewählte Regel bei Blattgröße `leaf`; dieselben Daten und Anfragen."""
    out = {}
    for r_ in C.REGELN:
        out[(r_, 1)] = run_cell(art, d, n, r_, 1, kind, q, seed, 0, k)
    if leaf != 1:
        out[(rule, leaf)] = run_cell(art, d, n, rule, leaf, kind, q, seed, 0, k)
    return out


def regel_draws(tables, art, d):
    """Besuche zyklisch ÷ Spannweite je Ziehung aus dem Block `struktur` (Anfragen aus den Daten); None, wenn die Zelle nicht eingefroren ist."""
    blk = tables["struktur"]["cells"].get(f"{art}|{d}")
    if blk is None:
        return None
    zyk, spw = blk["zyklisch"]["visits_aus"], blk["Spannweite"]["visits_aus"]
    return [z / s for z, s in zip(zyk, spw)]


def verdict_tuning(live, art, d, n, kind, ratios):
    z, s = live[("zyklisch", 1)], live[("Spannweite", 1)]
    fac = z["visits"] / s["visits"] if s["visits"] > 0 else float("nan")
    head = f"Datenart {art}, d = {d}, n = {de_int(n)}, Anfragen {kind}, Zähleinheit Knotenbesuche, Blattgröße 1: in dieser einen Ziehung besuchte Spannweite {de(s['visits'], 1)} Knoten, zyklisch {de(z['visits'], 1)} (zyklisch ÷ Spannweite = {de(fac, 2)})."
    if ratios:
        wins = sum(1 for r in ratios if r > 1.0)
        tail = (f" Über {len(ratios)} eingefrorene Ziehungen (n = {de_int(C.N_STRUKTUR)}, Anfragen aus den Daten) besuchte Spannweite in {wins} von {len(ratios)} weniger Knoten (Faktor {de(min(ratios), 2)} bis {de(max(ratios), 2)}).")
    else:
        tail = " Für diese Kombination ist keine Verteilung über Ziehungen eingefroren."
    if abs(fac - 1.0) < 0.1 and not ratios:
        return "info", head + " Kein Unterschied." + tail
    return "info", head + tail


def leaf_sentence(cell, leaf):
    return (
        f"Blattgröße {leaf}: Knotenbesuche {de(cell['visits'], 1)}, Abstandsberechnungen {de(cell['dists'], 1)}, "
        f"Koordinatenschritte ohne Abbruch {de(cell['steps_full'], 0)}, mit Abbruch {de(cell['steps_abort'], 0)} (Mittel je Anfrage)."
    )


# --------------------------------------------------------------------------------------------- Experiment 5: Aufbau, Gegner, Zeit
def q_star_table(tables):
    """Je d aus dem Block `einheiten`: Mittel der Zähler über die Ziehungen und Q* je Lesart. Der Hauptwert `mean` ist Q* aus den über die Ziehungen gemittelten Kosten (Verhältnis der Mittel; das Mittel der
    Q* je Ziehung wäre bei kleinem Nenner instabil); `lo`/`hi` sind der kleinste und größte Q*-Wert unter den Ziehungen, in denen es eines gibt (`n_fin`), `nie` die Zahl der Ziehungen ohne Q*
    (Baum je Anfrage nicht billiger). `mean` = None heißt: schon die gemittelten Kosten ergeben kein Q*."""
    blk = tables["einheiten"]
    out = {}
    for d in blk["d"]:
        c = blk["cells"][str(d)]
        draws = len(c["visits"])
        per = []
        for i in range(draws):
            per.append(q_star_readings(blk["n"], d, c["visits"][i], c["steps_full"][i], c["steps_abort"][i], c["lin_abort"][i], c["comps"][i], blk["moved_all"]))
        row = {"visits": mean(c["visits"]), "steps_full": mean(c["steps_full"]), "steps_abort": mean(c["steps_abort"]), "lin_full": blk["n"] * d, "lin_abort": mean(c["lin_abort"]), "comps": mean(c["comps"]), "draws": draws}
        pooled = q_star_readings(blk["n"], d, row["visits"], row["steps_full"], row["steps_abort"], row["lin_abort"], row["comps"], blk["moved_all"])
        for key in "ABCD":
            fin = [p[key] for p in per if p[key] is not None]
            row[key] = {"nie": draws - len(fin), "mean": pooled[key], "lo": min(fin) if fin else None, "hi": max(fin) if fin else None, "n_fin": len(fin)}
        out[d] = row
    return out


def verdict_qstar(d_shown, row):
    """Verdikt Experiment 5 (eingefroren, n = 20 000): Q* je Lesart als Spanne, mit der benannten Lesart."""
    parts = []
    for key in "ABCD":
        r = row[key]
        n_fin = r["n_fin"] if "n_fin" in r else (0 if r["lo"] is None else row["draws"] - r["nie"])
        if r["mean"] is None:
            parts.append(f"{key}: nie" + (f" (nur {n_fin} von {row['draws']} Ziehungen mit Q*: {de(r['lo'], 1)} bis {de(r['hi'], 1)})" if n_fin else ""))
        else:
            teil = f"; in {r['nie']} von {row['draws']} Ziehungen nie" if r["nie"] else ""
            parts.append(f"{key}: {de(r['mean'], 1)} (je Ziehung {de(r['lo'], 1)} bis {de(r['hi'], 1)}{teil})")
    finite = [row[k]["mean"] for k in "ABCD" if row[k]["mean"] is not None]
    if not finite:
        return "warning", f"Bei d = {d_shown} (n = {de_int(C.N_EINHEITEN)}, Teilungsregel zyklisch) lohnt sich der Aufbau in keiner der vier Lesarten: Q* = nie (Kosten je Anfrage im Baum nicht unter denen der linearen Suche)."
    span = f"Q* liegt je nach Lesart zwischen {de(min(finite), 1)} und {de(max(finite), 1)} Anfragen" if len(finite) > 1 else f"Q* = {de(finite[0], 1)} Anfragen"
    nie = [k for k in "ABCD" if row[k]["mean"] is None]
    tail = f"; in Lesart {', '.join(nie)} nie" if nie else ""
    return "info", f"Bei d = {d_shown} (n = {de_int(C.N_EINHEITEN)}, gleichverteilt, Teilungsregel zyklisch, Kosten gemittelt über {row['draws']} Ziehungen): {span}{tail}. Je Lesart (Q* aus den gemittelten Kosten; je Ziehung kleinster bis größter Wert): " + "; ".join(parts) + "."


def time_ratios(d, n, reps=C.ZEIT_WIEDERHOLUNGEN, batch=C.ZEIT_STAPEL, seed=C.DEFAULT_SEED):
    """Wanduhr: scipy cKDTree (Bibliotheksbaum, C-Code) gegen cdist-Totalsuche, je `reps` Wiederholungen; Rückgabe (Verhältnisse Baum ÷ linear je Wiederholung, Aufbauzeit s, Baum s je Anfrage, linear s je Anfrage)."""
    import time

    from scipy.spatial import cKDTree
    from scipy.spatial.distance import cdist

    smp = S.Sampler(C.DATENARTEN[0], d, 2, 1)
    P = smp.sample(n, S.stream_seed(C.ZWECK_DATEN, seed, n, d, 99))
    Q = smp.sample(batch, S.stream_seed(C.ZWECK_ANFRAGEN, seed, n, d, 99))
    ratios, tb, tk, tl = [], [], [], []
    for _ in range(reps):
        t0 = time.perf_counter()
        tree = cKDTree(P)
        t1 = time.perf_counter()
        dk, _i = tree.query(Q, k=1)
        t2 = time.perf_counter()
        dl = cdist(Q, P).min(axis=1)
        t3 = time.perf_counter()
        if not np.allclose(dk, dl, atol=1e-12):
            raise AssertionError("cKDTree und cdist widersprechen sich")
        tb.append(t1 - t0)
        tk.append((t2 - t1) / batch)
        tl.append((t3 - t2) / batch)
        ratios.append((t2 - t1) / (t3 - t2))
    return {"ratios": ratios, "build": tb, "tree": tk, "linear": tl}


def median(xs):
    """Median; bei gerader Anzahl der Mittelwert der beiden mittleren Werte."""
    s = sorted(xs)
    m = len(s)
    return s[m // 2] if m % 2 else 0.5 * (s[m // 2 - 1] + s[m // 2])


def verdict_zeit(ratios, d, n):
    lo, hi = min(ratios), max(ratios)
    med = median(ratios)
    head = (f"Wanduhr, gleichverteilte Daten, d = {d}, n = {de_int(n)}: scipy cKDTree (Bibliotheksbaum in C, nicht der gezeigte Python-Baum) gegen cdist-Totalsuche, Verhältnis Baum ÷ linear je Anfrage "
            f"über {len(ratios)} Wiederholungen: kleinster Wert {de(lo, 2)}, Median {de(med, 2)}, größter {de(hi, 2)}.")
    if hi < 1.0:
        return "success", head + " Der Bibliotheksbaum war in jeder Wiederholung schneller."
    if lo > C.ZEIT_BAND_LANGSAMER:
        return "warning", head + f" Der Bibliotheksbaum war in jeder Wiederholung langsamer (kleinster Wert über {de(C.ZEIT_BAND_LANGSAMER, 1)})."
    return "info", head + " Nicht unterscheidbar: kein Urteil aus dieser Messung (Zeiten schwanken von Lauf zu Lauf und von Rechner zu Rechner)."


# --------------------------------------------------------------------------------------------- Experiment 6: Einfügen
def insertion_live(d, n, art, seed, draws=3, q=C.Q_EINFUEGEN):
    cells = [insertion_cell(d, n, art, q, seed, r) for r in range(draws)]
    return {
        "draws": draws,
        "median_height": mean([c["median"]["height"] for c in cells]), "median_visits": mean([c["median"]["visits"] for c in cells]),
        "ins_height": mean([c["einfuegen"]["height"] for c in cells]), "ins_visits": mean([c["einfuegen"]["visits"] for c in cells]),
        "ins_height_min": min(c["einfuegen"]["height"] for c in cells), "ins_height_max": max(c["einfuegen"]["height"] for c in cells),
    }


def verdict_insertion(r, d, n, art):
    fh = r["ins_height"] / r["median_height"]
    fv = r["ins_visits"] / r["median_visits"]
    text = (
        f"Gleichverteilte Daten, d = {d}, n = {de_int(n)}, Einfügereihenfolge {art}, Mittel über {r['draws']} Ziehungen: Höhe (Ebenen) {de(r['ins_height'], 1)} gegen {de(r['median_height'], 1)} beim Median-Aufbau "
        f"({de(fh, 1)}-fach), Knotenbesuche je Anfrage {de(r['ins_visits'], 1)} gegen {de(r['median_visits'], 1)} ({de(fv, 1)}-fach)."
    )
    return ("warning" if fh >= 2.0 else "info"), text


# --------------------------------------------------------------------------------------------- Tabellenzeilen aus den eingefrorenen Blöcken (App und Prüfungen lesen dieselben Funktionen)
def schwelle_rows(tables):
    """Je n eine Zeile: Anteil besuchter Knoten (Mittel über Ziehungen) für jedes Raster-d, dazu erstes d mit Anteil >= 0,5 und die Zahl der Teilungsebenen L − 1."""
    blk = tables["schwelle"]
    rows, first = schwelle_table(tables)
    out = []
    for n in blk["n"]:
        row = {"n": n, "Teilungsebenen L−1": levels_split(n), "Ziehungen": blk["draws"][str(n)], "Anfragen": blk["q"][str(n)]}
        for d, s in zip(blk["d"], rows[n]):
            row[f"d={d}"] = s
        row["erstes d mit Anteil ≥ 0,5"] = first[n]
        out.append(row)
    return out


def kleinn_summary(tables):
    """Gegenprobe kleines n: je (n, d) Mittel der Zähler über die Ziehungen und Zählung, in wie vielen Ziehungen der Baum (mit Abbruch) weniger Koordinatenschritte braucht als die lineare Suche (mit Abbruch)."""
    blk = tables["kleinn"]
    out = []
    for n in blk["n"]:
        for d in blk["d"]:
            c = blk["cells"][f"{n}|{d}"]
            wins = sum(1 for a, b in zip(c["steps_abort"], c["lin_abort"]) if a < b)
            wins_full = sum(1 for a, b in zip(c["steps_full"], c["lin_abort"]) if a < b)
            out.append({"n": n, "d": d, "share": mean(c["share"]), "steps_full": mean(c["steps_full"]), "steps_abort": mean(c["steps_abort"]), "lin_abort": mean(c["lin_abort"]),
                        "draws": len(c["share"]), "wins_abort": wins, "wins_full_vs_abort": wins_full})
    return out


def struktur_summary(tables):
    """Block struktur: je Fall und Regel Mittel (und kleinster, größter Wert) des Anteils besuchter Knoten für beide Anfragearten; Verhältnis zyklisch ÷ Spannweite je Ziehung."""
    blk = tables["struktur"]
    out = {}
    for key, cell in blk["cells"].items():
        row = {}
        for rule in C.REGELN:
            c = cell[rule]
            row[rule] = {"aus": mean(c["share_aus"]), "aus_lo": min(c["share_aus"]), "aus_hi": max(c["share_aus"]), "abs": mean(c["share_abs"]), "abs_lo": min(c["share_abs"]), "abs_hi": max(c["share_abs"])}
        row["ratios"] = [z / s for z, s in zip(cell["zyklisch"]["visits_aus"], cell["Spannweite"]["visits_aus"])]
        out[key] = row
    return out


def k_summary(tables):
    """Block k_versteckt: je k Mittel und Spanne des Anteils besuchter Knoten (Anfragen aus den Daten, Spannweite, d = 50) und der Vergleichswert gleichverteilt mit d = 8."""
    blk = tables["k_versteckt"]
    rows = [{"k": k, "share": mean(blk["cells"][str(k)]["share"]), "lo": min(blk["cells"][str(k)]["share"]), "hi": max(blk["cells"][str(k)]["share"])} for k in blk["k"]]
    g = blk["gleich_d8"]["share"]
    return rows, {"share": mean(g), "lo": min(g), "hi": max(g)}


def blatt_summary(tables):
    """Block blatt: je Fall und Blattgröße Mittel der drei Zähleinheiten (Knotenbesuche, Abstandsberechnungen, Koordinatenschritte ohne und mit Abbruch) und lineare Suche mit Abbruch."""
    blk = tables["blatt"]
    out = {}
    for key, cases in blk["cells"].items():
        out[key] = [{"leaf": int(leaf), **{k: mean(v) for k, v in acc.items()}} for leaf, acc in cases.items()]
    return out


def vorsprung(cell, tree_key):
    """Vorsprung des Baums gegen die lineare Suche mit Abbruch je Ziehung: 1 − Baum ÷ lineare Suche (negativ: der Baum verliert). `tree_key` ist 'steps_abort' (beide mit Abbruch) oder 'steps_full' (nur die lineare Suche bricht ab)."""
    return [1.0 - a / b for a, b in zip(cell[tree_key], cell["lin_abort"])]


def facts(tables):
    """Alle gemessenen Zahlen, die der Text „Wo die Annahmen enden“ und die README nennen (aus den eingefrorenen Tabellen); tests/test_claims.py prüft sie gegen die Tabellen."""
    ein = tables["einheiten"]
    n20 = ein["n"]
    visits = {int(d): mean(c["visits"]) for d, c in ein["cells"].items()}
    qt = q_star_table(tables)
    st = struktur_summary(tables)
    krows, g8 = k_summary(tables)
    es = einfuegen_summary(tables)
    return {
        "first_d": schwelle_table(tables)[1],
        "n20": n20,
        "share20": {d: v / n20 for d, v in visits.items()},
        "q": qt,
        "struktur": st,
        "k_rows": {r["k"]: r for r in krows},
        "g8": g8,
        "einf": es,
        "einf_n": tables["einfuegen"]["n"],
        "kleinn": kleinn_summary(tables),
    }


def einfuegen_summary(tables):
    """Block einfuegen: je d und Reihenfolge Mittel und Spanne der Höhe und der Knotenbesuche, dazu der Median-Aufbau."""
    blk = tables["einfuegen"]
    out = {}
    for d, cell in blk["cells"].items():
        out[d] = {name: {"height": mean(v["height"]), "height_lo": min(v["height"]), "height_hi": max(v["height"]), "visits": mean(v["visits"])} for name, v in cell.items()}
    return out
