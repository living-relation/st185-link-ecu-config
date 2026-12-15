"""Wire simulation for the selected fuse boxes (POWER rev 7, LOGIC, battery relay block): EVERY harness wire that lands in a
box (ST185-CabinPower, -HeavyDC, -EngineRoom-C, -RearFuel ...), at its real cavity, with its real gauge OD, insulation colour,
terminal part, routed under the deck into the bundle of its exit (the CAD lanes, which set the belly pan exits)
with the bend rule (3 x OD where the wire is tied into its bundle, FAA AC 43.13-1B 11-96).
Pure Python (no Fusion): it writes the plan (cad/fusebox/rev<N>/wiring_plan.json, N = spec.REV, read by render_wired_rev7.py inside Fusion)
and the numbers that need no geometry (wires per box, bundle sizes against the exits, two wires in one terminal, terminal part
differences). The Fusion script adds the geometric checks (wire through plastic, cover, fuse / relay pull, wire to wire).
    python cad/fusebox/src/wiring_sim.py            # writes the plan + prints the summary
Claude Code, 2026-10-14.
"""
import json, glob, os, re, math, sys, collections, csv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spec as S
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
# Inputs (Dan A19 a, 2026-11-12): the ONE wire list, docs/harness/MASTER-wirelist.csv, for every harness wire that ends at a box; the box
# seats (which relay sits where) from sot/fuse-relay-map.csv; the box insides from spec.BOX_WIRES (Dan R1 a: the model owns them).
# Until rev 8 the plan was read from frozen copies of the retired harness files (cad/fusebox/frozen-inputs, deleted 2026-11-13, Dan A31 a;
# git history keeps them), which lagged the master.
MASTER = os.path.join(REPO, 'docs', 'harness', 'MASTER-wirelist.csv')
SEATS = os.path.join(REPO, 'sot', 'fuse-relay-map.csv')
REV_DIR = os.path.join(REPO, 'cad', 'fusebox', 'rev%d' % S.REV)
OUT = os.path.join(REV_DIR, 'wiring_plan.json')
CAD_REPORT = os.path.join(REV_DIR, 'fusebox_report.json')
if not os.path.exists(CAD_REPORT):        # first plan of a new rev: the lanes of the rev before (build, then re-run this)
    CAD_REPORT = os.path.join(REPO, 'cad', 'fusebox', 'rev%d' % (S.REV - 1), 'fusebox_report.json')

OD = dict(S.OD)
OD[16] = OD.get(16, 2.06)
METRIC_OD = {53.5: OD['1/0']}            # 1/0 SGX, 53.5 mm2
MM2 = {20: 0.52, 18: 0.82, 16: 1.31, 14: 2.08, 12: 3.31, 10: 5.26, 8: 8.37, 6: 13.3}
TERM_RANGE = {'1241388-2': (0.5, 1.0), '1241390-1': (1.5, 2.5), '1-968851-1': (1.0, 2.5), '1-968849-1': (0.5, 1.0), '880398-2': (1.0, 2.5), '42281-1': (0.8, 2.0), '2293255-1': (0.51, 1.65), '280919-2': (0.51, 1.65),
              '280756-4': (3.31, 5.26), '280755-4': (6.0, 10.0), '63467-1': (2.08, 5.26),     # mm2, from the parts list / harness part text (63467-1: TE page)
              '2R8': (10.0, 10.0)}   # Klauke nominal 10 mm2 (data sheet); K7 a puts 2 x 10 AWG = 10.52 mm2 in it: fit to confirm with Klauke
RELAY_NAMES = {'HEAD LH': 'k_hl', 'HEAD RH': 'k_hr', 'horn': 'k_horn', 'k_etb': 'k_etb', 'k_acc': 'k_acc', 'k_eps_en': 'k_eps_en', 'k_rev': 'k_rev',
               'heater': 'k_htr', 'k_efi': 'k_efi', 'k_str': 'k_str', 'k_fan': 'k_fan', 'k_fan2': 'k_fan2', 'power': 'k_pwr'}
PIN = {'30': 'c1', '85': 'c2', '86': 'c3', '87': 'c4', '87a': 'c5'}


def relay_id(nm):
    """Plan id of a box relay seat name: rev 8 names are the master ids (K-HL -> k_hl), rev 6 / 7 the old CAD names."""
    return nm.lower().replace('-', '_') if nm.startswith('K-') else RELAY_NAMES[nm]


def od_of(g, unit):
    if unit == 'Metric':
        return METRIC_OD.get(g, 13.6)
    return OD[int(g)]


def awg_mm2(g, unit):
    return g if unit == 'Metric' else MM2[int(g)]


# ------------------------------------------------------------------ cavity positions (box-local mm; POWER / LOGIC frames as the build)
def logic_cavities():
    cav = {}
    for (col, i, nm, amps, cx, y) in S.mini_list():         # markup 2026-10-17: spares deleted, the rest on spec.MINI_GRID
        sd = S.MINI_IN[col]
        if True:
            d = '%s-%d' % (col, i + 1)
            cav[d] = dict(x=cx - sd * S.MINI_BLADE_X, y=y, lane=('L', round(cx - sd * S.MINI_BLADE_X, 2)), kind='fuse out', name=nm)
            cav[d + ' IN'] = dict(x=cx + sd * S.MINI_BLADE_X, y=y, lane=('L', round(cx - sd * S.MINI_BLADE_X, 2)), kind='fuse in', name=nm)
    k = 0
    for cx in S.MICRO_COLS:
        for cy in S.MICRO_Y:
            nm, pn, own = S.MICRO_POS[k]
            k += 1
            if not pn:
                continue
            rid = relay_id(nm)
            for tn, (u, v) in S.MICRO_PINS.items():
                cav[(rid, PIN[tn])] = dict(x=cx + u, y=cy + v, lane=('L', cx), kind='micro ' + tn, name=rid)
    return cav


