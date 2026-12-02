# Mainboard: SKR 3 EZ on the mounting points of the MKS Gen V1.4

The printer's old mainboard, an MKS Gen V1.4, sits on four standoffs in the electronics tray. The new board, a BIGTREETECH SKR 3 EZ, has its mounting holes in other places. The adapter frame here is screwed to the four standoffs in place of the old board and carries the SKR 3 EZ.

<p>
<img src="img/skr_on_adapter_iso.png" alt="SKR 3 EZ on the adapter frame" width="48%">
<img src="img/adapter_iso.png" alt="The adapter frame" width="48%">
</p>

*Left: the SKR 3 EZ on the frame, on the four standoffs of the old board (brass). Right: the frame alone.*

## Sizes of the two boards

From the makers' own drawings and 3D model; [`boards.py`](boards.py) holds the numbers.

| | MKS Gen V1.4 | SKR 3 EZ V1.0 |
| :--- | :--- | :--- |
| Board | 143.00 × 84.00 mm | 109.67 × 98.00 mm |
| Mounting holes | 4, on a 135.00 × 76.00 mm rectangle, 4.00 mm from the edges | 4, not on a rectangle: three on a 101.85 × 76.30 mm rectangle, the fourth 14.49 mm further out |
| Hole size | 4.0 mm on the drawing, for M3 | 3.45 mm (three holes) and 3.30 mm, for M3; pads 6.0 mm across |
| Height | - | 14.2 mm above the board without drivers, pins 3.1 mm below it |
| Source | [makerbase-mks/MKS-GEN](https://github.com/makerbase-mks/MKS-GEN), `hardware/MKS GEN V1.4_004/MKS GEN V1.4_004 SIZE.pdf` | [bigtreetech/SKR-3](https://github.com/bigtreetech/SKR-3), `Hardware (SKR 3 EZ)/BIGTREETECH SKR 3 EZ V1.0-SIZE.pdf` and `...V1.0.step` |

Hole centres of the SKR 3 EZ, in mm from its lower left corner (USB and SD card at the bottom, motor connectors at the top): (3.96, 3.98), (105.82, 3.98), (105.68, 80.28), (3.82, 94.77). The drawing gives only the three distances in the table; the centres are read from the STEP and agree with them.

So the two boards share nothing but the 76 mm distance (76.30 against 76.00), and the SKR 3 EZ is 14 mm wider than the old board across its short side.

## The adapter frame

1. The frame has the outline of the old board, 143 × 84 mm, with 8 mm rails on the lines of its holes and four holes for the standoff screws.
2. The SKR 3 EZ lies centred along the long side, its USB and SD card edge flush with one long edge of the frame. Three of its posts stand on the rails, the fourth on a tab that reaches 15 mm outside the frame.
3. On the motor-connector side the SKR 3 EZ reaches 14 mm past the outline of the old board. The frame fits the standoffs both ways round: turn it by 180° to put that side where the tray has room.
4. The four standoff screws stay outside the SKR 3 EZ, 12.6 mm from its edges: the board can be fixed to the frame on the bench and the two put into the printer together.
5. The underside of the SKR 3 EZ is 9 mm above the standoffs (3 mm of frame and 6 mm of post); its pins end 2.9 mm above the frame.

Screws:

1. To the standoffs: four M3 screws, the ones that held the old board. The holes are 3.2 mm, a close fit for M3. The corners of the frame are stepped down to 2.0 mm, 0.4 mm more than the old board was thick, so those screws hold as before.
2. SKR 3 EZ to the frame: four M3 heat-set inserts (4.0 mm holes in the posts, as in the head) and four M3 × 6 or M3 × 8 screws. Without inserts: set `INSERT_D = 2.6` in the script and drive M3 × 8 screws straight into the plastic.

Printing: flat, posts up, no supports, 143 × 99 mm on the bed, 9 mm high, 11 cm³. PETG or ABS: the frame sits next to the stepper drivers.

Checked on the 3D models: the frame does not touch any part of the SKR 3 EZ (official STEP), and the four holes of the board are over the four posts. Not checked: the tray itself. Before printing, measure the distance between the standoffs of the old board (135 × 76 mm) and the room beside it for the extra 14 mm.

## Files

- [`out/skr3ez_to_mksgen14_adapter.stl`](out/skr3ez_to_mksgen14_adapter.stl), [`out/skr3ez_to_mksgen14_adapter.step`](out/skr3ez_to_mksgen14_adapter.step) - the frame, as it prints.
- [`adapter.py`](adapter.py) - builds it (`python3 adapter.py`, needs CadQuery); [`boards.py`](boards.py) - the sizes of the two boards.
