"""ST185-FB-117 - POWER output copper C-strap (DECISIONS R155; O6 a, O7 a, O8 a 2026-12-27): drawing of the formed strap + its flat blank.

The formed strap is the Fusion model, one strap (cad/fusebox/rev8/Power_Strap_Out_CuC110_15x2_C.step, station 0 of the C-strap assembly
ST185-FB-119), moved to the strap frame: x = 0 at the top hole, + toward the web; z = 0 at the bottom leg underside. The flat blank is
made here with build123d from spec.strap_blank() (the same numbers the Fusion build uses), before the two bends; the template unfolds
the formed strap and compares the two.
Run through run_fb_rev8.py (key fb117), in WSL with the handbuilt-cad venv.

The drawing goes through the template's bent-bar flow (spec 'sheet_metal'): sheet 1 the formed strap (overall sizes), sheet 2 its formed
sizes on section A-A, then the template's own FLAT PATTERN sheet (every cut feature, bend lines, bend table). It names only this part
(DRAWING-RULES 86b, 106): the stud, the nut and the nut holder, and the stud press step, are on the assembly drawing ST185-FB-119.
Rev log: cad/fusebox/rev7/ST185-FB-117.REVLOG.md.

model_steps() also writes two model STEPs beside the rev log (FB117_MODEL_ONLY=1 writes only them):
  ST185-FB-117_model.step  - the formed strap and its flat blank, each with its PEM flush stud (spec.STRAP_STUD) at the lug end;
  ST185-FB-117_stages.step - the steps, one named solid per piece: S1 (y 0) blank with the stud below its hole, head side down; S2 (y -40)
      stud pressed flush; S3 (y -80) bent.
Claude Code, 2026-10-17; bare part, 2 x 15 bar 2026-12-27.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'cad', 'fusebox', 'src'))
import spec as S  # noqa: E402

S.use_rev(8)                   # before STRAP and strap_blank() are read below

_TK = os.environ.get('HANDBUILT_CAD') or os.path.expanduser('~/projects/handbuilt-cad')   # drawing engine (as run_one.py)
for _d in ('tools', 'tools/checks', 'tools/render', 'drawing'):
    sys.path.insert(0, os.path.join(_TK, _d))
sys.path.insert(0, HERE)
if os.environ.get('ST185_WORK'):
    os.chdir(os.environ['ST185_WORK'])
os.makedirs('previews', exist_ok=True)
import specs  # noqa: E402,F401  (title block project / drawn-by)
import part  # noqa: E402
from build123d import Box, Compound, Cylinder, Location, Pos, Rot, export_step, import_step  # noqa: E402

REV7 = os.path.join(REPO, 'cad', 'fusebox', 'rev7')
JOB = 'st185_fb117'
ST, BL, SD = S.STRAP, S.strap_blank(), S.STRAP_STUD
FX = 30.0                      # flat blank: its top end at x = FX, beside the formed strap in both views


STRAP_STEP = os.environ.get('FB117_STRAP_STEP') or os.path.join(REPO, 'cad', 'fusebox', 'rev8', 'Power_Strap_Out_CuC110_15x2_C.step')
ZT = S.POWER['bar_top'] - ST['z_bl']            # top of the top leg in the strap frame


def formed():
    """The strap of station 0 (the first station of the first row, build_fusion ami: IN row first) in the strap frame, x = sgn (X - x_out)."""
    sols = import_step(STRAP_STEP).solids()
    assert len(sols) == 1, 'one part, one solid: %d in %s' % (len(sols), STRAP_STEP)
    px, py = S.PLACE['POWER']
    sgn = -1 if S.AMI_SLOTS['IN'] else +1
    x0 = S.POWER['x_bar'] + sgn * (S.AMI_IN_OFF + S.AMI['c']) + px
    s = sols[0].moved(Location((-x0, -(S.AMI_Y0 + py), -ST['z_bl'])))
    s = s if sgn > 0 else Rot(0, 0, 180) * s
    b = s.bounding_box()
    got = (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z)
    want = (ST['lug'] - SD['edge'], ST['web'][1] + ST['lip'], -ST['w'] / 2, ST['w'] / 2, 0.0, ZT)
    assert all(abs(g - w) < 0.02 for g, w in zip(got, want)), 'strap not in its frame: %s, want %s' % (got, want)
    return s


def flat():
    L, w, t = BL['length'], BL['w'], BL['t']
    b = Pos(FX + L / 2, 0, t / 2) * Box(L, w, t)
    for xh, dh in ((BL['pem_top'], BL['hole_top']), (BL['pem_bottom'], BL['hole_lug'])):    # N37: 5.5 clearance (top), 5.0 FHS stud (lug)
        b -= Pos(FX + xh, 0, t / 2) * Cylinder(dh / 2, t + 2)
    for sy in (1, -1):
        k0, k1 = BL['kerf']['x']
        ya, yb = BL['kerf']['y']
        b -= Pos(FX + (k0 + k1) / 2, sy * (ya + yb) / 2, t / 2) * Box(k1 - k0, yb - ya, t + 2)
        n0, n1 = BL['notch']['x']
        ya, yb = BL['notch']['y']
        b -= Pos(FX + (n0 + n1) / 2, sy * (ya + yb + 1) / 2, t / 2) * Box(n1 - n0, yb - ya + 1, t + 2)
        lo = BL['low_from']
        b -= Pos(FX + (lo + L) / 2 + 0.5, sy * (BL['w_low'] / 2 + 0.45), t / 2) * Box(L - lo + 1, 0.9, t + 2)
    return b


def stud(x, y, z_face, out):
    """PEM flush-head stud (spec.STRAP_STUD), head flush in the face at z_face (its head sits in the copper and is not drawn); the shank runs
    L along `out` (+1 / -1 in z) through the 5.0 hole and out of the other face."""
    return Pos(x, y, z_face + out * SD['L'] / 2) * Cylinder(SD['d'] / 2, SD['L'])


def flat_stud(x_top, y=0.0, drop=0.0):
    """The lug-end stud on a flat blank whose top end is at x_top: head flush in the underside (= the inside of the C), shank up; drop =
    gap below (loose, before pressing)."""
    return stud(x_top + BL['pem_bottom'], y, -drop, +1)


def formed_stud():
    """The lug-end stud on the formed strap (strap frame): head flush in the bottom leg's inside face (z t), shank down under the leg."""
    return stud(ST['lug'], 0.0, ST['t'], -1)


