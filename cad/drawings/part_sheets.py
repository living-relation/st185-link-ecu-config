"""Part drawings on more than one sheet, from the handbuilt-cad engine's one-sheet `part.make_part` (Dan 2026-12-17).

Why: a part drawing dimensions every feature needed to inspect the finished part (DECISIONS "Drawing rules", Dan 2026-12-17).
One 11x17 sheet cannot hold that for the fuse box bases and covers, and the engine draws a part on one shop sheet. Until
HB CAD draws part drawings on several sheets itself (handoff given 2026-12-17), this module asks the engine for each sheet
in turn and puts them in one PDF:

    spec['extra_sheets'] = [ {overrides for sheet 2}, {overrides for sheet 3}, ... ]

Sheet 1 is the spec as it stands. Each extra sheet is a copy of the spec with its overrides (views, section, details, dims,
scale ...); it gets no overall dimensions, hole callouts or notes unless the overrides ask for them. The engine still draws
every sheet (views, dimensions, frame, title block, rev log); this module only
  - numbers the sheets "i OF n" in the title block,
  - sends each revision mark to the sheet it names ("sheet": 2 in <pn>.REVMARKS.json; default sheet 1),
  - renders all sheets into the one PDF (+ <png_prefix>_sh<i>.png) and writes one <pdf>.checks.json for the drawing.

Two more drawing rules from Dan's FB-102 review (2026-12-17), applied here until HB CAD has them (handoff given):
  - standard views carry no label: the engine's "TRIMETRIC VIEW (SCALE ...)" caption is left off (a view scale is printed
    only where it differs from the sheet scale, and a standard view prints neither); section labels stay;
  - a sheet with no notes has no NOTES block (no "SEE SHEET 1");
  - one trimetric per drawing, on sheet 1 unless spec iso_sheet names another; with spec iso_at = (x, y) (page mm,
    its centre) it is drawn at the sheet scale there (Dan: keep every view at the sheet scale where there is room), or at
    spec iso_scale where the sheet has no room; no view label, and a scale that differs from the sheet's printed under it;
  - spec hide_views (names) leaves standard views off a sheet and spec view_at {name: (x, y)} places a view's centre,
    so a detail sheet can carry one large view; ('ang', view, vertex, p1, p2, {'r', 'text'}) draws an angle dimension;
  - ordinate dimensions with a name on each line (Dan 2026-12-17: "use ordinate dims ... add a note for what it is like
    rib or lip or wall; the origin is usually standard at bottom left (0,0)"), as a spec dim
        ('ord', view, axis, side, origin, [(point, 'RIB'), (point, ''), ...], {'tier': 1})
    axis 'u' measures across the view (lines run to a row below or above it), 'v' up the view (lines run to a column
    left or right of it); origin is the 3D point printed as 0 (the view's bottom-left edge); each line starts at its
    point (the feature's centre or edge) and carries the value and the name. Values closer than one text height are
    jogged apart. Drawn by ords() just after the engine's own dimensions.
  - hole tables (Dan 2026-12-17: "a hole table ... for very many features in a pattern"; ASME Y14.5-2018 4.6.3 tabular
    dimensioning): a ('htable', ...) spec dim tags each feature on the view, marks the X / Y origin at the view's
    bottom-left and lists the tags' X / Y in a table (htable()). Slots go in it by their centres, with the size on a line
    under the table. The rest of the features are dimensioned on the views; a hole table is for patterns only.

The engine's own checks run on every sheet (layout overlaps, revision record). Sheet 1 carries the revision record: each
full letter needs a triangle there or on a later sheet; the merged checks list what is missing across all sheets.
Claude Code, 2026-12-17.

Since HB CAD 2026-12-18 the engine does all of this itself (part.make_part with spec['extra_sheets'], drawing/partdims.py):
make_part_sheets() then hands the spec straight to the engine (engine_draws_sheets()); the code below stays only for an
older engine checkout.
"""
import hashlib
import json
import os

import dwg
import part
import revmarks
import revs

