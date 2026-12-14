"""Erzeugt und prüft data/kdb_tables.json (eingefrorene Messungen der App).

    <python> -X utf8 -B tools/kdb_make_tables.py                      alle Blöcke rechnen und schreiben
    <python> -X utf8 -B tools/kdb_make_tables.py --only schwelle      nur diesen Block neu rechnen, den Rest der Datei behalten
    <python> -X utf8 -B tools/kdb_make_tables.py --check              alles neu rechnen und mit der Datei vergleichen (Exit 1 bei Abweichung)
    <python> -X utf8 -B tools/kdb_make_tables.py --check --only einheiten

Blöcke: schwelle (Experiment 2, Anteil besuchter Knoten über d und n), einheiten (Experiment 5, Zähler und Q* bei n = 20 000), kleinn (Gegenprobe kleines n), struktur (Experimente 3 und 4: Cluster,
Mannigfaltigkeit, Anfragen aus den Daten und gleichverteilt, beide Teilungsregeln), k_versteckt (Zahl versteckter Parameter), blatt (Blattgröße), einfuegen (Experiment 6).

ENTSCHEIDUNGSKRITERIEN, VOR DEM ERSTEN LAUF FESTGELEGT (was nicht eintritt, ändert den Text der README und der App, nie die Messung):
 K1  Vormessung „erstes Raster-d mit Anteil >= 0,5 liegt bei 10, 12, 14, 14 für n = 2 000, 8 000, 32 000, 128 000“: gilt als bestätigt, wenn die vier Werte (Raster 2, 4, ..., 20) mit n nicht fallen und die
     Werte innerhalb eines Rasterschritts (2) der Vormessung liegen; sonst steht in der README die neue Reihe unter „Befunde und Korrekturen“.
 K2  A-Befund des Gegenlesens „der Baum bekommt denselben Abbruch wie die lineare Suche“: für n = 2 000, d = 10 und n = 20 000, d = 10 wird gezählt, in wie vielen Ziehungen der Baum mit Abbruch weniger
     Koordinatenschritte braucht als die lineare Suche mit Abbruch (k von m); die Vormessung der Gegenleserin sagt: alle (gewinnt um 24 % bzw. 70 bis 76 %).
 K3  „Spannweite besucht weniger Knoten als zyklisch“ wird je Fall als Zählung über die Ziehungen berichtet (k von 8), nie als „meist“; ohne Unterschied bei gleichverteilten Daten (innerhalb zweier Standardfehler).
 K4  „Anfragen abseits der Daten besuchen mindestens 66 % der Knoten“ (Vormessung: 14 von 14 Zellen): Zählung über alle Zellen des Blocks struktur (Regel, Datenart, d, Ziehung).
 K5  „Blattgröße: Besuche fallen, Abstandsberechnungen steigen, Koordinatenschritte steigen“: Zählung über die Fälle; „das Minimum der Koordinatenschritte liegt bei Blattgröße 1 oder 2“ als Zählung über die Fälle.
 K6  „Einfügen: die Höhe wächst stärker als die Zahl der Besuche“: Zählung über d und Reihenfolge.
 K7  „bei d <= 5 gewinnt der Baum“: nur als Zählung über (n, d, Ziehung) im Block kleinn und im Block schwelle, mit dem Gegenfall n = 100, d = 5 benannt, wenn er eintritt.
Toleranz beim Vergleich: relativ 1e-6 (reine Python-/numpy-Rechnung mit SplitMix64; `np.sin` der Mannigfaltigkeit kann sich zwischen Plattformen in der letzten Binärstelle unterscheiden, die Zähler als
Ganzzahlen nicht). Wanduhrzeit wird nie gemessen oder geprüft."""

import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import kdb_tables as T  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="neu rechnen und mit data/kdb_tables.json vergleichen")
    ap.add_argument("--only", nargs="+", choices=list(T.BLOCKS), help="nur diese Blöcke")
    args = ap.parse_args(argv)
    names = args.only or list(T.BLOCKS)
    old = T.load() if T.PATH.exists() else {}
    bad = 0
    new = {}
    for name in names:
        t0 = time.time()
        new[name] = T.BLOCKS[name]()
        print(f"{name}: {time.time() - t0:.1f} s", flush=True)
        if args.check:
            if name not in old:
                print(f"  FEHLT in der Datei: {name}")
                bad += 1
                continue
            diffs = T.differences(old[name], new[name], rel=1e-6)
            for d in diffs[:20]:
                print("  ABWEICHUNG", d)
            if diffs:
                print(f"  {len(diffs)} Abweichungen in {name}")
                bad += 1
    if args.check:
        print(f"GESAMT: {len(names)} Blöcke geprüft, {bad} mit Abweichung")
        return 1 if bad else 0
    merged = {k: v for k, v in old.items() if k != "version"}
    merged.update(new)
    T.save(merged)
    print(f"geschrieben: {T.PATH} ({', '.join(names)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
