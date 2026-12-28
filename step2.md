# Stage 2: a crude whole scanner

**Goal:** one command that goes from a body to a fat percentage, and an honest
number for how wrong it is. Finish by Jan 10, 2027.

It will probably be quite wrong, and that is fine. The point is to have every
piece working end to end, then see which piece causes the most error.

## The idea

Sound moves at different speeds in different tissue:

| Tissue | Approximate speed |
|---|---|
| Fat | 1450 m/s |
| Water | 1500 m/s |
| Muscle | 1580 m/s |

So a pulse that crosses fat arrives at a slightly different time than one that
crosses only water. One timing tells you about one line through the body. With
64 sensors you get lines in every direction, and together they let you work out
a map of the speed inside.

## The pipeline

1. **Body:** draw a simple round thigh, a muscle disk with a ring of fat around it.
2. **Scan:** fire each of the 64 sensors in turn. Do it once with the body and
   once with only water.
3. **Travel times:** for each sensor pair, measure how much earlier or later the
   pulse arrives than it did in water.
4. **Map:** turn those time differences into a speed map, assuming sound travels
   in straight lines.
5. **Fat percentage:** label each cell fat or muscle using speed cutoffs, then
   count: fat / (fat + muscle).
6. **Error:** compare with the true body, which you know because you drew it.

Subtracting the water scan matters. It cancels the pulse delay and most of the
simulator's own timing error.

## Derive these yourself

Do these on paper, in order, before the code that uses them. Write your answers
in `NOTES.md`. Ask for a hint before asking for the answer.

### 1. The time shift from one disk (before step 1)
A 5 cm disk of fat sits in the center of the ring. How much earlier or later
does the pulse reach sensor 32 than in plain water?
- Hint: only the part of the path inside the disk changes.
- Check: run it and compare.

### 2. Why slowness, not speed (before step 4)
Slowness is s = 1 / c. Write the travel time along a line crossing several
tissues, first using c and then using s. Which one is a plain weighted sum, and
why does that make the problem easier?

### 3. The linear system (before step 4)
Split the map into cells and write the time shift for one sensor pair as a sum
over cells. Then stack all the pairs into **A x = b**.
- What are x and b? What does one row of A contain?
- If sensors i and j swap roles, do you learn anything new? So how many useful
  rows are there?
- With 5 mm cells across the ring, how many unknowns are there? Compare that
  with the number of rows.
- Check: draw a 2 x 2 grid with three lines through it and write out A by hand.

### 4. Choosing one answer (before step 4)
Many maps can fit the same timings. One fix is to minimize

    |A x - b|^2 + lambda |x|^2

Set the gradient to zero and solve for x. What happens to the map when lambda is
tiny, and when it is huge?

### 5. Why the map is blurry (before trusting the map)
Sound is a wave, not a thin line. It feels a region around the straight path
about sqrt(wavelength x distance) wide.
- Work out that width for 100 kHz across the ring.
- Compare it with a 10 mm fat layer. What do you expect the map to show?

### 6. How boundary errors become fat errors (before step 6)
The plan says that for a 16 cm thigh with a 10 mm fat layer, putting the inner
fat boundary 0.5 mm too deep overstates fat area by about 4.7%.
- Derive that number from the area of a ring.
- Redo it for our 12 cm thigh.

## Decisions that are yours

Write each choice and a one-line reason in `NOTES.md`.

- [x] **Thigh size: 12 cm across.** The plan's 16 cm thigh does not fit, because
      the ring is itself 16 cm across. A bigger scanner comes later (see below).
- [ ] **Cutoffs.** Which speeds count as fat and as muscle? Water sits between
      them, so what will a blurred fat-muscle edge look like?
- [ ] **Body outline.** Assume you know where the skin is, or find it from the
      map? Assuming it is easier, but must be stated in the results.
- [ ] **Noise.** How much to add to the recordings. Save the noisy data, because
      stage 3 has to beat this stage on the same data.
- [ ] **Your predicted fat error,** written down before the first full run.

## Build order

One function at a time, as in stage 1.

1. Add a disk to the speed map, and check derivation 1
2. Draw the thigh and calculate its true fat percentage
3. Scan with all 64 transmits (roughly a minute per scan on the Mac)
4. Measure the time shift for each pair
5. Build A
6. Solve for the map
7. Label tissue and calculate the fat percentage
8. Tie it together in one command

## Tests

1. **Water only:** a body made of water gives zero time shift everywhere.
2. **One disk:** the measured shift at sensor 32 is close to derivation 1. Choose
   the tolerance before running it.
3. **Known answer:** make fake timings from a known map with A, solve, and get
   back something close to that map. This tests the solver without the simulator.
4. **Counting:** the fat percentage of the *true* map is correct. This tests the
   labels and cutoffs alone.

Tests 3 and 4 also show where the error comes from: if both pass but the final
number is wrong, blame the timings, the straight-line assumption or the blur.

## Done when

- [ ] One command prints the true fat percentage, the measured one and the error
- [ ] All tests pass
- [ ] You can write A x = b from memory and say why the map is blurry
- [ ] `NOTES.md` has your predictions, the results and what caused the most error

## Coming soon: a bigger scanner

The 16 cm ring and 12 cm thigh are for building and debugging. The more intensive
runs and the main results need a bigger ring that fits a full-size thigh (16 cm or
more), so **treat stage 2 numbers as provisional**. Decide the new size before the
stage 4 budget study, and ideally before the stage 3 thigh runs.

When we scale up, go back to stage 1 and redo:

- [ ] **Ring and grid:** new radius, more cells, and probably more sensors
- [ ] **Recording time:** a longer path needs more time steps
- [ ] **Speed error:** the same percentage error becomes a bigger timing error over
      a longer path. Consider the 4th-order Laplacian or smaller cells
- [ ] **Border:** recheck the edge echoes, and consider a thicker border or a PML
- [ ] **Stability:** recalculate the largest dt using the fastest tissue
- [ ] **Blur:** redo derivation 5, since the blur width grows with distance
- [ ] **Compute:** time one scan, then decide whether it needs the RunPod GPU
- [ ] **Tests:** rerun every stage 1 and stage 2 test at the new size, with the
      same limits or tighter ones

To make this easy, pass sizes into functions instead of typing 330 or 8 cm inside
them.

## Leave for later

Bone, real CT slices, full waveform inversion, GPU code and any UI.
