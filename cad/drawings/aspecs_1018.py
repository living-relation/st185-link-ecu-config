"""2026-10-18 assembly drawing pass (DECISIONS R184 - R197) on top of aspecs.py: ST185-FH-100, ST185-FB-100L, ST185-FB-100B.
Drawing-only changes (the models changed first, R196): plain machinist notes (R191 / R192 / R195, no envelope wording R184),
primary-only balloons in the assembled views (R193), the hidden screws pulled out in an exploded view with dotted lines (R186 / R194),
and for the fuse boxes a label sheet naming what every fuse and relay feeds (R189) plus label sheets with the harness drawing's name of
every wire that lands in the box, at its terminal (R190; cad/drawings/fb_labels.py, from the SoT chain).
Held for Dan (Dispatch 2026-10-18): FB-100P (N36 may change the strap), CSB3-100 (HD34 STEP), VRC-100 (LP-16 STEP), DRB-100 (TE STEPs).
Claude Code, 2026-10-18."""
import numpy as np
from build123d import Axis, GeomType
import aspecs
import fb_labels as L
from specs_1018 import TOL, REV

TERM_NOTES = ['TERMINALS GO IN FROM UNDER THE DECK, CONTACT BOX FIRST, UNTIL THE LANCE CLICKS. PULL THE WIRE BACK GENTLY TO CHECK IT '
              'HOLDS (TE 114-2025 3.6, 114-20021 3.7).',
              'KEEP HARNESS TIES AT LEAST 38 mm BELOW THE DECK, AND DO NOT BEND THE WIRES HARD TO ONE SIDE AT THE DECK (TE 114-20021 3.7 C).']


def _by(items, pn=None, desc=None):
    for it in items:
        if (pn and it['pn'] == pn) or (desc and desc in it['desc']):
            return it
    raise KeyError(pn or desc)


def _nearest_item(items, at, pns):
    """the item (one of the part numbers pns) whose model body is nearest the point at: since the G8 a model BOM each bought part
    number is its own item (the 4 micro relay types, the 1R6 and 2R5 lugs), so a label points at the part that is really there."""
    p = np.array(at[:2], float)
    best = min(((np.linalg.norm(np.array(tuple(s.center()))[:2] - p), i['item']) for i in items if i['pn'] in pns for s in (i.get('shapes') or [])),
               default=(None, None), key=lambda t: t[0] if t[0] is not None else 1e9)
    return best[1]


def _screw_out(s, dist):
    """offset that pulls a screw straight out of its hole by dist: along its shank axis, toward its head."""
    cyl = [f for f in s.faces() if f.geom_type == GeomType.CYLINDER]
    f = min(cyl, key=lambda f: f.radius) if cyl else None
    if f is None:
        return (0, 0, dist)
    ax = np.array(tuple(f.axis_of_rotation.direction))
    d = np.array(tuple(s.center())) - np.array(tuple(f.center()))     # the head end holds more of the mass
    return tuple(ax * dist * (1 if d @ ax >= 0 else -1))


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


def fuel_hanger():
    sp = aspecs.ASM['fuel_hanger']()
    it = sp['items']
    for i in it:
        if i['item'] in (1, 2, 3, 4, 8):
            i['primary'] = True
    custom = [(n, s, _screw_out(s, 60.0)) for n in (5, 6) for s in _by(it, desc=('SADDLE SCREW' if n == 5 else 'FOOT SCREW'))['shapes']]
    sp['exploded'] = dict(label='EXPLODED VIEW - SCREWS PULLED OUT', custom=custom, balloon=[5, 6, 7],
                          base=[i['item'] for i in it if i.get('shapes') and i['item'] not in (5, 6)])
    sp['notes'] = ['SHOWN AS INSTALLED (FLANGE ON TOP). OVERALL SIZES ARE FOR REFERENCE.',
                   'ORDER: 1) FIT THE TANK BULKHEAD NUTS. 2) BOLT THE STRUT TO THE FLANGE LUG (ITEM 9). 3) SCREW THE FOOT (ITEM 3) ON WITH '
                   '2 ITEM 6 SCREWS AND MEDIUM THREADLOCKER. 4) PUSH THE PUMP INTO THE FOOT.',
                   'SADDLE (ITEM 4): PUSH IT TOWARD THE STRUT SO ITS TAB SITS ON THE STRUT SIDE FACE, THEN TIGHTEN THE 2 ITEM 5 SCREWS TO '
                   '2 N·m WITH LOCTITE 243. THE BAND CLAMP (ITEM 7) GOES IN THE SADDLE CHANNEL.']
    sp.update(tol=TOL, rev=REV['ST185-FH-100'])
    return sp