def power_relays():
    out = []
    for i, nm in enumerate(S.IN_RELAY):
        if nm == 'SPARE' or not S.RELAY_PN[nm][0]:      # rev 8: vacant seats (A16 a) carry no relay
            continue
        cx = S.F7_X[1] if i % 2 == 0 else S.F7_X[0]
        cy = S.AMI_Y0 + i * S.AMI_PITCH
        out.append(dict(i=i, name=nm, rid=RELAY_NAMES[nm], cx=cx, cy=cy, B=(nm == S.RELAY_B['pos'])))
    return out


def power_cavities():
    cav = {}
    acps_y = S.ACPS_Y
    for r in power_relays():
        cx, cy = r['cx'], r['cy']
        P_ = S.RELAY_B_PINS if r['B'] else S.F7_PINS        # fit audit 2026-10-18: the maker pattern; harness pin -> blade by S.POWER_ROLE_POS
        pos_ = {'near': (cx - P_['30'][1], cy), 'far': (cx - P_['87'][1], cy)}
        pins = [('87',) + pos_[S.POWER_ROLE_POS['87']] + (None,), ('30',) + pos_[S.POWER_ROLE_POS['30']] + (cy,),   # 87 = the AMI feed (R164 / R168): no harness lane
                ('85', cx - P_['85'][1], cy + P_['85'][0], cy - 9.0), ('86', cx - P_['86'][1], cy + P_['86'][0], cy + 9.0)]
        if r['B']:
            pins.append(('87a', cx - P_['87a'][1], cy, cy))
        for (tn, x, y, lane) in pins:
            if lane is not None and (abs(lane - acps_y) < 1.0 or abs(lane - (S.AMI_Y0 - 9.0)) < 0.1):
                lane = acps_y                      # the heater 85 joins the ACPS lane (as the CAD)
            cav[(r['rid'], PIN[tn])] = dict(x=x, y=y, lane=('P', lane) if lane is not None else None, kind='F7 ' + tn, name=r['rid'])
    cav['ACPS IN'] = dict(x=S.F7_X[0] - S.MINI_BLADE_X, y=acps_y, lane=('P', acps_y), kind='acps in', name='ACPS')
    cav['ACPS'] = dict(x=S.F7_X[0] + S.MINI_BLADE_X, y=acps_y, lane=('P', acps_y), kind='acps out', name='ACPS')
    return cav


# ------------------------------------------------------------------ harness wires per box
PIN_CAV = {'30': 'c1', '85': 'c2', '86': 'c3', '87': 'c4', '87a': 'c5'}
BANK_BOX = {'B1': 'POWER', 'B2': 'LOGIC', 'B3': 'BATT'}        # B4 (K-EPS, HCR150) sits beside the POWER box, in no box
RING = re.compile(r'^T-PWR-(AMI-(IN|OUT)-(\d+)|POS-BAT|POS-RADLOK|NEG-.+)$')


def seated():
    """{relay id: box} of every relay seated in a box (sot/fuse-relay-map.csv kind relay, status seated)."""
    out = {}
    for r in csv.DictReader(open(SEATS, encoding='utf-8', newline='')):
        if r['kind'] == 'relay' and r['status'] == 'seated' and r['master_id'].startswith('K-') and r['bank'] in BANK_BOX:
            out[r['master_id']] = BANK_BOX[r['bank']]
    return out


def master_end(r, s, relays):
    """One master wire end -> the plan end (plan ids as the box build names them), or a plain end outside every box."""
    t, i, pin, part = r[s + '_type'], r[s + '_id'], r[s + '_pin'], r[s + '_terminal_pn']
    part = None if part in ('', 'TBD') or ' ' in part else part
    e = dict(id=i, cav=pin, box=None, part=part, des='', sig=(r[s + '_desc'] or '')[:90], name=r[s + '_name'])
    if t == 'connector' and i == 'LOGIC':
        e.update(id='fb_logic', box='LOGIC', des=pin)
    elif t == 'connector' and i in relays:
        e.update(id=i.lower().replace('-', '_'), box=relays[i], cav=PIN_CAV.get(pin, pin), des=pin)
    elif t == 'connector' and i == 'BATT-RELAY-BLOCK':
        e.update(id='fb_batt', box='BATT', cav={'BATT': 'in', 'FP': 'fp'}.get(pin, pin), des={'BATT': 'BATT +', 'FP': 'FP 40A'}.get(pin, pin))
    elif t == 'terminal' and RING.match(i):
        m = RING.match(i)
        if m.group(2):
            e.update(id='fb_power', cav='%s%s' % (m.group(2).lower(), m.group(3)), des='AMI %s-%s' % (m.group(2), m.group(3)))
        else:
            e.update(id='pdb', cav={'POS-BAT': 'c1', 'POS-RADLOK': 'c2'}.get(m.group(1), m.group(1)),     # one ring per wire (N65 a): its own cavity
                     des={'POS-BAT': 'BAT+', 'POS-RADLOK': 'ALT/STR'}.get(m.group(1), 'GND'), stud=r[s + '_name'])
        e['box'] = 'POWER'
    return e


def gauge_of(g):
    return (53.5, 'Metric') if g == '1/0' else (int(g), 'AWG')


