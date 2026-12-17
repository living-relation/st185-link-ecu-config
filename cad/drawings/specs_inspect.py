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


def _o(view, axis, side, origin, items, tier=1, origin_name=''):
    """An ordinate dimension group (part_sheets.ords): origin printed 0, each item (point, name)."""
    return ('ord', view, axis, side, origin, items, {'tier': tier, 'origin_name': origin_name})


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
# POWER box belly pan, turned 90 deg about Z like FB-101 (frame: X = -y, Y = x of the STEP). Walls: outer X +-118.05 (catch bumps to
# +-119.25), Y +-86.8, 2.5 thick; floor z 1.0 - 3.5, rim z 35.5; plan corners R6.55 outside / R4.05 inside (centres X +-111.5,
# Y +-80.25). Front wall (Y -86.8): 9 wire exit slots, full round bottom at the floor top z 3.5 (R2.05 / R3.15 / R2.92 / R3.37); three
# have a wider top part from z 22.32 to the rim. Back wall: 6 lug exit notches 13.36 wide (R6.68, centre z 9.0; JB1 at X 6.5: 8.68),
# each over a pad 17.4 x 10.7 below the floor (bottom z 0.32; JB1 z 0.0, the part's lowest point) (rev M, K4 a / K5 a). Ends: 2 snap
# tabs each, 12.0 wide between 1.2 slots (Y +-39.12 .. +-51.12), slots from z 24.5, R1.2 x 11.0 catch bump at z 33.5.
# Values from the rev 8 STEP B-rep (cyl102 / feat102). Dimensioned like FB-103: ordinates from each view's bottom-left, a hole table
# for the wire exit slots (Dan 2026-12-17).
FB102_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_A, _B, _C, _D = 5.55, 6.65, 6.42, 6.87                    # slot bottom R centres (z)
_DN = (0.0, -7.0)                                          # tag below the slot (its open top is at the rim)
_UP = (0.0, 4.0)
FB102_SLOTS = [('A1', (-2.5, -86.8, _A), _DN), ('B1', (6.5, -86.8, _B), _DN), ('C1', (15.5, -86.8, _C), _DN),
               ('B2', (24.5, -86.8, _B), _DN), ('A2', (33.5, -86.8, _A), _DN), ('A3', (51.5, -86.8, _A), _DN),
               ('B3', (60.5, -86.8, _B), _DN), ('A4', (69.5, -86.8, _A), _DN), ('D1', (78.5, -86.8, _D), _DN),
               ('E1', (-7.49, -86.8, 22.32), _UP), ('F1', (24.87, -86.8, 22.32), _UP), ('F2', (60.88, -86.8, 22.32), _UP)]
# Sheet 1 is the display sheet (Dan 2026-12-17: the standard views and the trimetric at 1:2, overall sizes only); the detail sheet
# (sheet 2) repeats the standard views for room and carries every other dimension once.
FB102_DISPLAY = [
    _o('front', 'u', 'below', (-118.05, -86.8, 1.0), [((118.05, -86.8, 1.0), 'WALL')]),
    _o('front', 'v', 'left', (6.5, -86.8, 0.0), [((-118.05, -86.8, 35.5), 'RIM')], origin_name='JB1 PAD'),
    _o('right', 'u', 'below', (118.05, -86.8, 1.0), [((118.05, 86.8, 1.0), 'WALL')]),
]
FB102_SHEET1 = [
    _o('front', 'v', 'left', (6.5, -86.8, 0.0), [((-118.05, -86.8, 1.0), 'FLOOR')], origin_name='JB1 PAD'),
    ('htable', 'front', (-118.05, -86.8, 0.0), FB102_SLOTS,
     {'at': (196, 252), 'blocks': 1, 'title': 'HOLE TABLE',
      'sizes': ['WIRE EXIT SLOTS, FRONT WALL, TO THE RIM:', 'A1-A4  4.1 WIDE, R2.05 BOTTOM', 'B1-B3  6.3 WIDE, R3.15 BOTTOM',
                'C1  5.84 WIDE, R2.92 BOTTOM', 'D1  6.74 WIDE, R3.37 BOTTOM', 'E1  14.1 WIDE, FLAT BOTTOM',
                'F1-F2  7.0 WIDE, FLAT BOTTOM', '(X: CENTRE; Y: BOTTOM R CENTRE,', ' OR BOTTOM FOR E, F)']}),
    note('top', (-116.13, 84.88, 35.5), '4X R6.55 OUTSIDE', 14, 12),
    note('top', (-114.36, -83.11, 35.5), '4X R4.05 INSIDE', -6, -8),
    _o('right', 'u', 'below', (118.05, -86.8, 1.0), [((118.05, -45.12, 24.5), 'TAB'), ((118.05, 45.12, 24.5), 'TAB')]),
    note('right', (119.25, 45.12, 30.0), '4X SNAP TAB, 2 EACH END:\nSHEET 4, DETAILS C AND D', 30, -6),
]
# Sheet 3: section A-A just inside the back wall (Y 80), looking at its 6 lug exit notches and the pads under them (rev M).
FB102_SHEET2 = dict(
    FB102_LAYOUT, gy=26, notes=[], lab_off={'front': 40},
    section=dict(slot='front', origin=(0, 80.0, 0), label='A-A'),
    dims=[
        _o('front', 'u', 'below', (-118.05, 80, 1.0), [((x, 80, 2.32), 'NOTCH') for x in (-11.5, 24.5, 42.5, 60.5, 78.5)]
           + [((6.5, 80, 2.0), 'JB1 NOTCH')]),
        _o('front', 'v', 'left', (6.5, 80, 0.0), [((-11.5, 80, 0.32), 'PAD'), ((-118.05, 80, 1.0), 'FLOOR'),
                                                   ((6.5, 80, 8.68), 'JB1 R CTR'), ((-11.5, 80, 9.0), 'NOTCH R CTR')],
           origin_name='JB1 PAD'),
        lin('front', (115.55, 80, 35.5), (118.05, 80, 35.5), 'h', 'above', '2.5', 1),
        lin('front', (115.55, 80, 3.5), (118.05, 80, 1.0), 'v', 'right', '2.5', 1),
        note('front', (47.22, 80, 4.28), '6X LUG EXIT NOTCH\n13.36 WIDE, R6.68', 70, 26),
        note('front', (-17.0, 80, 0.5), '6X PAD 17.4 x 10.7\n(10.7 FROM THE BACK FACE)', -20, -34),
    ])

