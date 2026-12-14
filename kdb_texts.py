"""Alle längeren Texte der App (Einleitung, Erklärung, Beschriftungen, Grenzen, Formeln). Zahlen, die aus Messungen stammen, kommen als Argument aus `kdb_evaluation.facts` (eingefrorene Tabellen)
oder aus der Rechnung; hier steht keine gemessene Zahl fest im Text (Prüfung: tests/test_claims.py)."""

import kdb_constants as C
from kdb_stats import de, de_int

TITLE = "🧩 kd-Baum: Wann hilft ein Suchbaum im Raum bei Nächster-Nachbar-Anfragen?"

INTRO_MARKDOWN = """
Zu **n erfundenen Touren** sind je **d Kennzahlen** bekannt (Länge, Stoppzahl, Beladung, … als Zahlen). Zu einer neuen Tour soll die **ähnlichste** gefunden werden: der **nächste Nachbar** im euklidischen Abstand.
Die **lineare Suche** rechnet den Abstand zu allen n Punkten. Ein **kd-Baum** teilt die Punkte rekursiv an einer Koordinate in der Mitte und lässt Teile aus, die nicht näher sein können.
Diese Demo **misst, wann das hilft**: in sechs Experimenten, in drei getrennten **Zähleinheiten** (Knotenbesuche, Abstandsberechnungen, Koordinatenschritte), die nie in einem Satz gemischt werden.

Alle Daten sind **erfunden** (Anwendungsbeispiel: Ähnlichkeitssuche über Tourenkennzahlen); die Zahlen gelten für diese Verteilungen und diese Zählweise, **keine Beratung** und keine Aussage über echte Touren.
Weiter unten: die Experimente, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""

HOW_MARKDOWN = """
1. **Aufbau.** Die Punkte werden an **einer Koordinate** geteilt: Der Punkt in der Mitte (Median; bei gleichen Werten entscheidet die Punktnummer) wird zum **Knoten**, die kleineren Punkte kommen nach links, die größeren nach rechts, beide Seiten werden ebenso weiter geteilt. Welche Koordinate: **zyklisch** (Tiefe modulo d) oder nach **größter Spannweite** der Punkte im Teil.
2. **Suche.** Von der Wurzel aus zuerst die **Seite der Anfrage**, danach höchstens die Gegenseite: Sie wird nur besucht, wenn die Anfrage **näher an der Teilungsebene** liegt (Abstand t) als am bisher besten Punkt (t² < bester Abstand²; bei Gleichstand wird abgeschnitten).
3. **Warum das stimmt:** Jeder Punkt auf der Gegenseite ist mindestens t von der Anfrage entfernt. Jede Suche in dieser Demo wird mit der linearen Suche verglichen (gleicher kleinster Abstand, sonst bricht die Rechnung ab).