def harness_wires():
    """Every master wire with an end in a box, then the box insides (spec.BOX_WIRES)."""
    relays = seated()
    rows = {}
    for r in csv.DictReader(open(MASTER, encoding='utf-8', newline='')):
        if not r['wire_id'] or not r['gauge_awg'] or r['wire_pn'] == 'INTEGRAL':
            continue
        ends = [master_end(r, s, relays) for s in ('from', 'to')]
        if not any(x['box'] for x in ends):
            continue
        g, unit = gauge_of(r['gauge_awg'])
        rows[r['wire_id']] = dict(wire=r['wire_id'], file=r['harness'], colour=r['colour'] or 'Red', bands=[], gauge=g, unit=unit,
                                  od=od_of(g, unit), ends=ends, source='master')
    for (wid, g, colour, a, b) in S.BOX_WIRES:
        ends = []
        for (i, cav, des, part) in (a, b):
            box = ('LOGIC' if i in S.CHANNEL_SPLICES else None)
            if i in ('fb_power', 'pdb'):
                box = 'POWER'
            elif i == 'fb_logic':
                box = 'LOGIC'
            elif i in ('fb_batt', 'k_fp'):
                box = 'BATT'
            elif i.startswith('k_'):
                box = relays.get(i.upper().replace('_', '-'))
            ends.append(dict(id=i, cav=cav, box=box, part=part, des=des, sig=''))
        rows[wid] = dict(wire=wid, file='box (spec.BOX_WIRES)', colour=colour, bands=[], gauge=g, unit='AWG', od=od_of(g, 'AWG'),
                         ends=ends, source='box')
    return list(rows.values())


# ------------------------------------------------------------------ the plan
def fallback_part(box, end, gauge, unit):
    """Terminal part when the harness cavity names none: the box parts lists."""
    i, des = end['id'], end['des']
    if box == 'LOGIC' and i == 'fb_logic':
        return '1-968849-1' if unit == 'AWG' and gauge >= 18 else '1-968851-1'      # N21
    if i == 'fb_power' and des.startswith('AMI'):
        return 'Klauke 3R5' if gauge == 6 else ('TE 36161' if gauge == 12 else 'Klauke 2R5')
    if i == 'pdb':
        return 'Klauke 6R8'
    if i in ('k_fp', 'fb_batt'):
        return 'Klauke 1R6'
    return None


def plan():
    wires = harness_wires()
    lc, pc = logic_cavities(), power_cavities()
    out_wires, notes = [], []
    term_load = collections.defaultdict(list)       # (box, conn, cav) -> wires (two wires in one terminal)
    for w in wires:
        ends = []
        for e in w['ends']:
            if not e['box']:
                ends.append(dict(e, at=None))
                continue
            at = None
            if e['id'] == 'fb_logic' and e['des'].startswith('BUS') and e['cav'] not in ('b1', 'b2'):
                at = lc.get(e['des'])
            elif e['box'] == 'LOGIC' and e['id'].startswith('k_'):
                at = lc.get((e['id'], e['cav']))
            elif e['box'] == 'POWER' and e['id'].startswith('k_'):
                at = pc.get((e['id'], e['cav']))
            elif e['id'] == 'fb_power' and e['cav'] in ('acps', 'acps_in'):
                at = pc['ACPS' if e['cav'] == 'acps' else 'ACPS IN']
            elif e['id'] in S.CHANNEL_SPLICES:
                CH = S.CHANNEL
                if S.REV >= 8:      # A20 a: the in-box splices under the deck (spec.SPLICES8)
                    sp_ = S.SPLICES8[e['id']]
                    at = dict(x=sp_['x'], y=sp_['y0'], lane=None, kind='splice', name=e['id'])
                else:
                    at = dict(x=CH['splice']['x0'], y=CH['y_sp'], lane=None, kind='splice', name=e['id'])
            part = e['part'] or fallback_part(e['box'], e, w['gauge'], w['unit'])
            if e['box'] in ('LOGIC', 'POWER') and part in S.TERM_SWAP:      # R123: the box takes the self-locking swap (harness follow-up)
                ends.append(dict(e, at=at, part=S.TERM_SWAP[part], harness_part=part, part_from='R123 swap'))
                continue
            ends.append(dict(e, at=at, part=part, part_from='harness' if e['part'] else 'parts list'))
            if e['id'] not in S.CHANNEL_SPLICES:      # a splice takes any number of wires (that is what it is for)
                term_load[(e['box'], e['id'], e['cav'])].append(w)
        w2 = dict(w, ends=ends)
        boxes = [e['box'] for e in ends if e['box']]
        w2['kind'] = ('internal' if len(boxes) == 2 and boxes[0] == boxes[1] else 'cross-box' if len(boxes) == 2 else 'external')
        out_wires.append(w2)
    # two wires crimped into one terminal: total cross-section against the terminal's range
    doubles = []
    for (bx, cid, cv), ws in term_load.items():
        if len(ws) < 2:
            continue
        part = next((e['part'] for w in out_wires if w['wire'] == ws[0]['wire'] for e in w['ends'] if e['id'] == cid and e['cav'] == cv), None)
        tot = sum(awg_mm2(w['gauge'], w['unit']) for w in ws)
        rng = TERM_RANGE.get(part)
        doubles.append(dict(box=bx, cavity='%s %s' % (cid, cv), wires=[w['wire'] for w in ws], mm2=round(tot, 2), part=part,
                            range=rng, over=bool(rng and tot > rng[1]) if part != 'Klauke 6R8' else False))
    return out_wires, doubles


def bundle_d(ods):
    return ods[0] if len(ods) == 1 else 1.2 * math.sqrt(sum(o * o for o in ods))


# ------------------------------------------------------------------ paths (box-local mm; z from the mount face)
PAN_TOP = S.PAN['z0'] + S.PAN['t']           # 4.0: belly pan floor top
BUNDLE_Z0 = PAN_TOP + 0.8                    # bundle bottom (as the CAD lanes)
EXIT_S = -30.0                               # every tail ends 30 mm past the box edge (as the CAD stubs)
LOOP_Y, LOOP_Z = -28.0, 30.0                 # LOGIC out-and-back loops turn here, over the other tails
JUMP_Z = 15.0                                # LOGIC direct jumpers under the deck: over the bundles, under the J4 channel levels (R94)
FRAME = {'LOGIC': ('x', 'y'), 'POWER': ('y', 'x')}     # (lateral axis, along axis); every exit is toward - along


def r_sup(od):
    """Centre-line bend radius where the wire is tied into its bundle: 3 x OD inside (FAA AC 43.13-1B 11-96)."""
    return max(3.0 * od + od / 2, 4.0)


def r_free(od):
    return 10.0 * od + od / 2


