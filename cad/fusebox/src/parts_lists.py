"""Per-box parts lists for the custom fuse + relay boxes (cad/fusebox), from the rev 8 model's BOM (DECISIONS G8 a).

Writes the rev 8 CSVs (the selected build):
    cad/fusebox/rev8/fusebox-parts-power.csv     POWER box (glove box)
    cad/fusebox/rev8/fusebox-parts-logic.csv     LOGIC box (glove box)
    cad/fusebox/rev8/fusebox-parts-battrelay.csv battery relay block (trunk)
docs/sourcing/build_project_bom.py reads these three files (the ONE project BOM, Mechanical section).

G8 a (Dan 2026-11-26): the lists carry only what the model's BOM gives - group, item, part number, description, material, qty - plus a
notes column (fit and torque notes). No maker, spares, on hand, buy, price, link or "checked against" columns any more: buying help
is given when Dan asks about a part. The BOM is report['bom'] in cad/fusebox/rev8/fusebox_report.json, written by
build_fusion.model_bom() from the model itself: every printed and copper part (part_info.FAB), every bought part the build links or
stands in for (part_info.bought), every SR Fasteners part (SR's own part number and description). Wires drawn for routing and the
terminals in spare seats are reference only and are not in it.

Two kinds of line do not come from a model component, and say so in their note:
- Box insides (Dan R1 a): the box wires, the input jumper wire, the RNF-100 build-up sleeves and the splice heat shrink are cut to
  length from the wire plan the model draws (cad/fusebox/rev8/wiring_plan.json); the model draws them as reference bodies.
- Parts inside a stand-in (the coil plug contacts and seals) and the M3 heat-set inserts whose seats the model has (report
  'inserts_pending') until the maker model is linked (TASK step 3).

    python cad/fusebox/src/parts_lists.py            (writes the three CSVs)
    python cad/fusebox/src/parts_lists.py --check    (lint + the three CSVs current)
"""
import csv, io, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spec as S
import part_info as PI

FB = os.path.dirname(HERE)                                   # cad/fusebox
REV8_DIR = os.path.join(FB, 'rev8')
FILES = {'POWER': 'fusebox-parts-power.csv', 'LOGIC': 'fusebox-parts-logic.csv', 'BATTRELAY': 'fusebox-parts-battrelay.csv'}
COLS = ['box', 'group', 'item', 'part_number', 'description', 'material', 'qty', 'unit', 'note']
GROUP_ORDER = ['Assemblies', 'Printed', 'Copper', 'Fuses', 'Relays', 'Terminals', 'Lugs', 'Fasteners', 'Mounting', 'Box wiring']

# What each SR Fasteners group does in the box (build_fusion sr() groups): the item text of its lines.
SR_ROLE = {
    'Logic_Nut_PEM': 'pressed into a bus strip (M4 for a jumper lug, M5 for a feed lug)',
    'Logic_LugBolt': 'input jumper lug, into the PEM nut in the strip',
    'Logic_FeedBolt': 'feed lug, into the PEM nut in the strip',
    'Logic_CoverScrew': 'cover screw, into the M3 heat-set insert',
    'Power_Stud_PEM': "pressed into each C-strap's lug end",
    'Power_Nut_DIN934': 'top nut in each C-strap nut holder (the AMI ear screw threads into it)',
    'Power_EarBolt': 'AMI output ear screw, on a Nord-Lock pair',
    'Power_BarBolt': 'stud up through the deck and the bar, head in a printed pocket (M5: AMI inputs; M8: bus studs)',
    'Power_LugNut': 'output lug nut on the C-strap stud',
    'Power_Nut_Keps': 'AMI input ear nut (M5) and POS bus stud nut (M8)',
    'Power_Nut_Hex_NEG': 'NEG bar stud nut on a split lock washer (K8 a)',
    'Power_CoverScrew': 'cover screw, into the M3 heat-set insert',
    'BattRelay_BarBolt': 'feed stud (M6), AMI input stud (M5 x 16), AMI output stud (M5 x 12)',
    'BattRelay_FlangeBolt': 'HCR150 flange bolt',
    'BattRelay_Nut': 'nuts on the feed stud, flange bolts and AMI studs',
    'BattRelay_CoverScrew': 'cover screw, into the M3 heat-set insert',
}

