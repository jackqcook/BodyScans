# NOTES

My predictions, written before seeing any code or results.

## Predictions

**Update equation for p_next (derive it yourself from the wave equation above):**
P_next = 2p - p_prev + (c**2 * delta_t**2 / h**2) * (p_right + p_left + p_up + p_down - 4 * p_current)

**Largest stable dt, given dx = 0.6 mm and c = 1500 m/s (show the arithmetic):**

delta_x = 0.6 mm
delta_t = sqrt(delta_x**2 / c**2) 
assuming c = 1500 m/s, 
0.0006 / 1500 * sqrt(2) = 2.83e-6 s = 0.283 us


**Travel time from sensor 0 to sensor 32 (straight line across the ring, radius 8 cm):**

.16 m / 1500 m/s = 106.67 us 

**Peak time at sensor 32, including the Ricker pulse's own delay (peak delayed by 1.5 / freq):**

1.5 ms / 100000 Hz = 15 us
t_peak = 15 us + 106.67 us = 121.67 us


**Sketch of the sensor-number vs. time plot (describe what the band of arrivals should look like — shape, slope, any symmetry):**

symmetric, half-sinusoidal band of arrivals, centered at 121.67 us

## Break it on purpose (predict first, then we'll run it and compare)

**dt = 0.3 microseconds, stability check disabled — what goes wrong, and roughly when?**

instability, the wavefield explodes 

at t = 0.3 us, the wavefield explodes

**Border strength set to 0 — what do we see at the edges that we didn't before?**

narrower wavefronts, a shorter pulse, more closely spaced oscillations and greater numerical dispersion

**Pulse frequency changed to 300 kHz (instead of 100 kHz) — how does the wavefield/trace change?**

narrower wavefronts, a shorter pulse, more closely spaced oscillations and greater numerical dispersion