"""Stage 2 against FWI on the thigh, under the rule in step3.md.

Run `python -m usct.measure` first, then `python -m usct.compare` for the noise
draws that count, or `python -m usct.compare 0` for the practice draw.
"""
import sys
from pathlib import Path

import numpy as np

from usct.__main__ import CELL, CUTOFF, DIAMETER, LAM
from usct.bodies import FAT_SPEED, thigh_map
from usct.fwi import invert
from usct.geometry import corners
from usct.measure import OUTPUT as RECORDINGS
from usct.measure import finer
from usct.scanner import SMALL
from usct.simulate import ricker_pulse
from usct.tomography import ray_matrix, solve_map
from usct.travel_time import time_shifts

# FWI's settings, chosen on practice draw 0.
N_UPDATES, FIRST_STEP = 12, 20.0
SKIP = 8  # ignore sensors fewer than this many places from the source

FINE = finer(SMALL)
OUTPUT = "data/stage3_compare_{}.npz"


def offsets(n, cell):
    """Return cell centers in meters from the middle cell."""
    return (np.arange(n) - n // 2) * cell


def onto_fine_grid(speed, cell, fine=FINE):
    """Return a speed map smoothly redrawn on the 0.3 mm grid used for scoring."""
    new, old = offsets(fine.n, fine.dx), offsets(len(speed), cell)
    rows = np.array([np.interp(new, old, row) for row in speed])
    return np.array([np.interp(new, old, col) for col in rows.T]).T


def score(speed, cell, truth):
    """Return (% of the thigh mislabeled, fat %, average speed error in m/s)."""
    inside = truth != 1500
    speed = onto_fine_grid(speed, cell)[inside]
    is_fat, truly_fat = speed < CUTOFF, truth[inside] == FAT_SPEED
    return 100 * np.mean(is_fat != truly_fat), 100 * is_fat.mean(), np.abs(speed - truth[inside]).mean()


def stage2_map(thigh_data, water_data, lam=LAM, scanner=SMALL, sources=None):
    """Return the travel-time map. Only the sensors in `sources` fire; None means all.

    The recordings always hold every shot, but shots that did not fire are not used.
    """
    rows, cols = scanner.ring()
    x, y = (cols - scanner.n // 2) * scanner.dx, (rows - scanner.n // 2) * scanner.dx
    A, i, j = ray_matrix(x, y, CELL, 2 * round(scanner.radius / CELL) + 1)
    fired = np.isin(np.arange(scanner.n_sensors), range(scanner.n_sensors) if sources is None else sources)
    shifts = time_shifts(thigh_data, water_data)
    shifts = np.where(fired[i], shifts[i, j], shifts[j, i])  # a pair needs only one end to fire
    heard = fired[i] | fired[j]
    return solve_map(A[heard], shifts[heard], lam)


def fwi_map(thigh_data, watch=None, radius=DIAMETER / 2, scanner=SMALL, sources=None,
            n_updates=None, stop=None, places=None):
    """Start from water and change only cells within `radius` of the center.

    The default is the true skin outline. Only the sensors in `sources` fire; None
    means all. Every sensor always listens. n_updates defaults to stage 3's N_UPDATES.
    `places` is where the sensors are, as (rows, columns) that need not be whole numbers.
    The default is the perfect ring.
    """
    rows, cols = scanner.ring()
    between = {}
    if places is not None:
        rows, cols, shares = corners(*places)
        between = dict(shares=shares)
    n = scanner.n_sensors
    away = offsets(scanner.n, scanner.dx)
    can_change = np.hypot(away[:, None], away[None, :]) <= radius
    apart = np.abs(np.arange(n)[:, None] - np.arange(n)[None, :])
    use = np.minimum(apart, n - apart) >= SKIP
    sources = list(range(n) if sources is None else sources)
    return invert(scanner.water().astype(np.float32), thigh_data[sources], rows, cols, sources,
                  ricker_pulse(scanner.n_steps, scanner.dt),
                  can_change, n_updates=n_updates or N_UPDATES, step=FIRST_STEP, watch=watch, stop=stop, use=use[sources],
                  dx=scanner.dx, dt=scanner.dt, strength=0.04 * scanner.dt / 0.2e-6, **between)


def main(draws):
    truth = thigh_map(FINE.water(), DIAMETER, dx=FINE.dx)
    true_fat = 100 * np.mean(truth[truth != 1500] == FAT_SPEED)
    saved = np.load(RECORDINGS)
    print(f"True fat: {true_fat:.1f}%")
    for draw in draws:
        rng = np.random.default_rng(draw)
        water_data, thigh_data = (saved[name] + rng.normal(0, saved["noise_size"], saved[name].shape)
                                  for name in ("water_clean", "thigh_clean"))
        stage2 = stage2_map(thigh_data, water_data)
        print(f"Noise draw {draw}, running FWI...", flush=True)
        maps = []
        fwi, history = fwi_map(thigh_data, lambda c, J: maps.append(c))
        for name, speed, cell in (("Stage 2", stage2, CELL), ("FWI", fwi, SMALL.dx)):
            wrong, fat, error = score(speed, cell, truth)
            print(f"draw {draw} {name:8} mislabeled {wrong:4.1f}%  fat {fat:5.1f}% "
                  f"({fat - true_fat:+.1f} points)  speed error {error:.1f} m/s", flush=True)
        np.savez(OUTPUT.format(draw), stage2=stage2, fwi=fwi, history=history, maps=np.array(maps))


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or [1, 2, 3])