# Fit and torque notes, by part number (G8 a keeps the notes column). From the maker sheets the earlier lists cited.
NOTES = {
    'ST185-FB-117': 'N37: saw the blank, drill the top hole and the lug hole, mill the two 2.5 slots beside the neck, press the FHS stud flush from '
                    'the inside face, bend 90 deg twice (anneal first if the bar is hard). Blank length: spec.strap_blank().',
    'ST185-FB-119': 'Dan 2026-12-16: built before it goes into the box (drawing ST185-FB-119): press the FHS stud into the strap blank, '
                    'bend it, put the top nut in the holder, push the holder into the C. Its parts are the C-strap, nut holder, FHS-M5-10 '
                    'and top-nut lines (one each per assembly).',
    'ST185-FB-118': 'Push it into the C from the open side (nut in its pocket) before the strap goes into the box; the well keeps it there.',
    'ST185-FB-113': '0.3 x 45 edge break on every edge, hole rims included (D6, R76).',
    'ST185-FB-114': '0.3 x 45 edge break on every edge, hole rims included (D6, R76).',
    'ST185-FB-115': 'PEM mounting holes punched or drilled, no deburr (PEM install step 1); 0.3 x 45 edge break elsewhere.',
    'ST185-FB-116': 'PEM mounting holes punched or drilled, no deburr (PEM install step 1); 0.3 x 45 edge break elsewhere.',
    'FHS-M5-10': 'Press from the inside face (head side) with a flat punch until the head is flush (PEM Bulletin FH p. FH-18); '
                 'PEM rec. nut torque 3.2 N.m in steel.',
    'S-M4-2ZI': 'Press in from the lug face with a flat punch until the head is seated on the far face (PEM install); the head faces the other strip.',
    'SS-M5-2ZI': 'Press in from the lug face with a flat punch until the head is seated on the far face (PEM install); the head faces the other strip.',
    'HHB-M5-0.8 x 12 18-8 SS': 'AMI ear: 4 N.m max (Bussmann AMI sheet). Through the Nord-Lock pair, the ear and the strap top leg into the DIN 934 nut (J3 a).',
    'NL5ss-254': 'Cam faces inside, radial teeth outside (Nord-Lock); one pair under each AMI ear screw (H6, J3 a).',
    'NSF-M5-0.8 18-8 SS': 'AMI ear and lug nuts: 4 N.m max (Bussmann AMI sheet); the flange is the washer.',
    'NHX-M8-1.25 18-8 SS': 'K8 a (Dan 2026-12-15): plain hex nut on a split lock washer, so neighbouring NEG studs clear (flange nuts were 1.3 mm apart).',
    'AMI-30': 'Bolt-down fuse: 4 N.m max on the M5 ears (Bussmann AMI sheet).',
    'AMI-40': 'Bolt-down fuse: 4 N.m max on the M5 ears (Bussmann AMI sheet).',
    'AMI-50': 'Bolt-down fuse: 4 N.m max on the M5 ears (Bussmann AMI sheet).',
    'AMI-60': 'Bolt-down fuse: 4 N.m max on the M5 ears (Bussmann AMI sheet).',
    '36161': 'EFI feed (10 AWG, C8 a). Hole 5.1 mm over the M5 stud: snug, check a sample.',
    '1-1414286-0': 'K-FAN2 (B15): coil diode, 86 = coil +12 V, 85 = Ign 5 - fit it the right way round.',
    '94459A140': 'R122: heat it in with a soldering iron, narrow pilot end into the hole, wide end flush with the boss face (McMaster: 4.0 mm max hole, '
                 '6.5 mm min material; the boss hole is 4.0 x 6.0 in 8.0 of plastic).',
    '10S00056': 'C1 (Dan): M6 limiters in every mount point. Mount bolts and nuts are not part of the box (C3).',
    '10S00052': 'Under the HCR150 flange, over the captured M6 nut.',
    '2R8': 'K7 a: one lug on the NEG bar GND stud carries both 10 AWG ground wires (w66 + w_cabin_gnd).',
}

