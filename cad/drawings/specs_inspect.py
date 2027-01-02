"""Inspection dimensions for the fuse box part drawings (Dan 2026-12-17, DECISIONS "Drawing rules": a part drawing dimensions
every feature needed to inspect the finished part, never only overall or reference sizes; revision triangles sit next to the
changed item). Applied by run_fb_rev8.py after the base specs (specs_1017 / specs_1019) and finish().

Coordinates are the drawing's part frame (handbuilt-cad part.py): the part centred in x / y, its lowest point at z 0, after
`rotate`. Values come from the rev 8 STEP (cad/fusebox/rev8, B-rep faces) and cad/fusebox/src/spec.py; a dimension's text is
written out so the engine does not bracket it as a reference size (it brackets every dimension of a printed part otherwise).
Extra sheets go through part_sheets.make_part_sheets. Claude Code, 2026-12-17.
"""

INSPECT_NOTE = ("INSPECT THE FINISHED PART TO THE DIMENSIONS ON SHEETS 1-{n} (TOLERANCES: SEE THE TOLERANCE BLOCK, UNLESS SHOWN). FEATURES "
                "WITHOUT A DIMENSION ARE DEFINED BY THE 3D MODEL: CHECK THEM BY 3D SCAN.")
PRINT_NOTE = "PA12, POWDER-BED PRINTED (HP MJF). PRINT FROM THE STEP MODEL."


def _mjf(p):
    """How a printed fuse box part is made is on record (rule cad-part-info, part_info.PRINTED_MAT: PA12, HP Multi Jet Fusion; Dan
    2026-12-23), so the template's first-drawing question (DRAWING-RULES 58a) is answered here and its MJF block prints. The material
    is the build script's own value (DRAWING-RULES 42). No build direction: that is Dan's to give."""
    p['process'] = 'mjf'
    p['process_confirmed'] = True
    p.pop('material', None)
    p['model_material'] = 'PA12 (HP MJF)'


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
# POWER box base. Sheets 1-3 and 6 turned 90 deg about Z (frame: X = -y, Y = x of the STEP); sheets 4-5 the STEP frame (x = Y, y = -X);
# sheet 7 turned -90 (X = y, Y = -x). Z 0 = the ear underside (the mounting face). Values from the rev 8 STEP B-rep (sec101 / prof101
# scratch sections, 2026-12-17). Sheet-1 frame:
#   skirt X +-122.8, Y -76.2 .. 106.9, bottom z 32.0; deck top z 52.5; wall tops z 72.5; ears z 0 - 6.0 out to X +-153.5 / Y -106.9.
#   ear holes A (-91.5, -96.9), B (143.5, -44.9), C (143.5, 75.6), D (-143.5, 75.6), dia 10.2 THRU.
#   C-strap slots 14.8 x 20.0 at X -29.5 + 18k (k 0..6), Y 17.8 (IN row) and 89.4 (OUT row), through to the leg bottoms z 6.0; 8 legs 3.2
#   thick (left faces -40.1 + 18k) with 1.0 ledges at z 10.0 - 13.7 (12.8 between); hooks 12.8 wide: IN post Y -1.1 .. 3.2 in a 14.8 x 7.1
#   relief slot (1.8 behind it), OUT hook on the back wall, its arm Y 103.5 .. 106.9 above a 0.9 x 3.0 slope (z 35.0 - 38.0); both 2.0 above
#   the deck, 40 deg chamfer. Rev AC values: B-rep compared with rev AB face by face, 2026-12-27 (no other face moved).
#   bar troughs 4.35 deep (floor z 48.15): POS X -114.9 .. 111.9, Y 40.5 .. 66.7; NEG X -96.6 .. -70.4, Y -70.3 .. 35.5.
#   bolt-head hexes THRU the trough floor: 8.8 A/F x14 (X -29.5 + 18k, Y 47.35 / 59.85); 13.8 A/F x8 (NEG X -83.5, Y -59.9, -36.9, -13.9,
#   9.1, 27.1; POS X -104.5, -80.5, -56.5, Y 53.6).
#   10 bar hold-down tabs 6.0 wide, 2.2 thick, in 8.0 x 4.2 relief slots to z 36.5; hook underside 6.35 above the trough floor, tip 2.4 past
#   the trough edge, 40 deg chamfer. NEG / POS separating L-wall 3.0 (Y 35.6 .. 38.6, X -59.0 .. -56.0), POS lug walls 3.2; tops z 72.5.
#   NEG lug pockets at the left end (floor z 54.2, walls 2.2 to z 60.3); the GND stud lug pocket is the last (Y -1.3 .. 35.0).
#   relay seats: 6 alike (datum = slot S2 left edge, slot V bottom) + R7; lug saddles 3X R15.8 (centre Y -0.8, z 27.85), 9.7 wide.
# Dan 2026-12-17: sheet 1 = display sheet (standard views + trimetric at 1:2, overall sizes only); one large dimensioned view per later
# sheet; ordinates from each view's bottom-left (named lines), a hole table for the patterns, dims on the side nearest the feature,
# a view repeats only for a section / detail or for room; sections project off the view their cut line is on.
FB101_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=20, gy=12, areaW=300, area_y0=77,
                    real_facets=True,     # the flats of the hook slopes are the design, not a mesh (rule 16c)
                    chamfers=False)       # no automatic chamfer callouts: the hook and tab chamfers are sized in details F, G, H
_W = [-29.5 + 18 * k for k in range(7)]                       # C-strap slot / hook centres (X)
FB101_DISPLAY = [
    _o('top', 'u', 'above', (-153.5, 75.6, 6.0), [((-122.8, 106.9, 52.5), 'SKIRT'), ((122.8, 106.9, 52.5), 'SKIRT'),
                                                   ((153.5, 75.6, 6.0), 'EAR END')], origin_name='EAR END'),
    _o('top', 'v', 'left', (-91.5, -106.9, 6.0), [((-122.8, -76.2, 52.5), 'FRONT'), ((-122.8, 106.9, 52.5), 'BACK')],
       origin_name='EAR END'),
    _o('front', 'v', 'left', (-153.5, -76.2, 0), [((-153.5, -76.2, 6.0), 'EAR TOP'), ((-122.8, -76.2, 32.0), 'SKIRT'),
                                                   ((-121.5, -76.2, 72.5), 'WALL')]),
    _o('front', 'v', 'right', (153.5, -76.2, 0), [((122.8, -76.2, 52.5), 'DECK')]),
]
_T2 = (-143.5, -96.9, 52.5)                                   # sheet 2 0,0: ear hole D (X), ear hole A (Y)
_SEAT = [(-23.04, -72.02), (12.96, -72.02), (48.96, -72.02), (-41.04, -43.02), (-5.04, -43.02), (30.96, -43.02)]
FB101_HOLES = (
    [('A1', (-91.5, -96.9, 6.0), (8.5, 0)), ('A2', (143.5, -44.9, 6.0), (8.5, 0)), ('A3', (143.5, 75.6, 6.0), (8.5, 0)),
     ('A4', (-143.5, 75.6, 6.0), (-8.5, 0))]
    + [('B%d' % (k + 1), (x, 17.8, 52.5), (0, 0)) for k, x in enumerate(_W)]
    + [('B%d' % (k + 8), (x, 89.4, 52.5), (0, 0)) for k, x in enumerate(_W)]
    + [('C%d' % (k + 1), (x, 0.65, 57.7), (0, -3.0)) for k, x in enumerate(_W)]
    + [('D%d' % (k + 1), (x, 47.35, 48.15), (0, 0)) for k, x in enumerate(_W)]
    + [('D%d' % (k + 8), (x, 59.85, 48.15), (0, 7.4)) for k, x in enumerate(_W)]
    + [('E%d' % (k + 1), (-83.5, y, 48.15), (0, 0)) for k, y in enumerate((-59.9, -36.9, -13.9, 9.1, 27.1))]
    + [('E%d' % (k + 6), (x, 53.6, 48.15), (0, 0)) for k, x in enumerate((-104.5, -80.5, -56.5))]
    + [('F%d' % (k + 1), p, o) for k, (p, o) in enumerate([
        ((-42.3, 38.4, 57.0), (6.4, -0.6)), ((-42.5, 68.8, 57.0), (-6, 1.3)), ((99.5, 38.4, 57.0), (0, -4.2)),
        ((99.5, 68.8, 57.0), (6.5, 1.3)), ((-108.5, 68.8, 57.0), (0, 4.2)), ((114.0, 53.6, 57.0), (1.8, 4.2)),
        ((-68.3, -65.9, 57.0), (1.7, -3.7)), ((-68.3, -48.4, 57.0), (1.3, -3.7)), ((-68.3, -2.4, 57.0), (1.3, -3.7)),
        ((-68.3, 23.1, 57.0), (10.6, 0))])]
    + [('G%d' % (k + 1), (-98.7, y, 60.3), (-4.0, 2.0)) for k, y in enumerate((-48.4, -25.4, -2.4))]
    + [('H1', (86.5, -62.45, 52.5), (4.6, 0)), ('H2', (86.5, -54.35, 52.5), (4.6, 0))]
    + [('R%d' % (k + 1), (x, y, 52.5), (-2.6, 2.0) if k < 3 else (-3.4, 0.6)) for k, (x, y) in enumerate(_SEAT)]
    + [('R7', (67.01, -41.17, 52.5), (-3.4, 0.6))])
FB101_SHEET2 = dict(
    FB101_LAYOUT, notes=[], hide_views=['front', 'right'], view_at={'top': (143, 160)},
    dims=[
        _o('top', 'u', 'below', _T2, [((-122.8, -76.2, 52.5), 'END FACE'), ((-70.4, -70.3, 52.5), 'SHORT TROUGH RIGHT'),
                                      ((-56.0, -71.91, 52.5), 'L-WALL RIGHT'),
                                      ((122.8, -76.2, 52.5), 'END FACE')], origin_name='EAR HOLE A4'),
        _o('top', 'u', 'above', (-143.5, 75.6, 6.0), [((-114.9, 66.7, 52.5), 'LONG TROUGH LEFT')], origin_name='EAR HOLE A4'),
        _o('top', 'v', 'left', _T2, [((-122.8, -76.2, 52.5), 'FRONT FACE'), ((-121.43, -70.3, 60.3), 'SHORT TROUGH FRONT'),
                                     ((-121.5, 38.6, 72.5), 'L-WALL BACK'), ((-114.9, 66.7, 52.5), 'LONG TROUGH BACK'),
                                     ((-122.8, 106.9, 52.5), 'BACK FACE')], origin_name='EAR HOLE A1'),
        ('htable', 'top', _T2, FB101_HOLES,
         {'at': (242, 268), 'blocks': 2, 'tag_h': 1.8, 'title': 'HOLE TABLE',
          'col_w': (9.0, 14.0, 14.0),
          'size_of': {'A': '%s10.2 THRU' % U, 'B': 'SLOT 14.8 x 20.0 THRU', 'C': 'SLOT 14.8 x 7.1, 17.5 DEEP',
                      'D': 'HEX 8.8 A/F THRU', 'E': 'HEX 13.8 A/F THRU', 'F': 'SLOT 8.0 x 4.2 (C-C)',
                      'G': 'SLOT 4.2 x 4.2, 16.0 DEEP', 'H': 'SLOT 4.7 x 4.84 THRU',
                      'R': 'SLOT GROUP: DETAIL D', 'R7': 'SLOT GROUP: DETAIL E'},
          'sizes': ['(X, Y: FEATURE CENTRE; R: GROUP DATUM = SLOT S2 LEFT EDGE, SLOT V BOTTOM EDGE)',
                    'A: EARS 6.0 THICK, R8.5 CUT IN THE GUSSET ABOVE THE EAR.',
                    'C: AROUND THE HOOK POST: DETAIL F.  D, E: THRU THE TROUGH FLOOR.',
                    'F: AROUND THE 6.0 WIDE TAB: SECTION C-C.  R: 4 SLOTS THRU (R7: 5 SLOTS).',
                    'L-WALL: 3.0 THICK, BOTH LEGS, FOOT R2 (LONG TROUGH SIDE R1.5).']}),
        note('top', (88.0, 60.0, 48.15), 'LONG TROUGH\n226.8 x 26.2,\n4.35 DEEP', 16, 44),
        note('top', (-83.5, -48.4, 48.15), 'SHORT TROUGH\n105.8 x 26.2,\n4.35 DEEP', 55, -42),
        note('top', (119.49, -72.89, 52.5), '4X R11.3', 12, -9),            # skirt corners
        note('top', (-150.57, 82.67, 6.0), '4X R10', -10, 5),               # ear ends
        note('top', (-110.0, 17.0, 54.2), 'POCKET\n6.1 DEEP', -30, -8),
        note('top', (-110.0, -25.4, 60.3), '3X WALL 2.2 WIDE,\nCENTRED ON\nG1, G2, G3', -30, -8),
    ])
# Sheet 3: the top view again (needed for section B-B and details D, E): B-B through the OUT-row C-strap slots (Y 88.9) shows the
# legs and the lug pocket ledges; D and E: the relay seats.
_LEGS = [-40.1 + 18 * k for k in range(8)]
FB101_SHEET3 = dict(
    FB101_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (116.5, 190), 'front': (116.5, 90)},
    section=dict(slot='front', origin=(0, 88.9, 0), label='B-B'),
    dims=[
        _o('front', 'u', 'above', (-122.8, 88.9, 52.5), [((x, 88.9, 72.5), 'WALL') for x in (-94.1, -90.9, -70.1, -66.9, -46.1, -42.9)],
           origin_name='END FACE'),
        _o('front', 'u', 'below', (-122.8, 88.9, 32.0), [((x, 88.9, 6.0), 'LEG') for x in _LEGS]
           + [((x + 3.2, 88.9, 6.0), 'LEG') for x in _LEGS], origin_name='END FACE'),
        _o('front', 'v', 'left', (-122.8, 88.9, 0.0), [((-40.1, 88.9, 6.0), 'LEG'), ((-35.9, 88.9, 10.0), 'LEDGE'),
                                                        ((-35.9, 88.9, 13.7), 'LEDGE')],
           origin_name='EAR BASE'),
        note('front', (-42.31, 88.9, 53.09), '2X R2', 14, 22),              # foot of the two outer walls, outside
        note('front', (78.5, 88.9, 11.85), '14X POCKET 12.8 WIDE\nBETWEEN THE 1.0 LEDGES', 36, 5),
    ],
    details=[
        dict(parent='top', label='D', center=(-11.5, -58.26, 52.5), radius=16.0, scale=2, at=(360, 142),
             ords=[('u', 'below', (-23.04, -72.02, 52.5),
                    [((-18.15, -60.67, 52.5), 'S2'), ((-15.14, -72.02, 52.5), 'V'), ((-9.37, -72.02, 52.5), 'V'),
                     ((-17.47, -50.28, 52.5), 'H'), ((-5.53, -50.28, 52.5), 'H'), ((-4.85, -60.67, 52.5), 'S1'),
                     ((0.04, -60.67, 52.5), 'S1')], {'origin_name': 'S2'}),
                   ('v', 'right', (-23.04, -72.02, 52.5),
                    [((-23.04, -60.67, 52.5), 'S2'), ((-23.04, -52.43, 52.5), 'S2'), ((-15.14, -60.09, 52.5), 'V'),
                     ((-17.47, -50.28, 52.5), 'H'), ((-17.47, -44.5, 52.5), 'H')], {'origin_name': 'V'})],
             tags=[('S2', (-20.6, -56.55, 52.5)), ('V', (-12.26, -66.06, 52.5)), ('H', (-11.5, -47.39, 52.5)),
                   ('S1', (-2.41, -56.55, 52.5))]),
        dict(parent='top', label='E', center=(78.5, -28.62, 52.5), radius=14.5, scale=2, at=(250, 220),
             ords=[('u', 'below', (67.01, -41.17, 52.5),
                    [((71.9, -31.17, 52.5), 'SLOT'), ((74.38, -29.3, 52.5), 'SLOT'), ((75.43, -41.17, 52.5), 'SLOT'),
                     ((80.43, -41.17, 52.5), 'SLOT'), ((82.62, -29.3, 52.5), 'SLOT'), ((85.1, -31.17, 52.5), 'SLOT'),
                     ((89.99, -31.17, 52.5), 'SLOT')], {'origin_name': 'DATUM'}),
                   ('v', 'right', (67.01, -41.17, 52.5),
                    [((75.43, -32.93, 52.5), 'SLOT'), ((67.01, -31.17, 52.5), 'SLOT'), ((74.38, -29.3, 52.5), 'SLOT'),
                     ((74.38, -24.41, 52.5), 'SLOT'), ((67.01, -22.93, 52.5), 'SLOT'), ((74.38, -21.08, 52.5), 'SLOT'),
                     ((74.38, -16.08, 52.5), 'SLOT')], {'origin_name': 'DATUM'})]),
    ])