def blank(x_top, y=0.0, extra=0.0):
    """flat() moved to (x_top, y); extra = length left on at the top end (the as-cut blank)."""
    b = flat().moved(Location((x_top - FX, y, 0)))
    if extra:
        b += Pos(x_top - extra / 2, y, BL['t'] / 2) * Box(extra, BL['w'], BL['t'])
    return b


def named(shape, name):
    shape.label = name
    return shape


def model_steps():
    """Write ST185-FB-117_model.step and ST185-FB-117_stages.step into <work>/src/st185_fb117 and beside the Fusion STEP."""
    src = os.path.join('src', JOB)
    os.makedirs(src, exist_ok=True)
    parts = [named(formed(), 'STRAP_FORMED'), named(formed_stud(), 'STUD_%s_FORMED' % SD['pn'])]
    parts += [named(flat(), 'BLANK_FINISHED'), named(flat_stud(FX), 'STUD_%s_FLAT' % SD['pn'])]
    mdl = os.path.join(src, 'ST185-FB-117_model.step')
    export_step(Compound(children=parts, label='ST185-FB-117'), mdl)
    st = [named(blank(FX, 0.0), 'S1_BLANK'), named(flat_stud(FX, 0.0, drop=15.0), 'S1_STUD_LOOSE')]
    st += [named(blank(FX, -40.0), 'S2_BLANK'), named(flat_stud(FX, -40.0), 'S2_STUD_PRESSED')]
    st += [named(formed().moved(Location((0, -80.0, 0))), 'S3_STRAP_BENT'), named(formed_stud().moved(Location((0, -80.0, 0))), 'S3_STUD')]
    stg = os.path.join(src, 'ST185-FB-117_stages.step')
    export_step(Compound(children=st, label='ST185-FB-117 stages'), stg)
    for f in (mdl, stg):
        shutil.copy(f, os.path.join(REV7, os.path.basename(f)))
    # the drawing's own model: the formed strap alone, in the strap frame (the flat blank goes to the template as sheet_metal 'flat')
    frm = os.path.join(src, 'ST185-FB-117_formed.step')
    export_step(named(formed(), 'STRAP_FORMED'), frm)
    return frm, stg


PROCESS = 'saw, mill, press_brake'     # also read by run_fb_rev8.how_made() for the parts list of an assembly
# General tolerance block: Dan's own values (O9 a, 2026-12-28, DECISIONS "O9 a (second card)"); every other line is the template's.
TOL = ('DIMENSIONS ARE IN MILLIMETERS\nTOLERANCES:\n  X     ±0.5\n  X.X   ±0.25\n  X.XX  ±0.15\n  ANGLES ±1°\n'
       'INTERPRET PER ASME Y14.5-2018')
# Accepted by the engineer (the template's rules 58, 111; DECISIONS "V1 a"): the stud hole callout on the FLAT PATTERN sheet, word for word.
ACCEPTED = [{'item': 'tolerance beside a size: ⌀5.0 +0.08/0 THRU (sheet 3)', 'by': 'DG',
             'why': "Dan V1 a, 2026-12-28: the stud maker's hole size for the press-in stud FHS-M5-10 (DECISIONS 'V1 a')"}]


