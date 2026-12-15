"""Per-box parts lists for the custom fuse + relay boxes (cad/fusebox).

Writes the rev 8 CSVs (the selected build):
    cad/fusebox/rev8/fusebox-parts-power.csv     POWER box (glove box)
    cad/fusebox/rev8/fusebox-parts-logic.csv     LOGIC box (glove box)
    cad/fusebox/rev8/fusebox-parts-battrelay.csv battery relay block (trunk)
The rev 6 / rev 7 lists and the reports they were built from were deleted 2026-11-16 (Dan A59 a; git history keeps them), so
--rev 6 / --rev 7 are refused; the rev < 8 branches below stay only so the rev 8 output is byte-for-byte unchanged.
docs/sourcing/build_project_bom.py reads these three files (the ONE project BOM, Mechanical section).

Counts come from spec.py (fuse slots, relay positions, wire gauges) and fusebox_report.json (printed volumes), so a
change to the boxes changes the lists. Every part number is checked against a maker sheet; the 'checked' column says
which. DECISIONS R82 (Dan 2026-10-14): every line is a real part you can buy, with a live source link - no TBD, no "or equivalent",
no generic placeholder; the 3D-printed box parts are the one exception (STL/STEP file + PA12, no link). Order (R38): on-hand TE list -> TE -> approved suppliers ->
others with a reason. On-hand quantities are qty_ordered from docs/sourcing/te-on-hand-bom.csv, handed out box by box
(POWER, LOGIC, BATTRELAY) so one shelf quantity is never counted twice. Prices: 'seen' = read on a listing 2026-10-14,
'est' = typical distributor price, not checked (they move).

    python cad/fusebox/src/parts_lists.py            (rev 8, the selected build: cad/fusebox/rev8/ all three lists)
    python cad/fusebox/src/parts_lists.py --check    (rev 8 only: lint + the three CSVs current; Dan A59 a)
Claude Code, 2026-10-14. Rev 6 (DECISIONS R85): M6 limiters everywhere (C1), no mount bolts / nuts (C3: out of scope - the box
lists hold the boxes only), mini fuse input jumpers (C4), one 40 mm standoff (B5).
"""
import csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spec as S

FB = os.path.dirname(HERE)                                   # cad/fusebox
REPO = os.path.dirname(os.path.dirname(FB))
ONHAND_CSV = os.path.join(REPO, 'docs', 'sourcing', 'te-on-hand-bom.csv')
FILES = {'POWER': 'fusebox-parts-power.csv', 'LOGIC': 'fusebox-parts-logic.csv', 'BATTRELAY': 'fusebox-parts-battrelay.csv'}
# Written / checked for rev 6: LOGIC + battery block only. The rev 6 POWER list (cad/fusebox/fusebox-parts-power.csv) was deleted
# 2026-11-09 (Dan V1 a): superseded by rev7/fusebox-parts-power.csv (R155 / N37 C-straps); git history keeps it.
WRITE6 = {b: fn for b, fn in FILES.items() if b != 'POWER'}
BOX_NAME = {'POWER': 'POWER box (glove box)', 'LOGIC': 'LOGIC box (glove box)', 'BATTRELAY': 'Battery relay block (trunk)'}
COLS = ['box', 'group', 'item', 'part_number', 'maker', 'description', 'qty_need', 'qty_spare', 'own', 'buy',
        'unit_usd', 'line_usd', 'price_basis', 'source_url', 'checked_against', 'note']

RS = {   # RS PRO stock numbers and the listing each was read on
    'M5x10': ('RS 287-3921', 'https://th.rs-online.com/web/p/hex-bolts/2873921', 'RS PRO A2/304 stainless hex bolt M5 x 10, DIN 933'),
    'M5x12': ('RS 484-0098', 'https://ph.rs-online.com/web/p/hex-bolts/4840098', 'RS PRO stainless hex bolt M5 x 12, DIN 933 (feature text: A4 / 316)'),
    'M5x16': ('RS 263-2205', 'https://ph.rs-online.com/web/p/hex-bolts/2632205', 'RS PRO stainless hex bolt M5 x 16, DIN 933 (grade not stated on the listing)'),
    'M5set': ('RS 137-809', 'https://uk.rs-online.com/web/p/grub-screws-set-screws/0137809', 'RS PRO A2/304 stainless hex socket set screw M5 x 12, DIN 916'),
    'M5nut': ('RS 264-6432', 'https://se.rs-online.com/web/p/products/2646432', 'RS PRO A2/304 stainless serrated flange hex nut M5, DIN 6923'),
    'M5nut934': ('RS 527-268', 'https://nz.rs-online.com/web/p/hex-nuts/0527268', 'RS PRO plain stainless hex nut M5, DIN 934, 4 mm high (grade not stated on the listing)'),
    'M8bolt': ('RS 190-276', 'https://ph.rs-online.com/web/p/hex-bolts/0190276', 'RS PRO stainless hex bolt M8 x 25, DIN 933 (grade not stated on the listing)'),
    'M8nut': ('RS 530-769', 'https://hkcn.rs-online.com/web/p/products/530769', 'RS PRO A2/304 stainless hex nut M8, DIN 934'),
    'M8wash': ('RS 797-6068', 'https://th.rs-online.com/web/p/washers/7976068', 'RS PRO stainless plain washer M8, DIN 125A'),
    'M6bolt16': ('RS 190-169', 'https://ie.rs-online.com/web/p/hex-bolts/0190169', 'RS PRO stainless (A4 / 316) hex bolt M6 x 16, DIN 933'),
    'M6bolt25': ('RS 264-6468', 'https://au.rs-online.com/web/p/hex-bolts/2646468', 'RS PRO stainless (A4 / 316) hex bolt M6 x 25, DIN 933'),
    'M6nut': ('RS 527-274', 'https://nl.rs-online.com/web/p/hex-nuts/0527274', 'RS PRO A2/304 stainless hex nut M6, DIN 934'),
    'M6wash': ('RS 287-3962', 'https://se.rs-online.com/web/p/washers/2873962', 'RS PRO A2/304 stainless plain washer M6, BS 4320C'),
    'M4x8': ('RS 287-3915', 'https://uk.rs-online.com/web/p/hex-bolts/2873915', 'RS PRO A2/304 stainless hex bolt M4 x 8, DIN 933'),
    'M4spring': ('RS 231-0691', 'https://se.rs-online.com/web/p/washers/2310691', 'RS PRO AISI 301 stainless spring washer M4, DIN 127B, 0.9 thick'),
}
EFC_URL = 'https://efc-intl.com/compare/metal-compression-limiters/standard-solid-knurled-compression-limiters'
TE_320554 = 'https://www.te.com/en/product-320554.html'
FUTURE_53941 = 'https://www.futureelectronics.com/p/interconnect--pin-and-socket-connectors--crimp-terminals/53941-1-te-connectivity-5139464'
AWC_M22759_16_14 = 'https://www.awcwire.com/product/m22759_16-14'
ATM_URL = {2: 'https://www.standardelectricsupply.com/Bussmann-ATM-2-Automotive-Fuse', 5: 'https://www.stanion.com/Product/atm5bus',
           7.5: 'https://www.stanion.com/Product/atm71-2bus', 10: 'https://stanion.com/Product/atm10bus',
           15: 'https://www.vanmeterinc.com/catalog/electrical/fuses/automotive-fuses/eaton-atm-15', 20: 'https://www.stanion.com/Product/atm20bus'}
AMI_URL = {30: 'https://www.waytekwire.com/product/eaton-s-bussmann-series-ami-30-bolt-down-fuse',
           40: 'https://www.waytekwire.com/product/eaton-s-bussmann-series-ami-40-bolt-down-fuse',
           50: 'https://waytekwire.com/product/eaton-s-bussmann-series-ami-50-bolt-down-fuse',
           60: 'https://www.waytekwire.com/product/eaton-s-bussmann-series-ami-60-bolt-down-fuse'}
KLAUKE = {'2R5': ('Klauke 2R5', 'https://www.buerklin.com/en/p/klauke/cable-lugs/2r5/07F2065/'),
          '3R5': ('Klauke 3R5', 'https://www.rapidonline.com/klauke-3r5-crimp-cable-lug-180-m5-16mm-1pc-04-6165'),     # K5 a: plain 3R5, not 3R5MS
          '6R8': ('Klauke 6R8', 'https://www.buerklin.com/en/p/klauke/cable-lugs/6r8/07F2081/'),
          '1R6': ('Klauke 1R6', 'https://www.voltus.com/en/klauke-1r6-tube-cable-lug-m6-without-viewing-hole-6-mm.html')}
TE =  lambda pn: 'https://www.te.com/en/product-%s.html' % pn
DS_V23136 = 'TE data sheet V23136X0000A004 (Power Relay F4 A, 2023-09)'
DS_VCF = 'TE data sheet VCF7-X0000-A001 (Connectors for Mini / Maxi ISO relays)'

REV7_DIR = os.path.join(FB, 'rev7')
FILES7 = {'POWER': 'fusebox-parts-power.csv'}   # rev 7: only the POWER box (with the bus bar in it) changes
REV8_DIR = os.path.join(FB, 'rev8')               # rev 8 (Dan A15 b, 2026-11-12): all three lists, from the rev 8 model and its wire plan
FILES8 = dict(FILES)


def rev_dir(rev):
    return {7: REV7_DIR, 8: REV8_DIR}.get(rev, FB)


def load_print(rev):
    try:
        return json.load(open(os.path.join(rev_dir(rev), 'fusebox_report.json'))).get('printed_parts', {})
    except OSError:
        return {}


PRINT = load_print(6)
mass = lambda k: PRINT.get(k, {}).get('volume_cm3', 0.0)


def on_hand():
    out = {}
    with open(ONHAND_CSV, encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh):
            out[r['pn']] = int(r['qty_ordered'])
    return out


# ---------------------------------------------------------------- counts from spec.py (per rev: counts(rev) after spec.use_rev)
MICRO_FORM_C = {'6-1419137-4'}


