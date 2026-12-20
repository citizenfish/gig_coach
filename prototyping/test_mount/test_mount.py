"""Test mounting for the Waveshare board and GPS antenna, for 3D printing.

Run from the project root (needs uv):

    uv run --with manifold3d --with numpy prototyping/test_mount/test_mount.py

Writes test_mount.stl next to this file, already lying in its printing
position (on its closed side, no supports needed).

Shape: a hollow wedge that sits flat on the seat. The board screws to the
sloping front by its four standoffs, the GPS antenna sits on the flat top,
and the battery, GPS board and speaker go inside through the open side.

All sizes are millimetres. Change the values below and run again.
"""
import math
import pathlib
import struct

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold

# --- The board (Waveshare ESP32-S3-Touch-LCD-2.8), held in portrait ---
GLASS_LEN = 73.06  # long side of the glass, runs up the slope
BOARD_W = 50.0  # short side of the circuit board
HOLE_SPACING_LONG = 61.0  # between standoff centres, along the long side
HOLE_SPACING_SHORT = 42.0  # between standoff centres, along the short side
SCREW_HOLE_D = 3.4  # loose fit for M2.5, allows about 0.4 mm of error
SCREWDRIVER_HOLE_D = 5.5  # lets the screw and driver reach from behind

# --- The housing ---
TILT = 60  # screen angle up from the seat, degrees
MARGIN_BOTTOM = 8  # slope below the glass
MARGIN_TOP = 4  # slope above the glass
SHELF_DEPTH = 44  # flat top for the antenna, front to back
WALL = 3
SIDE_WALL = 2.4  # the closed side, which is also the face printed on the bed
RAIL_THICK = 6  # the two bars the board screws to
RAIL_RELIEF = 3.5  # cut out of the bars between the screws, for connectors
RAIL_PAST_HOLE = 5  # how far each bar extends beyond its screws
EAR_W = 8.5  # full-thickness part of each bar, at each screw
TOE = 10  # floor extending in front, against tipping forward
RIM_H = 2  # lip around the antenna shelf
STRAP_W = 27  # slot for a 25 mm strap
STRAP_H = 4.5
TIE_SLOT = (3, 8)  # slots in the shelf for a cable tie over the antenna

# --- Derived ---
SLOPE_LEN = MARGIN_BOTTOM + GLASS_LEN + MARGIN_TOP
RAD = math.radians(TILT)
HEIGHT = SLOPE_LEN * math.sin(RAD)
RUN = SLOPE_LEN * math.cos(RAD)
DEPTH = RUN + SHELF_DEPTH
WIDTH = SIDE_WALL + BOARD_W
BOARD_MID_W = SIDE_WALL + BOARD_W / 2
HOLE_S = [MARGIN_BOTTOM + GLASS_LEN / 2 + k * HOLE_SPACING_LONG / 2 for k in (-1, 1)]
HOLE_W = [BOARD_MID_W + k * HOLE_SPACING_SHORT / 2 for k in (-1, 1)]

# Axes while modelling: x = front to back, y = up, z = across the width.
# z is also "up" on the printer, with the closed side on the bed.


