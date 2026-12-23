"""ST185-FB-117 - POWER output copper C-strap (DECISIONS R155, N14 = B): shop drawing of the formed strap + its flat blank.

The formed strap is the Fusion model (cad/fusebox/rev7/Power_Strap_Out_CuC110_15x3_C.step, 14 identical straps; the OUT-row JB1 one is
taken and moved to the strap frame: x = 0 at the AMI ear stud (top PEM), + toward the web; z = 0 at the bottom leg underside). The flat
blank to its right is made here with build123d from spec.strap_blank() (the same numbers the Fusion build uses), finished length, before
the two bends. Both go into one drawing model (<work>/src/st185_fb117/ST185-FB-117_model.step; a copy beside the Fusion STEP).
Run in WSL with the handbuilt-cad venv, from the repo root:

    ST185_WORK=<work dir> ~/projects/handbuilt-cad/.venv/bin/python cad/drawings/run_fb117.py

-> <work>/out/st185_fb117/ST185-FB-117.pdf / .dxf, <work>/previews/ST185-FB-117_sh<n>.png. Since 2026-12-23 the drawing goes through
the template's bent-bar flow (spec 'sheet_metal', handbuilt-cad 0116): formed sheets, the template's FLAT PATTERN sheet, then the step
sheet (handbuilt-cad DRAWING-RULES 31) = 2 steps: stud pressed in on the flat blank, then bent. The top nut and holder go in on
the C-strap assembly drawing ST185-FB-119, and
the built strap drops into its well on ST185-FB-100P (Dan 2026-12-16: the C-strap is its own subassembly). Rev log: cad/fusebox/rev7/ST185-FB-117.REVLOG.md.
FB117_MODEL_ONLY=1 writes the two model STEPs only (R196 / R197: models first, drawings after):
  ST185-FB-117_model.step  - the formed strap and its flat blank, each with its PEM FHS-M5-12 flush stud at the lug end (N37, 2026-10-19);
  ST185-FB-117_stages.step - the steps, one named solid per piece: S1 (y 0) blank with the stud below its hole, head side down; S2 (y -40)
      stud pressed flush; S3 (y -80) bent.
The stud is built from PEM Bulletin FH p. FH-5 (spec.STRAP_STUD), the nut from DIN 934, the holder from spec.NUT_HOLDER (as build_fusion).
Claude Code, 2026-10-17; nuts + stages 2026-10-18.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'cad', 'fusebox', 'src'))
import spec as S  # noqa: E402

_TK = os.environ.get('HANDBUILT_CAD') or os.path.expanduser('~/projects/handbuilt-cad')   # drawing engine (as run_one.py)
for _d in ('tools', 'tools/checks', 'tools/render', 'drawing'):
    sys.path.insert(0, os.path.join(_TK, _d))
sys.path.insert(0, HERE)
if os.environ.get('ST185_WORK'):
    os.chdir(os.environ['ST185_WORK'])
os.makedirs('previews', exist_ok=True)
import specs  # noqa: E402,F401  (title block project / drawn-by)
import part  # noqa: E402
from build123d import Box, Compound, Cylinder, Location, Pos, RegularPolygon, Rot, export_step, extrude, import_step  # noqa: E402

REV7 = os.path.join(REPO, 'cad', 'fusebox', 'rev7')
JOB = 'st185_fb117'
ST, BL, SD, TN, NH = S.STRAP, S.strap_blank(), S.STRAP_STUD, S.STRAP_TOP_NUT, S.NUT_HOLDER
FX = 30.0                      # flat blank: its top end at x = FX, beside the formed strap in both views


# Rev 8 (Dan 2026-12-16): the strap STEP is the one strap of the C-strap assembly (ST185-FB-119), at station 0; run_fb_rev8.py points
# FB117_STRAP_STEP at the rev 8 copy. The older 14-strap STEP is still read the old way.
STRAP_STEP = os.environ.get('FB117_STRAP_STEP') or os.path.join(REV7, 'Power_Strap_Out_CuC110_15x3_C.step')


def formed():
    sols = import_step(STRAP_STEP).solids()
    px, py = S.PLACE['POWER']
    if len(sols) == 1:    # station 0 = the first station of the first row (build_fusion ami: IN row first); strap frame x = sgn (X - x_out)
        sgn = -1 if S.AMI_SLOTS['IN'] else +1
        x0 = S.POWER['x_bar'] + sgn * (S.AMI_IN_OFF + S.AMI['c']) + px
        s = sols[0].moved(Location((-x0, -(S.AMI_Y0 + py), -ST['z_bl'])))
        return s if sgn > 0 else Rot(0, 0, 180) * s
    y_jb1 = S.AMI_Y0 + [n for n, _a in S.AMI_ROWS['OUT']].index('JB1') * S.AMI_PITCH + py
    x_out = S.POWER['x_bar'] + S.AMI_IN_OFF + S.AMI['c'] + px

    def ctr(s):
        b = s.bounding_box()
        return (b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2
    s = min(sols, key=lambda s_: abs(ctr(s_)[1] - y_jb1) + (0 if ctr(s_)[0] > x_out - 20 else 1e3))
    return s.moved(Location((-x_out, -y_jb1, -ST['z_bl'])))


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
    """PEM FHS-M5-12 flush-head stud, head flush in the face at z_face (its head sits in the copper and is not drawn); the shank runs
    L along `out` (+1 / -1 in z) through the 5.0 hole and out of the other face."""
    return Pos(x, y, z_face + out * SD['L'] / 2) * Cylinder(SD['d'] / 2, SD['L'])


def flat_stud(x_top, y=0.0, drop=0.0):
    """The lug-end stud on a flat blank whose top end is at x_top: head flush in the underside (= the inside of the C), shank up; drop =
    gap below (loose, before pressing)."""
    return stud(x_top + BL['pem_bottom'], y, -drop, +1)


def formed_stud():
    """The lug-end stud on the formed strap (strap frame): head flush in the bottom leg's inside face (z t), shank down under the leg."""
    return stud(ST['lug'], 0.0, ST['t'], -1)


