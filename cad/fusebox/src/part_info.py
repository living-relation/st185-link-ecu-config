"""Part number, description and real material of every component build_fusion makes itself (handbuilt-cad rule 27; TASK step 4).

Pure Python (no adsk), so the cloud gates can test it. build_fusion.comp() calls info() for each component and writes the
answer into the model: Component.partNumber, Component.description, and the real material as a component attribute
(group ATTR_GROUP, names 'material' and 'kind'), which the parts lists and drawings read (rules 27 and 30). The Fusion material
stays the nearest library one for the look (Nylon 6/6 for PA12, Copper for C110).

Kinds:
- 'printed'  : a 3D printed part we make (PA12, HP MJF), part number from cad/DRAWING-REVS.md.
- 'machined' : a copper part we cut and drill from tinned flat bar stock (spec.BAR_METAL, R76), part number from DRAWING-REVS.
- 'reference': wires drawn for routing and clearance only; the harness wire list buys them, not the fuse box parts list.
- 'assembly' : a subassembly of the parts above and bought parts, built before it goes into the box (ASSY; its own drawing).
- 'envelope' : a stand-in body for a bought part (no maker model linked, or an older rev). Rev 8 lists each one in the report
               (part_info_envelopes) so the rebuild shows what is still not the maker's model.
"""
import json
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

ATTR_GROUP = 'st185'

PRINTED_MAT = 'PA12, HP Multi Jet Fusion'
METAL_MAT = {'CuC110': 'C110 copper, tinned', 'Al6061': '6061-T6 aluminium'}
METAL_STOCK = {'CuC110': 'tinned C110 copper flat bar', 'Al6061': '6061 aluminium flat bar'}

# Component name -> (part number, what it is). Names as build_fusion builds them on rev 7 / 8 (cad/fusebox/rev8/fusebox_report.json);
# part numbers as cad/DRAWING-REVS.md gives them. The two LOGIC bus strips (FB-115 BUS1, FB-116 BUS2) are one model with two bodies
# in one component (DRAWING-REVS "Same model as FB-115"), so the component carries FB-115 and says so.
FAB = {
    'Power_Base_PA12_printed': ('ST185-FB-101', 'POWER box base'),
    'Power_Pan_PA12_printed': ('ST185-FB-102', 'POWER box belly pan'),
    'Power_Cover_PA12_printed': ('ST185-FB-103', 'POWER box cover'),
    'Logic_Base_PA12_printed': ('ST185-FB-105', 'LOGIC box base'),
    'Logic_Pan_PA12_printed': ('ST185-FB-106', 'LOGIC box belly pan'),
    'Logic_Cover_PA12_printed': ('ST185-FB-107', 'LOGIC box cover'),
    'BattRelay_Base_PA12_printed': ('ST185-FB-108', 'Battery relay box base'),
    'BattRelay_Cover_PA12_printed': ('ST185-FB-109', 'Battery relay box cover'),
    'BattRelay_Bar_Power_{m}_25x6p35': ('ST185-FB-111', 'Battery relay bar'),
    'BattRelay_Pad_Out_{m}_25p4x3p2': ('ST185-FB-112', 'Battery block pad'),
    'Power_BarNeg_{m}_25x6p35_L105': ('ST185-FB-113', 'POWER NEG bar'),
    'Power_Bar_Power_{m}_25x6p35_POS_bus_L226': ('ST185-FB-114', 'POWER POS bus bar'),
    'Logic_Strip_Logic_{m}_25p4x3p2_on_edge': ('ST185-FB-115', 'LOGIC bus strips: BUS1 (ST185-FB-115) and BUS2 (ST185-FB-116), one model'),
    'Power_Strap_Out_{m}_15x3_C': ('ST185-FB-117', 'POWER output C-strap'),
    'Power_NutHolder_PA12_printed': ('ST185-FB-118', 'POWER C-strap top-nut holder'),
    'Power_NutHolder_PA12_copies': ('ST185-FB-118', 'POWER C-strap top-nut holder (the other stations: copies of the first)'),
}
# Subassemblies the build groups after its checks (kind 'assembly'): name -> (part number, what it is). Dan 2026-12-16: the C-strap is
# built before it goes into the box (strap FB-117 + press-in FHS stud + top nut + nut holder FB-118), so it is its own drawing.
ASSY = {
    'Power_CStrap_Assy': ('ST185-FB-119', 'POWER output C-strap assembly: C-strap, press-in stud, top nut and nut holder'),
}
_WIRE = re.compile(r'(^|_)(Harness_wires|Wire_[A-Za-z0-9_]+)$')