STD_VIEW_CAPTIONS = ('TRIMETRIC VIEW',)


def _drop_std_captions(real_txt):
    def txt(sh, x, y, t, *a, **k):
        if isinstance(t, str) and t.startswith(STD_VIEW_CAPTIONS):
            return None                                            # standard views carry no label (Dan 2026-12-17)
        if isinstance(t, str) and t.startswith(('SECTION ', 'DETAIL ')):
            # the engine puts a section / detail caption under its own dimensions; ordinates drawn below reach further
            for (x0, y0, x1, y1), floor in getattr(sh, '_ord_floors', {}).items():
                if x0 - 1 <= x <= x1 + 1 and y0 >= y - 1:
                    y = min(y, floor - 2.0)
        return real_txt(sh, x, y, t, *a, **k)
    return txt


ORD_H = 2.5          # ordinate text height
ORD_STEP = 3.6       # least spacing between two ordinate lines' text


def _ord_val(v, p, o, axis):
    import numpy as np
    k = 0 if axis == 'u' else 1
    return abs(float(v.uv(np.asarray(p, float))[k] - v.uv(np.asarray(o, float))[k]))


def _ord_group(sh, P, UV, box, axis, side, origin, items, o):
    """One ordinate group: P(point) -> page xy, UV(point) -> model (u, v) of the view, box = the view's page bbox."""
    x0, y0, x1, y1 = box
    tier = o.get('tier', 1)
    off = 5.0 + 9.0 * (tier - 1)
    at = {'below': y0 - off, 'above': y1 + off, 'left': x0 - off, 'right': x1 + off}[side]
    k = 0 if axis == 'u' else 1
    pts = [(origin, o.get('origin_name', ''))] + list(items)
    rows = []
    for p, name in pts:
        pg = P(p)
        rows.append((pg, dwg.dlen(abs(float(UV(p)[k] - UV(origin)[k])), 2), name))
    rows.sort(key=lambda r: r[0][k])
    last = -1e9
    n0 = len(sh.items)
    if axis == 'u' and side == 'below':                            # how far the rotated text reaches (section captions go under it)
        longest = max(dwg._tw(('%s %s' % (val, name)).strip(), o.get('h', ORD_H)) for _, val, name in rows)
        fl = getattr(sh, '_ord_floors', {})
        fl[tuple(box)] = min(fl.get(tuple(box), 1e9), at - 0.5 - longest)
        sh._ord_floors = fl
    for pg, val, name in rows:
        c = pg[k]
        pos = max(c, last + ORD_STEP)
        last = pos
        if axis == 'u':
            sgn = 1 if at > pg[1] else -1
            sh.pl([(c, pg[1] + sgn * 1.2), (c, at - sgn * 3.0), (pos, at - sgn * 0.5)], 'dim')
            t = ('%s %s' % (val, name) if sgn > 0 else '%s %s' % (name, val)).strip()
            sh.txt(pos, at, t, h=o.get('h', ORD_H), rot=90, ha='center', va='bottom' if sgn > 0 else 'top')
        else:
            sgn = 1 if at > pg[0] else -1
            sh.pl([(pg[0] + sgn * 1.2, c), (at - sgn * 3.0, c), (at - sgn * 0.5, pos)], 'dim')
            t = ('%s %s' % (val, name) if sgn > 0 else '%s %s' % (name, val)).strip()
            sh.txt(at, pos, t, h=o.get('h', ORD_H), ha='left' if sgn > 0 else 'right', va='center')
    return sh.items[n0:]


def ords(sh, views, dims):
    """Draw the spec's ('ord', ...) dimensions (see the module notes)."""
    import numpy as np
    for d in dims:
        if not d or d[0] != 'ord':
            continue
        _, vn, axis, side, origin, items = d[:6]
        o = d[6] if len(d) > 6 else {}
        v = views[vn]
        new = _ord_group(sh, lambda p: v.P(np.asarray(p, float)), lambda p: v.uv(np.asarray(p, float)), v.bbox(),
                         axis, side, origin, items, o)
        # the extension lines may be crossed by a detail's leader (ASME allows it); the detail placer only avoids the text
        sh._ord_lines = getattr(sh, '_ord_lines', []) + [it for it in new if it[0] == 'pl']


