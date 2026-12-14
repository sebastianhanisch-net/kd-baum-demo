"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Jeder Regler der Seitenleiste steht in SETTING_SPECS (Auswahlregler mit `options`, Zahlenregler mit `lo`/`hi`); ein Preset setzt jeden Regler, auch den, zu dem es nichts sagt
(dann auf den Standardwert), damit die Hervorhebung zum angezeigten Fall passt."""

import random
from dataclasses import dataclass

import streamlit as st

import kdb_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None


SETTING_SPECS = {
    "n_schritt": SettingSpec("ns", int, C.DEFAULT_N_SCHRITT, C.N_SCHRITT_MIN, C.N_SCHRITT_MAX),
    "qx": SettingSpec("qx", float, C.DEFAULT_QX, C.Q_COORD_MIN, C.Q_COORD_MAX),
    "qy": SettingSpec("qy", float, C.DEFAULT_QY, C.Q_COORD_MIN, C.Q_COORD_MAX),
    "regel": SettingSpec("rg", str, C.DEFAULT_REGEL, options=C.REGELN),
    "d_dim": SettingSpec("d", int, C.DEFAULT_D, C.D_MIN, C.D_MAX),
    "n_dim": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX),
    "q_anz": SettingSpec("q", int, C.DEFAULT_Q_ANZ, C.Q_ANZ_MIN, C.Q_ANZ_MAX),
    "daten": SettingSpec("da", str, C.DEFAULT_DATEN, options=C.DATENARTEN),
    "k_versteckt": SettingSpec("k", int, C.DEFAULT_K, C.K_MIN, C.K_MAX),
    "anfragen": SettingSpec("an", str, C.DEFAULT_ANFRAGEN, options=C.ANFRAGEARTEN),
    "leaf": SettingSpec("lf", int, C.DEFAULT_LEAF, options=C.LEAF_OPTIONS),
    "n_zeit": SettingSpec("nz", int, C.DEFAULT_N_ZEIT, options=C.N_ZEIT_OPTIONS),
    "reihenfolge": SettingSpec("re", str, C.DEFAULT_REIHENFOLGE, options=C.REIHENFOLGEN),
    "d_ins": SettingSpec("di", int, C.DEFAULT_D_INS, options=C.D_INS_OPTIONS),
    "n_ins": SettingSpec("ni", int, C.DEFAULT_N_INS, C.N_INS_MIN, C.N_INS_MAX),
    "seed": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def clean_value(spec: SettingSpec, raw):
    """Wert aus der Adresszeile: umgewandelt und auf die Reglergrenzen begrenzt; ein Wert außerhalb der Auswahl oder nicht umwandelbar gibt None (wird ignoriert)."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.caster is float and value != value:
        return None
    if spec.options is not None:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = clean_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler: den Wert des Presets oder, wenn es nichts sagt, den Standardwert."""
    for state_key, spec in SETTING_SPECS.items():
        st.session_state[state_key] = C.PRESETS[name].get(PRESET_KEYS[state_key], spec.default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen Standardwert) mit dem Session State.
    Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden (es setzt alle Regler):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed"] = random.randint(0, C.SEED_MAX)
