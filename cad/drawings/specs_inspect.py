"""Inspection dimensions for the fuse box part drawings (Dan 2026-12-17, DECISIONS "Drawing rules": a part drawing dimensions
every feature needed to inspect the finished part, never only overall or reference sizes; revision triangles sit next to the
changed item). Applied by run_fb_rev8.py after the base specs (specs_1017 / specs_1019) and finish().

Coordinates are the drawing's part frame (handbuilt-cad part.py): the part centred in x / y, its lowest point at z 0, after
`rotate`. Values come from the rev 8 STEP (cad/fusebox/rev8, B-rep faces) and cad/fusebox/src/spec.py; a dimension's text is
written out so the engine does not bracket it as a reference size (it brackets every dimension of a printed part otherwise).
Extra sheets go through part_sheets.make_part_sheets. Claude Code, 2026-12-17.
"""

INSPECT_NOTE = ("INSPECT THE FINISHED PART TO THE DIMENSIONS ON SHEETS 1-{n} (TOLERANCES: ISO 2768-c UNLESS SHOWN). FEATURES "
                "WITHOUT A DIMENSION ARE DEFINED BY THE 3D MODEL: CHECK THEM BY 3D SCAN OR BY FITTING THE MATING PART.")
PRINT_NOTE = "PA12, POWDER-BED PRINTED (HP MJF). PRINT FROM THE STEP MODEL."
U = '\u2300'     # diameter
DEPTH = '\u21a7'


def lin(view, p1, p2, orient, side, text, tier=None):
    o = {'text': text}
    if tier:
        o['tier'] = tier
    return ('lin', view, tuple(p1), tuple(p2), orient, side, o)


def note(view, p, text, dx, dy):
    return ('note', view, tuple(p), text, dx, dy)


# ---------------------------------------------------------------------------------------------------------------- FB-101
# POWER box base, turned 90 deg about Z so its long side runs across the sheet (1:2 fits one sheet that way). Frame after the
# turn: skirt outer x +-122.8, y -76.2 .. 106.9 (front face y -76.2), deck top z 52.5, skirt bottom z 32.0, ears z 0 - 6.0.
# Ear holes A (-91.5, -96.9), B (143.5, -44.9), C (143.5, 75.6), D (-143.5, 75.6). Strap stations (well centres) x -29.5 ..
# 78.5 at 18.0; OUT-row wells y 78.4 - 99.0, IN-row wells y -2.0 - 28.8; well 14.8 wide (15.6 lead-in at the top).
FB101_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=20, gy=12, areaW=300, area_y0=77)
FB101_SHEET1 = [
    lin('front', (-153.5, 0, 0), (153.5, 0, 0), 'h', 'below', '307.0', 2),
    lin('front', (-122.8, 0, 32.0), (122.8, 0, 32.0), 'h', 'below', '245.6', 1),
    lin('front', (-122.8, 0, 0), (-122.8, 0, 52.5), 'v', 'left', '52.5', 2),
    lin('front', (-122.8, 0, 0), (-122.8, 0, 32.0), 'v', 'left', '32.0', 1),
    lin('front', (143.5, 0, 0), (143.5, 0, 6.0), 'v', 'right', '6.0', 1),
    lin('right', (0, -106.9, 0), (0, 106.9, 40), 'h', 'below', '213.8', 2),
    lin('right', (0, -76.2, 40), (0, 106.9, 40), 'h', 'below', '183.1', 1),
    lin('right', (0, 85.6, 0), (0, 106.9, 72.5), 'v', 'right', '72.5', 1),
    lin('top', (-143.5, 75.6, 6), (143.5, 75.6, 6), 'h', 'above', '287.0', 2),
    lin('top', (-143.5, 75.6, 6), (-91.5, -96.9, 6), 'h', 'above', '52.0', 1),
    lin('top', (122.8, 106.9, 52.5), (143.5, 75.6, 6), 'h', 'above', '20.7', 1),
    lin('top', (-37.3, 99.2, 52.5), (70.7, 99.2, 52.5), 'h', 'above', '6X 18.0 = 108.0', 1),
    lin('top', (-122.8, -76.2, 52.5), (-37.3, -2.0, 52.5), 'h', 'below', '85.5', 1),
    lin('top', (143.5, -44.9, 6), (143.5, 75.6, 6), 'v', 'right', '120.5', 2),
    lin('top', (143.5, 75.6, 6), (122.8, 106.9, 52.5), 'v', 'right', '31.3', 1),
    lin('top', (-91.5, -96.9, 6), (-143.5, 75.6, 6), 'v', 'left', '172.5', 1),
    note('top', (147.1, -48.5, 6), '4X %s10.2 THRU' % U, 10, -12),
]
FB101_TABLE = '\n'.join([
    'FEATURE LOCATIONS',
    'X: FROM THE LEFT END FACE OF THE WALL',
    'Y: FROM THE FRONT FACE OF THE WALL',
    'Z: FROM THE EAR UNDERSIDE',
    '',
    '%s4.0 %s6.0 INSERT HOLES (7X), CENTRE Z 43.0' % (U, DEPTH),
    '   FRONT FACE  X 133.3, 179.3',
    '   RIGHT END   Y 59.4, 78.6, 123.7',
    '   LEFT END    Y 112.3, 148.3',
    '',
    'R1.3 x 13.0 CATCH GROOVES (9X), CENTRE Z 42.5',
    '   FRONT FACE  X 120.3, 192.3',
    '   BACK FACE   X 18.3, 224.3',
    '   RIGHT END   Y 46.4, 91.5, 136.7',
    '   LEFT END    Y 125.3, 161.3',
    '',
    'R1.3 x 13.0 PAN CATCH GROOVES (4X),',
    'INSIDE BOTH ENDS, CENTRE Z 34.0',
    '   Y 46.4, 136.7'])
