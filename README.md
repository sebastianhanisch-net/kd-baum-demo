# kd-Baum: Wann hilft ein Suchbaum im Raum bei Nächster-Nachbar-Anfragen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kd-baum-demo.streamlit.app/)** (Adresse `sebastianhanisch-kd-baum-demo`). Quellcode: [github.com/sebastianhanisch-net/kd-baum-demo](https://github.com/sebastianhanisch-net/kd-baum-demo).

Stück der Bäume-Linie „Struktur und Suche“ (`baeume-struktur`) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Vehikel ist der **kd-Baum** für die Suche nach dem nächsten Nachbarn: zu n erfundenen Touren sind je d Kennzahlen bekannt, zu einer neuen Tour wird die ähnlichste gesucht. Sechs Experimente messen, **wann** der Baum gegenüber der linearen Suche hilft, an erfundenen Daten. Andere Stücke der Reihe und verwandte Demos werden nur beim Namen genannt, nicht verlinkt und nicht vorausgesetzt: `suchbaeume-gleichgewicht-demo` (Höhe und Einfügereihenfolge bei Schlüsselbäumen; hier nur ein Verweis, kein Code und keine Zahl daraus), `huffman-demo`, `euclidean-mst-demo`, `dbscan-demo` und `lof-demo` (Verfahren, die viele Nachbaranfragen stellen); `datenbedarf-demo` behandelt den „Fluch der Dimension“ als anderen Gegenstand (Datenmenge für eine Schätzung, nicht Suchkosten).

## Warum dieses Problem

Wer zu jeder neuen Tour die ähnlichste unter 20 000 bekannten finden soll, kann alle 20 000 Abstände rechnen (**lineare Suche**) oder einen **kd-Baum** bauen und Teile des Raums auslassen, die nicht näher sein können. Bei gleichverteilten Daten spart das in niedriger Dimension fast alles; in hoher Dimension besucht der Baum fast jeden Knoten und kostet zusätzlich den Aufbau. Bei strukturierten Daten und Anfragen aus den Daten bleibt der Anteil auch bei d = 50 klein (Experiment 3). Die Demo trennt, **ab welcher Dimension und Punktzahl** das kippt, **wie fair** der Vergleich dabei ist (die lineare Suche darf ihre Abstandsrechnung abbrechen, der Baum auch), **was** Struktur der Daten und Anfragen abseits der Daten ändern und **wann sich der Aufbau lohnt**.

## Modell

* **kd-Baum:** Median-Aufbau, ein Punkt je Knoten (Blattgröße 1; ein Baum mit n Punkten hat n Knoten und floor(log₂ n) + 1 Ebenen). Der Median ist der Punkt an Index m // 2 nach Sortierung nach (Koordinate, Punktnummer). Zwei **Teilungsregeln**: *zyklisch* (Koordinate = Tiefe modulo d) und *Spannweite* (Koordinate mit der größten Spannweite im Teil); sie werden in keinem Satz gemischt. Blattgröße 1 bis 64 in Experiment 4. Aufbau durch Einfügen in Experiment 6.
* **Suche:** erst die Seite der Anfrage, die Gegenseite nur, wenn t² < bester Abstand² (strikt: bei Gleichstand wird abgeschnitten). Ein nächster Nachbar, euklidischer Abstand.
* **Zähleinheiten, nie vermischt:** **Knotenbesuche**, **Abstandsberechnungen** (bei Blattgröße 1 gleich den Knotenbesuchen), **Koordinatenschritte** (je Abstandsberechnung d, plus ein Vergleich je besuchtem inneren Knoten). **Abbruch:** die Abstandsrechnung hört auf, sobald die Teilsumme der Quadrate den besten Abstand² übersteigt; **beide Verfahren bekommen ihn**, die App zeigt beide Fassungen (ohne und mit Abbruch). Die Suche besucht mit und ohne Abbruch dieselben Knoten.
* **Daten (erfunden):** gleichverteilt im Würfel; 20 Cluster (Tourtypen, Streuung 0,03 je Koordinate, Summe von 12 Gleichverteilten minus 6); **Mannigfaltigkeit** (d Merkmale aus k versteckten Treibern: 0,5 + 0,5 sin(Σ a_ij s_j + c_i), Faktoren a_ij gleichverteilt in [1, 6]: eine **Sinus-Familie** mit Frequenzen 1 bis 6, k Treiber sind deshalb nicht k gleichverteilte Dimensionen). **Anfragen:** „aus den Daten“ (frische Punkte derselben Verteilung) oder „gleichverteilt im Würfel“ (abseits der Daten).
* **Aufbaukosten und Q\*:** Q\* = Aufbau ÷ (Kosten je Anfrage der linearen Suche − Kosten des Baums), in vier **Lesarten** (A bis D, siehe unten); der Aufbau zählt die Vergleiche eines gezählten Quickselect.
* **Literatur (Lesestufen):** Bentley 1975 führte den kd-Baum ein (Jahr und Autor aus der Wikipedia-Seite zum kd-Baum, gelesen). Friedman, Bentley und Finkel (ACM Trans. Math. Softw. 3(3), 209–226, 1977, „An Algorithm for Finding Best Matches in Logarithmic Expected Time“) und Weber, Schek und Blott (VLDB 1998, „A Quantitative Analysis and Performance Study for Similarity-Search Methods in High-Dimensional Spaces“): Titel und Fundstelle aus Suchtreffer-Schnipseln, **nicht gelesen**. Die Faustregel „n ≫ 2^d“ steht auf der Wikipedia-Seite zum kd-Baum; die Schwelle selbst misst diese Demo. Die Zahl „ab Dimension 10 bis 16“ steht in keiner der abgerufenen Quellen und wird hier nicht behauptet. Eine Neuheitsaussage gibt es nicht: Stoff und Verfahren sind bekannt, neu ist nur das Ausprobieren und Messen an diesen Zellen.
* Formeln stehen im 📐-Expander der App, je Display-Gleichung ein `$$`-Block.

