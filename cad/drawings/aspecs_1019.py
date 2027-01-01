"""2026-10-19 assembly drawing pass (DECISIONS R184 - R197) on top of aspecs.py: ST185-VRC-100, ST185-CSB3-100, ST185-DRB-100, the
three the 2026-10-18 pass held for the real connector models (#331: TE HD34-24-33PE, CNLINKO LP-16, TE DRB12 / DRBF-1A / DRB16).
Drawing-only on top of the merged models (R196): plain machinist notes (R191 / R192 / R195, no envelope wording R184, no pin /
socket note R185), primary-only balloons in the assembled views (R193), hidden screws ballooned in an exploded view (R186 / R194).
Claude Code, 2026-10-19."""
import aspecs
from aspecs_1018 import _by, UNDER, _term_item_for
from specs_1018 import TOL

REV = {'ST185-VRC-100': 'H', 'ST185-CSB3-100': 'G', 'ST185-DRB-100': 'D'}
LID = 'FIT THE 4 M3 LID SCREWS A LITTLE AT A TIME, CRISS-CROSS. THE LID SITS ON THE PRINTED RIM.'


def vrc():
    sp = aspecs.ASM['vrc']()
    it = sp['items']
    for i in it:
        if i['item'] in (1, 2):
            i['primary'] = True
    sp['notes'] = ['QTY 2 ASSEMBLIES PER CAR (FRONT + REAR).', LID, 'THE LP-16 REAR NUTS HOLD THE SOCKETS.']
    sp.update(tol=TOL, rev=REV['ST185-VRC-100'])
    return sp


def csb3():
    sp = aspecs.ASM['csb3']()
    it = sp['items']
    for i in it:
        if i['item'] in (1, 2):
            i['primary'] = True
    for i in it:
        i['desc'] = i['desc'].replace(' (R133)', '')     # no rule numbers on the drawing (R195)
    for st in sp['stage_sheets'][0]:
        st.pop('note', None)
        if st['no'] == 2:       # the HD34 flange sits under the lid: it goes in from below
            st.update(title='HD34 RECEPTACLE UP INTO THE LID', subtitle='EXPLODED, SEEN FROM BELOW (NOT TO SCALE)', view=UNDER,
                      move=[(4, (0, 0, -55))])
    sp['notes'] = [LID]
    sp.update(tol=TOL, rev=REV['ST185-CSB3-100'])
    return sp


def drb():
    sp = aspecs.ASM['drb']()
    it = sp['items']
    for i in it:
        if i['item'] in (1, 4):
            i['primary'] = True
    sp['notes'] = ['THE PLATE BOLTS TO THE FIREWALL WITH 10 M5 SCREWS INTO ITS TAPPED HOLES.',
                   'FLANGE SCREWS: 2.26-2.82 N·m (20-25 IN-LB). JACKSCREW: TURN IT WITH AN M8 HEX SOCKET TO 3.38-3.95 N·m (30-35 IN-LB).']
    sp.update(tol=TOL, rev=REV['ST185-DRB-100'])
    return sp


ASM = {'vrc': vrc, 'csb3': csb3, 'drb': drb}


# ---------- ST185-FB-100P POWER box (Dispatch 2026-10-19: the C-strap set after #330 / R199; held in the 10-18 pass) ----------
import numpy as np
import fb_labels as L

_SKIP = ('ST185-FB-101', 'ST185-FB-102', 'ST185-FB-103')     # never the leader target of a label


def _nearest(items, at, only=None, plan=False):
    """BOM item whose solid is nearest the point `at` (distance to the solid's bounding box), among items with shapes.
    plan: in plan view only (X, Y), for a point whose height is not the part's own."""
    p = np.array(at, float)
    best = (1e9, None)
    for it in items:
        if not it.get('shapes') or it['pn'] in _SKIP or (only and not any(k in it['pn'] + '|' + it['desc'] for k in only)):
            continue
        for s in it['shapes']:
            b = s.bounding_box()
            lo, hi = np.array(tuple(b.min)), np.array(tuple(b.max))
            d = np.linalg.norm(np.maximum(0, np.maximum(lo - p, p - hi))[:2 if plan else 3])
            if d < best[0]:
                best = (d, it['item'])
    return best[1]


# Where on its own terminal or lug a wire label's arrow lands (model X, Y from the wire end), so that no two leaders cross (Dan: no
# crossing leaders; the template orders a column of labels by the height of their tips). Never another part. Labels not listed: the wire end.
_TIP = {'POWER box NEG bar, GND stud > ECU power ground splice': (7.26, -2.06),
        'POWER box NEG bar, GND ID stud': (2.17, -7.33), 'POWER box NEG bar, GND IG stud': (1.62, -7.84),
        'K-EFI 30': (3.18, -0.23), 'K-FAN 30': (3.18, -0.23), 'K-FAN2 30': (3.17, 1.40),
        'K-EFI 86': (2.28, -0.40), 'K-FAN 86': (2.28, -0.40), 'K-FAN2 86': (2.29, 0.81)}


