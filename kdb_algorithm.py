"""Kern: kd-Baum (Aufbau mit Median, Aufbau durch Einfügen), Nächster-Nachbar-Suche mit Zählern, lineare Suche, gezählter Quickselect.

Einheiten (je eine Funktion, kein versteckter Zustand; DEMO-PLAYBOOK 1b):
  build_tree          Aufbau: Median je Teilmenge (Index m // 2 nach Sortierung in der Teilungskoordinate, Gleichstände nach Punktnummer), Blatt = höchstens `leaf` Punkte.
  build_by_insertion  Aufbau durch Einfügen nacheinander (Teilungskoordinate = Tiefe mod d, kleiner nach links), wie ein naiver Suchbaum.
  nearest             Suche: erst die Seite der Anfrage, die andere Seite nur, wenn t² < bester Abstand² bisher (strikt: bei Gleichheit wird abgeschnitten).
  nearest_trace       dieselbe Suche mit Protokoll jedes Schritts (Experiment 1).
  linear_nearest      lineare Suche über alle Punkte, dazu die Koordinatenschritte ohne und mit Abbruch.
  qselect_comparisons gezählter Quickselect (Vergleiche des Aufbaus).
Zähleinheiten (nie vermischen, in jeder Tabelle benannt):
  Knotenbesuche       besuchte Knoten (innere Knoten und Blätter).
  Abstandsberechnungen ausgewertete Punkte (innerer Knoten: 1, Blatt: Zahl seiner Punkte); bei Blattgröße 1 gleich den Knotenbesuchen.
  Koordinatenschritte ohne Abbruch  = Abstandsberechnungen · d + Teilungsvergleiche (1 je besuchtem inneren Knoten).
  Koordinatenschritte mit Abbruch   = Summe über die Abstandsberechnungen der Koordinaten, bis die Teilsumme den besten Abstand² bisher überschreitet, + Teilungsvergleiche.
  Lineare Suche: n · d ohne Abbruch; mit Abbruch derselbe Abbruch (Teilsumme > bester Abstand² bisher) je Punkt. Beide Gegner bekommen dieselbe Hilfe.
Die Suche besucht mit und ohne Abbruch dieselben Knoten (der Abbruch ändert nur, wann eine Abstandsberechnung endet, nie den besten Abstand bisher)."""

from typing import NamedTuple

import numpy as np

INF = float("inf")
RULES = ("zyklisch", "Spannweite")


class KDTree:
    """Knoten in parallelen Listen. kind[i] = 0 innerer Knoten (Median-Punkt pt[i], Teilungskoordinate dim[i]) oder 1 Blatt (Punkte pts[i])."""

    def __init__(self, P, rule, leaf):
        P = np.asarray(P, dtype=float)
        if P.ndim != 2 or P.shape[0] < 1 or P.shape[1] < 1:
            raise ValueError("P muss eine Matrix n x d mit n >= 1, d >= 1 sein")
        self.P = P
        self.rows = P.tolist()
        self.n, self.d = P.shape
        self.rule = rule
        self.leaf = leaf
        self.kind, self.pt, self.dim, self.left, self.right, self.pts = [], [], [], [], [], []
        self.root = -1
        self.touch_inner = 0     # Elemente in Teilmengen mit mehr als `leaf` Punkten (nur dort ist ein Median zu bestimmen)
        self.touch_all = 0       # wie V2: jede nichtleere Teilmenge zählt mit ihrer Größe (auch Blätter)
        self.comps = 0           # Vergleiche des gezählten Quickselect (nur wenn beim Aufbau ein Pivot-Strom übergeben wurde)

    def new_node(self, kind, pt, dim, pts):
        self.kind.append(kind)
        self.pt.append(pt)
        self.dim.append(dim)
        self.left.append(-1)
        self.right.append(-1)
        self.pts.append(pts)
        return len(self.kind) - 1

    @property
    def size(self):
        return len(self.kind)

    def height(self) -> int:
        """Zahl der Ebenen (Knoten auf dem längsten Weg von der Wurzel)."""
        best = 0
        stack = [(self.root, 1)]
        while stack:
            node, depth = stack.pop()
            if node < 0:
                continue
            best = max(best, depth)
            stack.append((self.left[node], depth + 1))
            stack.append((self.right[node], depth + 1))
        return best