# Sheet 4 (STEP frame: x = Y, y = -X of sheet 1): the top view again, over section A-A through the JB1 strap station (sheet-1 X 6.5):
# lug saddle, hooks (details F, G) and the slope at the root of the OUT arm (detail J).
FB101_SHEET4 = dict(
    FB101_LAYOUT, notes=[], rotate=[('Z', 0)], hide_views=['right'], view_at={'top': (110, 189), 'front': (110, 85)},
    section=dict(slot='front', origin=(0, -6.5, 0), label='A-A'),
    dims=[
        _o('front', 'u', 'below', (-76.2, -6.5, 32.0), [((-0.8, -6.5, 12.05), 'SADDLE CTR')], origin_name='FRONT FACE'),
        _o('front', 'v', 'left', (-76.2, -6.5, 0.0), [((-0.8, -6.5, 27.85), 'SADDLE CTR')], origin_name='EAR BASE'),
        note('front', (-11.97, -6.5, 16.68), '3X SADDLE R15.8\n(OUTSIDE R18.8)', 62, -22),
        note('front', (103.5, -6.5, 57.7), '14X HOOK\n12.8 WIDE', 22, 13),
    ],
    details=[
        dict(parent='front', label='F', center=(3.0, -6.5, 54.6), radius=6.2, scale=4, min_pg_r=2.5, at=(235, 140),
             dims=[('lin', (-1.1, -6.5, 57.7), (3.2, -6.5, 57.7), 'h', 5, '4.3'),
                   ('lin', (-2.9, -6.5, 52.5), (-1.1, -6.5, 52.5), 'h', -6, '1.8'),
                   ('lin', (3.2, -6.5, 54.5), (7.6, -6.5, 54.5), 'h', -6, '4.4'),
                   ('lin', (7.8, -6.5, 52.5), (7.6, -6.5, 54.5), 'v', 10, '2.0')],
             angs=[((7.6, -6.5, 54.8), (7.6, -6.5, 58.6), (5.17, -6.5, 57.7), {'r': 9, 'text': '40\u00b0'})]),
        dict(parent='front', label='G', center=(102.5, -6.5, 54.6), radius=5.5, scale=4, min_pg_r=2.5, at=(320, 100),
             dims=[('lin', (99.6, -6.5, 54.5), (103.5, -6.5, 54.5), 'h', -6, '3.9'),
                   ('lin', (99.4, -6.5, 52.5), (99.6, -6.5, 54.5), 'v', -14, '2.0')],
             angs=[((99.6, -6.5, 54.8), (99.6, -6.5, 58.6), (102.03, -6.5, 57.7), {'r': 9, 'text': '40\u00b0'})]),
        dict(parent='front', label='J', center=(104.3, -6.5, 37.2), radius=4.6, scale=4, min_pg_r=2.5, at=(235, 62),
             dims=[('lin', (103.5, -6.5, 39.5), (106.9, -6.5, 39.5), 'h', 6, '3.4'),
                   ('lin', (102.6, -6.5, 35.0), (103.5, -6.5, 38.0), 'h', -13, '0.9'),
                   ('lin', (102.6, -6.5, 35.0), (103.5, -6.5, 38.0), 'v', -16, '3.0')]),
    ])
# Sheet 5 (STEP frame): the top view again, over section C-C through two bar hold-down tabs (sheet-1 X 99.5); detail H: the tab.
FB101_SHEET5 = dict(
    FB101_LAYOUT, notes=[], rotate=[('Z', 0)], hide_views=['right'], view_at={'top': (95, 172), 'front': (95, 65)},
    section=dict(slot='front', origin=(0, -99.5, 0), label='C-C'),
    dims=[note('front', (38.4, -99.5, 57.0), '10X TAB 6.0 WIDE:\nDETAIL H', -20, 14.5)],
    details=[
        dict(parent='front', label='H', center=(40.0, -99.5, 47.0), radius=11.5, scale=4, at=(255, 165),
             dims=[('lin', (37.3, -99.5, 57.0), (39.5, -99.5, 57.0), 'h', 12, '2.2'),
                   ('lin', (40.5, -99.5, 54.5), (42.9, -99.5, 54.5), 'h', -12, '2.4'),
                   ('lin', (42.9, -99.5, 48.15), (42.9, -99.5, 54.5), 'v', 18, '6.35'),
                   ('lin', (40.51, -99.5, 36.5), (40.51, -99.5, 48.15), 'v', 14, '11.65'),
                   ('lin', (36.3, -99.5, 36.5), (37.3, -99.5, 36.5), 'h', -9, '1.0')],
             angs=[((42.9, -99.5, 54.8), (42.9, -99.5, 58.6), (41.05, -99.5, 57.0), {'r': 7, 'text': '40\u00b0'})]),
    ])
# Sheet 6 (sheet-1 frame): front face and right end: holes, grooves and saddles in a hole table per view, the ear gusset angle.
# Tables, not ordinates (rule 49): the edges far behind these faces line up with the holes. Each view's 0,0 = the skirt's lower
# left end / the ear base, the same origins as before. The M points sit 3 mm inside the holes, clear of the grooves beside them.
_END_SIZES = {'M': '%s4.0 %s6.0' % (U, DEPTH), 'N': 'GROOVE R1.3 x 13.0', 'S': 'SADDLE 9.7 WIDE'}


def _end_table(view, origin, rows, at, *datums):
    return ('htable', view, origin, rows, {'at': at, 'tag_h': 2.0, 'title': 'HOLE TABLE', 'col_w': (9.0, 16.0, 16.0),
                                           'size_of': _END_SIZES, 'datums': list(datums)})


FB101_SHEET6 = dict(
    FB101_LAYOUT, notes=[], hide_views=['top'], view_at={'front': (125, 190), 'right': (325, 190)},
    dims=[
        _end_table('front', (-122.8, -76.2, 0.0),
                   [('M1', (10.5, -73.2, 43.0), (0, 2.9)), ('M2', (56.5, -73.2, 43.0), (0, 2.9)),
                    ('N1', (-2.5, -76.2, 42.5), (0, 2.9)), ('N2', (69.5, -76.2, 42.5), (0, 2.9))]
                   + [('S%d' % (k + 1), (x, -0.8 if k == 0 else -29.8, 9.05), (0, -4.0)) for k, x in enumerate((6.5, 24.5, 60.5))],
                   (62, 140), 'X FROM THE END FACE, Y FROM THE EAR BASE', 'S: SADDLE CENTRE AND LOWEST POINT, SECTION A-A'),
        ('ang', 'front', (135.0, -44.9, 16.45), (135.0, -44.9, 34.0), (125.5, -44.9, 38.5), {'r': 22, 'text': '23.3\u00b0'}),
        note('front', (130.25, -44.9, 27.5), '4X EAR GUSSET, SAME ANGLE', 22, -6),
        _end_table('right', (122.8, -76.2, 0.0),
                   [('M%d' % (k + 3), (119.8, y, 43.0), (0, 2.9)) for k, y in enumerate((-16.775, 2.35, 47.475))]
                   + [('N%d' % (k + 3), (122.8, y, 42.5), (0, 2.9 if k < 2 else -3.1)) for k, y in enumerate((-29.8, 15.3, 60.5))],
                   (270, 140), 'X FROM THE FRONT FACE, Y FROM THE EAR BASE'),
        note('right', (121.5, 64.0, 42.5), 'INSIDE EACH END,\nIN LINE WITH N3 AND N5:\n2X GROOVE R1.3 x 13.0,\nCENTRE 34.0 UP', -24, 28),
    ])
# Sheet 7: turned -90 (X = y, Y = -x of the STEP): front view = the back face, right view = the left end (pocket wall height).
FB101_SHEET7 = dict(
    FB101_LAYOUT, notes=[], rotate=[('Z', -90)], hide_views=['top'], view_at={'front': (125, 190), 'right': (314, 190)},
    dims=[
        _end_table('front', (-122.8, -106.9, 0.0),
                   [('N6', (-101.5, -106.9, 42.5), (0, 2.9)), ('N7', (104.5, -106.9, 42.5), (0, 2.9))],
                   (62, 140), 'X FROM THE END FACE, Y FROM THE EAR BASE'),
        _end_table('right', (122.8, -106.9, 0.0),
                   [('M6', (119.8, -72.1, 43.0), (0, 2.9)), ('M7', (119.8, -36.1, 43.0), (0, 2.9)),
                    ('N8', (122.8, -85.1, 42.5), (0, 2.9)), ('N9', (122.8, -49.1, 42.5), (0, 2.9))],
                   (270, 140), 'X FROM THE BACK FACE, Y FROM THE EAR BASE'),
        _o('right', 'v', 'right', (122.8, 106.9, 0.0), [((119.95, 72.39, 60.3), 'POCKET WALL TOP')], origin_name='EAR BASE'),
    ])

# Sheet 8 (sheet-1 frame): seen from below, the groove round the skirt's bottom edge and its corner radii (no other sheet shows them).
FB101_SHEET8 = dict(
    FB101_LAYOUT, notes=[], views=['front', 'top', 'right', 'bottom'], hide_views=['top', 'right'],
    view_at={'front': (150, 225), 'bottom': (150, 130)},
    dims=[note('bottom', (116.45, 100.55, 32.0), 'GROOVE, OUTER\nCORNERS 4X R7', 30, 12),
          note('bottom', (114.05, -67.45, 32.0), 'GROOVE, INNER\nCORNERS 4X R3.6', 30, -12),
          note('bottom', (116.8, 15.0, 32.0), 'GROOVE 3.4 WIDE,\n4.45 DEEP', 30, 8)])


def _fb101(p):
    p.update(FB101_LAYOUT)
    _mjf(p)
    p['overall'] = False            # written out below as real sizes
    p['hole_callouts'] = False      # sheet 1 shows overall sizes only: the holes are in the tables of sheets 2, 6, 7; radii on sheets 2-4, 8
    p['dims'] = list(FB101_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=8)]
    p['hide_views'] = ['right']                      # the right view first shows on sheet 6, where it is dimensioned
    p['iso_at'] = (335, 138)                         # 1:2 trimetric, on the display sheet only (Dan 2026-12-17)
    p['view_at'] = {'top': (116.5, 184.2), 'front': (116.5, 100.8)}   # 6 lower than the placer: the ordinate text clears the border
    p['extra_sheets'] = [FB101_SHEET2, FB101_SHEET3, FB101_SHEET4, FB101_SHEET5, FB101_SHEET6, FB101_SHEET7, FB101_SHEET8]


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
    _o('front', 'v', 'left', (6.5, -86.8, 0.0), [((-118.05, -86.8, 35.5), 'RIM')], origin_name='LOW PAD'),
    _o('right', 'u', 'below', (118.05, -86.8, 1.0), [((118.05, 86.8, 1.0), 'WALL')]),
]
FB102_SHEET1 = [
    _o('front', 'v', 'left', (6.5, -86.8, 0.0), [((-118.05, -86.8, 1.0), 'FLOOR')], origin_name='LOW PAD'),
    ('htable', 'front', (-118.05, -86.8, 0.0), FB102_SLOTS,
     {'at': (196, 252), 'blocks': 1, 'title': 'HOLE TABLE',
      'size_of': {'A': 'SLOT 4.1 WIDE, R2.05 BOTTOM', 'B': 'SLOT 6.3 WIDE, R3.15 BOTTOM', 'C': 'SLOT 5.84 WIDE, R2.92 BOTTOM',
                  'D': 'SLOT 6.74 WIDE, R3.37 BOTTOM', 'E': 'SLOT 14.1 WIDE, FLAT BOTTOM', 'F': 'SLOT 7.0 WIDE, FLAT BOTTOM'},
      'sizes': ['SLOTS IN THE FRONT WALL, OPEN TO THE RIM', '(X: CENTRE; Y: BOTTOM R CENTRE,', ' OR BOTTOM FOR E, F)']}),
]
# Sheet 3: section A-A just inside the back wall (Y 80), looking at its 6 lug exit notches and the pads under them (rev M).
FB102_SHEET2 = dict(
    FB102_LAYOUT, gy=26, notes=[], hide_views=['right'],
    section=dict(slot='front', origin=(0, 80.0, 0), label='A-A'),
    dims=[
        note('top', (-116.13, 84.88, 35.5), '4X R6.55 OUTSIDE', 14, 12),
        note('top', (-114.36, -83.11, 35.5), '4X R4.05 INSIDE', -6, -8),
        _o('front', 'u', 'below', (-118.05, 80, 1.0), [((x, 80, 2.32), 'NOTCH') for x in (-11.5, 24.5, 42.5, 60.5, 78.5)]
           + [((6.5, 80, 2.0), 'LOW NOTCH')]),
        _o('front', 'v', 'left', (6.5, 80, 0.0), [((-11.5, 80, 0.32), 'PAD'), ((-118.05, 80, 1.0), 'FLOOR'),
                                                   ((6.5, 80, 8.68), 'LOW R CTR'), ((-11.5, 80, 9.0), 'NOTCH R CTR')],
           origin_name='LOW PAD'),
        lin('front', (115.55, 80, 35.5), (118.05, 80, 35.5), 'h', 'above', '2.5', 1),
        lin('front', (115.55, 80, 3.5), (118.05, 80, 1.0), 'v', 'right', '2.5', 1),
        note('front', (47.22, 80, 4.28), '6X NOTCH\n13.36 WIDE, R6.68', 70, 26),
        note('front', (-17.0, 80, 0.5), '6X PAD 17.4 x 10.7\n(10.7 FROM THE BACK FACE)', -20, -34),
    ])