FB101_SHEET1.append(('text', 224, 258, FB101_TABLE, 2.2))
# Sheet 2: section A-A through the strap station at x 6.5 (JB1: the K5 a lug pocket and one of the K4 a lug saddles, rev AB).
FB101_SHEET2 = dict(
    FB101_LAYOUT, notes=[],
    section=dict(slot='right', origin=(6.5, 0, 0), label='A-A'),
    dims=[
        lin('right', (6.5, 40.5, 52.5), (6.5, 66.7, 52.5), 'h', 'above', '26.2', 1),
        lin('right', (6.5, -76.2, 32.0), (6.5, -2.0, 52.5), 'h', 'above', '74.2', 2),
        lin('right', (6.5, -76.2, 32.0), (6.5, 40.5, 52.5), 'h', 'above', '116.7', 3),
        lin('right', (6.5, -76.2, 32.0), (6.5, 78.4, 52.5), 'h', 'above', '154.6', 4),
        lin('right', (6.5, -2.0, 6.0), (6.5, 28.8, 6.0), 'h', 'below', '30.8', 1),
        lin('right', (6.5, 78.4, 6.0), (6.5, 99.0, 6.0), 'h', 'below', '20.6', 1),
        lin('right', (6.5, 53.6, 48.15), (6.5, 66.7, 52.5), 'v', 'right', '4.35', 1),
        lin('right', (6.5, 85.6, 0.0), (6.5, 99.0, 13.7), 'v', 'right', '13.7', 2),
        lin('right', (6.5, 102.6, 52.5), (6.5, 102.6, 57.7), 'v', 'right', '5.2', 3),
        note('right', (6.5, -12.0, 12.4), '3X LUG SADDLE R15.8 / R18.8', -60.8, -17.7),
        note('right', (6.5, 88.7, 11.85), '14X LUG POCKET 12.8 WIDE BETWEEN\nTHE 1.0 LEDGES, 3.7 HIGH', 24, -21.4),
        note('top', (-109.7, 34.6, 60.3), 'GND STUD\nPOCKET', -14, -16),
    ])