class Result(NamedTuple):
    index: int
    dist2: float
    visits: int
    dists: int
    splits: int
    steps_full: int
    steps_abort: int


def qselect_comparisons(values, k, rng) -> int:
    """Vergleiche (Element gegen Pivot) eines Quickselect mit zufälligem Pivot, der das k-kleinste Element (0-basiert) sucht, je Durchgang m - 1. Werte als paarweise verschieden angenommen.
    Der Pivot kommt aus `rng.below(m)`."""
    comps = 0
    a = list(values)
    while len(a) > 1:
        m = len(a)
        piv = a[rng.below(m)]
        lows = [x for x in a if x < piv]
        highs = [x for x in a if x > piv]
        comps += m - 1
        nl = len(lows)
        if k < nl:
            a = lows
        elif k == nl:
            return comps
        else:
            k -= nl + 1
            a = highs
    return comps


def build_tree(P, rule="zyklisch", leaf=1, count_rng=None) -> KDTree:
    """Median-kd-Baum. rule: 'zyklisch' (Teilungskoordinate = Tiefe mod d) oder 'Spannweite' (Koordinate mit der größten Spannweite der Teilmenge, Gleichstand: kleinste Koordinate).
    Innerer Knoten = Teilmenge mit mehr als `leaf` Punkten; sein Punkt ist der Median (Index m // 2 nach Sortierung nach (Koordinate, Punktnummer)); links stehen die Punkte davor, rechts die danach.
    count_rng: ein Zufallsstrom (SplitMix64); dann zählt `tree.comps` die Vergleiche eines Quickselect je innerem Knoten."""
    if rule not in RULES:
        raise ValueError(f"Teilungsregel {rule!r} unbekannt")
    if leaf < 1:
        raise ValueError("leaf muss mindestens 1 sein")
    t = KDTree(P, rule, leaf)
    Pm, d = t.P, t.d

    def rec(idx, depth):
        m = len(idx)
        if m == 0:
            return -1
        t.touch_all += m
        if m <= leaf:
            return t.new_node(1, -1, -1, idx.tolist())
        if rule == "zyklisch":
            dm = depth % d
        else:
            sub = Pm[idx]
            dm = int(np.argmax(sub.max(axis=0) - sub.min(axis=0)))
        t.touch_inner += m
        mid = m // 2
        col = Pm[idx, dm]
        order = np.lexsort((idx, col))
        if count_rng is not None:
            t.comps += qselect_comparisons(col.tolist(), mid, count_rng)
        node = t.new_node(0, int(idx[order[mid]]), dm, None)
        t.left[node] = rec(idx[order[:mid]], depth + 1)
        t.right[node] = rec(idx[order[mid + 1:]], depth + 1)
        return node

    t.root = rec(np.arange(t.n), 0)
    return t


def build_by_insertion(P, order) -> KDTree:
    """Baum durch Einfügen der Punkte in der Reihenfolge `order` (Punktnummern): Teilungskoordinate = Tiefe mod d, Punkte mit kleinerer Koordinate nach links, alle übrigen nach rechts.
    Jeder Knoten hält einen Punkt (kind 0); es gibt keinen Ausgleich, die Höhe hängt an der Reihenfolge."""
    order = [int(p) for p in order]
    t = KDTree(P, "zyklisch (Einfügen)", 1)
    if sorted(order) != list(range(t.n)):
        raise ValueError("order muss eine Permutation der Punktnummern sein")
    d, rows = t.d, t.rows
    depth_of = []
    for p in order:
        if t.root < 0:
            t.root = t.new_node(0, p, 0, None)
            depth_of.append(0)
            continue
        node = t.root
        while True:
            dm = depth_of[node] % d
            side = t.left if rows[p][dm] < rows[t.pt[node]][dm] else t.right
            if side[node] < 0:
                new = t.new_node(0, p, (depth_of[node] + 1) % d, None)
                depth_of.append(depth_of[node] + 1)
                side[node] = new
                break
            node = side[node]
    return t


