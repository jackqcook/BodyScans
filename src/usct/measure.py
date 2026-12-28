"""Make stage 3's "measured" data on a finer grid. Run with: python -m usct.measure"""
from dataclasses import replace
from pathlib import Path

import numpy as np

from usct.__main__ import DIAMETER, NOISE, SEED, report
from usct.bodies import thigh_map
from usct.scan import scan
from usct.scanner import SMALL
from usct.simulate import ricker_pulse

OUTPUT = Path("data/stage3_thigh.npz")


def finer(scanner, factor=2):
    """Return the same scanner with cells and time steps `factor` times smaller."""
    return replace(scanner, n=factor * scanner.n, dx=scanner.dx / factor,
                   dt=scanner.dt / factor, n_steps=factor * scanner.n_steps)


def measure(body, scanner, factor=2, sources=None):
    """Scan `body`, a map on the finer grid, and return what `scanner` would record.

    The sensors stay at exactly the same places, and the recordings keep the
    scanner's own time step, so they line up with its coarser simulations.
    """
    fine = finer(scanner, factor)
    rows, cols = scanner.ring()
    # Twice the cells at half the strength is the same border in meters.
    data = scan(body, factor * rows, factor * cols, ricker_pulse(fine.n_steps, fine.dt),
                workers=12, sources=sources, dx=fine.dx, dt=fine.dt,
                pad=factor * 100, strength=0.04 / factor)
    return data[..., ::factor]


def main():
    fine = finer(SMALL)
    water = fine.water()
    thigh = thigh_map(water, DIAMETER, dx=fine.dx)

    print("Scanning water, then the thigh, on the 0.3 mm grid (about 6 minutes)...")
    clean = [measure(c, SMALL) for c in (water, thigh)]
    noise_size = NOISE * clean[0][0, 32].max()
    rng = np.random.default_rng(SEED)
    water_data, thigh_data = (d + rng.normal(0, noise_size, d.shape) for d in clean)

    speed = report(thigh, fine.dx, water_data, thigh_data)

    OUTPUT.parent.mkdir(exist_ok=True)
    np.savez(OUTPUT, water=water_data.astype(np.float32), thigh=thigh_data.astype(np.float32),
             water_clean=clean[0].astype(np.float32), thigh_clean=clean[1].astype(np.float32),
             noise_size=noise_size, speed=speed)
    print(f"Saved the recordings and the stage 2 map to {OUTPUT}")


if __name__ == "__main__":
    main()