## Methodik

* **Experiment 1 (eine Anfrage):** Karte mit n Punkten in [0, 10]², bei n = 6 die Handpunkte A (2|3), B (5|4), C (9|6), D (4|7), E (8|1), F (7|2); Zeichnung der Teilungslinien, Besuchsreihenfolge und Suchkreis, Protokoll jedes Schritts, Zähleinheiten für Baum und lineare Suche.
* **Experiment 2 (Dimension und Punktzahl):** gleichverteilt, Anfragen aus derselben Verteilung; live eine Zelle (Regel, d, n, Zufalls-Seed der Seitenleiste), eingefroren das Raster n = 2000, 8000, 32 000, 128 000 × d = 2 bis 20 (Regel zyklisch; 10, 6, 4, 3 Ziehungen mit 100, 60, 40, 30 Anfragen), dazu die Gegenprobe n = 100, 400, 2000 mit d = 2, 5, 10 (5 Ziehungen, 100 Anfragen).
* **Experiment 3 (Struktur, Anfragen abseits):** live für die gewählte Datenart beide Anfragearten; eingefroren n = 20 000 (8 Ziehungen, 40 Anfragen, beide Regeln) und die Zahl der versteckten Treiber k (d = 50, 4 Ziehungen, 30 Anfragen).
* **Experiment 4 (Regel, Blattgröße):** live beide Regeln und die gewählte Blattgröße; eingefroren Blattgröße 1 bis 64 (n = 20 000, Regel zyklisch, 3 Ziehungen, 50 Anfragen) und die Verteilung zyklisch ÷ Spannweite über die 8 Ziehungen von Experiment 3.
* **Experiment 5 (Aufbau, Zeit):** Q\* in vier Lesarten, eingefroren n = 20 000 (8 Ziehungen, 60 Anfragen, Regel zyklisch). **Lesart A:** bewegte Elemente des Aufbaus ÷ eingesparte Knotenbesuche (Einheiten gemischt, nur zum Vergleich mit der Vormessung); **B:** Koordinatenschritte beide ohne Abbruch; **C:** Baum ohne Abbruch gegen lineare Suche mit Abbruch (nur ein Verfahren bricht ab); **D:** beide mit Abbruch (die faire Lesart). Die Wanduhr misst auf Knopfdruck **scipy cKDTree** (Bibliotheksbaum in C, Blattgröße 16) gegen `cdist`; das ist **nicht der gezeigte Baum**. Sie wird nie eingefroren.
* **Experiment 6 (Einfügen):** n = 3000, d = 2 und 5, Reihenfolgen zufällig, nach der ersten Koordinate, nach der Koordinatensumme sortiert (5 Ziehungen, 100 Anfragen); live bis n = 3000 über 3 Ziehungen.
* **Zufall:** SplitMix64 mit eigenem Strom je Zweck (Daten, Anfragen, Parameter der Verteilung, Pivots des Quickselect, Reihenfolgen, Handkarte); Summen laufen von links nach rechts, die Zahlen sind auf Windows und Linux gleich bis auf die letzte Binärstelle der Sinus-Familie (`np.sin`); die eingefrorenen Tabellen werden deshalb mit relativer Toleranz 1e-6 verglichen. Jede Suche im Baum wird gegen die lineare Suche geprüft (gleicher kleinster Abstand), sonst bricht die Rechnung ab.