def counts(rev):
    """Module counts for one rev: spec.use_rev(rev) first (rev 6 / 7 = the values they were built with, rev 8 = spec.REV8)."""
    global IN_USED, OUT_USED, N_IN, N_OUT, N_POS, mini_by_rating, MICRO_USED, F7_USED, n_micro_coil, n_micro_load, PLAN_REV
    S.use_rev(rev)
    PLAN_REV = rev
    IN_USED = [(nm, a) for nm, a in S.AMI_ROWS['IN'][:S.AMI_SLOTS['IN']] if a]
    OUT_USED = [(nm, a) for nm, a in S.AMI_ROWS['OUT'][:S.AMI_SLOTS['OUT']] if a]
    N_IN, N_OUT = S.AMI_SLOTS['IN'], S.AMI_SLOTS['OUT']
    N_POS = N_IN + N_OUT                                        # built positions (14)
    mini_by_rating = {}
    for col, (x, fuses) in S.MINI_COLS.items():
        for nm, a in fuses:
            if a:
                mini_by_rating[a] = mini_by_rating.get(a, 0) + 1
    assert rev >= 8 or S.ACPS[1] == 10
    MICRO_USED = [p for p in S.MICRO_POS if p[1]]
    F7_USED = [p for p in S.F7_POS if p[1] and p[0] != 'heater']
    n_micro_coil = 2 * len(MICRO_USED)
    # micro relay load terminals: 2 on a form A, 3 on a form C (te-on-hand-bom.csv notes: 1 form A NO / 1 form C CO)
    n_micro_load = sum(3 if p[1] in MICRO_FORM_C else 2 for p in MICRO_USED)


counts(7)


# R120 / tracker row 121, closed (store archives) (Dan M6 = A, 2026-10-15): an RNF-100 build-up sleeve under the insulation crimp of every thin-wall wire end below
# its terminal's insulation range (spec.build_up), counted per box from the rev 7 wire plan. Sold as 4 ft (1220 mm) black sticks; one end
# takes SLEEVE_CUT mm per layer. Newark listings read 2026-10-15 (R38: TE part, through a distributor - not on hand; the on-hand
# RNF-100-3/64 is too small, 1.2 mm expanded).
SLEEVE_CUT, STICK = 15.0, 1220.0
SLEEVE_BUY = {'RNF-100-3/32': ('RNF-100-3/32-0-STK', 2.83, 'est', 'https://www.newark.com/raychem-te-connectivity/rnf-100-3-32-0-stk/heatshrink-2-4mm-black-1-2m/dp/01M8679',
                               'TE page product-5052942064 (2.4 mm expanded / 1.2 mm recovered, wall 0.5, 1220 mm, black, Active); Newark 01M8679'),
              'RNF-100-1/8': ('RNF-100-1/8-0-STK', 2.55, 'seen', 'https://www.newark.com/raychem-te-connectivity/rnf-100-1-8-0-stk/heatshrink-3-2mm-black-1-2m/dp/01M8658',
                              'Newark 01M8658 2026-10-15: 3.2 mm / 1.6 mm recovered, 1.2 m, black, 3,383 in stock, $2.55 at 1'),
              'RNF-100-1/4': ('RNF-100-1/4-0-STK', 2.53, 'seen', 'https://www.newark.com/search?st=RNF-100-1%2F4-0-STK',
                              'Newark 01M8651 2026-10-15: 6.35 mm / 3.18 mm recovered, 1.2 m, black, $2.53 at 1')}


def sleeve_ends():
    """{box: {size: wire ends}} - every harness wire end in a POWER / LOGIC terminal below its insulation range, by build-up layer."""
    plan = json.load(open(os.path.join(REV8_DIR if PLAN_REV >= 8 else REV7_DIR, 'wiring_plan.json'), encoding='utf-8'))
    out = {}
    for w in plan['wires']:
        for e in w['ends']:
            # A82: the plan carries the GXL maximum of the gauge; the sleeves are bought for the thinnest wire it can be (OD_MIN), so a
            # TXL / M22759/16 end always has its build-up (a thicker wire just uses fewer layers)
            od_ = S.OD_MIN.get(w['gauge'], w['od']) if isinstance(w['gauge'], int) else w['od']
            if e.get('at') and e.get('box') in ('LOGIC', 'POWER') and e.get('part') in S.TERM and od_ < S.TERM[e['part']]['ins'][0]:
                seq, _ = S.build_up(e['part'], od_)
                for sz in seq or []:
                    out.setdefault(e['box'], {}).setdefault(sz, 0)
                    out[e['box']][sz] += 1
    return out


def sleeves(L, box):
    for sz, n in sorted(sleeve_ends().get(box, {}).items()):
        pn, unit, basis, url, checked = SLEEVE_BUY[sz]
        sticks = int(math.ceil(n * SLEEVE_CUT / STICK))
        L.add(box, 'Terminals', 'Insulation build-up sleeve %s, %d ends x %.0f mm' % (sz[8:], n, SLEEVE_CUT), pn, 'TE Connectivity (Raychem)',
              'RNF-100 heat shrink 2:1, black, 4 ft stick: one piece under the insulation crimp of each thin-wall end', sticks, 0, unit=unit, basis=basis,
              url=url, checked=checked, note='RNF-100 build-up sleeve under the insulation crimp (DECISIONS R120, OPEN-ITEMS row 121): M22759/16 is thin-wall, '
              'below the terminal insulation range; every end and its layers: python cad/fusebox/src/check_terminal_holes.py --list.')


def wiring_notes(L, box):
    """A83 (Dan 2026-11-16): a wire whose insulation can be thicker than its terminal's TE insulation-grip range (A82: GXL at the top of the
    gauge) is only a wiring note - the terminal is held by its own lance, the box and the master do not change. One row per terminal and
    gauge, qty 0 (nothing to buy)."""
    plan = json.load(open(os.path.join(REV8_DIR if PLAN_REV >= 8 else REV7_DIR, 'wiring_plan.json'), encoding='utf-8'))
    out = {}
    for w in plan['wires']:
        for e in w['ends']:
            p_ = e.get('part')
            if e.get('at') and e.get('box') == box and p_ in S.TERM and isinstance(w['gauge'], int) and w['od'] > S.TERM[p_]['ins'][1] + 1e-6:
                out.setdefault((p_, w['gauge']), []).append(w['wire'])
    for (p_, g), ws in sorted(out.items()):
        lo, hi = S.TERM[p_]['ins']
        L.add(box, 'Wiring notes', 'Wiring note: %d AWG on %s, %d ends' % (g, p_, len(ws)), p_, 'TE Connectivity',
              'Insulation grip %.1f - %.1f mm; %d AWG GXL is up to %.2f mm (TXL %.2f): with GXL the insulation crimp will not close fully - '
              'the terminal still locks by its lance (A83); prefer TXL / M22759/16 on these ends' % (lo, hi, g, S.OD[g], {20: 1.90, 18: 2.20, 16: 2.40, 14: 2.70, 12: 3.30, 10: 4.00}.get(g, 0)),
              0, 0, unit=0.0, basis='est', url='https://www.te.com/en/product-%s.html' % p_, checked='spec.TERM insulation range (TE); spec.OD_RANGE (A82)',
              note='A83 wiring note, no box or master change. Ends: ' + ', '.join(sorted(set(ws))))


def cover_screws(L, box, n=4):
    """R122 (Dan 2026-10-15: "add one small screw hole on each lid and base tab for extra support if needed"): OPTIONAL - one M3 screw into a
    brass heat-set insert beside each of the 4 cover catches (the snaps stay the main hold). R38: TE / the approved suppliers sell no
    screws or inserts - other makers (McMaster, Accu). R73: threads in metal (insert), never printed."""
    L.add(box, 'Hardware (optional)', 'OPTIONAL cover backup: M3 brass heat-set insert, one beside each cover catch', '94459A140', 'McMaster-Carr',
          'Heat-set insert for plastic, brass, M3 x 0.5, 5.7 mm installed length, 4.0 mm hole (pack of 50 covers all three boxes)', n, 0, unit=0.40,
          basis='est', url='https://www.mcmaster.com/product/94459A140/',
          checked='McMaster product page 94459A140 (M3 x 0.5, 5.7 installed, max hole 4 mm, min material 6.5) via search 2026-10-15',
          note='R122. Optional: pressed in with a soldering iron through the skirt into the boss (spec.SCREW). Other maker (R38 step 4): no TE / approved-supplier insert.')
    L.add(box, 'Hardware (optional)', 'OPTIONAL cover backup: M3 x 10 cap screw, one beside each cover catch', 'SSCF-M3-10-A4', 'Accu',
          'Socket head cap screw M3 x 10, DIN 912 / ISO 4762, A4 (316) stainless', n, 1, unit=0.50, basis='est',
          url='https://accu-components.com/us/metric-cap-head-screws/3975-SSCF-M3-10-A4',
          checked='Accu product page SSCF-M3-10-A4 2026-10-15 (title: M3 x 10mm full thread socket head cap screw, DIN 912, 316)',
          note='R122. Optional: through the cover band + wall (3.4 clearance hole) into the insert. Other maker (R38 step 4).')


TERM_LINES = {   # terminal part -> (item, description, unit $, link, checked against) - the same lines rev 6 / 7 priced
    '280756-4': ('Maxi relay load receptacle 9.5 x 1.2, 12-10 AWG', 'FASTON .375 receptacle, uninsulated, 12-10 AWG (3.31-5.26 mm2), phosphor bronze, tin', 0.40,
                 'TE page (tab 9.53 x 1.22, 12-10 AWG) + ' + DS_VCF + ' (load 3.3-5.3 mm2)'),
    '280755-4': ('Maxi relay load receptacle 9.5 x 1.2, 10-7 AWG', 'FASTON .375 receptacle, uninsulated, 10-7 AWG (6-10 mm2), tin', 0.50,
                 'TE page (tab 9.53 x 1.22, 10-7 AWG) + ' + DS_VCF + ' (load 5.3-13.3 mm2)'),
    '42281-1': ('Relay receptacle 6.3 x 0.8, 18-14 AWG (F7 coils, micro relay loads)', 'FASTON .250 receptacle, uninsulated, 18-14 AWG (0.82-2.08 mm2), brass', 0.10,
                'TE page 2026-10-14 (tab 6.35 x 0.81, 18-14 AWG = 0.82-2.08 mm2, insulation 2.79-4.32); te-on-hand-bom.csv'),
    '280919-2': ('Micro relay coil receptacle 4.8 x 0.8, 20-15 AWG, self-locking', 'FASTIN-FASTON .187 receptacle, uninsulated, 20-15 AWG (0.51-1.65 mm2), insulation 2.31-3.3 mm, locking lance 1.2 mm, brass tin', 0.12,
                 'TE page 280919-2 2026-10-15 (4.75 x 0.81 tab, 20-15 AWG, Locking Lance 1.2 mm) + drawing 280919 rev M2; Newark 70AH7385'),
    '1-968851-1': ('Mini fuse receptacle MCP 2.8, 16 / 14 AWG', 'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 16 / 14 AWG (1.0 - 2.5 mm2), tab 2.8 x 0.8', 0.25,
                   'TE page 1-968851-1; TE application spec 114-18148 Rev D1 Table 7 (16 / 14 AWG, insulation 2.2 - 3.0); TE drawing 1355036; N21'),
    '1-968849-1': ('Mini fuse receptacle MCP 2.8, 20 / 18 AWG', 'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 20 / 18 AWG (0.5 - 1.0 mm2), tab 2.8 x 0.8', 0.25,
                   'TE page 1-968849-1; TE application spec 114-18148 Rev D1 Table 7 (20 / 18 AWG, insulation 1.4 - 2.1); TE drawing 1355036; N21'),
}
TERM_URL = {'280919-2': 'https://www.newark.com/search?st=280919-2'}


