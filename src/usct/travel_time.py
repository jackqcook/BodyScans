import numpy as np


def time_shifts(body, water, dt=0.2e-6, max_shift=10e-6):
    """Return shifts[i, j] in seconds: how much later the pulse from sensor i
    reaches sensor j with the body in place than in water.

    body and water are scans of shape (sensors, sensors, steps). Each pair is
    cross-correlated, and the best match is refined with a parabola.
    """
    n = 2 * body.shape[-1]  # zero padding, so the end does not wrap to the start
    spectrum = np.fft.rfft(body, n) * np.conj(np.fft.rfft(water, n))
    match = np.fft.irfft(spectrum, n)

    limit = round(max_shift / dt)
    lags = np.arange(-limit, limit + 1)
    match = match[..., lags]  # negative lags are stored at the end of the array

    best = match[..., 1:-1].argmax(axis=-1)[..., None] + 1
    left, top, right = (np.take_along_axis(match, best + s, -1)[..., 0] for s in (-1, 0, 1))
    shifts = (lags[best[..., 0]] + 0.5 * (left - right) / (left - 2 * top + right)) * dt
    np.fill_diagonal(shifts, 0)  # a sensor cannot time itself
    return shifts