def nearest(tree: KDTree, q) -> Result:
    """Nächster Nachbar (euklidisch, ein Nachbar) mit allen Zählern. Stapel statt Rekursion; die Schranke t² einer Gegenseite wird beim Herausnehmen geprüft, nachdem die Nähe-Seite
    vollständig durchsucht ist: dieselbe Besuchsreihenfolge wie die rekursive Fassung (tests/reference_trees.py). Gleichstand zweier gleich naher Punkte: der zuerst gefundene bleibt."""
    kind, pt, dim, left, right, pts, rows = tree.kind, tree.pt, tree.dim, tree.left, tree.right, tree.pts, tree.rows
    qq = tuple(float(x) for x in q)
    if len(qq) != tree.d:
        raise ValueError("Anfrage hat die falsche Dimension")
    best = INF
    best_i = -1
    visits = dists = splits = coords = 0
    stack = [(tree.root, -1.0)]
    pop, push = stack.pop, stack.append
    while stack:
        node, lb = pop()
        if lb >= best:
            continue
        visits += 1
        if kind[node]:
            for p in pts[node]:
                dists += 1
                s = 0.0
                for a, b in zip(rows[p], qq):
                    coords += 1
                    e = a - b
                    s += e * e
                    if s > best:
                        break
                else:
                    if s < best:
                        best = s
                        best_i = p
        else:
            p = pt[node]
            row = rows[p]
            dists += 1
            s = 0.0
            for a, b in zip(row, qq):
                coords += 1
                e = a - b
                s += e * e
                if s > best:
                    break
            else:
                if s < best:
                    best = s
                    best_i = p
            splits += 1
            dm = dim[node]
            t = qq[dm] - row[dm]
            if t < 0.0:
                near, far = left[node], right[node]
            else:
                near, far = right[node], left[node]
            if far >= 0:
                push((far, t * t))
            if near >= 0:
                push((near, -1.0))
    return Result(best_i, best, visits, dists, splits, dists * tree.d + splits, coords + splits)


def nearest_trace(tree: KDTree, q):
    """Wie `nearest`, aber mit Protokoll. Rückgabe (Result, Ereignisse); jedes Ereignis ist ein Dict:
    {'art': 'besuch', 'knoten': i, 'punkt': Punktnummer des inneren Knotens (bei Blättern None), 'punkte': Liste der ausgewerteten Punkte, 'dist2': kleinster Abstand² dort, 'dim': Koordinate oder None,
     'best': bester Abstand² danach, 't2': Abstand² zur Teilungsebene (nur innere Knoten)} oder
    {'art': 'schnitt', 'knoten': Wurzel der abgeschnittenen Seite, 'von': Punktnummer des Knotens, dessen Gegenseite es war, 't2': Schranke, 'best': bester Abstand² bisher}."""
    kind, pt, dim, left, right, pts, rows = tree.kind, tree.pt, tree.dim, tree.left, tree.right, tree.pts, tree.rows
    qq = tuple(float(x) for x in q)
    best = INF
    events = []
    stack = [(tree.root, -1.0, None)]
    while stack:
        node, lb, parent = stack.pop()
        if lb >= best:
            events.append({"art": "schnitt", "knoten": node, "von": parent, "t2": lb, "best": best})
            continue
        if kind[node]:
            ds = []
            for p in pts[node]:
                s = 0.0
                for a, b in zip(rows[p], qq):
                    e = a - b
                    s += e * e
                ds.append(s)
                best = min(best, s)
            events.append({"art": "besuch", "knoten": node, "punkt": None, "punkte": list(pts[node]), "dist2": min(ds), "dim": None, "best": best, "t2": None})
        else:
            p = pt[node]
            row = rows[p]
            s = 0.0
            for a, b in zip(row, qq):
                e = a - b
                s += e * e
            best = min(best, s)
            dm = dim[node]
            t = qq[dm] - row[dm]
            events.append({"art": "besuch", "knoten": node, "punkt": p, "punkte": [p], "dist2": s, "dim": dm, "best": best, "t2": t * t})
            near, far = (left[node], right[node]) if t < 0.0 else (right[node], left[node])
            if far >= 0:
                stack.append((far, t * t, p))
            if near >= 0:
                stack.append((near, -1.0, None))
    res = nearest(tree, qq)
    return res, events


