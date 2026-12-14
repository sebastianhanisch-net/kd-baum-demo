"""Zusätzliche Oberflächentests (der Rauchtest der Vorlage steht in test_app.py): Aufbau der Seite, jede Option jeder Auswahl, schlechtester Fall am Reglermaximum mit Zeitgrenze."""

import os
import time

from streamlit.testing.v1 import AppTest

import kdb_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
ARTEN = ("slider", "select_slider", "selectbox", "number_input")


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _regler(at, key):
    for art in ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(key)


def test_seitenaufbau():
    at = _fresh_app()
    assert [c.key for c in at.get("plotly_chart")] == ["map_chart", "dim_chart", "struct_chart", "qstar_chart", "ins_chart"]
    assert len(at.subheader) >= 7 and any("Wo die Annahmen enden" in s.value for s in at.subheader)
    assert any("Mathematische Formulierung" in e.label for e in at.expander) and at.expander[-1].label.startswith("📐")
    assert any(e.label.startswith("So funktioniert") and e.proto.expanded for e in at.expander)
    text = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption] + [w.label for w in at.sidebar.number_input])
    for muss in ("erfunden", "keine Beratung", "Zufalls-Seed", "Zähleinheiten"):
        assert muss in text, muss


def test_jede_option_jeder_auswahl_ohne_fehler():
    for key, spec in P.SETTING_SPECS.items():
        if spec.options is None:
            continue
        for opt in spec.options:
            at = _fresh_app()
            _regler(at, key).set_value(opt).run(timeout=TIMEOUT)
            assert not at.exception, (key, opt, [str(e) for e in at.exception])


def test_schlechtester_fall_am_reglermaximum_bleibt_unter_der_zeitgrenze():
    """n = 5000, 60 Anfragen, d = 50, Mannigfaltigkeit, Anfragen abseits der Daten, Blattgröße 1: jede Anfrage besucht fast alle Knoten. Grenze: 60 s lokal (die Cloud ist etwa 3-mal langsamer)."""
    at = _fresh_app()
    _regler(at, "daten").set_value("Mannigfaltigkeit").run(timeout=TIMEOUT)
    for key, wert in (("anfragen", "gleichverteilt im Würfel"), ("d_dim", 50), ("n_dim", 5000), ("q_anz", 60), ("leaf", 1), ("regel", "Spannweite"), ("n_ins", 3000)):
        _regler(at, key).set_value(wert)
    t0 = time.perf_counter()
    at.run(timeout=TIMEOUT)
    dauer = time.perf_counter() - t0
    assert not at.exception, [str(e) for e in at.exception]
    assert dauer < 60.0, f"{dauer:.1f} s"


def test_zeitknopf_misst_und_nennt_den_bibliotheksbaum():
    at = _fresh_app()
    at.button(key="zeit_button").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    texte = " ".join(e.value for kind in ("success", "info", "warning") for e in getattr(at, kind))
    assert "scipy cKDTree" in texte and "nicht der gezeigte" in texte