CIRCUIT = {   # what each LOGIC fuse feeds, in words (from its cavity in ST185-CabinPower, wiring_plan.json)
    'EFI86': 'EFI RELAY COIL', 'HL': 'HEAD LH RELAY', 'HR': 'HEAD RH RELAY', 'HZ': 'HAZARD + HORN', 'DM': 'DOME LIGHT',
    'WL': 'DOOR LOCK / TILT', 'ALM': 'ALARM', 'ALMS': 'ALARM SHOCK SENSOR', 'ALTS': 'ALTERNATOR SENSE', 'ETB': 'ETB RELAY',
    'LAM': 'CAN-LAMBDA', 'SW12': 'SWITCHED 12 V RAIL', 'COP': 'IGNITION COILS', 'INJ': 'INJECTORS', 'CSB': 'CSB3 SWITCH BOARD',
    'DEV': 'CLUSTER + REALDASH', 'EPSEN': 'EPS ENABLE RELAY', 'ACC': 'A/C CLUTCH RELAY', 'ALMIG': 'ALARM IGNITION SENSE',
    'MRS': 'EHPS PUMP ENABLE', 'B30': 'START REQUEST (ECU B30)'}


def _term_item_for(items, pns, box='LOGIC'):
    pts = [(np.array(tuple(s.center()))[:2], i['item']) for i in items if i['pn'] in pns for s in (i.get('shapes') or [])]
    if not pts:     # rev 8: the assembly STEP carries no terminal bodies; the cavity positions and parts come from wiring_plan.json
        import json
        plan = json.load(open(L.PLAN, encoding='utf-8'))
        pts = [(np.array((e['x'], e['y'])), i['item']) for e in plan['cavities'] if e['box'] == box
               for i in items if i['pn'] == e.get('part') and i['pn'] in pns]

    def f(x, y):
        d, it = min(((np.linalg.norm(p - (x, y)), it) for p, it in pts), key=lambda t: t[0])
        return it if d < 3.0 else None
    return f


UNDER = ((1, -1.55, -1.15), (0, 0, 1))
RELAYS_L = ('4-1904124-2', '4-1904124-3', '5-1393292-8', '6-1419137-4')     # the LOGIC micro relays (TE), one item each (G8 a)      # trimetric from below: the parts that go in from under the deck face the viewer
REAR_UNDER = ((1, 1.55, -1.15), (0, 0, 1))      # from the rear and below: the LOGIC strips come in from that end


def _along_bolt(shapes, bolts, dist):
    """(shape, offset) for each shape: pulled out along the axis of its nearest bolt, toward that bolt's head."""
    axes = [(np.array(tuple(b.center())), np.array(_screw_out(b, 1.0))) for b in bolts]
    out = []
    for s in shapes:
        c = np.array(tuple(s.center()))
        _, ax = min(axes, key=lambda t: np.linalg.norm(t[0] - c))
        out.append((s, tuple(ax * dist)))
    return out


