"""Unabhängige Vergleichsverfahren für die Tests: rekursive Suche (Besuchsreihenfolge), Vollsuche und zwei absichtlich falsche Suchen, die der Orakel-Test erkennen muss.

Die rekursive Fassung liest nur die Baumfelder (kind, pt, dim, left, right, pts); sie teilt keinen Code mit `kdb_algorithm.nearest` (dort Stapel statt Rekursion)."""

import math


def brute_force(P, q):
    """(kleinster Abstand², Menge aller Punktnummern mit diesem Abstand²) durch Vollsuche mit math.fsum je Abstand."""
    best, who = None, set()
    for i, row in enumerate(P):
        s = math.fsum((a - b) ** 2 for a, b in zip(row, q))
        if best is None or s < best:
            best, who = s, {i}
        elif s == best:
            who.add(i)
    return best, who


def _dist2(row, q):
    s = 0.0
    for a, b in zip(row, q):
        e = a - b
        s += e * e
    return s


def recursive_nearest(tree, q, far_rule="richtig"):
    """Rekursive Suche; Rückgabe (Punktnummer, Abstand², Besuchsreihenfolge als Liste der Knotennummern).
    far_rule 'richtig': Gegenseite nur bei t² < best; 'nie': Gegenseite nie besucht (falsch); 'betrag': |t| < best statt t² < best (falsch: Einheitenfehler)."""
    best = [math.inf, -1]
    order = []

    def go(node):
        if node < 0:
            return
        order.append(node)
        if tree.kind[node]:
            for p in tree.pts[node]:
                s = _dist2(tree.rows[p], q)
                if s < best[0]:
                    best[0], best[1] = s, p
            return
        p = tree.pt[node]
        s = _dist2(tree.rows[p], q)
        if s < best[0]:
            best[0], best[1] = s, p
        dm = tree.dim[node]
        t = q[dm] - tree.rows[p][dm]
        near, far = (tree.left[node], tree.right[node]) if t < 0.0 else (tree.right[node], tree.left[node])
        go(near)
        if far_rule == "richtig":
            visit = t * t < best[0]
        elif far_rule == "nie":
            visit = False
        elif far_rule == "betrag":
            visit = abs(t) < best[0]
        else:
            raise ValueError(far_rule)
        if visit:
            go(far)

    go(tree.root)
    return best[1], best[0], order
