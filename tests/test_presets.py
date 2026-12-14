"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Adresszeile (Grenzen, ungültige Werte)."""

import pytest

import kdb_constants as C
import kdb_presets as P


def test_jedes_preset_hat_hilfetext_und_nur_bekannte_regler():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_presetwerte_liegen_in_den_reglergrenzen_und_auswahlen():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[key]
            assert P.clean_value(spec, value) == value, (name, key)


def test_standard_preset_ist_leer_und_gleich_den_standardwerten():
    first = next(iter(C.PRESETS))
    assert C.PRESETS[first] == {}
    assert {k: s.default for k, s in P.SETTING_SPECS.items()}["n_schritt"] == 6


def test_setting_specs_decken_jeden_presetschluessel_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert {"n_schritt", "qx", "qy", "regel", "d_dim", "n_dim", "q_anz", "daten", "k_versteckt", "anfragen", "leaf", "n_zeit", "reihenfolge", "d_ins", "n_ins", "seed"} == set(P.SETTING_SPECS)


def test_die_adresszeilen_kuerzel_sind_eindeutig():
    kuerzel = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(set(kuerzel)) == len(kuerzel)


def test_clean_value_begrenzt_und_ignoriert_ungueltiges():
    spec = P.SETTING_SPECS["n_dim"]
    assert P.clean_value(spec, "999999") == C.N_MAX and P.clean_value(spec, "-5") == C.N_MIN and P.clean_value(spec, "abc") is None
    assert P.clean_value(P.SETTING_SPECS["qx"], "nan") is None and P.clean_value(P.SETTING_SPECS["qx"], "99") == C.Q_COORD_MAX
    assert P.clean_value(P.SETTING_SPECS["daten"], "Kreis") is None and P.clean_value(P.SETTING_SPECS["daten"], "20 Cluster") == "20 Cluster"
    assert P.clean_value(P.SETTING_SPECS["leaf"], "3") is None and P.clean_value(P.SETTING_SPECS["leaf"], "16") == 16
    assert P.clean_value(P.SETTING_SPECS["seed"], str(C.SEED_MAX + 5)) == C.SEED_MAX and P.clean_value(P.SETTING_SPECS["seed"], "-1") == 0


def test_preset_bereiche_in_der_vorgabe_der_arbeit():
    """Arbeit am Reglermaximum: n · Anfragen bleibt unter dem Budget (kein Preset wählt mehr)."""
    assert C.N_MAX * C.Q_ANZ_MAX <= C.LIVE_WORK_MAX
    for preset in C.PRESETS.values():
        assert preset.get("n_dim", C.DEFAULT_N) * preset.get("q_anz", C.DEFAULT_Q_ANZ) <= C.LIVE_WORK_MAX


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_ist_gueltig_fuer_die_daten(name):
    p = C.PRESETS[name]
    if p.get("daten", C.DEFAULT_DATEN) != "Mannigfaltigkeit":
        assert "k_versteckt" not in p