def top_nut(dx=0.0):
    """DIN 934 M5 top nut (RS 527-268) under the top leg at the ear stud, flats facing +-x, its top on the copper; dx = pulled out of the C."""
    zn = S.POWER['bar_top'] - ST['z_bl'] - ST['t']
    n = Pos(dx, 0, zn - TN['m'] / 2) * extrude(RegularPolygon(TN['s'] / 2, 6, major_radius=False, rotation=30), TN['m'] / 2, both=True)
    return n - Pos(dx, 0, zn - TN['m'] / 2) * Cylinder(2.5, TN['m'] + 2)


def holder(dx=0.0):
    """The printed top-nut holder (Power_NutHolder_PA12_printed, build_fusion nut_holder) in the strap frame, dx = pulled out of the C."""
    zn, zb = S.POWER['bar_top'] - ST['z_bl'] - ST['t'], ST['t']
    xo, xb_ = -(SD['edge'] - ST['lug']), ST['web'][0] - ST['ri'] - NH['bend_clr']
    col = Pos(dx + (xo + xb_) / 2, 0, (zb + zn) / 2) * Box(xb_ - xo, 2 * NH['y_half'], zn - zb)
    col += Pos(dx + (xo + ST['web'][0]) / 2, 0, sum(NH['web_z']) / 2 - ST['z_bl']) * Box(ST['web'][0] - xo, 2 * NH['y_half'], NH['web_z'][1] - NH['web_z'][0])
    zp = zn - TN['m'] - NH['clr']
    col -= Pos(dx, 0, (zp + zn + 1) / 2) * extrude(RegularPolygon(TN['s'] / 2 + NH['clr'], 6, major_radius=False, rotation=30), (zn + 1 - zp) / 2, both=True)
    zr = zp - NH['bore_below']
    col -= Pos(dx, 0, (zr + zn) / 2) * Cylinder(NH['bore'] / 2, zn - zr)
    col -= Pos(dx + (xb_ + 1.0) / 2, 0, (zr + zn) / 2) * Box(xb_ + 1.0, NH['bore'], zn - zr)
    return col