# Bought parts inside a stand-in body (TASK step 3: until the maker model is linked they are listed from the stand-in).
INSIDE = {
    'BattRelay_CoilPlug_TE_Superseal_282080-1': [('Terminals', 'Coil plug contact (inside the coil plug)', '282110-1',
                                                  'TE Connectivity 282110-1, Superseal 1.5 receptacle contact (per the HCR150 sheet)', 2),
                                                 ('Terminals', 'Coil plug wire seal (inside the coil plug)', '281934-2',
                                                  'TE Connectivity 281934-2, Superseal 1.5 single wire seal', 2)],
}

# Box insides cut from the wire plan (Dan R1 a). TXL in the cabin (B20); the input jumpers are the harness wire (M22759/16).
SLEEVE_CUT, STICK = 15.0, 1220.0
SLEEVE = {'RNF-100-3/32': 'RNF-100-3/32-0-STK', 'RNF-100-1/8': 'RNF-100-1/8-0-STK', 'RNF-100-1/4': 'RNF-100-1/4-0-STK'}
CROSS_BOX_MM = 400.0      # est. box-to-box run (POWER <-> LOGIC, glove box): cut at the fit, half in each box's list


def load_report():
    return json.load(open(os.path.join(REV8_DIR, 'fusebox_report.json'), encoding='utf-8'))


def load_plan():
    return json.load(open(os.path.join(REV8_DIR, 'wiring_plan.json'), encoding='utf-8'))


class Lists:
    def __init__(self):
        self.rows = {b: [] for b in FILES}

    def add(self, box, group, item, pn, desc, qty, material='', unit='ea', note=''):
        for r in self.rows[box]:
            if (r['group'], r['part_number'], r['unit']) == (group, pn, unit):
                r['qty'] += qty
                parts = r['item'].split(' + ')      # one item text per role; a role already there (or one that says another,
                for i_, p_ in enumerate(parts):      # the nut holder and its copies) keeps the shorter text
                    if p_ in item or item in p_:
                        parts[i_] = min(p_, item, key=len)
                        break
                else:
                    parts.append(item)
                r['item'] = ' + '.join(parts)
                if note and note not in r['note']:
                    r['note'] = (r['note'] + ' ' + note).strip()
                return
        self.rows[box].append(dict(box=box, group=group, item=item, part_number=pn, description=desc, material=material, qty=qty,
                                   unit=unit, note=note))


def short(desc):
    """The description without its ', 3D printed ...' / ', machined from ...' tail: the item text of a made part."""
    for cut in (', 3D printed', ', machined from'):
        if cut in desc:
            return desc.split(cut)[0]
    return desc


def sr_role(text, pn):
    """The roles of one SR part out of a role text that lists several, each with its size in brackets ('feed stud (M6), AMI input
    stud (M5 x 16), ...'): only those whose size is this part's (M6 for an M6 part; M5 x 16 for an M5 x 16 part). Text with no sized
    roles, or none that fit, comes back whole."""
    roles = text.split(', ')
    def fits(r_):
        m = re.search(r'\((M\d+)(?: x (\d+))?\)$', r_)
        if not m:
            return None
        return (m.group(1) + '-') in pn and (m.group(2) is None or (' x %s ' % m.group(2)) in pn + ' ')
    got = [r_ for r_ in roles if fits(r_)]
    return ', '.join(got) if got and all(fits(r_) is not None for r_ in roles) else text