def _logic_steps(it):
    """FB-100L install steps (R186 / R194: every part shown where it can be seen; the hidden ones pulled out, dotted lines)."""
    n = lambda pn: _by(it, pn=pn)['item']
    base, strips, pem4, pem5, lim = n('ST185-FB-105'), n('ST185-FB-115/-116'), n('S-M4-2ZI'), n('SS-M5-2ZI'), n('10S00056')
    terms = [n(p) for p in ('280919-2', '42281-1', '1-968849-1', '1-968851-1')]
    flug, fbolt, jwire = n('2R5'), n('HHB-M5-0.8 x 10 18-8 SS'), n('M22759/16-14-2')
    jlugs, jwash, jbolt = [n('320554'), n('53941-1')], n('WSL-M4 x 7.6 18-8 SS'), n('HHB-M4-0.7 x 8 18-8 SS')
    fuses = [i['item'] for i in it if i['pn'].startswith('ATM-') and i.get('shapes')]
    relays = [i['item'] for i in it if i['pn'] in RELAYS_L and i.get('shapes')]
    pan, cover, cscrew = n('ST185-FB-106'), n('ST185-FB-107'), n('SSH-M3-0.5 x 10 18-8 SS')
    sh = lambda i: next(x for x in it if x['item'] == i)['shapes']
    c = lambda i, d: [(i, s, v) for s, v in d]
    bus1, bus2 = sorted(sh(strips), key=lambda s: s.center().X)      # both strips take every nut on the face toward the other strip
    near1 = lambda s: abs(s.center().X - bus1.center().X) < abs(s.center().X - bus2.center().X)
    # both strips are one BOM row, so they stay together (rule 25a); only 9.2 is open between them, so a nut pulled straight out far enough to
    # see would pass through the other strip: each one backs 2.2 off its own face, then up out of the gap, BUS1's nuts in the lower row
    press = [(i, s, ((2.2, 0, 0), (0, 0, 34.0)) if near1(s) else ((-2.2, 0, 0), (0, 0, 54.0))) for i in (pem4, pem5) for s in sh(i)]
    feed = c(fbolt, _along_bolt(sh(fbolt), sh(fbolt), 40.0)) + c(flug, _along_bolt(sh(flug), sh(fbolt), 20.0))
    jump = (c(jbolt, _along_bolt(sh(jbolt), sh(jbolt), 45.0)) + c(jwash, _along_bolt(sh(jwash), sh(jbolt), 32.0))
            + [t for jl in jlugs for t in c(jl, _along_bolt(sh(jl), sh(jbolt), 20.0))] + [(jwire, s, (0, 0, -55.0)) for s in sh(jwire)])
    held = [base, strips, pem4, pem5, lim]
    up = held + terms + [flug, fbolt, jwire, jwash, jbolt] + jlugs
    return [[
        dict(no=1, title='PRESS A PEM NUT INTO EVERY STRIP HOLE', subtitle='EXPLODED TRIMETRIC - NUTS GO IN FROM THE INSIDE FACES: BUS1 LOWER ROW, BUS2 UPPER ROW', base=[strips],
             custom=press),
    ], [
        dict(no=2, title='LIMITERS; STRIPS IN FROM THE REAR TILL THE HOOK CLICKS', subtitle='EXPLODED, SEEN FROM THE REAR AND BELOW', base=[base], restart=True,
             view=REAR_UNDER, move=[(lim, (0, 0, -25)), (strips, (0, 90, 0)), (pem4, (0, 90, 0)), (pem5, (0, 90, 0))], balloon_base=[base]),
        dict(no=3, title='TERMINALS UP INTO THE CAVITIES', subtitle='EXPLODED, SEEN FROM BELOW', base=held, move=[(t, (0, 0, -30)) for t in terms],
             view=UNDER, balloon_base=[]),
    ], [
        dict(no=4, title='FEED LUGS ON THE M5 x 10 FEED BOLTS', subtitle='EXPLODED, SEEN FROM BELOW', base=held + terms, custom=feed, view=UNDER, balloon_base=[]),
        dict(no=5, title='JUMPERS: WIRE, LUG, WASHER, M4 x 8 BOLT', subtitle='EXPLODED, SEEN FROM BELOW', base=held + terms + [flug, fbolt],
             custom=jump, view=UNDER, balloon_base=[]),
    ], [
        dict(no=6, title='FUSES AND RELAYS IN FROM THE TOP', base=up, move=[(f, (0, 0, 45)) for f in fuses] + [(r, (0, 0, 55)) for r in relays], balloon_base=[]),
    ], [
        dict(no=7, title='BELLY PAN, COVER AND COVER SCREWS', base=up + fuses + relays, move=[(pan, (0, 0, -50)), (cover, (0, 0, 105))],
             custom=[(cscrew, s, _screw_out(s, 30.0)) for s in sh(cscrew)], balloon_base=[]),
    ]]


