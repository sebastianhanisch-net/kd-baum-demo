"""Eingefrorene Messtabellen (data/kdb_tables.json) und ihre Erzeuger.

Alles, was in der App nicht in etwa 1 s live läuft, ist hier vorgerechnet: das Raster Anteil besuchter Knoten über d und n (bis n = 128 000), die Zähler und Q*-Lesarten bei n = 20 000, Struktur und
Anfragen von woanders, die Zahl versteckter Parameter, Blattbündel, Einfügen. Erzeuger und Prüfer: `tools/kdb_make_tables.py` (`--check` rechnet neu und vergleicht, Toleranz relativ 1e-6).
Jeder Block nennt Zähler und Nenner seiner Zahlen in den Schlüsseln selbst; Listen laufen über die Ziehungen (Ziehung = neue Daten, neue Anfragen, neuer Pivot-Strom, gleiche Parameter der Verteilung
nur bei gleichem Zufalls-Seed der Ziehung). Zufall nur über SplitMix64 (kdb_rng, getrennte Ströme je Zweck); Summen laufen von links nach rechts (kdb_stats).
Zeiten (Wanduhr) werden nie eingefroren."""

import json
from pathlib import Path

import kdb_algorithm as A
import kdb_constants as C
import kdb_evaluation as ev

PATH = Path(__file__).resolve().parent / "data" / "kdb_tables.json"
VERSION = 1
SEED = C.SEED_TABELLEN


def _keys(cell, names):
    return {k: cell[k] for k in names}


# --------------------------------------------------------------------------------------------- Block Schwelle (Experiment 2, Tabelle 1)
def schwelle_block():
    """Gleichverteilt, Regel zyklisch, Blattgröße 1, Anfragen aus derselben Verteilung: je n und d die Zähler je Ziehung. `share` = Knotenbesuche ÷ n (Mittel über die Anfragen der Ziehung)."""
    out = {"n": list(C.N_SCHWELLE), "d": list(C.D_SCHWELLE), "q": {str(n): C.Q_SCHWELLE[n] for n in C.N_SCHWELLE}, "draws": {str(n): C.DRAWS_SCHWELLE[n] for n in C.N_SCHWELLE}, "cells": {}}
    for n in C.N_SCHWELLE:
        out["cells"][str(n)] = {}
        for d in C.D_SCHWELLE:
            acc = {k: [] for k in ("share", "visits", "steps_full", "steps_abort", "lin_abort")}
            for draw in range(C.DRAWS_SCHWELLE[n]):
                c = ev.run_cell(C.DATENARTEN[0], d, n, "zyklisch", 1, C.ANFRAGEARTEN[0], C.Q_SCHWELLE[n], SEED, draw)
                for k in acc:
                    acc[k].append(c[k])
            out["cells"][str(n)][str(d)] = acc
    return out


# --------------------------------------------------------------------------------------------- Block Einheiten (Experiment 5, Q*)
def einheiten_block():
    """n = 20 000, gleichverteilt, Regel zyklisch, Blattgröße 1: je d und Ziehung Zähler, Aufbau-Vergleiche des gezählten Quickselect und Höhe."""
    n = C.N_EINHEITEN
    out = {"n": n, "d": list(C.D_EINHEITEN), "q": C.Q_EINHEITEN, "draws": C.DRAWS_EINHEITEN, "moved_all": A.build_elements(n, 1, True), "moved_inner": A.build_elements(n, 1, False), "cells": {}}
    for d in C.D_EINHEITEN:
        acc = {k: [] for k in ("visits", "visits_se", "dists", "splits", "steps_full", "steps_abort", "lin_abort", "comps", "height", "touch_inner", "touch_all")}
        for draw in range(C.DRAWS_EINHEITEN):
            c = ev.run_cell(C.DATENARTEN[0], d, n, "zyklisch", 1, C.ANFRAGEARTEN[0], C.Q_EINHEITEN, SEED, draw, count_build=True)
            for k in acc:
                acc[k].append(c[k])
        out["cells"][str(d)] = acc
    return out


# --------------------------------------------------------------------------------------------- Block Klein-n (Gegenprobe zu „bei kleinem d gewinnt der Baum“)
def kleinn_block():
    out = {"n": list(C.N_KLEIN), "d": list(C.D_KLEIN), "q": C.Q_KLEIN, "draws": C.DRAWS_KLEIN, "cells": {}}
    for n in C.N_KLEIN:
        for d in C.D_KLEIN:
            acc = {k: [] for k in ("share", "visits", "steps_full", "steps_abort", "lin_abort")}
            for draw in range(C.DRAWS_KLEIN):
                c = ev.run_cell(C.DATENARTEN[0], d, n, "zyklisch", 1, C.ANFRAGEARTEN[0], C.Q_KLEIN, SEED, draw)
                for k in acc:
                    acc[k].append(c[k])
            out["cells"][f"{n}|{d}"] = acc
    return out


# --------------------------------------------------------------------------------------------- Block Struktur (Experiment 3 und 4)
STRUKTUR_FAELLE = (("20 Cluster", 10), ("20 Cluster", 50), ("Mannigfaltigkeit", 10), ("Mannigfaltigkeit", 50), ("gleichverteilt", 10))