def plan_terminals(L, box):
    """Rev 8: one receptacle per cavity that carries a wire (harness wire, box inside or CAD input jumper) in the rev 8 wire plan - the vacant
    seats (A16 a) get none. Counted by part from the plan's cavity list (the part the build cut each cavity for)."""
    plan = json.load(open(os.path.join(REV8_DIR, 'wiring_plan.json'), encoding='utf-8'))
    n = {}
    for c in plan['cavities']:
        if c['box'] == box and not c['source'].startswith('spare'):
            n.setdefault(c['part'], []).append(c['cav'])
    for pn in sorted(n):
        item, desc, unit, checked = TERM_LINES[pn]
        k = len(n[pn])
        L.add(box, 'Terminals', item, pn, 'TE Connectivity', desc, k, spare(k), unit=unit, basis='est', url=TERM_URL.get(pn, TE(pn)), checked=checked,
              note='One per wired cavity in cad/fusebox/rev8/wiring_plan.json (%d): %s.' % (k, ', '.join(sorted(n[pn]))))


TXL_URL = {(18, 'Red'): 'https://www.customconnectorkits.com/products/18txl-red', (16, 'Red'): 'https://www.customconnectorkits.com/products/16txl-red',
           (10, 'Black'): 'https://www.customconnectorkits.com/products/10txl-black'}
TXL_SEARCH = 'https://www.customconnectorkits.com/search?q=TXL+wire'
CROSS_BOX_MM = 400.0      # est. box-to-box run (POWER <-> LOGIC, glove box, LOGIC 55 mm inboard in the arrangement): cut at the fit


def box_insides(L, box):
    """Rev 8 (Dan R1 a, 2026-11-09): the box model's BOM owns the box insides - every spec.BOX_WIRES wire (TXL, B20, by gauge and colour,
    length from the wire plan + 20 mm a end; a box-to-box cable est. CROSS_BOX_MM, half in each box's list), the K-ON coil ground ring and
    the A20 a in-box splices (solder + adhesive-lined heat shrink)."""
    plan = json.load(open(os.path.join(REV8_DIR, 'wiring_plan.json'), encoding='utf-8'))
    by = {}
    bx = {'POWER': 'POWER', 'LOGIC': 'LOGIC', 'BATTRELAY': 'BATT'}[box]
    for w in plan['wires']:
        if w.get('source') != 'box':
            continue
        boxes = [e['box'] for e in w['ends'] if e.get('box')]
        if bx not in boxes:
            continue
        if len(set(boxes)) > 1:
            mm = CROSS_BOX_MM / 2
        else:
            mm = sum(math.dist(p0, p1) for bp in w['box_paths'] for p0, p1 in zip(bp['pts'], bp['pts'][1:])) + 40.0 if w['box_paths'] else 150.0
        by.setdefault((int(w['gauge']), w['colour']), []).append((w['wire'], mm))
    for (g, col), ws in sorted(by.items()):
        mm = sum(m for _, m in ws)
        url = TXL_URL.get((g, col), TXL_SEARCH)
        L.add(box, 'Box wiring', 'Box wire TXL %d AWG %s, %d pieces, %.0f mm in all, per foot' % (g, col.lower(), len(ws), mm), 'J1128-TXL-%d-%s' % (g, col.upper()),
              'Custom Connector Kits (SAE J1128 TXL)', 'Wire, %d AWG, %s, TXL thin-wall XLPE, SAE J1128, -50 to 125 C' % (g, col.lower()),
              max(1, int(math.ceil(mm / 304.8))), 0, unit=0.95 if g <= 10 else 0.50, basis='est', url=url,
              checked='Custom Connector Kits TXL listing 2026-11-12 (%s); B20 TXL in the cabin' % ('product page' if url != TXL_SEARCH else 'search page: gauge / colour not opened'),
              note='Box insides (Dan R1 a; spec.BOX_WIRES): %s. Lengths from the wire plan + 20 mm a end (est.); a box-to-box cable is cut at the fit.' % ', '.join(w_ for w_, _ in ws))
    if box == 'POWER':
        L.add(box, 'Box wiring', 'Ring terminal, K-ON coil 85 ground on the NEG bar GND stud (ring 2 of 3)', '320572', 'TE Connectivity',
              'PIDG ring tongue, 5/16 in (M8) stud, 22-16 AWG, outer width 11.91 mm, tin, insulated', 1, 1, unit=0.30, basis='est', url=TE('320572'),
              checked='docs/sourcing/harness-parts.csv 320572 (TE PIDG, M8, 22-16 AWG, 11.91 wide); DECISIONS N60 a',
              note='Box inside w_k_on_85_cp (20 AWG, LOGIC M7 K-ON 85 -> POWER NEG bar GND stud); rings 1 and 3 (PV10-56R) are the harness\'s (w66, w_cabin_gnd).')
    if box == 'LOGIC':
        n = len(S.SPLICES8)
        L.add(box, 'Box wiring', 'Adhesive-lined heat shrink 6.0 / 2.0 mm, one 30 mm piece over each in-box solder splice (%d)' % n, 'ATUM-6/2-0-STK',
              'TE Connectivity (Raychem)', 'ATUM 3:1 adhesive-lined heat shrink, 6.0 mm expanded / 2.0 mm recovered, black, 1.2 m stick', 1, 0, unit=6.00, basis='est',
              url='https://uk.farnell.com/raychem-te-connectivity/atum-6-2-0-stk/heat-shrink-6mm-black-1-2m/dp/1210460',
              checked='Farnell 1210460 / DigiKey 573462 listings 2026-11-12 (ATUM-6/2-0-STK, 6 mm, 3:1, black, 1.2 m); the TE ATUM data sheet range not re-read',
              note='A20 a (in-box splices, rev 7 sp_hl precedent): %s; solder the feed and legs, shrink over (est. joint 4.5 mm, spec.SPLICES8).' % ', '.join(sorted(S.SPLICES8)))


def lug_for(awg):
    """Klauke tubular M5 lug by wire, TE PIDG for 12 AWG (a 10 mm2 barrel is too big for 12 AWG)."""
    return {12: '36161', 10: '2R5', 8: '2R5', 6: '3R5'}[awg]


class Lists:
    def __init__(self):
        self.avail = on_hand()
        self.rows = {b: [] for b in FILES}

    def add(self, box, group, item, pn, maker, desc, need, spare=0, unit=None, basis='est', url='', checked='', note='',
            own_pn=None):
        total = need + spare
        key = own_pn or pn
        own = min(self.avail.get(key, 0), total)
        self.avail[key] = self.avail.get(key, 0) - own
        buy = total - own
        line = round(unit * buy, 2) if unit is not None else ''
        self.rows[box].append(dict(box=box, group=group, item=item, part_number=pn, maker=maker, description=desc,
                                   qty_need=need, qty_spare=spare, own=own, buy=buy,
                                   unit_usd='' if unit is None else '%.2f' % unit, line_usd=line if line == '' else '%.2f' % line,
                                   price_basis=basis if unit is not None else '', source_url=url, checked_against=checked, note=note))


def spare(n, pct=0.1, lo=2):
    return max(lo, int(math.ceil(n * pct)))


def hw(L, box, group, key, item, need, spare, unit, note='', checked=None):
    pn, url, desc = RS[key]
    L.add(box, group, item, pn, 'RS PRO', desc, need, spare, unit=unit, basis='est', url=url,
          checked=checked or 'RS listing (stock number, size, standard) read 2026-10-14', note=note)


def lug(L, box, key, item, need, spare, unit, desc, note='', checked=''):
    pn, url = KLAUKE[key]
    L.add(box, 'Lugs', item, pn, 'Klauke', desc, need, spare, unit=unit, basis='est', url=url, checked=checked or 'Buerklin / Voltus listing 2026-10-14', note=note)


