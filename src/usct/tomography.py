import numpy as np


def ray_matrix(x, y, cell=5e-3, n_cells=33):
    """Return (A, i, j) for straight rays between every pair of sensors.

    x and y are sensor positions in meters from the ring's center. The map is
    n_cells x n_cells, centered on the ring. A[p, q] is how many meters of the
    ray from sensor i[p] to sensor j[p] lie in cell q = row * n_cells + col.
    """
    half = n_cells * cell / 2
    if max(np.abs(x).max(), np.abs(y).max()) >= half:
        raise ValueError("the map must cover every sensor")
    lines = np.linspace(-half, half, n_cells + 1)
    i, j = np.triu_indices(len(x), k=1)  # each pair once
    A = np.zeros((len(i), n_cells**2))
    for p, (a, b) in enumerate(zip(i, j)):
        dx, dy = x[b] - x[a], y[b] - y[a]
        # Fraction of the way along the ray (0 to 1) at each grid line it crosses.
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.concatenate([(lines - x[a]) / dx, (lines - y[a]) / dy])
        t = np.concatenate([[0], np.sort(t[(t > 0) & (t < 1)]), [1]])
        middle = (t[:-1] + t[1:]) / 2  # a point inside each piece, to find its cell
        col = ((x[a] + middle * dx + half) / cell).astype(int)
        row = ((y[a] + middle * dy + half) / cell).astype(int)
        np.add.at(A[p], row * n_cells + col, np.diff(t) * np.hypot(dx, dy))
    return A, i, j


def solve_map(A, shifts, lam, c_water=1500.0):
    """Return the square speed map in m/s that best explains the time shifts.

    Finds the slowness change x (relative to water) that minimizes
    |A x - shifts|^2 + lam * |x|^2. shifts is in seconds, one per row of A.
    """
    x = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ shifts)
    n_cells = round(np.sqrt(A.shape[1]))
    return (1 / (1 / c_water + x)).reshape(n_cells, n_cells)


def label_tissue(speed, radius, cell=5e-3, cutoff=1515.0):
    """Return (is_fat, is_muscle), two True/False maps the same shape as speed.

    Uses the KNOWN body outline: only cells centered within `radius` meters of
    the map's center are labeled. Below `cutoff` m/s is fat, the rest is muscle.
    """
    offsets = (np.arange(speed.shape[0]) - (speed.shape[0] - 1) / 2) * cell
    inside = np.hypot(offsets[:, None], offsets[None, :]) <= radius
    is_fat = inside & (speed < cutoff)
    return is_fat, inside & ~is_fat