def from_model(L, bom, inserts):
    for r in bom:
        box, kind, pn = r['box'], r['kind'], r['part_number']
        if box not in L.rows or kind == 'reference':
            continue
        if kind == 'assembly':      # Dan 2026-12-16: made from the part lines below it (parent = this component)
            L.add(box, 'Assemblies', r['description'].split(':')[0], pn, r['description'], r['qty'], note=NOTES.get(pn, ''))
        elif kind == 'printed':
            L.add(box, 'Printed', short(r['description']), pn, r['description'], r['qty'], r['material'], note=NOTES.get(pn, ''))
        elif kind == 'machined':
            if pn == 'ST185-FB-115':     # one model, two strips: BUS1 = FB-115, BUS2 = FB-116 (DRAWING-REVS)
                for pn_, which in (('ST185-FB-115', 'BUS1'), ('ST185-FB-116', 'BUS2')):
                    L.add(box, 'Copper', 'LOGIC bus strip %s' % which, pn_, 'LOGIC bus strip %s, machined from tinned C110 copper flat bar' % which,
                          1, r['material'], note=NOTES.get(pn_, ''))
            else:
                L.add(box, 'Copper', short(r['description']), pn, r['description'], r['qty'], r['material'], note=NOTES.get(pn, ''))
        elif kind == 'bought':
            b_ = PI.bought(r['component']) or {}
            L.add(box, r['group'] or b_.get('group', ''), PI.BOUGHT[pn][2] if pn in PI.BOUGHT else r['description'], pn, r['description'],
                  r['qty'], note=NOTES.get(pn, ''))
            for g_, item, pn_, d_, n_ in INSIDE.get(r['component'], []):
                L.add(box, g_, item, pn_, d_, n_, note='Inside the coil plug stand-in body: not a model component yet (TASK step 3).')
        elif kind == 'sr':
            L.add(box, 'Fasteners', sr_role(SR_ROLE.get(r['group'], r['group']), pn), pn, r['description'], r['qty'], r['material'], note=NOTES.get(pn, ''))
    for box, n in inserts.items():
        L.add(box, 'Fasteners', 'M3 brass heat-set insert in each cover screw boss', '94459A140',
              'McMaster-Carr 94459A140, heat-set insert for plastic, brass, M3 x 0.5, 5.7 mm installed length, 4.0 mm hole', n, 'Brass',
              note='R122: pressed in with a soldering iron. The model has the seats (report inserts_pending); the insert itself links once '
                   'its McMaster STEP is in (TASK step 3).')


def wiring_notes(L, plan):
    """A83: a wire whose insulation can be thicker than its terminal's TE grip range is a note on that terminal's line."""
    out = {}
    for w in plan['wires']:
        for e in w['ends']:
            p_ = e.get('part')
            if e.get('at') and e.get('box') in L.rows and p_ in S.TERM and isinstance(w['gauge'], int) and w['od'] > S.TERM[p_]['ins'][1] + 1e-6:
                out.setdefault((e['box'], p_, w['gauge']), []).append(w['wire'])
    for (box, p_, g), ws in sorted(out.items()):
        lo, hi = S.TERM[p_]['ins']
        for r in L.rows[box]:
            if r['group'] == 'Terminals' and r['part_number'] == p_:
                r['note'] = (r['note'] + ' A83: %d AWG GXL can be over the %.1f - %.1f insulation grip (%d ends: %s); the lance still holds '
                             'it, prefer TXL / M22759/16.' % (g, lo, hi, len(ws), ', '.join(sorted(set(ws))))).strip()