# Sheet 4 (Dan's review 2026-12-17): the part turned a further 180 deg (net -90 from the STEP; frame: X, Y of sheet 1 negated), so
# section B-B through the front snap tab centres (sheet 1 Y -45.12, here Y +45.12) projects off the top view's cut line like a
# front view and cuts both tabs. Detail C: one tab and its two slots, from the right view. Detail D: the cut tab profile with its
# catch bump, from B-B.
FB102_SHEET3 = dict(
    FB102_LAYOUT, gy=26, notes=[], rotate=[('Z', -90)],
    section=dict(slot='front', origin=(0, 45.12, 0), label='B-B'),
    dims=[],
    details=[
        dict(parent='right', label='C', center=(119.25, 45.12, 30.0), radius=9.0, scale=2,
             dims=[('lin', (119.25, 39.12, 35.5), (119.25, 51.12, 35.5), 'h', 5, '12.0'),
                   ('lin', (119.25, 51.12, 35.5), (119.25, 52.32, 35.5), 'h', 11, '1.2'),
                   ('lin', (119.25, 52.32, 24.5), (119.25, 52.32, 35.5), 'v', 5, '11.0'),
                   ('lin', (119.25, 39.62, 33.5), (119.25, 50.62, 33.5), 'h', 24, '11.0')]),
        dict(parent='front', label='D', center=(-117.5, 45.12, 32.0), radius=5.0, scale=4, min_pg_r=2.5,
             dims=[('lin', (-118.05, 45.12, 30.0), (-115.55, 45.12, 30.0), 'h', -4, '2.5'),
                   ('lin', (-119.25, 45.12, 33.5), (-118.05, 45.12, 33.5), 'h', 6, '1.2'),
                   ('lin', (-119.25, 45.12, 33.5), (-118.05, 45.12, 35.5), 'v', -10, '2.0')]),
    ])


def _fb102(p):
    p.update(FB102_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB102_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=4)]
    p['iso_at'] = (348, 174)                         # 1:2 trimetric, on the display sheet only
    p['extra_sheets'] = [dict(FB102_LAYOUT, notes=[], dims=list(FB102_SHEET1)), FB102_SHEET2, FB102_SHEET3]


