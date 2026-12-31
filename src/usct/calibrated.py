"""Stage 4, after step 11: can a scan of plain water find the misplaced sensors?

Run `python -m usct.calibrated` (about 45 minutes), or `python -m usct.calibrated report` for
the table of what has finished. `python -m usct.calibrated perfect` (about 20 minutes)
calibrates sensors that were never misplaced. Each scan is saved as it finishes and is not run again.

The sensors and leg recordings are the ones that failed in misplaced.py. First the same
sensors scan plain water. How early or late each pulse arrives, compared with a simulated
perfect ring, says where the sensors really are. FWI then uses those positions. It never sees
the true ones. The plan was frozen before the first run. See step4.md.
"""
import sys
from functools import cache
from pathlib import Path

import numpy as np

from usct import misplaced, moved, sweep
from usct.budget import evenly_spaced, sensors_compared
from usct.ct_thigh import NOISE
from usct.measure import finer
from usct.pilot import run_fwi, save
from usct.scan import scan
from usct.scanner import THIGH
from usct.simulate import ricker_pulse
from usct.travel_time import time_shifts

TRANSMITS, BODIES = misplaced.TRANSMITS, misplaced.BODIES
ERRORS = (0.5e-3, 1e-3)  # meters, the sizes that failed
WATER_SPEED = 1500.0  # taken as known. A real scanner would measure the water's temperature.
SEED = 12
RESULT = "data/calibrated_{}_{:.0f}um.npz"


@cache
def perfect_water():
    """Return what FWI's own simulator records in water with a perfect ring."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    return scan(THIGH.water().astype(np.float32), *THIGH.ring(), ricker_pulse(THIGH.n_steps, THIGH.dt), sources=fire)


def water_recording(name, error):
    """Scan plain water with the misplaced sensors, and add noise as large as in the leg scans."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    places = misplaced.true_places(name, error)
    clean = misplaced.scan_between_cells(finer(THIGH).water().astype(np.float32), places, fire, THIGH)
    size = NOISE * np.load(sweep.CT_RECORDINGS)["water_clean"][0, THIGH.n_sensors // 2].max()
    rng = np.random.default_rng([SEED, sweep.BODIES.index(name), round(error * 1e6)])
    return clean + rng.normal(0, size, clean.shape)


def extra_distances(water, perfect):
    """Return (sources, listeners, meters): how much farther apart each pair is than on a perfect ring.

    Both recordings hold only the shots that fired. Pairs too close for FWI are left out.
    """
    n, fire = water.shape[1], evenly_spaced(water.shape[1], len(water))
    everyone = np.zeros((2, n, *water.shape[1:]))
    everyone[:, fire] = water, perfect
    with np.errstate(invalid="ignore"):  # sensors that never fired have nothing to time
        later = time_shifts(*everyone, dt=THIGH.dt)
    sources, listeners = np.array([(i, j) for i in fire for j in np.flatnonzero(sensors_compared(n, i))]).T
    return sources, listeners, WATER_SPEED * later[sources, listeners]


def find_places(sources, listeners, extra, scanner=THIGH):
    """Return the sensors' (rows, columns) on the scanner's own grid that best fit the distances.

    Least squares, repeated because distance is not a straight-line function of position.
    Shifting or turning the whole ring changes no distance, so that part cannot be found. It
    is left at zero, and only moves the picture as a whole.
    """
    start = np.stack(scanner.ring(), axis=1) * scanner.dx
    apart = np.linalg.norm(start[sources] - start[listeners], axis=1) + extra
    places, pairs = start.copy(), np.arange(len(sources))
    for _ in range(5):
        gap = places[sources] - places[listeners]
        distance = np.linalg.norm(gap, axis=1)
        slopes = np.zeros((len(pairs), *places.shape))
        slopes[pairs, sources] = gap / distance[:, None]
        slopes[pairs, listeners] = -gap / distance[:, None]
        step = np.linalg.lstsq(slopes.reshape(len(pairs), -1), apart - distance, rcond=1e-3)[0]
        places += step.reshape(places.shape)
    return tuple(places.T / scanner.dx)


def position_error(found, true, scanner=THIGH):
    """Return the typical (RMS) distance in meters between two layouts, ignoring any shift or
    turn of the whole ring."""
    off = (np.stack(found, axis=1) - np.stack(true, axis=1)) * scanner.dx
    away = np.stack(scanner.ring(), axis=1) - scanner.n // 2
    whole_ring = np.zeros((off.size, 3))
    whole_ring[0::2, 0] = whole_ring[1::2, 1] = 1
    whole_ring[0::2, 2], whole_ring[1::2, 2] = -away[:, 1], away[:, 0]
    left = off.ravel() - whole_ring @ np.linalg.lstsq(whole_ring, off.ravel(), rcond=None)[0]
    return np.sqrt((left**2).sum() / len(off))


def calibrate(name, error):
    return find_places(*extra_distances(water_recording(name, error), perfect_water()))


def settings(name, error):
    return repr((misplaced.settings(name, error), WATER_SPEED, SEED))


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
    true = [p / 2 for p in misplaced.true_places(name, error)]  # from fine cells to FWI's cells
    print(f"RESULT {name:8} sensors {error * 1e3:.1f} mm off, found to within "
          f"{position_error(saved['places'], true) * 1e3:.3f} mm  "
          f"fat area {fat:+6.1f}%  muscle area {muscle:+6.1f}%  mislabeled {wrong:5.1f}%  "
          f"{'pass' if sweep.passes(result, truth) else 'FAIL'}  "
          f"({len(saved['history']) - 1} updates, {saved['minutes']:.0f} min, "
          f"J is {saved['history'][-1] / saved['noise_J']:.2f} times the noise)", flush=True)


def main(errors=ERRORS):
    for error in errors:
        for name in BODIES:
            if load(name, error) is None:
                print(f"{name}: sensors {error * 1e3:.1f} mm off, scanning water, then the leg...", flush=True)
                places = calibrate(name, error)
                save(RESULT.format(name, error * 1e6),
                     dict(run_fwi(TRANSMITS, misplaced.recording(name, error), places), places=places,
                          settings=settings(name, error)))
                report_scan(name, error, load(name, error))


def report():
    for error in (0.0, *ERRORS):
        for name in BODIES:
            if (saved := load(name, error)) is not None:
                report_scan(name, error, saved)


if __name__ == "__main__":
    {"": main, "perfect": lambda: main((0.0,)), "report": report}[" ".join(sys.argv[1:])]()
