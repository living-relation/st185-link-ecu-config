"""SR Fasteners placement for the fuse box build (rev 8+; handbuilt-cad rule 22, DECISIONS F9 / G7, TASK step 1).

build_fusion.py keeps every fastener's HOLE in its host part and queues one entry per fastener position instead of
drawing the fastener by hand. place_all() then finds each hole's circular edge on the host and has SR Fasteners
(SRFastener.fastener_place.place_stack, direct-mode design, no joints) insert the real part there, with its part
number, description and material for the BOM. Nothing is guessed: a position whose edge is not found, or that
SR Fasteners skips, is listed in the report ('missing' / 'notes') and the build says so.

Queue entry (all lengths mm, world coordinates after the box shift):
    group  - fuse box name for the position, e.g. 'Power_EarBolt' (tagged on every placed occurrence)
    host   - prefix of the occurrence name(s) that own the hole, e.g. 'Power_Fuse_AMI_'
    main   - (code, size, finish, length) of the SR part seated on the edge, or None (rows only)
    rows   - [(side, code, size, finish, length)] stacked near / far, from the part outward
    p      - point on the hole axis in the seat plane (the edge's circle centre)
    axis   - hole axis (either sign)
"""
import importlib
import math
import os
import sys

import adsk.core
import adsk.fusion

SR_DIR = os.environ.get('SRFASTENER_DIR', r'C:\projects\active\sr-fastener\SRFastener')
ATTR_GROUP = 'fusebox_sr'
TOL_MM = 0.05


def _load():
    """Import SR Fasteners from its clone (the add-in loads from there too; STE-29 direct load)."""
    parent = os.path.dirname(SR_DIR)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    for m in [k for k in sys.modules if k == 'SRFastener' or k.startswith('SRFastener.')]:
        del sys.modules[m]
    importlib.import_module('SRFastener')
    return importlib.import_module('SRFastener.fastener_core'), importlib.import_module('SRFastener.fastener_place')


def _circle(e):
    g = adsk.core.Circle3D.cast(e.geometry) or adsk.core.Arc3D.cast(e.geometry)
    return g


def find_edge(occs, host, p, axis):
    """The circular edge (assembly context) centred on p (mm) whose normal is parallel to axis, on any body of the
    occurrences named host*. None if there is none."""
    ax = adsk.core.Vector3D.create(*axis)
    ax.normalize()
    pc = adsk.core.Point3D.create(p[0] / 10.0, p[1] / 10.0, p[2] / 10.0)
    for name, occ in occs.items():
        if not name.startswith(host) or occ is None:
            continue
        for bi in range(occ.bRepBodies.count):
            for e in occ.bRepBodies.item(bi).edges:
                g = _circle(e)
                if g is None or g.center.distanceTo(pc) * 10.0 > TOL_MM:
                    continue
                n = g.normal.copy()
                n.normalize()
                if abs(abs(n.dotProduct(ax)) - 1.0) < 1e-4:
                    return e
    return None


def _item(fc, cat, spec):
    code, size, fin, length = spec
    return fc.item(cat, code, size, fin, length)


def place_all(app, design, occs, queue, report):
    """Place every queued SR part. report['sr'] = {group: {'placed': n, 'pn': [...]}, 'missing': [...], 'notes': [...]}."""
    out = {'groups': {}, 'missing': [], 'notes': [], 'sr_dir': SR_DIR}
    report['sr'] = out
    if not queue:
        return out
    fc, fp = _load()
    cat = fc.load_catalog()
    for q in queue:
        edge = find_edge(occs, q['host'], q['p'], q['axis'])
        tag = '%s at (%.2f, %.2f, %.2f) on %s*' % (q['group'], q['p'][0], q['p'][1], q['p'][2], q['host'])
        if edge is None:
            out['missing'].append(tag + ': hole edge not found')
            continue
        main = _item(fc, cat, q['main']) if q['main'] else None
        rows = []
        for (side, code, size, fin, length) in q['rows']:
            it = fc.item(cat, code, size, fin, length)
            it['side'] = side
            rows.append(it)
        placed, notes = fp.place_stack(app, design, cat, main, rows, [edge])
        out['notes'] += ['%s: %s' % (tag, n) for n in notes]
        want = (1 if main else 0) + len(rows)
        if len(placed) != want:
            out['missing'].append('%s: %d of %d parts placed' % (tag, len(placed), want))
        g = out['groups'].setdefault(q['group'], {'placed': 0, 'pn': []})
        for o in placed:
            o.attributes.add(ATTR_GROUP, 'group', q['group'])
            g['placed'] += 1
            pn = o.component.partNumber
            if pn not in g['pn']:
                g['pn'].append(pn)
    return out


def bodies_of(design, group_prefix):
    """Bodies (assembly context) of the SR occurrences placed for groups starting with group_prefix (check_clearance,
    report)."""
    out = []
    for a in design.findAttributes(ATTR_GROUP, 'group'):
        occ = adsk.fusion.Occurrence.cast(a.parent)
        if occ is not None and a.value.startswith(group_prefix):
            out += [occ.bRepBodies.item(i) for i in range(occ.bRepBodies.count)]
    return out