# ---------------------------------------------------------------------------------------------------------------- FB-103
# POWER box cover, turned 90 deg about Z on sheet 1 (frame: X = -y, Y = x of the STEP); sheet 3 (section A-A) is the STEP frame (x = Y, y = -X).
# Lip X +-127.25 / Y +-96 (z 0 - 6.0); wall skin X +-125.75 / Y +-94.5 up to z 37.3, R5 round to the top z 42.3; inside X +-123.25 /
# Y +-92; deck z 39.8 - 42.3. Plan corners (centres X +-111.5, Y +-80.25): lip R15.75, wall R14.25, inside R11.75. Ribs 3.0 wide, face
# flush with the lip, z 6.0 - 36.8. 7 holes 3.4 THRU at z 3.5. 9 snap tabs (12.0 wide, two 1.2 slots, 11.0 high, R1.2 catch bump
# inside at z 3.0). Cable notches 15.6 wide, R7.8 top (centre z 22.5): back face 2, left end 4; GND cable notch 10.0 wide, R5.0 top
# (centre z 20.0; rev K). Top: 24 slots 2.6 x 14.0 in 3 rows. Values from the rev 8 STEP B-rep (cyl103 / feat103, 2026-12-17).
#
# Dan 2026-12-17: one dimensioning method per drawing: ordinate from each view's bottom-left 0,0, each line named (RIB, TAB, HOLE,
# LIP, WALL, NOTCH); the 24 top slots in a hole table (tabulated, same 0,0); sizes as size dimensions or feature notes.
FB103_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_RIBS_X = (-92.5, -68.5, -20.5, 15.5, 51.5, 87.5)          # front / back face ribs (sheet 1 X)
_RIBS_Y = (-63.75, -40.75, -17.75, 49.75, 75.25)           # end ribs (sheet 1 Y), both ends alike




_SLOT_ROWS = (-59.25, -14.25, 81.75)
_SLOT_X = (-38.5, -20.5, -2.5, 15.5, 33.5, 51.5, 69.5, 87.5)
FB103_SLOTS = [('A%d' % (r * 8 + c + 1), (x, y, 42.3)) for r, y in enumerate(_SLOT_ROWS) for c, x in enumerate(_SLOT_X)]