def _fb101(p):
    p.update(FB101_LAYOUT)
    p['overall'] = False            # written out below as real sizes
    p['max_hole_groups'] = 0        # ear holes called out by hand; the side holes are in the table
    p['dims'] = list(FB101_SHEET1)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=2)]
    p['iso_sheet'], p['iso_at'] = 2, (342, 216)     # 1:2 trimetric: no room on sheet 1 beside the tall rev log
    p['extra_sheets'] = [FB101_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-102
# POWER box belly pan, turned 90 deg about Z like FB-101 (frame: x = -y, y = x of the STEP). Walls: outer x +-118.05 (catch bumps
# to +-119.25), y +-86.8, 2.5 thick; floor z 1.0 - 3.5, rim z 35.5. Front wall (y -86.8): 9 wire exit slots, full round bottom at
# the floor top z 3.5. Back wall (y +86.8): 6 lug exit notches 13.4 wide (R6.68), centres x -11.5 .. 78.5 at 18.0, bottom z 2.32
# (JB1 at x 6.5: z 2.0), each over a pad 17.4 x 10.7 below the floor (z 0.32; JB1 z 0.0) (rev M, K4 a / K5 a). Ends: 2 snap tabs
# each, 12.0 wide between 1.2 slots (y +-39.12 .. +-51.12), slots from z 24.5, R1.2 x 11.0 catch bump at z 33.5.
FB102_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=20, gy=12, areaW=300, area_y0=77)
FB102_SHEET1 = [
    lin('front', (-118.05, 0, 1.0), (118.05, 0, 1.0), 'h', 'below', '236.1', 1),
    lin('front', (-118.05, 0, 1.0), (-118.05, 0, 35.5), 'v', 'left', '34.5', 1),
    lin('front', (87.0, 0, 0.0), (118.05, 0, 35.5), 'v', 'right', '35.5', 1),
    lin('top', (-118.05, -86.8, 35.5), (-118.05, 86.8, 35.5), 'v', 'left', '173.6', 1),
    lin('right', (118.05, -39.12, 35.5), (118.05, 39.12, 35.5), 'h', 'above', '78.2', 1),
    note('right', (119.25, -45.12, 30.0), '4X SNAP TAB, 2 EACH END\n(SHEET 3, DETAILS C AND D)', 12, -26),
]
FB102_TABLE = '\n'.join([
    'FEATURE LOCATIONS',
    'X: FROM THE LEFT END FACE OF THE WALL',
    '(LEFT END = LEFT IN THE FRONT VIEW)',
    '',
    '9X WIRE EXIT SLOT IN THE FRONT WALL,',
    'FULL ROUND BOTTOM AT THE INSIDE FLOOR,',
    '32.0 BELOW THE RIM (X = SLOT CENTRE)',
    '   X 115.6   4.1 WIDE; 14.1 WIDE (TO THE LEFT)',
    '             FROM 13.2 BELOW THE RIM',
    '   X 124.6   6.3 WIDE',
    '   X 133.6   5.8 WIDE',
    '   X 142.6   6.3 WIDE; 7.0 WIDE (TO THE RIGHT)',
    '             FROM 13.2 BELOW THE RIM',
    '   X 151.6   4.1 WIDE',
    '   X 169.6   4.1 WIDE',
    '   X 178.6   6.3 WIDE; 7.0 WIDE (TO THE RIGHT)',
    '             FROM 13.2 BELOW THE RIM',
    '   X 187.6   4.1 WIDE',
    '   X 196.6   6.7 WIDE',
    '',
    '4X CORNER R6.55 OUTSIDE, R4.05 INSIDE'])