def rect(x0, y0, x1, y1):
    return CrossSection([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def on_slope(part):
    """Move a part modelled with x = distance up the slope and y = distance
    out from the sloping face into place."""
    return part.rotate([0, 0, TILT])


def profile():
    """The side view: outline of the wedge, hollowed, with the screw bars."""
    outline = CrossSection([[(0, 0), (DEPTH, 0), (DEPTH, HEIGHT), (RUN, HEIGHT)]])
    shell = outline - outline.offset(-WALL, JoinType.Miter, 10)
    lower_end = HOLE_S[0] + RAIL_PAST_HOLE
    upper_start = HOLE_S[1] - RAIL_PAST_HOLE
    rails = rect(0, -RAIL_THICK, lower_end, 0) + rect(upper_start, -RAIL_THICK, SLOPE_LEN, 0)
    shell = (shell + rails.rotate(TILT)) ^ outline
    # Open the slope between the bars, for the board's connectors and wires.
    shell -= rect(lower_end, -RAIL_THICK - 5, upper_start, 1).rotate(TILT)
    shell += rect(-TOE, 0, 1, WALL)
    rims = rect(RUN + 4, HEIGHT - 0.01, RUN + 6, HEIGHT + RIM_H) + rect(
        DEPTH - 2, HEIGHT - 0.01, DEPTH, HEIGHT + RIM_H
    )
    side = outline + rect(-TOE, 0, 1, WALL) + rect(RUN + 4, HEIGHT - 0.01, DEPTH, HEIGHT + RIM_H)
    return shell + rims, side


def build():
    shell, side = profile()
    body = Manifold.extrude(shell, WIDTH) + Manifold.extrude(side, SIDE_WALL)

    # Relief in the bars between the screws, sloped at 45 degrees so it
    # prints without supports. Drawn as (out from face, across width).
    w0, w1 = SIDE_WALL + EAR_W, WIDTH - EAR_W
    relief = CrossSection(
        [[(0.01, w1), (-RAIL_RELIEF, w1 - RAIL_RELIEF), (-RAIL_RELIEF, w0 + RAIL_RELIEF), (0.01, w0)]]
    )
    relief = Manifold.extrude(relief, SLOPE_LEN + 2).transform(
        np.array([[0, 0, 1, -1], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
    )
    body -= on_slope(relief)

    for s in HOLE_S:
        for w in HOLE_W:
            screw = Manifold.cylinder(RAIL_THICK + 2, SCREW_HOLE_D / 2, quality=32)
            screw = screw.rotate([90, 0, 0]).translate([s, 1, w])
            access = Manifold.cylinder(200, SCREWDRIVER_HOLE_D / 2, quality=32)
            access = access.rotate([90, 0, 0]).translate([s, -RAIL_THICK, w])
            body -= on_slope(screw + access)

    # Strap slot: in at the front, along the floor, out at the back.
    body -= box(-TOE - 1, WALL, BOARD_MID_W - STRAP_W / 2, DEPTH + 1, WALL + STRAP_H, BOARD_MID_W + STRAP_W / 2)

    # Cable-tie slots through the shelf, either side of the antenna.
    shelf_mid = RUN + 5 + (SHELF_DEPTH - 7) / 2
    for w in (SIDE_WALL + 4, WIDTH - 4):
        body -= box(
            shelf_mid - TIE_SLOT[1] / 2, HEIGHT - WALL - 1, w - TIE_SLOT[0] / 2,
            shelf_mid + TIE_SLOT[1] / 2, HEIGHT + 1, w + TIE_SLOT[0] / 2,
        )
    # Notch at the open side for the antenna lead to drop inside.
    body -= box(RUN + 9, HEIGHT - WALL - 1, WIDTH - 4, RUN + 14, HEIGHT + 1, WIDTH + 1)
    return body


def board_dummy(standoff=4.0):
    """A block where the board will sit, for the preview picture only."""
    glass_w = 50.54
    return on_slope(
        box(MARGIN_BOTTOM, standoff, BOARD_MID_W - glass_w / 2, MARGIN_BOTTOM + GLASS_LEN, standoff + 6, BOARD_MID_W + glass_w / 2)
    )


def write_stl(solid, path):
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    tris = verts[np.asarray(mesh.tri_verts)]
    with open(path, "wb") as f:
        f.write(b"gig_coach test mount".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            n = np.cross(b - a, c - a)
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


if __name__ == "__main__":
    solid = build()
    out = pathlib.Path(__file__).with_name("test_mount.stl")
    write_stl(solid, out)
    lo, hi = np.array(solid.bounding_box()).reshape(2, 3)
    print("wrote", out.name)
    print("pieces: %d (must be 1)" % len(solid.decompose()))
    print("on the printer: %.0f x %.0f mm, %.0f mm tall" % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))
    print("in use: %.0f wide, %.0f front to back, %.0f high" % (hi[2] - lo[2], hi[0] - lo[0], hi[1] - lo[1]))
    print("plastic: %.0f cm3, about %.0f g in PLA if printed solid" % (solid.volume() / 1000, solid.volume() / 1000 * 1.24))
    print("screw holes: up the slope %s, across %s" % (["%.1f" % s for s in HOLE_S], ["%.1f" % w for w in HOLE_W]))