def struktur_block():
    """n = 20 000, Blattgröße 1, beide Regeln, beide Anfragearten; Mannigfaltigkeit mit k = 2 versteckten Parametern. Je Ziehung dieselben Daten und Anfragen für beide Regeln."""
    n = C.N_STRUKTUR
    out = {"n": n, "q": C.Q_STRUKTUR, "draws": C.DRAWS_STRUKTUR, "k": 2, "cells": {}}
    for art, d in STRUKTUR_FAELLE:
        cell = {rule: {k: [] for k in ("share_aus", "share_abs", "visits_aus", "visits_abs")} for rule in C.REGELN}
        for draw in range(C.DRAWS_STRUKTUR):
            for rule in C.REGELN:
                r = ev.run_cells(art, d, n, rule, 1, C.ANFRAGEARTEN, C.Q_STRUKTUR, SEED, draw, 2)
                a, b = r["kinds"][C.ANFRAGEARTEN[0]], r["kinds"][C.ANFRAGEARTEN[1]]
                cell[rule]["share_aus"].append(a["share"])
                cell[rule]["share_abs"].append(b["share"])
                cell[rule]["visits_aus"].append(a["visits"])
                cell[rule]["visits_abs"].append(b["visits"])
        out["cells"][f"{art}|{d}"] = cell
    return out


# --------------------------------------------------------------------------------------------- Block versteckte Parameter
def k_block():
    """d = 50, n = 20 000, Regel Spannweite, Anfragen aus den Daten: Anteil besuchter Knoten je Zahl k versteckter Parameter; dazu gleichverteilt mit d = 8 bei gleichem n (Vergleich für k = 8)."""
    n, d = C.N_STRUKTUR, C.D_K
    out = {"n": n, "d": d, "q": C.Q_K, "draws": C.DRAWS_K, "k": list(C.K_RASTER), "cells": {}, "gleich_d8": None}
    for k in C.K_RASTER:
        out["cells"][str(k)] = {"share": [ev.run_cell(C.DATENARTEN[2], d, n, "Spannweite", 1, C.ANFRAGEARTEN[0], C.Q_K, SEED, draw, k)["share"] for draw in range(C.DRAWS_K)]}
    out["gleich_d8"] = {"share": [ev.run_cell(C.DATENARTEN[0], 8, n, "Spannweite", 1, C.ANFRAGEARTEN[0], C.Q_K, SEED, draw)["share"] for draw in range(C.DRAWS_K)]}
    return out


# --------------------------------------------------------------------------------------------- Block Blattbündel
BLATT_FAELLE = (("gleichverteilt", 10), ("20 Cluster", 20), ("Mannigfaltigkeit", 50))


def blatt_block():
    n = C.N_BLATT
    out = {"n": n, "q": C.Q_BLATT, "draws": C.DRAWS_BLATT, "leaf": list(C.LEAF_OPTIONS), "rule": "zyklisch", "cells": {}}
    for art, d in BLATT_FAELLE:
        cases = {}
        for leaf in C.LEAF_OPTIONS:
            acc = {k: [] for k in ("visits", "dists", "steps_full", "steps_abort", "lin_abort")}
            for draw in range(C.DRAWS_BLATT):
                c = ev.run_cell(art, d, n, "zyklisch", leaf, C.ANFRAGEARTEN[0], C.Q_BLATT, SEED, draw, 2)
                for k in acc:
                    acc[k].append(c[k])
            cases[str(leaf)] = acc
        out["cells"][f"{art}|{d}"] = cases
    return out


# --------------------------------------------------------------------------------------------- Block Einfügen
def einfuegen_block():
    n = C.N_EINFUEGEN
    out = {"n": n, "q": C.Q_EINFUEGEN, "draws": C.DRAWS_EINFUEGEN, "orders": list(C.REIHENFOLGEN), "cells": {}}
    for d in C.D_INS_OPTIONS:
        cell = {"median": {"height": [], "visits": []}}
        for art in C.REIHENFOLGEN:
            cell[art] = {"height": [], "visits": []}
        for draw in range(C.DRAWS_EINFUEGEN):
            for i, art in enumerate(C.REIHENFOLGEN):
                r = ev.insertion_cell(d, n, art, C.Q_EINFUEGEN, SEED, draw)
                if i == 0:
                    cell["median"]["height"].append(r["median"]["height"])
                    cell["median"]["visits"].append(r["median"]["visits"])
                cell[art]["height"].append(r["einfuegen"]["height"])
                cell[art]["visits"].append(r["einfuegen"]["visits"])
        out["cells"][str(d)] = cell
    return out


BLOCKS = {
    "schwelle": schwelle_block,
    "einheiten": einheiten_block,
    "kleinn": kleinn_block,
    "struktur": struktur_block,
    "k_versteckt": k_block,
    "blatt": blatt_block,
    "einfuegen": einfuegen_block,
}


def compute(names=None):
    names = names or list(BLOCKS)
    return {name: BLOCKS[name]() for name in names}


# --------------------------------------------------------------------------------------------- Laden, Speichern, Vergleichen
def save(data, path=PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    out = {"version": VERSION}
    out.update(data)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load(path=PATH):
    return json.loads(path.read_text(encoding="utf-8"))


def differences(a, b, rel=1e-6, path=""):
    """Abweichungen zweier verschachtelter Strukturen: Ganzzahlen, Texte und Schlüssel exakt, Gleitkommazahlen mit relativer Toleranz `rel` (und 1e-12 absolut)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: fehlt auf einer Seite")
            else:
                out += differences(a[k], b[k], rel, f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: Länge {len(a)} gegen {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += differences(x, y, rel, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        if a is None or b is None or abs(a - b) > max(rel * max(abs(a), abs(b)), 1e-12):
            out.append(f"{path}: {a} gegen {b}")
    elif a != b:
        out.append(f"{path}: {a!r} gegen {b!r}")
    return out
