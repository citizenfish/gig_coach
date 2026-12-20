# Test mount

A simple printed housing for trying the unit in the boat. It is not waterproof.

- `test_mount.stl` — ready to slice, already lying in its printing position
- `test_mount.py` — the design. Change the sizes at the top and run it to make a new STL:

```sh
uv run --with manifold3d --with numpy prototyping/test_mount/test_mount.py
```

## What it is

A hollow wedge, 52 mm wide, 97 mm front to back and 76 mm high.

- Sits flat on the seat; the screen leans back at 60 degrees to face the cox.
- The board screws to two bars on the sloping front by its four standoffs.
  Its edges stay exposed, so the side buttons and USB socket are reachable.
- The flat top is the antenna shelf: 50 x 38 mm with a lip, two slots for a
  cable tie over the antenna and a notch for the lead.
- One side is open. The battery, GPS board and speaker go inside, held with
  foam tape or hook-and-loop.
- A 25 mm strap passes in at the front, along the floor and out at the back,
  then round the seat. The housing is tall and narrow, so it must be strapped.

## Check before printing

Board sizes come from the Waveshare drawing, but the standoff spacing was
measured off a product photo. Measure centre to centre with calipers:

| Size | Value used | Setting |
|------|-----------|---------|
| Standoffs, long side | 61.0 mm | `HOLE_SPACING_LONG` |
| Standoffs, short side | 42.0 mm | `HOLE_SPACING_SHORT` |

The screw holes allow about 0.4 mm of error either way. Also check that the
standoffs are threaded M2.5 and stand taller than the connectors beside them.

## Printing

- Print as supplied, closed side on the bed. No supports.
- PLA is fine for testing; PETG if it will sit in the sun. About 58 g at most.
- 0.2 mm layers, 3 walls, 20% infill.

## Assembly

1. Plug the GPS wires, battery and speaker into the board, and pass them
   through the opening between the bars.
2. Fix the board with four M2.5 x 8 mm screws from behind, through the
   holes in the back wall and floor. Do not use longer screws: they could
   press on the back of the display.
3. Stick the battery and GPS board inside.
4. Put the antenna on the top shelf, ceramic face up, with a cable tie or
   tape. Drop its lead through the notch.
5. Thread the strap through and round the seat.

Mount the board with its USB socket at the top if you want to charge it in
the housing; the display can be turned over in the firmware to suit.