## Befunde (gemessen, keine Behauptungen)

Alle Werte mit den festen Zufalls-Seeds der Tabellen (`data/kdb_tables.json`, Erzeuger `tools/kdb_make_tables.py`). Jede Zahl ist in `tests/test_claims.py` nachgerechnet (Spalte „Test“). Zähleinheit, Teilungsregel, Datenart und Anfrageart stehen in jeder Zeile.

| Frage | Befund | Test |
|---|---|---|
| Handbeispiel, Anfrage (6 \| 4), Regel zyklisch | der Baum besucht 4 von 6 Punkten (F, B, D, A), Abstand 1; Koordinatenschritte 10 ohne und 8 mit Abbruch gegen 12 und 9 der linearen Suche | `test_handbeispiel` |
| Handbeispiel, Anfrage (8,5 \| 4) | alle 6 Punkte besucht, Koordinatenschritte 15 und 12 gegen 12 und 11: hier verliert der Baum | `test_handbeispiel` |
| Gleichverteilt, Regel zyklisch, Knotenbesuche: erstes Raster-d mit mindestens der Hälfte besuchter Knoten (Raster 2, 4, …, 16, 20) | n = 2000: d = 10; n = 8000: d = 12; n = 32 000: d = 14; n = 128 000: d = 14 | `test_schwelle_erstes_d` |
| Dasselbe bei n = 2000: Anteil besuchter Knoten | d = 2: 0,8 %; d = 8: 25,9 %; d = 10: 67,2 %; d = 16: 99,3 % | `test_schwelle_erstes_d` |
| Gleichverteilt, n = 20 000, Anteil besuchter Knoten (8 Ziehungen) | d = 2: 0,1 %; d = 5: 0,7 %; d = 10: 18,6 % (je Ziehung 16,3 bis 21,9 %); d = 14: 89,4 %; d = 20: 99,7 % | `test_anteil_bei_n20000` |
| Koordinatenschritte **mit Abbruch, beide Verfahren**, n = 20 000: Baum als Anteil der linearen Suche | d = 2: 0,3 %; d = 5: 1,6 %; d = 10: 29,3 %; d = 14: 97,3 %; d = 20: 101,1 % | `test_schritte_beide_mit_abbruch` |
| Koordinatenschritte **ohne Abbruch**, n = 20 000: Baum als Anteil von n · d | d = 10: 19,9 %; d = 14: 93,3 %; d = 20: 102,7 % | `test_schritte_beide_ohne_abbruch` |
| Vorsprung des Baums gegen die lineare Suche mit Abbruch, n = 20 000, d = 10 (8 Ziehungen) | wenn **nur die lineare Suche** abbricht: Mittel 14,0 % (je Ziehung −1,7 bis 25,3 %); wenn **beide** abbrechen: Mittel 70,6 % (65,0 bis 74,4 %) | `test_vorsprung_n20000_d10` |
| Dasselbe bei n = 2000, d = 10 (5 Ziehungen) | nur die lineare Suche bricht ab: der Baum braucht das 2,3-Fache; beide brechen ab: Vorsprung 23,2 % (20,5 bis 25,6 %) | `test_vorsprung_n2000_d10` |
| n = 20 000, d = 14 und d = 20, beide mit Abbruch | d = 14: Vorsprung 2,7 % (1,0 bis 5,4 %); d = 20: −1,1 % (−2,3 bis 0,3 %): gleichauf bis schlechter | `test_vorsprung_n20000_d14_d20` |
| Gegenprobe kleines n und kleines d (n = 100, 400, 2000 × d = 2, 5; beide mit Abbruch) | in allen 6 Zellen und 30 von 30 Ziehungen braucht der Baum weniger Schritte; kleinster Vorsprung 43,2 % (n = 100, d = 5), größter 98,0 % (n = 2000, d = 2) | `test_gegenprobe_kleines_d` |
| Dieselbe Gegenprobe, nur die lineare Suche bricht ab (n = 100, d = 5) | Baum 213 gegen 217 Schritte: in 4 von 5 Ziehungen vorn, Vorsprung im Mittel 1,9 % (Ziehungen −3,4 bis +4,3 %): von null nicht unterscheidbar | `test_gegenprobe_kleines_d` |
| n = 100, d = 10 (beide mit Abbruch) | Baum 471,8 gegen 469,6 Schritte der linearen Suche: gleichauf (in 3 von 5 Ziehungen vorn) | `test_gegenprobe_kleines_d` |
| Aufbau, n = 20 000: bewegte Elemente (Summe der Teilmengengrößen) | 267 248 mit Blättern, 259 056 nur Teilmengen mit mehr als einem Punkt; n = 2000: 19 964 und 18 987 | `test_aufbauelemente` |
| Aufbau, n = 20 000: Vergleiche des gezählten Quickselect (Mittel über 8 Ziehungen) | 736 990 (d = 14) bis 768 086 (d = 10) | `test_aufbauvergleiche` |
| Q\*, n = 20 000, d = 10 (aus den gemittelten Kosten) | A 16,4; B 4,8; C 118,6 (in 1 von 8 Ziehungen nie); D 23,5 Anfragen | `test_qstar_lesarten` |
| Q\*, n = 20 000, d = 2 und d = 5 | d = 2: A 13,4; B 18,5; C 36,6; D 36,6; d = 5: A 13,5; B 7,5; C 30,1; D 29,7 | `test_qstar_lesarten` |
| Q\*, n = 20 000, d = 14 und d = 20 | d = 14: A 126,1; B 39,3; C nie; D 369,2; d = 20: A 5081,8; B und C nie, D nie (nur 1 von 8 Ziehungen mit Q\*) | `test_qstar_lesarten` |
| Anteil besuchter Knoten, n = 20 000, Regel zyklisch, **Anfragen aus den Daten** | 20 Cluster: d = 10 3,8 %, d = 50 6,6 %; Mannigfaltigkeit (k = 2): d = 10 0,2 %, d = 50 0,6 %; gleichverteilt d = 10: 18,7 % | `test_struktur_anfragen` |
| Dieselben Daten, **Anfragen gleichverteilt im Würfel** (abseits), Regel zyklisch | 20 Cluster: d = 10 71,8 %, d = 50 100,0 %; Mannigfaltigkeit: d = 10 84,5 %, d = 50 100,0 %; gleichverteilt d = 10: 18,2 % (kein Unterschied) | `test_struktur_anfragen` |
| Regel Spannweite statt zyklisch, Anteil besuchter Knoten, Anfragen aus den Daten | 20 Cluster d = 50: Spannweite 6,0 % (5,8 bis 6,2 %), zyklisch 6,6 % (6,0 bis 7,5 %); Mannigfaltigkeit d = 50: Spannweite 0,2 % (0,2 bis 0,2 %), zyklisch 0,6 % (0,4 bis 0,7 %) | `test_struktur_anfragen` |
| Besuche zyklisch ÷ Spannweite je Ziehung (8 Ziehungen; größer als 1 heißt, Spannweite besucht weniger) | 20 Cluster d = 10: 0,98 bis 1,09 (in 5 von 8 größer als 1); d = 50: 0,98 bis 1,27 (7 von 8); Mannigfaltigkeit d = 10: 1,43 bis 2,32 (8 von 8); d = 50: 2,06 bis 3,48 (8 von 8); gleichverteilt d = 10: 0,93 bis 1,11 (4 von 8) | `test_regel_verhaeltnisse` |
| Versteckte Treiber k, d = 50, n = 20 000, Regel Spannweite, Anfragen aus den Daten (4 Ziehungen) | k = 1: 0,1 %; k = 2: 0,2 %; k = 3: 0,9 %; k = 5: 20,1 %; k = 8: 97,8 %; k = 12 und 20: 100,0 % | `test_k_versteckt` |
| Dasselbe Verfahren, gleichverteilt, d = 8, n = 20 000 | 4,4 % (3,5 bis 5,3 %) gegen 97,8 % bei k = 8 | `test_k_versteckt` |
| Blattgröße 1 bis 64, n = 20 000, Regel zyklisch, Anfragen aus den Daten (3 Ziehungen) | Knotenbesuche fallen und Abstandsberechnungen steigen mit der Blattgröße in allen drei Fällen (gleichverteilt d = 10: Besuche 4000,6 → 370,4; Abstandsberechnungen 4000,6 → 6372,1) | `test_blattgroesse` |
| Dasselbe, Koordinatenschritte | ohne Abbruch liegt das Minimum bei Blattgröße 2 (gleichverteilt d = 10, 20 Cluster d = 20) bzw. 1 (Mannigfaltigkeit d = 50); mit Abbruch bei 4, 16 und 2, höchstens 4,7 % unter Blattgröße 1 | `test_blattgroesse` |
| Einfügen statt Median-Aufbau, n = 3000, d = 2 (Höhe in Ebenen; Knotenbesuche je Anfrage) | Median 12 und 17,5; zufällig 25,8 (25 bis 27) und 23,5; nach x₀ sortiert 46,0 (40 bis 51) und 64,3; nach Summe sortiert 134,0 (126 bis 140) und 80,2 | `test_einfuegen` |
| Dasselbe bei d = 5 | Median 12 und 101,4; zufällig 25,2 (24 bis 28) und 146,1; nach x₀ 31,8 (30 bis 34) und 172,7; nach Summe 38,0 (31 bis 47) und 182,5 | `test_einfuegen` |
| Preset-Hilfetexte | jede genannte Zahl und Schwelle (4 von 6; weniger als 5 %; mehr als die Hälfte; mehr als 99 %; weniger als 10 %; weniger als 3 %; mehr als 90 %) ist nachgemessen | `test_preset_hilfetexte` |

