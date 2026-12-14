"""Zufall und Daten: Kopie des SplitMix64 (Hash gegen die gespeicherte Vorlagenfassung), vektorisierter Block gleich dem Einzelstrom, getrennte Ströme, Verteilungen mit Handwerten."""

import hashlib
import math
from pathlib import Path

import numpy as np
import pytest

import kdb_constants as C
import kdb_scenario as S
from kdb_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
RNG_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
TEMPLATE = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def _normalised(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def test_rng_copy_is_the_stored_template_version():
    assert hashlib.sha256(_normalised(ROOT / "kdb_rng.py")).hexdigest() == RNG_SHA256


def test_rng_copy_equals_the_template_if_it_is_there():
    if not TEMPLATE.exists():
        pytest.skip("Vorlage liegt in dieser Umgebung nicht vor")
    assert _normalised(ROOT / "kdb_rng.py") == _normalised(TEMPLATE)


def test_rng_hand_values_are_the_published_splitmix64_values():
    """Erste Ausgaben von SplitMix64 mit Zufalls-Seed 0 (Referenzwerte der Autoren des Verfahrens)."""
    r = SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_vektorblock_gleich_einzelstrom():
    for seed in (0, 1, 35, 2**63 + 12345, 2**64 - 1):
        r = SplitMix64(seed)
        assert S.u64_block(seed, 50).tolist() == [r.next_u64() for _ in range(50)]
        r2 = SplitMix64(seed)
        assert S.uniform_block(seed, 20).tolist() == [r2.random() for _ in range(20)]


def test_stream_seed_ist_deterministisch_und_trennt_zwecke_und_teile():
    assert S.stream_seed(1, 2, 3) == S.stream_seed(1, 2, 3)
    seeds = {S.stream_seed(z, 35, 0, 1000, 5) for z in range(1, 8)}
    assert len(seeds) == 7
    assert len({S.stream_seed(1, 35, i) for i in range(200)}) == 200
    assert S.stream_seed(1, 2, 3) != S.stream_seed(1, 3, 2)


def test_daten_und_anfragen_haben_getrennte_stroeme():
    smp = S.Sampler("gleichverteilt", 4, 2, 9)
    P = smp.sample(50, S.stream_seed(C.ZWECK_DATEN, 35, 0))
    Q = S.make_queries(smp, "aus den Daten", 50, S.stream_seed(C.ZWECK_ANFRAGEN, 35, 0))
    assert not np.array_equal(P, Q)


@pytest.mark.parametrize("art", C.DATENARTEN)
def test_verteilung_ist_deterministisch_und_im_wuerfel_bzw_nahe_daran(art):
    smp = S.Sampler(art, 6, 3, 11)
    a, b = smp.sample(300, 5), S.Sampler(art, 6, 3, 11).sample(300, 5)
    assert np.array_equal(a, b) and a.shape == (300, 6)
    if art != "20 Cluster":
        assert a.min() >= 0.0 and a.max() < 1.0
    else:
        assert a.min() > -0.2 and a.max() < 1.2     # Streuung 0,03 · höchstens 6 = 0,18 um die Mittelpunkte in [0, 1)


def test_cluster_streuung_ist_0_03():
    smp = S.Sampler("20 Cluster", 3, 2, 1)
    P = smp.sample(20000, 3)
    abw = []
    for row in P:
        abw.append(np.min(np.linalg.norm(smp.centers - row, axis=1)) / math.sqrt(3))
    # Je Koordinate ist die Streuung 0,03 (Summe von 12 Gleichverteilten minus 6 hat Varianz 1); der Abstand zum nächsten Mittelpunkt geteilt durch √3 liegt bei etwa 0,03
    assert 0.025 < float(np.mean(abw)) < 0.032


def test_mannigfaltigkeit_hat_k_freiheitsgrade_und_gleiche_parameter_gleiche_kurve():
    smp = S.Sampler("Mannigfaltigkeit", 5, 1, 4)
    P = smp.sample(4, 8)
    assert P.shape == (4, 5)
    # k = 1: jede Koordinate ist 0,5 + 0,5 sin(a_j s + c_j) mit derselben Zufallszahl s je Punkt: Koordinaten sind durch s festgelegt
    s = S.uniform_block(8, 4).reshape(4, 1)
    erwartet = 0.5 + 0.5 * np.sin(s * smp.A[:, 0][None, :] + smp.c[None, :])
    assert np.allclose(P, erwartet, atol=1e-15)
    assert smp.A.min() >= 1.0 and smp.A.max() < 6.0


def test_abseits_anfragen_sind_unabhaengig_von_den_daten():
    smp = S.Sampler("Mannigfaltigkeit", 5, 2, 4)
    Q = S.make_queries(smp, "gleichverteilt im Würfel", 40, 3)
    assert np.array_equal(Q, S.uniform_block(3, 200).reshape(40, 5))
    with pytest.raises(ValueError):
        S.make_queries(smp, "irgendwo", 4, 3)
    with pytest.raises(ValueError):
        S.Sampler("Kreis", 3, 2, 1)


def test_handpunkte_und_namen():
    assert S.step_points(6, 1).tolist() == [list(p) for p in S.HAND_POINTS]
    assert S.point_names(6) == list("ABCDEF") and S.point_names(3) == ["1", "2", "3"]
    P = S.step_points(60, 35)
    assert P.shape == (60, 2) and P.min() >= 0.0 and P.max() <= 10.0 and np.allclose(P, np.round(P, 1))


@pytest.mark.parametrize("name", C.REIHENFOLGEN)
def test_einfuegereihenfolgen_sind_permutationen(name):
    P = S.Sampler("gleichverteilt", 3, 2, 1).sample(100, 2)
    assert sorted(S.insertion_order(name, P, 35)) == list(range(100))


def test_einfuegereihenfolgen_handwerte():
    P = np.array([[3.0, 0.0], [1.0, 5.0], [2.0, 1.0], [1.0, 0.5]])
    assert S.insertion_order(C.REIHENFOLGEN[1], P, 1) == [1, 3, 2, 0]      # nach x, Gleichstand nach Nummer
    assert S.insertion_order(C.REIHENFOLGEN[2], P, 1) == [3, 0, 2, 1]      # Summen 3, 6, 3, 1,5 -> Reihenfolge 3 (1,5), dann 0 und 2 (je 3, Nummer), dann 1 (6)
