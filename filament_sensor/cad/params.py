"""Dimensions of the Hefest filament sensor v2.  All in mm.

Coordinates of the assembly:
  X  along the filament, +X is the way the filament travels (towards the print head);
  Y  across: the encoder wheel is on +Y, the runout switch and the idler arm on -Y;
  Z  up; z = 0 is the top of the floor of the base.
The filament axis is the line y = 0, z = ZF.  The origin is the point where the wheel pinches it.

Sizes of the bought parts are marked [STD] when they are a standard (bearing, M3) and [CHECK] when they
are typical values for the cheap module or switch and must be measured on the part in hand before
printing.  Everything that depends on a [CHECK] value has room or an adjustment.
"""
import math

# --- filament and tube -------------------------------------------------------
FIL_D = 1.75
PTFE_D = 4.0                      # [STD] PTFE tube 4 x 2 mm
ZF = 3.8                          # height of the filament axis above the floor
BORE_D = 2.4                      # guide channel for the filament

# --- box ---------------------------------------------------------------------
FLOOR = 2.4
WALL = 2.4
INNER_H = 14.4                    # floor to lid: the 14 mm sensor board stands on its long edge
LID_T = 2.0
X0, X1 = -54.0, 34.0              # inner faces of the end walls
Y0, Y1 = -24.0, 38.0              # inner faces of the side walls
CORNER_R = 4.0

# --- bearing 623ZZ [STD] ------------------------------------------------------
BRG_OD, BRG_ID, BRG_W = 10.0, 3.0, 4.0

# --- encoder wheel -----------------------------------------------------------
HUB_R = 11.0                      # outer radius of the hub flanges
V_DEPTH = 1.6                     # 90 degree V groove
RF = HUB_R - V_DEPTH + (FIL_D / 2) / math.sin(math.radians(45))    # radius of the filament axis on the wheel
WHEEL = (0.0, RF)                 # wheel axis
HUB_Z = (1.5, 7.0)                # hub with the groove, up to the disc
DISC_Z = (7.0, 8.6)               # toothed disc
TEETH = 16
TOOTH_R = (11.5, 18.0)            # root and tip of the teeth
MM_PER_EDGE = 2 * math.pi * RF / (2 * TEETH)      # filament travel between two changes of the sensor signal

# --- idler -------------------------------------------------------------------
IDLER = (0.0, -(FIL_D / 2 + BRG_OD / 2))          # idler axis with filament loaded
PIVOT = (17.0, -9.0)              # arm pivot
PIVOT_BOSS_D, PIVOT_BOSS_H = 5.4, 6.4
ARM_Z = (0.3, 6.2)
TAB_X = (14.5, 19.5)              # the tab the spring pushes on
TAB_Y = (-23.2, -9.0)
SPRING_Y = -21.0                  # spring axis
SPRING_D = 5.8                    # width of the spring trough (pen springs are 4 - 5.5 mm)

# --- runout microswitch KW11-3Z / SS-5 size [CHECK] ---------------------------
SW_L, SW_H, SW_T = 19.8, 10.2, 6.4               # along the lever, plunger direction, thickness
SW_X0 = -42.0                     # hinge end of the switch
SLED_PLAY = 0.15
SLED_WALL = 1.2
SLED_FLOOR = 0.6
SLED_LUG = 6.0                    # the lug the adjusting screw pushes on, at the +X end
ADJ_Z = 3.2                       # height of the adjusting screw
SW_TOP_Y = -8.1                   # lever-side face of the switch as drawn (roller lever, filament loaded)

# --- optical sensor module FC-33 / FC-03 [CHECK] ------------------------------
PCB_L, PCB_W, PCB_T = 32.0, 14.0, 1.6
OPTO_L, OPTO_T, OPTO_H = 12.4, 6.3, 10.6          # across the slot, along the slot, above the board
OPTO_SLOT, OPTO_SLOT_DEPTH = 5.0, 7.1
TOOTH_IN_SLOT = 5.5               # how far the teeth reach into the slot
OPTO_TIP_Y = WHEEL[1] + TOOTH_R[1] - TOOTH_IN_SLOT
PCB_Y = OPTO_TIP_Y + OPTO_H       # front (component) face of the board
PCB_Z0 = 0.0                      # the board stands on the floor
PCB_X = (-29.0, 29.0)             # the ridges for the board; the board points to -X (towards the cable exit)

# --- screws ------------------------------------------------------------------
PILOT_D = 2.6                     # M3 screws cut their own thread in the plastic
CLEAR_D = 3.4
POST_D = 7.0
POSTS = ((-50.0, 30.0), (30.5, 28.0), (-49.5, -19.0), (29.5, -10.5), (-50.0, 7.5), (30.0, 8.0))

# --- tube sockets ------------------------------------------------------------
SOCKET_L = 10.0
SOCKET_W = 7.0