# Sheet 2: section A-A just inside the back wall (y 80), looking at its 6 lug exit notches and the pads under them (rev M).
FB102_SHEET2 = dict(
    FB102_LAYOUT, gy=26, notes=[],
    section=dict(slot='front', origin=(0, 80.0, 0), label='A-A'),
    dims=[
        ('text', 300, 262, FB102_TABLE, 2.2),
        lin('front', (-118.05, 80, 35.5), (-18.18, 80, 35.5), 'h', 'above', '99.9', 1),
        lin('front', (-18.18, 80, 35.5), (71.82, 80, 35.5), 'h', 'above', '5X 18.0 = 90.0', 1),
        lin('front', (71.82, 80, 35.5), (85.18, 80, 35.5), 'h', 'above', '13.4', 1),
        lin('front', (115.55, 80, 35.5), (118.05, 80, 35.5), 'h', 'above', '2.5', 1),
        lin('front', (115.55, 80, 3.5), (118.05, 80, 1.0), 'v', 'right', '2.5', 1),
        note('front', (42.5, 80, 2.32), '6X LUG EXIT NOTCH, FULL ROUND,\nBOTTOM 33.2 BELOW THE RIM\n(33.5 AT JB1, X 124.6)', -46, -22),
        note('front', (78.5, 80, 0.6), '6X PAD 17.4 x 10.7 UNDER THE NOTCHES,\n0.7 BELOW THE FLOOR (1.0 AT JB1):\n'
             'FLOOR 2.0 UNDER EACH NOTCH', 22, -22),
    ])

# Sheet 3 (Dan's review 2026-12-17): section B-B through the centres of the front snap tabs (y -45.12), looking toward the front
# wall from inside (look 'back'), so the 9 wire exit slots show without the back wall behind them, and both tabs are cut.
# Detail C: one tab and its two slots, from the right view. Detail D: the cut tab profile with its catch bump, from B-B.
# Slot centres x -2.5, 6.55, 15.55, 24.55, 33.5, 51.5, 60.55, 69.55, 78.55 (STEP faces, cyl102); inside wall face y -84.3.
FB102_SHEET3 = dict(
    FB102_LAYOUT, gy=26, notes=[],
    section=dict(slot='front', look='back', origin=(0, -45.12, 0), label='B-B'),
    dims=[
        lin('front', (-118.05, -84.3, 35.5), (-2.5, -84.3, 35.5), 'h', 'above', '115.6', 1),
        lin('front', (-2.5, -84.3, 35.5), (33.5, -84.3, 35.5), 'h', 'above', '4X 9.0', 1),
        lin('front', (33.5, -84.3, 35.5), (51.5, -84.3, 35.5), 'h', 'above', '18.0', 2),
        lin('front', (51.5, -84.3, 35.5), (78.55, -84.3, 35.5), 'h', 'above', '3X 9.0', 1),
        lin('front', (-118.05, -84.3, 35.5), (-2.5, -84.3, 3.5), 'v', 'right', '32.0', 1),
        lin('front', (-118.05, -84.3, 35.5), (-10.0, -84.3, 22.3), 'v', 'right', '13.2', 2),
        note('front', (60.55, -84.3, 3.5), '9X WIRE EXIT SLOT, FULL ROUND\nBOTTOM AT THE INSIDE FLOOR;\n'
             'WIDTHS IN THE FEATURE TABLE', 24, -24),
    ],
    details=[
        dict(parent='right', label='C', center=(119.25, -45.12, 30.0), radius=9.0, scale=2,
             dims=[('lin', (119.25, -51.12, 35.5), (119.25, -39.12, 35.5), 'h', 5, '12.0'),
                   ('lin', (119.25, -52.32, 35.5), (119.25, -51.12, 35.5), 'h', 11, '1.2'),
                   ('lin', (119.25, -52.32, 24.5), (119.25, -52.32, 35.5), 'v', -5, '11.0'),
                   ('lin', (119.25, -50.62, 33.5), (119.25, -39.62, 33.5), 'h', 19, '11.0')]),
        dict(parent='front', label='D', center=(117.5, -45.12, 32.0), radius=5.0, scale=4, min_pg_r=2.5,
             dims=[('lin', (115.55, -45.12, 30.0), (118.05, -45.12, 30.0), 'h', -4, '2.5'),
                   ('lin', (118.05, -45.12, 33.5), (119.25, -45.12, 33.5), 'h', 6, '1.2'),
                   ('lin', (119.25, -45.12, 33.5), (118.05, -45.12, 35.5), 'v', -10, '2.0')]),
    ])


def _fb102(p):
    p.update(FB102_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB102_SHEET1)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=3)]
    p['iso_at'] = (345, 174)                         # 1:2 trimetric where the table was (table on sheet 2)
    p['extra_sheets'] = [FB102_SHEET2, FB102_SHEET3]


