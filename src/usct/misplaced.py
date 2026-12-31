"""Stage 4, step 11: what if the sensors are not quite where we think they are?

Run `python -m usct.misplaced` (about 1 hour), or `python -m usct.misplaced report` for the
table of what has finished. Each scan is saved as it finishes and is not run again.

The scan happens with every sensor moved by the same distance, each in its own random
direction. FWI is not told: it still assumes a perfect ring. Everything else, down to the
noise, matches the main sweep, so its results are the ones with no sensor error. The plan was
frozen before the first run. See step4.md.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from usct import moved, sweep
from usct.budget import evenly_spaced
from usct.measure import finer
from usct.pilot import run_fwi, save
from usct.scanner import THIGH
from usct.simulate import ricker_pulse, simulate

TRANSMITS, BODIES = moved.TRANSMITS, moved.BODIES
ERRORS = (0.5e-3, 0.1e-3, 1e-3)  # meters. 1 mm goes last, since two legs have already failed it.
SEED = 11
RESULT = "data/misplaced_{}_{:.0f}um.npz"


def true_places(name, error):
    """Return every sensor's true (row, column) on the fine grid. They need not be whole numbers.

    A leg keeps the same directions for every error size, so only the distance differs.
    """
    rows, cols = THIGH.ring()
    rng = np.random.default_rng([SEED, sweep.BODIES.index(name)])
    direction, far = rng.uniform(0, 2 * np.pi, len(rows)), error / finer(THIGH).dx
    return 2 * rows + far * np.sin(direction), 2 * cols + far * np.cos(direction)


def corners(places_down, places_right):
    """Return (rows, cols, shares), each (sensors, 4): the cells around each place, and how much of
    the sensor belongs to each. Nearer cells get more, so the average position is exactly right."""
    top, left = np.floor(places_down).astype(int), np.floor(places_right).astype(int)
    down, right = places_down - top, places_right - left
    rows = np.stack([top, top, top + 1, top + 1], axis=1)
    cols = np.stack([left, left + 1, left, left + 1], axis=1)
    shares = np.stack([(1 - down) * (1 - right), (1 - down) * right, down * (1 - right), down * right], axis=1)
    return rows, cols, shares


def scan_between_cells(body, places, sources, scanner, workers=12):
    """Return recordings like measure.measure(), from sensors that may sit between cells."""
    fine = finer(scanner)
    rows, cols, shares = corners(*places)
    pulse = ricker_pulse(fine.n_steps, fine.dt)

    def fire(source):
        cells = 4 * source + np.arange(4)
        traces, _ = simulate(body, rows.ravel(), cols.ravel(), cells, pulse[:, None] * shares[source],
                             dx=fine.dx, dt=fine.dt, pad=200, strength=0.02)
        return (traces.reshape(*shares.shape, -1) * shares[..., None]).sum(axis=1)[:, ::2]

    with ThreadPoolExecutor(workers) as pool:
        return np.stack(list(pool.map(fire, sources)))


def recording(name, error):
    """Scan with misplaced sensors, and add exactly the noise the main sweep had."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    clean = scan_between_cells(sweep.true_map(name).astype(np.float32), true_places(name, error), fire, THIGH)
    noisy = sweep.recordings(name)[1]
    with np.load(sweep.RECORDING.format(name)) as saved:
        noise = noisy[fire] - saved["clean"][fire]
    data = np.zeros_like(noisy)  # sensors that never fire are left as zeros
    data[fire] = clean + noise
    return data


def settings(name, error):
    rows, cols = true_places(name, error)
    return repr((sweep.settings(), TRANSMITS, error, float(rows.sum()), float(cols.sum())))


def load(name, error):
    """Return a saved result, or None if it has not run."""
    path = Path(RESULT.format(name, error * 1e6))
    if not path.exists():
        return None
    with np.load(path) as saved:
        if str(saved["settings"]) != settings(name, error):
            raise ValueError(f"{path} was made with other settings")
        return dict(saved)


def report_scan(name, error, saved):
    truth = sweep.true_map(name)
    fat, muscle, wrong = result = moved.score(saved["fwi"], truth)
    print(f"RESULT {name:8} sensors {error * 1e3:.1f} mm off  fat area {fat:+6.1f}%  muscle area {muscle:+6.1f}%  "
          f"mislabeled {wrong:5.1f}%  {'pass' if sweep.passes(result, truth) else 'FAIL'}  "
          f"({len(saved['history']) - 1} updates, {saved['minutes']:.0f} min, "
          f"J is {saved['history'][-1] / saved['noise_J']:.2f} times the noise)", flush=True)


def main():
    for error in ERRORS:
        for name in BODIES:
            if load(name, error) is None:
                print(f"{name}: sensors {error * 1e3:.1f} mm off, scanning and running FWI...", flush=True)
                save(RESULT.format(name, error * 1e6),
                     dict(run_fwi(TRANSMITS, recording(name, error)), settings=settings(name, error)))
                report_scan(name, error, load(name, error))


def report():
    for name in BODIES:
        report_scan(name, 0, sweep.load(name, TRANSMITS))
        for error in sorted(ERRORS):
            if (saved := load(name, error)) is not None:
                report_scan(name, error, saved)


if __name__ == "__main__":
    {"": main, "report": report}[" ".join(sys.argv[1:])]()
