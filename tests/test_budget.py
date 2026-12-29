import numpy as np
import pytest

import usct.compare as compare
from usct.bodies import FAT_SPEED, MUSCLE_SPEED, add_ellipse
from usct.budget import evenly_spaced, noise_misfit, score_areas, sensors_compared, stopping_rule
from usct.geometry import add_disk
from usct.scan import scan
from usct.scanner import THIGH, Scanner
from usct.simulate import ricker_pulse

RING = Scanner(n=110, dx=0.6e-3, dt=0.2e-6, n_steps=350, n_sensors=32, radius=0.024)


@pytest.fixture(scope="module")
def recordings():
    """Every shot of a small off-center disk, and of water."""
    rows, cols = RING.ring()
    body = add_ellipse(RING.water(), 0.004, 0.002, 0.009, 0.007, 1450.0, RING.dx)
    return [scan(c, rows, cols, ricker_pulse(RING.n_steps)) for c in (body, RING.water())]


def without(data, sources):
    """Replace the shots that did not fire with garbage."""
    spoiled = np.random.default_rng(0).normal(0, 1, data.shape)
    spoiled[sources] = data[sources]
    return spoiled


def test_transmits_are_evenly_spaced():
    assert evenly_spaced(88, 22) == list(range(0, 88, 4))
    for transmits in (88, 44, 22, 11, 8, 4):
        assert len(evenly_spaced(THIGH.n_sensors, transmits)) == transmits
    with pytest.raises(ValueError):
        evenly_spaced(88, 16)


def test_stage2_with_every_transmit_is_unchanged_and_fewer_ignores_the_rest(recordings):
    body, water = recordings
    everything = compare.stage2_map(body, water, scanner=RING)
    np.testing.assert_array_equal(compare.stage2_map(body, water, scanner=RING, sources=range(32)), everything)
    some = evenly_spaced(32, 8)
    few = compare.stage2_map(body, water, scanner=RING, sources=some)
    assert not np.allclose(few, everything)
    spoiled = compare.stage2_map(without(body, some), without(water, some), scanner=RING, sources=some)
    np.testing.assert_allclose(spoiled, few, rtol=1e-9)


def test_fwi_with_every_transmit_is_unchanged_and_fewer_ignores_the_rest(recordings, monkeypatch):
    monkeypatch.setattr(compare, "N_UPDATES", 2)
    body, _ = recordings
    settings = dict(radius=0.018, scanner=RING)
    everything, _ = compare.fwi_map(body, **settings)
    np.testing.assert_array_equal(compare.fwi_map(body, sources=range(32), **settings)[0], everything)
    some = evenly_spaced(32, 8)
    few, history = compare.fwi_map(body, sources=some, **settings)
    assert history[-1] < history[0]
    assert not np.allclose(few, everything)
    np.testing.assert_array_equal(compare.fwi_map(without(body, some), sources=some, **settings)[0], few)


def body_map(fat_radius, muscle_radius):
    fat = add_disk(np.full((400, 400), 1500.0), fat_radius, FAT_SPEED)
    return add_disk(fat, muscle_radius, MUSCLE_SPEED)


def test_areas_by_hand():
    truth = body_map(0.06, 0.05)
    assert score_areas(truth, truth != 1500, truth) == (0, 0, 0)
    # Inner edge 1 mm too deep: fat grows by (50^2 - 49^2) / (60^2 - 50^2) = 9.0%,
    # muscle shrinks by 99 / 2500 = 4.0%, and 99 / 3600 = 2.75% is mislabeled.
    guess = body_map(0.06, 0.049)
    fat, muscle, wrong = score_areas(guess, guess != 1500, truth)
    assert fat == pytest.approx(9.0, abs=0.3)
    assert muscle == pytest.approx(-3.96, abs=0.15)
    assert wrong == pytest.approx(2.75, abs=0.1)


def test_no_fat_to_find_gives_nan_not_a_crash():
    truth = body_map(0.05, 0.05)
    fat, muscle, wrong = score_areas(truth, truth != 1500, truth)
    assert np.isnan(fat) and muscle == 0 and wrong == 0


def test_noise_is_measured_from_the_quiet_start(recordings):
    body, _ = recordings
    noisy = body + np.random.default_rng(3).normal(0, 0.01, body.shape)
    fire = evenly_spaced(32, 8)
    samples = sum(sensors_compared(32, s).sum() for s in fire) * body.shape[2]
    assert noise_misfit(noisy, fire) == pytest.approx(0.5 * 0.01**2 * samples, rel=0.05)


def test_stopping_rule():
    stop = stopping_rule(noise_J=10.0)
    assert not stop([100.0])
    assert not stop([100.0, 50.0, 49.99, 30.0])  # one stalled update is not enough
    assert stop([100.0, 9.9])  # down to the noise
    assert stop([100.0, 20.0, 19.99, 19.985, 19.98])  # 0.1% over 3 updates
    assert not stop([100.0, 20.0, 19.98, 19.95, 19.9])  # 0.5% over 3 updates