**Zähleinheiten (nie vermischt):** *Knotenbesuche* (ein Punkt je Knoten, Blattgröße 1; bei größeren Blättern zählt das Blatt als ein Besuch), *Abstandsberechnungen* (je ausgewertetem Punkt eine) und *Koordinatenschritte* (eine Koordinate eines Abstands bzw. ein Vergleich an einer Teilungsebene).
Den **Abbruch** (die Abstandsrechnung hört auf, sobald die Teilsumme der Quadrate den besten Abstand² übersteigt) bekommen **beide Verfahren**; gezeigt werden beide Fassungen, ohne und mit Abbruch.
"""

EXP1_CAPTION = (
    "Eine Anfrage auf einer Karte mit n Punkten in [0, 10]². Bei n = 6 sind es die sechs Punkte A bis F des Handbeispiels. "
    "Die Zahl im Punkt ist die Besuchsreihenfolge; der gestrichelte Kreis reicht von der Anfrage bis zum nächsten Punkt."
)
EXP2_CAPTION = (
    "Gleichverteilte erfundene Daten im d-dimensionalen Würfel, Anfragen aus derselben Verteilung, Teilungsregel und Zufalls-Seed der Seitenleiste, ein Punkt je Knoten. "
    "Gemessen wird der **Anteil besuchter Knoten** (Knotenbesuche ÷ n). Die Linien sind eingefroren (Mittel über mehrere Ziehungen, Band = kleinster bis größter Wert), der Rhombus ist die Live-Rechnung."
)
EXP3_CAPTION = (
    "Dieselbe Zahl Punkte, aber mit Struktur: **20 Cluster** (Tourtypen, Streuung 0,03 je Koordinate) oder **Mannigfaltigkeit** (die d Merkmale entstehen aus k versteckten Treibern durch eine Sinus-Familie mit Faktoren 1 bis 6). "
    "Gemessen wird der Anteil besuchter Knoten für Anfragen **aus den Daten** und Anfragen **gleichverteilt im Würfel** (abseits der Daten), live mit Einstellungen der Seitenleiste."
)
EXP4_CAPTION = (
    "Zwei Stellschrauben des Baums: die **Teilungsregel** (zyklisch oder größte Spannweite) und die **Blattgröße** (Punkte je Blatt). Live für die Daten der Seitenleiste; darunter eingefroren die Verteilung über Ziehungen bei n = 20 000."
)
EXP5_CAPTION = (
    "Der Baum kostet Aufbau. **Q\\*** ist die Zahl der Anfragen, ab der sich Aufbau plus Baumsuche gegenüber der linearen Suche lohnt (Aufbau-Vergleiche ÷ Ersparnis je Anfrage). "
    "Vier Lesarten (siehe unten), eingefroren bei n = 20 000; „nie“ heißt: Die Baumsuche kostet je Anfrage nicht weniger als der Gegner. Die Wanduhr wird nur auf Knopfdruck gemessen."
)
EXP6_CAPTION = (
    "Der Baum wird nicht per Median gebaut, sondern **Punkt für Punkt eingefügt** (kleinere Koordinate nach links, sonst rechts, Koordinate zyklisch nach Tiefe). Die Höhe hängt dann von der **Reihenfolge** ab. "
    "Gleichverteilte Daten, live über 3 Ziehungen."
)

LESARTEN_MARKDOWN = """
**Die vier Lesarten von Q\\*** (n = 20 000, gleichverteilt, Teilungsregel zyklisch, ein Punkt je Knoten; die Aufbaukosten sind die **Vergleiche eines gezählten Quickselect**, ein Vergleich = ein Koordinatenschritt):

* **A**: bewegte Elemente des Aufbaus ÷ eingesparte Knotenbesuche. Die Einheiten sind gemischt (Elemente gegen Besuche), die Lesart steht nur zum Vergleich mit der Vormessung.
* **B**: Koordinatenschritte, beide ohne Abbruch (Baum gegen n·d Schritte der linearen Suche).
* **C**: Baum ohne Abbruch gegen die lineare Suche **mit** Abbruch (nur ein Verfahren darf abbrechen: unfair zugunsten der linearen Suche).
* **D**: beide mit Abbruch (die faire Lesart).
"""

ZEIT_HINWEIS = (
    "Die Zeitmessung nimmt **scipy cKDTree** (Bibliotheksbaum in C, Blattgröße 16) und die Totalsuche mit `cdist`; **das ist nicht der gezeigte Python-Baum**. "
    f"Gemessen wird {C.ZEIT_WIEDERHOLUNGEN}-mal ein Stapel von {C.ZEIT_STAPEL} Anfragen. Wanduhrzeiten schwanken von Lauf zu Lauf (zwei Läufe derselben Zelle wichen bis zu 50 % voneinander ab) und von Rechner zu Rechner; "
    f"deshalb gilt „schneller“ nur, wenn der größte Quotient unter 1 liegt, „langsamer“ nur, wenn der kleinste über {de(C.ZEIT_BAND_LANGSAMER, 1)} liegt, sonst „nicht unterscheidbar“."
)

def _pc(x, digits=1):
    return de(100.0 * x, digits) + " %"


def _q(r):
    """Q*-Mittel einer Lesart als Text; 'nie', wenn in keiner Ziehung ein Q* existiert."""
    return "nie" if r["mean"] is None else de(r["mean"], 1)


def assumptions_markdown(F):
    """Tabelle „Wo die Annahmen enden“ aus den Messzahlen `F` (kdb_evaluation.facts); jede Zahl steht in einem Test (tests/test_claims.py)."""
    fd = F["first_d"]
    sh = F["share20"]
    st = F["struktur"]
    q10, q14, q20 = F["q"][10], F["q"][14], F["q"][20]
    k = F["k_rows"]
    e2, e5 = F["einf"]["2"], F["einf"]["5"]
    reihe = ", ".join(f"n = {de_int(n)}: d = {fd[n]}" for n in sorted(fd))
    return f"""