def sleeves(L, plan):
    """R120: an RNF-100 build-up sleeve under the insulation crimp of each thin-wall end below its terminal's insulation range."""
    out = {}
    for w in plan['wires']:
        for e in w['ends']:
            od_ = S.OD_MIN.get(w['gauge'], w['od']) if isinstance(w['gauge'], int) else w['od']
            if e.get('at') and e.get('box') in ('LOGIC', 'POWER') and e.get('part') in S.TERM and od_ < S.TERM[e['part']]['ins'][0]:
                seq, _ = S.build_up(e['part'], od_)
                for sz in seq or []:
                    out.setdefault(e['box'], {}).setdefault(sz, 0)
                    out[e['box']][sz] += 1
    for box, by in sorted(out.items()):
        for sz, n in sorted(by.items()):
            L.add(box, 'Box wiring', 'Insulation build-up sleeve %s, %d ends x %.0f mm' % (sz[8:], n, SLEEVE_CUT), SLEEVE[sz],
                  'TE Connectivity (Raychem) %s, RNF-100 heat shrink 2:1, black, 1220 mm stick' % SLEEVE[sz], int(math.ceil(n * SLEEVE_CUT / STICK)),
                  unit='stick', note='Cut from the wire plan (R120): one piece under the insulation crimp of each thin-wall end; every end and its '
                                     'layers: python cad/fusebox/src/check_terminal_holes.py --list.')


def box_insides(L, plan):
    """Dan R1 a: the box wires (TXL, B20), by gauge and colour, length from the wire plan + 20 mm a end; a box-to-box cable est.
    CROSS_BOX_MM, half in each box's list. The model draws them as reference bodies."""
    bx = {'POWER': 'POWER', 'LOGIC': 'LOGIC', 'BATT': 'BATTRELAY'}
    by = {}
    for w in plan['wires']:
        if w.get('source') != 'box':
            continue
        boxes = [e['box'] for e in w['ends'] if e.get('box')]
        for b_ in sorted(set(boxes)):
            if b_ not in bx:
                continue
            if len(set(boxes)) > 1:
                mm = CROSS_BOX_MM / 2
            else:
                mm = sum(math.dist(p0, p1) for bp in w['box_paths'] for p0, p1 in zip(bp['pts'], bp['pts'][1:])) + 40.0 if w['box_paths'] else 150.0
            by.setdefault((bx[b_], int(w['gauge']), w['colour']), []).append((w['wire'], mm))
    for (box, g, col), ws in sorted(by.items()):
        mm = sum(m for _, m in ws)
        L.add(box, 'Box wiring', 'Box wire TXL %d AWG %s, %d pieces, %.0f mm in all' % (g, col.lower(), len(ws), mm), 'J1128-TXL-%d-%s' % (g, col.upper()),
              'Wire, %d AWG, %s, TXL thin-wall XLPE, SAE J1128, -50 to 125 C' % (g, col.lower()), max(1, int(math.ceil(mm / 304.8))), unit='ft',
              note='Cut from the wire plan (Dan R1 a): %s; + 20 mm a end (est.); a box-to-box cable is cut at the fit.' % ', '.join(w_ for w_, _ in ws))
    if S.SPLICES8:
        n = len(S.SPLICES8)
        L.add('LOGIC', 'Box wiring', 'Adhesive-lined heat shrink, one 30 mm piece over each in-box solder splice (%d)' % n, 'ATUM-6/2-0-STK',
              'TE Connectivity (Raychem) ATUM-6/2-0-STK, 3:1 adhesive-lined heat shrink, 6.0 / 2.0 mm, black, 1.2 m stick', 1, unit='stick',
              note='A20 a: %s; solder the feed and legs, shrink over (spec.SPLICES8).' % ', '.join(sorted(S.SPLICES8)))


