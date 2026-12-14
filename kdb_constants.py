"""Konstanten: Regler-Grenzen, feste Annahmen, Zufalls-Seeds je Zweck, Presets und Farben.

Rechenbudget (DEMO-PLAYBOOK 1c): die Live-Rechnung der Experimente 2 bis 4 besucht je Zelle höchstens LIVE_WORK_MAX Knoten (n mal Anfragen, im ungünstigsten Fall besucht jede Anfrage alle n Knoten);
gemessen lokal etwa 1 bis 2 µs je Knotenbesuch (bei d = 50 mehr), also unter 1 s je Zelle (die Cloud ist etwa 3-mal langsamer). Alles Größere ist eingefroren (data/kdb_tables.json, tools/kdb_make_tables.py --check).
Komplexität am Reglermaximum: Aufbau O(n log n · d) (Sortierung je Knoten), Suche im ungünstigsten Fall O(n · d) je Anfrage."""

# --- Regler ------------------------------------------------------------------------------------------------------------------------------
N_SCHRITT_MIN, N_SCHRITT_MAX, DEFAULT_N_SCHRITT = 6, 400, 6      # Experiment 1: bei n = 6 sind es die sechs Punkte des Handbeispiels
Q_COORD_MIN, Q_COORD_MAX, DEFAULT_QX, DEFAULT_QY = 0.0, 10.0, 6.0, 4.0
Q_COORD_STEP = 0.5
D_MIN, D_MAX, DEFAULT_D = 2, 50, 5
N_MIN, N_MAX, DEFAULT_N = 200, 5000, 2000
Q_ANZ_MIN, Q_ANZ_MAX, DEFAULT_Q_ANZ = 10, 60, 30
K_MIN, K_MAX, DEFAULT_K = 1, 20, 2
SEED_MAX, DEFAULT_SEED = 999999, 35
N_INS_MIN, N_INS_MAX, DEFAULT_N_INS = 200, 3000, 1000

REGELN = ("zyklisch", "Spannweite")
DEFAULT_REGEL = "zyklisch"
DATENARTEN = ("gleichverteilt", "20 Cluster", "Mannigfaltigkeit")
DEFAULT_DATEN = "gleichverteilt"
ANFRAGEARTEN = ("aus den Daten", "gleichverteilt im Würfel")
DEFAULT_ANFRAGEN = "aus den Daten"
LEAF_OPTIONS = (1, 2, 4, 8, 16, 32, 64)
DEFAULT_LEAF = 8
N_ZEIT_OPTIONS = (1000, 5000, 20000)
DEFAULT_N_ZEIT = 5000
REIHENFOLGEN = ("zufällig", "sortiert nach x₀", "sortiert nach Summe")
DEFAULT_REIHENFOLGE = "sortiert nach Summe"
D_INS_OPTIONS = (2, 5)
DEFAULT_D_INS = 2

# --- feste Annahmen -------------------------------------------------------------------------------------------------------------------------
CLUSTER_ANZAHL = 20                  # Tourtypen
CLUSTER_STREUUNG = 0.03              # Streuung je Koordinate um den Mittelpunkt des Tourtyps (Summe von 12 Gleichverteilten, siehe kdb_scenario)
FREQ_LO, FREQ_SPAN = 1.0, 5.0        # Mannigfaltigkeit: Faktoren der Sinus-Familie liegen gleichverteilt in [1, 6]
HAND_BOX = 10.0                      # Experiment 1: Punkte in [0, 10]^2
LIVE_WORK_MAX = 300000               # Knotenbesuche je Zelle im ungünstigsten Fall (n mal Anfragen): N_MAX · Q_ANZ_MAX
LIVE_STEP_TRACE_MAX = 40             # Tabelle der Schritte in Experiment 1 bis zu dieser Zahl besuchter Knoten
ZEIT_WIEDERHOLUNGEN = 9
ZEIT_STAPEL = 200
ZEIT_BAND_LANGSAMER = 1.5            # Minimum des Verhältnisses Baum ÷ linear über 9 Wiederholungen: darüber „langsamer“ (zwei Läufe derselben Zelle wichen bis zu 50 % voneinander ab)

# --- Zufalls-Seeds je Zweck (getrennte Ströme, nie derselbe Strom für Daten und Anfragen) -------------------------------------------------------
ZWECK_DATEN, ZWECK_ANFRAGEN, ZWECK_PARAMETER, ZWECK_PIVOT, ZWECK_REIHENFOLGE, ZWECK_PUNKTE_HAND, ZWECK_ABSEITS = 1, 2, 3, 4, 5, 6, 7
SEED_TABELLEN = 20261214             # Basis aller eingefrorenen Tabellen

