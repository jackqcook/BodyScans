"""Stage 4, step 13: legs that are less tidy. A femur, and tissue whose speed varies.

Run `python -m usct.tissue` (about 80 minutes), or `python -m usct.tissue report` for the table
of what has finished. `python -m usct.tissue pilot` tries bone on cvf2060, which does not count.
Each scan is saved as it finishes and is not run again.

FWI is not told about bone or varying speeds. The skin finder and the noise are the main
sweep's, and so is FWI, except that for bone its time steps are half as long. With the usual
steps it cannot simulate anything faster than 1,837 m/s, and on the pilot leg it got stuck there.
The plan was frozen before the main run. See step4.md.
"""
import sys
from dataclasses import replace
from functools import cache
from pathlib import Path

import numpy as np

from usct import moved, sweep
from usct.bodies import BONE_SPEED, FAT_SPEED, MUSCLE_SPEED
from usct.budget import evenly_spaced, score_areas
from usct.compare import offsets, onto_fine_grid
from usct.ct import ct_thigh_map, load_slice
from usct.ct_thigh import NOISE
from usct.measure import finer
from usct.pilot import run_fwi, save
from usct.scan import scan
from usct.scanner import THIGH
from usct.simulate import ricker_pulse
from usct.skin import blur

TRANSMITS = moved.TRANSMITS
JOBS = tuple(("bone", name) for name in (*moved.BODIES, "cvf2020")) + tuple(("varied", name) for name in moved.BODIES)
PILOT = ("bone", "cvf2060")
FEMUR, MARROW = 14e-3, 6.5e-3  # outer and inner radius of a made-up leg's femur, in meters
# Varied tissue: each leg draws its own average speeds from these ranges, then a random
# pattern a few millimeters across is added, with this standard deviation in m/s.
FAT_RANGE, FAT_PATTERN = (1440, 1470), 10
MUSCLE_RANGE, MUSCLE_PATTERN = (1555, 1600), 15
PATTERN_WIDTH = 2e-3
# Half the usual time steps, so FWI can simulate up to 3,674 m/s. Bone is 3,183.
SHORT_STEPS = replace(THIGH, dt=THIGH.dt / 2, n_steps=2 * THIGH.n_steps)
SEED = 13
RESULT = "data/tissue_{}_{}.npz"


def plain_map(name):
    """Return the leg as in the sweep, with bone and marrow as muscle. Scores compare with this."""
    if name == "cvf2060":
        return ct_thigh_map(*load_slice(name), finer(THIGH))
    return sweep.true_map(name)


def with_bone(name):
    """Return the leg with its femur: the real one on CT legs, a round one on made-up legs."""
    fine = finer(THIGH)
    if name.startswith("cvf"):
        hu, pixel = load_slice(name)
        return ct_thigh_map(hu if name == "cvf2060" else hu[:, ::-1], pixel, fine, keep_bone=True)
    down, right = sweep.leg_shapes()[name][3]
    away = offsets(fine.n, fine.dx)
    r = np.hypot(away[:, None] - down, away[None, :] - right)
    return np.where(r <= MARROW, FAT_SPEED, np.where(r <= FEMUR, BONE_SPEED, plain_map(name)))


def with_varied_speeds(name):
    plain, fine = plain_map(name), finer(THIGH)
    rng = np.random.default_rng([SEED, sweep.BODIES.index(name)])
    fat, muscle = rng.uniform(*FAT_RANGE), rng.uniform(*MUSCLE_RANGE)
    pattern = blur(1500 + rng.normal(size=plain.shape), PATTERN_WIDTH, fine.dx) - 1500
    pattern /= pattern.std()
    body = np.where(plain == FAT_SPEED, fat + FAT_PATTERN * pattern, plain)
    return np.where(plain == MUSCLE_SPEED, muscle + MUSCLE_PATTERN * pattern, body)


@cache
def body_map(case, name):
    return {"bone": with_bone, "varied": with_varied_speeds}[case](name)


