"""Test mounting for the Waveshare board and GPS antenna, for 3D printing.

Run from the project root (needs uv):

    uv run --with manifold3d --with numpy prototyping/test_mount/test_mount.py

Writes three files next to this one, each already lying in its printing
position with no supports needed:

    test_mount_body.stl     the housing
    test_mount_cover.stl    the side that screws on after the board is fitted
    test_mount_buttons.stl  two large button caps that sit in the cover

Shape: a hollow wedge that sits flat on the seat. The board screws to the
sloping front by its four standoffs, the GPS antenna sits on the flat top,
and the battery, GPS board and speaker go inside through the open side,
which the cover then closes. The cover carries two caps that press the
board's small BOOT and power buttons.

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
STANDOFF_H = 4.0  # height of the board's standoffs above the circuit board
USB_AT_TOP = True  # True: USB socket up, buttons on the left seen from the front
# Side buttons: centre of each, measured along the board from the end
# furthest from the USB socket.
BUTTON_BOOT = 12.1
BUTTON_RESET = 20.0
BUTTON_POWER = 27.8
BUTTON_TIP = 0.8  # how far the button tips stick out past the board edge
PCB_INSET = 2.03  # the circuit board ends this far inside the glass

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

# --- The screw-on side cover and its button caps ---
COVER_SKIN = 2.4  # outer face of the cover
COVER_RING = 4.0  # spacer that holds the outer face clear of the board edge
BOSS_D = 7  # posts inside the body that the cover screws into
BOSS_HOLE_D = 2.1  # M2.5 screws cut their own thread in this
BOSS_HOLE_DEPTH = 15
COVER_HOLE_D = 3.0
COVER_HEAD_D = 5.5  # recess for the screw head
COVER_UNDER_HEAD = 3.0  # plastic left under the screw head
CAP_W = 8  # button cap size along the board
CAP_L = 10  # button cap size across the board's thickness
CAP_PROUD = 2.5  # how far a cap stands out of the cover
CAP_FLANGE = 1.0  # lip that stops a cap falling out
CAP_CLEARANCE = 0.35  # gap between cap and its hole, each side
CAP_SLACK = 0.4  # free play before a cap touches its button
RESET_HOLE_D = 2.2  # pin hole for the reset button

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
BOSSES = [
    (DEPTH - WALL - BOSS_D / 2, WALL + BOSS_D / 2),
    (DEPTH - WALL - BOSS_D / 2, HEIGHT - WALL - BOSS_D / 2),
    (RUN + 6, HEIGHT - WALL - BOSS_D / 2),
]
COVER_IN = WIDTH + COVER_RING  # inner face of the cover's outer skin
COVER_OUT = COVER_IN + COVER_SKIN


def button_s(from_far_end):
    """Distance up the slope of a point given along the board."""
    along = PCB_INSET + from_far_end
    return MARGIN_BOTTOM + (along if USB_AT_TOP else GLASS_LEN - along)


CAP_S = [button_s(BUTTON_BOOT), button_s(BUTTON_POWER)]
RESET_S = button_s(BUTTON_RESET)
CAP_N = 1.8 + CAP_L / 2  # centre of a cap, out from the sloping face
NUB_N = (STANDOFF_H - 3.0, STANDOFF_H - 0.4)  # the part that touches the button
PAD_T = CAP_FLANGE + 0.4
NUB_LEN = COVER_IN - PAD_T - (WIDTH + BUTTON_TIP) - CAP_SLACK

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


def stadium(width, length):
    """A slot shape, centred, long axis along y."""
    r = width / 2
    ends = CrossSection.circle(r, 48).translate([0, length / 2 - r]) + CrossSection.circle(r, 48).translate(
        [0, r - length / 2]
    )
    return ends.hull()


def outline_2d():
    return CrossSection([[(0, 0), (DEPTH, 0), (DEPTH, HEIGHT), (RUN, HEIGHT)]])


def profile():
    """The side view: outline of the wedge, hollowed, with the screw bars."""
    outline = outline_2d()
    shell = outline - outline.offset(-WALL, JoinType.Miter, 10)
    lower_end = HOLE_S[0] + RAIL_PAST_HOLE
    upper_start = HOLE_S[1] - RAIL_PAST_HOLE
    rails = rect(0, -RAIL_THICK, lower_end, 0) + rect(upper_start, -RAIL_THICK, SLOPE_LEN, 0)
    shell = (shell + rails.rotate(TILT)) ^ outline
    # Open the slope between the bars, for the board's connectors and wires.
    shell -= rect(lower_end, -RAIL_THICK - 5, upper_start, 1).rotate(TILT)
    for x, y in BOSSES:
        shell += CrossSection.circle(BOSS_D / 2, 48).translate([x, y])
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

    # Pilot holes for the cover screws.
    for x, y in BOSSES:
        body -= Manifold.cylinder(BOSS_HOLE_DEPTH + 1, BOSS_HOLE_D / 2, quality=24).translate(
            [x, y, WIDTH - BOSS_HOLE_DEPTH]
        )
    return body


def cover():
    """The screw-on side: a spacer ring matching the body's open edge, an
    outer skin, and a wing beside the board with holes for the button caps."""
    shell, _ = profile()
    ring = Manifold.extrude(shell ^ outline_2d(), COVER_RING).translate([0, 0, WIDTH])
    wing = rect(CAP_S[0] - 7.5, -1, CAP_S[1] + 6, CAP_N + CAP_L / 2 + 2.7).rotate(TILT)
    skin2d = outline_2d() + rect(-TOE, 0, 1, WALL) + wing
    part = ring + Manifold.extrude(skin2d, COVER_SKIN).translate([0, 0, COVER_IN])

    hole = stadium(CAP_W + 2 * CAP_CLEARANCE, CAP_L + 2 * CAP_CLEARANCE)
    for s in CAP_S:
        cut = Manifold.extrude(hole.translate([s, CAP_N]), COVER_SKIN + 2).translate([0, 0, COVER_IN - 1])
        part -= on_slope(cut)
    reset = Manifold.cylinder(COVER_SKIN + 2, RESET_HOLE_D / 2, quality=24)
    part -= on_slope(reset.translate([RESET_S, STANDOFF_H - 1.5, COVER_IN - 1]))

    for x, y in BOSSES:
        part -= Manifold.cylinder(COVER_RING + COVER_SKIN + 2, COVER_HOLE_D / 2, quality=24).translate(
            [x, y, WIDTH - 1]
        )
        part -= Manifold.cylinder(COVER_SKIN + 2, COVER_HEAD_D / 2, quality=32).translate(
            [x, y, WIDTH + COVER_UNDER_HEAD]
        )
    return part


def cap():
    """One button cap, standing on its outer end as printed: stem, a flared
    lip that keeps it in the cover, then the nub that presses the button."""
    stem_len = CAP_PROUD + COVER_SKIN
    stem2d = stadium(CAP_W, CAP_L)
    pad2d = stadium(CAP_W + 2 * CAP_FLANGE, CAP_L + 2 * CAP_FLANGE)
    stem = Manifold.extrude(stem2d, stem_len)
    flare = (
        Manifold.extrude(stem2d, 0.01).translate([0, 0, stem_len - 0.01])
        + Manifold.extrude(pad2d, 0.01).translate([0, 0, stem_len + CAP_FLANGE - 0.01])
    ).hull()
    pad = Manifold.extrude(pad2d, PAD_T - CAP_FLANGE).translate([0, 0, stem_len + CAP_FLANGE])
    top = stem_len + PAD_T
    nub = box(-2, NUB_N[0] - CAP_N, top - 0.01, 2, NUB_N[1] - CAP_N, top + NUB_LEN)
    return stem + flare + pad + nub


def cap_in_place(s):
    """A cap where it sits in the assembled housing, not pressed."""
    placed = cap().mirror([0, 0, 1]).translate([s, CAP_N, COVER_OUT + CAP_PROUD])
    return on_slope(placed)


def board_dummy(standoff=4.0):
    """A block where the board will sit, for the preview picture only."""
    glass_w = 50.54
    return on_slope(
        box(MARGIN_BOTTOM, standoff, BOARD_MID_W - glass_w / 2, MARGIN_BOTTOM + GLASS_LEN, standoff + 7.5, BOARD_MID_W + glass_w / 2)
    )


def for_printing():
    """The three parts, each laid in its printing position. With USB_AT_TOP
    the housing is built as a mirror image so the cover is on the button side."""
    body, lid = build(), cover()
    if USB_AT_TOP:
        body = body.mirror([0, 1, 0])
        lid = lid.mirror([0, 0, 1]).translate([0, 0, COVER_OUT])
    else:
        lid = lid.rotate([180, 0, 0]).translate([0, 0, COVER_OUT])
    caps = cap() + cap().translate([CAP_W + 2 * CAP_FLANGE + 6, 0, 0])
    return {"body": body, "cover": lid, "buttons": caps}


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
    here = pathlib.Path(__file__).parent
    for name, solid in for_printing().items():
        write_stl(solid, here / ("test_mount_%s.stl" % name))
        lo, hi = np.array(solid.bounding_box()).reshape(2, 3)
        print(
            "test_mount_%s.stl: %.0f x %.0f mm on the bed, %.1f mm tall, %d piece(s), %.0f g of PLA at most"
            % (name, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], len(solid.decompose()), solid.volume() / 1000 * 1.24)
        )
    print("screw holes: up the slope %s, across %s" % (["%.1f" % v for v in HOLE_S], ["%.1f" % v for v in HOLE_W]))
    print("buttons up the slope: caps %s, reset %.1f" % (["%.1f" % v for v in CAP_S], RESET_S))
    print("cap nub length %.1f mm, assembled width %.1f mm" % (NUB_LEN, COVER_OUT))
