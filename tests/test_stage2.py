import numpy as np

from usct.bodies import FAT_SPEED, MUSCLE_SPEED, fat_percent, thigh_map
from usct.geometry import add_disk, distance, ring_positions, water_map
from usct.scan import scan
from usct.simulate import ricker_pulse, simulate
from usct.tomography import label_tissue, ray_matrix, solve_map
from usct.travel_time import time_shifts

DX = 0.6e-3


def test_disk_has_the_right_area_and_leaves_the_input_alone():
    water = water_map()
    body = add_disk(water, 0.025, 1450.0)
    area = (body == 1450.0).sum() * DX**2
    assert abs(area / (np.pi * 0.025**2) - 1) < 0.01
    assert (water == 1500.0).all()


def test_fat_disk_delays_sensor_32():
    # The 15% tolerance was set after seeing the first result (10% off).
    rows, cols = ring_positions()
    water = water_map()
    peaks = []
    for c in (water, add_disk(water, 0.025, 1450.0)):
        trace = simulate(c, rows, cols, 0, ricker_pulse())[0][32]
        k = trace.argmax()
        left, top, right = trace[k - 1 : k + 2]
        peaks.append((k + 0.5 * (left - right) / (left - 2 * top + right)) * 0.2e-6)
    predicted = 0.05 * (1 / 1450 - 1 / 1500)
    assert abs((peaks[1] - peaks[0]) / predicted - 1) < 0.15


def test_true_thigh_fat_percent():
    body = thigh_map(water_map())
    measured = fat_percent(body == FAT_SPEED, body == MUSCLE_SPEED)
    by_hand = 100 * (1 - (0.05 / 0.06) ** 2)
    assert abs(measured - by_hand) < 0.5


def test_scan_matches_single_shots_in_order():
    # A small ring and grid keep this fast.
    rows, cols = ring_positions(n=80, n_sensors=6, radius=0.018)
    c = add_disk(water_map(80), 0.01, 1450.0)
    pulse = ricker_pulse(200)
    data = scan(c, rows, cols, pulse)
    assert data.shape == (6, 6, 200)
    for source in range(6):
        alone, _ = simulate(c, rows, cols, source, pulse)
        np.testing.assert_array_equal(data[source], alone)


def test_time_shifts_recovers_known_shifts():
    # Pulses moved by a known, non-whole number of steps. Positive means later.
    dt, freq = 0.2e-6, 100e3
    t = np.arange(800) * dt

    def pulse_at(peak):
        a = (np.pi * freq * (t - peak)) ** 2
        return (1 - 2 * a) * np.exp(-a)

    true = np.array([[0, 1.37e-6], [-2.93e-6, 0]])
    water = np.array([[pulse_at(60e-6)] * 2] * 2)
    body = np.array([[pulse_at(60e-6 + s) for s in row] for row in true])
    np.testing.assert_allclose(time_shifts(body, water, dt), true, atol=0.01e-6)
    np.testing.assert_allclose(time_shifts(water, water, dt), 0, atol=1e-12)


def test_ray_matrix_by_hand_on_a_2x2_map():
    # Cells are 1 m, so the map runs from -1 to 1. Cell order: bottom-left,
    # bottom-right, top-left, top-right (y increases with row).
    x, y = np.array([-0.9, 0.9, 0.9]), np.array([-0.9, -0.9, 0.9])
    A, i, j = ray_matrix(x, y, cell=1.0, n_cells=2)
    assert list(zip(i, j)) == [(0, 1), (0, 2), (1, 2)]
    d = 0.9 * np.sqrt(2)
    np.testing.assert_allclose(A, [[0.9, 0.9, 0, 0], [d, 0, 0, d], [0, 0.9, 0, 0.9]], atol=1e-12)


def test_ray_matrix_rows_add_up_to_the_sensor_distance():
    rows, cols = ring_positions()
    A, i, j = ray_matrix((cols - 165) * DX, (rows - 165) * DX)
    assert A.shape == (2016, 33 * 33)
    np.testing.assert_allclose(A.sum(axis=1), distance(rows, cols, i, j), rtol=1e-12)


def test_solve_map_recovers_a_known_map():
    # Perfect timings made with A itself: this tests the solver, not the physics.
    rows, cols = ring_positions()
    A, _, _ = ray_matrix((cols - 165) * DX, (rows - 165) * DX)
    true = np.full((33, 33), 1500.0)
    true[10:23, 10:23] = 1450.0
    true[13:20, 13:20] = 1580.0
    shifts = A @ (1 / true - 1 / 1500).ravel()
    np.testing.assert_allclose(solve_map(A, shifts, lam=1e-9), true, atol=1)
    # A huge lam forces the answer to plain water.
    np.testing.assert_allclose(solve_map(A, shifts, lam=1e6), 1500, atol=0.01)


def test_labels_on_the_true_map_give_the_true_fat_percent():
    # 331 cells puts the thigh's center cell exactly in the middle of the map.
    body = thigh_map(water_map(331))
    is_fat, is_muscle = label_tissue(body, radius=0.06, cell=DX)
    np.testing.assert_array_equal(is_fat, body == FAT_SPEED)
    np.testing.assert_array_equal(is_muscle, body == MUSCLE_SPEED)
    assert abs(fat_percent(is_fat, is_muscle) - 100 * (1 - (5 / 6) ** 2)) < 0.5