**Lesart.** (1) Bei kleiner Dimension spart der Baum fast alles (n = 20 000: 0,1 % der Knoten bei d = 2), bei mittlerer wenig (d = 10: 18,6 %, bei n = 2000 schon 67,2 %), bei hoher nichts (d = 20: 99,7 %). Die Schwelle (mindestens die Hälfte besucht) liegt bei d = 10 bis 14 und fällt mit n nicht (Raster Schritt 2; von n = 32 000 zu 128 000 unverändert). (2) **Wie fair der Gegner ist, entscheidet über das Urteil:** darf nur die lineare Suche abbrechen, verliert der Baum bei n = 2000, d = 10 um das 2,3-Fache; darf auch der Baum abbrechen, gewinnt er um 23,2 %. (3) **Bei diesen Strukturen (20 Cluster, Sinus-Familie; n = 20 000, d = 10 und 50, Regel zyklisch) hilft die Struktur nur Anfragen aus den Daten:** sie senkt den Anteil auf wenige Prozent, aber Anfragen abseits der Daten besuchen wieder 71,8 bis 100 % der Knoten (Regel zyklisch). (4) Bei dieser Sinus-Familie verhalten sich k = 8 Treiber nicht wie 8 gleichverteilte Dimensionen (k = 8 von 50: 97,8 %, gleichverteilt d = 8: 4,4 %). (5) Der Aufbau lohnt sich je nach Lesart nach 4,8 bis 118,6 Anfragen (d = 10); bei d = 20 ergeben die gemittelten Kosten der Lesarten B, C und D kein Q\* (Lesart A, Einheiten gemischt: 5081,8). (6) Ohne Ausgleich ist der Baum beim Einfügen höher als die 12 Ebenen des Median-Aufbaus: zufällig 25,2 bis 25,8, sortiert 31,8 bis 134,0 (n = 3000, d = 2 und 5; der Höchstwert 134,0 gilt für d = 2, nach der Koordinatensumme sortiert).

