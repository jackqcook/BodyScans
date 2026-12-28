from concurrent.futures import ThreadPoolExecutor

import numpy as np

from usct.simulate import simulate


def scan(c, rows, cols, pulse, workers=8, sources=None, **settings):
    """Fire every sensor (or only `sources`) in turn, recording all of them each time.

    Returns data[i, j, k]: the i-th source fires, sensor j listens, at time k * dt.
    Extra settings (dx, dt, pad, strength) are passed on to simulate().
    """
    def fire(source):
        traces, _ = simulate(c, rows, cols, source, pulse, **settings)
        return traces

    sources = range(len(rows)) if sources is None else sources
    with ThreadPoolExecutor(workers) as pool:
        return np.stack(list(pool.map(fire, sources)))