def _fab(name):
    for key, v in FAB.items():
        if '{m}' not in key:
            if key == name:
                return v, None
            continue
        for metal in METAL_MAT:
            if key.format(m=metal) == name:
                return v, metal
    return None, None


def info(name):
    """dict(pn, description, material, kind) for component `name`. pn is '' where the component has no part number of its own
    (reference wires, envelopes: their parts list line comes from the wire list or the bought part)."""
    if name in ASSY:
        pn, what = ASSY[name]
        return dict(pn=pn, description=what, material='', kind='assembly')
    v, metal = _fab(name)
    if v is not None:
        pn, what = v
        if metal is None:
            return dict(pn=pn, description='%s, 3D printed %s' % (what, PRINTED_MAT), material=PRINTED_MAT, kind='printed')
        return dict(pn=pn, description='%s, machined from %s' % (what, METAL_STOCK[metal]), material=METAL_MAT[metal], kind='machined')
    if name.endswith('_spare'):     # G8 a: a terminal in a spare seat, a fit check only (A16 a: vacant seats get none)
        return dict(pn='', description='Terminal in a spare seat, shown at the largest wire it takes (fit check only, not bought; A16 a)',
                    material='', kind='reference')
    if _WIRE.search(name):
        return dict(pn='', description='Wire drawn for routing and clearance only (bought by the harness wire list)', material='',
                    kind='reference')
    return dict(pn='', description='Stand-in body for a bought part (%s): not the maker model' % name, material='', kind='envelope')