def linear_nearest(P, q):
    """Lineare Suche. Rückgabe (Punktnummer, kleinster Abstand², Koordinatenschritte ohne Abbruch = n·d, Koordinatenschritte mit Abbruch).
    Mit Abbruch (Punkte in Speicherreihenfolge): je Punkt so viele Koordinaten, bis die Teilsumme den besten Abstand² der vorigen Punkte überschreitet (strikt); der erste Punkt wird ganz gerechnet."""
    P = np.asarray(P, dtype=float)
    n, d = P.shape
    diff = P - np.asarray(q, dtype=float)
    cs = np.cumsum(diff * diff, axis=1)
    full = cs[:, -1]
    idx = int(np.argmin(full))
    bb = np.empty(n)
    bb[0] = INF
    if n > 1:
        bb[1:] = np.minimum.accumulate(full)[:-1]
    exceed = cs > bb[:, None]
    has = exceed.any(axis=1)
    first = exceed.argmax(axis=1)
    steps_abort = int(np.where(has, first + 1, d).sum())
    return idx, float(full[idx]), n * d, steps_abort


def build_elements(n: int, leaf: int = 1, include_leaves: bool = True) -> int:
    """Elemente, die der Median-Aufbau bewegt (Summe der Teilmengengrößen). include_leaves=True zählt auch Teilmengen mit höchstens `leaf` Punkten (so zählte die Vormessung V2),
    False nur Teilmengen mit mehr als `leaf` Punkten (nur dort ist ein Median zu bestimmen). Rekursion S(m) = m + S(m // 2) + S(m - m // 2 - 1)."""
    memo = {}

    def s(m):
        if m <= 0:
            return 0
        if m <= leaf:
            return m if include_leaves else 0
        if m not in memo:
            mid = m // 2
            memo[m] = m + s(mid) + s(m - mid - 1)
        return memo[m]

    return s(n)


def expected_levels(n: int) -> int:
    """Ebenen des Median-Baums mit einem Punkt je Knoten (Blattgröße 1): floor(log2 n) + 1."""
    return n.bit_length()


def splitting_segments(tree: KDTree, box=(0.0, 10.0, 0.0, 10.0)):
    """Teilungslinien eines zweidimensionalen Baums als Liste ((x0, y0), (x1, y1)); jede Linie reicht bis zum Rand der Zelle ihres Knotens (Zelle = Rechteck `box`, geteilt an den Linien darüber)."""
    if tree.d != 2:
        raise ValueError("nur für d = 2")
    segs = []
    stack = [(tree.root, box)]
    while stack:
        node, (x0, x1, y0, y1) = stack.pop()
        if node < 0 or tree.kind[node]:
            continue
        v = tree.rows[tree.pt[node]][tree.dim[node]]
        if tree.dim[node] == 0:
            segs.append(((v, y0), (v, y1)))
            stack.append((tree.left[node], (x0, v, y0, y1)))
            stack.append((tree.right[node], (v, x1, y0, y1)))
        else:
            segs.append(((x0, v), (x1, v)))
            stack.append((tree.left[node], (x0, x1, y0, v)))
            stack.append((tree.right[node], (x0, x1, v, y1)))
    return segs