# Sheet 4 (Dan's review 2026-12-17): the part turned a further 180 deg (net -90 from the STEP; frame: X, Y of sheet 1 negated), so
# section B-B through the front snap tab centres (sheet 1 Y -45.12, here Y +45.12) projects off the top view's cut line like a
# front view and cuts both tabs. Detail C: one tab and its two slots, from the right view. Detail D: the cut tab profile with its
# catch bump, from B-B.
FB102_SHEET3 = dict(
    FB102_LAYOUT, gy=26, notes=[], rotate=[('Z', -90)],
    section=dict(slot='front', origin=(0, 45.12, 0), label='B-B'),
    dims=[
        _o('right', 'u', 'below', (118.05, -86.8, 1.0), [((118.05, -45.12, 24.5), 'TAB'), ((118.05, 45.12, 24.5), 'TAB')]),
        note('right', (119.25, -45.12, 30.0), '4X SNAP TAB, 2 EACH END,\nBOTH ENDS ALIKE', 55, -20),
    ],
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
    p['extra_sheets'] = [dict(FB102_LAYOUT, notes=[], hide_views=['top', 'right'], dims=list(FB102_SHEET1)),
                         FB102_SHEET2, FB102_SHEET3]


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
      'size_of': {'A': 'SLOT 2.6 x 14.0 THRU'}, 'sizes': ['(X, Y: SLOT CENTRE)']}),
    note('top', (-122.64, 91.39, 6.0), '4X R15.75 LIP', 14, 10),
    note('top', (-124.89, 85.12, 37.3), '4X R14.25 WALL', 8, 26),
    note('top', (-112.5, 33.3, 42.3), 'LABELS\nENGRAVED\n0.5 DEEP\n(TEXT PER THE\n3D MODEL)', -14, 14),
]
# Sheet 3 (STEP frame): section A-A at y 104.5 looking +y, inside of the left end (cable notches, GND cable notch, holes, tabs) and the
# wall / lip / deck profile; right view = the back face (from the right end); details B (a snap tab) and C (its profile in A-A).
FB103_SHEET2 = dict(
    FB103_LAYOUT, notes=[], rotate=[('Z', 0)], gy=34,
    view_at={'top': (105, 200), 'front': (105, 95), 'right': (255, 95)},   # the one-strip template: keep the top view inside the frame
    section=dict(slot='front', origin=(0, 104.5, 0), label='A-A'),
    dims=[
        _o('front', 'u', 'below', (-96, 105, 0), [((x, 105, 0), 'NOTCH') for x in (-75.25, -52.25, -29.25, -6.25)]
           + [((11.75, 105, 0), 'NOTCH')] + [((x, 105, 3.5), 'HOLE') for x in (20.75, 56.75)]
           + [((x, 105, 0), 'TAB') for x in (33.75, 69.75)]),
        _o('front', 'v', 'left', (-96, 105, 0), [((20.75, 105, 3.5), 'HOLE'), ((11.75, 105, 20.0), 'R CTR'),
                                                  ((-75.25, 105, 22.5), 'NOTCH R CTR'), ((-89.5, 105, 39.8), 'DECK')]),
        lin('front', (92.0, 105, 30.0), (94.5, 105, 30.0), 'h', 'above', '2.5', 1),
        lin('front', (80.0, 105, 39.8), (89.5, 105, 42.3), 'v', 'right', '2.5', 1),
        note('front', (-80.75, 105, 28.0), '6X NOTCH\n15.6 WIDE, R7.8', 2, 32),
        note('front', (15.29, 105, 23.5), 'NOTCH\n10.0 WIDE, R5.0', -6, 20),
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
        # C: its profile in A-A: 4.0 thick at the lip, R1.2 bump inside at z 3.0
        dict(parent='front', label='C', center=(93.0, 104.5, 4.5), radius=5.5, scale=4, min_pg_r=2.5, at=(265, 60),   # right of section A-A, under the right view: caption clears the title block, leader crosses nothing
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


# ---------------------------------------------------------------------------------------------------------------- FB-105
# LOGIC box base, turned 90 deg about Z like FB-101 (frame: X = -y, Y = x of the STEP); sheet 3 turned -90 (X, Y of sheet 1 negated),
# sheet 4 the STEP frame (x = Y, y = -X of sheet 1). Z 0 = the foot underside (the mounting face). Values from the rev 8 STEP B-rep
# (sec105 / prof105 / loop105 / cyl105 scratch sections, 2026-12-18); the model is unchanged since W. Sheet-1 frame:
#   body X +-91.8, Y +-46.075 (92.15 wide), z 38.5 - 60.5; plan corners R11.3 (centres X +-80.5, Y +-34.775). Underside: a 3.4 wide,
#   4.45 deep groove all round inside the 4.3 outer wall (the belly pan rim seat), the inner block's face at X +-84.1 / Y +-38.375.
#   4 feet 6.0 thick, R10 ends with a 2.0 x 45 deg top edge, hole dia 10.2 THRU at X +-60.5, Y +-66.775; legs 24.0 wide at z 0
#   (X +-48.5 .. +-72.5) tapering to 17.38 at z 38.5 (X +-51.81 .. +-69.19); ear gussets 19.1 deg off vertical (Y 58.28 at z 19.02 to
#   48.78 at z 46.5).
#   21 mini fuse sockets (BUS1 10 at X -25.35 + 9.35k, centre Y -31.275; BUS2 11 at X -34.7 + 9.35k, centre Y -2.275): two blade slots
#   1.6 x 4.84 (X x Y) 8.1 apart in Y through a 1.0 top skin (z 59.5 - 60.5); cavity 4.7 wide to z 41.15, 5.2 to the block bottom z 38.5,
#   7.35 wide between 2.0 stubs down to z 35.0.
#   10 micro relay seats (X -59.1 + 30k; rows Y 9.675 and 28.175; datum = the lower-left corner of the lower 5.2 x 1.2 blade hole),
#   blade holes through a 3.2 skin (z 57.3 - 60.5): 5.2 x 1.2 + release notch 1.6 x 2.0 (twice), 6.8 x 1.2 + notch 2.49 x 2.59 (twice),
#   the centre 6.85 x 1.2 hole (17.0 deep) at 8 seats (not R2, R8); cavity 11.7 wide (Y) z 44.8 - 57.3, 13.6 below to z 38.5.
#   spine wall 3.0 (Y -18.275 .. -15.275), z 4.6 - 38.5, X -50.6 .. 80.0: 9 pass slots 5.6 wide z 10.0 - 20.6 (R2.8 ends) at the BUS1
#   fuse columns X -16.0 .. 58.8, one dia 5.6 at X -25.35 (centre z 17.8), 2 feed passes dia 6.6 at X -42.5 and 71.9 (centre z 13.0).
#   end faces: 4X dia 4.0, 6.0 deep at Y +-9.39, z 51.0; 4X catch groove R1.3 x 13.0 (Y +-15.89 .. +-28.89, centre z 50.5).
#   inside both side walls: 4X catch groove R1.3 x 13.0 at X -39.0 .. -26.0 and 21.0 .. 34.0, centre z 40.5 (in the pan rim seat).
# Dan 2026-12-17 (FB-101 review), as for FB-101 / 102 / 103: display sheet first; ordinates from each view's bottom-left with named
# lines; hole tables for the patterns; sections project off their cut line; busy part: the critical features dimensioned well
# (fuse socket and relay seat patterns and blade holes, the pan rim seat and catch grooves, insert holes, feet), the rest by the model.
FB105_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_O5 = (-91.8, -66.775, 60.5)                                   # sheet 2 0,0: left end face (X), front ear holes (Y)
_BUS1 = [-25.35 + 9.35 * k for k in range(10)]
_BUS2 = [-34.7 + 9.35 * k for k in range(11)]
_RX = [-59.1 + 30.0 * k for k in range(5)]
_RY = (9.675, 28.175)
FB105_HOLES = (
    [('A1', (-60.5, -66.775, 6.0), (-7.5, 0)), ('A2', (60.5, -66.775, 6.0), (7.5, 0)), ('A3', (60.5, 66.775, 6.0), (7.5, 0)),
     ('A4', (-60.5, 66.775, 6.0), (-7.5, 0))]
    + [('S%d' % (k + 1), (x, -31.275, 60.5), (0, -4.6)) for k, x in enumerate(_BUS1)]
    + [('S%d' % (k + 11), (x, -2.275, 60.5), (0, -5.4)) for k, x in enumerate(_BUS2)]
    + [('R%d' % (r * 5 + k + 1), (x, y, 60.5), (-2.6, 0.6)) for r, y in enumerate(_RY) for k, x in enumerate(_RX)])
FB105_DISPLAY = [
    _o('front', 'u', 'below', (-91.8, -46.075, 38.5), [((91.8, -46.075, 38.5), 'END FACE')], origin_name='END FACE'),
    _o('front', 'v', 'left', (-72.5, -44.4, 0.0), [((-91.8, -46.075, 38.5), 'BODY'), ((-91.8, -46.075, 60.5), 'TOP')],
       origin_name='FOOT'),
    _o('right', 'u', 'below', (91.8, -76.775, 0.0), [((91.8, -46.075, 38.5), 'FRONT FACE'), ((91.8, 46.075, 38.5), 'BACK FACE'),
                                                      ((91.8, 76.775, 0.0), 'EAR')], origin_name='EAR'),
]
# Sheet 2: the top view: hole table (feet, fuse sockets, relay seats), the faces from the ear holes; details B (S15 and S16 blade
# slots) and C (a relay seat's blade holes, ordinates from its datum).
_C0 = (60.9, 9.675)                                          # relay seat R5 datum (a seat with the centre hole)


def _c(dx, dy):
    return (_C0[0] + dx, _C0[1] + dy, 60.5)


FB105_SHEET2 = dict(
    FB105_LAYOUT, notes=[], hide_views=['front', 'right'], view_at={'top': (100, 175)},
    dims=[
        _o('top', 'v', 'left', (-60.5, -66.775, 6.0), [((-80.5, -46.075, 60.5), 'FRONT FACE'), ((-80.5, 46.075, 60.5), 'BACK FACE')],
           origin_name='EAR HOLES'),
        note('top', (88.49, -42.765, 60.5), '4X R11.3', 8, -8),
        ('htable', 'top', _O5, FB105_HOLES,
         {'at': (190, 268), 'blocks': 3, 'tag_h': 1.6, 'title': 'HOLE TABLE',
          'datums': ['X: FROM THE LEFT END FACE; Y: FROM EAR HOLES A1, A2'],
          'col_w': (9.0, 14.0, 14.0),
          'size_of': {'A': '%s10.2 THRU' % U, 'S': '2X 1.6 x 4.84 THRU', 'R': 'HOLE GROUP: DETAIL C'},
          'sizes': ['A: FEET 6.0 THICK.  S: SLOT PAIR (X, Y: CENTRE), SLOTS 8.1 APART',
                    '   THRU THE 1.0 TOP SKIN: DETAIL B; CAVITY: SECTION A-A.',
                    'R: HOLE GROUP (X, Y: LOWER-LEFT CORNER OF THE LOWER 5.2 x 1.2',
                    '   HOLE); NO CENTRE HOLE AT R2, R8.']}),
    ],
    details=[
        dict(parent='top', label='B', center=(7.375, -2.275, 60.5), radius=9.0, scale=4, min_pg_r=3.5, at=(103.7, 85), lab_off=(2.0, -9.2),
             dims=[('lin', (1.9, 4.195, 60.5), (3.5, 4.195, 60.5), 'h', 5, '1.6'),
                   ('lin', (3.5, -8.745, 60.5), (3.5, -3.905, 60.5), 'v', 5, '4.84'),
                   ('lin', (1.9, -6.325, 60.5), (1.9, 1.775, 60.5), 'v', -6, '8.1')]),
        dict(parent='top', label='C', center=_c(9.85, 6.1), radius=12.5, scale=3, at=(355, 160), lab_off=(8, -8),
             ords=[('u', 'below', _c(0, 0),
                    [(_c(1.8, 1.2), 'NOTCH'), (_c(3.4, 1.2), 'NOTCH'), (_c(5.2, 0), 'HOLE'), (_c(6.85, 4.5), 'HOLE'),
                     (_c(8.0, 1.7), 'HOLE'), (_c(9.2, 1.7), 'HOLE'), (_c(11.69, 3.8), 'NOTCH'), (_c(16.0, 1.7), 'HOLE'),
                     (_c(17.2, 1.7), 'HOLE'), (_c(19.69, 3.8), 'NOTCH')], {'origin_name': 'DATUM'}),
                   ('v', 'right', _c(0, 0),
                    [(_c(5.2, 1.2), 'HOLE'), (_c(8.0, 1.7), 'HOLE'), (_c(3.4, 3.2), 'NOTCH'), (_c(11.69, 3.8), 'NOTCH'),
                     (_c(6.85, 4.5), 'HOLE'), (_c(6.85, 5.7), 'HOLE'), (_c(19.69, 6.39), 'NOTCH'), (_c(17.2, 8.5), 'HOLE'),
                     (_c(5.2, 9.0), 'HOLE'), (_c(5.2, 10.2), 'HOLE'), (_c(3.4, 12.2), 'NOTCH')], {'origin_name': 'DATUM'})]),
    ])
# Sheet 3 (turned -90: X, Y of sheet 1 negated): the top view again, over section A-A through the BUS2 back blade row (sheet-1
# Y 1.775), looking at the spine: fuse socket cavities (detail D) and the spine passes.
_Y3 = -1.775
FB105_SHEET3 = dict(
    FB105_LAYOUT, notes=[], rotate=[('Z', -90)], hide_views=['right'], view_at={'top': (110, 192), 'front': (110, 95)},
    section=dict(slot='front', origin=(0, _Y3, 0), label='A-A'),
    dims=[
        _o('front', 'u', 'below', (-91.8, _Y3, 38.5), [((-x, _Y3, 10.0), 'SLOT') for x in _BUS1[1:]]
           + [((25.35, _Y3, 15.0), 'HOLE %s5.6 THRU' % U), ((42.5, _Y3, 9.7), 'HOLE %s6.6 THRU' % U),
              ((-71.9, _Y3, 9.7), 'HOLE %s6.6 THRU' % U)], origin_name='END FACE'),
        _o('front', 'v', 'left', (-72.5, 44.4, 0.0), [((-80.0, _Y3, 4.6), 'SPINE'), ((-58.8, _Y3, 10.0), 'SLOT'),
                                                       ((-58.8, _Y3, 20.6), 'SLOT'), ((-71.9, _Y3, 13.0), '%s6.6 CTR' % U),
                                                       ((25.35, _Y3, 17.8), '%s5.6 CTR' % U)], origin_name='FOOT'),
        note('front', (-58.8, _Y3, 20.6), '9X SLOT 5.6 WIDE,\nR2.8 ENDS, THRU\nTHE 3.0 SPINE', -5, 40),
    ],
    details=[
        dict(parent='front', label='D', center=(-2.7, _Y3, 48.0), radius=13.5, scale=3, at=(330, 150), lab_off=(0, 11.5),
             dims=[('lin', (-3.5, _Y3, 60.5), (-1.9, _Y3, 60.5), 'h', 4, '1.6'),
                   ('lin', (-5.05, _Y3, 59.5), (-0.35, _Y3, 59.5), 'h', 15, '4.7'),
                   ('lin', (-5.3, _Y3, 38.5), (-0.1, _Y3, 38.5), 'h', 4, '5.2'),
                   ('lin', (-6.38, _Y3, 35.0), (0.97, _Y3, 35.0), 'h', 4, '7.35'),
                   ('lin', (-0.35, _Y3, 59.5), (-0.35, _Y3, 60.5), 'v', 4, '1.0'),
                   ('lin', (-5.05, _Y3, 41.15), (-5.05, _Y3, 60.5), 'v', -6, '19.35'),
                   ('lin', (-5.3, _Y3, 38.5), (-5.3, _Y3, 60.5), 'v', -14, '22.0'),
                   ('lin', (0.97, _Y3, 35.0), (0.97, _Y3, 38.5), 'v', 28, '3.5')]),
    ])
# Sheet 4 (the STEP frame: x = sheet-1 Y, y = -sheet-1 X): the top view again, over section C-C across the box at sheet-1 X 31.2
# (fuse sockets S8 / S19, relay seat R4, the spine, the side walls); details E (the pan rim seat and catch groove) and F (relay seat).
_Y4 = -31.2
FB105_SHEET4 = dict(
    FB105_LAYOUT, notes=[], rotate=[('Z', 0)], hide_views=['right'], view_at={'top': (95, 192), 'front': (95, 95)},
    section=dict(slot='front', origin=(0, _Y4, 0), label='C-C'),
    dims=[
        _o('front', 'u', 'below', (-46.075, _Y4, 38.5), [((-18.275, _Y4, 4.6), 'SPINE'), ((-15.275, _Y4, 4.6), 'SPINE')],
           origin_name='FRONT FACE'),
        _o('front', 'v', 'left', (-76.775, 60.5, 0.0), [((-18.275, _Y4, 4.6), 'SPINE')], origin_name='FOOT'),
        note('front', (42.69, _Y4, 41.42), '4X GROOVE R1.3 x 13.0 IN THE SIDE WALLS, CENTRE 2.0\n'
             'ABOVE THE UNDERSIDE, 59.3 AND 119.3 FROM THE LEFT END: DETAIL E', 30, -12),
        note('front', (-40.0, _Y4, 42.95), 'RECESS\n3.4 x 4.45, ALL\nROUND: DETAIL E', -12, 25),
    ],
    details=[
        dict(parent='front', label='E', center=(42.6, _Y4, 41.0), radius=5.5, scale=4, min_pg_r=2.5, at=(390, 135), lab_off=(3, 7),
             dims=[('lin', (38.375, _Y4, 38.5), (41.77, _Y4, 38.5), 'h', -5, '3.4'),
                   ('lin', (41.77, _Y4, 38.5), (46.075, _Y4, 38.5), 'h', -5, '4.3'),
                   ('lin', (38.375, _Y4, 38.5), (38.375, _Y4, 42.95), 'v', 4, '4.45')]),
        dict(parent='front', label='F', center=(14.5, _Y4, 50.0), radius=12.5, scale=3, at=(300, 215), lab_off=(0, 10),
             dims=[('lin', (9.675, _Y4, 57.3), (9.675, _Y4, 60.5), 'v', -4, '3.2'),
                   ('lin', (15.375, _Y4, 43.5), (15.375, _Y4, 60.5), 'v', 4, '17.0'),
                   ('lin', (8.93, _Y4, 44.8), (20.625, _Y4, 44.8), 'h', -4, '11.7'),
                   ('lin', (7.68, _Y4, 38.5), (21.27, _Y4, 38.5), 'h', -10, '13.6'),
                   ('lin', (7.68, _Y4, 38.5), (7.68, _Y4, 44.8), 'v', -5, '6.3')]),
    ])
# Sheet 5 (sheet-1 frame): front face and right end: legs and feet, end face holes and catch grooves, the ear gusset angle.
FB105_SHEET5 = dict(
    FB105_LAYOUT, notes=[], hide_views=['top'], view_at={'front': (115, 185), 'right': (275, 185)},
    dims=[
        _o('front', 'u', 'below', (-91.8, -46.075, 38.5), [((-72.5, -44.4, 0.0), 'LEG'), ((-69.19, -44.4, 38.5), 'LEG'),
                                                          ((-51.81, -44.4, 38.5), 'LEG'), ((-48.5, -44.4, 0.0), 'LEG')],
           origin_name='END FACE'),
        _o('front', 'v', 'left', (-72.5, -44.4, 0.0), [((-60.5, -76.775, 6.0), 'FOOT')], origin_name='FOOT'),
        note('front', (-70.85, -44.4, 19.25), '4X LEG, ALIKE', -30, 3),
        _o('right', 'u', 'above', (91.8, -46.075, 60.5), [((91.8, y, 51.0), 'HOLE') for y in (-9.39, 9.39)]
           + [((91.8, y, 51.8), 'GROOVE') for y in (-22.39, 22.39)], origin_name='FRONT FACE'),
        note('right', (91.8, -8.0, 52.4), '4X %s4.0 %s6.0, 2 EACH END,\nCENTRE 51.0 ABOVE THE FOOT' % (U, DEPTH), -40, 22),
        note('right', (91.8, 28.89, 50.5), '4X GROOVE R1.3 x 13.0 LONG,\n2 EACH END, CENTRE 50.5\nABOVE THE FOOT', 20, 22),
        note('right', (60.5, 76.775, 5.0), '4X FOOT END R10.0,\n2.0 x 45%s TOP EDGE' % '\u00b0', 22, -20),
        ('ang', 'right', (60.5, 58.28, 19.02), (60.5, 58.28, 40.0), (60.5, 48.78, 46.5), {'r': 9, 'text': '19.1\u00b0'}),
        note('right', (60.5, -53.53, 32.76), '4X GUSSET, SAME ANGLE', -30, 8),
    ])


def _fb105(p):
    p.update(FB105_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0        # holes in the sheet 2 hole table
    p['dims'] = list(FB105_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=5)]
    p['iso_at'] = (330, 160)                         # 1:2 trimetric, on the display sheet only, clear of the rev log
    p['extra_sheets'] = [FB105_SHEET2, FB105_SHEET3, FB105_SHEET4, FB105_SHEET5]


# ---------------------------------------------------------------------------------------------------------------- FB-106
# LOGIC box belly pan, turned 90 deg about Z like FB-105 (frame: X = -y, Y = x of the STEP); sheet 3 the STEP frame (x = Y, y = -X of
# sheet 1); sheet 4 turned -90 (X, Y of sheet 1 negated). Z 0 = the pan bottom. Values from the rev 8 STEP B-rep (feat106 / cyl106 /
# prof106 / sec106 scratch sections, 2026-12-18; rev M: two wire exit notches moved 1.0 since the models folder revE). Sheet-1 frame:
#   walls 2.5: X +-87.05 (ends), Y +-41.32 (sides; catch bumps to +-42.52); floor z 0 - 2.5; rim z 41.0; plan corners R6.55 outside /
#   R4.05 inside (centres X +-80.5, Y +-34.77).
#   wire end (X +87.05), 3 wire exit notches open to the rim: N1 R5.22 (centre Y -35.33, z 7.72; runs through the corner into the front
#   wall from X 81.8, z 5.63) with the N2 lobe R4.1 (centre Y -29.07, z 11.5; floor z 7.4; edge Y -24.98, rev M); N3 / N4 one notch
#   Y -3.69 .. 22.35, R5.46 (1.77, 7.96) and R7.58 (14.77, 10.08); N5 R5.94 (33.27, 8.44) from Y 27.33 into the back corner.
#   plain end (X -87.05): one U-notch Y -8.57 .. -0.38, R4.1 bottom (centre z 11.5) (rev M).
#   4 snap tabs, 2 each side, 12.0 wide between 1.2 slots (X -39.7 .. -25.3 and 20.3 .. 34.7) from z 30.0; catch bump R1.2 x 11.0 outside,
#   centre z 39.0. Back wall: 5 relay pin reliefs 6.4 x 1.7 deep at the rim (X -59.7 + 30k).
#   floor walls 2.0 thick: 2 at Y 6.22 .. 8.22 and 23.84 .. 25.84, 11.8 high, R2.0 roots, X -61.5 to the wire end wall; 1 at
#   Y -32.77 .. -30.77, 14.0 high, no roots, X -34.5 .. 67.0.
# Dan 2026-12-17, as for FB-102 (the POWER box pan): display sheet first; ordinates from each view's bottom-left with named lines; a
# hole table for the wire end notches; sections project off their cut line; snap tabs get a detail and a sectioned profile.
FB106_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
FB106_DISPLAY = [
    _o('front', 'u', 'below', (-87.05, -41.32, 0.0), [((87.05, -41.32, 0.0), 'END A')], origin_name='END B'),
    _o('front', 'v', 'left', (-87.05, -41.32, 0.0), [((-87.05, -41.32, 41.0), 'RIM')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (87.05, -41.32, 0.0), [((87.05, 41.32, 0.0), 'BACK FACE')], origin_name='FRONT FACE'),
]
# Sheet 2 (sheet-1 frame, 1:1): the front wall (snap tabs, detail C) and the wire end (exit notches in a hole table; rev M lobe).
_W = 87.05
FB106_NOTCHES = [('N1', (_W, -35.33, 7.72), (0, 0)), ('N2', (_W, -29.07, 11.5), (0, 0)), ('N3', (_W, 1.77, 7.96), (0, 0)),
                 ('N4', (_W, 14.77, 10.08), (0, 0)), ('N5', (_W, 33.27, 8.44), (0, 0))]
FB106_SHEET2 = dict(
    FB106_LAYOUT, notes=[], scale=1, hide_views=['top'], view_at={'front': (120, 185), 'right': (315, 185)},
    dims=[
        _o('front', 'u', 'above', (-87.05, -41.32, 41.0), [((-32.5, -41.32, 41.0), 'TAB'), ((27.5, -41.32, 41.0), 'TAB'),
                                                           ((81.8, -41.32, 41.0), 'NOTCH N1')], origin_name='END FACE'),
        note('front', (33.5, -41.32, 35.0), '4X SNAP TAB, 2 EACH SIDE,\nBOTH SIDES ALIKE: DETAIL C;\nBUMP: DETAIL D', 30, -50),
        _o('right', 'u', 'above', (_W, -41.32, 41.0), [((_W, -24.98, 41.0), 'NOTCH'), ((_W, -3.69, 41.0), 'NOTCH'),
                                                       ((_W, 22.35, 41.0), 'NOTCH'), ((_W, 27.33, 41.0), 'NOTCH')],
           origin_name='FRONT FACE'),
        ('htable', 'right', (_W, -41.32, 0.0), FB106_NOTCHES,
         {'at': (260, 125), 'blocks': 1, 'title': 'HOLE TABLE',
          'datums': ['X: FROM THE FRONT FACE; Y: FROM THE BOTTOM'],
          'size_of': {'N1': 'NOTCH R5.22, INTO THE FRONT WALL', 'N2': 'NOTCH R4.1', 'N3': 'NOTCH R5.46',
                      'N4': 'NOTCH R7.58', 'N5': 'NOTCH R5.94'},
          'sizes': ['NOTCHES IN END A, OPEN TO THE RIM', '(X, Y: R CENTRE)']}),
    ],
    details=[
        dict(parent='front', label='C', center=(-32.5, -41.32, 35.5), radius=9.0, scale=2, at=(88, 118),
             dims=[('lin', (-38.5, -41.32, 30.0), (-26.5, -41.32, 30.0), 'h', -5, '12.0'),
                   ('lin', (-39.7, -41.32, 30.0), (-38.5, -41.32, 30.0), 'h', -11, '1.2'),
                   ('lin', (-39.7, -41.32, 30.0), (-39.7, -41.32, 41.0), 'v', -5, '11.0')]),
    ])
# Sheet 3 (the STEP frame: x = sheet-1 Y, y = -sheet-1 X; 1:2): the top view over section B-B across the pan at sheet-1 X 27.5
# (all three floor walls and the snap tab pair at sheet-1 X 27.5); detail D: the tab profile and its catch bump.
_Y6 = -27.5                        # clear of the floor wall ends, so the cut line labels clear their ordinates
FB106_SHEET3 = dict(
    FB106_LAYOUT, notes=[], rotate=[('Z', 0)], hide_views=['right'], view_at={'top': (110, 185), 'front': (110, 95)},
    section=dict(slot='front', origin=(0, _Y6, 0), label='B-B'),
    dims=[
        _o('top', 'v', 'left', (-41.32, -87.05, 41.0), [((-32.77, -67.0, 14.0), 'WALL'), ((-32.77, 34.5, 14.0), 'WALL')],
           origin_name='END A'),
        _o('top', 'v', 'right', (41.32, -87.05, 41.0), [((25.84, 61.5, 11.8), '2X WALL')], origin_name='END A'),
        note('top', (39.40, 85.13, 41.0), '4X R6.55 OUTSIDE', 14, 10),
        note('top', (-37.63, 83.36, 41.0), '4X R4.05 INSIDE', -14, 10),
        _o('front', 'u', 'above', (-41.32, _Y6, 41.0), [((x, _Y6, 14.0), 'WALL') for x in (-32.77, -30.77)]
           + [((x, _Y6, 11.8), 'WALL') for x in (6.22, 8.22, 23.84, 25.84)], origin_name='FRONT FACE'),
        _o('front', 'v', 'left', (-41.32, _Y6, 0.0), [((-38.82, _Y6, 2.5), 'FLOOR'), ((-32.77, _Y6, 14.0), 'WALL')],
           origin_name='BOTTOM'),
        _o('front', 'v', 'right', (41.32, _Y6, 0.0), [((25.84, _Y6, 11.8), 'WALLS')], origin_name='BOTTOM'),
        note('front', (5.63, _Y6, 3.09), '4X R2.0 ROOT', 60, -12),
    ],
    details=[
        dict(parent='front', label='D', center=(-41.5, _Y6, 38.0), radius=5.0, scale=4, min_pg_r=2.5, at=(35, 140),
             dims=[('lin', (-41.32, _Y6, 41.0), (-38.82, _Y6, 41.0), 'h', 4, '2.5'),
                   ('lin', (-42.52, _Y6, 39.0), (-41.32, _Y6, 39.0), 'h', 24, '1.2'),
                   ('lin', (-42.52, _Y6, 39.0), (-41.32, _Y6, 41.0), 'v', -12, '2.0')]),
    ])
# Sheet 4 (turned -90: X, Y of sheet 1 negated; 1:1): front view = the back wall from outside (relay pin reliefs), right view = the
# plain end (U-notch, rev M).
FB106_SHEET4 = dict(
    FB106_LAYOUT, notes=[], rotate=[('Z', -90)], scale=1, hide_views=['top'], view_at={'front': (120, 185), 'right': (330, 185)},
    dims=[
        _o('front', 'u', 'above', (-87.05, -41.32, 41.0), [((x, -41.32, 41.0), 'RELIEF') for x in (-66.7, -36.7, -6.7, 23.3, 53.3)],
           origin_name='END A'),
        note('front', (56.5, -41.32, 39.3), '5X RELIEF 6.4 WIDE\nx 1.7 DEEP AT THE RIM', 20, 25),
        _o('right', 'u', 'above', (_W, -41.32, 41.0), [((_W, 0.38, 41.0), 'NOTCH'), ((_W, 8.57, 41.0), 'NOTCH')],
           origin_name='BACK FACE'),
        note('right', (_W, 4.475, 7.4), 'U-NOTCH R4.1 BOTTOM,\nCENTRE 11.5 ABOVE\nTHE BOTTOM', 25, -22),
    ])


def _fb106(p):
    p.update(FB106_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB106_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=4)]
    p['iso_at'] = (330, 160)                         # 1:2 trimetric, on the display sheet only
    p['extra_sheets'] = [FB106_SHEET2, FB106_SHEET3, FB106_SHEET4]


# ---------------------------------------------------------------------------------------------------------------- FB-107
# LOGIC box cover, turned 90 deg about Z like FB-106 (frame: X = -y, Y = x of the STEP); every sheet in that frame. Z 0 = the lip
# underside. Values from the rev 8 STEP B-rep (feat107 / cyl107 scratch, 2026-12-19; rev N: the vacant BUS2-12 seat label etched SPARE,
# was SP, E3 a). Sheet-1 frame:
#   lip X +-96.25 / Y +-50.525, z 0 - 6.0; wall skin X +-94.75 / Y +-49.02 up to z 37.4, R5 round to the top z 42.4; inside X +-92.25 /
#   Y +-46.52; deck z 39.9 - 42.4 (R2.5 inside edge). Plan corners (centres X +-80.5, Y +-34.77): lip R15.75, wall R14.25, inside R11.75.
#   12 side ribs 3.0 wide (centres X -74.5, -49.5, -19.5, 10.5, 40.5, 70.5 on both sides), 1 rib each end (Y -18.27 .. -15.27), face
#   flush with the lip, z 6.0 - 36.9. 4 snap tabs, 2 each end, 12.0 wide between 1.2 slots (Y +-15.19 .. +-29.59), z 0 - 11.0; catch bump
#   R1.2 x 11.0 inside, centre z 3.0. 4 holes 3.4 THRU the end lips at Y +-9.39, z 3.5. 14 vent slots 2.6 x 14.0 THRU the deck, rows
#   Y -16.77 and 24.02, X -47.5 + 18k. Labels engraved 0.5 deep.
# Dan 2026-12-17, as for FB-103 (the POWER box cover): display sheet first; ordinates from each view's bottom-left with named lines; the
# vent slots in a hole table (with a SIZE column, Dan 2026-12-19); a section through the snap tabs, with a detail of a tab and
# of its profile.
FB107_LAYOUT = dict(rotate=[('Z', 90)], scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_RIB7 = (-74.5, -49.5, -19.5, 10.5, 40.5, 70.5)
_SLOT7 = [(-47.5 + 18 * k) for k in range(7)]
FB107_SLOTS = ([('A%d' % (k + 1), (x, -16.77, 42.4)) for k, x in enumerate(_SLOT7)]
               + [('A%d' % (k + 8), (x, 24.02, 42.4)) for k, x in enumerate(_SLOT7)])
_SPARE = (-25.35, -2.3, 42.4)                               # the BUS2-12 SPARE label (rev N)
FB107_DISPLAY = [
    _o('front', 'u', 'below', (-96.25, -50.525, 0.0), [((96.25, -50.525, 0.0), 'LIP')], origin_name='LIP'),
    _o('front', 'v', 'left', (-96.25, -50.525, 0.0), [((-89.75, -50.525, 42.4), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (96.25, -50.525, 0.0), [((96.25, 50.525, 0.0), 'LIP')], origin_name='LIP'),
]
# Sheets 2-4 (1:1, one standard view each, for room): the top view (vent slot hole table, plan corners, labels), the front (ribs),
# the right end (wall, end rib, snap tabs, holes; detail B: a tab). Sheet 5: section A-A along the cover through the right vent slot
# row (Y 24.02), cutting both snap tabs of that side, under the top view that carries the cut line; details C (tab profile and catch
# bump) and D (deck and wall at the top edge).
FB107_SHEET2 = dict(
    FB107_LAYOUT, notes=[], scale=1, hide_views=['front', 'right'], view_at={'top': (125, 165)},
    dims=[
        ('htable', 'top', (-96.25, -50.525, 42.4), FB107_SLOTS,
         {'at': (295, 262), 'blocks': 1, 'tag_off': (0.0, 3.2), 'title': 'HOLE TABLE',
          'size_of': {'A': 'SLOT 2.6 x 14.0 THRU'},
          'sizes': ['(X, Y: SLOT CENTRE)'], 'datums': ['X: FROM THE LEFT LIP FACE;', 'Y: FROM THE FRONT LIP FACE']}),
        note('top', (91.64, -45.91, 6.0), '4X R15.75 LIP', 10, -16),
        note('top', (90.58, 44.85, 37.4), '4X R14.25 WALL', 10, 14),
        # leader up through the gap between slots A8 and A9 (X -38.5), clear of the label texts
        note('top', (_SPARE[0], 3.0, 42.4), 'LABELS ENGRAVED\n0.5 DEEP; TEXT\nPER THE 3D MODEL', -37.5, 60),
    ])
FB107_SHEET3 = dict(
    FB107_LAYOUT, notes=[], scale=1, hide_views=['top', 'right'], view_at={'front': (135, 175)},
    dims=[
        _o('front', 'u', 'below', (-96.25, -50.525, 0.0), [((-94.75, -50.525, 6.0), 'WALL'), ((94.75, -50.525, 6.0), 'WALL')]
           + [((x, -50.525, 6.0), 'RIB') for x in _RIB7], origin_name='LIP'),
        _o('front', 'v', 'left', (-96.25, -50.525, 0.0), [((-96.25, -50.525, 6.0), 'LIP'), ((-96.25, -50.525, 36.9), 'RIB')],
           origin_name='BOTTOM'),
        note('front', (40.5, -50.525, 30.0), '12X RIB 3.0 WIDE, 6 EACH SIDE AT\nTHE SAME X, FACE FLUSH WITH THE LIP', 12, 32),
        note('front', (-92.29, -50.525, 40.94), 'R5.0 OUTSIDE EDGE, ALL ROUND', 10, 18),
    ])
FB107_SHEET4 = dict(
    FB107_LAYOUT, notes=[], scale=1, hide_views=['top', 'front'], view_at={'right': (150, 180)},
    dims=[
        _o('right', 'u', 'below', (96.25, -50.525, 0.0), [((96.25, -49.02, 6.0), 'WALL'), ((96.25, 49.02, 6.0), 'WALL')]
           + [((96.25, -16.77, 6.0), 'RIB')] + [((96.25, y, 0.0), 'TAB') for y in (-22.39, 22.39)]
           + [((96.25, y, 3.5), 'HOLE') for y in (-9.39, 9.39)], origin_name='LIP'),
        note('right', (96.25, 9.39, 5.2), '4X %s3.4 THRU, 2 EACH END,\nCENTRE 3.5 ABOVE THE BOTTOM' % U, 3, 50),
        note('right', (96.25, 28.39, 9.0), '4X SNAP TAB, 2 EACH END,\nBOTH ENDS ALIKE: DETAIL B;\nBUMP: DETAIL C', 60, 0),
        note('right', (96.25, -16.77, 30.0), '2X END RIB 3.0 WIDE,\nONE EACH END', -20, 25),
    ],
    details=[
        dict(parent='right', label='B', center=(96.25, 22.39, 5.5), radius=9.0, scale=2, at=(330, 110),
             dims=[('lin', (96.25, 16.39, 11.0), (96.25, 28.39, 11.0), 'h', 5, '12.0'),
                   ('lin', (96.25, 15.19, 11.0), (96.25, 16.39, 11.0), 'h', 11, '1.2'),
                   ('lin', (96.25, 15.19, 0.0), (96.25, 15.19, 11.0), 'v', -5, '11.0')]),
    ])
_Y7 = 24.02
FB107_SHEET5 = dict(
    FB107_LAYOUT, notes=['INSIDE PLAN CORNERS (UNDER THE DECK): 4X R11.75.'], scale=1, hide_views=['right'],
    view_at={'top': (172, 200), 'front': (172, 100)},
    section=dict(slot='front', origin=(0, _Y7, 0), label='A-A'),
    dims=[
        note('front', (93.29, _Y7, 40.94), 'R5.0 OUTSIDE', 18, 16),
        note('front', (91.52, _Y7, 39.17), 'R2.5 INSIDE', 22, -12),
    ],
    details=[
        dict(parent='front', label='C', center=(93.5, _Y7, 4.5), radius=5.5, scale=4, min_pg_r=2.5, at=(350, 105),
             dims=[('lin', (92.25, _Y7, 6.0), (96.25, _Y7, 6.0), 'h', 4, '4.0'),
                   ('lin', (91.05, _Y7, 3.0), (92.25, _Y7, 3.0), 'h', 9, '1.2'),
                   ('lin', (91.05, _Y7, 0.0), (91.05, _Y7, 3.0), 'v', -6, '3.0')]),
        dict(parent='front', label='D', center=(-90.0, _Y7, 38.5), radius=6.0, scale=4, min_pg_r=2.5, at=(42, 175),
             dims=[('lin', (-94.75, _Y7, 34.0), (-92.25, _Y7, 34.0), 'h', -5, '2.5'),
                   ('lin', (-86.0, _Y7, 39.9), (-86.0, _Y7, 42.4), 'v', 5, '2.5')]),
    ])


def _fb107(p):
    p.update(FB107_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB107_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=5)]
    p['iso_at'] = (330, 160)                         # 1:2 trimetric, on the display sheet only
    p['extra_sheets'] = [FB107_SHEET2, FB107_SHEET3, FB107_SHEET4, FB107_SHEET5]


# ---------------------------------------------------------------------------------------------------------------- FB-108
# Battery relay box base, the STEP frame as drawn (no turn; X along the box, Y front -46.3 .. back 46.3), except sheet 4 (turned
# -90: X = y, Y = -x). Z 0 = the bottom. Values from the rev 8 STEP B-rep (feat108 / cyl108 scratch sections, 2026-12-21; no model
# change since the models folder revE). Sheet-1 frame:
#   floor z 0 - 4.0, plan X +-92.3, Y +-46.3, corners R10.3 outside / R6.0 inside (centres X +-82.0, Y +-36.0); side walls 4.3 thick
#   (inside faces Y +-42.0) to z 12.0; end walls only at the corners (|Y| 30.0 .. 42.0, inside face X +-88.0): the ends are open
#   between Y +-30.0 above the floor. Ears X +-86.0 .. +-114.0, Y 7.0 .. 35.0 at the root, 11.0 .. 31.0 at the tip, 6.0 thick,
#   2.0 x 45 deg top edge at the tip; ear holes dia 10.2 THRU at (+-106.0, 21.0).
#   deck X -15.5 .. 84.5, Y -6.0 .. 39.0, top z 10.0, R9.0 ends round the stud holes B (-7.5, 7.5), (76.5, 7.5): dia 10.6 x 4.0 deep
#   from the deck top, then a 6.2 x 10.8 slot THRU (Y 2.1 .. 12.9).
#   pedestal X -85.0 .. -14.0, Y -28.7 .. -1.3, top z 32.85 (to X -31.5) and 36.0; hex pockets H1 (-72, -15) 10.8 A/F to z 28.55,
#   H2 (-54, -15) 8.8 A/F to z 29.05, H3 (-24, -15) 8.8 A/F to z 32.2 (flats parallel to X).
#   4 snap posts 12.0 wide (X -69 .. -57, -29 .. -17): front Y -33.4 .. -29.4, back -0.6 .. 3.4, tops z 41.7, hooks 3.7 over the
#   pedestal side (tips Y -25.7 / -4.3), hook underside z 39.2 (6.35 above the pedestal), lead-in from Y -27.5 / -2.5 at the top.
#   3 cradles Y -23.5 .. -6.5 (17.0 wide) with a slot Y -19.0 .. -11.0 (8.0), R1.5 bottom corners: X -91.8 .. -84.4 (top 43.7,
#   slot bottom 38.9), -14.6 .. -4.0 and 63.4 .. 70.45 (top 44.5, slot bottom 39.7).
#   insert bosses 8.6 wide (X +-59.0 front, -59.0 back) 4.0 proud of the inside wall; holes dia 4.0 x 6.0 deep from outside, centre
#   z 8.0. Catch grooves R1.3 x 13.0 in both side walls at X +-46.0, centre z 9.0.
# Dan 2026-12-17 rules as for FB-105: display sheet first; ordinates from each view's bottom-left with named lines; a hole table with
# a SIZE column; sections project off their cut line; dims on the side nearest the feature.
FB108_LAYOUT = dict(scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_O8 = (-106.0, -46.3, 6.0)                                   # hole table 0,0: ear hole A1 (X), front face (Y)
FB108_HOLES = [('A1', (-106.0, 21.0, 6.0), (0, 7.0)), ('A2', (106.0, 21.0, 6.0), (0, 7.0)),
               ('B1', (-7.5, 7.5, 10.0), (0, 8.0)), ('B2', (76.5, 7.5, 10.0), (0, 8.0)),
               ('H1', (-72.0, -15.0, 32.85), (0, -8.0)), ('H2', (-54.0, -15.0, 32.85), (0, -8.0)),
               ('H3', (-24.0, -15.0, 36.0), (0, -8.0))]
FB108_DISPLAY = [
    _o('front', 'u', 'below', (-114.0, -46.3, 0.0), [((-92.3, -46.3, 12.0), 'END FACE'), ((92.3, -46.3, 12.0), 'END FACE'),
                                                     ((114.0, -46.3, 0.0), 'EAR')], origin_name='EAR'),
    _o('front', 'v', 'left', (-114.0, -46.3, 0.0), [((-92.3, -46.3, 12.0), 'WALL'), ((-91.8, -46.3, 43.7), 'CRADLE')],
       origin_name='BOTTOM'),
    _o('right', 'u', 'below', (92.3, -46.3, 0.0), [((92.3, 46.3, 0.0), 'BACK FACE')], origin_name='FRONT FACE'),
]
# Sheet 2 (1:1): the top view: hole table (ear holes, stud holes, hex pockets), post / cradle / deck positions, corners.
_POSTS8 = (-69.0, -57.0, -29.0, -17.0)
FB108_SHEET2 = dict(
    FB108_LAYOUT, notes=[], scale=1, hide_views=['front', 'right'], view_at={'top': (150, 175)},
    dims=[
        _o('top', 'u', 'below', (-92.3, -46.3, 12.0), [((x, -33.4, 41.7), 'POST') for x in _POSTS8]
           + [((-91.8, -23.5, 43.7), 'CRADLE'), ((-84.4, -23.5, 43.7), 'CRADLE'), ((-4.0, -23.5, 44.5), 'CRADLE'),
              ((63.4, -23.5, 44.5), 'CRADLE'), ((70.45, -23.5, 44.5), 'CRADLE'), ((92.3, -46.3, 12.0), 'END FACE')],
           origin_name='END FACE'),
        _o('top', 'u', 'above', (-92.3, 46.3, 12.0), [((-15.5, 39.0, 10.0), 'DECK'), ((84.5, 39.0, 10.0), 'DECK'),
                                                     ((-54.7, 42.0, 12.0), 'BOSS'), ((-63.3, 42.0, 12.0), 'BOSS')],
           origin_name='END FACE'),
        _o('top', 'v', 'left', (-92.3, -46.3, 12.0), [((-92.3, -42.0, 12.0), 'WALL'), ((-114.0, 11.0, 4.0), 'EAR'),
                                                      ((-114.0, 31.0, 4.0), 'EAR'), ((-92.3, 42.0, 12.0), 'WALL'),
                                                      ((-92.3, 46.3, 12.0), 'BACK FACE')], origin_name='FRONT FACE'),
        _o('top', 'v', 'right', (92.3, -46.3, 12.0), [((70.45, -23.5, 44.5), 'CRADLE'), ((84.5, -6.0, 10.0), 'DECK'),
                                                      ((84.5, 39.0, 10.0), 'DECK')],
           origin_name='FRONT FACE'),
        note('top', (89.28, -43.28, 12.0), '4X R10.3 OUTSIDE', 14, -10),
        note('top', (86.24, 40.24, 12.0), '4X R6.0 INSIDE', 16, 14),
        note('top', (-16.28, 9.5, 10.0), '2X R9.0\nDECK END', -7.5, 48),
        note('top', (70.45, -15.0, 44.5), '3X CRADLE 17.0 WIDE', 36, -15),
        ('htable', 'top', _O8, FB108_HOLES,
         {'at': (300, 262), 'blocks': 1, 'title': 'HOLE TABLE',
          'size_of': {'A': '%s10.2 THRU' % U, 'B': '%s10.6 %s4.0, SLOT 6.2 x 10.8 THRU' % (U, DEPTH),
                      'H1': 'HEX 10.8 A/F %s4.3' % DEPTH, 'H': 'HEX 8.8 A/F %s3.8' % DEPTH},
          'sizes': ['A: EARS 6.0 THICK.  B: FROM THE DECK TOP.', 'H: FROM THE PEDESTAL TOP; FLATS PARALLEL TO X.'],
          'datums': ['X: FROM EAR HOLE A1;', 'Y: FROM THE FRONT FACE']}),
    ])
# Sheet 3 (1:1): the top view over section A-A along the box through the cradles and the hex pockets (Y -15.0).
_Y8 = -15.0
FB108_SHEET3 = dict(
    FB108_LAYOUT, notes=[], scale=1, hide_views=['right'], view_at={'top': (150, 205), 'front': (150, 110)},
    section=dict(slot='front', origin=(0, _Y8, 0), label='A-A'),
    dims=[
        _o('front', 'v', 'left', (-92.3, _Y8, 0.0), [((-92.3, _Y8, 4.0), 'FLOOR'), ((-91.8, _Y8, 38.9), 'SLOT'),
                                                     ((-91.8, _Y8, 43.7), 'CRADLE')], origin_name='BOTTOM'),
        _o('front', 'v', 'right', (92.3, _Y8, 0.0), [((84.5, _Y8, 10.0), 'DECK'), ((70.45, _Y8, 39.7), 'SLOT'),
                                                     ((70.45, _Y8, 44.5), 'CRADLE')], origin_name='BOTTOM'),
        _o('front', 'u', 'below', (-92.3, _Y8, 0.0), [((-85.0, _Y8, 4.0), 'PEDESTAL'), ((-31.5, _Y8, 32.85), 'STEP'),
                                                      ((-14.0, _Y8, 4.0), 'PEDESTAL')], origin_name='END FACE'),
    ])
# Sheet 4 (1:1): the top view over section C-C along the box behind the cradles (Y -2.0): the pedestal tops and the deck, with
# no cradle in the way of the leaders.
_Y10 = -2.0
FB108_SHEETC = dict(
    FB108_LAYOUT, notes=[], scale=1, hide_views=['right'], view_at={'top': (150, 205), 'front': (150, 110)},
    section=dict(slot='front', origin=(0, _Y10, 0), label='C-C'),
    dims=[
        _o('front', 'v', 'left', (-92.3, _Y10, 0.0), [((-85.0, _Y10, 32.85), 'PEDESTAL'), ((-69.0, _Y10, 41.7), 'POST')],
           origin_name='BOTTOM'),
        _o('front', 'v', 'right', (92.3, _Y10, 0.0), [((84.5, _Y10, 10.0), 'DECK'), ((-14.0, _Y10, 36.0), 'PEDESTAL')],
           origin_name='BOTTOM'),
    ])
# Sheet 5 (turned -90: X = sheet-1 Y, Y = -sheet-1 X; 1:2): the top view over section B-B across the box through the left snap
# posts and the insert holes (sheet-1 X -59.0); details E (a snap post hook) and F (an insert hole).
_Y9 = 59.0
FB108_SHEET4 = dict(
    FB108_LAYOUT, notes=[], rotate=[('Z', -90)], hide_views=['right'], view_at={'top': (95, 180), 'front': (95, 95)},
    section=dict(slot='front', origin=(0, _Y9, 0), label='B-B'),
    dims=[
        _o('front', 'u', 'below', (-46.3, _Y9, 0.0), [((-33.4, _Y9, 41.7), 'POST'), ((3.4, _Y9, 41.7), 'POST'),
                                                      ((46.3, _Y9, 12.0), 'BACK FACE')], origin_name='FRONT FACE'),
        _o('front', 'v', 'left', (-46.3, _Y9, 0.0), [((-46.3, _Y9, 8.0), 'HOLE CTR'), ((-46.3, _Y9, 12.0), 'WALL')],
           origin_name='BOTTOM'),
        _o('front', 'v', 'right', (46.3, _Y9, 0.0), [((3.4, _Y9, 41.7), 'POST')], origin_name='BOTTOM'),
        note('front', (3.4, _Y9, 30.0), '4X SNAP POST 12.0 WIDE\n(TOP VIEW), ALIKE: DETAIL E', 40, -5),
    ],
    details=[
        dict(parent='front', label='E', center=(-29.5, _Y9, 37.5), radius=6.0, scale=4, min_pg_r=2.5, at=(200, 150), lab_off=(-4, 6),
             dims=[('lin', (-33.4, _Y9, 41.7), (-29.4, _Y9, 41.7), 'h', 5, '4.0'),
                   ('lin', (-29.4, _Y9, 39.2), (-25.7, _Y9, 39.2), 'h', -5, '3.7'),
                   ('lin', (-25.7, _Y9, 32.85), (-25.7, _Y9, 39.2), 'v', 5, '6.35'),
                   ('lin', (-25.7, _Y9, 39.2), (-25.7, _Y9, 41.7), 'v', 6, '2.5')]),
        dict(parent='front', label='F', center=(-42.0, _Y9, 8.0), radius=5.5, scale=4, min_pg_r=2.5, at=(40, 60), lab_off=(1, 6),
             dims=[('lin', (-46.3, _Y9, 10.0), (-40.3, _Y9, 10.0), 'h', 6, '6.0'),
                   ('lin', (-46.3, _Y9, 6.0), (-46.3, _Y9, 10.0), 'v', -5, '%s4.0' % U),
                   ('lin', (-42.0, _Y9, 4.0), (-38.0, _Y9, 4.0), 'h', -5, '4.0')]),
    ])
# Sheet 6 (1:1): the front face (insert holes, catch grooves, ears) and the right end (the open end, the ear).
FB108_SHEET5 = dict(
    FB108_LAYOUT, notes=[], scale=1, hide_views=['top'], view_at={'front': (150, 185), 'right': (362, 185)},
    dims=[
        _o('front', 'u', 'below', (-92.3, -46.3, 0.0), [((x, -46.3, 8.0), 'HOLE') for x in (-59.0, 59.0)]
           + [((x, -46.3, 9.0), 'GROOVE') for x in (-46.0, 46.0)], origin_name='END FACE'),
        _o('front', 'v', 'left', (-114.0, -46.3, 0.0), [((-114.0, -46.3, 4.0), 'EAR'), ((-112.0, -46.3, 6.0), 'EAR')],
           origin_name='BOTTOM'),
        _o('front', 'v', 'right', (92.3, -46.3, 0.0), [((59.0, -46.3, 8.0), 'HOLE CTR'), ((46.0, -46.3, 9.0), 'GROOVE CTR')],
           origin_name='BOTTOM'),
        note('front', (59.0, -46.3, 10.0), '3X %s4.0 %s6.0: 2 IN THE FRONT\nWALL, 1 IN THE BACK WALL\nAT X 33.3: SECTION B-B' % (U, DEPTH),
             30, 30),
        note('front', (-46.0, -46.3, 10.3), '4X GROOVE R1.3 x 13.0 LONG,\n2 EACH SIDE, BOTH SIDES ALIKE', -5, 50),
        note('front', (113.0, -46.3, 5.0), '2X 2.0 x 45%s' % '\u00b0', 6, 22),
        _o('right', 'u', 'below', (92.3, -46.3, 0.0), [((92.3, -30.0, 12.0), 'OPENING'), ((92.3, 30.0, 12.0), 'OPENING'),
                                                       ((92.3, 46.3, 12.0), 'BACK FACE')], origin_name='FRONT FACE'),
        _o('right', 'u', 'above', (92.3, -46.3, 12.0), [((92.3, -23.5, 44.5), 'CRADLE'), ((92.3, -19.0, 44.5), 'SLOT'),
                                                        ((92.3, -11.0, 44.5), 'SLOT'), ((92.3, -6.5, 44.5), 'CRADLE')],
           origin_name='FRONT FACE'),
        note('right', (92.3, -11.0, 41.2), '3X SLOT R1.5\nBOTTOM CORNERS', 25, 25),
    ])


def _fb108(p):
    p.update(FB108_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB108_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=6)]
    p['iso_at'] = (330, 160)
    p['extra_sheets'] = [FB108_SHEET2, FB108_SHEET3, FB108_SHEETC, FB108_SHEET4, FB108_SHEET5]

# ---------------------------------------------------------------------------------------------------------------- FB-109
# Battery relay box cover, the STEP frame as drawn (no turn; X along the box, Y front -50.75 .. back 50.75), except sheet 6 (turned
# 90: X = -y, Y = x). Z 0 = the lip underside. Values from the rev 8 STEP B-rep (feat109 / cyl109 scratch, 2026-12-22; rev M: the
# lid label K-FP, was K_FP (E3 a), and both wire notches 0.75 deeper for the Klauke 1R6 lug barrel (K4 a), found by the B-rep check
# against the models folder revE). Sheet-1 frame:
#   lip X +-96.75 / Y +-50.75, z 0 - 6.0; wall skin X +-95.25 / Y +-49.25 up to z 41.5, R6.0 round to the top z 47.5; inside X +-92.75
#   / Y +-46.75 up to z 41.5, R3.5 round to the lid underside z 45.0. Plan corners (centres X +-82.0, Y +-36.0): lip R14.75, wall
#   R13.25, inside R10.75. 4 side ribs 3.0 wide (centres X +-70.0, both sides), 4 end ribs 3.0 wide (centres Y 4.0 and 34.0, both
#   ends), faces flush with the lip, z 6.0 - 41.0. 4 snap tabs 12.0 wide (X +-40.0 .. +-52.0, both sides) between 1.2 slots up to
#   z 11.0; catch bump R1.2 x 11.0 inside, centre z 2.5. 3 lip holes dia 3.4 THRU, centre z 1.5 (open at the bottom): front X -59.0
#   and 59.0, back X -59.0. 16 vent slots 2.6 x 14.0 THRU both side walls, X -26.0 + 18k, z 19.75 and 27.75. Wire notches 9.0 wide
#   (Y -19.5 .. -10.5), one each end, up from the bottom, R4.5 top: right end top z 42.1, left end 41.3. Coil notch 5.0 wide
#   (Y -42.5 .. -37.5), right end, R2.5 top z 26.33. Labels engraved 0.5 deep.
FB109_LAYOUT = dict(scale=0.5, gx=45, gy=12, areaW=300, area_y0=77)
_VX9 = (-26.0, -8.0, 10.0, 28.0)
FB109_SLOTS = [('A%d' % (k + 1), (x, -50.75, z)) for k, (z, x) in enumerate([(z, x) for z in (27.75, 19.75) for x in _VX9])]
_LBL9 = (7.0, 20.0, 47.5)                                    # the K-FP label (rev M)
FB109_DISPLAY = [
    _o('front', 'u', 'below', (-96.75, -50.75, 0.0), [((96.75, -50.75, 0.0), 'LIP')], origin_name='LIP'),
    _o('front', 'v', 'left', (-96.75, -50.75, 0.0), [((-82.0, -50.75, 47.5), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (96.75, -50.75, 0.0), [((96.75, 50.75, 0.0), 'LIP')], origin_name='LIP'),
]
# Sheet 2 (1:1): the top view: plan corners, labels.
FB109_SHEET2 = dict(
    FB109_LAYOUT, notes=[], scale=1, hide_views=['front', 'right'], view_at={'top': (150, 170)},
    dims=[
        note('top', (92.43, -46.43, 6.0), '4X R14.75 LIP', 12, -14),
        note('top', (91.37, 45.37, 41.5), '4X R13.25 WALL', 12, 14),
        note('top', _LBL9, 'LABELS ENGRAVED\n0.5 DEEP; TEXT\nPER THE 3D MODEL', -60, 45),
    ])
# Sheet 3 (1:1): the front: the vent slots and the lip holes in a hole table (the slots go through both side walls; hole B1
# through both lips), rib and tab ordinates; detail B: a snap tab (leader down through the gap in the ordinate labels).
FB109_HOLES = FB109_SLOTS + [('B1', (-59.0, -50.75, 1.5), (0, -5.0)), ('B2', (59.0, -50.75, 1.5), (0, -5.0))]
FB109_SHEET3 = dict(
    FB109_LAYOUT, notes=['4X SNAP TAB, 2 EACH SIDE, BOTH SIDES ALIKE (DETAIL B); BUMP: SECTION B-B, DETAIL C.'],
    scale=1, hide_views=['top', 'right'], view_at={'front': (165, 170)},
    dims=[
        ('htable', 'front', (-96.75, -50.75, 0.0), FB109_HOLES,
         {'at': (300, 262), 'blocks': 1, 'tag_off': (0.0, 3.2), 'title': 'HOLE TABLE',
          'size_of': {'A': 'SLOT 2.6 x 14.0 THRU BOTH WALLS', 'B1': '%s3.4 THRU BOTH LIPS' % U, 'B2': '%s3.4 THRU THE FRONT LIP' % U},
          'sizes': ['A: (X, Y) = SLOT CENTRE, LONG AXIS ALONG X.', 'B: OPEN AT THE BOTTOM.'],
          'datums': ['X: FROM THE LEFT LIP FACE;', 'Y: FROM THE BOTTOM']}),
        _o('front', 'u', 'below', (-96.75, -50.75, 0.0), [((-95.25, -50.75, 6.0), 'WALL'), ((-70.0, -50.75, 6.0), 'RIB'),
                                                          ((-46.0, -50.75, 0.0), 'TAB'), ((46.0, -50.75, 0.0), 'TAB'),
                                                          ((70.0, -50.75, 6.0), 'RIB'), ((95.25, -50.75, 6.0), 'WALL'),
                                                          ((96.75, -50.75, 0.0), 'LIP')], origin_name='LIP'),
        _o('front', 'v', 'left', (-96.75, -50.75, 0.0), [((-96.75, -50.75, 6.0), 'LIP'), ((-70.0, -50.75, 41.0), 'RIB')],
           origin_name='BOTTOM'),
        note('front', (-70.0, -50.75, 30.0), '4X SIDE RIB 3.0 WIDE, 2 EACH\nSIDE AT THE SAME X, FACE\nFLUSH WITH THE LIP', -10, 40),
        note('front', (93.49, -50.75, 45.74), 'R6.0 OUTSIDE EDGE, ALL ROUND', -30, 22),
    ],
    details=[
        dict(parent='front', label='B', center=(-46.0, -50.75, 5.5), radius=9.0, scale=2, at=(178, 88),
             dims=[('lin', (-52.0, -50.75, 0.0), (-40.0, -50.75, 0.0), 'h', -5, '12.0'),
                   ('lin', (-53.2, -50.75, 0.0), (-52.0, -50.75, 0.0), 'h', -11, '1.2'),
                   ('lin', (-53.2, -50.75, 0.0), (-53.2, -50.75, 11.0), 'v', -5, '11.0')]),
    ])
# Sheet 4 (1:1): the right end: the wire notch and the coil notch (rev M: the wire notch 0.75 deeper), end ribs. Leaders run down
# through the gaps in the ordinate labels.
FB109_SHEET4 = dict(
    FB109_LAYOUT, notes=[], scale=1, hide_views=['top', 'front'], view_at={'right': (150, 170)},
    dims=[
        _o('right', 'u', 'below', (96.75, -50.75, 0.0), [((96.75, -42.5, 0.0), 'SLOT'), ((96.75, -37.5, 0.0), 'SLOT'),
                                                         ((96.75, -19.5, 0.0), 'NOTCH'), ((96.75, -10.5, 0.0), 'NOTCH'),
                                                         ((96.75, 4.0, 6.0), 'RIB'), ((96.75, 34.0, 6.0), 'RIB'),
                                                         ((96.75, 50.75, 0.0), 'LIP')], origin_name='LIP'),
        _o('right', 'v', 'left', (96.75, -50.75, 0.0), [((96.75, -40.0, 26.33), 'SLOT')],
           origin_name='BOTTOM'),
        note('right', (96.75, -10.5, 8.0), '2X NOTCH 9.0 WIDE, R4.5 TOP,\nONE EACH END; TOP HEIGHTS:\nSECTION A-A', 23, -80),
        note('right', (96.75, -42.5, 15.0), 'SLOT 5.0 WIDE, R2.5 TOP', -15, 0),
        note('right', (96.75, 34.0, 25.0), '4X END RIB 3.0 WIDE, 2 EACH END,\nFACE FLUSH WITH THE LIP', 16, -71),
    ])
# Sheet 5 (1:1): the top view over section A-A along the cover through both wire notches (Y -15.0).
_Y9C = -15.0
FB109_SHEET5 = dict(
    FB109_LAYOUT, notes=['INSIDE PLAN CORNERS (UNDER THE LID): 4X R10.75.'], scale=1, hide_views=['right'],
    view_at={'top': (150, 215), 'front': (150, 100)},
    section=dict(slot='front', origin=(0, _Y9C, 0), label='A-A'),
    dims=[
        _o('front', 'v', 'left', (-95.25, _Y9C, 0.0), [((-95.25, _Y9C, 41.3), 'NOTCH'), ((-92.75, _Y9C, 45.0), 'LID'),
                                                       ((-89.25, _Y9C, 47.5), 'TOP')], origin_name='BOTTOM'),
        _o('front', 'v', 'right', (95.25, _Y9C, 0.0), [((95.25, _Y9C, 42.1), 'NOTCH')], origin_name='BOTTOM'),
        _o('front', 'u', 'above', (-95.25, _Y9C, 47.5), [((-92.75, _Y9C, 45.0), 'WALL'), ((92.75, _Y9C, 45.0), 'WALL'),
                                                         ((95.25, _Y9C, 47.5), 'WALL')], origin_name='WALL'),
    ])
# Sheet 6 (turned 90: X = -y of sheet 1, Y = x; 1:2): the top view over section B-B across the cover through the right snap tabs
# (sheet-1 X 46.0); details C (a tab profile and its catch bump) and D (the lid and wall at the top edge).
_Y9T = 46.0
FB109_SHEET6 = dict(
    FB109_LAYOUT, notes=['INSIDE TOP EDGE R3.5 (DETAIL D).'], rotate=[('Z', 90)], hide_views=['right'],
    view_at={'top': (110, 190), 'front': (110, 110)},
    section=dict(slot='front', origin=(0, _Y9T, 0), label='B-B'),
    dims=[
        _o('front', 'u', 'below', (-50.75, _Y9T, 0.0), [((-46.75, _Y9T, 6.0), 'INSIDE'), ((46.75, _Y9T, 6.0), 'INSIDE'),
                                                        ((50.75, _Y9T, 0.0), 'LIP')], origin_name='LIP'),
        _o('front', 'v', 'left', (-50.75, _Y9T, 0.0), [((-50.75, _Y9T, 6.0), 'LIP'), ((-46.75, _Y9T, 45.0), 'LID')],
           origin_name='BOTTOM'),
    ],
    details=[
        dict(parent='front', label='C', center=(47.0, _Y9T, 4.5), radius=8.0, scale=4, min_pg_r=2.5, at=(240, 85),
             dims=[('lin', (46.75, _Y9T, 6.0), (50.75, _Y9T, 6.0), 'h', 5, '4.0'),
                   ('lin', (45.55, _Y9T, 2.5), (46.75, _Y9T, 2.5), 'h', 5.5, '1.2'),
                   ('lin', (45.55, _Y9T, 0.0), (45.55, _Y9T, 2.5), 'v', -14, '2.5')]),
        dict(parent='front', label='D', center=(-43.0, _Y9T, 44.0), radius=7.0, scale=4, min_pg_r=2.5, at=(240, 170),
             dims=[('lin', (-49.25, _Y9T, 38.5), (-46.75, _Y9T, 38.5), 'h', -1, '2.5'),
                   ('lin', (-41.0, _Y9T, 45.0), (-41.0, _Y9T, 47.5), 'v', 1.5, '2.5')]),
    ])


def _fb109(p):
    p.update(FB109_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['dims'] = list(FB109_DISPLAY)
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=6)]
    p['iso_at'] = (330, 160)
    p['extra_sheets'] = [FB109_SHEET2, FB109_SHEET3, FB109_SHEET4, FB109_SHEET5, FB109_SHEET6]


# ---------------------------------------------------------------------------------------------------------------- FB-111
# Battery relay bar (C110 copper, machined), the STEP frame as drawn: X along the bar (+-18.25), Y +-12.7, Z 0 - 6.35. Values from
# the rev 8 STEP B-rep (feat111 scratch, 2026-12-22; no model change since the models folder revE). Holes: dia 6.6 THRU at X -6.25,
# dia 5.5 THRU at X 11.75 (Y 0), each with a 0.3 x 45 deg chamfer both ends (dia 7.2 / 6.1); every outside edge 0.3 x 45 deg (F10 / D6).
INSPECT_NOTE_M = INSPECT_NOTE      # one note for printed and machined parts: the tolerance block carries the values


def _part_only(n):
    """A copper part's base note, naming only this part (Dan 2026-12-17 / 2026-12-22): no other bar or strip, faces by their
    place, not their use."""
    return (n.replace(', THE SPARE BAR OF THE LOGIC STRIP PAIR', '').replace(', SAME STOCK AS POWER BAR', '')
            .replace('THE CONTACT FACES', 'THE TOP AND BOTTOM FACES').replace('TIN ON CONTACT FACES', 'TIN ON THE TOP AND BOTTOM FACES'))
CSK = '\u2335'
FB111_LAYOUT = dict(scale=3)
FB111_DISPLAY = [
    _o('front', 'u', 'below', (-18.25, -12.7, 0.0), [((18.25, -12.7, 0.0), 'END')], origin_name='END'),
    _o('front', 'v', 'left', (-18.25, -12.7, 0.0), [((-18.25, -12.7, 6.35), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (18.25, -12.7, 0.0), [((18.25, 12.7, 0.0), 'SIDE')], origin_name='SIDE'),
]
# Sheet 2 (3:1): the top view (hole positions and callouts, chamfers) over section A-A through both holes (Y 0); detail B: a hole
# rim chamfer.
FB111_SHEET2 = dict(
    FB111_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (150, 185), 'front': (150, 95)},
    section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-18.25, -12.7, 6.35), [((-6.25, 0.0, 6.35), 'HOLE'), ((11.75, 0.0, 6.35), 'HOLE'),
                                                        ((18.25, -12.7, 6.35), 'END')], origin_name='END'),
        _o('top', 'v', 'left', (-18.25, -12.7, 6.35), [((-6.25, 0.0, 6.35), 'HOLE'), ((-18.25, 12.7, 6.35), 'SIDE')],
           origin_name='SIDE'),
        note('top', (-8.58, 2.33, 6.35), '%s6.6 THRU\n%s %s7.2 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), -10, 50),
        note('top', (13.69, -1.94, 6.35), '%s5.5 THRU\n%s %s6.1 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 35, -5),
        note('top', (18.1, 12.55, 6.35), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, 15),
    ],
    details=[
        dict(parent='front', label='B', center=(-9.55, 0.0, 6.0), radius=1.5, scale=10, min_pg_r=3.0, at=(55, 130),
             dims=[('lin', (-9.85, 0.0, 6.35), (-9.55, 0.0, 6.35), 'h', 5, '0.3'),
                   ('lin', (-9.55, 0.0, 6.05), (-9.55, 0.0, 6.35), 'v', 5, '0.3')]),
    ])


def _fb111(p):
    p.update(FB111_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['iso_at'] = (350, 170)                         # trimetric at the sheet scale (3:1)
    p['dims'] = list(FB111_DISPLAY)
    p['notes'] = [_part_only(n) for n in p['notes']] + [INSPECT_NOTE_M.format(n=2)]
    p['extra_sheets'] = [FB111_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-112
# Battery block pad (C110 copper, machined), the STEP frame as drawn: X +-7.75 (15.5 wide), Y +-12.7 (25.4 long), Z 0 - 3.2. Values
# from the rev 8 STEP B-rep (feat112 scratch, 2026-12-22; no model change since the models folder revE). Hole: dia 5.5 THRU at
# X -1.25, Y 0 (6.5 from the left side), a 0.3 x 45 deg chamfer both ends (dia 6.1); every outside edge 0.3 x 45 deg.
FB112_LAYOUT = dict(scale=4)
FB112_DISPLAY = [
    _o('front', 'u', 'below', (-7.75, -12.7, 0.0), [((7.75, -12.7, 0.0), 'SIDE')], origin_name='SIDE'),
    _o('front', 'v', 'left', (-7.75, -12.7, 0.0), [((-7.75, -12.7, 3.2), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (7.75, -12.7, 0.0), [((7.75, 12.7, 0.0), 'END')], origin_name='END'),
]
# Sheet 2 (4:1): the top view (hole position and callout, chamfers) over section A-A through the hole (Y 0); detail B (10:1, the engine's largest at a 2:1 sheet): the
# hole rim chamfer.
FB112_SHEET2 = dict(
    FB112_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (150, 185), 'front': (150, 95)},
    section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-7.75, -12.7, 3.2), [((-1.25, 0.0, 3.2), 'HOLE'), ((7.75, -12.7, 3.2), 'SIDE')],
           origin_name='SIDE'),
        _o('top', 'v', 'left', (-7.75, -12.7, 3.2), [((-1.25, 0.0, 3.2), 'HOLE'), ((-7.75, 12.7, 3.2), 'END')],
           tier=2, origin_name='END'),                  # tier 2: the labels clear the end of the A-A cut line
        note('top', (0.69, -1.94, 3.2), '%s5.5 THRU\n%s %s6.1 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 35, -5),
        note('top', (7.6, 12.55, 3.2), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, 15),
    ],
    details=[
        dict(parent='front', label='B', center=(-4.0, 0.0, 2.9), radius=1.2, scale=20, min_pg_r=3.0, at=(60, 135),
             dims=[('lin', (-4.3, 0.0, 3.2), (-4.0, 0.0, 3.2), 'h', 8, '0.3'),
                   ('lin', (-4.0, 0.0, 2.9), (-4.0, 0.0, 3.2), 'v', 9, '0.3')]),
    ])


def _fb112(p):
    p.update(FB112_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['iso_at'] = (350, 170)                         # trimetric at the sheet scale (4:1)
    p['dims'] = list(FB112_DISPLAY)
    # Notes name only this part (Dan 2026-12-17 / 2026-12-22): no mating strip, faces by their place, not their use.
    p['notes'] = [_part_only(n) for n in p['notes']] + [INSPECT_NOTE_M.format(n=2)]
    p['extra_sheets'] = [FB112_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-113
# Power negative bar (C110 copper, machined), the STEP frame as drawn: X +-52.5 (105 long), Y +-12.7, Z 0 - 6.35. Values from the
# rev 8 STEP B-rep (feat113 scratch, 2026-12-22; no model change since the models folder revE). Holes: 5X dia 9.0 THRU on Y 0 at
# X -42.5, -19.5, 3.5, 26.5, 44.5 (10.0, 33.0, 56.0, 79.0, 97.0 from the left end), each with a 0.3 x 45 deg chamfer both ends
# (dia 9.6; hole wall 5.75 long); every outside edge 0.3 x 45 deg.
FB113_LAYOUT = dict(scale=2)
FB113_DISPLAY = [
    _o('front', 'u', 'below', (-52.5, -12.7, 0.0), [((52.5, -12.7, 0.0), 'END')], origin_name='END'),
    _o('front', 'v', 'left', (-52.5, -12.7, 0.0), [((-52.5, -12.7, 6.35), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (52.5, -12.7, 0.0), [((52.5, 12.7, 0.0), 'SIDE')], origin_name='SIDE'),
]
# Sheet 2 (2:1): the top view (hole positions and callout, chamfers) over section A-A through the holes (Y 0); detail B (10:1, the engine's largest at a 2:1 sheet):
# a hole rim chamfer.
FB113_HOLES_X = (-42.5, -19.5, 3.5, 26.5, 44.5)
FB113_SHEET2 = dict(
    FB113_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (200, 185), 'front': (200, 100)},
    section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-52.5, -12.7, 6.35), [((x, 0.0, 6.35), 'HOLE') for x in FB113_HOLES_X]
           + [((52.5, -12.7, 6.35), 'END')], origin_name='END'),
        _o('top', 'v', 'left', (-52.5, -12.7, 6.35), [((-42.5, 0.0, 6.35), 'HOLE'), ((-52.5, 12.7, 6.35), 'SIDE')],
           tier=2, origin_name='SIDE'),                 # tier 2: the labels clear the end of the A-A cut line
        note('top', (47.68, -3.18, 6.35), '5X %s9.0 THRU\n%s %s9.6 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 30, -8),
        note('top', (52.35, 12.55, 6.35), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, 15),
    ],
    details=[
        dict(parent='front', label='B', center=(-47.0, 0.0, 6.05), radius=1.5, scale=10, min_pg_r=3.0, at=(55, 135),
             dims=[('lin', (-47.3, 0.0, 6.35), (-47.0, 0.0, 6.35), 'h', 6, '0.3'),
                   ('lin', (-47.0, 0.0, 6.05), (-47.0, 0.0, 6.35), 'v', 6, '0.3')]),
    ])


def _fb113(p):
    p.update(FB113_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['view_at'] = {'top': (150, 165), 'front': (150, 100), 'right': (300, 100)}   # the front ordinates clear the border
    p['iso_at'] = (345, 170)                         # trimetric at 1:1: at 2:1 (about 205 x 95) it meets the top view and border
    p['iso_scale'] = 1
    p['dims'] = list(FB113_DISPLAY)
    # Notes name only this part (Dan 2026-12-17 / 2026-12-22): faces by their place, not their use.
    p['notes'] = [_part_only(n) for n in p['notes']] + [INSPECT_NOTE_M.format(n=2)]
    p['extra_sheets'] = [FB113_SHEET2]


def _strip_rim(x, y, d, z=2.9):
    """Where a copper bar's hole leader ends: on the dia d edge itself (z 2.9 on a logic strip, 6.05 on the FB-114 bar: inside the
    0.3 chamfer), 60 deg up and right of the hole centre (x, y), so the leader's angled part points at the centre (the template's
    rules 63, 108a)."""
    return (round(x + d / 4, 4), round(y + d / 4 * 3 ** 0.5, 4), z)


# ---------------------------------------------------------------------------------------------------------------- FB-114
# Power positive bus bar (C110 copper, machined). The STEP runs along Y (226 long); drawn turned Z 90 so the part frame is
# X +-113, Y +-12.7, Z 0 - 6.35. Values from the rev 8 STEP B-rep (feat114 scratch, 2026-12-22; no model change since the models
# folder revE). Holes (part frame): 3X dia 9.0 THRU on Y 0 at X -103, -79, -55 (10, 34, 58 from the left end); 14X dia 5.5 THRU
# in two rows at Y -6.25 / 6.25 (6.45 / 18.95 from the lower side), X -28 to 80 on an 18 pitch (85 to 193 from the left end);
# each hole a 0.3 x 45 deg chamfer both ends (dia 9.6 / 6.1; hole wall 5.75 long); every outside edge 0.3 x 45 deg.
FB114_LAYOUT = dict(rotate=[('Z', 90)], scale=1)
FB114_DISPLAY = [      # anchor points sit on real edges, clear of the 0.3 chamfers' corners (as FB115_DISPLAY; twice as far at 1:1)
    _o('front', 'u', 'below', (-113.0, -12.4, 3.2), [((113.0, -12.4, 3.2), 'END')], origin_name='END'),
    _o('front', 'v', 'left', (-111.7, -12.4, 0.0), [((-111.7, -12.4, 6.35), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (112.7, -12.7, 3.2), [((112.7, 12.7, 3.2), 'SIDE')], origin_name='SIDE'),
]
FB114_BIG_X = (-103.0, -79.0, -55.0)
FB114_SMALL_X = tuple(-28.0 + 18 * k for k in range(7))
# Sheet 2 (1:1): the top view (hole ordinates, callouts, chamfer note) over section A-A through the 9.0 holes (Y 0); detail B
# (5:1, the engine's largest at a 1:1 sheet): the outside edge chamfer. The overall sizes (END, SIDE) are on sheet 1 only.
FB114_SHEET2 = dict(
    FB114_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (175, 185), 'front': (175, 110)},
    chamfers=False,                 # the edge chamfer is sized once: the note on the top view and detail B
    section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
    dims=[
        # both 0 points sit over 3 from the corner: at 1:1, nearer, the far side's chamfer edge reads as a second line (rule 49)
        _o('top', 'u', 'below', (-113.0, -9.0, 6.05), [((x, 0.0, 6.35), 'HOLE') for x in FB114_BIG_X]
           + [((x, -6.25, 6.35), 'HOLE') for x in FB114_SMALL_X], origin_name='END'),
        _o('top', 'v', 'left', (-109.3, -12.7, 6.05), [((-28.0, -6.25, 6.35), 'HOLE'), ((-103.0, 0.0, 6.35), 'HOLE'),
                                                       ((-28.0, 6.25, 6.35), 'HOLE')],
           tier=2, origin_name='SIDE'),                 # tier 2: the labels clear the end of the A-A cut line
        note('top', _strip_rim(-103.0, 0.0, 9.0, 6.05), '3X %s9.0 THRU\n%s %s9.6 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 16, 25),
        note('top', _strip_rim(80.0, 6.25, 5.5, 6.05), '14X %s5.5 THRU\n%s %s6.1 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 12, 19),
        note('top', (112.85, -12.55, 6.35), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, -15),
    ],
    details=[
        dict(parent='front', label='B', center=(112.3, 0.0, 5.75), radius=2.5, scale=5, min_pg_r=2.5, at=(335, 105),
             dims=[('lin', (112.7, 0.0, 6.35), (113.0, 0.0, 6.35), 'h', 17, '0.3'),     # outside edge chamfer at the end, open
                   ('lin', (113.0, 0.0, 6.05), (113.0, 0.0, 6.35), 'v', 11, '0.3')]),   # space right of the section
    ])


def _fb114(p):
    p.update(FB114_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['chamfers'] = False                            # display sheet: overall sizes only; the chamfer is sized on sheet 2
    p['view_at'] = {'top': (165, 165), 'front': (165, 100), 'right': (310, 100)}   # the front ordinates clear the border
    p['iso_at'] = (345, 200)                         # trimetric at 1:2: at the sheet scale (about 220 x 100) there is no room
    p['iso_scale'] = 0.5
    p['dims'] = list(FB114_DISPLAY)
    # Notes name only this part (Dan 2026-12-17 / 2026-12-22): faces by their place, not their use.
    p['notes'] = [_part_only(n) for n in p['notes']] + [INSPECT_NOTE_M.format(n=2)]
    p['extra_sheets'] = [FB114_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-115
# Logic bus strip 1 (C110 copper, machined), solid 0 of the two-strip STEP. Drawn turned Y -90 then Z -90, so the strip lies flat
# along X with the large hole at the left end and both hole rows nearest the lower side: X +-56.25 (112.5 long), Y +-12.7,
# Z 0 - 3.2. Values from the rev 8 STEP B-rep (feat115 scratch, 2026-12-23; no model change since the models folder revE).
# Holes (part frame): 1X dia 6.35 THRU at X -49.15, Y -5.6 (7.1 from the left end, 7.1 from the lower side); 10X dia 5.41 THRU
# on a 9.35 pitch from X -36.05 to 48.1 (20.2 to 104.35 from the left end), alternating Y -5.8 / -0.8 (6.9 / 11.9 from the lower
# side); each hole a 0.3 x 45 deg chamfer both ends (dia 6.95 / 6.01; hole wall 2.6 long); every outside edge 0.3 x 45 deg.
FB115_LAYOUT = dict(rotate=[('Y', -90), ('Z', -90)], scale=2)
FB115_DISPLAY = [      # anchor points sit on real edges, clear of the 0.3 chamfers' corners (beside one, the far side's corner edge reads as
                       # a second line: the template's rule 49)
    _o('front', 'u', 'below', (-56.25, -12.4, 1.6), [((56.25, -12.4, 1.6), 'END')], origin_name='END'),
    _o('front', 'v', 'left', (-55.6, -12.4, 0.0), [((-55.6, -12.4, 3.2), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (55.95, -12.7, 1.6), [((55.95, 12.7, 1.6), 'SIDE')], origin_name='SIDE'),
]
FB115_LOW_X = tuple(round(-36.05 + 18.7 * k, 2) for k in range(5))       # the row 6.9 from the lower side
FB115_HIGH_X = tuple(round(-26.7 + 18.7 * k, 2) for k in range(5))       # the row 11.9 from the lower side
# Sheet 2 (2:1): the top view (hole ordinates, callouts, chamfer note) over section A-A through the 11.9 row (Y -0.8); detail B
# (10:1, the engine's largest at a 2:1 sheet): the outside edge chamfer. The 6.9 row is sized from the right end: on the left its
# line would run through the large hole, 0.2 from that hole's own line. The overall sizes (END, SIDE) are on sheet 1 only.
FB115_SHEET2 = dict(
    FB115_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (175, 185), 'front': (175, 110)},
    chamfers=False,                 # the edge chamfer is sized once: the note on the top view and detail B
    section=dict(slot='front', origin=(0, -0.8, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-56.25, -12.14, 2.9), [((-49.15, -5.6, 3.2), 'LARGE HOLE')]
           + sorted([((x, -5.8, 3.2), 'HOLE') for x in FB115_LOW_X] + [((x, -0.8, 3.2), 'HOLE') for x in FB115_HIGH_X]), origin_name='END'),
        _o('top', 'v', 'left', (-55.69, -12.7, 2.9), [((-49.15, -5.6, 3.2), 'LARGE HOLE'), ((-26.7, -0.8, 3.2), 'HOLE')],
           tier=2, origin_name='SIDE'),                 # tier 2: the labels clear the end of the A-A cut line
        _o('top', 'v', 'right', (55.69, -12.7, 2.9), [((38.75, -5.8, 3.2), 'HOLE')], origin_name='SIDE'),
        note('top', _strip_rim(-49.15, -5.6, 6.35), '%s6.35 +0.08/-0 THRU\n%s %s6.95 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 30, 45),
        note('top', _strip_rim(10.7, -0.8, 5.41), '10X %s5.41 +0.08/-0 THRU\n%s %s6.01 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 27, 40),
        note('top', (56.1, 12.55, 3.2), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, 12),
    ],
    details=[
        dict(parent='front', label='B', center=(55.9, -0.8, 2.9), radius=1.25, scale=10, min_pg_r=2.5, at=(335, 105),
             dims=[('lin', (55.95, -0.8, 3.2), (56.25, -0.8, 3.2), 'h', 17, '0.3'),     # outside edge chamfer at the end, open
                   ('lin', (56.25, -0.8, 2.9), (56.25, -0.8, 3.2), 'v', 11, '0.3')]),   # space right of the section
    ])


# The two hole limits, accepted by Dan word for word as they print (the template's rules 58, 111); nothing else is accepted.
FB115_ACCEPTED = [{'item': 'tolerance beside a size: ' + t, 'by': 'DG', 'why': "Dan U6 a, 2027-01-01 (DECISIONS 'U6 a and U7 a')"} for t in (
    '\u23006.35 +0.08/-0 THRU \u2335 \u23006.95 X 90\u00b0, BOTH SIDES (sheet 2)',
    '10X \u23005.41 +0.08/-0 THRU \u2335 \u23006.01 X 90\u00b0, BOTH SIDES (sheet 2)')]


def _strip_notes(n):
    """A logic strip's notes, naming only this part (Dan 2026-12-17 / 2026-12-22): no other strip, no nut or stud, no box; the
    hole sizes and their limits are on the sheet 2 callouts."""
    return [n[0].replace(' ONE 305 BAR MAKES BUS1 AND BUS2.', ''), 'THE HOLES ARE PLAIN: DO NOT TAP THEM.',
            _part_only(n[3].replace('THE STRIP STANDS ON ITS EDGE IN THE LOGIC BASE. ', '')), INSPECT_NOTE_M.format(n=2)]


def _fb115(p):
    p.update(FB115_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['chamfers'] = False                            # display sheet: overall sizes only; the chamfers are sized on sheet 2
    p['view_at'] = {'top': (165, 165), 'front': (165, 100), 'right': (310, 100)}   # the front ordinates clear the border
    p['iso_at'] = (350, 185)                         # trimetric at 1:1, below the revision table: at the sheet scale there is no room
    p['iso_scale'] = 1
    p['dims'] = list(FB115_DISPLAY)
    p['notes'] = _strip_notes(p['notes'])
    p['accepted'] = [dict(a) for a in FB115_ACCEPTED]
    p['extra_sheets'] = [FB115_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-116
# Logic bus strip 2 (C110 copper, machined), solid 1 of the two-strip STEP. Drawn turned Y 90 then Z 90, so the strip lies flat
# along X with the large hole at the left end and both hole rows nearest the lower side: X +-59.5 (119.0 long), Y +-12.7,
# Z 0 - 3.2. Values from the rev 8 STEP B-rep (feat115 scratch, 2026-12-23; no model change since the models folder revE).
# Holes (part frame): 1X dia 6.35 THRU at X -52.4, Y -5.6 (7.1 from the left end, 7.1 from the lower side); 9X dia 5.41 THRU
# on a 9.35 pitch from X -25.9 to 48.9 (33.6 to 108.4 from the left end), alternating Y -0.8 / -5.8 (11.9 / 6.9 from the lower
# side); each hole a 0.3 x 45 deg chamfer both ends (dia 6.95 / 6.01; hole wall 2.6 long); every outside edge 0.3 x 45 deg.
FB116_LAYOUT = dict(rotate=[('Y', 90), ('Z', 90)], scale=2)
FB116_DISPLAY = [      # anchor points as FB115_DISPLAY
    _o('front', 'u', 'below', (-59.5, -12.4, 1.6), [((59.5, -12.4, 1.6), 'END')], origin_name='END'),
    _o('front', 'v', 'left', (-58.85, -12.4, 0.0), [((-58.85, -12.4, 3.2), 'TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (59.2, -12.7, 1.6), [((59.2, 12.7, 1.6), 'SIDE')], origin_name='SIDE'),
]
FB116_LOW_X = tuple(round(-16.55 + 18.7 * k, 2) for k in range(4))       # the row 6.9 from the lower side
FB116_HIGH_X = tuple(round(-25.9 + 18.7 * k, 2) for k in range(5))       # the row 11.9 from the lower side
# Sheet 2 (2:1), laid out as FB-115 sheet 2: section A-A through the 11.9 row (Y -0.8), the 6.9 row sized from the right end,
# detail B (10:1) the outside edge chamfer.
FB116_SHEET2 = dict(
    FB116_LAYOUT, notes=[], hide_views=['right'], view_at={'top': (180, 185), 'front': (180, 110)},
    chamfers=False,                 # the edge chamfer is sized once: the note on the top view and detail B
    section=dict(slot='front', origin=(0, -0.8, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-59.5, -12.14, 2.9), [((-52.4, -5.6, 3.2), 'LARGE HOLE')]
           + sorted([((x, -5.8, 3.2), 'HOLE') for x in FB116_LOW_X] + [((x, -0.8, 3.2), 'HOLE') for x in FB116_HIGH_X]), origin_name='END'),
        _o('top', 'v', 'left', (-58.94, -12.7, 2.9), [((-52.4, -5.6, 3.2), 'LARGE HOLE'), ((-25.9, -0.8, 3.2), 'HOLE')],
           tier=2, origin_name='SIDE'),                 # tier 2: the labels clear the end of the A-A cut line
        _o('top', 'v', 'right', (58.94, -12.7, 2.9), [((39.55, -5.8, 3.2), 'HOLE')], origin_name='SIDE'),
        note('top', _strip_rim(-52.4, -5.6, 6.35), '%s6.35 +0.08/-0 THRU\n%s %s6.95 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 30, 45),
        note('top', _strip_rim(11.5, -0.8, 5.41), '9X %s5.41 +0.08/-0 THRU\n%s %s6.01 X 90%s, BOTH SIDES' % (U, CSK, U, '\u00b0'), 27, 40),
        note('top', (59.35, 12.55, 3.2), '0.3 x 45%s CHAMFER ON EVERY\nOUTSIDE EDGE' % '\u00b0', 15, 12),
    ],
    details=[
        dict(parent='front', label='B', center=(59.15, -0.8, 2.9), radius=1.25, scale=10, min_pg_r=2.5, at=(345, 105),
             dims=[('lin', (59.2, -0.8, 3.2), (59.5, -0.8, 3.2), 'h', 17, '0.3'),       # outside edge chamfer at the end, open
                   ('lin', (59.5, -0.8, 2.9), (59.5, -0.8, 3.2), 'v', 11, '0.3')]),     # space right of the section
    ])


# The two hole limits, accepted by Dan word for word as they print (the template's rules 58, 111); nothing else is accepted.
FB116_ACCEPTED = [{'item': 'tolerance beside a size: ' + t, 'by': 'DG', 'why': "Dan U7 a, 2027-01-01 (DECISIONS 'U6 a and U7 a')"} for t in (
    '\u23006.35 +0.08/-0 THRU \u2335 \u23006.95 X 90\u00b0, BOTH SIDES (sheet 2)',
    '9X \u23005.41 +0.08/-0 THRU \u2335 \u23006.01 X 90\u00b0, BOTH SIDES (sheet 2)')]


def _fb116(p):
    p.update(FB116_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['chamfers'] = False                            # display sheet: overall sizes only; the chamfers are sized on sheet 2
    p['view_at'] = {'top': (162, 165), 'front': (162, 100), 'right': (316, 100)}   # 238 long on the page: the right view moves out
    p['iso_at'] = (350, 185)                         # trimetric at 1:1, below the revision table: at the sheet scale there is no room
    p['iso_scale'] = 1
    p['dims'] = list(FB116_DISPLAY)
    p['notes'] = _strip_notes(p['notes'])
    p['accepted'] = [dict(a) for a in FB116_ACCEPTED]
    p['extra_sheets'] = [FB116_SHEET2]


# ---------------------------------------------------------------------------------------------------------------- FB-118
# Printed PA12 block, the STEP frame as drawn: X +-8.7 (17.4), Y +-6.8 (13.6), Z 0 - 36.5. Values from the rev 8 STEP B-rep, compared
# face by face with the models folder revE (2026-12-27, letter B). Body X -7.9 .. 8.7; a land 0.8 proud of the -X face (to X -8.7)
# from Z 4.0 to 28.0, full width. The top steps down 1.0 at X 5.05 (13.75 from the land face) to Z 35.5. From the top: a hex pocket
# 8.3 across flats (flats facing +-X), centre X -1.45 (7.25 from the land face), Y 0, floor Z 32.35 (4.15 deep), far flat at X 2.7
# (11.4); a slot 5.5 wide on Y 0, open at the -X face, round end R2.75 on the pocket centre (end at X 1.3 = 10.0), floor Z 28.7 (7.8 deep).
# Tolerances (rev C): all Dan's own, U1 a, 2026-12-28 (DECISIONS "U1 a"): the general block FB118_TOL (every other line is the template's)
# and four sizes with their own beside them. An ordinate carries one in its line's name (the template's rule 58), on the right of a view,
# where the value prints before the name.
FB118_TOL = ('DIMENSIONS ARE IN MILLIMETERS\nTOLERANCES:\n  X     ±0.3\n  X.X   ±0.3\n  X.XX  ±0.3\n  ANGLES ±1°\n'
             'INTERPRET PER ASME Y14.5-2018')
# The four, accepted by Dan word for word as they print (the template's rules 58, 111); nothing else is accepted.
FB118_ACCEPTED = [{'item': 'tolerance beside a size: ' + t, 'by': 'DG', 'why': "Dan U1 a, 2026-12-28 (DECISIONS 'U1 a')"} for t in (
    '36.5 +0/-0.3 TOP (sheet 1)', '35.5 +0/-0.3 STEP (sheet 2)', 'HEX POCKET 8.3 ±0.2 ACROSS FLATS (sheet 2)',
    'SLOT 5.5 ±0.2 WIDE, OPEN AT THE LAND SIDE ROUND END R2.75 ON THE POCKET CENTRE (sheet 2)')]
FB118_LAYOUT = dict(scale=2)
FB118_DISPLAY = [
    _o('front', 'u', 'below', (-8.7, -6.8, 4.0), [((8.7, -6.8, 0.0), 'SIDE')], origin_name='LAND'),
    _o('right', 'v', 'right', (8.7, 6.8, 0.0), [((5.05, 6.8, 36.5), '+0/-0.3 TOP')], origin_name='BOTTOM'),
    _o('right', 'u', 'below', (8.7, -6.8, 0.0), [((8.7, 6.8, 0.0), 'SIDE')], origin_name='SIDE'),
]
# Sheet 2 (3:1): the top view (every step along X, the pocket centre, the pocket and slot callouts) over section A-A through the
# pocket and the slot (Y 0) with the heights on its left, the step's on its right, beside it. The steps along X sit under the top
# view: under the section their lines would run down through the whole cut face.
FB118_SHEET2 = dict(
    notes=[], scale=3, hide_views=['right'], view_at={'top': (170, 221), 'front': (170, 112)},
    chamfers=False,                 # the engine reads the pocket flats the slot cuts short as chamfers: they are the hex
    section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
    dims=[
        _o('top', 'u', 'below', (-8.7, -6.8, 28.0), [((-7.9, -6.8, 36.5), 'FACE'), ((-1.45, 0.0, 32.35), 'CENTRE'),
                                                     ((2.7, -2.39, 32.35), 'FLAT'),
                                                     ((5.05, -6.8, 36.5), 'STEP')], origin_name='LAND'),
        _o('top', 'v', 'left', (-8.7, -6.8, 28.0), [((-1.45, 0.0, 32.35), 'CENTRE')],
           tier=2, origin_name='SIDE'),                 # tier 2: the labels clear the end of the A-A cut line
        note('top', (-0.74, 2.66, 28.7), 'SLOT 5.5 ±0.2 WIDE, OPEN AT THE LAND SIDE\nROUND END R2.75 ON THE POCKET CENTRE', -30, 24),
        note('top', (0.62, 3.6, 36.5), 'HEX POCKET 8.3 ±0.2 ACROSS FLATS', 30, 14),
        _o('front', 'v', 'left', (-7.9, 0.0, 0.0), [((-8.7, 0.0, 4.0), 'LAND'), ((-8.7, 0.0, 28.0), 'LAND'),
                                                    ((-7.9, 0.0, 28.7), 'SLOT'), ((1.3, 0.0, 32.35), 'POCKET')],
           origin_name='BOTTOM'),
        _o('front', 'v', 'right', (8.7, 0.0, 0.0), [((8.7, 0.0, 35.5), '+0/-0.3 STEP')], origin_name='BOTTOM'),
    ])


def _fb118(p):
    p.update(FB118_LAYOUT)
    p['overall'] = False
    p['max_hole_groups'] = 0
    p['ordinates'] = False
    p['hole_callouts'] = False
    p['chamfers'] = False                            # as sheet 2: the part has no chamfers
    p['dims'] = list(FB118_DISPLAY)
    _mjf(p)
    p['tol'] = FB118_TOL                             # after run_fb_rev8.finish() dropped the older spec's block
    p['accepted'] = [dict(a) for a in FB118_ACCEPTED]
    # Notes name only this part (Dan 2026-12-17 / 2026-12-22): no nut, no strap, no assembly number.
    p['notes'] = [PRINT_NOTE, INSPECT_NOTE.format(n=2)]
    p['iso_at'] = (340, 175)
    p['extra_sheets'] = [FB118_SHEET2]


APPLY = {'fb_power_base': _fb101, 'fb_power_pan': _fb102, 'fb_power_cover': _fb103, 'fb_logic_base': _fb105, 'fb_logic_pan': _fb106, 'fb_logic_cover': _fb107, 'fb_br_base': _fb108, 'fb_br_cover': _fb109, 'fb_bar_br': _fb111, 'fb_pad': _fb112, 'fb_barneg': _fb113, 'fb_barpos': _fb114, 'fb_strip1': _fb115, 'fb_strip2': _fb116, 'fb_nut_holder': _fb118}


def apply(key, p):
    f = APPLY.get(key)
    if f:
        f(p)