# Bought parts (rule 27 for the parts the build links or stands in for; G8 a: the parts lists are the model BOM). build_fusion
# names each bought-part component after its part (limiter, lug, washer, fuse, relay, terminal, coil plug); bought() reads that name
# and gives the part number and description the build writes into the model, and the BOM group the parts lists use. Descriptions
# from the maker sheets the earlier hand-typed lists cited (cad/vendor/INDEX.md).
AMI_BY_COLOUR = {'orange': 30, 'ltgreen': 40, 'red': 50, 'yellow': 60}      # spec.AMI_COLOUR, reversed
BOUGHT = {   # part number -> (group, maker, description)
    '10S00056': ('Mounting', 'EFC International', 'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 6 mm, zinc-plated steel'),
    '10S00052': ('Mounting', 'EFC International', 'Knurled solid compression limiter, M6, ID 6.80, OD 9.8, L 4 mm, zinc-plated steel'),
    'NL5ss-254': ('Fasteners', 'Nord-Lock', 'Wedge-locking washer pair M5, 254 SMO stainless, ID 5.4, OD 9.0, T 2.2'),
    '2R5': ('Lugs', 'Klauke', 'Tubular ring lug, tinned copper, 10 mm2, M5 (hole 5.3)'),
    '3R5': ('Lugs', 'Klauke', 'Tubular ring lug, tinned copper, 16 mm2, M5 (hole 5.5)'),
    '6R8': ('Lugs', 'Klauke', 'Tubular ring lug, tinned copper, 50 mm2, M8 (hole 8.4)'),
    '2R8': ('Lugs', 'Klauke', 'Tubular ring lug, tinned copper, 10 mm2, M8 (hole 8.4)'),
    '1R6': ('Lugs', 'Klauke', 'Tubular ring lug, tinned copper, 6 mm2, M6 (hole 6.5)'),
    '36161': ('Lugs', 'TE Connectivity', 'PIDG ring tongue, 12-10 AWG, #10 / M5 stud, tin, partly insulated'),
    '320554': ('Lugs', 'TE Connectivity', 'PIDG ring tongue, 22-16 AWG, #8 / M4 stud, tin'),
    '53941-1': ('Lugs', 'TE Connectivity', 'PIDG ring tongue, 16-14 AWG, #8 / M4 stud, tin'),
    'AMI-30': ('Fuses', 'Eaton Bussmann', 'AMI bolt-down fuse 30 A, 32 VDC, M5 ears'),
    'AMI-40': ('Fuses', 'Eaton Bussmann', 'AMI bolt-down fuse 40 A, 32 VDC, M5 ears'),
    'AMI-50': ('Fuses', 'Eaton Bussmann', 'AMI bolt-down fuse 50 A, 32 VDC, M5 ears'),
    'AMI-60': ('Fuses', 'Eaton Bussmann', 'AMI bolt-down fuse 60 A, 32 VDC, M5 ears'),
    'ATM-2': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 2 A'),
    'ATM-5': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 5 A'),
    'ATM-7-1/2': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 7.5 A'),
    'ATM-10': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 10 A'),
    'ATM-15': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 15 A'),
    'ATM-20': ('Fuses', 'Eaton Bussmann', 'ATM mini blade fuse 20 A'),
    '1-1414147-0': ('Relays', 'TE Connectivity', 'Power Relay F7 (V23134-J0052-X429), Maxi ISO, 50 A, 680 ohm coil resistor'),
    '1-1414286-0': ('Relays', 'TE Connectivity', 'Power Relay F7 (V23134-J0052-X439), Maxi ISO, 70 A, coil diode'),
    '4-1904124-2': ('Relays', 'TE Connectivity', 'Micro Relay A (V23074-A1001-A402), 1 form A, 12 V, resistor'),
    '4-1904124-3': ('Relays', 'TE Connectivity', 'Micro Relay A (V23074-A1001-A403), 1 form C, 12 V, resistor'),
    '5-1393292-8': ('Relays', 'TE Connectivity', 'Micro Relay A (V23074-A2001-A402-EV-CBOX), change-over, 12 V, diode'),
    '6-1419137-4': ('Relays', 'TE Connectivity', 'Micro Relay A (V23074-A2001-A403), 1 form C, 25 A, 12 V, diode'),
    '1416010-1': ('Relays', 'TE Connectivity', 'High Current Relay 150 (V23132-A2001-B200), M6 load studs, Superseal 1.5 coil plug'),
    '282080-1': ('Relays', 'TE Connectivity', 'AMP Superseal 1.5 receptacle housing, 2 way (HCR150 coil plug)'),
    '1-968849-1': ('Terminals', 'TE Connectivity', 'AMP MCP 2.8 receptacle, 20 / 18 AWG, locking lance, tin'),
    '1-968851-1': ('Terminals', 'TE Connectivity', 'AMP MCP 2.8 receptacle, 16 / 14 AWG, locking lance, tin'),
    '280919-2': ('Terminals', 'TE Connectivity', 'FASTIN-FASTON .187 receptacle, 20-15 AWG, locking lance, tin'),
    '42281-1': ('Terminals', 'TE Connectivity', 'FASTON .250 receptacle, 18-14 AWG, brass'),
    '280756-4': ('Terminals', 'TE Connectivity', 'FASTON .375 receptacle, 12-10 AWG, tin'),
    '280755-4': ('Terminals', 'TE Connectivity', 'FASTON .375 receptacle, 10-7 AWG, tin'),
    '94459A140': ('Fasteners', 'McMaster-Carr', 'Heat-set insert for plastic, brass, M3 x 0.5, 5.7 mm installed length, 4.0 mm max hole, '
                  '6.5 mm min material'),
    '63467-1': ('Terminals', 'TE Connectivity', 'FASTIN-FASTON .250 receptacle, 14-10 AWG, locking lance'),
}
_BOUGHT_NAME = [   # build_fusion component name -> part number
    (re.compile(r'_Limiter_steel_M6_EFC_(\w+)$'), lambda m: m.group(1)),
    (re.compile(r'_Washer_NordLock_(\S+)$'), lambda m: m.group(1)),
    (re.compile(r'_Lug_(?:\w+_)?Klauke_(\w+)$'), lambda m: m.group(1)),
    (re.compile(r'_Lug_TE_PIDG_([\w-]+)$'), lambda m: m.group(1)),
    (re.compile(r'_Fuse_AMI_([a-z]+)$'), lambda m: 'AMI-%d' % AMI_BY_COLOUR[m.group(1)]),
    (re.compile(r'_Fuse_ATM_(\d+)p5A$'), lambda m: 'ATM-%s-1/2' % m.group(1)),
    (re.compile(r'_Fuse_ATM_(\d+)A$'), lambda m: 'ATM-%s' % m.group(1)),
    (re.compile(r'_Relay_TE_(?:F7|Micro|HCR150)_([\w-]+)$'), lambda m: m.group(1)),
    (re.compile(r'_Terminal_TE_([\w-]+?)(?:_\d+AWG)?$'), lambda m: m.group(1)),
    (re.compile(r'_CoilPlug_TE_Superseal_([\w-]+)$'), lambda m: m.group(1)),
    (re.compile(r'_Insert_McMaster_(\w+)$'), lambda m: m.group(1)),
]


