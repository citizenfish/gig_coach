# Test mount

A simple printed housing for trying the unit in the boat. It is not waterproof.

- `test_mount_body.stl` — the housing
- `test_mount_cover.stl` — the side, screwed on after the board is fitted
- `test_mount_buttons.stl` — two large button caps that sit in the cover
- `test_mount.py` — the design. Change the sizes at the top and run it to make new STLs:

```sh
uv run --with manifold3d --with numpy prototyping/test_mount/test_mount.py
```

Each STL is already lying in its printing position.

## What it is

A hollow wedge, 59 mm wide, 97 mm front to back and 76 mm high.

- Sits flat on the seat; the screen leans back at 60 degrees to face the cox.
- The board screws to two bars on the sloping front by its four standoffs,
  with the USB socket at the top.
- The flat top is the antenna shelf: 50 x 38 mm with a lip, two slots for a
  cable tie over the antenna and a notch for the lead.
- The battery, GPS board and speaker go inside through the open side, held
  with foam tape or hook-and-loop. The cover then closes that side with
  three screws.
- The cover has a wing beside the board's buttons. Two caps, 8 x 10 mm, sit
  in holes in the wing and press the BOOT button (lower, NEXT) and the power
  button (upper, START). A pin hole between them reaches RESET.
- A 25 mm strap passes in at the front, along the floor and out at the back,
  then round the seat. The housing is tall and narrow, so it must be strapped.

Seen from the front, the cover and buttons are on the left. Set
`USB_AT_TOP = False` for the mirror image, with the USB socket at the bottom.

## Measure before printing

Board outline sizes come from the Waveshare drawing. Everything in this table
was estimated from product photos, so check each with calipers:

| Size | Value used | Setting |
|------|-----------|---------|
| Standoffs, centre to centre, long side | 61.0 mm | `HOLE_SPACING_LONG` |
| Standoffs, centre to centre, short side | 42.0 mm | `HOLE_SPACING_SHORT` |
| Standoff height above the circuit board | 4.0 mm | `STANDOFF_H` |
| Button tips beyond the circuit board edge | 0.8 mm | `BUTTON_TIP` |
| BOOT button centre from the board end furthest from USB | 12.1 mm | `BUTTON_BOOT` |
| Power button centre from the same end | 27.8 mm | `BUTTON_POWER` |

The screw holes allow about 0.4 mm of error. The caps have 0.4 mm of free
play: if the button tips stick out further than the value used by more than
that, a cap would hold its button down. Also check that the standoffs are
threaded M2.5 and stand taller than the connectors beside them.

## Printing

- Body: as supplied, closed side on the bed. No supports.
- Cover: outer face on the bed. No supports.
- Buttons: standing on their outer ends. No supports.
- PLA is fine for testing; PETG if it will sit in the sun. About 85 g in all.
- 0.2 mm layers, 3 walls, 20% infill.

## Assembly

Seven M2.5 x 8 mm screws: four for the board, three for the cover. Do not
use longer screws for the board: they could press on the back of the display.

1. Plug the GPS wires, battery and speaker into the board and pass them
   through the opening between the bars.
2. Fix the board, USB socket at the top, with four screws from behind,
   through the holes in the back wall and floor.
3. Stick the battery and GPS board inside.
4. Put the antenna on the top shelf, ceramic face up, with a cable tie or
   tape. Drop its lead through the notch.
5. Drop the two caps into the cover from the inside, with each nub at the end
   nearest the housing (away from the glass), and screw the cover on. The screws cut their own thread in the
   body's posts.
6. Thread the strap through and round the seat.