def pt(box, lat, along, z):
    return (lat, along, z) if FRAME[box][0] == 'x' else (along, lat, z)


def pack_u(members, wd, u_max=None, u_min=None):
    """Pack the wires into the exit's U-notch (round bottom of width wd on the pan floor, straight sides, open top): each wire,
    first joiner first, goes to the lowest free spot (then the most central), 0.2 mm off the notch and 0.15 off the next wire.
    Returns the top of the stack (z)."""
    zc, rn = PAN_TOP + wd / 2, wd / 2 - 0.2
    placed = []
    for m in members:
        r = m['od'] / 2
        best = None
        for iz in range(0, 400):
            z = PAN_TOP + 0.2 + r + iz * 0.1
            for il in range(0, int(rn * 20) + 1):
                for sgn in ((1,) if il == 0 else (1, -1)):
                    u = sgn * il * 0.05
                    inside = (abs(u) + r <= rn) if z >= zc else (math.hypot(u, z - zc) + r <= rn)
                    if (u_max is not None and u + r > u_max) or (u_min is not None and u - r < u_min):
                        inside = False                           # J2 (R94): the pan rib on one side, the pan's rounded corner on the other
                    if not inside:
                        continue
                    if any(math.hypot(u - u2, z - z2) < r + r2 + 0.15 for (u2, z2, r2) in placed):
                        continue
                    best = (u, z)
                    break
                if best:
                    break
            if best:
                break
        m['slot'] = best
        placed.append((best[0], best[1], r))
    return max(z + r for (u, z, r) in placed)


def pack(members, width=None):
    """members (sorted: first joiner first) -> slot (lateral offset, z) for each, rows bottom-up; the first joiners lie lowest,
    so a later wire always comes down on top. Inside a row the slots follow the cavities' lateral order (fewer crossings).
    width: the exit notch (the bundle stacks higher rather than wider than its notch)."""
    ods = [m['od'] for m in members]
    W = max(width if width else 1.25 * bundle_d(sorted(ods, reverse=True)), max(ods))
    rows, cur, wsum = [], [], 0.0
    for m in members:
        if cur and wsum + m['od'] + 0.25 > W:
            rows.append(cur)
            cur, wsum = [], 0.0
        cur.append(m)
        wsum += m['od'] + 0.25
    if cur:
        rows.append(cur)
    z = BUNDLE_Z0
    for row in rows:
        h = max(m['od'] for m in row)
        row.sort(key=lambda m: m['lat_c'])
        width = sum(m['od'] + 0.25 for m in row) - 0.25
        u = -width / 2
        for m in row:
            m['slot'] = (u + m['od'] / 2, z + m['od'] / 2)
            u += m['od'] + 0.25
        z += h + 0.25
    return z - BUNDLE_Z0                    # bundle height


def riser(box, m, L0, z_d):
    """Cavity -> straight down -> one bend toward the exit, easing sideways into its slot -> 30 mm past the box edge."""
    R = r_sup(m['od'])
    dl, zs = m['slot']
    lat_c, s_c = m['lat_c'], m['s_c']
    k = max(3.0 * R, 10.0)
    s2 = max(s_c - k, EXIT_S + 6.0)
    if box == 'LOGIC':     # J2 (R94): the sideways ease into the slot ends inside the box, so no wire scrapes a notch edge in the pan wall
        s2 = max(s2, S.SKIRT + S.PCLR + S.PAN['t'] + 1.5)
    return [pt(box, lat_c, s_c, z_d - 0.2), pt(box, lat_c, s_c, zs), pt(box, L0 + dl, s2, zs), pt(box, L0 + dl, EXIT_S, zs)], R


def seg_pt_dist(a, b, p):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(ax + t * dx - p[0], ay + t * dy - p[1])


def strip_blocks():
    """Plan rectangles (x0, y0, x1, y1) a LOGIC jumper at JUMP_Z cannot pass: each strip with its jumper lugs (palm to the
    sleeve on the input line), as the build places them."""
    out = []
    for col, (cx, fuses) in S.MINI_COLS.items():
        sd = S.MINI_IN[col]
        xin = cx + sd * S.MINI_BLADE_X
        xpm = xin + sd * S.JLUG['ax']
        face = xpm + sd * S.JLUG['t'] / 2
        y0, y1 = S.STRIP_Y[col]
        out.append((min(face, face + sd * S.STRIP['t']), y0, max(face, face + sd * S.STRIP['t']), y1))      # the strip
        for i, (nm, amps) in enumerate(fuses):                                                            # each jumper lug
            if amps and S.mini_stud(col, i):
                y = S.mini_y(col, i)
                xs = (face, xin - sd * S.JLUG['sleeve'] / 2)
                out.append((min(xs), y - S.JLUG['ring'] / 2, max(xs), y + S.JLUG['ring'] / 2))
    return out