def _tip(w):
    d = _TIP.get(w['text']) or _TIP.get(w['text'].split(' > ')[0])
    return dict(w, at=(w['at'][0] + d[0], w['at'][1] + d[1], *w['at'][2:])) if d else w


def _box_step(prefix):
    """One box's own assembly STEP, written to the work folder from the model's STEP (that one holds all three boxes, and the template's
    check wants every sub-assembly in the file on this box's parts list). Left out: the other boxes, and the terminals drawn in
    spare seats as a fit check (`_spare`: reference bodies, not bought, so on no parts list; .claude/rules/cad-part-info.md)."""
    from build123d import Compound, export_step, import_step
    root = import_step('src/st185_fusebox_rev8/ST185_fusebox_rev8_assembly.step')
    while len(root.children) == 1:
        root = root.children[0]
    keep = [c for c in root.children if c.label.startswith(prefix) and not c.label.endswith('_spare')]
    out = 'src/%sbox_only.step' % prefix
    export_step(Compound(label=prefix + 'box', children=keep), out)
    return out


def fb_power():
    sp = aspecs.ASM['fb_power']()
    it = sp['items']
    base, cover, pan = (_by(it, pn=p) for p in ('ST185-FB-101', 'ST185-FB-103', 'ST185-FB-102'))
    strap = _by(it, pn='ST185-FB-119')      # Dan 2026-12-16: the C-strap is one subassembly item (strap, stud, top nut, holder)
    for i in (base, cover):
        i['primary'] = True
    sp['iso_balloons'] = {'open': [base['item'], strap['item']]}
    fuses = [dict(item=_nearest(it, f['at'], ('AMI-', 'ATM-') if f.get('kind') != 'ATM' else ('ATM-',)), at=f['at'], text=f['text'])
             for f in L.power_fuse_labels()]
    relays = [dict(item=_nearest(it, r['at'], ('1414', '1393304', 'RELAY')), at=r['at'], text=r['text']) for r in L.power_relay_labels()]
    wires = L.power_wire_labels()
    top = [dict(w, item=_nearest(it, w['at'], ('6R8', '2R8', 'NSF-M8', 'NHX-M8', 'HHB-M8'))) for w in wires if w['side'] == 'top']
    bot = [w for w in wires if w['side'] == 'bottom']
    tif = _term_item_for(it, ('280756-4', '280755-4', '42281-1', '1-968849-1', '1-968851-1'), 'POWER')   # rev 8: no terminal bodies
    # in plan: the small 85 / 86 terminals sit higher than the 30 / 87 ones, so by 3D distance their wires pointed at a 30 / 87 terminal.
    # '+12 V' prints as '12 V': the drawing template reads a '+' before a number as a typed tolerance (its rule 58)
    term = [dict(w, text=w['text'].replace('+12 V', '12 V'),
                 item=_nearest(it, w['at'], ('28075', '42281', '9688'), plan=True) or tif(w['at'][0], w['at'][1]))
            for w in bot if not w['text'].startswith('AMI')]
    term = [w for w in term if w['item'] is not None]
    lugs = [dict(w, item=_nearest(it, w['at'], ('2R5', '3R5', '36161', 'NSF-M5', 'ST185-FB-119'))) for w in bot if w['text'].startswith('AMI')]
    hide_under = [cover['item'], pan['item']]
    sp['label_views'] = [
        dict(title='WHAT EACH FUSE AND RELAY FEEDS (COVER OFF)', view='top', hide=[cover['item']], labels=fuses + relays),
        dict(title='HARNESS WIRES AT THE BUS STUDS (COVER OFF)', view='top', hide=[cover['item']], text_h=1.8, wires=[_tip(w) for w in top]),
        # rev 8 (Dan A16 a): no ACPS fuse and no heater relay R1 (a spare; its R123 clip FB-104 is retired, A86 a), so no ACPS wires
        dict(title='HARNESS WIRES AT THE C-STRAP LUGS - SEEN FROM BELOW, BELLY PAN OFF', view='bottom',
             hide=hide_under, text_h=1.8, wires=lugs),
        dict(title='HARNESS WIRES AT THE RELAYS - SEEN FROM BELOW, BELLY PAN OFF', view='bottom',
             hide=hide_under, text_h=1.8, wires=[_tip(w) for w in term]),
    ]
    for st in sp['stage_sheets'][0]:
        st['title'] = st['title'].replace(' (NOTE 4)', '')
        if st['title'].startswith('TERMINALS'):     # they go in from under the deck: show the step from below (as FB-100L)
            st.update(view=UNDER, subtitle='EXPLODED, SEEN FROM BELOW', balloon_base=[])
    sp['notes'] = ['SIZES IN BRACKETS ARE FOR REFERENCE. {sheets:label:1..label:4}: WHAT EACH FUSE AND RELAY FEEDS AND THE HARNESS WIRE AT EACH END.',
                   'NEG STUDS: HEX NUT ON A SPLIT WASHER. AMI EAR SCREWS: ON A NORD-LOCK PAIR. FASTENERS ARE SR FASTENERS PARTS.',
                   'M5 BOLTS AND NUTS: 4 N·m MAX (AMI FUSE SHEET).',
                   'C-STRAPS: BUILD EACH AS DRAWING ST185-FB-119, THEN PUSH IT STRAIGHT DOWN INTO ITS WELL UNTIL THE HOOKS CLICK.',
                   'TERMINALS GO UP FROM UNDER THE DECK UNTIL THE LANCE CLICKS; TUG THE WIRE TO CHECK (TE 114-2025 3.6, 114-20021 3.7).',
                   'TIE THE HARNESS NO CLOSER THAN 38 mm UNDER THE DECK; NO SHARP BENDS AT THE DECK (TE 114-20021 3.7 C).']
    st = sp['stage_sheets'][0]          # steps 3 and 4 move 10+ parts each: each gets a full sheet so the balloons spread (R188)
    # step 4 balloons only the parts it adds (the top nut is inside the C-strap assembly now, Dan 2026-12-16)
    st[3]['balloon_base'] = []          # (with base balloons too, the crowded step had no room for the Nord-Lock and M5 nut balloons)
    # step 5: each cover screw backs out along its own axis, away from the box side it sits in (template rule 25b), not straight up
    screw = next(i for i in it if i['pn'].startswith('SSH-M3'))
    b = base['shapes'][0].bounding_box()
    mid = [(b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2]
    def _out(s, d=30.0):
        q = s.bounding_box()
        k = 0 if q.size.X > q.size.Y else 1           # the screw's long side is its axis
        v = [0.0, 0.0, 0.0]
        v[k] = d if tuple(s.center())[k] > mid[k] else -d
        return tuple(v)
    st[4]['move'] = [m for m in st[4]['move'] if m[0] != screw['item']]
    st[4]['custom'] = [(screw['item'], s, _out(s)) for s in screw['shapes']]
    sp['stage_sheets'] = [st[:2], [st[2]], [st[3]], st[4:]]
    sp['file'] = _box_step('Power_')      # the box's own tree, for the template's sub-assembly check (rule 102b)
    sp['scale'] = sp['iso_scale'] = 0.2     # sheet 1 at 1:5: the template's own pick (1:10) was too small to read; at 1:4 the views nearly touch
    sp['real_facets'] = True            # the flats of the base's hook slopes are the design, not a mesh (rule 16c; as FB-101)
    sp.update(tol=TOL, rev='Z.01')      # Z.01 clerical: step sheets split (Dispatch review 2026-10-19); run_fb_rev8.py sets the rev 8 letter
    return sp


ASM['fb_power'] = fb_power


# ---------- ST185-FB-119 POWER C-strap assembly (Dan 2026-12-16: "I need to see the c strap with the stud and nut holder as a separate
# subassembly because that needs to be assembled before it's installed") ----------
import os
import sys
sys.path.insert(0, os.path.join(aspecs.CAD, 'fusebox', 'src'))
import spec as S  # noqa: E402

CSTRAP = 'Power_CStrap_Assy'
_ORDER = ('machined', 'sr:FHS-', 'sr:NHX-', 'printed')     # strap, stud, top nut, holder: the order they go together


def fb_cstrap():
    """The model's Power_CStrap_Assy (build_fusion.cstrap_assembly): station 0's strap, nut holder, SR FHS stud and SR top nut, in the
    model's own frame (the IN row's first station; the C opens toward -sgn x). Items and quantities from the model BOM rows whose
    parent is the subassembly; the stud's press step and its first-part test are here, not on FB-117 (rev F is the bare bent bar)."""
    ch = aspecs.load_children('src/st185_fusebox_rev8/%s.step' % CSTRAP)
    rows = [r for r in aspecs.bom_rows() if r.get('parent') == CSTRAP]
    n_of = next(r['qty'] for r in aspecs.bom_rows() if r['component'] == CSTRAP and r['kind'] == 'assembly')
    key = lambda r: next(i for i, k in enumerate(_ORDER) if (r['kind'] + ':' + r['part_number']).startswith(k) or r['kind'] == k)
    labels = {'machined': 'Power_Strap_Out_', 'printed': 'Power_NutHolder_'}
    items = []
    for n, r in enumerate(sorted(rows, key=key), 1):
        pn = r['part_number']
        lab = labels.get(r['kind']) or pn.split(' ')[0].split('-0.8')[0]           # SR labels: the part number ('.' and ' ' may be '_')
        sh = [s for nm, v in ch.items() if nm.startswith(lab) for s in v]
        g = {'machined': 'Copper', 'printed': 'Printed'}.get(r['kind'], 'Fasteners')
        desc = aspecs._sr_desc(r['description']) if r['kind'] == 'sr' else aspecs._short(r['description'].split(',')[0])
        items.append(dict(item=n, qty=r['qty'] // n_of, pn=pn[:30], desc=desc,
                          mat=aspecs._mat(dict(group=g, part_number=pn, item='', description=r['description'], material=r['material'])),
                          fastener=r['kind'] == 'sr',     # only the SR rows are fasteners (the holder's name has NUT in it: DRAWING-RULES 104)
                          shapes=sh, primary=r['kind'] in ('machined', 'printed') or pn.startswith('FHS-')))   # the nut is inside: balloon it on sheet 2
    it = {k: next(i['item'] for i in items if (k == 'machined' and i['pn'] == 'ST185-FB-117') or (k == 'printed' and i['pn'] == 'ST185-FB-118')
                  or (k not in ('machined', 'printed') and i['pn'].startswith(k))) for k in ('machined', 'FHS-', 'NHX-', 'printed')}
    shapes_of = {k: next(i['shapes'] for i in items if i['item'] == n) for k, n in it.items()}
    sgn0 = -1 if S.AMI_SLOTS['IN'] else +1          # station 0: the first IN-row station (build_fusion ami order)
    out = -sgn0 * 34.0                               # pulled out of the C's open side, clear of the lug leg in the view
    # the holder and its nut are put together apart, so that step comes first and the strap's own sequence starts at step 2 (template
    # rule 31a: every step shows what the steps before it fitted); step 3 brings the two together
    stages = [[
        # the nut's dotted line drops straight into the pocket (its real path); the holder gets no line here, it goes into the C in step 3
        dict(no=1, title='TOP NUT INTO THE HOLDER POCKET', subtitle='EXPLODED (NOT TO SCALE)', base=[],
             custom=[(it['printed'], s, (0, 0, 0)) for s in shapes_of['printed']] + [(it['NHX-'], s, (0, 0, 15)) for s in shapes_of['NHX-']]),
        dict(no=2, title='FHS STUD INTO THE STRAP, HEAD FLUSH ON THE INSIDE FACE', restart=True,
             subtitle='SHOWN BENT: PRESS IT ON THE FLAT BLANK, BEFORE THE BENDS', base=[it['machined']], move=[(it['FHS-'], (0, 0, 15))]),
        dict(no=3, title='HOLDER, NUT IN ITS POCKET, INTO THE C FROM THE OPEN SIDE', subtitle='EXPLODED (NOT TO SCALE)',
             base=[it['machined'], it['FHS-']], move=[(it['printed'], (out, 0, 0)), (it['NHX-'], (out, 0, 0))]),
    ]]
    return dict(title='POWER OUTPUT C-STRAP - ASSEMBLY', pn='ST185-FB-119', items=items, stage_sheets=stages,
                file='src/st185_fusebox_rev8/%s.step' % CSTRAP, source='%s.step' % CSTRAP, revlog=os.path.join(aspecs.REV7, 'ST185-FB-119.REVLOG.md'), tol=TOL, rev='B',
                iso_scale=2,     # the trimetric at the sheet's 2:1, as rev B: the rev log grew a row and the template's own pick went down to 1.5:1
                notes=['%d PER CAR, BUILT BEFORE THE STRAP GOES INTO THE POWER BOX (ST185-FB-100P).' % n_of,
                       'STUD: PRESS FROM THE INSIDE FACE WITH A FLAT PUNCH UNTIL THE HEAD IS FLUSH, ON THE FLAT BLANK BEFORE THE BENDS. '
                       'FIRST PART: THE STUD MUST HOLD AN M5 NUT AT 6 N·m WITHOUT TURNING.',
                       'HOLDER: PUSH IT INTO THE C FROM THE OPEN SIDE WITH THE NUT IN ITS POCKET; THE WELL IN THE BASE KEEPS IT THERE.',
                       'THE AMI EAR SCREW THREADS INTO THE TOP NUT AT INSTALL (FB-100P).'])


ASM['fb_cstrap'] = fb_cstrap