def detail_extras(real_body):
    """Wrap part._detail_body: a detail may carry its own ordinate groups and feature tags, in the detail's scale.
        dt['ords'] = [(axis, side, origin, [(point, name), ...], {'tier', 'origin_name'}), ...]   (model points, parent view)
        dt['tags'] = [(text, point, (dx, dy) page mm), ...]
        dt['angs'] = [(vertex, p1, p2, {'r', 'text'}), ...]      (an angle dimension, as ('ang', ...) on a view)"""
    import numpy as np

    def body(sh, pv, dt, px, py):
        low = [d for d in dt.get('dims') or [] if d[3] == 'h' and d[4] < 0]
        if not (dt.get('ords') or dt.get('tags') or dt.get('angs') or low):
            return real_body(sh, pv, dt, px, py)
        c = np.asarray(dt['center'], float)
        cu = pv.uv(c)
        sc = dt['scale']
        R = dt['radius'] * sc
        UV = lambda p: pv.uv(np.asarray(p, float))
        P = lambda p: np.array([px + (UV(p)[0] - cu[0]) * sc, py + (UV(p)[1] - cu[1]) * sc])
        box = (px - R, py - R, px + R, py + R)
        for g in dt.get('ords') or []:
            axis, side, origin, items = g[:4]
            _ord_group(sh, P, UV, box, axis, side, origin, items, dict(g[4]) if len(g) > 4 else {})
        for t in dt.get('tags') or []:
            text, p = t[:2]
            dx, dy = t[2] if len(t) > 2 else (0.0, 0.0)
            q = P(p)
            sh.txt(q[0] + dx, q[1] + dy, text, h=2.2, ha='center', va='center')
        for a in dt.get('angs') or []:
            vx, p1, p2 = a[:3]
            q = P(vx)
            _ang(sh, q, [P(p1) - q, P(p2) - q], dict(a[3]) if len(a) > 3 else {})
        for d in low:                            # the engine draws an 'h' detail dim above even when off < 0: draw it below
            _, p1, p2, _, off, text = d
            q1, q2 = P(p1), P(p2)
            dwg.dim_lin(sh, q1, q2, 'h', min(q1[1], q2[1]) + off, text)
        dt = dict(dt, dims=[d for d in dt.get('dims') or [] if d not in low])
        return real_body(sh, pv, dt, px, py)     # last: its caption then drops under the ordinates drawn above
    return body


def _ang(sh, c, legs, o):
    """One angle dimension on the page: vertex c, leg vectors legs (page mm), o = {'r', 'text', 'h'}."""
    import math
    import numpy as np
    r = float(o.get('r', 12.0))
    a1, a2 = (math.atan2(q[1], q[0]) for q in legs)
    sweep = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi      # the short way round
    n = max(8, int(abs(sweep) * r / 1.0))
    arc = [c + r * np.array([math.cos(a1 + sweep * i / n), math.sin(a1 + sweep * i / n)]) for i in range(n + 1)]
    sh.pl(arc, 'dim')
    for end, prev in ((arc[0], arc[1]), (arc[-1], arc[-2])):
        sh.arrow(end, end + (end - prev) / np.linalg.norm(end - prev) * 2.5, L=2.5, W=0.9)
    for q in legs:
        L = float(np.linalg.norm(q))
        if r > L - 0.5:
            u = q / L
            sh.line(c + u * (L + 1.0), c + u * (r + 2.0), 'dim')
    am = a1 + sweep / 2
    t = c + (r + 3.0 + float(o.get('h', 2.8))) * np.array([math.cos(am), math.sin(am)])
    sh.txt(t[0], t[1], o.get('text', ''), h=o.get('h', 2.8), ha='center', va='center')