def jumper_wire(L):
    """The LOGIC input jumpers (markup 2026-10-17, Dan 23-21): each sized by its own fuse (spec.jumper), ~60 mm, the harness wire."""
    j_awg = {}
    for (c, i, nm, a, x, y) in S.mini_list():
        if a and S.mini_stud(c, i):
            j_awg.setdefault(S.jumper(a)[0], []).append(nm)
    for g_, nms in sorted(j_awg.items()):
        L.add('LOGIC', 'Box wiring', 'Input jumper wire %d AWG, %d x ~60 mm' % (g_, len(nms)), 'M22759/16-%d-2' % g_,
              'Wire, %d AWG, ETFE, tin plated copper, 150 C, 600 V (the harness wire, m16_%d_2)' % (g_, g_), 1, unit='ft',
              note='Cut from the wire plan: %s; the same reel as the harness %d AWG.' % (', '.join(nms), g_))


def build(report=None, plan=None):
    S.use_rev(8)
    report = report if report is not None else load_report()
    plan = plan if plan is not None else load_plan()
    L = Lists()
    inserts = {}
    for i_ in report.get('inserts_pending', []):
        box = next((v for k, v in {'Power_': 'POWER', 'Logic_': 'LOGIC', 'BattRelay_': 'BATTRELAY'}.items() if i_['host'].startswith(k)), None)
        if box:
            inserts[box] = inserts.get(box, 0) + 1
    from_model(L, report.get('bom', []), inserts)
    jumper_wire(L)
    box_insides(L, plan)
    sleeves(L, plan)
    wiring_notes(L, plan)
    for b in L.rows:
        L.rows[b].sort(key=lambda r: (GROUP_ORDER.index(r['group']) if r['group'] in GROUP_ORDER else 99, r['part_number']))
    return L.rows


def lint(rows, report):
    """G8 a: every line has a part number, a description and a quantity; the BOM is there and has no stand-in left unlisted."""
    bad = []
    if not report.get('bom'):
        bad.append('fusebox_report.json has no "bom": rebuild the model (build_fusion.model_bom, TASK step 6)')
    for b, rs in rows.items():
        if not rs:
            bad.append('%s: no lines' % b)
        for r in rs:
            who = '%s: %s %s' % (b, r['group'], r['part_number'] or r['item'])
            if not r['part_number'] or not r['description']:
                bad.append(who + ' has no part number or description')
            if not r['qty'] or r['qty'] < 0:
                bad.append(who + ' has no quantity')
            if r['group'] not in GROUP_ORDER:
                bad.append(who + ' is in an unknown group')
    for r in report.get('bom', []):
        if r['kind'] in ('', 'envelope') and not PI.bought(r['component']):
            bad.append('model component %s has no part info (part_info.FAB / BOUGHT)' % r['component'])
    return bad


NL, CRLF = chr(10), chr(13) + chr(10)


def render(rows, b):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator=NL)
    w.writeheader()
    w.writerows(rows[b])
    return buf.getvalue()


if __name__ == '__main__':
    if '--rev' in sys.argv[1:] and sys.argv[sys.argv.index('--rev') + 1] != '8':   # Dan A59 a: rev 6 / 7 are in git history only
        print('parts lists: only rev 8 is built and checked (Dan A59 a)')
        sys.exit(2)
    REP = load_report()
    R = build(REP)
    bad = lint(R, REP)
    if '--check' in sys.argv[1:]:
        for b, fn in FILES.items():
            fp = os.path.join(REV8_DIR, fn)
            old = open(fp, encoding='utf-8', newline='').read().replace(CRLF, NL) if os.path.exists(fp) else ''
            if old != render(R, b):
                bad.append('rev8/%s is stale: run python cad/fusebox/src/parts_lists.py and commit it' % fn)
        for m in bad:
            print('PARTS LIST:', m)
        print('fuse box parts lists: %d problem(s)' % len(bad))
        sys.exit(1 if bad else 0)
    if bad:
        for m in bad:
            print('PARTS LIST (G8 a):', m)
        sys.exit(1)
    for b, fn in FILES.items():
        with open(os.path.join(REV8_DIR, fn), 'w', encoding='utf-8', newline='') as fh:
            fh.write(render(R, b))
        print('%-10s %2d lines' % (b, len(R[b])))