def _relay_tip(w):
    """A relay wire label's arrow on its own terminal, seen from below: on the cavity point (a little below the terminal's lower end, so the
    template sees it in the open), or 0.5 toward the front on the terminals whose leaders would otherwise touch the next one's."""
    x, y, _ = w['at']
    pin = w['text'].split(' > ')[0].split()[-1]
    return dict(w, item=None, at=(x, y - (0.5 if pin == '87' or (pin == '86' and x > 80) else 0.0), 36.0))


def fb_logic():
    sp = aspecs.ASM['fb_logic']()
    it = sp['items']
    base, cover, pan = (_by(it, pn=p) for p in ('ST185-FB-105', 'ST185-FB-107', 'ST185-FB-106'))
    strips = _by(it, pn='ST185-FB-115/-116')
    for i in (base, cover):
        i['primary'] = True
    sp['iso_balloons'] = {'open': [base['item'], strips['item']]}
    fuse_items = {a: _by(it, pn=p)['item'] for a, p in ((2, 'ATM-2'), (5, 'ATM-5'), (7.5, 'ATM-7-1/2'), (10, 'ATM-10'), (15, 'ATM-15'),
                                                       (20, 'ATM-20'))}
    fl = L.logic_fuse_labels(fuse_items)
    for f in fl:
        nm = f['text'].split()[1]
        f['text'] += ' - ' + CIRCUIT.get(nm, nm)
    rl = L.logic_relay_labels(None)
    for r in rl:          # each label on the relay type that sits there (G8 a: one item per relay part number)
        r['item'] = _nearest_item(it, r['at'], RELAYS_L)
    tif = _term_item_for(it, ('1-968849-1', '1-968851-1', '42281-1', '280919-2'))
    hide_under = [cover['item'], pan['item']]
    sp['label_views'] = [
        dict(title='WHAT EACH FUSE FEEDS (COVER OFF)', view='top', hide=[cover['item']], labels=fl, scale=1.0),        # fuses and relays on a sheet each: on
        dict(title='WHAT EACH RELAY FEEDS (COVER OFF)', view='top', hide=[cover['item']], labels=rl, scale=1.0),       # one sheet their leaders crossed 14 times
        dict(title='HARNESS WIRES AT THE FUSES - SEEN FROM BELOW, BELLY PAN OFF', view='bottom', hide=hide_under, text_h=1.8,
             wires=[dict(w, item=w['item']) for w in L.logic_wire_labels(tif, kind='fuse')]),
        dict(title='HARNESS WIRES AT THE RELAYS - SEEN FROM BELOW, BELLY PAN OFF', view='bottom', hide=hide_under, text_h=1.8,
             wires=[_relay_tip(w) for w in L.logic_wire_labels(tif, kind='relay')]),
    ]
    tails = [i['item'] for i in it if i.get('tails')]
    if tails:   # rev 8: the terminals are drawn as the harness wire tails; on the wire label sheets they are hidden and each label
        for lv in sp['label_views'][2:]:      # points at its cavity point instead (the tails cross each other seen from below)
            lv['hide'] = lv['hide'] + tails
            lv['wires'] = [dict(w, item=None) for w in lv['wires']]
    sp['stage_sheets'] = _logic_steps(it)
    sp['file'] = _box_step('Logic_')      # the box's own tree, for the template's sub-assembly check (rule 102b)
    sp['scale'], sp['iso_scale'] = 0.2, 1 / 3      # sheet 1 at 1:5, its 3D views at 1:3: the template's own pick (1:10) was too small to read
    sp['notes'] = ['OVERALL SIZES ARE FOR REFERENCE.',
                   'THE JUMPER WIRES ARE ONE MODEL BODY, BALLOONED ON THE 14 AWG JUMPER WIRE ITEM.',
                   'USE THE M5 x 10 FEED BOLT, NOT A SHORTER ONE: ITS TIP GOES 1.7 INTO THE SPINE AND LOCKS THE STRIP.',
                   '{sheets:label:1..label:2}: WHAT EACH FUSE AND RELAY FEEDS. {sheets:label:3..label:4}: THE HARNESS WIRE AT EACH TERMINAL, NAMED AS ON THE HARNESS '
                   'DRAWINGS.'] + TERM_NOTES + ['FASTENERS ARE SR FASTENERS PARTS; BOUGHT PARTS BY MAKER PART NUMBER.']
    sp.update(tol=TOL, rev=REV['ST185-FB-100L'])
    return sp