def angs(sh, views, dims):
    """Draw the spec's ('ang', view, vertex, p1, p2, {'r': paper mm, 'text': '60°'}) angle dimensions: an arc of radius r
    about the vertex between the two legs (vertex -> p1, vertex -> p2), arrowheads on the legs, extension lines where the arc
    runs past a leg's end, the text beyond the arc's middle."""
    import numpy as np
    for d in dims:
        if not d or d[0] != 'ang':
            continue
        _, vn, vx, p1, p2 = d[:5]
        o = d[5] if len(d) > 5 else {}
        v = views[vn]
        c = v.P(np.asarray(vx, float))
        _ang(sh, c, [v.P(np.asarray(p, float)) - c for p in (p1, p2)], o)


def htable(sh, views, dims):
    """Draw the spec's ('htable', ...) hole tables: tabulated rectangular coordinates (ASME Y14.5-2018 4.6.3, tabular
    dimensioning; laid out like a CAD hole table). Each feature gets a tag beside it on the view, the view gets the X / Y
    origin arrows at its bottom-left, and the table lists TAG, X LOC, Y LOC; one size line per tag letter under it.
        ('htable', view, origin, [('A1', point[, (dx, dy)]), ...], {'at': (x, y) top-left, 'sizes': ['A  SLOT 2.6 x 14.0 THRU'],
                                                         'blocks': 2, 'tag_off': (dx, dy), 'title': 'HOLE TABLE'})
    """
    import numpy as np
    for d in dims:
        if not d or d[0] != 'htable':
            continue
        _, vn, origin, rows = d[:4]
        o = d[4] if len(d) > 4 else {}
        v = views[vn]
        og = v.P(np.asarray(origin, float))
        # origin arrows
        for vec, lab in (((12.0, 0.0), 'X'), ((0.0, 12.0), 'Y')):
            tip = og + np.array(vec)
            sh.line(og, tip, 'dim')
            sh.arrow(tip, og, L=2.5, W=0.9)
            sh.txt(tip[0] + (2.0 if vec[0] else 0.0), tip[1] + (2.0 if vec[1] else 0.0), lab, h=2.5,
                   ha='left' if vec[0] else 'center', va='center' if vec[0] else 'bottom')
        sh.txt(og[0] - 1.5, og[1] - 1.5, '0,0', h=2.2, ha='right', va='top')
        tdx, tdy = o.get('tag_off', (0.0, 2.6))
        cells = []
        for row in rows:
            tag, p = row[:2]
            dx, dy = row[2] if len(row) > 2 else (tdx, tdy)        # a row may carry its own tag offset
            pg = v.P(np.asarray(p, float))
            sh.txt(pg[0] + dx, pg[1] + dy, tag, h=o.get('tag_h', 2.0), ha='center', va='center')
            uv = v.uv(np.asarray(p, float)) - v.uv(np.asarray(origin, float))
            cells.append((tag, dwg.dlen(abs(float(uv[0])), 2), dwg.dlen(abs(float(uv[1])), 2)))
        x0, y1 = o['at']
        h, rh = o.get('h', 2.2), o.get('row_h', 3.6)
        cw = o.get('col_w', (10.0, 16.0, 16.0))
        nb = max(1, int(o.get('blocks', 1)))
        per = -(-len(cells) // nb)
        bw = sum(cw)
        x1 = x0 + nb * bw
        sh.txt((x0 + x1) / 2, y1 - rh / 2, o.get('title', 'HOLE TABLE'), h=h + 0.4, bold=True)
        top = y1 - rh
        nrow = per + 1
        ybot = top - nrow * rh
        sh.pl([(x0, y1), (x1, y1), (x1, ybot), (x0, ybot)], 'thin', closed=True)
        sh.line((x0, top), (x1, top), 'thin')
        for b in range(nb):
            bx = x0 + b * bw
            xs = [bx]
            for w in cw:
                xs.append(xs[-1] + w)
            for a in xs[:-1]:
                sh.line((a, top), (a, ybot), 'thin')
            for k, head in enumerate(('TAG', 'X LOC', 'Y LOC')):
                sh.txt((xs[k] + xs[k + 1]) / 2, top - rh / 2, head, h=h, bold=True)
            for r, row in enumerate(cells[b * per:(b + 1) * per]):
                yc = top - (r + 1.5) * rh
                for k, val in enumerate(row):
                    sh.txt((xs[k] + xs[k + 1]) / 2, yc, val, h=h)
        sh.line((x0, top - rh), (x1, top - rh), 'thin')
        yy = ybot - 1.5
        for line in o.get('sizes', []):
            sh.txt(x0, yy, line, h=h, ha='left', va='top')
            yy -= h * 1.6


def _make_part(sp, path, png_prefix=None):
    """part.make_part with this module's view rules (no standard-view captions, one trimetric, empty NOTES dropped,
    ordinate dimensions)."""
    real_txt, real_notes = dwg.Sheet.txt, part.notes_block
    real_place, real_draw = dwg.View.place, dwg.View.draw
    real_init, real_holes, real_detail = dwg.Sheet.__init__, part.hole_callouts, part.draw_detail
    real_body = part._detail_body
    views, sheets = {}, []
    no = int(sp.get('_sheet_no', 1))
    hide_iso = no != int(sp.get('iso_sheet', 1))
    iso_at = sp.get('iso_at')

    def place(v, cx, cy):
        views.setdefault(v.view, v)
        if v.view in (sp.get('hide_views') or ()):              # a detail sheet with one large view (Dan 2026-12-17)
            v.w = v.h = 0.0
            v._hidden = True
            return real_place(v, -500.0, -500.0)
        if v.view in (sp.get('view_at') or {}):
            return real_place(v, *sp['view_at'][v.view])
        if v.view == sp.get('iso', 'iso'):
            if hide_iso:
                v.w = v.h = 0.0
                v._hidden = True                                   # one trimetric per drawing (Dan 2026-12-17)
                return real_place(v, -500.0, -500.0)
            if iso_at:                                             # at the sheet scale, where the spec found room
                v.scale = sp.get('iso_scale') or sp['scale']       # (spec iso_scale: smaller, when the sheet has no room)
                v.w, v.h = (v.umax - v.umin) * v.scale, (v.vmax - v.vmin) * v.scale
                return real_place(v, *iso_at)
        return real_place(v, cx, cy)

    def draw(v, sh, *a, **k):
        if getattr(v, '_hidden', False):
            return None
        r = real_draw(v, sh, *a, **k)
        if v.view == sp.get('iso', 'iso') and abs(v.scale - float(sp['scale'])) > 1e-9:
            # no view label, but a scale that differs from the sheet's is printed under the view (Dan 2026-12-17)
            real_txt(sh, v.cx, v.cy - v.h / 2 - 4, 'SCALE ' + dwg.scale_str(v.scale), h=2.8, va='top', bold=True)
        return r
    def init(sh, *a, **k):
        real_init(sh, *a, **k)
        sheets.append(sh)

    def holes(*a, **k):                                            # called right after the engine's own dimensions
        if sheets:
            ords(sheets[-1], views, sp.get('dims') or [])
            htable(sheets[-1], views, sp.get('dims') or [])
            angs(sheets[-1], views, sp.get('dims') or [])
        return real_holes(*a, **k)
    def detail(sh, *a, **k):
        if len(a) >= 2 and a[1].get('at'):
            return _detail_at(sh, a[0], a[1])
        hide = {id(it) for it in getattr(sh, '_ord_lines', [])}
        kept = [it for it in sh.items if id(it) in hide]
        sh.items[:] = [it for it in sh.items if id(it) not in hide]
        try:
            return real_detail(sh, *a, **k)
        except RuntimeError as e:
            if not os.environ.get('PART_SHEETS_SOFT_DETAILS'):
                raise
            print('WARNING (layout trial, PART_SHEETS_SOFT_DETAILS):', e)
        finally:
            sh.items.extend(kept)
    try:
        dwg.Sheet.txt = _drop_std_captions(real_txt)
        dwg.Sheet.__init__ = init
        part.draw_detail = detail
        part._detail_body = detail_extras(real_body)
        dwg.View.place, dwg.View.draw = place, draw
        part.hole_callouts = holes
        part.notes_block = lambda sh, x, y, notes, *a, **k: real_notes(sh, x, y, notes, *a, **k) if notes else None
        part.make_part(sp, path, None, png_prefix)
    finally:
        dwg.Sheet.txt, dwg.Sheet.__init__ = real_txt, real_init
        dwg.View.place, dwg.View.draw = real_place, real_draw
        part.hole_callouts, part.draw_detail = real_holes, real_detail
        part._detail_body = real_body
        part.notes_block = real_notes

def _detail_at(sh, pv, dt):
    """A detail placed by the spec (dt['at'] = page centre of the enlarged view) where the engine's placer finds no clear
    spot: the circle on the parent, a straight leader from its edge to the detail, the letter beside the circle
    (dt['lab_off'] = page offset from the circle centre, default above-left), then the engine's own detail body."""
    import numpy as np
    dt = dict(dt)
    dt['radius'] = max(dt['radius'], dt.get('min_pg_r', 5.0) / pv.scale)
    Rp = dt['radius'] * pv.scale
    Rd = dt['radius'] * dt['scale']
    cpg = np.asarray(pv.uv2pg(pv.uv(np.asarray(dt['center'], float))), float)
    c = np.asarray(dt['at'], float)
    u = (c - cpg) / np.linalg.norm(c - cpg)
    sh.circle(cpg, Rp, 'detail')
    sh.pl([cpg + u * (Rp + 0.3), c - u * (Rd + 0.3)], 'thin')
    lo = dt.get('lab_off', (-(Rp + 3.2) * 0.7, (Rp + 3.2) * 0.7))
    sh.txt(cpg[0] + lo[0], cpg[1] + lo[1], dt['label'], h=4.5, bold=True)
    part._detail_body(sh, pv, dt, c[0], c[1])
    dt['_placed'] = tuple(c)


NO_REPEAT = dict(overall=False, max_hole_groups=0, center_marks=True, notes=[], ordinates=False)


def _sheet_spec(spec, ov, no, letter):
    sp = {k: v for k, v in spec.items() if k != 'extra_sheets' and not k.startswith('_')}
    if no > 1:
        for k, v in NO_REPEAT.items():
            sp[k] = v
        sp['dims'] = []
        sp['details'] = []
        sp.pop('section', None)
        sp['rev_marks_exempt_through'] = letter     # the revision record is checked across the sheets below
    sp.update(ov)
    sp['_sheet_no'] = no
    return sp


def _size_of(tag, row, o):
    """A hole table row's SIZE cell: the row's own 4th item, else o['size_of'][tag], else o['size_of'][the tag's letters]."""
    if len(row) > 3 and row[3]:
        return row[3]
    m = o.get('size_of') or {}
    if tag in m:
        return m[tag]
    return m.get(tag.rstrip('0123456789'), '')


def htable_sized(sh, views, dims):
    """The engine's hole table (drawing/partdims.htable, handbuilt-cad f9d9899) with a SIZE column after X LOC / Y LOC
    (Dan 2026-12-19: "hole tables are missing data, they need more than just location"; ASME Y14.5-2018 4.6.3 tabulates
    the size with the location). Rows: ('A1', point[, (dx, dy)[, 'SIZE']]) or o['size_of'] by tag or tag letters.
    Project-side stand-in until the engine has the column (HB CAD handoff 2026-12-19, rule 39); returns the page boxes."""
    import numpy as np
    boxes = []
    for d in dims:
        if not d or d[0] != 'htable':
            continue
        _, vn, origin, rows = d[:4]
        o = d[4] if len(d) > 4 else {}
        v = views[vn]
        og = v.P(np.asarray(origin, float))
        for vec, lab in (((12.0, 0.0), 'X'), ((0.0, 12.0), 'Y')):       # origin arrows
            tip = og + np.array(vec)
            sh.line(og, tip, 'dim')
            sh.arrow(tip, og, L=2.5, W=0.9)
            sh.txt(tip[0] + (2.0 if vec[0] else 0.0), tip[1] + (2.0 if vec[1] else 0.0), lab, h=2.5,
                   ha='left' if vec[0] else 'center', va='center' if vec[0] else 'bottom')
        sh.txt(og[0] - 1.5, og[1] - 1.5, '0,0', h=2.2, ha='right', va='top')
        tdx, tdy = o.get('tag_off', (0.0, 2.6))
        cells = []
        for row in rows:
            tag, p = row[:2]
            dx, dy = row[2] if len(row) > 2 and row[2] is not None else (tdx, tdy)
            pg = v.P(np.asarray(p, float))
            sh.txt(pg[0] + dx, pg[1] + dy, tag, h=o.get('tag_h', 2.0), ha='center', va='center')
            uv = v.uv(np.asarray(p, float)) - v.uv(np.asarray(origin, float))
            cells.append((tag, dwg.dlen(abs(float(uv[0])), 2), dwg.dlen(abs(float(uv[1])), 2), _size_of(tag, row, o)))
        x0, y1 = o['at']
        h, rh = o.get('h', 2.2), o.get('row_h', 3.6)
        cw = list(o.get('col_w', (10.0, 16.0, 16.0)))[:3]
        cw.append(o.get('size_w') or max([dwg._tw('SIZE', h)] + [dwg._tw(c[3], h) for c in cells]) + 4.0)
        nb = max(1, int(o.get('blocks', 1)))
        per = -(-len(cells) // nb)
        bw = sum(cw)
        x1 = x0 + nb * bw
        sh.txt((x0 + x1) / 2, y1 - rh / 2, o.get('title', 'HOLE TABLE'), h=h + 0.4, bold=True)
        top = y1 - rh
        ybot = top - (per + 1) * rh
        sh.pl([(x0, y1), (x1, y1), (x1, ybot), (x0, ybot)], 'thin', closed=True)
        sh.line((x0, top), (x1, top), 'thin')
        for b in range(nb):
            xs = [x0 + b * bw]
            for w in cw:
                xs.append(xs[-1] + w)
            for a in xs[:-1]:
                sh.line((a, top), (a, ybot), 'thin')
            for k, head in enumerate(('TAG', 'X LOC', 'Y LOC', 'SIZE')):
                sh.txt((xs[k] + xs[k + 1]) / 2, top - rh / 2, head, h=h, bold=True)
            for r, row in enumerate(cells[b * per:(b + 1) * per]):
                yc = top - (r + 1.5) * rh
                for k, val in enumerate(row[:3]):
                    sh.txt((xs[k] + xs[k + 1]) / 2, yc, val, h=h)
                sh.txt(xs[3] + 1.5, yc, row[3], h=h, ha='left', va='center')
        sh.line((x0, top - rh), (x1, top - rh), 'thin')
        yy = ybot - 1.5
        for line in list(o.get('sizes', [])) + list(o.get('datums', [])):
            sh.txt(x0, yy, line, h=h, ha='left', va='top')
            yy -= h * 1.6
        boxes.append((x0, yy, x1, y1))
    return boxes


def engine_draws_sheets():
    """True when the handbuilt-cad engine draws multi-sheet part drawings itself (HB CAD 2026-12-18: part.make_part takes
    spec['extra_sheets'], and drawing/partdims.py draws the 'ord', 'htable' and 'ang' dims, DRAWING-RULES 44-73, moved there
    from this module). This module then only hands the spec to the engine: wrapping it too would draw every sheet twice."""
    try:
        import partdims  # noqa: F401
    except ImportError:
        return False
    return hasattr(part, '_sheet_spec')


def make_part_sheets(spec, out_pdf, png_prefix=None):
    """Draw spec (+ spec['extra_sheets']) into out_pdf; returns the merged checks dict (also left in spec['_checks'])."""
    if engine_draws_sheets():
        import partdims
        real_ht = partdims.htable
        if not hasattr(partdims, 'size_map'):                  # an engine without its own SIZE column (Dan 2026-12-19)
            partdims.htable = htable_sized
        try:
            part.make_part(spec, out_pdf, None, png_prefix)
        finally:
            partdims.htable = real_ht
        return spec['_checks']
    extra = list(spec.get('extra_sheets') or [])
    if not extra:
        _make_part(spec, out_pdf, png_prefix)
        return spec['_checks']
    n = 1 + len(extra)
    rev = spec.get('rev') or ''
    letter = revs.base_letter(rev) if rev else ''
    sheets, checks, tmp = [], [], []
    real_render, real_frame, real_load = part.render, part.frame, revmarks.load
    real_raise = revmarks.raise_if_problems

    def load_for(no):
        def load(sp, revlog_path=None):
            marks, acc = real_load(sp, revlog_path)
            mine = [{k: v for k, v in m.items() if k != 'sheet'} for m in marks if int(m.get('sheet', 1)) == no]
            return mine, acc
        return load

    try:
        revmarks.raise_if_problems = lambda pn, ck: None          # raised once below, for the whole drawing
        for i, ov in enumerate([{}] + extra):
            no = i + 1
            sp = _sheet_spec(spec, ov, no, letter) if no > 1 else spec
            spec['_sheet_no'] = 1
            part.frame = (lambda sh, info, a, b, _n=no: real_frame(sh, info, _n, n))

            def render(shs, pdf, dxf=None, png=None):
                sheets.extend(shs)
                real_render(shs, pdf, None, None)                  # the engine hashes the PDF it wrote
            part.render = render
            revmarks.load = load_for(no)
            path = out_pdf if no == 1 else '%s.sheet%d.pdf' % (os.path.splitext(out_pdf)[0], no)
            if no > 1:
                tmp += [path, os.path.splitext(path)[0] + '.checks.json']
            _make_part(sp, path)
            checks.append(dict(sp['_checks'], sheet=no))
    finally:
        part.render, part.frame, revmarks.load = real_render, real_frame, real_load
        revmarks.raise_if_problems = real_raise
    real_render(sheets, out_pdf, None, png_prefix)
    for p in tmp:
        if os.path.exists(p):
            os.remove(p)                                           # this run's own per-sheet files
    ck = merge_checks(checks, out_pdf, spec, rev)
    spec['_checks'] = ck
    revmarks.raise_if_problems(spec['pn'], ck)
    return ck


def merge_checks(checks, out_pdf, spec, rev):
    first = dict(checks[0])
    first['sheets'] = len(checks)
    first['pdf_sha'] = hashlib.sha256(open(out_pdf, 'rb').read()).hexdigest()[:16]
    placed = {}
    for c in checks:
        for k, v in (c.get('rev_marks') or {}).items():
            placed[k] = placed.get(k, 0) + v
    first['rev_marks'] = placed
    for key in ('rev_marks_unplaced', 'layout_overlaps', 'sheet_ref_problems', 'hole_flags'):
        allv = []
        for c in checks:
            for v in c.get(key) or []:
                allv.append(dict(v, sheet=c['sheet']) if isinstance(v, dict) else v)
        if allv or key in first:
            first[key] = allv
    # a full letter is missing only when no sheet carries its triangle
    miss = [m for m in (checks[0].get('rev_marks_missing') or []) if not placed.get(m)]
    first['rev_marks_missing'] = miss
    first['ok'] = all(c.get('ok', True) or (c.get('rev_marks_missing') and not miss
                                            and not c.get('layout_overlaps') and not c.get('revlog_date_problems'))
                      for c in checks) and not miss
    first['per_sheet_ok'] = [bool(c.get('ok', True)) for c in checks]
    json.dump(first, open(os.path.splitext(out_pdf)[0] + '.checks.json', 'w'), indent=1)
    return first