def spec(mdl):
    """The bent-bar flow of the handbuilt-cad template (DRAWING-RULES 74 - 86b, flat bar stock). Feature names by this part's shape only
    (Dan 2026-12-22). Hole, slot and lip sizes are on the FLAT PATTERN sheet only (rules 80, 81). No 'mode' and no 'accepted' in
    'sheet_metal': the template's bend checks have to pass on their own (rule 99). The one line the spec accepts is ACCEPTED, above."""
    from specs_inspect import _o
    x0 = -ST['top_in']
    xwo, xlip = ST['web'][1], ST['web'][1] + ST['lip']
    xbl0 = ST['lug'] - SD['edge']
    hw, hl, hn = BL['w'] / 2, BL['w_low'] / 2, ST['neck'] / 2
    ro = ST['ri'] + ST['t']
    b1, b2 = BL['bend_centres']
    # sheet 2 (3:1): the top view carries the cut line; section A-A (y 0) gives each leg from its end to the web's outside face (formed
    # sizes go to the outside surfaces, DRAWING-RULES 79). The overall sizes are on sheet 1 and are not repeated.
    formed2 = dict(
        notes=[], scale=3, hide_views=['right'], view_at={'top': (215, 230), 'front': (215, 119)}, chamfers=False,
        section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
        dims=[
            _o('front', 'u', 'below', (xbl0, 0.0, 0.0), [((xwo, 0.0, ro), 'WEB')], origin_name='LEG END'),
            _o('front', 'u', 'above', (x0, 0.0, ZT), [((xwo, 0.0, ZT - ro), 'WEB')], origin_name='LEG END'),
        ])
    return dict(project=specs.PROJECT_NAME, job=JOB, file=mdl, process=PROCESS, offset=(0, 0, 0),
                auto_align=False, pn='ST185-FB-117', rev='G', scale=2, units='mm', tol=TOL, accepted=ACCEPTED,
                title='POWER OUTPUT C-STRAP 2 x 15',
                ordinates=False, overall=False, max_hole_groups=0, hole_callouts=False, chamfers=False,
                source='Power_Strap_Out_CuC110_15x2_C.step', hidden=False, revlog=os.path.join(REV7, 'ST185-FB-117.REVLOG.md'),
                # the template fills MATERIAL (thickness x width from the flat, FLAT BAR) and the bend / flat pattern notes
                sheet_metal=dict(
                    material='c110', stock='bar', cut='machined', flat=flat(), radius=ST['ri'], k=ST['k'], spec='TINNED',
                    flat_scale=4, bend_table_at=(270, 92),      # 4:1: the B1 tag stands clear inside the slot; the table goes under the view
                    # bend centre lines on the flat blank (its top face = the outside of the C, so both legs fold away from the viewer);
                    # bend 1 crosses the neck only, the two lips beside it stay flat
                    bends=[dict(id='B1', p0=(FX + b1, -hn), p1=(FX + b1, hn), dir='DOWN', angle=90),
                           dict(id='B2', p0=(FX + b2, -hl), p1=(FX + b2, hl), dir='DOWN', angle=90)]),
                hole_text={('Z', BL['hole_lug']): '⌀%.1f +0.08/0 THRU' % BL['hole_lug']},
                iso_scale=2, iso_at=(365, 138),      # the trimetric at the sheet scale, clear of the rev log and title block
                dims=[          # sheet 1: overall sizes only
                    _o('front', 'u', 'below', (xbl0, -hl, 0.0), [((xlip, -hw, ZT - ST['t']), 'LIP')], origin_name='LEG END'),
                    _o('front', 'v', 'left', (xbl0, -hl, 0.0), [((x0, -hw, ZT), 'TOP')], origin_name='BOTTOM'),
                    _o('right', 'u', 'above', (xlip, -hw, ZT), [((xlip, hw, ZT), 'SIDE')], origin_name='SIDE'),   # above: clear of the web
                ],
                notes_add=['MILL THE SLOTS AND DRILL THE HOLES ON THE FLAT BLANK. DO NOT REMOVE THE TIN.',
                           'BEND B1 ON THE NECK ONLY: THE TWO LIPS STAY FLAT.'],
                extra_sheets=[formed2])


def main():
    mdl, stg = model_steps()
    if os.environ.get('FB117_MODEL_ONLY'):
        print('model only:', mdl, stg)
        return
    sp = spec(mdl)
    os.makedirs('out/' + JOB, exist_ok=True)
    stats = part.make_part(sp, 'out/%s/ST185-FB-117.pdf' % JOB, 'out/%s/ST185-FB-117.dxf' % JOB, 'previews/ST185-FB-117')
    print('OK', stats)


if __name__ == '__main__':
    main()