def direct_jumper(a, b, od, risers, z=None, first=None):
    """LOGIC fuse -> relay (no strip in between): under the deck at JUMP_Z, the dog-leg with the fewest riser hits."""
    cands = [[a, b], [a, (b[0], a[1]), b], [a, (a[0], b[1]), b]]
    y0, y1 = min(a[1], b[1]) - 25.0, max(a[1], b[1]) + 25.0
    x0, x1 = min(a[0], b[0]) - 25.0, max(a[0], b[0]) + 25.0
    for k in range(int(y1 - y0) * 2 + 1):            # a dog-leg along y, every 0.5 mm
        ym = y0 + 0.5 * k
        cands.append([a, (a[0], ym), (b[0], ym), b])
    for k in range(int(x1 - x0) * 2 + 1):            # or along x
        xm = x0 + 0.5 * k
        cands.append([a, (xm, a[1]), (xm, b[1]), b])
    for i in range(0, int(x1 - x0) + 1, 2):          # two dog-legs (x then y), 2 mm grid
        for j in range(0, int(y1 - y0) + 1, 2):
            xm, ym = x0 + i, y0 + j
            cands.append([a, (xm, a[1]), (xm, ym), (b[0], ym), b])
            cands.append([a, (a[0], ym), (xm, ym), (xm, b[1]), b])
    best = None
    blocks = strip_blocks()
    R = r_sup(od)
    for c in cands:
        segs = [math.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(len(c) - 1)]
        if min(segs) < 0.01:
            continue
        if first and (c[1][0] - c[0][0]) * first[0] + (c[1][1] - c[0][1]) * first[1] < -1e-6:
            continue                                  # it leaves a splice end: never back over the splice (no U-turn)
        hits = 1000 if any(L_ < 2 * R + 0.5 for L_ in segs) else 0     # every bend needs its room (3 x OD): two bends per segment
        for i in range(len(c) - 1):                  # the copper strips stand up to z 31.3, above JUMP_Z: no crossing them
            (xa, ya), (xb, yb) = c[i], c[i + 1]
            n = int(max(abs(xb - xa), abs(yb - ya)) / 0.5) + 1
            if any(bx0 - od / 2 - 0.3 < xa + (xb - xa) * t / n < bx1 + od / 2 + 0.3 and by0 - od / 2 - 0.3 < ya + (yb - ya) * t / n < by1 + od / 2 + 0.3
                   for t in range(n + 1) for (bx0, by0, bx1, by1) in blocks):
                hits += 100
                break
        for (p, odp) in risers:
            if math.hypot(p[0] - a[0], p[1] - a[1]) < 0.5 or math.hypot(p[0] - b[0], p[1] - b[1]) < 0.5:
                continue
            for i in range(len(c) - 1):
                if seg_pt_dist(c[i], c[i + 1], p) < (od + odp) / 2 + 0.3:
                    hits += 1
                    break
        L = sum(math.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(len(c) - 1))
        if any(not (7.0 <= x_ <= S.LOGIC['L'] - 7.0 and 7.0 <= y_ <= S.D - 7.0) for (x_, y_) in c):
            continue                                  # stays inside the box
        key = (hits, L) if first is None else (hits // 100, hits % 100 * 15.0 + L)   # A20 a legs: short first, a riser touch (insulation) costs 15 mm
        if best is None or key < best[0]:
            best = (key, c, hits)
    _, c, hits = best
    z_d = S.LOGIC['z_d']
    zz = JUMP_Z if z is None else z
    pts = [(a[0], a[1], z_d - 0.2)] + [(x, y, zz) for (x, y) in c] + [(b[0], b[1], z_d - 0.2)]
    return pts, hits


def channel_route8(w):
    """Rev 8 (J4 = B): a Bus 1 fuse -> relay 30 wire that crosses the strips. Down out of the fuse cavity, sideways to x_fwd, forward,
    along the front in front of the spine, rearward between the Bus 2 outputs and micro column 0 (x_etb, for a column 0 relay) or between
    the micro columns (x_hr, column 1), then 45 deg into the relay cavity; each wire on its own level (spec.CHANNEL8)."""
    C = S.CHANNEL
    k = S.CHANNEL8['key'][w['wire']]
    z, zc = S.CHANNEL8['z'][k], S.LOGIC['z_d'] - 0.2
    fuse = next(e for e in w['ends'] if e['id'] == 'fb_logic' and e.get('at'))
    rel = next(e for e in w['ends'] if e['id'].startswith('k_') and e.get('at'))
    x, y = fuse['at']['x'], fuse['at']['y']
    c = rel['at']
    xr = C['x_etb'] if c['x'] < sum(S.MICRO_COLS) / 2 else C['x_hr']
    return [(x, y, zc), (x, y, z), (C['x_fwd'], y - 10.0, z), (C['x_fwd'], C['y'], z), (xr, C['y'], z), (xr, c['y'] - abs(c['x'] - xr), z),
            (c['x'], c['y'], z), (c['x'], c['y'], zc)], k


def splice_route(w, risers, wires):
    """A20 a: each wire leaves the splice from the end that faces its other end (no U-turn), on the splice's level; the dog-leg with the
    fewest riser hits (direct_jumper's search). The wires at one splice end fan out 1 mm apart so no two start inside each other."""
    e_sp = next(e for e in w['ends'] if e['id'] in S.SPLICES8)
    sid = e_sp['id']
    sp_ = S.SPLICES8[sid]

    def far(w_):
        o = next(e for e in w_['ends'] if e['id'] != sid)
        return (o['at']['x'], o['at']['y'])

    def end_of(w_):
        return 'front' if far(w_)[1] < sp_['y0'] + sp_['L'] / 2 else 'rear'
    mine = end_of(w)
    same = [w_['wire'] for w_ in wires if any(e['id'] == sid for e in w_['ends']) and end_of(w_) == mine]
    k = same.index(w['wire'])
    dx = (k - (len(same) - 1) / 2.0) * 1.0
    y_in, y_out = (sp_['y0'] + 1.0, sp_['y0'] - 0.5) if mine == 'front' else (sp_['y0'] + sp_['L'] - 1.0, sp_['y0'] + sp_['L'] + 0.5)
    a = far(w)
    pts, hits = direct_jumper((sp_['x'] + dx, y_out), a, w['od'], risers, z=sp_['z'], first=(0.0, -1.0) if mine == 'front' else (0.0, 1.0))
    pts = [(sp_['x'] + dx, y_in, sp_['z'])] + pts[1:]
    if w['wire'] == sp_['feed']:
        pts = list(reversed(pts))      # the feed runs fuse -> splice
    return pts, hits


def channel_route(w):
    """J4 = B (R94): a LOGIC wire that has to cross the strips runs in the front channel (S.CHANNEL), each on its own level.
    Fuse side: down out of the fuse cavity, sideways to x_fwd (between the belly pan wall and the Bus 1 output risers), forward,
    round the corner along the front in front of the spine; a splice feed then steps into the splice line and ends at the splice.
    Relay side: from the splice end (or straight on for ETB) to the relay cavity, the last straight long enough for the bend up."""
    C, Z = S.CHANNEL, S.CHANNEL['z']
    sp = C['splice']
    zc = S.LOGIC['z_d'] - 0.2
    fuse = next((e for e in w['ends'] if e['id'] == 'fb_logic' and e.get('at')), None)
    spl = next((e for e in w['ends'] if e['id'] in S.CHANNEL_SPLICES), None)
    rel = next((e for e in w['ends'] if e['id'].startswith('k_') and e.get('at')), None)

    def fuse_side(at, z):
        x, y = at['x'], at['y']
        return [(x, y, zc), (x, y, z), (C['x_fwd'], y - 10.0, z), (C['x_fwd'], C['y'], z)]

    def to_splice(z):
        x_s = 18.0
        return [(x_s, C['y'], z), (x_s + (C['y_sp'] - C['y']) / math.tan(math.radians(15.0)), C['y_sp'], z), (sp['x0'], C['y_sp'], z)]
    if fuse and spl:                                       # HL / HR fuse out -> its splice
        k = 'HL' if spl['id'] == 'sp_hl' else 'HR'
        return fuse_side(fuse['at'], Z[k]) + to_splice(Z[k]), k
    if fuse and rel:                                       # ETB: fuse -> along the front -> rearward at x_etb -> 45 deg into the relay
        z = Z['ETB']
        c = rel['at']
        return fuse_side(fuse['at'], z) + [(C['x_etb'], C['y'], z), (C['x_etb'], c['y'] - (c['x'] - C['x_etb']), z), (c['x'], c['y'], z),
                                           (c['x'], c['y'], zc)], 'ETB'
    if spl and rel:                                        # splice -> relay 30 / 86
        k = ('HL' if spl['id'] == 'sp_hl' else 'HR') + ('30' if rel['cav'] == 'c1' else '86')
        z = Z[k]
        c = rel['at']
        p0 = (sp['x1'], C['y_sp'], z)
        if k == 'HL30':
            mid = [(42.0 + S.PEM_GROW / 2 + S.FUSE_GROW, C['y_sp'], z)]     # 2.0 past the splice end (it moves with the gap, N2)
        elif k == 'HL86':
            mid = [(c['x'], 7.6, z)]
        elif k == 'HR30':
            mid = [(C['x_hr'], C['y_sp'], z), (C['x_hr'], c['y'] - (C['x_hr'] - c['x']), z)]
        else:
            mid = [(C['x_hr'], C['y_sp'], z), (C['x_hr'], c['y'] - 2.0 * (C['x_hr'] - c['x']), z)]
        return [p0] + mid + [(c['x'], c['y'], z), (c['x'], c['y'], zc)], k
    raise ValueError('channel wire %s: no route for its ends %s' % (w['wire'], [(e['id'], e['cav']) for e in w['ends']]))


def all_cavities():
    """Every terminal cavity the bases cut (spare positions too), box-local mm: (box, key) -> dict(x, y, kind)."""
    out = {}
    for (col, i, nm, amps, cx, y) in S.mini_list():
        sd = S.MINI_IN[col]
        if True:
            out[('LOGIC', '%s-%d' % (col, i + 1))] = dict(x=cx - sd * S.MINI_BLADE_X, y=y, kind='fuse out', fuse=nm, amps=amps)
            out[('LOGIC', '%s-%d IN' % (col, i + 1))] = dict(x=cx + sd * S.MINI_BLADE_X, y=y, kind='fuse in', fuse=nm, amps=amps,
                                                             jumper=bool(amps) and S.mini_stud(col, i))
    k = 0
    for cx in S.MICRO_COLS:
        for cy in S.MICRO_Y:
            k += 1
            for tn, (u, v) in S.MICRO_PINS.items():
                out[('LOGIC', 'M%d %s' % (k, tn))] = dict(x=cx + u, y=cy + v, kind='micro ' + tn)
    for i, nm in enumerate(S.IN_RELAY):
        cx = S.F7_X[1] if i % 2 == 0 else S.F7_X[0]
        cy = S.AMI_Y0 + i * S.AMI_PITCH
        P_ = S.RELAY_B_PINS if nm == S.RELAY_B['pos'] else S.F7_PINS     # the cavities named by the real blade (fit audit 2026-10-18)
        pins = [(tn, cx - v, cy + u) for tn, (u, v) in P_.items()]
        for (tn, x, y) in pins:
            out[('POWER', 'R%d %s' % (i + 1, tn))] = dict(x=x, y=y, kind='F7 ' + tn, relay=nm)
    out[('POWER', 'ACPS IN')] = dict(x=S.F7_X[0] - S.MINI_BLADE_X, y=S.ACPS_Y, kind='acps in')
    out[('POWER', 'ACPS')] = dict(x=S.F7_X[0] + S.MINI_BLADE_X, y=S.ACPS_Y, kind='acps out')
    return out


def terminal_cavities(wires):
    """J2 = B (R94): the terminal in every cavity and the wire on it - the harness part and wire where a harness wire lands, the
    cavity's default (S.TERM_DEFAULT, the largest it takes) for a spare, the 14 AWG CAD jumper on a LOGIC stud input."""
    cav = all_cavities()
    at = {}
    for w in wires:
        for e in w['ends']:
            a = e.get('at')
            if a and e['box'] in ('LOGIC', 'POWER') and a.get('kind') != 'splice':
                at.setdefault((e['box'], round(a['x'], 2), round(a['y'], 2)), []).append((w, e))
    out = []
    for (box, key), c in sorted(cav.items()):
        hits = at.get((box, round(c['x'], 2), round(c['y'], 2)), [])
        if hits:
            parts = sorted({e['part'] for (w, e) in hits if e['part']})
            part = parts[0] if parts else S.TERM_DEFAULT[c['kind']][0]
            part = S.TERM_SWAP.get(part, part)          # R123: the box is built with the self-locking swap
            od = max(w['od'] for (w, e) in hits)
            g = max((w['gauge'] for (w, e) in hits if isinstance(w['gauge'], int)), default=None)
            src, wl = 'harness', [w['wire'] for (w, e) in hits]
        elif c.get('jumper'):
            g_, part, _lug, _d = S.jumper(c['amps'])     # markup 2026-10-17: each jumper sized by its own fuse
            od, src, wl, g = OD[g_], 'CAD jumper %d AWG' % g_, [], g_
        else:
            part, g = S.TERM_DEFAULT[c['kind']]
            if c.get('relay') == S.RELAY_B['pos'] and c['kind'] in S.TERM_DEFAULT_B:     # rev 8: the vacant Mini ISO seat R1, a 30 A / 10 AWG spare (A86 a)
                part, g = S.TERM_DEFAULT_B[c['kind']]
            part, g = S.TERM_DEFAULT_CAV.get((box, key), (part, g)) if S.REV >= 8 else (part, g)
            od, src, wl = OD[g], ('spare (kept cut)' if S.REV >= 8 and (box, key) in S.KEEP_CUT else 'spare (largest wire it takes)'), []
        out.append(dict(box=box, cav=key, x=round(c['x'], 3), y=round(c['y'], 3), kind=c['kind'], part=part, wire_od=od, source=src, wires=wl,
                        hole=[round(v, 3) for v in S.hole(part, c['kind'])] if part in S.TERM else None,
                        zones=None, awg=g))
        if S.twist_on(box, key, c['kind']) and part in S.REAL:    # keyed twist-lock seat (spec.TWIST, Dan 2026-11-16)
            out[-1]['lock'] = 'twist'
    for c in out:                        # R121: the zones, the H-lance window opening away from the cavity's neighbours
        if c['hole'] and c.get('lock') == 'twist':
            sd = S.lance_side(c, out)
            c['zones'] = [[None if v is None else round(v, 3) for v in z] for z in S.twist_zones(c['part'], c['kind'], c['wire_od'], c['awg'], sd)]
            c['twist'] = S.twist_check(c['part'], c['kind'], c['wire_od'], c['awg'], sd)
        elif c['hole']:
            c['zones'] = [[None if v is None else round(v, 3) for v in z] for z in S.zones(c['part'], c['kind'], S.lance_side(c, out))]
    return out


def main():
    wires, doubles = plan()
    per_box = collections.Counter()
    for w in wires:
        for e in w['ends']:
            if e['box']:
                per_box[e['box']] += 1
    strip_x = {c: S.MINI_COLS[c][0] for c in S.MINI_COLS}
    ZD = {'LOGIC': S.LOGIC['z_d'], 'POWER': S.POWER['z_d']}
    # ---- classify: LOGIC internal wires that must cross a strip loop out of the front exit and back in
    for w in wires:
        ats = [e for e in w['ends'] if e.get('at')]
        w['ats'] = ats
        w['loop'] = w['direct'] = w['channel'] = w['spliced'] = False
        if S.REV >= 8 and w['kind'] == 'internal' and len(ats) == 2 and all(e['box'] == 'LOGIC' for e in ats):
            # rev 8: the Bus 1 -> relay wires that cross the strips run in the front channel (J4 = B, levels spec.CHANNEL8); the A20 a splice
            # wires on their splice's level; the rest are direct jumpers under the deck
            w['channel'] = w['wire'] in S.CHANNEL8['key']
            w['spliced'] = any(e['id'] in S.SPLICES8 for e in ats)
            w['direct'] = not (w['channel'] or w['spliced'])
        elif w['kind'] == 'internal' and len(ats) == 2 and all(e['box'] == 'LOGIC' for e in ats):
            xs = sorted(e['at']['x'] for e in ats)
            crosses = any(xs[0] < sx < xs[1] for sx in (strip_x['BUS1'] + 6.0, strip_x['BUS2'] - 6.0))
            # J4 = B (R94): a wire that crosses the strips, or ends at a channel splice, runs in the front channel
            w['channel'] = crosses or any(e['id'] in S.CHANNEL_SPLICES for e in ats)
            w['direct'] = not w['channel']
    # ---- lane members (one per wire end that leaves through an exit)
    lanes = collections.defaultdict(list)
    for w in wires:
        if w['direct'] or w['channel'] or w['spliced']:
            continue
        for e in w['ats']:
            if e['at']['lane'] is None:
                continue
            box = e['box']
            lat_ax, al_ax = FRAME[box]
            lanes[(box, e['at']['lane'][1])].append(dict(wire=w['wire'], od=w['od'], end='%s %s' % (e['id'], e['cav']), box=box,
                                                        lat_c=e['at'][lat_ax], s_c=e['at'][al_ax]))
    cad = json.load(open(CAD_REPORT, encoding='utf-8'))
    cad_lanes = {(b, round(l['at'], 2)): l for b, L in cad['lanes'].items() for l in L}
    exits, box_paths = [], collections.defaultdict(list)
    for (box, L0), ms in sorted(lanes.items()):
        ms.sort(key=lambda m: -m['s_c'])                 # farthest from the exit joins first (lowest slots)
        d = bundle_d(sorted([m['od'] for m in ms], reverse=True))
        c = cad_lanes.get((box, round(L0, 2))) or next((v for (b_, x_), v in cad_lanes.items() if b_ == box and abs(x_ - L0) < 0.06), None)   # the build reports x to 0.1
        cad_d = c['d'] if c else None
        opening = round(cad_d + 1.6, 2) if cad_d else None
        xr = S.LANE_X.get((box, L0))
        top = pack_u(ms, opening, *((xr[1] - L0, xr[0] - L0) if xr else (None, None))) if opening else BUNDLE_Z0 + pack(ms)
        wall_top = ZD[box] + S.PAN['over']            # the notch is open up to the pan wall top
        exits.append(dict(box=box, lane=L0, wires=len(ms), d=round(d, 2), stack_top=round(top, 2), pan_wall_top=wall_top, deck=ZD[box],
                          cad_wires=c['wires'] if c else 0, cad_d=cad_d, opening=opening, margin=round(opening - d, 2) if opening else None,
                          fits=bool(opening and top <= ZD[box] - 1.0), what=[m['end'] for m in ms]))
        for m in ms:
            pts, R = riser(box, m, L0, ZD[box])
            box_paths[m['wire']].append(dict(box=box, lane=L0, slot=m['slot'], pts=pts, R=R, end=m['end']))
    # ---- LOGIC loops: join the two tails with a U over the other tails, outside the front edge
    for w in wires:
        if not w['loop']:
            continue
        a, b = box_paths[w['wire']]
        pa, pb = a['pts'], b['pts']
        za, zb = pa[-1][2], pb[-1][2]
        xa, xb = pa[-1][0], pb[-1][0]
        ease = lambda p_: (p_[0], max(p_[1], -10.0), p_[2])        # the easing point stays inside -10, the U starts at -18
        u = [(xa, -18.0, za), (xa, LOOP_Y, LOOP_Z), (xb, LOOP_Y, LOOP_Z), (xb, -18.0, zb)]
        box_paths[w['wire']] = [dict(box='LOGIC', lane=[a['lane'], b['lane']], R=a['R'], loop=True,
                                     pts=pa[:2] + [ease(pa[2])] + u + [ease(pb[2])] + list(reversed(pb[:2])))]
    # ---- LOGIC direct jumpers under the deck
    risers = []
    used = {}
    for w in wires:
        for e in w['ats']:
            if e['box'] == 'LOGIC':
                used[(e['at']['x'], e['at']['y'])] = w['od']
    risers += [((x, y), od) for (x, y), od in used.items()]
    for (col, i, nm, amps, cx, y) in S.mini_list():         # the input jumpers (CAD), one per stud with a fuse, sized by the fuse
        if amps and S.mini_stud(col, i):
            risers.append(((cx + S.MINI_IN[col] * S.MINI_BLADE_X, y), OD[S.jumper(amps)[0]]))
    jumper_hits = {}
    for w in wires:
        if not w['direct']:
            continue
        a, b = w['ats']
        pts, hits = direct_jumper((a['at']['x'], a['at']['y']), (b['at']['x'], b['at']['y']), w['od'], risers)
        jumper_hits[w['wire']] = hits
        box_paths[w['wire']] = [dict(box='LOGIC', lane=None, pts=pts, R=r_sup(w['od']), direct=True)]
    # ---- J4 = B: the front channel
    channel = {}
    for w in wires:
        if not w['channel']:
            continue
        pts, k = channel_route8(w) if S.REV >= 8 else channel_route(w)
        channel[w['wire']] = k
        box_paths[w['wire']] = [dict(box='LOGIC', lane=None, pts=pts, R=r_sup(w['od']), channel=k)]
    CH = S.CHANNEL
    if S.REV >= 8:      # A20 a: the in-box splices, each along y under the deck; feed and legs on the splice's own level
        splices, spliced = [], {}
        for sid, sp_ in S.SPLICES8.items():
            splices.append(dict(id=sid, box='LOGIC', p0=(sp_['x'], sp_['y0'], sp_['z']), p1=(sp_['x'], sp_['y0'] + sp_['L'], sp_['z']), od=sp_['od'],
                                basis='est (solder joint, adhesive-lined heat shrink over; A20 a)'))
        for w in wires:
            if not w['spliced']:
                continue
            pts, hits = splice_route(w, risers, wires)
            spliced[w['wire']] = hits
            box_paths[w['wire']] = [dict(box='LOGIC', lane=None, pts=pts, R=r_sup(w['od']), spliced=True)]
    else:
        spliced = {}
        splices = [dict(id=sid, box='LOGIC', p0=(CH['splice']['x0'], CH['y_sp'], CH['z'][k]), p1=(CH['splice']['x1'], CH['y_sp'], CH['z'][k]),
                        od=CH['splice']['od'], basis='est (generic solder splice, adhesive heat shrink over)') for sid, k in (('sp_hl', 'HL'), ('sp_hr', 'HR'))]
    for w in wires:
        w['box_paths'] = box_paths.get(w['wire'], [])
        w.pop('ats', None)
    res = dict(per_box_wire_ends=per_box, kinds=collections.Counter(w['kind'] for w in wires), wires=wires, doubles=doubles,
               loops=[w['wire'] for w in wires if w['loop']], direct=jumper_hits, exits=exits, channel=channel, splices=splices, spliced=spliced,
               cavities=terminal_cavities(wires),
               constants=dict(EXIT_S=EXIT_S, BUNDLE_Z0=BUNDLE_Z0, LOOP_Y=LOOP_Y, LOOP_Z=LOOP_Z, JUMP_Z=JUMP_Z))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), indent=1, default=list)
    print('wire ends per box:', dict(per_box), '| wires:', dict(res['kinds']))
    print('LOGIC wires that loop out of the front exit and back in (they cannot cross the strips):', res['loops'])
    print('LOGIC direct jumpers under the deck (riser hits):', jumper_hits)
    print('LOGIC front channel (J4 = B):', channel)
    print('LOGIC in-box splice wires (A20 a, riser hits):', spliced)
    for d_ in doubles:
        print('two wires in one terminal: %(box)s %(cavity)s %(wires)s = %(mm2)s mm2 in %(part)s range %(range)s over=%(over)s' % d_)
    for x in exits:
        print('exit %-5s lane %6.2f: %2d wires (round bundle d %.1f) | notch %s wide (CAD %s wires) | packed in the U: top z %.1f, deck %.1f -> %s' % (
            x['box'], x['lane'], x['wires'], x['d'], x['opening'], x['cad_wires'], x['stack_top'], x['deck'], 'fits' if x['fits'] else 'DOES NOT FIT'))
    print('wrote', os.path.relpath(OUT, REPO))


if __name__ == '__main__':
    main()