## Befunde und Korrekturen

Abweichungen von der Planung und vom Gegenlesen, die vor dem Bau standen (alles neu gemessen, eigener Generator, Plattform Windows und Linux). **Entscheidungskriterium vor dem Lauf** (im Kopf von `tools/kdb_make_tables.py`): eine Aussage der Planung gilt als bestätigt, wenn die Neumessung dasselbe Vorzeichen und dieselbe Größenordnung zeigt; sonst wird der Text geändert, nicht die Messung.

* **Der Baum bekommt denselben Abbruch wie die lineare Suche.** Die Planung ließ nur die lineare Suche abbrechen; „nur 13 % Vorsprung“ und „bei n = 2000, d = 10 verliert der Baum“ galten nur für diese asymmetrische Fassung (Lesart C). Gemessen sind beide Fassungen (siehe Tabelle): Vorsprung bei n = 20 000, d = 10 im Mittel 14,0 % (nur die lineare Suche bricht ab; je Ziehung −1,7 bis 25,3 %) und 70,6 % (beide); bei n = 2000, d = 10 verliert der Baum im ersten Fall und gewinnt 23,2 % im zweiten; bei d = 14 liegen beide gleichauf (2,7 %).
* **„13 %“ war eine Ziehung.** Die Zahl hatte keine Spanne; hier steht der Mittelwert mit der Spanne über 8 Ziehungen. Der Anteil besuchter Knoten bei n = 20 000, d = 10 liegt bei 18,6 % (16,3 bis 21,9 % je Ziehung; Planung und Vormessung nannten 18,7 % und 18,1 %).
* **Zwei Teilungsregeln, nie in einem Satz gemischt.** Die Planung nannte für Cluster und Mannigfaltigkeit bei d = 50 Zahlen der Regel Spannweite neben solchen der Regel zyklisch. Hier steht die Regel bei jeder Zahl: Spannweite 6,0 % und 0,2 %, zyklisch 6,6 % und 0,6 % (Cluster und Mannigfaltigkeit, d = 50, n = 20 000). Bei Clustern mit d = 10 und bei gleichverteilten Daten ist die Regel ohne Unterschied (Verhältnis 0,98 bis 1,09 bzw. 0,93 bis 1,11).
* **„Bei d ≤ 5 gewinnt der Baum immer“ ist ein Absolutwort.** Gemessen ist: beide mit Abbruch gewinnt er in allen 30 Ziehungen der 6 Zellen n = 100, 400, 2000 × d = 2, 5; nur gegen die lineare Suche mit Abbruch **und ohne eigenen Abbruch** ist n = 100, d = 5 kein Vorteil mehr nachweisbar (213 gegen 217 Schritte). Die App und diese Tabelle nennen das Raster, nicht „immer“.
* **Das Zeit-Verdikt misst einen anderen Baum.** Die Wanduhr gilt für scipy cKDTree (Blattgröße 16, Regel der Bibliothek), nicht für den gezeigten Python-Baum mit Blattgröße 1; der Zusatz der Planung („obwohl der gezeigte Baum fast alle Knoten besucht“) ist gestrichen, weil die Besuchsquote des einen Baums nichts über die Zeit des anderen sagt. Die Begründung des Bands „±30 %“ ist ersetzt: zwei Läufe derselben Zelle (n = 5000, d = 50) lieferten das Verhältnis Baum ÷ linear 2,23 und 3,36, also 50 % Unterschied. Das Verdikt ist deshalb dreiwertig: „schneller“ nur, wenn der größte Quotient über 9 Wiederholungen unter 1 liegt, „langsamer“ nur, wenn der kleinste über 1,5 liegt, sonst „nicht unterscheidbar“.
* **Q\*-Lesarten eingefroren, live nur die Zeit.** Die Planung rechnete Experiment 5 live; der Python-Aufbau mit gezähltem Quickselect bei n = 20 000 sprengt das Live-Budget der Cloud. Die Lesarten A bis D stehen in `data/kdb_tables.json`, live läuft nur der scipy-Zeitreiter auf Knopfdruck. Q\* wird aus den **über die Ziehungen gemittelten Kosten** gerechnet (nicht als Mittel der Q\* je Ziehung): bei d = 10 liegt Lesart C in einer Ziehung bei „nie“, in den anderen bei 68,7 bis 184,4, das Mittel der Einzelwerte wäre instabil.
* **Mannigfaltigkeit heißt hier Sinus-Familie mit Frequenzen 1 bis 6.** Der Vergleich „k = 8 liegt über gleichverteilt d = 8“ ist bei gleichem n gemessen (n = 20 000, Regel Spannweite): 97,8 % gegen 4,4 %; der Abstand ist größer als die Planung (n = 8000) vermuten ließ.
* **Rechenbudget.** Die Vormessung rechnete mit 3 bis 6 µs je Knotenbesuch; gemessen sind etwa 1 µs. Das Live-Budget steigt deshalb auf höchstens 300 000 Knotenbesuche je Zelle (n ≤ 5000, höchstens 60 Anfragen), die eingefrorenen Tabellen haben mehr Ziehungen als geplant.
* **Namen und Kanten.** Die Module heißen `kdb_algorithm` und `kdb_scenario` (Gerüst von `new_demo.py`), nicht `kdb_core` und `kdb_data`. Die Kante vom Suchbaum-Stück `suchbaeume-gleichgewicht-demo` her ist ein Verweis im Text (weiche Kante); diese Demo importiert nichts daraus und nutzt keine Zahl daraus. Die Adresse `sebastianhanisch-kd-baum-demo` hat 29 Zeichen.
* **Median bei geraden Zahlen:** wo ein Median vorkommt, ist es der Mittelwert der beiden mittleren Werte (bei einer geraden Zahl von Ziehungen wäre der obere der beiden mittleren Werte ein verzerrtes Ergebnis; die Funktion ist in `tests/test_verdicts.py` geprüft).