def build(rev=6):
    global PRINT
    counts(rev)
    PRINT = load_print(rev)
    # N4 / N5 (SteveCAD v3): the LOGIC box and the battery relay block are built in the rev 7 document too, and the R127 / R128 sweep
    # changed them there (LOGIC base 229 -> 338 cm3, battery base 125 -> 172) - their lists (kept in the rev 6 folder) price the rev 7 parts
    p7 = load_print(7)
    if rev < 8:
        PRINT = dict(PRINT, **{k: v for k, v in p7.items() if k.startswith(('Logic_', 'BattRelay_'))})
    R7, R8 = rev >= 7, rev >= 8
    L = Lists()
    P, G, B = 'POWER', 'LOGIC', 'BATTRELAY'
    pr = lambda k: mass(k + '_PA12_printed')
    PRINT_NOTE = 'est. $0.10/cm3 on the printer\'s material cost; file is the STL/STEP in cad/fusebox%s (rule R82: printed parts need no buy link)' % ('/rev%d' % rev if R7 else '')

    def printed(box, key, item, desc):
        L.add(box, 'Printed', item, key + '_PA12_printed.stl + .step (PA12)', 'print (your PA12 powder-bed printer)', desc, 1,
              unit=round(pr(key) * 0.10, 2), basis='est', checked='report volume %.1f cm3; %s' % (pr(key), PRINT_NOTE))

    # ================================================================ POWER box
    if not R7:
        printed(P, 'Power_Base', 'Power Base', 'Deck on four angular legs, open underneath; PA12')
        printed(P, 'Power_Pan', 'Power Pan (belly pan)', 'Snap-on belly pan, 4 integral tongues (no separate clips); PA12')
        printed(P, 'Power_Cover', 'Power Cover', 'Snap-on cover, etched labels, vent slots; PA12')
        L.add(P, 'Copper', 'Power bar 25.4 x 6.35 x 148 mm, tinned', 'MECCANIXITY B0CGJBRNJX', 'MECCANIXITY (Amazon)',
              '12 in x 1 in x 1/4 in tinned copper flat bar: ONE bar makes the POWER bar (148 mm) and the battery block bar (36.5 mm)', 1, unit=26.19, basis='seen',
              url='https://www.amazon.com/dp/B0CGJBRNJX', checked='summary "Copper" section; seller page 2026-10-14',
              note='Cut + drill only (R76): 15 holes, drawing on the summary page. Stock bought here covers BATTRELAY too.')
    else:            # rev 7 (E2 = A): the bus bar lives in this box - its POS bar is the AMI bar, its NEG bar sits beside it
        printed(P, 'Power_Base', 'Power Base (with the bus zone)', 'Deck on four angular legs, solid block under the deck plate with only the needed cuts (R127), 62 mm bus zone at the rear, printed barrier wall NEG / POS; PA12')
        printed(P, 'Power_Pan', 'Power Pan (belly pan)', 'Snap-on belly pan, 4 integral tongues (no separate clips); PA12')
        printed(P, 'Power_Cover', 'Power Cover', 'Snap-on cover, etched labels (AMI, relays, bus terminals), vent slots; PA12')
        L.add(P, 'Copper', 'POS bus bar 25.4 x 6.35 x 226 mm + NEG bus bar 25.4 x 6.35 x 105 mm, tinned', 'MECCANIXITY B0CGJBRNJX', 'MECCANIXITY (Amazon)',
              '12 in x 1 in x 1/4 in tinned copper flat bar: bar 1 = POS bar (226 mm) + battery block bar (36.5 mm); bar 2 = NEG bar (105 mm), 195 mm spare',
              S.REV7_STOCK_BARS, unit=26.19, basis='seen', url='https://www.amazon.com/dp/B0CGJBRNJX', checked='summary "Copper" section; seller page 2026-10-14',
              note='Machined (D6, R76 amended 2026-10-16): POS bar 14 x 5.5 (AMI inputs) + 3 x 9.0 (BAT+ IN, RADLOK+, spare); NEG bar 5 x 9.0 (ISO 273 medium, F19); '
                   '0.3 x 45 edge break on every edge, hole rims included. 161 mm2 of copper each - three times the 1/0 cable (53 mm2). '
                   'Replaces the B rev3 bus bar machined Al bars and set-screw port blocks.')
    if not R7:
        L.add(P, 'Copper', 'Output pads 15 x 3 x 17.5 mm, tinned (14 here + 1 in BATTRELAY)', 'Bopaodao B09Z7NBLDK', 'Bopaodao (Amazon)',
              'Tinned copper bus bar 3 x 15 x 1000 mm C110: ONE bar makes all 15 pads (290 mm with kerf)', 1, unit=51.99, basis='seen',
              url='https://www.amazon.com/dp/B09Z7NBLDK', checked='summary "Copper" section; seller page 2026-10-14', note='Machined (D6): one 5.5 hole each, 0.3 x 45 edge break on every edge.')
    else:            # R155 (N14 = B): one copper C-strap per AMI position, cut from the same 3 x 15 stock
        BL = S.strap_blank()
        use = N_POS * (BL['cut_length'] + 2.0)          # markup 2026-10-17: the battery block pad is 25.4 wide now, cut from the spare LOGIC strip bar
        L.add(P, 'Copper', 'Output C-straps 3 x 15, tinned: %d blanks %.1f mm (drawing ST185-FB-117)' % (N_POS, BL['cut_length']),
              'Bopaodao B09Z7NBLDK', 'Bopaodao (Amazon)',
              'Tinned copper bus bar 3 x 15 x 1000 mm C110: ONE bar makes all %d straps (%.0f mm with 2 mm saw kerf, %.0f spare)'
              % (N_POS, use, 1000 - use), 1, unit=51.99, basis='seen', url='https://www.amazon.com/dp/B09Z7NBLDK',
              checked='summary "Copper" section; seller page 2026-10-14; blank from spec.strap_blank() (K %.2f, ri %.1f)' % (BL['k'], BL['ri']),
              note='N37 (2026-10-19): saw the blank, drill the top hole %.1f and the lug hole %.1f (+0.08), saw the two kerfs and notches beside the '
                   'neck, press the FHS stud flush from the inside face, bend 90 deg twice round R%.1f (anneal first if the bar is hard). Nothing is trimmed.'
                   % (BL['hole_top'], BL['hole_lug'], BL['ri']))
        SD_ = S.STRAP_STUD
        L.add(P, 'Copper', "Flush-head self-clinching stud M5 x 12, stainless, pressed into each strap's lug end (lug, flange nut on it)", 'PEM %s' % SD_['pn'],
              SD_['maker'],
              'Self-clinching flush-head stud M5 x 12, type FHS (400-series stainless), mounting hole %.1f +0.08, head %.1f flush, min hole centre to '
              'edge %.1f, for sheet HRB 70 / HB 125 or less' % (SD_['hole'], SD_['H'], SD_['edge']),
              N_POS, spare(N_POS), unit=0.40, basis='est', url=SD_['url'],
              checked='PEM Bulletin FH (damlite.pemnet.com/FHS-M5-10_pdf_1.pdf) p. FH-5 (FHS M5: hole 5.0, H 6.5, S 2.7, attached-part hole <= 5.6, '
                      'edge 7.2, lengths 8 - 35), p. FH-18 (install), p. FH-30 (FHS M5 rec. nut torque 3.2 N.m in steel, torque-out 6.3 steel / 3.5 aluminium); '
                      'read 2026-10-19; no FH / FHS copper figure published (PEM copper sheet: HFE only); R38 step 4: no TE clinch stud',
              note='N37 (Dan 2026-10-19, C4 at the lug end; R198 / R199): 7.2 from the bend start and from the leg end. Press from the inside face (head '
                   'side) with a flat punch until the head is flush; the shank stands 9 out of the outside face - bend 2 needs a die relief for it. At 4 N.m '
                   'the stud reacts ~%.1f N.m: first-article check on the drawing.' % S.strap_numbers({})['bolt']['nut_reaction_Nm'])
        hw(L, P, 'Fasteners', 'M5nut934', 'Hex nut M5 DIN 934, top of every strap, held in its printed holder (the AMI ear bolt screws into it)', N_POS,
           spare(N_POS), 0.18, note='N37 C1 (R199): flats in the holder pocket stop it turning while the ear bolt is torqued; it bears on the copper.')
        L.add(P, 'Printed', 'Top-nut holder inside each C-strap (N37 C1)', 'Power_NutHolder_PA12_printed.stl + .step (PA12)', 'print (your PA12 powder-bed printer)',
              'Column between the strap legs with a hex pocket for the DIN 934 nut; drops through the well with the strap', N_POS, spare(N_POS),
              unit=round(pr('Power_NutHolder') * 0.10, 2), basis='est', checked='report volume %.1f cm3 (one); %s' % (pr('Power_NutHolder'), PRINT_NOTE),
              note='Push it into the C from the open side (nut in its pocket) before the strap goes into the box; the well keeps it there.')
    n = {a: sum(1 for _, x in IN_USED + OUT_USED if x == a) for a in (30, 40, 50, 60)}
    for rating in (30, 40, 50, 60):
        L.add(P, 'Fuses', 'AMI bolt-down fuse %d A' % rating, 'AMI-%d' % rating, 'Eaton Bussmann', 'AMI series, 32 VDC, M5 stud ears 9.5 x 0.8 mm', n[rating],
              unit=5.30, basis='seen (Waytek AMI-30 / -40 / -50 / -60 at 5+: $5.28 / $5.28 / $4.56 / $5.30)', url=AMI_URL[rating],
              checked='Waytek listing; Bussmann AMI sheet (spec.py AMI dims)',
              note='Other maker (R38 step 4): TE sells no bolt-down fuse. Slots: ' + ', '.join(nm for nm, a in IN_USED + OUT_USED if a == rating))
    if not R8:
        L.add(P, 'Fuses', 'ACPS mini blade fuse 10 A', 'ATM-10', 'Eaton Bussmann', 'ATM mini blade fuse, blade 2.8 x 0.8 mm', 1, unit=0.55, basis='est', url=ATM_URL[10],
              checked='Stanion listing; Littelfuse / Bussmann ATM blade 2.8 x 0.8 mm (ISO 8820-3 mini)', note='Front of relay column B, fed from heater 87.')
        # relays
        L.add(P, 'Relays', 'Heater relay k_htr, 1 form C, 12 V, 680 ohm', '1-1414687-0', 'TE Connectivity',
              'Power Relay F4 A (V23136-A0004-X059), Mini ISO, NO 40 A / NC 30 A at 85 C, silver alloy, coil 90 ohm + 680 ohm resistor', 1, unit=9.0, basis='est',
              url=TE('1-1414687-0'), checked=DS_V23136 + ' p.1: 1 form C limiting continuous current 40/30 A at 85 C; TE page: Active',
              note='REPLACES 1-1904020-2 (Power Relay B V23234-A0001-X032): TE lists it and every V23234 1 form C variant as Superseded. 40 A NO = the 40 A AMI HTR fuse, so the 40 A fuse vs 35 A relay mismatch (row 107) is closed without changing the fuse. Mini ISO pin pattern, 6.3 x 0.8 tabs; check the 28.5 mm pocket against the F4 A drawing.')
    n_14147 = sum(1 for p in F7_USED if p[1] == '1-1414147-0')
    n_13304 = sum(1 for p in F7_USED if p[1] == '1-1393304-0')
    who_f7 = lambda pn_: ' / '.join({'k_efi': 'K-EFI', 'k_fan': 'K-FAN', 'k_fan2': 'K-FAN2'}.get(q[0], q[0]) for q in F7_USED if q[1] == pn_)
    L.add(P, 'Relays', ('Relay %s (Maxi ISO F7, 1 form A, 680 ohm)' % who_f7('1-1414147-0')) if R8 else 'Relay k_efi / k_str / k_fan (Maxi ISO F7, 1 form A, 680 ohm)', '1-1414147-0', 'TE Connectivity',
          'Power Relay F7 (V23134-J0052-X429), Maxi ISO, 50 A, 30/87 blades 9.5 x 1.2, 85/86 blades 6.3 x 0.8', n_14147, url=TE('1-1414147-0'),
          checked='TE page + data sheet V23134X0000A002 (F7 Maxi ISO, QC terminals); te-on-hand-bom.csv qty_ordered 3',
          note='On the shelf (R38 step 1). Earlier pages called the F7 "Mini ISO": the data sheet title is "Maxi ISO".')
    if n_13304 or not R8:
        L.add(P, 'Relays', ('Relay %s (Maxi ISO F7, bracket, 560 ohm)' % who_f7('1-1393304-0')) if R8 else 'Relay k_fan2 / power (Maxi ISO F7, bracket, 560 ohm)', '1-1393304-0', 'TE Connectivity',
              'Power Relay F7 (V23134-J1052-X281), Maxi ISO, bracket (cut off or fold flat)', n_13304, url=TE('1-1393304-0'),
              checked='te-on-hand-bom.csv qty_ordered 2; same F7 data sheet')
    n_14286 = sum(1 for p in F7_USED if p[1] == '1-1414286-0')
    if n_14286:
        L.add(P, 'Relays', 'Relay %s (Maxi ISO F7, 1 form A, diode)' % who_f7('1-1414286-0'), '1-1414286-0', 'TE Connectivity',
              'Power Relay F7 (V23134-J0052-X439), Maxi ISO, 70 A, coil diode cathode 86, same QC body as 1-1414147-0', n_14286,
              url=TE('1-1414286-0'),
              checked='TE Power Relay F7 data sheet rev 0413 ordering table: V23134-J0052-X439 Diode (cathode 86) NOD 1-1414286-0; DigiKey A127746-ND "Features: Diode"',
              note='Row 162 (Dan A46 2026-11-15; first C1a 2026-11-14): K-FAN2 stays on ECU Ign 5, which is not flywheeled (Link forum 17727), so it gets the diode-coil part (B15). 86 = coil +12 V (BUS-SW12), 85 = Ign 5: diode the right way round. Not bought yet: Dan buys it. The third on-hand 1-1414147-0 is a spare.')
    if not R8:
        # relay terminals
        awg_87 = {'k_efi': S.AMI_AWG['EFI'], 'k_str': S.AMI_AWG['STR'], 'k_fan': S.AMI_AWG['FAN'], 'k_fan2': S.AMI_AWG['FAN2'], 'power': S.AMI_AWG['PWR']}
        n95_12_10 = sum(2 for p in F7_USED if awg_87[p[0]] in (12, 10))
        n95_8 = sum(2 for p in F7_USED if awg_87[p[0]] == 8)
        L.add(P, 'Terminals', 'Maxi relay load receptacle 9.5 x 1.2, 12-10 AWG', '280756-4', 'TE Connectivity',
              'FASTON .375 receptacle, uninsulated, 12-10 AWG (3.31-5.26 mm2), phosphor bronze, tin', n95_12_10, spare(n95_12_10), unit=0.40, basis='est',
              url=TE('280756-4'), checked='TE page (tab 9.53 x 1.22, 12-10 AWG) + ' + DS_VCF + ' (load 3.3-5.3 mm2)', note='30 / 87 of k_efi, k_str, power (12 / 12 / 10 AWG).')
        L.add(P, 'Terminals', 'Maxi relay load receptacle 9.5 x 1.2, 10-7 AWG', '280755-4', 'TE Connectivity',
              'FASTON .375 receptacle, uninsulated, 10-7 AWG (6-10 mm2), tin', n95_8, spare(n95_8), unit=0.50, basis='est', url=TE('280755-4'),
              checked='TE page (tab 9.53 x 1.22, 10-7 AWG) + ' + DS_VCF + ' (load 5.3-13.3 mm2)', note='30 / 87 of k_fan, k_fan2 (8 AWG).')
        n_f7_coil = 2 * len(F7_USED)
        L.add(P, 'Terminals', 'Relay coil receptacle 6.3 x 0.8, 18-14 AWG (F7 85/86 + heater 85/86)', '42281-1', 'TE Connectivity',
              'FASTON .250 receptacle, uninsulated, 18-14 AWG (0.82-2.08 mm2), brass', n_f7_coil + 2, spare(n_f7_coil + 2), unit=0.10, basis='est', url=TE('42281-1'),
              checked='TE page 2026-10-14 (tab 6.35 x 0.81, 18-14 AWG = 0.82-2.08 mm2); F7 data sheet: 85/86 blades 6.3 x 0.8; ST185-CabinPower: every F7 coil wire is 18 AWG (0.82 mm2)',
              note='OPEN-ITEMS row 119 (c), J answers 2026-10-14: was 1-1393310-8 (0.5-0.8 mm2, the VCF7 relay socket contact) - too small for the 18 AWG coil wires the harness has, and no VCF7 housing is used (the receptacles seat in the printed cavities). The harness part (42281-1) was right.')
        L.add(P, 'Terminals', 'Heater relay load receptacle 6.3 x 0.8, 10-8 AWG (30, 87)', '62998-2', 'TE Connectivity',
              'FASTON .250 receptacle, uninsulated, 10-8 AWG (5-8 mm2), brass tin', 2, spare(2), unit=0.30, basis='est', url=TE('62998-2'),
              checked='TE page (tab 6.35 x 0.81, 10-8 AWG); relay drawing V23234-A0001-X040: DIN 46244 A6.3-0.8 blades on all 5 terminals; F4 A sheet: Mini ISO pattern',
              note='Heater 30 / 87 are 8 AWG (ST185-CabinPower k_htr). 87a is 14 AWG: a 42281-1 (next line). A Mini ISO relay has no 9.5 blade.')
        L.add(P, 'Terminals', 'Heater relay 87a receptacle 6.3 x 0.8, 18-14 AWG', '42281-1', 'TE Connectivity', 'FASTON .250 receptacle, uninsulated, 18-14 AWG, brass', 1, 1,
              unit=0.10, basis='est', url=TE('42281-1'), checked='TE page (6.35 x 0.81, 18-14 AWG); te-on-hand-bom.csv qty_ordered 20; ST185-CabinPower k_htr 87a 14 AWG',
              note='OPEN-ITEMS row 110 (c).')
        L.add(P, 'Terminals', 'Mini fuse receptacle MCP 2.8, 16 / 14 AWG (ACPS input, 14 AWG)', '1-968851-1', 'TE Connectivity',
              'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 16 / 14 AWG (1.0 - 2.5 mm2), tab 2.8 x 0.8', 1, 1, unit=0.25, basis='est', url=TE('1-968851-1'),
              checked='TE page 1-968851-1 (MCP 2.8, tab 2.8 x 0.8, pre-tin, locking lance, unsealed, 1.0 - 2.5 mm2); TE application spec 114-18148 Rev D1 Table 7 (16 AWG / 14 AWG crimp data, insulation 2.2 - 3.0); TE drawing 1355036; N21 (Dan 2026-10-18)', note='ACPS input from heater 87 (row 110 (c)); replaces 880398-2 (N21). Shop 2026-10-18 (R167): TE distributor panel TTI $0.096 / Mouser $0.101 / Online Components $0.094; eBay lots (350 for $65, 30 for $17.54); Amazon UK OTOTEC 30-pack is labelled OE 1-968851-1 (aftermarket, not TE - not used); AliExpress none; Ballenger CONN-100329 $0.25 (no TE PN given).')
        L.add(P, 'Terminals', 'Mini fuse receptacle MCP 2.8, 20 / 18 AWG (ACPS output, 18 AWG)', '1-968849-1', 'TE Connectivity', 'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 20 / 18 AWG (0.5 - 1.0 mm2), tab 2.8 x 0.8',
              1, 1, unit=0.25, basis='est', url=TE('1-968849-1'), checked='TE page 1-968849-1 (MCP 2.8, tab 2.8 x 0.8, pre-tin, locking lance, unsealed, 0.5 - 1.0 mm2); TE application spec 114-18148 Rev D1 Table 7 (20 AWG / 18 AWG crimp data, insulation 1.4 - 2.1); TE drawing 1355036; N21 (Dan 2026-10-18)',
              note='Row 110 (c); replaces 1241388-2 (N21). Shop 2026-10-18 (R167): TE distributor panel Mouser $0.250 qty 1 / $0.139, DigiKey $0.129, TTI $0.082; Amazon / eBay / AliExpress: none found; Ballenger CONN-100328 (no TE PN given).')
    else:
        plan_terminals(L, P)
    sleeves(L, P)
    wiring_notes(L, P)
    if not R8:      # rev 8: the R123 clip is retired (A86 a, Dan 2026-11-16) - R1's terminals hold by their own lances
        L.add(P, 'Printed', 'Retainer clip under the heater relay R1 (R123 B)', 'Power_Retainer_R1_PA12_printed.stl + .step (PA12)', 'print (your PA12 powder-bed printer)',
              'Plate (2.0) with a hole per R1 wire and two barbed legs that snap into the cavity collar: stops the 62998-2 (no lance made for 8 AWG on a 6.3 blade) '
              'and the other R1 terminals backing out', 1, unit=0.20, basis='est',
              checked='est. ~2 cm3 at $0.10/cm3 until the rev 7 rebuild reports its volume (R82: printed parts need no buy link)',
              note='Threaded onto the 5 R1 wires BEFORE they are crimped; the R1 RNF-100 build-ups are cut to the insulation barrel length so only bare wire goes through.')
    cover_screws(L, P)
    # lugs
    all_lugs = [(nm, S.AMI_AWG[nm]) for nm, a in IN_USED + OUT_USED]
    lug_of = lambda nm, g: (S.AMI_LUG.get(nm) if R8 else None) or lug_for(g)      # C8 a: the EFI feed keeps the TE 36161 at 10 AWG
    n2r5 = sum(1 for nm, g in all_lugs if lug_of(nm, g) == '2R5')
    n3r5 = sum(1 for nm, g in all_lugs if lug_of(nm, g) == '3R5')
    n36161 = sum(1 for nm, g in all_lugs if lug_of(nm, g) == '36161')
    lug(L, P, '2R5', 'Tubular lug 10 mm2, M5 hole (8-10 AWG)', n2r5, spare(n2r5), 0.70, 'Tinned copper tubular ring lug, 10 mm2, M5, hole 5.3; b 12, 28.5 long (data sheet l 22 + c1 6.5)',
        note='AMI outputs and relay feeds on 8-10 AWG: ' + ', '.join(nm for nm, g in all_lugs if lug_of(nm, g) == '2R5') + '.', checked='Buerklin listing 07F2065 (hole 5.3, M5) + Klauke data sheet b 12, l 22, c1 6.5 (K4 a) + Klauke STEP')
    lug(L, P, '3R5', 'Tubular lug 16 mm2, M5 hole (6 AWG)', n3r5, 1, 1.10, 'Tinned copper tubular ring lug, 16 mm2, M5, hole 5.5; b 12, 31.5 long (data sheet l 26 + c1 5.5)',
        note='JB1 60 A output, 6 AWG. K5 a: the plain 3R5 (the model links Klauke\'s 3R5 STEP; 3R5MS has no 3D model).', checked='Klauke data sheet 3R5 b 12, l 26, c1 5.5 (K4 a) + Klauke STEP + Rapid listing 04-6165')
    L.add(P, 'Lugs', 'Ring lug 12-10 AWG, M5 / #10 hole', '36161', 'TE Connectivity', 'PIDG closed ring tongue, 12-10 AWG, #10 (5 mm) stud, tin, partially insulated', n36161, spare(n36161), unit=0.25, basis='est',
          url=TE('36161'), checked='TE page (12-10 AWG, #10 / 5 mm stud, PIDG, Active); RS listings call the same family "M5 stud size"',
          note=('EFI feed (10 AWG, Dan C8 a 2026-11-21).' if R8 else 'EFI and STR feeds (12 AWG).') + ' Hole 5.1 mm over the 5 mm M5 bolt - snug, check a sample.')
    if not R7:
        lug(L, P, '6R8', 'Tubular lug 50 mm2, M8 hole (1/0 input)', 1, 0, 2.60, 'Tinned copper tubular ring lug, 50 mm2, M8, hole 8.4; b 20, l 47', checked='Buerklin listing 07F2081 (hole 8.4, M8)')
    else:
        n10 = sum(1 for p_ in S.REV7['pos_studs'] if p_[1] != 'SPARE') + sum(1 for n_ in S.REV7['neg_studs'] if n_[3] == '1/0')
        lug(L, P, '6R8', 'Tubular lug 50 mm2, M8 hole (the %d 1/0 bus cables)' % n10, n10, 1, 2.60, 'Tinned copper tubular ring lug, 50 mm2, M8, hole 8.4; b 20, l 47',
            checked='Buerklin listing 07F2081 (hole 8.4, M8)',
            note='BAT+ IN (H1), RADLOK+ (H3), BAT- (H2), RADLOK- (H6a), GND ID, GND IG (H7): the B rev3 set-screw ports become lugs. The small relay grounds keep their own M8 rings (harness parts).')
    # standoffs (rev 6 only: R155 replaced them with the copper straps on rev 7)
    n_so = N_IN + N_OUT
    if not R7:
      L.add(P, 'Standoffs', 'Brass hex standoff M5 female-female, 8 AF, 40 mm (ONE part number for all %d)' % n_so, 'Accu HHTPS-M5-8-40-BR-NI', 'Accu',
          'Threaded hexagon spacer, female-female M5, 8 AF, 40 mm, nickel-plated brass, thread depth 10 mm each end', N_IN + N_OUT, 0, unit=0.60, basis='est',
          url='https://accu-components.com/us/threaded-standoffs/464940-HHTPS-M5-8-40-BR-NI',
          checked='Accu listing via web search 2026-10-16 (M5 x 40 x 8 AF, female both ends, brass nickel, hole depth 10 mm each end; the page itself refuses scripted reads - re-check on receipt); '
                  'OPEN-5: replaces Essentra 301540040050, whose page would not open, so its thread depth could not be confirmed; no TE part and none of the R38 approved suppliers lists standoffs (step 4)',
          note='B5 (Dan): one 40 mm part number for every standoff: %d IN row + %d OUT row = %d, all drawn 40 mm in CAD rev 6; the LOGIC box has none any more (its feed lugs bolt onto the strips). Sold in 50s.' % (N_IN, N_OUT, n_so)
               + (' Before R155 (Dan N5 / N7): each standoff is pressed (vise / arbor press, about 340-510 N) into its 8.5 AF bore past 6 crush ribs, '
                  'from above before its pad, then 2-3 drops of LOCTITE 406 wicked in from the deck underside; it holds itself with the fuse out.' if R7 else ''))
    # fasteners
    if not R7:
      L.add(P, 'Fasteners', 'Set screw M5 x 20 (stud on each pad standoff)', 'bolts.co.uk SSPMCA205020', 'Bolts.co.uk', 'Socket set screw M5 x 20, plain cup point, DIN 916, A2 stainless (pack of 25)',
          N_POS, spare(N_POS), unit=0.63, basis='seen', url='https://bolts.co.uk/m5-x-20mm-socket-set-screw-plain-cup-point-pcp-din-916-a2-stainless-steel-pack-of-25-p-SSPMCA205020',
          checked='bolts.co.uk listing via web search 2026-10-16 (M5 x 20, DIN 916, A2, 2.5 hex, pack of 25 GBP 15.70); R38 step 4: no RS PRO M5 x 20 set screw checked this session',
          note='OPEN-5 (F06): 9.5 into the 10 mm standoff thread (1.9 x D), then pad 3.0 + AMI ear 0.8 + DIN 6923 nut 5.0, 1.7 past the nut. Was M5 x 12 (5 in the standoff, nut not fully engaged).')
    if not R7:
        hw(L, P, 'Fasteners', 'M5x10', 'Hex bolt M5 x 10 (lug under each standoff, IN and OUT rows)', N_IN + N_OUT, spare(N_IN + N_OUT), 0.10,
           note='One length for both rows now that every standoff is 40 mm.')
    else:
        hw(L, P, 'Fasteners', 'M5x10', 'Hex bolt M5 x 10 (AMI output ear down through the strap into the DIN 934 top nut, every strap)',
           N_POS, spare(N_POS), 0.10,
           note='4 N.m max (AMI sheet). 0.8 ear + 3.0 copper + 4.0 nut, 2.2 past it (N37; the lug end is a stud now).')
    hw(L, P, 'Fasteners', 'M5x16', 'Hex bolt M5 x 16 (AMI input stud on the bar, head captured)', N_POS, spare(N_POS), 0.12)
    if not R7:
        hw(L, P, 'Fasteners', 'M5nut', 'Keps nut M5 (AMI input + output ears, 2 per position)', 2 * N_POS, spare(2 * N_POS), 0.07, note='4 Nm max (AMI sheet).')
    else:
        hw(L, P, 'Fasteners', 'M5nut', "Keps (flange) nut M5: AMI input ear on the bar stud + the lug on each strap's FHS stud (2 per position)", 2 * N_POS,
           spare(2 * N_POS), 0.07, note='4 Nm max (AMI sheet). Lug end (N37): 2.0 palm + 5.0 nut on the 9 of stud, 2.0 past it; the flange is the washer.')
    if not R7:
        hw(L, P, 'Fasteners', 'M8bolt', 'Hex bolt M8 x 25 (1/0 input stud)', 1, 1, 0.30, note='Rev 5 CAD draws M8 x 20; the nearest stocked stainless length is 25 (RS lists no M8 x 20).')
        hw(L, P, 'Fasteners', 'M8nut', 'Hex nut M8 (1/0 input stud)', 1, 1, 0.08)
        hw(L, P, 'Fasteners', 'M8wash', 'Plain washer M8 (1/0 input stud)', 1, 1, 0.05)
    else:
        n8 = len(S.REV7['pos_studs']) + len(S.REV7['neg_studs'])
        hw(L, P, 'Fasteners', 'M8bolt', 'Hex bolt M8 x 25 (bus studs: 3 POS + 5 NEG, head captured)', n8, 1, 0.30,
           note='Up through the deck and the bar (9.0 clearance holes, no tapping), head in a printed hex pocket. The spare POS stud gets its bolt now.')
        hw(L, P, 'Fasteners', 'M8nut', 'Hex nut M8 (bus studs)', n8, 1, 0.08)
        hw(L, P, 'Fasteners', 'M8wash', 'Plain washer M8 (bus studs)', n8, 1, 0.05)
    # limiters + mount
    L.add(P, 'Mounting', 'Compression limiter, feet (4)', 'EFC 10S00056', 'EFC International',
          'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 6 mm, zinc-plated steel', 4, 1, unit=0.30, basis='est', url=EFC_URL,
          checked='EFC comparison table 2026-10-14 (EFC lists no M5 limiter); CAD rev 6 foot: 10.2 press-fit pocket, 6 mm ear',
          note='C1 (Dan): M6 limiters in all 10 mount points. Mount bolts / nuts are not part of the box (C3).')

    if R8:
        box_insides(L, P)
    if R7 and not R8:
        return {P: L.rows[P]}

    # ================================================================ LOGIC box
    printed(G, 'Logic_Base', 'Logic Base', 'Deck on four angular legs, cavity towers, printed spine between the bus strips (lips under them); PA12')
    printed(G, 'Logic_Pan', 'Logic Pan (belly pan)', 'Snap-on belly pan; PA12')
    printed(G, 'Logic_Cover', 'Logic Cover', 'Snap-on cover, etched labels, vent slots; PA12')
    ls = {c: S.STRIP_Y[c][1] - S.STRIP_Y[c][0] for c in S.MINI_COLS}
    L.add(G, 'Copper', 'Logic strips 25.4 x 3.2 mm on edge, tinned: BUS1 %.0f mm + BUS2 %.0f mm' % (ls['BUS1'], ls['BUS2']), 'MECCANIXITY B0CGJC2S1L', 'MECCANIXITY (Amazon)',
          '2 pcs 12 in x 1 in x 1/8 in tinned copper flat bar: ONE bar makes both strips', 1, unit=27.19, basis='seen',
          url='https://www.amazon.com/dp/B0CGJC2S1L', checked='spec.py STOCK runner-up list 2026-10-14 (25.4 x 3.2 x 305, 2 pcs, $27.19)',
          note='Rev 6 (C4): replaces the 10 x 3 Nassau bar. Machined (D6): PEM mounting holes %.2f (+0.08) at each lug stud and %.2f at the feed, '
               'punched or drilled, no deburr (PEM install step 1); 0.3 x 45 edge break; then the PEM nuts pressed in (rows below; N2 = A, DECISIONS R129).'
               % (S.PEM[4]['hole'], S.PEM[5]['hole']))
    n4 = sum(S.STUDS.values())
    for m_, n_, what in ((4, n4, 'one per jumper stud - the spare studs are gone, markup 2026-10-17'), (5, len(S.FEED), 'one per feed')):
        N_ = S.PEM[m_]
        L.add(G, 'Copper', 'Self-clinching nut M%d, pressed into the strip (%s)' % (m_, what), 'PEM %s' % N_['pn'], 'PennEngineering (PEM)',
              'Self-clinching nut M%d, type %s, shank code 2, zinc-plated steel; mounting hole %.2f +0.08, head %.2f x %.1f, min sheet 1.4, '
              'min hole centre to edge %.1f, for sheet HRB 80 / HB 150 or less' % (m_, N_['pn'].split('-')[0], N_['hole'], N_['E'], N_['T'], N_['edge']),
              n_, spare(n_), unit=0.25, basis='est', url=N_['url'],
              checked='pemnet.com product page + PEM bulletin CL (metric S / SS table) + PEM "Performance data for PEM fasteners installed into copper" '
                      '(type S in Cu-ETP: M4 2.7 N.m / M5 5.3 N.m torque-out), read 2026-10-16; R38 step 4: no TE or approved-supplier clinch nut',
              note='Press in from the lug face with a flat punch until the head is seated on the far face (HAEGER / PEMSERTER or a vise with parallel jaws); '
                   'the head faces the other strip. Copper C110 is far softer than HRB 80. Tighten the M%d to the lug spec (no more than the torque-out above).' % m_)
    for rating in sorted(mini_by_rating):
        k = mini_by_rating[rating]
        L.add(G, 'Fuses', 'Mini blade fuse %s A (ATM)' % rating, 'ATM-%s' % ('7-1/2' if rating == 7.5 else '%g' % rating), 'Eaton Bussmann', 'ATM mini blade fuse, blade 2.8 x 0.8 mm', k, unit=0.55, basis='est', url=ATM_URL[rating],
              checked='distributor listing; Littelfuse / Bussmann ATM, 2.8 x 0.8 mm blade (ISO 8820-3 mini)',
              note='Other maker: TE makes no blade fuse. ' + ', '.join(nm for c, (x, f) in S.MINI_COLS.items() for nm, a in f if a == rating))
    for p in sorted(set(p[1] for p in MICRO_USED)):
        k = sum(1 for q in MICRO_USED if q[1] == p)
        who = ', '.join(q[0] for q in MICRO_USED if q[1] == p)
        desc = {'5-1393292-8': 'Micro Relay A (V23074-A2001-A402-EV-CBOX) 5 blades, change-over per TE drawing V23074-A2001-CD (87a unused), 12 V, diode', '4-1904124-3': 'Micro Relay A (V23074-A1001-A403) 1 form C, 12 V, resistor (TE data sheet rev 1119 p.4; was listed as 1 form A)',
                '4-1904124-2': 'Micro Relay A (V23074-A1001-A402) 1 form A, 12 V, resistor', '6-1419137-4': 'Micro Relay A (V23074-A2001-A403) 1 form C, 25 A, 12 V, diode'}[p]
        L.add(G, 'Relays', 'Micro relay: ' + who, p, 'TE Connectivity', desc, k, url=TE(p),
              checked='TE page; customer drawing V23074-A2001-CD sheet 1 rev A (Dan screenshot, R170): terminals 1, 2 coil 4.8 x 0.8, 3, 5 load 6.3 x 0.8, 4 present (87a)' if p == '5-1393292-8' else 'TE page; te-on-hand-bom.csv',
              note=('On the shelf first (R38 step 1); the third 1 form C (%s) is the only buy.' % ('K-ON' if R8 else 'k_rev')) if p == '6-1419137-4' else '')
    outs = [(nm, a) for c, (x, f) in S.MINI_COLS.items() for nm, a in f if a]
    own_in = [nm for (c, i, nm, a, x, y) in S.mini_list() if a and i in S.MINI_OWN_IN.get(c, ())]
    # markup 2026-10-17 (Dan 23-21): each input jumper sized by its own fuse (spec.jumper); N21: 20 - 18 AWG -> 1-968849-1 + TE 320554, 16 - 14 -> 1-968851-1 + 53941-1
    jumpers = [(nm, a) for (c, i, nm, a, x, y) in S.mini_list() if a and S.mini_stud(c, i)]
    j_small = [nm for nm, a in jumpers if S.jumper(a)[1] == '1-968849-1']
    j_big = [nm for nm, a in jumpers if S.jumper(a)[1] == '1-968851-1']
    j_awg = {}
    for nm, a in jumpers:
        j_awg.setdefault(S.jumper(a)[0], []).append(nm)
    if not R8:
        L.add(G, 'Terminals', 'Micro relay coil receptacle 4.8 x 0.8, 20-15 AWG, self-locking', '280919-2', 'TE Connectivity',
              'FASTIN-FASTON .187 receptacle, uninsulated, 20-15 AWG (0.51-1.65 mm2), insulation 2.31-3.3 mm, locking lance 1.2 mm, brass tin',
              n_micro_coil, spare(n_micro_coil), unit=0.12, basis='est', url='https://www.newark.com/search?st=280919-2',
              checked='TE page 280919-2 2026-10-15 (4.75 x 0.81 tab, 20-15 AWG, Mating Retention Type: Locking Lance, 1.2 mm; free samples) + drawing 280919 rev M2; Newark 70AH7385',
              note='DECISIONS R123 (M8 = A): replaces 2293255-1 (dimple, cannot self-lock); same tab and wire range. TE lists it "not currently available" direct: Newark link (or TE free samples). '
                   '2 per micro relay x %d relays; coil wire 20 AWG, except the HEAD LH / HEAD RH / horn 86 feeds, 16 AWG behind their 15 A fuses (L1, DECISIONS R96). The .harness files still name 2293255-1 (follow-up).' % len(MICRO_USED))
        L.add(G, 'Terminals', 'Micro relay load receptacle 6.3 x 0.8, 18-14 AWG', '42281-1', 'TE Connectivity', 'FASTON .250 receptacle, uninsulated, 18-14 AWG, brass', n_micro_load, spare(n_micro_load), unit=0.10, basis='est',
              url=TE('42281-1'), checked='TE page (6.35 x 0.81, 18-14 AWG); relay drawing load blades 6.3 x 0.8; te-on-hand-bom.csv qty_ordered 20', note='16 AWG loads (MICRO_LOAD_AWG). 2 on a form A, 3 on a form C.')
        n_small = sum(1 for nm, a in outs if nm in S.OUT_SMALL) + len(own_in) + len(j_small)
        n_big = sum(1 for nm, a in outs if nm not in S.OUT_SMALL)
        L.add(G, 'Terminals', 'Mini fuse receptacle MCP 2.8, 20 / 18 AWG (outputs + MRS / B30 inputs)', '1-968849-1', 'TE Connectivity', 'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 20 / 18 AWG (0.5 - 1.0 mm2), tab 2.8 x 0.8',
              n_small, spare(n_small), unit=0.25, basis='est', url=TE('1-968849-1'), checked='TE page 1-968849-1 (MCP 2.8, tab 2.8 x 0.8, pre-tin, locking lance, unsealed, 0.5 - 1.0 mm2); TE application spec 114-18148 Rev D1 Table 7 (20 AWG / 18 AWG crimp data, insulation 1.4 - 2.1); TE drawing 1355036; N21 (Dan 2026-10-18)',
              note='By wire gauge (row 110 (c)): outputs %s + inputs %s + the 20 / 18 AWG input jumpers %s (markup 2026-10-17). Replaces 1241388-2 (N21). Shop 2026-10-18 (R167): TE distributor panel Mouser $0.250 qty 1 / $0.139, DigiKey $0.129, TTI $0.082; Amazon / eBay / AliExpress: none found; Ballenger CONN-100328 (no TE PN given).' % (
                  ', '.join(sorted(n for n, a in outs if n in S.OUT_SMALL)), ', '.join(own_in), ', '.join(j_small)))
        L.add(G, 'Terminals', 'Mini fuse receptacle MCP 2.8, 16 / 14 AWG (outputs + the %d 16 / 14 AWG input jumpers)' % len(j_big), '1-968851-1', 'TE Connectivity', 'AMP MCP 2.8 receptacle, pre-tin, locking lance, unsealed, 16 / 14 AWG (1.0 - 2.5 mm2), tab 2.8 x 0.8',
              n_big + len(j_big), spare(n_big + len(j_big)), unit=0.25, basis='est', url=TE('1-968851-1'), checked='TE page 1-968851-1 (MCP 2.8, tab 2.8 x 0.8, pre-tin, locking lance, unsealed, 1.0 - 2.5 mm2); TE application spec 114-18148 Rev D1 Table 7 (16 AWG / 14 AWG crimp data, insulation 2.2 - 3.0); TE drawing 1355036; N21 (Dan 2026-10-18)',
              note='Outputs %s (%d) + one per 16 / 14 AWG input jumper (%s). The 15 A circuits stay 16 AWG; DM is 14 AWG. Replaces 880398-2 (N21). Shop 2026-10-18 (R167): TE distributor panel TTI $0.096 / Mouser $0.101 / Online Components $0.094; eBay lots (350 for $65, 30 for $17.54); Amazon UK OTOTEC 30-pack is labelled OE 1-968851-1 (aftermarket, not TE - not used); AliExpress none; Ballenger CONN-100329 $0.25 (no TE PN given).' % (', '.join(n for n, a in outs if n not in S.OUT_SMALL), n_big, ', '.join(j_big)))
    else:
        plan_terminals(L, G)
    sleeves(L, G)
    wiring_notes(L, G)
    if R8:
        box_insides(L, G)
    cover_screws(L, G)
    L.add(G, 'Jumpers', 'Input jumper ring lug, 22-16 AWG, #8 / M4 (the 20 / 18 AWG jumpers)', '320554', 'TE Connectivity',
          'PIDG closed ring tongue terminal, 22-16 AWG, #8 / M4 stud, tin', len(j_small), spare(len(j_small)), unit=0.40, basis='est', url=TE_320554,
          checked='TE page 320554 2026-10-17 (PIDG closed ring, 22-16 AWG, .3-1.42 mm2, stud 8 / M4, tongue 0.79, length 20.24, insulation 2.03-3.18)',
          note='Markup 2026-10-17 (Dan 23-21): %s. R38 step 2 (TE). Thin-wall 20 / 18 AWG is under its 2.03 insulation minimum: the R120 RNF-100 build-up goes under the crimp.' % ', '.join(j_small))
    L.add(G, 'Jumpers', 'Input jumper ring lug, 16-14 AWG, #8 / M4 (the 16 / 14 AWG jumpers)', '53941-1', 'TE Connectivity',
          'PIDG closed ring tongue terminal, 16-14 AWG, #8 / M4 stud, blue, tin', len(j_big), spare(len(j_big)), unit=0.37, basis='seen',
          url=FUTURE_53941, checked='TE page 53941-1 2026-10-14 (PIDG, #8 / M4, 16-14, overall 20.65, tongue 0.78, Active); Future Electronics listing $0.37 at 50, 22,000 in stock',
          note='C4 (Dan, option C). R38 step 2 (TE). TE sells it through distributors only ("not currently available" direct): Future link. Ring / sleeve size from the PIDG family - read off the first sample.')
    for g_, nms in sorted(j_awg.items()):     # markup 2026-10-17: one row per jumper gauge (each jumper takes its own fuse's gauge)
        L.add(G, 'Jumpers', 'Input jumper wire %d AWG, ~60 mm each (%d), per foot' % (g_, len(nms)), 'M22759/16-%d-2' % g_, 'M22759 (Tefzel, red)',
              'Wire, %d AWG, ETFE, tin plated copper, 150 C, 600 V (the harness wire, ST185.harnesslib m16_%d_2)' % (g_, g_), 1, 0, unit=1.00, basis='est',
              url='https://www.awcwire.com/product/m22759_16-%d' % g_, checked='ST185.harnesslib wire part m16_%d_2 (the harness reel of that gauge); AWC M22759/16-%d page (200, 2026-10-18)' % (g_, g_),
              note='%s: %d x ~60 mm = %.2f m; the same reel as the harness %d AWG (markup 2026-10-17, Dan 23-21: sized by the fuse, not 14 AWG for all).'
                   % (', '.join(nms), len(nms), len(nms) * 0.06, g_))
    hw(L, G, 'Jumpers', 'M4x8', 'Hex bolt M4 x 8, into the PEM nut in the strip (one per jumper lug)', len(jumpers), spare(len(jumpers)), 0.08,
       note='Head on the lug side, into the PEM S-M4-2ZI nut in the strip (N2): 1.1 past the nut head, 3.1 from the nearest Bus 2 part (Fusion). '
            'The shortest stocked length that passes the nut.')
    hw(L, G, 'Jumpers', 'M4spring', 'Spring washer M4 under each jumper bolt head', len(jumpers), spare(len(jumpers)), 0.05)
    lug(L, G, '2R5', 'Tubular lug 10 mm2, M5 hole (BUS1 8 AWG, BUS2 10 AWG feeds)', 2, 1, 0.70, 'Tinned copper tubular ring lug, 10 mm2, M5, hole 5.3', checked='Buerklin listing 07F2065')
    hw(L, G, 'Fasteners', 'M5x10', 'Hex bolt M5 x 10, feed lug into the PEM SS-M5-2ZI nut in the strip (2)', 2, spare(2), 0.10, note='Rev 6: no standoffs in the LOGIC box; the feed lug bolts straight onto the strip face.')
    L.add(G, 'Mounting', 'Compression limiter, feet (4)', 'EFC 10S00056', 'EFC International', 'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 6 mm, zinc-plated steel', 4, 1, unit=0.30, basis='est',
          url=EFC_URL, checked='see POWER list', note='C1. Mount bolts / nuts are not part of the box (C3).')

    # ================================================================ BATTERY relay block
    printed(B, 'BattRelay_Base', 'BattRelay Base', 'Floor plate, relay platform, fuse pedestal, 2 end tabs; PA12')
    printed(B, 'BattRelay_Cover', 'BattRelay Cover', 'Snap-on cover, side vents; PA12')
    cover_screws(L, B, n=3)     # the rear catch by the relay flange has none (spec.SCREW_SKIP_RB)
    L.add(B, 'Copper', 'Bar 25.4 x 6.35 x 36.5 mm, tinned (cut from the POWER bar stock)', 'MECCANIXITY B0CGJBRNJX', 'MECCANIXITY (Amazon)', 'Same 305 mm bar as the POWER bar: no extra stock to buy', 0,
          url='https://www.amazon.com/dp/B0CGJBRNJX', checked='stock bought in the POWER list', note='Machined (D6): M6 feed 6.6 (ISO 273 medium, F19), AMI 40 input 5.5; 0.3 x 45 edge break.')
    RP = S.RB_PAD
    L.add(B, 'Copper', 'Pad 25.4 x 3.2 x %.1f mm, tinned (markup 2026-10-17: bar width, was 15 x 3 x 17.5)' % (RP['x1'] - RP['x0']), 'MECCANIXITY B0CGJC2S1L', 'MECCANIXITY (Amazon)',
          'The second 1" x 1/8" bar of the LOGIC strip pair (spare until now): no extra stock to buy', 0,
          url='https://www.amazon.com/dp/B0CGJC2S1L', checked='stock bought in the LOGIC list (2 bars, both strips from one)',
          note='Dan 23-06: "make pad larger and add hold down tabs" - two printed snap tabs hold it (R157). Machined (D6): one 5.5 hole, 0.3 x 45 edge break.')
    L.add(B, 'Relay', 'Fuel pump relay k_fp, HCR150, 12 V, 130 A, IP67', '1416010-1', 'TE Connectivity', 'High Current Relay 150 (V23132-A2001-B200), M6 screw load terminals, Superseal 1.5 coil plug', 1, url=TE('1416010-1'),
          checked='TE page + data sheet V23132-X0000-A001 (130 A contact, 150 A limiting, 3.9 W coil, M6 5 Nm, lug up to 25 mm2); te-on-hand-bom.csv qty_ordered 2',
          note='On the shelf. The second HCR150 is the k_eps relay (not in a box list).')
    L.add(B, 'Relay', 'Coil plug housing, Superseal 1.5, 2 pole', '282080-1', 'TE Connectivity', 'AMP Superseal 1.5 receptacle housing', 1, url=TE('282080-1'),
          checked='HCR150 data sheet "Connector Information": coil side housing 282080-1, wire seal 281934-2, contact 282110-1; te-on-hand-bom.csv qty_ordered 2',
          note='Earlier summary said BUY 1: it is on the shelf (OWN).')
    L.add(B, 'Relay', 'Coil plug contact', '282110-1', 'TE Connectivity', 'Superseal 1.5 receptacle contact (per HCR150 sheet)', 2, 1, url=TE('282110-1'), checked='HCR150 data sheet; te-on-hand-bom.csv qty_ordered 10',
          note='Earlier summary said BUY 2 for seal / contact: both on the shelf.')
    L.add(B, 'Relay', 'Coil plug wire seal', '281934-2', 'TE Connectivity', 'Superseal 1.5 single wire seal', 2, 1, url=TE('281934-2'), checked='HCR150 data sheet; te-on-hand-bom.csv qty_ordered 10')
    L.add(B, 'Fuses', 'AMI bolt-down fuse 40 A (FP)', 'AMI-40', 'Eaton Bussmann', 'AMI series 32 VDC, M5 ears', 1, unit=5.30, basis='seen', url=AMI_URL[40],
          checked='Waytek AMI-40 listing', note='Same part as the POWER AMI-40s: order them together.')
    lug(L, B, '1R6', 'Ring lug 6 mm2, M6 hole (feed in, relay terminal 3, relay terminal 5; 10 AWG)', 3, 1, 0.55, 'Tinned copper tubular ring lug, 6 mm2, M6 stud, hole 6.5, 27.5 long',
        note='10 AWG = 5.3 mm2, inside the 6 mm2 barrel.', checked='Voltus / Galaxus / RS listings; HCR150 sheet: M6 load screws, lug up to 25 mm2')
    lug(L, B, '2R5', 'Tubular lug 10 mm2, M5 hole (AMI out end of the jumper)', 1, 1, 0.70, 'Tinned copper tubular ring lug, 10 mm2, M5, hole 5.3', checked='Buerklin listing 07F2065')
    if R8:
        box_insides(L, B)
    hw(L, B, 'Fasteners', 'M6bolt16', 'Hex bolt M6 x 16 (feed stud, 2 flange bolts)', 3, 1, 0.30)
    hw(L, B, 'Fasteners', 'M6nut', 'Hex nut M6 (feed stud, 2 flange nuts captured under the floor)', 3, 1, 0.06)
    hw(L, B, 'Fasteners', 'M6wash', 'Plain washer M6 (feed stud, 2 flange bolts)', 3, 1, 0.05)
    hw(L, B, 'Fasteners', 'M5x16', 'Hex bolt M5 x 16 (AMI input stud on the bar)', 1, 1, 0.12)
    hw(L, B, 'Fasteners', 'M5nut', 'Keps nut M5 (AMI input + output ears)', 2, 1, 0.07)
    hw(L, B, 'Fasteners', 'M5x12', 'Hex bolt M5 x 12 (AMI output stud: up through the pad, head in a printed hex pocket)', 1, 1, 0.12,
       note='Markup 2026-10-17 (22-59): was M5 x 16, whose end reached 0.7 into the cover; M5 x 12 ends 1.0 past the nut (1.25 threads; pad 3.2 + ear 0.8 + lug 2.0 + nut 5.0), 3.5 under the cover.')
    L.add(B, 'Mounting', 'Compression limiter, end tabs (2)', 'EFC 10S00056', 'EFC International',
          'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 6 mm, zinc-plated steel', 2, 1, unit=0.30, basis='est', url=EFC_URL,
          checked='EFC comparison table 2026-10-14; the end tab is 6 mm thick, so the L 6 part (rev 5 listed the L 4 one here)',
          note='C1. Mount bolts / nuts are not part of the box (C3).')
    L.add(B, 'Mounting', 'Compression limiter, HCR150 flange bosses (2)', 'EFC 10S00052', 'EFC International',
          'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 4 mm, zinc-plated steel', 2, 1, unit=0.25, basis='est', url=EFC_URL,
          checked='EFC comparison table 2026-10-14; CAD rev 6 flange pocket OD 9.8 + 0.8, L 4', note='Under the relay flange, over the captured M6 nut.')
    return L.rows


