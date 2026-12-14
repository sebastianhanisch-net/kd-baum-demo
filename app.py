"""kd-Baum: Wann hilft ein Suchbaum im Raum bei Nächster-Nachbar-Anfragen? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Sechs Experimente: eine Anfrage auf einer Karte, Dimension und Punktzahl, Struktur der Daten und Anfragen abseits der Daten, Teilungsregel und Blattgröße, Aufbaukosten (Q*) und Zeit,
Einfügen statt Median-Aufbau. Aufbau und Regeln: DEMO-PLAYBOOK §2. Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import kdb_constants as C
import kdb_evaluation as ev
import kdb_tables as TB
import kdb_texts as TX
import kdb_visualization as V
from kdb_layout import dunkles_design, kopf_css
from kdb_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from kdb_stats import de, de_int

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="kd-Baum – Sebastian Hanisch", layout="wide")


# --- zwischengespeicherte Rechnungen (Schlüssel = alle Eingaben inklusive Zufalls-Seed) ----------------------------------------------------

@st.cache_data(show_spinner=False)
def _tables():
    return TB.load()


@st.cache_data(show_spinner=False)
def _dim(d, n, q, regel, seed):
    return ev.dimension_live(d, n, q, regel, seed)


@st.cache_data(show_spinner=False)
def _struct(art, d, k, n, regel, q, seed):
    return ev.structure_live(art, d, k, n, regel, q, seed)


@st.cache_data(show_spinner=False)
def _tuning(art, d, k, n, kind, regel, leaf, q, seed):
    return ev.tuning_live(art, d, k, n, kind, regel, leaf, q, seed)


@st.cache_data(show_spinner=False)
def _ins(d, n, art, seed):
    return ev.insertion_live(d, n, art, seed)


def _show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def _p(x, digits=1):
    return de(100.0 * x, digits) + " %"


def _f(x, digits=1):
    return "nie" if x is None else de(x, digits)


# --- Kopf, Einleitung, „So funktioniert“ ------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(TX.TITLE)
st.markdown(TX.INTRO_MARKDOWN)

T = _tables()
with st.expander("So funktioniert ein kd-Baum", expanded=True):
    st.markdown(TX.HOW_MARKDOWN)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Experiment 1: Eine Anfrage")
    n_schritt = st.slider("Punkte n auf der Karte", *bounds("n_schritt"), key="n_schritt", help="n = 6: die sechs Punkte A bis F des Handbeispiels; sonst zufällige Punkte in [0, 10]².")
    qx = st.slider("Anfrage x", *bounds("qx"), key="qx", step=C.Q_COORD_STEP)
    qy = st.slider("Anfrage y", *bounds("qy"), key="qy", step=C.Q_COORD_STEP)
    regel = st.selectbox("Teilungsregel", C.REGELN, key="regel", help="Gilt für die Experimente 1 bis 4: zyklisch = Koordinate nach Tiefe modulo d; Spannweite = Koordinate mit der größten Spanne im Teil.")
    st.header("⚙️ Experimente 2 bis 4: Daten")
    d_dim = st.slider("Dimension d", *bounds("d_dim"), key="d_dim", help="Zahl der erfundenen Kennzahlen je Tour.")
    n_dim = st.slider("Punkte n", *bounds("n_dim"), key="n_dim", step=100)
    q_anz = st.slider("Anfragen je Messung", *bounds("q_anz"), key="q_anz", help="Mittel über diese Zahl Anfragen.")
    daten = st.selectbox("Datenart", C.DATENARTEN, key="daten", help="gleichverteilt: im Würfel; 20 Cluster: 20 Tourtypen; Mannigfaltigkeit: aus k versteckten Treibern erzeugt.")
    k_versteckt = st.slider("Versteckte Treiber k (wirkt nur bei Mannigfaltigkeit)", *bounds("k_versteckt"), key="k_versteckt", help="Zahl der Treiber, aus denen die d Merkmale entstehen; bei den anderen Datenarten ohne Wirkung.")
    anfragen = st.selectbox("Anfragen", C.ANFRAGEARTEN, key="anfragen", help="aus den Daten: Anfragen sehen aus wie die Punkte; gleichverteilt im Würfel: Anfragen abseits der Daten.")
    leaf = st.select_slider("Blattgröße (Experiment 4)", options=C.LEAF_OPTIONS, key="leaf", help="Punkte je Blatt; 1 = ein Punkt je Knoten (Standard der Experimente 1 bis 3).")
    st.header("⚙️ Experiment 5: Zeit")
    n_zeit = st.select_slider("Punkte n für die Zeitmessung", options=C.N_ZEIT_OPTIONS, key="n_zeit", help="Die Messung nimmt die Dimension d aus der Seitenleiste.")
    st.header("⚙️ Experiment 6: Einfügen")
    reihenfolge = st.selectbox("Einfügereihenfolge", C.REIHENFOLGEN, key="reihenfolge")
    d_ins = st.select_slider("Dimension d", options=C.D_INS_OPTIONS, key="d_ins")
    n_ins = st.slider("Punkte n", *bounds("n_ins"), key="n_ins", step=100)
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1, help="Wirkt auf Karte, Daten, Anfragen und Reihenfolgen.")
    st.button("🎲 Neue Zufallsziehung", width="stretch", on_click=randomize_seed)

sync_query_params({k: st.session_state[k] for k in (
    "n_schritt", "qx", "qy", "regel", "d_dim", "n_dim", "q_anz", "daten", "k_versteckt", "anfragen", "leaf", "n_zeit", "reihenfolge", "d_ins", "n_ins", "seed")})
seed = int(seed)
d_dim, n_dim, q_anz, n_schritt, k_versteckt, n_ins = int(d_dim), int(n_dim), int(q_anz), int(n_schritt), int(k_versteckt), int(n_ins)
k_live = k_versteckt if daten == "Mannigfaltigkeit" else 2

# --- Experiment 1 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Eine Anfrage auf der Karte")
st.caption(f"{TX.EXP1_CAPTION} Teilungsregel {regel}, Zufalls-Seed {seed}.")
o = ev.one_query(n_schritt, qx, qy, regel, seed)
res, lin, names = o["res"], o["lin"], o["names"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Knotenbesuche (Baum)", de_int(res.visits), delta=f"von {de_int(n_schritt)} Punkten", delta_color="off")
c2.metric("Abstandsberechnungen (Baum)", de_int(res.dists), delta=f"lineare Suche: {de_int(n_schritt)}", delta_color="off")
c3.metric("Höhe des Baums (Ebenen)", de_int(o["tree"].height()))
c4.metric("Abstand zum nächsten Punkt", de(res.dist2 ** 0.5, 2), delta=f"Punkt {names[res.index]}", delta_color="off")
st.plotly_chart(V.build_map(o), width="stretch", key="map_chart")
st.markdown("**Zähleinheiten für diese eine Anfrage (nie vermischt)**")
st.dataframe(
    [
        {"Verfahren": "kd-Baum", "Knotenbesuche": res.visits, "Abstandsberechnungen": res.dists, "Koordinatenschritte ohne Abbruch": res.steps_full, "Koordinatenschritte mit Abbruch": res.steps_abort},
        {"Verfahren": "lineare Suche", "Knotenbesuche": n_schritt, "Abstandsberechnungen": n_schritt, "Koordinatenschritte ohne Abbruch": lin[2], "Koordinatenschritte mit Abbruch": lin[3]},
    ],
    hide_index=True, width="stretch",
)
st.caption(
    "Koordinatenschritte: je Abstandsberechnung d Schritte (ohne Abbruch) plus ein Vergleich je besuchtem inneren Knoten; mit Abbruch endet jede Abstandsrechnung, sobald die Teilsumme der Quadrate den besten Abstand² übersteigt. "
    "Beide Verfahren bekommen denselben Abbruch."
)
with st.expander("Schritt für Schritt (Protokoll der Suche)", expanded=n_schritt == C.DEFAULT_N_SCHRITT):
    if len(o["events"]) <= C.LIVE_STEP_TRACE_MAX:
        rows = []
        for i, e in enumerate(o["events"], 1):
            if e["art"] == "besuch":
                p = names[e["punkt"]] if e["punkt"] is not None else "/".join(names[j] for j in e["punkte"])
                rows.append({"Schritt": i, "Ereignis": f"besucht Punkt {p}", "Abstand² zur Anfrage": de(e["dist2"], 2), "bester Abstand² danach": de(e["best"], 2),
                             "Abstand² zur Teilungsebene": "–" if e["t2"] is None else de(e["t2"], 2)})
            else:
                rows.append({"Schritt": i, "Ereignis": "Gegenseite abgeschnitten", "Abstand² zur Anfrage": "–", "bester Abstand² danach": de(e["best"], 2), "Abstand² zur Teilungsebene": de(e["t2"], 2)})
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Die Gegenseite wird abgeschnitten, wenn der Abstand² zur Teilungsebene nicht kleiner ist als der beste Abstand² (bei Gleichstand ebenfalls).")
    else:
        st.caption(f"Das Protokoll hat mehr als {C.LIVE_STEP_TRACE_MAX} Schritte und wird nicht gezeigt; die Zähleinheiten oben gelten.")
_show(ev.verdict_one_query(n_schritt, res.visits, res.dist2, res.index, lin[0], names))

st.markdown("---")

# --- Experiment 2 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Wie hängt der Nutzen von Dimension und Punktzahl ab?")
st.caption(TX.EXP2_CAPTION)
with st.spinner("Rechnet die Zelle …"):
    cell2 = _dim(d_dim, n_dim, q_anz, regel, seed)
e1, e2, e3 = st.columns(3)
e1.metric("Anteil besuchter Knoten", _p(cell2["share"]), delta=f"Standardfehler {de(100.0 * cell2['visits_se'] / n_dim, 1)} Prozentpunkte", delta_color="off")
e2.metric("Koordinatenschritte mit Abbruch (Baum)", de(cell2["steps_abort"], 0), delta=f"lineare Suche mit Abbruch: {de(cell2['lin_abort'], 0)}", delta_color="off")
e3.metric("Koordinatenschritte ohne Abbruch (Baum)", de(cell2["steps_full"], 0), delta=f"lineare Suche: {de_int(cell2['lin_full'])}", delta_color="off")
st.plotly_chart(V.build_dimension(T, cell2, d_dim, n_dim, regel), width="stretch", key="dim_chart")
st.caption(
    f"Eingefroren: Teilungsregel zyklisch, gleichverteilte Daten und Anfragen aus derselben Verteilung; die senkrechte Linie zeigt die Zahl der Teilungsebenen L − 1 = {ev.levels_split(n_dim)} bei n = {de_int(n_dim)}. "
    "Die Live-Zelle nimmt Regel, d, n und Zufalls-Seed der Seitenleiste; Datenart und Anfragen sind hier immer gleichverteilt, damit sie zu den Linien passen."
)
_show(ev.verdict_dimension(cell2, d_dim, n_dim, regel, q_anz, T))
with st.expander("Eingefroren: Anteil besuchter Knoten über d und n (Tabelle)"):
    srows = ev.schwelle_rows(T)
    st.dataframe(
        [{"n": de_int(r["n"]), "Ziehungen": r["Ziehungen"], "Anfragen je Ziehung": r["Anfragen"], **{f"d = {d}": _p(r[f"d={d}"], 1) for d in T["schwelle"]["d"]},
          "erstes d mit Anteil ≥ 50 %": r["erstes d mit Anteil ≥ 0,5"]} for r in srows],
        hide_index=True, width="stretch",
    )
    st.caption("Mittel über die Ziehungen, Teilungsregel zyklisch, ein Punkt je Knoten. Die Rasterschritte in d sind 2 (bis d = 16), danach 4.")
with st.expander("Gegenprobe: kleine Punktzahlen, kleine Dimension (eingefroren)"):
    ks = ev.kleinn_summary(T)
    st.dataframe(
        [{"n": r["n"], "d": r["d"], "Anteil besuchter Knoten": _p(r["share"]), "Koordinatenschritte Baum (ohne Abbruch)": de(r["steps_full"], 0), "Baum (mit Abbruch)": de(r["steps_abort"], 0),
          "lineare Suche (mit Abbruch)": de(r["lin_abort"], 0), "Ziehungen, in denen der Baum mit Abbruch weniger Schritte braucht": f"{r['wins_abort']} von {r['draws']}"} for r in ks],
        hide_index=True, width="stretch",
    )
    st.caption("Nur die Spalte „mit Abbruch“ ist ein fairer Vergleich gegen die lineare Suche mit Abbruch.")

st.markdown("---")

# --- Experiment 3 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Struktur der Daten und Anfragen abseits der Daten")
st.caption(f"{TX.EXP3_CAPTION} Aktuell: Datenart {daten}" + (f", k = {k_versteckt}" if daten == "Mannigfaltigkeit" else "") + f", d = {d_dim}, n = {de_int(n_dim)}, Teilungsregel {regel}.")
with st.spinner("Rechnet beide Anfragearten …"):
    sa, sb = _struct(daten, d_dim, k_live, n_dim, regel, q_anz, seed)
f1, f2 = st.columns(2)
f1.metric("Anfragen aus den Daten", _p(sa["share"]), delta="Anteil besuchter Knoten", delta_color="off")
f2.metric("Anfragen gleichverteilt im Würfel", _p(sb["share"]), delta="Anteil besuchter Knoten", delta_color="off")
st.plotly_chart(V.build_structure(sa, sb), width="stretch", key="struct_chart")
_show(ev.verdict_structure(sa, sb, daten, d_dim, n_dim, regel, q_anz))
with st.expander("Eingefroren: n = 20 000, beide Teilungsregeln, beide Anfragearten"):
    ss = ev.struktur_summary(T)
    st.dataframe(
        [{"Fall": key.replace("|", ", d = "), "Regel": rule, "Anfragen aus den Daten": f"{_p(v[rule]['aus'])} ({_p(v[rule]['aus_lo'])} bis {_p(v[rule]['aus_hi'])})",
          "gleichverteilt im Würfel": f"{_p(v[rule]['abs'])} ({_p(v[rule]['abs_lo'])} bis {_p(v[rule]['abs_hi'])})"} for key, v in ss.items() for rule in C.REGELN],
        hide_index=True, width="stretch",
    )
    st.caption(f"Anteil besuchter Knoten, Mittel über {T['struktur']['draws']} Ziehungen mit je {T['struktur']['q']} Anfragen (in Klammern kleinster bis größter Wert); Mannigfaltigkeit mit k = {T['struktur']['k']}.")
with st.expander("Eingefroren: wie viele versteckte Treiber verträgt der Baum? (d = 50, n = 20 000)"):
    krows, g8 = ev.k_summary(T)
    st.dataframe([{"k": r["k"], "Anteil besuchter Knoten": f"{_p(r['share'])} ({_p(r['lo'])} bis {_p(r['hi'])})"} for r in krows], hide_index=True, width="stretch")
    st.caption(
        f"Mannigfaltigkeit, Anfragen aus den Daten, Teilungsregel Spannweite, Mittel über {T['k_versteckt']['draws']} Ziehungen. Zum Vergleich: gleichverteilte Daten mit d = 8 bei gleichem n und gleicher Regel "
        f"{_p(g8['share'])} ({_p(g8['lo'])} bis {_p(g8['hi'])}); die Sinus-Familie hat Faktoren zwischen 1 und 6, k Treiber entsprechen deshalb nicht genau k gleichverteilten Dimensionen."
    )

st.markdown("---")

# --- Experiment 4 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Teilungsregel und Blattgröße")
st.caption(f"{TX.EXP4_CAPTION} Aktuell: Datenart {daten}, d = {d_dim}, n = {de_int(n_dim)}, Anfragen {anfragen}.")
with st.spinner("Rechnet beide Regeln …"):
    tl = _tuning(daten, d_dim, k_live, n_dim, anfragen, regel, leaf, q_anz, seed)
rows4 = []
for (r_, lf), cc in tl.items():
    rows4.append({"Regel": r_, "Blattgröße": lf, "Knotenbesuche": de(cc["visits"], 1), "Abstandsberechnungen": de(cc["dists"], 1), "Koordinatenschritte ohne Abbruch": de(cc["steps_full"], 0),
                  "Koordinatenschritte mit Abbruch": de(cc["steps_abort"], 0), "lineare Suche mit Abbruch": de(cc["lin_abort"], 0)})
st.dataframe(rows4, hide_index=True, width="stretch")
st.caption("Mittel je Anfrage, dieselben Daten und Anfragen in jeder Zeile; die Zeile mit Blattgröße > 1 erscheint nur, wenn die Seitenleiste eine solche wählt.")
ratios = ev.regel_draws(T, daten, d_dim)
_show(ev.verdict_tuning(tl, daten, d_dim, n_dim, anfragen, ratios))
if ratios:
    strip = {}
    for key in T["struktur"]["cells"]:
        art_k, d_k = key.split("|")
        strip[f"{art_k}, d = {d_k}"] = ev.regel_draws(T, art_k, int(d_k))
    st.plotly_chart(V.build_ratio_strip(strip), width="stretch", key="ratio_chart")
    st.caption(f"Eingefroren: n = {de_int(T['struktur']['n'])}, Anfragen aus den Daten, Blattgröße 1; jeder Punkt ist eine Ziehung (neue Daten, neue Anfragen).")
with st.expander("Eingefroren: Blattgröße 1 bis 64 (n = 20 000, Regel zyklisch, Anfragen aus den Daten)"):
    bs = ev.blatt_summary(T)
    st.dataframe(
        [{"Fall": key.replace("|", ", d = "), "Blattgröße": r["leaf"], "Knotenbesuche": de(r["visits"], 1), "Abstandsberechnungen": de(r["dists"], 1), "Koordinatenschritte ohne Abbruch": de(r["steps_full"], 0),
          "mit Abbruch": de(r["steps_abort"], 0), "lineare Suche mit Abbruch": de(r["lin_abort"], 0)} for key, rr in bs.items() for r in rr],
        hide_index=True, width="stretch",
    )
    st.caption(f"Mittel über {T['blatt']['draws']} Ziehungen mit je {T['blatt']['q']} Anfragen; bei Blattgröße > 1 zählt ein Blatt als ein Knotenbesuch, jeder Punkt im Blatt als eine Abstandsberechnung.")

st.markdown("---")

# --- Experiment 5 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Wann lohnt sich der Aufbau? Q* in vier Lesarten, dann die Zeit")
st.caption(TX.EXP5_CAPTION)
qtab = ev.q_star_table(T)
d_show = min(qtab, key=lambda x: abs(x - d_dim))
st.plotly_chart(V.build_qstar(qtab), width="stretch", key="qstar_chart")
st.dataframe(
    [
        {
            "d": d, "Baum ohne Abbruch": de(r["steps_full"], 0), "Baum mit Abbruch": de(r["steps_abort"], 0), "lineare Suche ohne Abbruch": de_int(r["lin_full"]), "lineare Suche mit Abbruch": de(r["lin_abort"], 0),
            "Aufbau (Vergleiche)": de(r["comps"], 0), **{f"Q* {k}": (_f(r[k]["mean"], 1) + (f" (nie in {r[k]['nie']} von {r['draws']})" if r[k]["nie"] and r[k]["mean"] is not None else "")) for k in "ABCD"},
        }
        for d, r in qtab.items()
    ],
    hide_index=True, width="stretch",
)
st.caption(
    f"Koordinatenschritte je Anfrage und Aufbau-Vergleiche, Mittel über {T['einheiten']['draws']} Ziehungen mit je {T['einheiten']['q']} Anfragen; gleichverteilt, n = {de_int(T['einheiten']['n'])}, Teilungsregel zyklisch. "
    "Q* ist aus diesen gemittelten Kosten gerechnet (Aufbau ÷ Ersparnis je Anfrage in der Einheit der Lesart); „nie“, wenn die Ersparnis nicht positiv ist."
)
st.markdown(f"Verdikt für das Raster-d, das {d_dim} am nächsten liegt (d = {d_show}):")
_show(ev.verdict_qstar(d_show, qtab[d_show]))
with st.expander("Die vier Lesarten"):
    st.markdown(TX.LESARTEN_MARKDOWN)
st.markdown("**Wanduhr (nur auf Knopfdruck)**")
st.caption(TX.ZEIT_HINWEIS)
if st.button(f"Zeit messen: d = {d_dim}, n = {de_int(n_zeit)}", key="zeit_button"):
    with st.spinner("Misst scipy cKDTree gegen cdist …"):
        tz = ev.time_ratios(d_dim, int(n_zeit))
    _show(ev.verdict_zeit(tz["ratios"], d_dim, int(n_zeit)))
    st.caption(
        f"Aufbau des Bibliotheksbaums im Median {de(ev.median(tz['build']) * 1000, 2)} ms; je Anfrage Bibliotheksbaum {de(ev.median(tz['tree']) * 1e6, 1)} µs, Totalsuche "
        f"{de(ev.median(tz['linear']) * 1e6, 1)} µs (Median über die Wiederholungen)."
    )

st.markdown("---")

# --- Experiment 6 -----------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Einfügen statt Median-Aufbau")
st.caption(f"{TX.EXP6_CAPTION} Aktuell: d = {d_ins}, n = {de_int(n_ins)}, Reihenfolge {reihenfolge}.")
with st.spinner("Baut die Bäume …"):
    ir = _ins(d_ins, n_ins, reihenfolge, seed)
g1, g2 = st.columns(2)
g1.metric("Höhe beim Einfügen (Ebenen)", de(ir["ins_height"], 1), delta=f"Median-Aufbau: {de(ir['median_height'], 1)}", delta_color="off")
g2.metric("Knotenbesuche je Anfrage", de(ir["ins_visits"], 1), delta=f"Median-Aufbau: {de(ir['median_visits'], 1)}", delta_color="off")
st.plotly_chart(V.build_insertion(ir), width="stretch", key="ins_chart")
_show(ev.verdict_insertion(ir, d_ins, n_ins, reihenfolge))
with st.expander(f"Eingefroren: n = {de_int(T['einfuegen']['n'])}, alle Reihenfolgen"):
    es = ev.einfuegen_summary(T)
    st.dataframe(
        [{"d": d, "Aufbau": name, "Höhe (Ebenen)": f"{de(v['height'], 1)} ({de_int(v['height_lo'])} bis {de_int(v['height_hi'])})", "Knotenbesuche je Anfrage": de(v["visits"], 1)} for d, cell in es.items() for name, v in cell.items()],
        hide_index=True, width="stretch",
    )
    st.caption(f"Mittel über {T['einfuegen']['draws']} Ziehungen mit je {T['einfuegen']['q']} Anfragen (Höhe in Klammern: kleinster bis größter Wert); gleichverteilte Daten, Anfragen aus derselben Verteilung.")

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(TX.assumptions_markdown(ev.facts(T)))

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(TX.FORMULAS_LESEHILFE)
    st.markdown(TX.FORMULAS_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