## Ehrliche Grenzen

**Annahmen**
* Alle Daten sind erfunden: gleichverteilt, 20 Cluster mit Streuung 0,03, Sinus-Familie; Anwendungsbeispiel Tourenkennzahlen, **keine Beratung** und keine Aussage über echte Touren.
* Ein nächster Nachbar, euklidischer Abstand, ein statischer Datenbestand (Experiment 6 fügt nur ein, löscht nicht).
* Gezählt werden Knotenbesuche, Abstandsberechnungen, Koordinatenschritte und Quickselect-Vergleiche; **Sekunden** nur auf Knopfdruck für den Bibliotheksbaum.

**Grenzen**
* Gemessen sind die gezeigten Zellen (Datenart, Regel, d, n, Blattgröße, Anfrageart); jedes Verdikt gilt für seine Zelle. Das Raster der Schwelle hat Schritt 2 in d (ab d = 16 Schritt 4).
* Nicht gemessen: mehrere Nachbarn, andere Abstände, Bereichsanfragen, Löschen, Bäume mit Ausgleich beim Einfügen, Speicher und Cache, echte Tourendaten.
* Die Mannigfaltigkeit ist eine einzige Familie (Sinus mit Frequenzen 1 bis 6); andere Einbettungen können anders liegen.
* Q\* mit Lesart A mischt die Einheiten (Elemente gegen Besuche) und steht nur zum Vergleich mit der Vormessung; die faire Lesart ist D.

