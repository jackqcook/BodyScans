from dataclasses import dataclass

from usct.geometry import ring_positions, water_map


@dataclass(frozen=True)
class Scanner:
    """Every size that defines one scanner. Meters and seconds."""
    n: int             # cells along each side of the grid
    dx: float          # cell size
    dt: float          # time step
    n_steps: int       # time steps recorded per shot
    n_sensors: int
    radius: float      # ring radius

    def ring(self):
        return ring_positions(self.n, self.dx, self.n_sensors, self.radius)

    def water(self):
        return water_map(self.n)


# The 16 cm ring from stages 1 and 2. Fast, so use it for debugging.
SMALL = Scanner(n=330, dx=0.6e-3, dt=0.2e-6, n_steps=800, n_sensors=64, radius=0.08)

# A 22 cm ring that fits a real mid-thigh. Same cells, and the same 7.9 mm between
# sensors, as SMALL. The longer recording covers the wider crossing.
THIGH = Scanner(n=430, dx=0.6e-3, dt=0.2e-6, n_steps=1000, n_sensors=88, radius=0.11)

# A 70 cm ring, the diameter reported by the press for Midjourney's scanner.
# 1.25 mm cells give 12 per wavelength at 100 kHz, and put the ring at exactly
# 280 cells. dt is small enough for bone.
TORSO = Scanner(n=584, dx=1.25e-3, dt=0.2e-6, n_steps=2700, n_sensors=256, radius=0.35)