def _br_steps(it):
    """FB-100B install steps in the order the base allows (checked on the model, 2027-01-01): the pedestal is solid under the three stud bolts,
    so they drop head first into its hex pockets from the top, before the copper; the two relay flange bolts go in from above, into M6
    nuts held in hex pockets from below. The template's rule 25b lets a bolt back out on its head side only, which the three stud bolts cannot
    do, so step 1 shows them seated and its title says how they go in."""
    n = lambda pn: _by(it, pn=pn)['item']
    sh = lambda i: _by(it, pn=next(x['pn'] for x in it if x['item'] == i))['shapes']
    z = lambda s: s.center().Z
    base, cover, bar, pad = (n('ST185-FB-%d' % k) for k in (108, 109, 111, 112))
    fuse, relay, plug, lug6, lug5 = (n(p) for p in ('AMI-40', '1416010-1', '282080-1', '1R6', '2R5'))
    m6b, m6n, m5n = n('HHB-M6-1 x 16 18-8 SS'), n('NHX-M6-1 18-8 SS'), n('NHX-M5-0.8 18-8 SS')
    studs = [n('HHB-M5-0.8 x 12 18-8 SS'), n('HHB-M5-0.8 x 16 18-8 SS')]
    lim_r, lim_e, screw = n('10S00052'), n('10S00056'), n('SSH-M3-0.5 x 10 18-8 SS')
    fit1 = [base, lim_e, lim_r, *studs, m6b]
    fit2 = fit1 + [m6n, relay, plug]
    fit3 = fit2 + [bar, pad, fuse, lug6, lug5, m5n]
    return [[
        dict(no=1, title='STUD BOLTS DROPPED HEAD DOWN INTO THE HEX POCKETS; LIMITERS', base=[base], move=[(lim_e, (0, 0, -25)), (lim_r, (0, 0, 55))],
             custom=[(b, s, (0, 0, 0)) for b in studs for s in sh(b)] + [(m6b, s, (0, 0, 0)) for s in sh(m6b) if z(s) > 20]),
        dict(no=2, title='NUTS FROM BELOW, RELAY, FLANGE BOLTS, COIL PLUG', base=fit1, move=[(relay, (0, 0, 45)), (plug, (0, -30, 0))],
             custom=[(m6n, s, (0, 0, -25)) for s in sh(m6n) if z(s) < 20] + [(m6b, s, (0, 0, 75)) for s in sh(m6b) if z(s) < 20], balloon_base=[]),
    ], [
        dict(no=3, title='BAR, PAD, FUSE, LUGS, NUTS', base=fit2, move=[(bar, (0, 0, 40)), (pad, (0, 0, 40)), (fuse, (0, 0, 55)), (lug6, (0, 0, 70)), (lug5, (0, 0, 70)), (m5n, (0, 0, 85))],
             custom=[(m6n, s, (0, 0, 85)) for s in sh(m6n) if z(s) > 20], balloon_base=[]),
        dict(no=4, title='COVER AND COVER SCREWS', base=fit3, move=[(cover, (0, 0, 115))], custom=[(screw, s, _screw_out(s, 30.0)) for s in sh(screw)], balloon_base=[]),
    ]]