**Bekannte Probleme und Unsicherheiten**
* Die Schwelle „n ≫ 2^d“ stammt aus einer Übersicht (Wikipedia), die Titel von Friedman–Bentley–Finkel 1977 und Weber–Schek–Blott 1998 aus Suchtreffern; die Originale sind nicht gelesen.
* Die Wanduhr hängt von Rechner und Lauf ab (bis 50 % zwischen zwei Läufen derselben Zelle) und gilt für den Bibliotheksbaum.
* Die Anzeige auf dem Telefon und die Bedienung per Mausklick im Browser sind nicht getestet (nur Streamlit-AppTest); Linux wird erst von der CI geprüft.

## Verifikation

Die Suite hat 183 Tests (`pytest tests`).

- **Kern gegen unabhängige Bezüge:** Vollsuche (`math.fsum`), scipy cKDTree und eine rekursive Fassung (`tests/reference_trees.py`); **alle 4368** Fünf-Punkt-Teilmengen des Gitters {0, 1/8, 2/8, 3/8}² mit 15 Anfragen, beide Regeln und mehrere Blattgrößen; zwei absichtlich falsche Suchen („Gegenseite nie“, „|t| statt t²“) werden gefunden; Stapel- und rekursive Suche besuchen dieselben Knoten in derselben Reihenfolge (`tests/test_oracle_kd_baum.py`).
- **Handbeispiel** (sechs Punkte, vier Anfragen, alle Zähler, Besuchsreihenfolge, Höhe, Aufbauelemente 14 und 11), Höhe = floor(log₂ n) + 1 für n = 1 bis 80 und weitere, Aufbauelemente 19 964 und 267 248 aus der Rekursion, Quickselect-Erwartung 8/3 für drei Werte, Abbruchschleife gegen die vektorisierte Fassung (`tests/test_algorithm.py`); Randfälle n = 1, n = 2, d = 1, gleiche Punkte, Abstand 0, Blattgröße über n (`tests/test_edge_cases.py`).
- **Verdikte** an von Hand gesetzten Werten, jeder Zweig und jede Schwelle (`tests/test_verdicts.py`).
- **Zahlen dieser README:** `tests/test_claims.py` rechnet jede Zahl der Tabelle und der Lesart nach (Spalte „Test“); `tools/kdb_make_tables.py --check` rechnet alle eingefrorenen Blöcke neu und vergleicht (relative Toleranz 1e-6), die kleinen Blöcke zusätzlich `tests/test_tables.py`.
- **Presets und Layout:** vollständig, innerhalb der Reglergrenzen, jeder Regler in `SETTING_SPECS`, jedes Preset setzt jeden Regler (`tests/test_presets.py`, `tests/test_layout.py`).
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler an beiden Grenzen, jede Option jeder Auswahl, schlechtester Fall am Reglermaximum unter 60 s), Footer, Laufzeit-Importe, Aktualisierung der Hilfsmodule (`tests/test_app.py` und `tests/test_app_extra.py`, `tests/test_layout.py`, `tests/test_footer.py`, `tests/test_runtime_imports.py`, `tests/test_modul_frisch.py`).
- **Zufall:** `kdb_rng.py` ist eine Kopie der Vorlage mit gespeichertem Hash; der vektorisierte Block ist gleich dem Einzelstrom (`tests/test_scenario.py`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App (sechs Experimente) |
| `kdb_algorithm.py` | Kern: kd-Baum (Median-Aufbau, Einfügen), Suche mit Zählern, lineare Suche, gezählter Quickselect |
| `kdb_constants.py` | Regler-Grenzen, feste Annahmen, Raster der Tabellen, Farben, Presets |
| `kdb_evaluation.py` | Zellen, Q\*-Lesarten, Verdikte als reine Funktionen, Zeilen der eingefrorenen Blöcke |
| `kdb_layout.py` | Fester Kopf (Stylesheet) |
| `kdb_presets.py` | Adresszeile, Presets (Schnellstart oben, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `kdb_rng.py` | SplitMix64 (Kopie der Vorlage, Hash im Test) |
| `kdb_scenario.py` | Datenarten, Anfragen, Handkarte, Einfügereihenfolgen, vektorisierte Zufallsblöcke |
| `kdb_stats.py` | Mittel, Standardfehler, Zahlenformat |
| `kdb_tables.py` | eingefrorene Blöcke und ihr Vergleich |
| `kdb_texts.py` | feste Texte der App |
| `kdb_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `data/kdb_tables.json` | die eingefrorenen Tabellen |
| `tools/kdb_make_tables.py` | erzeugt oder prüft (`--check`) die Tabellen; Entscheidungskriterien im Kopf |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt; scipy nur für die Zeitmessung) |
| `tests/` | Orakel, Handbeispiel, Verdikte, Zahlen der README, Tabellen, Presets, Layout, AppTest, Footer, Importe |

## Bewusst nicht umgesetzt

* **Mehrere Nachbarn, Bereichsanfragen, andere Abstände:** ändern die Suchregel und die Zähleinheiten.
* **Löschen und Ausgleich beim Einfügen:** Experiment 6 zeigt nur den Preis des Einfügens ohne Ausgleich.
* **Näherungsverfahren für hohe Dimension:** stehen außerhalb dieser Demo.
* **Zeitmessung des gezeigten Baums:** Python-Zeit sagt über den Algorithmus wenig; gemessen wird nur der Bibliotheksbaum, nur auf Knopfdruck.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Tabellen prüfen: `python tools/kdb_make_tables.py --check`.

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