# --- Raster der eingefrorenen Tabellen ------------------------------------------------------------------------------------------------------
N_SCHWELLE = (2000, 8000, 32000, 128000)
D_SCHWELLE = (2, 4, 6, 8, 10, 12, 14, 16, 20)
Q_SCHWELLE = {2000: 100, 8000: 60, 32000: 40, 128000: 30}
DRAWS_SCHWELLE = {2000: 10, 8000: 6, 32000: 4, 128000: 3}
N_EINHEITEN = 20000
D_EINHEITEN = (2, 5, 10, 14, 20)
DRAWS_EINHEITEN, Q_EINHEITEN = 8, 60
N_STRUKTUR = 20000
D_STRUKTUR = (10, 50)
DRAWS_STRUKTUR, Q_STRUKTUR = 8, 40
K_RASTER = (1, 2, 3, 5, 8, 12, 20)
DRAWS_K, Q_K, D_K = 4, 30, 50
N_BLATT, DRAWS_BLATT, Q_BLATT = 20000, 3, 50
N_EINFUEGEN, DRAWS_EINFUEGEN, Q_EINFUEGEN = 3000, 5, 100
N_KLEIN = (100, 400, 2000)
D_KLEIN = (2, 5, 10)
DRAWS_KLEIN, Q_KLEIN = 5, 100

# --- Farben --------------------------------------------------------------------------------------------------------------------------------
COLOR_VISITED = "#2F6B65"
COLOR_OTHER = "rgba(150,150,150,0.55)"
COLOR_LINE = "#4c78a8"
COLOR_QUERY = "#d1495b"
COLOR_BEST = "#e8a33d"
COLOR_SPLIT = "rgba(76,120,168,0.55)"
N_COLORS = {2000: "#4c78a8", 8000: "#2F6B65", 32000: "#e8a33d", 128000: "#d1495b"}

# --- Presets --------------------------------------------------------------------------------------------------------------------------------
# Ein Preset nennt nur, was vom Standard abweicht; apply_preset setzt jeden Regler (auch den, zu dem es nichts sagt, auf den Standardwert).
PRESETS = {
    "Sechs Punkte von Hand": {},
    "Karte mit Depots (d=2)": {"n_schritt": 60, "qx": 3.5, "qy": 7.5, "d_dim": 2, "n_dim": 2000},
    "Tour-Kennzahlen (d=10)": {"d_dim": 10, "n_dim": 2000},
    "Hohe Dimension, gleichverteilt (d=30)": {"d_dim": 30, "n_dim": 2000},
    "Zwanzig Tourtypen (d=50)": {"daten": "20 Cluster", "d_dim": 50, "n_dim": 5000},
    "Zwei Treiber (d=50)": {"daten": "Mannigfaltigkeit", "k_versteckt": 2, "d_dim": 50, "n_dim": 5000},
    "Anfrage abseits der Daten": {"daten": "Mannigfaltigkeit", "k_versteckt": 2, "d_dim": 50, "n_dim": 5000, "anfragen": "gleichverteilt im Würfel"},
}
PRESET_HELP = {
    "Sechs Punkte von Hand": "Der kleinste Fall: sechs erfundene Punkte, Anfrage (6 | 4) in Experiment 1. Der Baum besucht 4 von 6 Punkten, die Gegenseite der Wurzel wird bei Gleichstand abgeschnitten. Die übrigen Experimente laufen mit den Standardwerten (d = 5, n = 2 000).",
    "Karte mit Depots (d=2)": "60 erfundene Depots auf einer Karte, Anfrage (3,5 | 7,5) in Experiment 1; in den Experimenten 2 bis 4 d = 2 und 2 000 Punkte: der Baum besucht weniger als 5 % der Knoten (Fall mit klarem Vorteil).",
    "Tour-Kennzahlen (d=10)": "Zehn erfundene Merkmale je Tour, 2 000 gleichverteilte Touren: der Baum besucht mehr als die Hälfte der Knoten.",
    "Hohe Dimension, gleichverteilt (d=30)": "Dreißig Merkmale, 2 000 gleichverteilte Touren: der Baum besucht mehr als 99 % der Knoten (Fall ohne Vorteil bei den Knotenbesuchen).",
    "Zwanzig Tourtypen (d=50)": "50 Merkmale, 5 000 Touren aus 20 Tourtypen: Anfragen aus den Daten besuchen weniger als 10 % der Knoten.",
    "Zwei Treiber (d=50)": "50 Merkmale, die aus zwei versteckten Treibern entstehen (Länge und Stoppzahl wären solche): Anfragen aus den Daten besuchen weniger als 3 % der Knoten (Regel zyklisch).",
    "Anfrage abseits der Daten": "Dieselben Daten wie „Zwei Treiber“, aber die Anfragen kommen gleichverteilt aus dem ganzen Würfel: der Baum besucht mehr als 90 % der Knoten.",
}
