"""Outlines and mounting holes of the two mainboards, from the makers' own files.

MKS Gen V1.4 (the board the printer came with)
  makerbase-mks/MKS-GEN, hardware/MKS GEN V1.4_004/MKS GEN V1.4_004 SIZE.pdf:
  board 143.00 x 84.00 mm; four holes on a 135.00 x 76.00 mm rectangle, 4.00 mm in from the edges;
  the holes are drawn 4.0 mm across (for M3 screws).

BIGTREETECH SKR 3 EZ V1.0 (the new board)
  bigtreetech/SKR-3, Hardware (SKR 3 EZ)/BIGTREETECH SKR 3 EZ V1.0-SIZE.pdf and ...V1.0.step:
  board 109.67 x 98.00 mm.  The four holes are NOT on a rectangle: three of them are on a
  101.85 x 76.30 mm one, the fourth (above the first driver, next to the motor connectors) is
  14.49 mm further out, close to the edge.  The PDF gives these three distances; the hole
  positions below are read from the STEP and agree with them.  The pads round the holes are
  6.0 mm across (0.97 mm from the board edge in the PDF).  In the STEP the tallest part is
  14.2 mm above the board and the pins reach 3.1 mm below it.

Each board in its own coordinates: origin at the lower left corner seen from the component side,
with the makers' drawings the right way up (SKR 3 EZ: USB and SD card at the bottom, motor
connectors at the top; MKS Gen V1.4: motor connectors at the top, power terminals on the left).
"""
MKS_SIZE = (143.0, 84.0)
MKS_HOLES = ((4.0, 4.0), (139.0, 4.0), (139.0, 80.0), (4.0, 80.0))
MKS_HOLE_D = 4.0

SKR_SIZE = (109.67, 98.0)
SKR_HOLES = (
    (3.962, 3.975),        # lower left   (3.45 mm hole)
    (105.816, 3.975),      # lower right  (3.45 mm hole)
    (105.677, 80.277),     # upper right  (3.45 mm hole)
    (3.823, 94.771),       # upper left, the one off the rectangle (3.30 mm hole)
)
SKR_PAD_D = 6.0
SKR_BELOW = 3.1            # how far pins and parts reach below the board


if __name__ == "__main__":
    (a, b, c, d) = SKR_HOLES
    print(f"MKS Gen V1.4: board {MKS_SIZE[0]} x {MKS_SIZE[1]} mm, holes {MKS_HOLES[1][0] - MKS_HOLES[0][0]} x {MKS_HOLES[2][1] - MKS_HOLES[1][1]} mm")
    print(f"SKR 3 EZ: board {SKR_SIZE[0]} x {SKR_SIZE[1]} mm, holes {b[0] - a[0]:.2f} x {c[1] - b[1]:.2f} mm, "
          f"fourth hole {d[1] - c[1]:.2f} mm further out")