def blank(x_top, y=0.0, extra=0.0):
    """flat() moved to (x_top, y); extra = length left on at the top end (the as-cut blank)."""
    b = flat().moved(Location((x_top - FX, y, 0)))
    if extra:
        b += Pos(x_top - extra / 2, y, BL['t'] / 2) * Box(extra, BL['w'], BL['t'])
    return b


def base_at_strap():
    """The POWER base (FB-101) cut down to the block round the OUT-row JB1 well, in the strap frame (as formed()): sheet 2, step 4."""
    b = import_step(os.path.join(REV7, 'Power_Base_PA12_printed.step')).solids()[0]
    px, py = S.PLACE['POWER']
    y_jb1 = S.AMI_Y0 + [n for n, _a in S.AMI_ROWS['OUT']].index('JB1') * S.AMI_PITCH + py
    x_out = S.POWER['x_bar'] + S.AMI_IN_OFF + S.AMI['c'] + px
    b = b.moved(Location((-x_out, -y_jb1, -ST['z_bl'])))
    keep = Pos(10.0, 0, 5.0) * Box(56.0, 2 * S.AMI_PITCH - 4.0, 40.0)     # the well, below the deck top
    return b.intersect(keep).solids()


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
    # N37: nothing is trimmed any more (no clinch nut at the top end); steps: stud beside its hole, stud pressed, bent, top nut + holder in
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


# How the model problems are handled (handbuilt-cad DRAWING-RULES 99): None = the engine stops and lists them, and Dan picks on a card
# (fix the model first, 'draft' or 'override'). FB117_SM_MODE=draft draws the DRAFT sheet set that numbers each problem on the flat
# pattern, to show him; it is never registered as the drawing.
SM_MODE = None


