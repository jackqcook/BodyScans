import numpy as np


class Unstable(ValueError):
    """The time step is too long for the fastest speed in the map."""


def ricker_pulse(n_steps=800, dt=0.2e-6, freq=100e3):
    """Return a Ricker pulse sampled at t = 0, dt, 2*dt, ... (seconds, Hz).
    We are sending out the pulse from the ultrasound chips. 
    dt is below the CFL condition. 
    The frequency is the pulse's frequency

    the ricker pulse is a gaussian's second derivative with a peak at the center and a decay rate of 1/freq.
    """
    t = np.arange(n_steps) * dt
    a = (np.pi * freq * (t - 1.5 / freq)) ** 2
    return (1 - 2 * a) * np.exp(-a)

    


def laplacian(p, dx=0.6e-3):
    """Return the 5-point Laplacian of p. The outermost cells are left at 0."""
    lap = np.zeros_like(p)
    lap[1:-1, 1:-1] = (
        p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1]
        - 4 * p[1:-1, 1:-1]
    ) / dx**2
    return lap


def laplacian4(p, dx=0.6e-3):
    """Return the 4th-order Laplacian of p, using two neighbors on each side.

    Follows waves more accurately than laplacian(). The outer two cells on each
    side are left at 0.
    """
    lap = np.zeros_like(p)
    near = p[2:-2, 3:-1] + p[2:-2, 1:-3] + p[3:-1, 2:-2] + p[1:-3, 2:-2]
    far = p[2:-2, 4:] + p[2:-2, :-4] + p[4:, 2:-2] + p[:-4, 2:-2]
    lap[2:-2, 2:-2] = (16 * near - far - 60 * p[2:-2, 2:-2]) / (12 * dx**2)
    return lap


def border_mask(n=330, pad=100, strength=0.04):
    """Return the per-step multiplier that absorbs waves in the padded border.

    The shape is (n + 2*pad, n + 2*pad). It is 1 over the original grid and
    falls to exp(-strength) in the outermost cells.
    """
    i = np.arange(n + 2 * pad)
    cells_in = np.maximum(pad - i, i - (n + pad - 1))
    depth = np.clip(cells_in, 0, None) / pad
    depth_2d = np.maximum(depth[:, None], depth[None, :])
    return np.exp(-strength * depth_2d**2)


def simulate(c, rows, cols, source, pulse, dx=0.6e-3, dt=0.2e-6, pad=100,
             strength=0.04, snapshot_steps=(), check_stability=True):
    """Fire `pulse` from sensor `source` and record the pressure at every sensor.

    Returns (traces, snapshots). traces[s, k] is sensor s at time k * dt, and
    snapshots maps each step in snapshot_steps to the field without its border.
    """
    dt_max = np.sqrt(3 / 8) * dx / c.max()  # the limit for laplacian4 in 2D
    if check_stability and dt > dt_max:
        raise Unstable(f"dt = {dt:.3g} s is unstable; the limit is {dt_max:.3g} s")

    c2dt2 = (np.pad(c, pad, mode="edge") * dt) ** 2
    mask = border_mask(c.shape[0], pad, strength).astype(c.dtype)  # a float32 c runs faster
    rows, cols = np.asarray(rows) + pad, np.asarray(cols) + pad
    inside = slice(pad, -pad)

    p_prev = np.zeros_like(mask)
    p_now = np.zeros_like(mask)
    traces = np.zeros((len(rows), len(pulse)))
    snapshots = {}
    for k in range(len(pulse)):
        traces[:, k] = p_now[rows, cols]
        if k in snapshot_steps:
            snapshots[k] = p_now[inside, inside].copy()
        p_next = 2 * p_now - p_prev + c2dt2 * laplacian4(p_now, dx)
        p_next[rows[source], cols[source]] += pulse[k]
        p_prev, p_now = p_now * mask, p_next * mask
    return traces, snapshots
