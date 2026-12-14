"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.
Karte (Experiment 1): Teilungslinien des Baums, besuchte Punkte mit Besuchsreihenfolge, Anfrage, Suchkreis um die Anfrage mit dem Abstand zum nächsten Punkt."""

import math

import plotly.graph_objects as go

import kdb_constants as C
import kdb_evaluation as ev


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legend, legend=dict(orientation="h", y=-0.25))
    return lock_axes(fig)


def build_map(o):
    """Karte mit Punkten, Teilungslinien und Suche zu `ev.one_query`. Besuchte Punkte tragen ihre Besuchsnummer (Zähleinheit Knotenbesuche, ein Punkt je Knoten)."""
    P, names, q, res = o["P"], o["names"], o["q"], o["res"]
    n = o["n"]
    fig = go.Figure()
    xs, ys = [], []
    for (x0, y0), (x1, y1) in o["segments"]:
        xs += [x0, x1, None]
        ys += [y0, y1, None]
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C.COLOR_SPLIT, width=1.3), hoverinfo="skip", name="Teilungslinien"))
    order = {}
    for p in o["visited"]:
        order.setdefault(p, len(order) + 1)
    other = [i for i in range(n) if i not in order]
    if other:
        fig.add_trace(go.Scatter(
            x=[P[i][0] for i in other], y=[P[i][1] for i in other], mode="markers" + ("+text" if n <= 12 else ""), text=[names[i] for i in other], textposition="top right",
            marker=dict(size=8, color=C.COLOR_OTHER), hovertemplate=[f"Punkt {names[i]} ({P[i][0]:g} | {P[i][1]:g}), nicht besucht<extra></extra>" for i in other], name="nicht besucht",
        ))
    vis = sorted(order, key=order.get)
    if vis:
        fig.add_trace(go.Scatter(
            x=[P[i][0] for i in vis], y=[P[i][1] for i in vis], mode="markers+text", text=[str(order[i]) for i in vis], textposition="middle center", textfont=dict(color="white", size=10),
            marker=dict(size=19, color=C.COLOR_VISITED, line=dict(color="white", width=1)),
            hovertemplate=[f"Punkt {names[i]} ({P[i][0]:g} | {P[i][1]:g}), Besuch Nr. {order[i]}<extra></extra>" for i in vis], name="besucht (Nummer = Reihenfolge)",
        ))
    b = res.index
    fig.add_trace(go.Scatter(x=[P[b][0]], y=[P[b][1]], mode="markers", marker=dict(size=26, symbol="star-open", color=C.COLOR_BEST, line=dict(width=2.5)), hoverinfo="skip", name="nächster Punkt"))
    r = math.sqrt(res.dist2)
    ts = [i * 2 * math.pi / 72 for i in range(73)]
    fig.add_trace(go.Scatter(x=[q[0] + r * math.cos(t) for t in ts], y=[q[1] + r * math.sin(t) for t in ts], mode="lines", line=dict(color=C.COLOR_QUERY, width=1.2, dash="dot"), hoverinfo="skip", name="Suchkreis"))
    fig.add_trace(go.Scatter(x=[q[0]], y=[q[1]], mode="markers", marker=dict(size=13, symbol="diamond", color=C.COLOR_QUERY), hovertemplate=f"Anfrage ({q[0]:g} | {q[1]:g})<extra></extra>", name="Anfrage"))
    fig.add_trace(go.Scatter(x=[0.0, C.HAND_BOX], y=[0.0, C.HAND_BOX], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(range=[-0.6, C.HAND_BOX + 0.6], title_text="x (Karte)")
    fig.update_yaxes(range=[-0.6, C.HAND_BOX + 0.6], title_text="y (Karte)", scaleanchor="x", scaleratio=1)
    fig.update_layout(height=470)
    return _base(fig, height=470)


def build_dimension(tables, live=None, d_live=None, n_live=None, rule=None):
    """Anteil besuchter Knoten über d: eingefrorene Linien für n = 2 000 bis 128 000 (Regel zyklisch, Mittel über die Ziehungen, Band = kleinster bis größter Wert), dazu der Live-Punkt."""
    blk = tables["schwelle"]
    fig = go.Figure()
    ds = blk["d"]
    for n in blk["n"]:
        cells = blk["cells"][str(n)]
        mid = [sum(cells[str(d)]["share"]) / len(cells[str(d)]["share"]) for d in ds]
        lo = [min(cells[str(d)]["share"]) for d in ds]
        hi = [max(cells[str(d)]["share"]) for d in ds]
        col = C.N_COLORS[n]
        if len(cells[str(ds[0])]["share"]) > 1:
            fig.add_trace(go.Scatter(x=ds + ds[::-1], y=hi + lo[::-1], fill="toself", fillcolor=col, opacity=0.13, line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=ds, y=mid, mode="lines+markers", line=dict(color=col, width=2), marker=dict(size=5), name=f"n = {ev.de_int(n)}", hovertemplate=f"n = {n}, d = %{{x}}: %{{y:.3f}}<extra></extra>"))
    fig.add_hline(y=0.5, line=dict(color="rgba(128,128,128,0.7)", dash="dash", width=1))
    if live is not None:
        fig.add_trace(go.Scatter(
            x=[d_live], y=[live["share"]], mode="markers", marker=dict(size=14, symbol="diamond", color=C.COLOR_QUERY, line=dict(color="white", width=1)),
            name=f"Live: d = {d_live}, n = {ev.de_int(n_live)}, Regel {rule}", hovertemplate="Live: %{y:.3f}<extra></extra>",
        ))
        lsplit = ev.levels_split(n_live)
        fig.add_vline(x=lsplit, line=dict(color=C.COLOR_QUERY, dash="dot", width=1), annotation_text=f"Teilungsebenen L−1 = {lsplit}", annotation_position="top right", annotation_font_size=10)
    xmax = max(22, (d_live or 0) + 2)
    fig.update_xaxes(range=[1, xmax], title_text="Dimension d")
    fig.update_yaxes(range=[0, 1.03], title_text="Anteil besuchter Knoten (Knotenbesuche ÷ n)", tickformat=".0%")
    return _base(fig, height=380)


def _share_se(c):
    """Standardfehler des Anteils besuchter Knoten (Anteil = Besuche ÷ Knotenzahl, also se(Besuche) · Anteil ÷ Besuche)."""
    return c["visits_se"] * c["share"] / c["visits"] if c["visits"] > 0 else 0.0


def build_structure(a, b):
    """Anteil besuchter Knoten: Anfragen aus den Daten gegen Anfragen gleichverteilt im Würfel (live), Fehlerbalken = Standardfehler über die Anfragen."""
    fig = go.Figure(go.Bar(
        x=["Anfragen aus den Daten", "Anfragen gleichverteilt im Würfel"], y=[a["share"], b["share"]], marker_color=[C.COLOR_VISITED, C.COLOR_QUERY],
        error_y=dict(type="data", array=[_share_se(a), _share_se(b)], visible=True),
        text=[ev.pct(a["share"]) + " %", ev.pct(b["share"]) + " %"], textposition="outside", hovertemplate="%{x}: %{y:.3f}<extra></extra>",
    ))
    fig.update_yaxes(range=[0, 1.12], title_text="Anteil besuchter Knoten", tickformat=".0%")
    return _base(fig, height=300, legend=False)


def build_ratio_strip(ratios_by_case):
    """Besuche zyklisch ÷ Spannweite je Ziehung (eingefroren, n = 20 000, Anfragen aus den Daten), ein Streifen je Fall; Linie bei 1 = kein Unterschied."""
    fig = go.Figure()
    for i, (label, ratios) in enumerate(ratios_by_case.items()):
        fig.add_trace(go.Scatter(x=ratios, y=[label] * len(ratios), mode="markers", marker=dict(size=9, color=C.COLOR_LINE, opacity=0.75), name=label, showlegend=False,
                                 hovertemplate=f"{label}: %{{x:.2f}}<extra></extra>"))
    fig.add_vline(x=1.0, line=dict(color="rgba(128,128,128,0.8)", dash="dash"))
    fig.update_xaxes(title_text="Knotenbesuche zyklisch ÷ Spannweite (>1: Spannweite besucht weniger)")
    fig.update_yaxes(autorange="reversed")
    return _base(fig, height=290, legend=False)


def build_qstar(qtab):
    """Q* je Lesart und d (n = 20 000, eingefroren): Balken in logarithmischer Skala; „nie“ steht als Beschriftung am oberen Rand."""
    fig = go.Figure()
    ds = list(qtab)
    farben = {"A": "#999999", "B": "#4c78a8", "C": "#e8a33d", "D": "#2F6B65"}
    top = 1.0
    for key in "ABCD":
        ys, text = [], []
        for d in ds:
            r = qtab[d][key]
            if r["mean"] is None:
                ys.append(None)
                text.append("")
            else:
                ys.append(r["mean"])
                text.append(ev.de(r["mean"], 1))
                top = max(top, r["mean"])
        fig.add_trace(go.Bar(x=[f"d = {d}" for d in ds], y=ys, name=ev.LESARTEN[key].split(":")[0] + ": " + ev.LESARTEN[key].split(": ", 1)[1], marker_color=farben[key], text=text, textposition="outside", hovertemplate="%{x}: Q* = %{y}<extra></extra>"))
    for i, d in enumerate(ds):
        nie = [k for k in "ABCD" if qtab[d][k]["mean"] is None]
        if nie:
            fig.add_annotation(x=i, y=math.log10(top) + 0.25, text="nie: " + ", ".join(nie), showarrow=False, font=dict(size=10))
    fig.update_yaxes(type="log", range=[0, math.log10(top) + 0.5], title_text="Q* (Anfragen, logarithmisch)")
    fig.update_layout(barmode="group")
    return _base(fig, height=360)


def build_insertion(r):
    """Höhe und Knotenbesuche: Einfügen gegen Median-Aufbau (live)."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=["Höhe (Ebenen)", "Knotenbesuche je Anfrage"], y=[r["median_height"], r["median_visits"]], name="Median-Aufbau", marker_color=C.COLOR_VISITED))
    fig.add_trace(go.Bar(x=["Höhe (Ebenen)", "Knotenbesuche je Anfrage"], y=[r["ins_height"], r["ins_visits"]], name="Einfügen", marker_color=C.COLOR_QUERY))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Mittel über die Ziehungen")
    return _base(fig, height=300)