def spec(mdl):
    """The bent-bar flow of the handbuilt-cad template (DRAWING-RULES 74 - 86, flat bar stock since 0116): sheet 1 the formed strap
    (display, overall sizes), sheet 2 its formed sizes as ordinates on a section, then the template's own FLAT PATTERN sheet (every
    cut feature from the blank's 0,0, bend lines, bend table) and the stud press step sheet (Dan 2026-12-16). The strap frame: x 0 at
    the top hole, + toward the web; z 0 at the bottom leg underside. Feature names by this part's shape only (Dan 2026-12-22)."""
    from specs_inspect import _o
    x0 = -ST['top_in']
    zt = S.POWER['bar_top'] - ST['z_bl']            # top of the top leg in the strap frame (40.5)
    xwo, xlip = ST['web'][1], ST['web'][1] + ST['lip']
    xbl0 = ST['lug'] - SD['edge']
    hw, hl, hn = BL['w'] / 2, BL['w_low'] / 2, ST['neck'] / 2
    ro = ST['ri'] + ST['t']
    b1, b2 = BL['bend_centres']
    # sheet 2 (3:1): the top view carries the cut line; section A-A through both holes (y 0) gives every formed size from the end of
    # the leg it sits on, to the web's outside face (formed sizes go to the outside surfaces, DRAWING-RULES 79). The overall sizes are
    # on sheet 1 and are not repeated.
    formed2 = dict(
        notes=[], scale=3, hide_views=['right'], view_at={'top': (185, 226), 'front': (185, 113)}, chamfers=False,
        section=dict(slot='front', origin=(0, 0.0, 0), label='A-A'),
        dims=[
            _o('front', 'u', 'below', (xbl0, 0.0, 0.0), [((ST['lug'], 0.0, 0.0), 'HOLE'), ((xwo, 0.0, ro), 'FACE')], origin_name='END'),
            _o('front', 'u', 'above', (x0, 0.0, zt), [((0.0, 0.0, zt), 'HOLE'), ((xwo, 0.0, zt - ro), 'FACE')], origin_name='END'),
        ])
    sp = dict(project=specs.PROJECT_NAME, job=JOB, file=mdl, process='saw, press_brake', offset=(0, 0, 0),
              rotate=[], pn='ST185-FB-117', rev='E', scale=2, units='mm',
              title='POWER OUTPUT C-STRAP 3 x 15',
              ordinates=False, overall=False, max_hole_groups=0, hole_callouts=False, chamfers=False,
              source='Power_Strap_Out_CuC110_15x3_C.step', hidden=False, revlog=os.path.join(REV7, 'ST185-FB-117.REVLOG.md'),
              # the template fills MATERIAL (thickness x width from the flat, FLAT BAR, the bar's own spec), the tolerance block (sawn
              # and drilled blank + press brake) and the bend / flat pattern notes; the bar is the one bought, so no standard is named
              sheet_metal=dict(
                  material='copper', stock='bar', cut='saw', flat=flat(), radius=ST['ri'], k=ST['k'],
                  spec='TINNED', mode=os.environ.get('FB117_SM_MODE') or SM_MODE,
                  callout_off={'5.5': (-8, 31)},          # clear of bend line B1 and its ordinate
                  problems_at=(262, 190),                 # draft only: the problem list sits under the bend table
                  flat_notes_add=['THE ⌀%.1f HOLE IS +0.08/0.' % BL['hole_lug']],
                  # bend centre lines on the flat blank (its top face = the outside of the C, so both legs fold away from the viewer);
                  # bend 1 crosses the centre tongue only, the two lips beside it stay flat
                  bends=[dict(id='B1', p0=(FX + b1, -hn), p1=(FX + b1, hn), dir='DOWN', angle=90),
                         dict(id='B2', p0=(FX + b2, -hl), p1=(FX + b2, hl), dir='DOWN', angle=90)]),
              dims=[          # sheet 1: overall sizes only
                  _o('front', 'u', 'below', (xbl0, -hl, 0.0), [((xlip, -hw, zt - ST['t']), 'END')], origin_name='END'),
                  _o('front', 'v', 'left', (xbl0, -hl, 0.0), [((x0, -hw, zt), 'TOP')], origin_name='BOTTOM'),
                  _o('right', 'u', 'above', (xlip, -hw, zt), [((xlip, hw, zt), 'SIDE')], origin_name='SIDE'),   # above: clear of the web
              ],
              # the template's notes 1 - 3 (material, bends and outside sizes, flat pattern and K) stay; its grain note goes (a bar
              # is always bent across its length), and the notes block has no room for more than these three
              notes_edit={4: ''},
              notes_add=[
                  'BAR: BOPAODAO B09Z7NBLDK. DRILL ON THE FLAT BLANK. DO NOT REMOVE THE TIN.',
                  'BEND B1 ON THE CENTRE TONGUE ONLY: THE TWO LIPS STAY FLAT.',
                  'PRESS THE STUD IN BEFORE THE BENDS (STEP SHEET). FIRST PART: THE STUD MUST HOLD AN M5 NUT AT 6 N·m WITHOUT TURNING.',
              ],
              extra_sheets=[formed2],
              stage_items=[
                  dict(item=1, pn='ST185-FB-117', desc='C-STRAP', shapes=[formed()]),
                  dict(item=2, pn=SD['pn'], desc='FLUSH-HEAD STUD M5 X 0.8', shapes=[formed_stud()]),
              ],
              stage_sheets=[[
                  dict(no=1, title='PRESS THE STUD IN FROM THE INSIDE FACE', subtitle='FLAT BLANK, EXPLODED (NOT TO SCALE)',
                       custom=[(1, flat(), (0, 0, 0)), (2, flat_stud(FX), (0, 0, -15.0))]),
                  dict(no=2, title='STUD FLUSH, THEN BEND 2 x 90 DEG', subtitle='NOTHING IS TRIMMED (NOT TO SCALE)',
                       custom=[(1, formed(), (0, 0, 0)), (2, formed_stud(), (0, 0, 0))]),
              ]])
    return sp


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
