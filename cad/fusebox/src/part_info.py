"""Part number, description and real material of every component build_fusion makes itself (handbuilt-cad rule 27; TASK step 4).

Pure Python (no adsk), so the cloud gates can test it. build_fusion.comp() calls info() for each component and writes the
answer into the model: Component.partNumber, Component.description, and the real material as a component attribute
(group ATTR_GROUP, names 'material' and 'kind'), which the parts lists and drawings read (rules 27 and 30). The Fusion material
stays the nearest library one for the look (Nylon 6/6 for PA12, Copper for C110).

Kinds:
- 'printed'  : a 3D printed part we make (PA12, HP MJF), part number from cad/DRAWING-REVS.md.
- 'machined' : a copper part we cut and drill from tinned flat bar stock (spec.BAR_METAL, R76), part number from DRAWING-REVS.
- 'reference': wires drawn for routing and clearance only; the harness wire list buys them, not the fuse box parts list.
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
    v, metal = _fab(name)
    if v is not None:
        pn, what = v
        if metal is None:
            return dict(pn=pn, description='%s, 3D printed %s' % (what, PRINTED_MAT), material=PRINTED_MAT, kind='printed')
        return dict(pn=pn, description='%s, machined from %s' % (what, METAL_STOCK[metal]), material=METAL_MAT[metal], kind='machined')
    if _WIRE.search(name):
        return dict(pn='', description='Wire drawn for routing and clearance only (bought by the harness wire list)', material='',
                    kind='reference')
    return dict(pn='', description='Stand-in body for a bought part (%s): not the maker model' % name, material='', kind='envelope')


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
    assert not bad, '\n'.join(bad)
    return 'ok'


if __name__ == '__main__':
    print(self_test())
