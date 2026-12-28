from concurrent.futures import ThreadPoolExecutor

import numpy as np

from usct.simulate import simulate


def scan(c, rows, cols, pulse, workers=8, **settings):
    """Fire every sensor in turn and record all of them each time.

    Returns data[i, j, k]: sensor i fires, sensor j listens, at time k * dt.
    Extra settings (dx, dt, pad, strength) are passed on to simulate().
    """
    def fire(source):
        traces, _ = simulate(c, rows, cols, source, pulse, **settings)
        return traces

    with ThreadPoolExecutor(workers) as pool:
        return np.stack(list(pool.map(fire, range(len(rows)))))