# Sheet 1 is the display sheet (Dan 2026-12-17: the standard views and the trimetric at 1:2, overall sizes only); the detail sheet
# (sheet 2) repeats the standard views for room and carries every other dimension once.
FB103_DISPLAY = [
    _o('front', 'u', 'below', (-127.25, -96, 0), [((127.25, -96, 0), 'LIP')]),
    _o('front', 'v', 'left', (-127.25, -96, 0), [((-120.75, -96, 42.3), 'TOP')]),
    _o('right', 'u', 'below', (127.25, -96, 0), [((127.25, 96, 0), 'LIP')]),
]
FB103_SHEET1 = [
    # front view (front face): across from the left lip face, up from the bottom edge
    _o('front', 'u', 'below', (-127.25, -96, 0), [((-125.75, -96, 6.0), 'WALL'), ((125.75, -96, 6.0), 'WALL')]
       + [((x, -96, 6.0), 'RIB') for x in _RIBS_X] + [((x, -96, 0), 'TAB') for x in (-2.5, 69.5)]
       + [((x, -96, 3.5), 'HOLE') for x in (10.5, 56.5)]),
    _o('front', 'v', 'left', (-127.25, -96, 0), [((10.5, -96, 3.5), 'HOLE'), ((-127.25, -96, 6.0), 'LIP'),
                                                  ((-92.5, -96, 36.8), 'RIB')]),
    # right view (right end): across from the front lip face
    _o('right', 'u', 'below', (127.25, -96, 0), [((127.25, -94.5, 6.0), 'WALL'), ((127.25, 94.5, 6.0), 'WALL')]
       + [((127.25, y, 6.0), 'RIB') for y in _RIBS_Y] + [((127.25, y, 0), 'TAB') for y in (-45.12, 0.0, 45.12)]
       + [((127.25, y, 3.5), 'HOLE') for y in (-32.12, -13.0, 32.12)]),
    note('right', (127.25, 33.32, 4.7), '7X %s3.4 THRU' % U, 26, 14),
    note('right', (127.25, 75.25, 30.0), '22X RIB 3.0 WIDE, FACE FLUSH\nWITH THE LIP; LEFT END RIBS\nAT THE SAME Y AS THE RIGHT END',
         16, 38),
    note('right', (127.25, 45.12, 9.0), '9X SNAP TAB: SHEET 3,\nDETAILS B AND C', 30, -2),
    note('right', (127.25, 92.04, 40.84), 'R5.0 OUTSIDE EDGE, ALL ROUND', 12, 12),
    # top view: the slot pattern in a hole table; corner radii
    ('htable', 'top', (-127.25, -96, 42.3), FB103_SLOTS,
     {'at': (196, 244), 'blocks': 1, 'tag_off': (0.0, 2.4), 'title': 'HOLE TABLE',
      'sizes': ['A1 - A24: SLOT 2.6 x 14.0 THRU', '(X, Y: SLOT CENTRE)']}),
    note('top', (-122.64, 91.39, 6.0), '4X R15.75 LIP', 8, 12),
    note('top', (-124.89, 85.12, 37.3), '4X R14.25 WALL', 34, 22),
    note('top', (-112.5, 33.3, 42.3), 'LABELS\nENGRAVED\n0.5 DEEP\n(TEXT PER THE\n3D MODEL)', -14, 14),
]
# Sheet 3 (STEP frame): section A-A at y 104.5 looking +y, inside of the left end (cable notches, GND cable notch, holes, tabs) and the
# wall / lip / deck profile; right view = the back face (from the right end); details B (a snap tab) and C (its profile in A-A).
FB103_SHEET2 = dict(
    FB103_LAYOUT, notes=[], rotate=[('Z', 0)], gy=34, lab_off={'front': 40},
    section=dict(slot='front', origin=(0, 104.5, 0), label='A-A'),
    dims=[
        _o('front', 'u', 'below', (-96, 105, 0), [((x, 105, 0), 'NOTCH') for x in (-75.25, -52.25, -29.25, -6.25)]
           + [((11.75, 105, 0), 'GND NOTCH')] + [((x, 105, 3.5), 'HOLE') for x in (20.75, 56.75)]
           + [((x, 105, 0), 'TAB') for x in (33.75, 69.75)]),
        _o('front', 'v', 'left', (-96, 105, 0), [((20.75, 105, 3.5), 'HOLE'), ((11.75, 105, 20.0), 'GND R CTR'),
                                                  ((-75.25, 105, 22.5), 'NOTCH R CTR'), ((-89.5, 105, 39.8), 'DECK')]),
        lin('front', (92.0, 105, 30.0), (94.5, 105, 30.0), 'h', 'above', '2.5', 1),
        lin('front', (80.0, 105, 39.8), (89.5, 105, 42.3), 'v', 'right', '2.5', 1),
        note('front', (-80.75, 105, 28.0), '6X CABLE NOTCH\n15.6 WIDE, R7.8', 2, 32),
        note('front', (15.29, 105, 23.5), 'GND CABLE NOTCH\n10.0 WIDE, R5.0', -6, 20),
        note('front', (93.04, 105, 40.84), 'R5.0 OUTSIDE', 18, 18),
        note('front', (91.27, 105, 39.07), 'R2.5 INSIDE', 22, 9),
        # right view = back face, from its bottom-left (the right end)
        _o('right', 'u', 'above', (96, -127.25, 0), [((96, -125.75, 6.0), 'WALL'), ((96, 125.75, 6.0), 'WALL'),
                                                      ((96, 127.25, 0), 'LIP')]
           + [((96, -x, 6.0), 'RIB') for x in _RIBS_X] + [((96, y, 0), 'TAB') for y in (-101.5, 104.5)]
           + [((96, y, 0), 'NOTCH') for y in (56.5, 80.5)]),
        _o('right', 'v', 'right', (96, 127.25, 0), [((96, 80.5, 22.5), 'NOTCH R CTR')]),
    ],
    details=[
        # B: the back snap tab cut by A-A, from outside (tab y 98.5 .. 110.5, slots 1.2, 11.0 high)
        dict(parent='right', label='B', center=(96.0, 104.5, 5.5), radius=9.0, scale=2,
             dims=[('lin', (96.0, 98.5, 11.0), (96.0, 110.5, 11.0), 'h', 5, '12.0'),
                   ('lin', (96.0, 97.3, 11.0), (96.0, 98.5, 11.0), 'h', 11, '1.2'),
                   ('lin', (96.0, 97.3, 0.0), (96.0, 97.3, 11.0), 'v', -5, '11.0')]),
        # C: its profile in A-A: 4.0 thick at the lip, R1.2 catch bump inside at z 3.0
        dict(parent='front', label='C', center=(93.0, 104.5, 4.5), radius=5.5, scale=4, min_pg_r=2.5,
             dims=[('lin', (92.0, 105, 6.0), (96.0, 105, 6.0), 'h', 4, '4.0'),
                   ('lin', (90.8, 105, 3.0), (92.0, 105, 3.0), 'h', 9, '1.2'),
                   ('lin', (90.8, 105, 0.0), (90.8, 105, 3.0), 'v', -6, '3.0')]),
    ])


def _fb103(p):
    p.update(FB103_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0        # the 7 screw holes: one callout + ordinates
    p['dims'] = list(FB103_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=3)]
    p['area_y0'] = 67                               # views 10 lower, clear of the rev log
    p['iso_at'] = (338, 172)                         # 1:2 trimetric, on the display sheet only (Dan 2026-12-17)
    p['extra_sheets'] = [dict(FB103_LAYOUT, notes=[], area_y0=67, dims=list(FB103_SHEET1)), FB103_SHEET2]


APPLY = {'fb_power_base': _fb101, 'fb_power_pan': _fb102, 'fb_power_cover': _fb103}


def apply(key, p):
    f = APPLY.get(key)
    if f:
        f(p)
