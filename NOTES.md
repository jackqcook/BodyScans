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

---

# Stage 4 results and limits

*Drafted by Claude from the saved results on December 30, 2026. Everything above this line is
Jack's. No stage 4 prediction was written down before the pilot, so none is given here.*

**Result:** in simulated legs with uniform tissue and no bone, 11 transmits out of 88 passed on all
12 bodies in all three noise draws (36 of 36). 8 transmits passed 34 of 36, and 4 passed 22 of 36.

**Pass mark:** muscle area within 5%, at most 5% mislabeled, and fat area within 5% or 0.5 mm of
average fat thickness. Under a plain 5%, the 5 mm leg fails at 11 every time.

**What breaks first:** the skin edge, every time. The inside of the leg is mostly right.

**What it survives:** moving the leg up to 5 mm and 5 degrees, sensors 0.1 mm out of place, and
sensors 1 mm out of place if a water scan is done first.

**What it does not survive:**
- Bone: 0 of 5 legs pass, with 10 to 31% too much fat.
- Fat and muscle speeds that vary: 1 of 4 legs pass, with 15 to 23% too little fat on the others.
  The skin finder was set for fat at exactly 1,450 m/s, which a real scanner would not know.

**Limits:** 2D, simulated, no sound absorption, ten made-up legs and two from one woman, 100 kHz only.
Bone and varied tissue were not tried with more than 11 transmits.

**Update, December 31, 2026: a new skin finder.** It looks for the edge instead of a fixed speed. On
eight new legs with varied tissue it passed 6, against 4 for the old one. It needed all 8, so the
test failed. All six legs with 9 mm of fat or more passed, and the 5 and 7 mm legs did not. On maps we
had seen before, bone went from 0 to 4 of 5 passing and varied tissue from 1 to 4 of 4, but uniform legs at 8 transmits
fell from 34 to 29 of 36.

Details are in `step4.md`, and related papers in `literature.md`.