def totals(rows):
    out = {}
    for b, rs in rows.items():
        s = 0.0
        for r in rs:
            if r['line_usd'] != '':
                s += float(r['line_usd'])
        out[b] = round(s, 2)
    return out


def write(rows, rev=6):
    files = {7: FILES7, 8: FILES8}.get(rev, WRITE6)
    for b, fn in files.items():
        with open(os.path.join(rev_dir(rev), fn), 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=COLS, lineterminator='\n')
            w.writeheader()
            w.writerows(rows[b])


def lint(rows):
    """DECISIONS R82: every line is a real part with a live source link (the printed parts: file + PA12, no link)."""
    bad = []
    for b, rs in rows.items():
        for r in rs:
            who = '%s: %s' % (b, r['part_number'])
            printed = '.stl + .step (PA12)' in r['part_number']
            if not printed and not r['source_url'].startswith('http'):
                bad.append(who + ' has no source link')
            text = (r['part_number'] + ' ' + r['item']).upper()
            for w in ('TBD', 'EQUIVALENT', 'GENERIC', 'STOCK HARDWARE', 'OR EQUIV'):
                if w in text:
                    bad.append(who + ' contains "%s"' % w)
            if r['qty_need'] > 0 and not r['checked_against']:
                bad.append(who + ' has no "checked against"')
    return bad