# ---------------------------------------------------------------------------------------------------------------- FB-103
# POWER box cover, turned 90 deg about Z (frame: x = -y, y = x of the STEP). Lip x +-127.25 / y +-96 (z 0 - 6.0); skin x +-125.75 /
# y +-94.5 up to z 37.3, R5 round to the top z 42.3; inside x +-123.25 / y +-92; deck z 39.8 - 42.3. Ribs 3.0 wide, 1.5 proud (to the
# lip face), z 6.0 - 36.8. Top: 24 slots 2.6 x 14.0 in 3 rows (y -59.25, -14.25, 81.75), centres x -38.5 .. 87.5 at 18.0. Left end
# (x -127.25): 4 cable notches 15.6 wide (R7.8 top, z 30.3) and the GND cable notch (y 6.76 - 16.74, R5 top at z 25.0; rev K).
FB103_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=20, gy=12, areaW=300, area_y0=77)
FB103_SHEET1 = [
    lin('front', (-127.25, 0, 3.0), (127.25, 0, 3.0), 'h', 'below', '254.5', 2),
    lin('front', (-125.75, 0, 20.0), (125.75, 0, 20.0), 'h', 'below', '251.5', 1),
    lin('front', (-127.25, 0, 0), (-120.75, 0, 42.3), 'v', 'left', '42.3', 2),
    lin('front', (-127.25, 0, 0), (-127.25, 0, 6.0), 'v', 'left', '6.0', 1),
    lin('right', (127.25, -96.0, 3.0), (127.25, 96.0, 3.0), 'h', 'below', '192.0', 2),
    lin('right', (127.25, -94.5, 20.0), (127.25, 94.5, 20.0), 'h', 'below', '189.0', 1),
    lin('top', (-127.25, 81.75, 6.0), (-45.5, 81.75, 42.3), 'h', 'above', '81.8', 1),
    lin('top', (-45.5, 81.75, 42.3), (80.5, 81.75, 42.3), 'h', 'above', '7X 18.0 = 126.0', 1),
    lin('top', (80.5, 81.75, 42.3), (94.5, 81.75, 42.3), 'h', 'above', '14.0', 1),
    lin('top', (127.25, -96.0, 6.0), (94.5, -59.25, 42.3), 'v', 'right', '36.8', 1),
    lin('top', (127.25, -96.0, 6.0), (94.5, -14.25, 42.3), 'v', 'right', '81.8', 2),
    lin('top', (127.25, -96.0, 6.0), (94.5, 81.75, 42.3), 'v', 'right', '177.8', 3),
    note('top', (-38.5, -59.25, 42.3), '24X SLOT\n2.6 x 14.0\nTHRU, 3 ROWS\nOF 8', -51, 20),
    note('top', (-112.5, 33.3, 42.3), 'LABELS\nENGRAVED\n0.5 DEEP\n(TEXT PER THE\n3D MODEL)', -14, 14),
]
FB103_TABLE = '\n'.join([
    'FEATURE LOCATIONS',
    'X: FROM THE LEFT END LIP FACE',
    'Y: FROM THE FRONT LIP FACE',
    'Z: FROM THE BOTTOM EDGE',
    '(LEFT END AND FRONT AS IN THE FRONT VIEW)',
    '',
    '7X %s3.4 THRU SCREW HOLES, CENTRE Z 3.5' % U,
    '   FRONT FACE  X 137.8, 183.8',
    '   RIGHT END   Y 63.9, 83.0, 128.1',
    '   LEFT END    Y 116.8, 152.8',
    '',
    '9X SNAP TAB, SHEET 2 DETAILS B AND C',
    '(TAB CENTRES)',
    '   FRONT FACE  X 124.8, 196.8',
    '   BACK FACE   X 22.8, 228.8',
    '   RIGHT END   Y 50.9, 96.0, 141.1',
    '   LEFT END    Y 129.8, 165.8',
    '',
    '6X CABLE NOTCH 15.6 WIDE, R7.8 TOP,',
    '30.3 HIGH (CENTRES)',
    '   BACK FACE   X 46.8, 70.8',
    '   LEFT END    Y 20.8, 43.8, 66.8, 89.8',
    '',
    '22X RIB 3.0 WIDE, 1.5 PROUD, Z 6.0 - 36.8',
    '(CENTRES)',
    '   FRONT AND BACK  X 34.8, 58.8, 106.8,',
    '                   142.8, 178.8, 214.8',
    '   BOTH ENDS       Y 32.3, 55.3, 78.3,',
    '                   145.8, 171.3'])
