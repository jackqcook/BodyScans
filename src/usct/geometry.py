import numpy as np


def water_map(n=330, c_water=1500.0):
    """ creating a grid where every cell has the same sound speed. it's in m/s.
    Rows are y and columns are x, so the speed at (x,y) is c[row, col]. """
    return np.full((n, n), c_water, dtype=np.float64)


def ring_positions(n=330, dx=0.6e-3, n_sensors=64, radius=0.08):
    """ Determining where to place the butterfly ultrasound sensors on a ring. 
    dx is the width of a cell, n_sensors is the number of sensors, and radius is the radius of the ring in meters. 
    we calculate the center, then find the angle with rcos and rsin and their respective angles. 
    we then take those col and row offsets and add them to the center to get the positions of the sensors."""
    
    center = n // 2
    angles = 2 * np.pi * np.arange(n_sensors) / n_sensors
    col_offsets = np.rint(radius * np.cos(angles) / dx).astype(int)
    row_offsets = np.rint(radius * np.sin(angles) / dx).astype(int)
    return center + row_offsets, center + col_offsets


def distance(rows, cols, i, j, dx=0.6e-3):
    """
    Return the straight-line distance in meters between sensors i and j.
    """
    return dx * np.hypot(rows[i] - rows[j], cols[i] - cols[j])



def add_disk(c, radius, speed, dx=0.6e-3):
    """Return a copy of the speed map c with a centered disk set to `speed`.

    A cell belongs to the disk if its center is within `radius` meters of the
    ring's center cell.
    """
    center = c.shape[0] // 2
    offsets = (np.arange(c.shape[0]) - center) * dx
    inside = np.hypot(offsets[:, None], offsets[None, :]) <= radius
    out = c.copy()
    out[inside] = speed
    return out
