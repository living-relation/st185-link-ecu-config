"""SR Fasteners placement for the fuse box build (rev 8+; handbuilt-cad rule 22, DECISIONS F9 / G7, TASK step 1).

build_fusion.py keeps every fastener's HOLE in its host part and queues one entry per fastener position instead of
drawing the fastener by hand. place_all() then finds each hole's circular edge on the host and has SR Fasteners
(SRFastener.fastener_place.place_stack; the build turns the design parametric first, since SR misplaces parts in a
direct-mode design, 2026-12-15) insert the real part there, with its part
number, description and material for the BOM. Nothing is guessed: a position whose edge is not found, or that
SR Fasteners skips, is listed in the report ('missing' / 'notes') and the build says so.

Queue entry (all lengths mm, world coordinates after the box shift):
    group  - fuse box name for the position, e.g. 'Power_EarBolt' (tagged on every placed occurrence)
    host   - prefix of the occurrence name(s) that own the hole, e.g. 'Power_Fuse_AMI_' (or a tuple of prefixes)
    main   - (code, size, finish, length) of the SR part seated on the edge, or None (rows only)
    rows   - [(side, code, size, finish, length)] stacked near / far, from the part outward
    p      - point on the hole axis in the seat plane (the edge's circle centre); p[2] None = the TOP edge of the stack:
             of the host's circular edges centred on (x, y), the one furthest along +axis (read from the model, so a lug stack
             of any height seats its nut on the real top face)
    axis   - hole axis (either sign)
    auto   - optional dict(d=, L=, n=): instead of p, every hole of diameter d and length L (mm) on the host, axis along
             `axis`, seated on its OUTER edge (the one furthest from the host body's centre); n = the count the model must
             have (a different count is listed under 'missing'). Used for the cover screws (2026-12-08).

Heat-set inserts (R122, McMaster 94459A140) are not an SR Fasteners part (catalog checked 2026-12-08): insert_seats()
reads their holes from the model so TASK step 3 can place the maker's CAD as a linked part (H5 b, G3 a).
"""
import importlib
import math
import os
import sys

import adsk.core
import adsk.fusion

# SR Fasteners now lives in the sr-drawing-pack repo (Dan K6, 2026-12-15): DANSPC C:\projects\active\sr-drawing-pack,
# work PC (RESEARCH-SPARK-ENGR) C:\Users\Administrator\Projects\active\sr-drawing-pack. The old sr-fastener clone paths stay last.
# 2026-12-23: the repo was renamed sr-tools (work PC: ...\Projects\active\sr-tools, seen in the strap fit test; the old folder is
# gone there, so a build stopped with "No module named 'SRFastener'"). Both names are tried on both PCs, sr-tools first.
_SR_CANDIDATES = [r'C:\projects\active\sr-tools\SRFastener',
                  os.path.join(os.path.expanduser('~'), 'Projects', 'active', 'sr-tools', 'SRFastener'),
                  r'C:\projects\active\sr-drawing-pack\SRFastener',
                  os.path.join(os.path.expanduser('~'), 'Projects', 'active', 'sr-drawing-pack', 'SRFastener'),
                  r'C:\projects\active\sr-fastener\SRFastener',
                  os.path.join(os.path.expanduser('~'), 'Projects', 'active', 'sr-fastener', 'SRFastener')]
SR_DIR = os.environ.get('SRFASTENER_DIR') or next((p for p in _SR_CANDIDATES if os.path.isdir(p)), _SR_CANDIDATES[0])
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


def occ_bodies(occ):
    """Bodies (assembly context) of an occurrence and of every occurrence under it: a linked bought part (G3 a,
    linked_parts.py) keeps its bodies in child occurrences."""
    out = [occ.bRepBodies.item(i) for i in range(occ.bRepBodies.count)]
    for i in range(occ.childOccurrences.count):
        out += occ_bodies(occ.childOccurrences.item(i))
    return out


def find_edge(occs, host, p, axis):
    """The circular edge (assembly context) centred on p (mm) whose normal is parallel to axis, on any body of the
    occurrences named host*; of several (a washer's bore and its rim share a centre), the smallest radius, the hole.
    None if there is none."""
    ax = adsk.core.Vector3D.create(*axis)
    ax.normalize()
    pc = adsk.core.Point3D.create(p[0] / 10.0, p[1] / 10.0, p[2] / 10.0)
    best, best_r = None, None
    for name, occ in occs.items():
        if not name.startswith(host) or occ is None:
            continue
        for b_ in occ_bodies(occ):
            for e in b_.edges:
                g = _circle(e)
                if g is None or g.center.distanceTo(pc) * 10.0 > TOL_MM:
                    continue
                n = g.normal.copy()
                n.normalize()
                if abs(abs(n.dotProduct(ax)) - 1.0) < 1e-4 and (best_r is None or g.radius < best_r - 1e-6):
                    best, best_r = e, g.radius
    return best


def _along(pt, ax):
    return pt.x * ax.x + pt.y * ax.y + pt.z * ax.z