# Sheet 2: section A-A at x -105 (the straight part of the side walls), looking at the inside of the left end: its cable notches,
# the GND cable notch (rev K, K7 a), and the wall / lip / deck profile.
FB103_SHEET2 = dict(
    FB103_LAYOUT, notes=[],
    section=dict(slot='right', origin=(-104.5, 0, 0), label='A-A'),
    area_y0=77,
    dims=[
        ('text', 300, 262, FB103_TABLE, 2.2),
        lin('right', (-105, 92.0, 30.0), (-105, 94.5, 30.0), 'h', 'above', '2.5', 1),
        lin('right', (-105, 92.0, 0.0), (-105, 96.0, 0.0), 'h', 'below', '4.0', 1),
        lin('right', (-105, 6.76, 0.0), (-105, 16.74, 0.0), 'h', 'below', '10.0', 1),
        lin('right', (-105, 96.0, 0.0), (-105, 96.0, 6.0), 'v', 'right', '6.0', 1),
        lin('right', (-105, 80.0, 39.8), (-105, 89.5, 42.3), 'v', 'right', '2.5', 2),
        lin('right', (-105, 92.0, 0.0), (-105, 80.0, 39.8), 'v', 'right', '39.8', 3),
        note('right', (-105, 93.04, 40.84), 'TOP EDGE R5.0 OUTSIDE,\nR2.5 INSIDE, ALL ROUND', 36, 16),
        note('right', (-105, 11.75, 25.0), 'GND CABLE NOTCH 10.0 WIDE,\n25.0 HIGH, R5.0 TOP', -40, -38),
    ],
    details=[
        # B: a front snap tab from outside (tab x -8.5 .. 3.5, slots 1.2, 11.0 high, catch bump 11.0 long inside)
        dict(parent='front', label='B', center=(-2.5, -96.0, 5.5), radius=9.0, scale=2,
             dims=[('lin', (-8.5, -96.0, 11.0), (3.5, -96.0, 11.0), 'h', 5, '12.0'),
                   ('lin', (-9.7, -96.0, 11.0), (-8.5, -96.0, 11.0), 'h', 11, '1.2'),
                   ('lin', (-9.7, -96.0, 0.0), (-9.7, -96.0, 11.0), 'v', -5, '11.0')]),
        # C: the tab profile, cut by A-A through the back tab at x -104.5: 4.0 thick at the lip, R1.2 catch bump inside at z 3.0
        dict(parent='right', label='C', center=(-104.5, 93.0, 4.5), radius=5.5, scale=4, min_pg_r=2.5,
             dims=[('lin', (-104.5, 92.0, 6.0), (-104.5, 96.0, 6.0), 'h', 4, '4.0'),
                   ('lin', (-104.5, 90.8, 3.0), (-104.5, 92.0, 3.0), 'h', 9, '1.2'),
                   ('lin', (-104.5, 90.8, 0.0), (-104.5, 90.8, 3.0), 'v', -6, '3.0')]),
    ])


def _fb103(p):
    p.update(FB103_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0        # the 7 screw holes are in the table
    p['dims'] = list(FB103_SHEET1)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=2)]
    p['area_y0'] = 67                               # views 10 lower so the 1:2 trimetric clears the rev log
    p['iso_at'] = (338, 170)
    p['extra_sheets'] = [FB103_SHEET2]


APPLY = {'fb_power_base': _fb101, 'fb_power_pan': _fb102, 'fb_power_cover': _fb103}


def apply(key, p):
    f = APPLY.get(key)
    if f:
        f(p)