def bought(name):
    """dict(pn, description, group, maker) for a bought-part component build_fusion names after its part, else None
    (also None for a '_spare' terminal component: a fit check, not bought)."""
    if name.endswith('_spare'):
        return None
    for rx, f in _BOUGHT_NAME:
        m = rx.search(name)
        if m:
            pn = f(m)
            if pn not in BOUGHT:
                return None
            g, maker, d = BOUGHT[pn]
            return dict(pn=pn, description='%s %s, %s' % (maker, pn, d), group=g, maker=maker)
    return None


def self_test():
    assert info('Power_Base_PA12_printed')['pn'] == 'ST185-FB-101'
    assert info('Power_Base_PA12_printed')['kind'] == 'printed'
    a = info('Power_BarNeg_CuC110_25x6p35_L105')
    assert (a['pn'], a['kind'], a['material']) == ('ST185-FB-113', 'machined', 'C110 copper, tinned'), a
    assert 'machined' in a['description'] and 'printed' not in a['description']
    assert info('Logic_Strip_Logic_CuC110_25p4x3p2_on_edge')['pn'] == 'ST185-FB-115'
    assert info('Power_Wire_feed')['kind'] == 'reference'
    assert info('Logic_Harness_wires')['kind'] == 'reference'
    assert info('Power_Wire_into_terminals')['kind'] == 'reference'
    assert info('BattRelay_CoilPlug_TE_Superseal_282080-1')['kind'] == 'envelope'
    assert bought('Power_Fuse_AMI_orange')['pn'] == 'AMI-30'
    assert bought('Logic_Fuse_ATM_7p5A')['pn'] == 'ATM-7-1/2' and bought('Logic_Fuse_ATM_20A')['pn'] == 'ATM-20'
    assert bought('Power_Lug_BusNeg_Klauke_2R8')['pn'] == '2R8' and bought('Logic_Lug_Klauke_2R5')['group'] == 'Lugs'
    assert bought('Logic_Terminal_TE_1-968849-1_18AWG')['pn'] == '1-968849-1' and bought('Power_Terminal_TE_63467-1')['pn'] == '63467-1'
    assert bought('BattRelay_Limiter_steel_M6_EFC_10S00052')['pn'] == '10S00052'
    assert bought('Power_Relay_TE_F7_1-1414286-0')['pn'] == '1-1414286-0' and bought('Power_Washer_NordLock_NL5ss-254')['pn'] == 'NL5ss-254'
    assert bought('Logic_Insert_McMaster_94459A140')['pn'] == '94459A140' and bought('Logic_Insert_McMaster_94459A140')['group'] == 'Fasteners'
    assert bought('Power_Base_PA12_printed') is None
    assert bought('Power_Terminal_TE_280755-4_8AWG_spare') is None and info('Power_Terminal_TE_63467-1_spare')['kind'] == 'reference'
    assert info('Power_CStrap_Assy') == dict(pn='ST185-FB-119', description=ASSY['Power_CStrap_Assy'][1], material='', kind='assembly')
    assert len({v[0] for v in FAB.values()}) == 15          # FB-101 .. -118 less the retired -104 / -110 and -116 (one model with -115)
    # Every part the last rev 8 build reported as printed or copper has its part number here, and DRAWING-REVS agrees.
    rep = json.load(open(os.path.join(REPO, 'cad', 'fusebox', 'rev8', 'fusebox_report.json'), encoding='utf-8'))
    revs = open(os.path.join(REPO, 'cad', 'DRAWING-REVS.md'), encoding='utf-8').read()
    bad = []
    for name in rep['printed_parts']:
        if info(name)['kind'] != 'printed':
            bad.append('%s: printed part without a part number' % name)
    for name in rep['mass_g']:
        if info(name)['kind'] != 'machined':
            bad.append('%s: copper part without a part number' % name)
    for name in list(rep['printed_parts']) + list(rep['mass_g']):
        pn = info(name)['pn']
        row = [l for l in revs.splitlines() if l.startswith('| ') and '| %s |' % pn in l and '.step' in l]
        if pn and not any(name.replace('_copies', '_printed') in l for l in row):
            bad.append('%s: DRAWING-REVS has no %s row for it' % (name, pn))
    for r in rep.get('bom', []):          # a subassembly has its own DRAWING-REVS row (Dan 2026-12-16)
        if r['kind'] == 'assembly' and not any(l.startswith('| ') and '| %s |' % info(r['component'])['pn'] in l for l in revs.splitlines()):
            bad.append('%s: DRAWING-REVS has no %s row for it' % (r['component'], info(r['component'])['pn']))
    assert not bad, '\n'.join(bad)
    return 'ok'


if __name__ == '__main__':
    print(self_test())
