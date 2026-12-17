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
    its centre) it is drawn at the sheet scale there (Dan: keep every view at the sheet scale where there is room);
  - a section can look either way: section dict(slot='front', look='back', ...) cuts like slot 'front' but looks toward
    -Y (from the inside of the far wall), so the wall nearest the viewer of the front view can be shown cut. The arrows on
    the cutting line point the way it looks.

The engine's own checks run on every sheet (layout overlaps, revision record). Sheet 1 carries the revision record: each
full letter needs a triangle there or on a later sheet; the merged checks list what is missing across all sheets.
Claude Code, 2026-12-17.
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
        return real_txt(sh, x, y, t, *a, **k)
    return txt


def _make_part(sp, path, png_prefix=None):
    """part.make_part with this module's view rules (no standard-view captions; sections that look toward -Y)."""
    real_txt, real_front, real_notes = dwg.Sheet.txt, dwg.VIEWDIR['front'], part.notes_block
    real_place, real_draw = dwg.View.place, dwg.View.draw
    no = int(sp.get('_sheet_no', 1))
    hide_iso = no != int(sp.get('iso_sheet', 1))
    iso_at = sp.get('iso_at')

    def place(v, cx, cy):
        if v.view == sp.get('iso', 'iso'):
            if hide_iso:
                v.w = v.h = 0.0
                v._hidden = True                                   # one trimetric per drawing (Dan 2026-12-17)
                return real_place(v, -500.0, -500.0)
            if iso_at:                                             # at the sheet scale, where the spec found room
                v.scale = sp['scale']
                v.w, v.h = (v.umax - v.umin) * v.scale, (v.vmax - v.vmin) * v.scale
                return real_place(v, *iso_at)
        return real_place(v, cx, cy)

    def draw(v, sh, *a, **k):
        return None if getattr(v, '_hidden', False) else real_draw(v, sh, *a, **k)
    look_back = (sp.get('section') or {}).get('look') == 'back'
    try:
        dwg.Sheet.txt = _drop_std_captions(real_txt)
        dwg.View.place, dwg.View.draw = place, draw
        part.notes_block = lambda sh, x, y, notes, *a, **k: real_notes(sh, x, y, notes, *a, **k) if notes else None
        if look_back:
            dwg.VIEWDIR['front'] = dwg.VIEWDIR['back']             # the front slot looks toward -Y on this sheet only
        part.make_part(sp, path, None, png_prefix)
    finally:
        dwg.Sheet.txt = real_txt
        dwg.View.place, dwg.View.draw = real_place, real_draw
        part.notes_block = real_notes
        dwg.VIEWDIR['front'] = real_front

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


def make_part_sheets(spec, out_pdf, png_prefix=None):
    """Draw spec (+ spec['extra_sheets']) into out_pdf; returns the merged checks dict (also left in spec['_checks'])."""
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