| Annahme | Was passiert, wenn sie verletzt ist (alle Zahlen: erfundene Daten, Zähleinheit und Regel wie im Experiment genannt) |
|---|---|
| **Es gibt viel mehr Punkte als 2^d** (Faustregel „n ≫ 2^d“ aus Übersichten zum kd-Baum) | Gleichverteilte Daten, Anfragen aus derselben Verteilung, Regel zyklisch, Knotenbesuche: Das erste Raster-d, bei dem der Baum mindestens die Hälfte der Punkte besucht, ist {reihe}. Bei n = {de_int(F['n20'])} besucht er bei d = 10 im Mittel {_pc(sh[10])} der Punkte, bei d = 20 {_pc(sh[20])}. |
| **Die Anfragen sehen aus wie die Daten** | Anfragen gleichverteilt im Würfel statt aus den Daten (n = {de_int(F['n20'])}, Blattgröße 1): Mannigfaltigkeit mit zwei Treibern, d = 50, Regel Spannweite: {_pc(st['Mannigfaltigkeit|50']['Spannweite']['aus'])} der Knoten bei Anfragen aus den Daten gegen {_pc(st['Mannigfaltigkeit|50']['Spannweite']['abs'], 0)} abseits; 20 Cluster, d = 10: {_pc(st['20 Cluster|10']['zyklisch']['aus'])} gegen {_pc(st['20 Cluster|10']['zyklisch']['abs'], 0)} (Regel zyklisch). |
| **Die Daten haben wenige versteckte Treiber** | Mannigfaltigkeit (Sinus-Familie mit Faktoren 1 bis 6), d = 50, n = {de_int(F['n20'])}, Anfragen aus den Daten, Regel Spannweite: bei k = 3 Treibern {_pc(k[3]['share'])} der Knoten, bei k = 5 {_pc(k[5]['share'])}, bei k = 8 {_pc(k[8]['share'])}. Gleichverteilte Daten mit d = 8 liegen bei {_pc(F['g8']['share'])}: Bei dieser Sinus-Familie verhalten sich 8 Treiber nicht wie 8 gleichverteilte Dimensionen. |
| **Es kommen so viele Anfragen, dass sich der Aufbau lohnt** | Q* in vier Lesarten (n = {de_int(F['n20'])}, gleichverteilt, Regel zyklisch, aus den über {q10['draws']} Ziehungen gemittelten Kosten): bei d = 10 Lesart A {_q(q10['A'])}, B {_q(q10['B'])}, C {_q(q10['C'])}, D {_q(q10['D'])} Anfragen; bei d = 14 Lesart B {_q(q14['B'])}, D {_q(q14['D'])}, C {_q(q14['C'])}; bei d = 20 ergeben die gemittelten Kosten in den Lesarten B, C und D kein Q* („nie“; in Lesart D hat nur {q20['D']['n_fin']} von {q20['draws']} Ziehungen eines). |
| **Der Baum bleibt ausgeglichen** | Punkte nacheinander eingefügt (n = {de_int(F['einf_n'])}, d = 2, gleichverteilt): aufsteigend nach der Koordinatensumme sortiert hat der Baum {de(e2['sortiert nach Summe']['height'], 0)} Ebenen gegen {de(e2['median']['height'], 0)} beim Median-Aufbau und braucht {de(e2['sortiert nach Summe']['visits'], 1)} Knotenbesuche je Anfrage gegen {de(e2['median']['visits'], 1)}; bei d = 5 sind es {de(e5['sortiert nach Summe']['height'], 1)} gegen {de(e5['median']['height'], 0)} Ebenen. |
| **Gesucht ist ein nächster Nachbar im euklidischen Abstand** | Mehrere Nachbarn, andere Abstände, Bereichsanfragen und Änderungen am Datenbestand sind **nicht gemessen**. |
| **Die Zeit folgt den Zählern** | Die Wanduhr wird nur auf Knopfdruck mit dem Bibliotheksbaum scipy cKDTree gemessen (nicht der gezeigte Baum) und nie eingefroren; sie hängt von Rechner und Lauf ab. |
| **Die Verteilungen sind erfunden** | Alle Zahlen gelten für diese Verteilungen (gleichverteilt, 20 Cluster mit Streuung {de(C.CLUSTER_STREUUNG, 2)}, Sinus-Familie), nicht für echte Tourendaten. Anwendungsbeispiel, keine Beratung. |
"""


FORMULAS_LESEHILFE = r"""
**Lesehilfe.** $n$ ist die Zahl der Punkte, $d$ die Zahl der Kennzahlen (Koordinaten), $q$ die Anfrage, $p_i$ der $i$-te Punkt. $\lfloor x \rfloor$ rundet ab. Das Zeichen $\min$ ist das Minimum; $\sum$ ist eine Summe über die angegebenen Indizes.
"""

FORMULAS_MARKDOWN = r"""
**Abstand und Abbruch.** Der gesuchte Punkt minimiert den quadrierten euklidischen Abstand; der Abbruch beendet die Summe, sobald sie den besten bisherigen Wert übersteigt.