NL, CRLF = chr(10), chr(13) + chr(10)


def render(rows, b):
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator=NL)
    w.writeheader()
    w.writerows(rows[b])
    return buf.getvalue()


if __name__ == '__main__':
    REVN = int(sys.argv[sys.argv.index('--rev') + 1]) if '--rev' in sys.argv[1:] else 8     # rev 8 = the selected build (cad/README.md)
    if REVN < 8:   # Dan A59 a (2026-11-16): the rev 6 / rev 7 lists and reports are in git history only
        print('parts lists: rev %d is retired (Dan A59 a); only rev 8 is built and checked' % REVN)
        sys.exit(2)
    R = build(REVN)
    bad = lint(R)
    if '--check' in sys.argv[1:]:
        for (rows, files, d, cmd) in ((R, FILES8, REV8_DIR, ''),):
            for b, fn in files.items():
                fp = os.path.join(d, fn)
                old = open(fp, encoding='utf-8', newline='').read().replace(CRLF, NL) if os.path.exists(fp) else ''
                if old != render(rows, b):
                    bad.append('%s%s is stale: run python cad/fusebox/src/parts_lists.py%s and commit it' % (os.path.relpath(d, FB).replace('.', '') + '/' if d != FB else '', fn, cmd))
        for m in bad:
            print('PARTS LIST:', m)
        print('fuse box parts lists: %d problem(s)' % len(bad))
        sys.exit(1 if bad else 0)
    if bad:
        for m in bad:
            print('PARTS LIST (R82):', m)
        sys.exit(1)
    write(R, REVN)
    T = totals(R)
    for b in R:
        buy = sum(1 for r in R[b] if r['buy'] > 0)
        print('%-10s %2d lines, %2d with a BUY, est. $%.2f' % (b, len(R[b]), buy, T[b]))