def scan_with_bone(body, sources, scanner=THIGH):
    """Return recordings like measure.measure(), with time steps short enough for sound in bone."""
    fine, extra = finer(scanner), 2  # twice as many steps as usual on the fine grid
    rows, cols = scanner.ring()
    # Each step adds the pulse once, so more steps need a weaker pulse: one over extra squared.
    pulse = ricker_pulse(extra * fine.n_steps, fine.dt / extra) / extra**2
    data = scan(body, 2 * rows, 2 * cols, pulse, workers=12, sources=sources, dx=fine.dx, dt=fine.dt / extra,
                pad=200, strength=0.02 / extra)
    return data[..., :: 2 * extra]


def recording(case, name):
    """Scan the leg and add exactly the noise the main sweep had."""
    fire = evenly_spaced(THIGH.n_sensors, TRANSMITS)
    clean = scan_with_bone(body_map(case, name).astype(np.float32), fire)
    data = np.zeros((THIGH.n_sensors, *clean.shape[1:]))  # sensors that never fire stay at zero
    if name in sweep.BODIES:
        with np.load(sweep.RECORDING.format(name)) as saved:
            noise = sweep.recordings(name)[1][fire] - saved["clean"][fire]
    else:
        size = NOISE * np.load(sweep.CT_RECORDINGS)["water_clean"][0, THIGH.n_sensors // 2].max()
        noise = np.random.default_rng(SEED).normal(0, size, clean.shape)
    data[fire] = clean + noise
    return data


def with_short_steps(data):
    """Return recordings with a sample added midway between every two, for SHORT_STEPS.

    simulate() adds the pulse once per step, so twice the steps makes its waves four times as
    strong. The recordings are scaled to match.
    """
    between = np.concatenate([(data[..., :-1] + data[..., 1:]) / 2, data[..., -1:]], axis=-1)
    return 4 * np.stack([data, between], axis=-1).reshape(*data.shape[:-1], -1)


def rebuild(case, name):
    data = recording(case, name)
    if case == "bone":
        return run_fwi(TRANSMITS, with_short_steps(data), scanner=SHORT_STEPS)
    return run_fwi(TRANSMITS, data)


def settings(case, name):
    body = body_map(case, name)
    return repr((sweep.settings(), TRANSMITS, float(body.sum()), float((body**2).sum()),
                 *([SHORT_STEPS.dt] if case == "bone" else [])))


def load(case, name):
    """Return a saved result, or None if it has not run."""
    path = Path(RESULT.format(case, name))
    if not path.exists():
        return None
    with np.load(path) as saved:
        if str(saved["settings"]) != settings(case, name):
            raise ValueError(f"{path} was made with other settings")
        return dict(saved)


def report_scan(case, name, saved):
    truth = plain_map(name)
    fat, muscle, wrong = result = moved.score(saved["fwi"], truth)
    fine_map = onto_fine_grid(saved["fwi"], THIGH.dx, finer(THIGH))
    given = score_areas(fine_map, truth != 1500, truth)
    print(f"RESULT {case:6} {name:8} fat area {fat:+6.1f}%  muscle area {muscle:+6.1f}%  mislabeled {wrong:5.1f}%  "
          f"{'pass' if sweep.passes(result, truth) else 'FAIL'}  "
          f"given outline: fat {given[0]:+5.1f}% muscle {given[1]:+5.1f}% mislabeled {given[2]:4.1f}%  "
          f"({len(saved['history']) - 1} updates, {saved['minutes']:.0f} min, "
          f"J is {saved['history'][-1] / saved['noise_J']:.2f} times the noise, "
          f"speeds {saved['fwi'].min():.0f} to {saved['fwi'].max():.0f})", flush=True)


def main(jobs=JOBS):
    for case, name in jobs:
        if load(case, name) is None:
            print(f"{case}, {name}: scanning and running FWI...", flush=True)
            save(RESULT.format(case, name),
                 dict(rebuild(case, name), settings=settings(case, name)))
            report_scan(case, name, load(case, name))


def report():
    for case, name in (PILOT, *JOBS):
        if (saved := load(case, name)) is not None:
            report_scan(case, name, saved)


if __name__ == "__main__":
    {"": main, "pilot": lambda: main([PILOT]), "report": report}[" ".join(sys.argv[1:])]()