def fb_br():
    sp = aspecs.ASM['fb_br']()
    it = sp['items']
    base, cover = _by(it, pn='ST185-FB-108'), _by(it, pn='ST185-FB-109')
    for i in (base, cover):
        i['primary'] = True
    relay, fuse = _by(it, pn='1416010-1'), _by(it, pn='AMI-40')
    plug = _by(it, pn='282080-1')
    why = 'HEAD SITS IN A HEX POCKET OF THE BASE THAT IS CLOSED BELOW AND OPEN ONLY AT THE TOP, SO THE BOLT DROPS IN HEAD FIRST FROM ABOVE'
    for pn in ('HHB-M5-0.8 x 12 18-8 SS', 'HHB-M5-0.8 x 16 18-8 SS'):
        _by(it, pn=pn)['head_first'] = why
    _by(it, pn='HHB-M6-1 x 16 18-8 SS')['head_first'] = dict(why=why, at=[(20, -144)])      # the stud only; the two relay flange bolts of this row go in point first
    sp['iso_balloons'] = {'open': [base['item'], relay['item']]}
    sp['label_views'] = [dict(title='WHAT THE FUSE AND RELAY FEED, AND THE HARNESS WIRE AT EACH CONNECTION (COVER OFF)', view='top',
                              hide=[cover['item']], text_h=1.8,
                              labels=[dict(item=fuse['item'], index=0, text='FP 40A - FUEL PUMP RELAY 30'),
                                      dict(item=relay['item'], index=0, text='K-FP FUEL PUMP RELAY (HCR150)')],
                              wires=[dict(w, item=w['item'] if w['item'] == plug['item'] else _nearest_item(it, w['at'], ('1R6', '2R5')))
                                     for w in L.batt_wire_labels(0, plug['item'])])]
    for w in sp['label_views'][0]['wires']:       # the FP 40A arrow lands on the rear edge of its own lug and the BATT + one on its lug's barrel, so the labels stack FP, BATT +, balloon 5 and no leaders cross
        if w['text'].startswith('Trunk relay block FP 40A'):
            w['at'] = (75.4, -139.5, w['at'][2])
        elif w['text'].startswith('Trunk relay block BATT +'):
            w['at'] = (3.0, -144.0, w['at'][2])
    sp['notes'] = ['OVERALL SIZES ARE FOR REFERENCE.',
                   'THE COIL PLUG IS DRAWN AS A STAND-IN BODY; ITS CONTACTS AND SEALS ARE INSIDE IT.',
                   'BAR AND PAD: PUSH EACH ONE DOWN PAST THE SNAP HOOKS UNTIL IT CLICKS, THEN BOLT IT.',
                   '{sheet:label:1}: WHAT THE FUSE AND RELAY FEED, AND THE HARNESS WIRE AT EACH CONNECTION, NAMED AS ON THE HARNESS DRAWINGS.',
                   'FASTENERS ARE SR FASTENERS PARTS; BOUGHT PARTS BY MAKER PART NUMBER.']
    sp['stage_sheets'] = _br_steps(it)
    sp['file'] = _box_step('BattRelay_')      # the box's own tree, for the template's sub-assembly check (rule 102b)
    sp['iso_scale'] = 0.4       # the 3D views of sheet 1 at 1:2.5: at the sheet's 1:4 they came out too small to read
    sp.update(tol=TOL, rev=REV['ST185-FB-100B'])
    return sp


ASM = {'fuel_hanger': fuel_hanger, 'fb_logic': fb_logic, 'fb_br': fb_br}