$$\operatorname{dist}^2(q, p) = \sum_{j=1}^{d} (q_j - p_j)^2$$

**Höhe.** Ein Median-Baum mit einem Punkt je Knoten hat $L$ Ebenen; bei $n$ Punkten gilt

$$L = \lfloor \log_2 n \rfloor + 1$$

**Suchregel an einem Knoten** mit Teilungskoordinate $j$ und Knotenpunkt $p$: Sei $t = q_j - p_j$. Die Seite der Anfrage wird zuerst durchsucht, die Gegenseite nur, wenn mit dem bisher besten quadrierten Abstand $b$ gilt

$$t^2 < b$$

Die Regel ist richtig, weil jeder Punkt der Gegenseite von $q$ mindestens den Abstand $\lvert t \rvert$ hat.

**Aufbauelemente.** Der Median-Aufbau bewegt in jedem Teil von $m$ Punkten alle $m$ Elemente; die Summe über alle Teile ist

$$S(m) = m + S(\lfloor m/2 \rfloor) + S(m - \lfloor m/2 \rfloor - 1), \qquad S(0) = 0$$

**Q\*.** Mit Aufbaukosten $B$ und Kosten je Anfrage $c_{\text{Baum}}$ und $c_{\text{linear}}$ (in derselben Zähleinheit) lohnt sich der Baum ab

$$Q^* = \frac{B}{c_{\text{linear}} - c_{\text{Baum}}}$$

Anfragen; ist $c_{\text{Baum}} \ge c_{\text{linear}}$, lohnt er sich nie ($Q^* = $ „nie“).

**Literatur.** Bentley (1975) führte den kd-Baum ein; Friedman, Bentley und Finkel (ACM Trans. Math. Softw. 3(3), 209–226, 1977, „An Algorithm for Finding Best Matches in Logarithmic Expected Time“) werden für die logarithmische Erwartungszeit unter Verteilungsannahmen genannt; Weber, Schek und Blott (VLDB 1998, „A Quantitative Analysis and Performance Study for Similarity-Search Methods in High-Dimensional Spaces“) für die Beobachtung, dass Baumverfahren in hoher Dimension zur linearen Suche degenerieren.
Titel und Fundstellen stammen aus Suchtreffern und Übersichten, die Arbeiten selbst sind nicht gelesen; die Faustregel „n ≫ 2^d“ steht in Übersichten zum kd-Baum, die Schwelle selbst wird hier gemessen.
"""