def find_top_edge(occs, host, xy, axis):
    """The circular edge on host* centred on the axis through xy (the two coordinates across `axis`, mm), normal parallel
    to axis, furthest along +axis; on a tie (a washer's bore and rim) the smallest radius. None if there is none."""
    ax = adsk.core.Vector3D.create(*axis)
    ax.normalize()
    best, best_t, best_r = None, None, None
    for name, occ in occs.items():
        if not name.startswith(host) or occ is None:
            continue
        for b_ in occ_bodies(occ):
            for e in b_.edges:
                g = _circle(e)
                if g is None:
                    continue
                n = g.normal.copy()
                n.normalize()
                if abs(abs(n.dotProduct(ax)) - 1.0) > 1e-4:
                    continue
                c = [g.center.x * 10.0, g.center.y * 10.0, g.center.z * 10.0]
                t = c[0] * ax.x + c[1] * ax.y + c[2] * ax.z
                off = [c[k] - t * (ax.x, ax.y, ax.z)[k] for k in range(3)]
                want = [xy[0], xy[1], 0.0]
                want_t = want[0] * ax.x + want[1] * ax.y + want[2] * ax.z
                woff = [want[k] - want_t * (ax.x, ax.y, ax.z)[k] for k in range(3)]
                if math.dist(off, woff) > TOL_MM:
                    continue
                if best_t is None or t > best_t + 1e-6 or (abs(t - best_t) <= 1e-6 and g.radius < best_r):
                    best, best_t, best_r = e, t, g.radius
    return best


def hole_edges(occs, host, d, L, axis, tol=0.05):
    """OUTER circular edges of every through / blind hole of diameter d (mm) and length L (mm, +-0.2) on host*, axis
    parallel to `axis`: per hole, the end edge furthest from the centre of the body that owns it. Read from the model."""
    ax = adsk.core.Vector3D.create(*axis)
    ax.normalize()
    seen = {}
    for name, occ in occs.items():
        if not name.startswith(host) or occ is None:
            continue
        for b in occ_bodies(occ):
            bb = b.boundingBox
            mid = adsk.core.Point3D.create((bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2,
                                           (bb.minPoint.z + bb.maxPoint.z) / 2)
            for f in b.faces:
                cy = adsk.core.Cylinder.cast(f.geometry)
                if cy is None or abs(cy.radius * 20.0 - d) > tol:
                    continue
                a2 = cy.axis.copy()
                a2.normalize()
                if abs(abs(a2.dotProduct(ax)) - 1.0) > 1e-4:
                    continue
                circ = [e for e in f.edges if _circle(e) is not None]
                if len(circ) < 2:
                    continue
                ts = sorted(_along(_circle(e).center, ax) for e in circ)
                if abs((ts[-1] - ts[0]) * 10.0 - L) > 0.2:
                    continue
                m = _along(mid, ax)
                e = max(circ, key=lambda e_: abs(_along(_circle(e_).center, ax) - m))
                c = _circle(e).center
                k = (round(c.x * 10.0, 2), round(c.y * 10.0, 2), round(c.z * 10.0, 2))
                # one edge per hole: a hole whose wall is split into two half faces has two arcs on the same circle
                if k not in seen or (adsk.core.Circle3D.cast(e.geometry) and not adsk.core.Circle3D.cast(seen[k].geometry)):
                    seen[k] = e
    return list(seen.values())


def insert_seats(occs, hosts, d, L, axes):
    """[(host, (x, y, z) mm, axis)] of the outer edge of every heat-set insert hole (d x L) on each host, for the linked
    insert part (TASK step 3)."""
    seats = []
    for h in hosts:
        for axis in axes:
            for e in hole_edges(occs, h, d, L, axis):
                c = _circle(e).center
                seats.append((h, (round(c.x * 10.0, 2), round(c.y * 10.0, 2), round(c.z * 10.0, 2)), axis))
    return seats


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
        if q.get('auto'):
            au = q['auto']
            edges = hole_edges(occs, q['host'], au['d'], au['L'], q['axis'])
            tag = '%s: %d x d%.2f L%.1f holes on %s*' % (q['group'], len(edges), au['d'], au['L'], q['host'])
            if len(edges) != au['n']:
                out['missing'].append('%s: the model has %d, expected %d' % (tag, len(edges), au['n']))
            if not edges:
                continue
        else:
            p_ = q['p']
            if p_[2] is None:
                edge = find_top_edge(occs, q['host'], (p_[0], p_[1]), q['axis'])
                tag = '%s at (%.2f, %.2f, top) on %s*' % (q['group'], p_[0], p_[1], q['host'])
            else:
                edge = find_edge(occs, q['host'], p_, q['axis'])
                tag = '%s at (%.2f, %.2f, %.2f) on %s*' % (q['group'], p_[0], p_[1], p_[2], q['host'])
            if edge is None:
                out['missing'].append(tag + ': hole edge not found')
                continue
            edges = [edge]
        main = _item(fc, cat, q['main']) if q['main'] else None
        rows = []
        for (side, code, size, fin, length) in q['rows']:
            it = fc.item(cat, code, size, fin, length)
            it['side'] = side
            rows.append(it)
        placed, notes = fp.place_stack(app, design, cat, main, rows, edges)
        out['notes'] += ['%s: %s' % (tag, n) for n in notes]
        want = ((1 if main else 0) + len(rows)) * len(edges)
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
            out += occ_bodies(occ)
    return out
