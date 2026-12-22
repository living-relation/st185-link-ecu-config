"""Fuse box rev 8 drawing pass (Dan A15 b 2026-11-12, A33 a 2026-11-13; DECISIONS "Fuse box rev 8", R196): the part drawings
ST185-FB-101 / -102 / -103 / -105 / -106 / -107 / -109 and the assemblies ST185-FB-100P / -100L / -100B, from the rev 8 STEPs
(cad/fusebox/rev8, models folder st185_fusebox_1101 revC). Part specs: the specs_1019 chain (notes, tolerance block); assemblies:
aspecs.py (MAP, rev 8 parts lists) with the label and step sheets of aspecs_1019 (fb_power) / aspecs_1018 (fb_logic, fb_br). Rev letter = the newest model row of <pn>.REVLOG.md (cad/fusebox/rev7, R152).
Run in WSL with handbuilt-cad's .venv from the repo root; the work dir holds copies of the model STEPs and the parts lists:

    W=<work dir>; R=<repo>/cad
    mkdir -p $W/src/st185_fusebox_rev8 $W/src/csv
    cp $R/fusebox/rev8/*.step $W/src/st185_fusebox_rev8/; cp $R/fusebox/rev8/fusebox-parts-*.csv $W/src/csv/
    ST185_WORK=$W ~/.venvs/handbuilt-cad/bin/python cad/drawings/run_fb_rev8.py [<key> | asm:<key>] ...

Writes out/st185_fusebox_rev8/<PN>.pdf + <PN>.checks.json and previews/<PN>_shN.png.
Claude Code, 2026-11-13."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_TK = os.environ.get('HANDBUILT_CAD') or os.path.expanduser('~/projects/handbuilt-cad')
for _d in ('tools', 'tools/checks', 'tools/render', 'drawing'):
    sys.path.insert(0, os.path.join(_TK, _d))
sys.path.insert(0, HERE)
if os.environ.get('ST185_WORK'):
    os.chdir(os.environ['ST185_WORK'])
os.makedirs('previews', exist_ok=True)
import specs_1019  # noqa: E402
from specs_1017 import PARTS  # noqa: E402
import part  # noqa: E402
import part_sheets  # noqa: E402
import specs_inspect  # noqa: E402

JOB = 'st185_fusebox_rev8'
# Revision triangles (handbuilt-cad DRAWING-RULES 33 / CAD-RULES 18) came in after these drawings were first issued: every letter up to the
# one each drawing carried on 2026-12-15 is exempt; from the next letter on, <pn>.REVMARKS.json beside the rev log says what changed.
EXEMPT = {'ST185-FB-101': 'AA', 'ST185-FB-102': 'K', 'ST185-FB-103': 'J', 'ST185-FB-105': 'W', 'ST185-FB-106': 'K', 'ST185-FB-107': 'M',
          'ST185-FB-108': 'J', 'ST185-FB-109': 'K', 'ST185-FB-111': 'C', 'ST185-FB-112': 'C', 'ST185-FB-113': 'C', 'ST185-FB-114': 'B',
          'ST185-FB-115': 'E', 'ST185-FB-116': 'E', 'ST185-FB-117': 'D', 'ST185-FB-118': 'A',
          'ST185-FB-100P': 'AG', 'ST185-FB-100L': 'Z', 'ST185-FB-100B': 'S'}
# Every fuse box part drawing drawn from the rev 8 STEPs (Dan 2026-12-16: he reviews every drawing, the machined parts too).
KEYS = ['fb_power_base', 'fb_power_pan', 'fb_power_cover', 'fb_logic_base', 'fb_logic_pan', 'fb_logic_cover', 'fb_br_base', 'fb_br_cover',
        'fb_bar_br', 'fb_pad', 'fb_barneg', 'fb_barpos', 'fb_strip1', 'fb_strip2', 'fb_nut_holder']
sys.path.insert(0, os.path.dirname(HERE))
import check_drawings_current as CDC  # noqa: E402
REG = CDC.register()                   # the current rev of every drawing (cad/DRAWING-REVS.md): model letter or clerical X.0n


# Tolerance block (Dan 2026-12-16, card "ISO 2768 for mm, tiers for inch"): a metric sheet cites ISO 2768-1 general tolerances, class m for
# machined parts and assemblies, class c for printed PA12 (HP MJF holds about +-0.3 mm); no surface finish line (MJF PA12 is rougher than
# Ra 3.2 as printed). Dan 2026-12-17 (card "Print the ISO 2768-c size-range rows?" -> yes): the block also prints the class's rows, so the
# reader needs no copy of the standard: linear sizes, angles (by the shorter leg) and external radii / chamfer heights, mm.
# Values: ISO 2768-1:1989 tables 1-3 (classes m and c). Until the HB CAD template does this itself (handoff given), every fuse box
# drawing gets it here.
ISO2768 = {
    'm': dict(lin=('0.5-3 \u00b10.1', '>3-6 \u00b10.1', '>6-30 \u00b10.2', '>30-120 \u00b10.3', '>120-400 \u00b10.5', '>400-1000 \u00b10.8'),
              ang=("\u226410 \u00b11\u00b0", ">10-50 \u00b130'", ">50-120 \u00b120'", ">120-400 \u00b110'", ">400 \u00b15'"),
              rad=('0.5-3 \u00b10.2', '>3-6 \u00b10.5', '>6 \u00b11.0')),
    'c': dict(lin=('0.5-3 \u00b10.2', '>3-6 \u00b10.3', '>6-30 \u00b10.5', '>30-120 \u00b10.8', '>120-400 \u00b11.2', '>400-1000 \u00b12.0'),
              ang=("\u226410 \u00b11\u00b030'", ">10-50 \u00b11\u00b0", ">50-120 \u00b130'", ">120-400 \u00b115'", ">400 \u00b110'"),
              rad=('0.5-3 \u00b10.4', '>3-6 \u00b11.0', '>6 \u00b12.0')),
}


def iso_tol(process):
    cls = 'c' if process == 'printed' else 'm'
    t = ISO2768[cls]
    return '\n'.join([
        'DIMENSIONS ARE IN MILLIMETERS',
        'GENERAL TOLERANCES ISO 2768-%s:' % cls,
        '  ' + '  '.join(t['lin'][:3]),
        '  ' + '  '.join(t['lin'][3:]),
        'ANGLES: ' + '  '.join(t['ang'][:3]),
        '  ' + '  '.join(t['ang'][3:]),
        'RADII, CHAMFERS: ' + '  '.join(t['rad']),
        'INTERPRET PER ASME Y14.5-2018'])


def finish(p):
    """Rev from the register (a drawing-only change is a clerical X.0n, R147 - R152), metric sheet (the engine prints inches unless told,
    DRAWING-RULES 43), triangles for new letters only, and the title block SOURCE = the model file name only (Dan 2026-12-16)."""
    p['rev'] = REG.get(p['pn'], p.get('rev'))
    p.setdefault('rev_marks_exempt_through', EXEMPT.get(p['pn']))
    p['units'] = 'mm'
    p['tol'] = iso_tol(p.get('process'))
    p.setdefault('project', PARTS['fb_power_base']['project'])
    p.setdefault('company', PARTS['fb_power_base']['company'])
    p['source'] = os.path.basename(str(p.get('source', '')).replace('\\', '/').split(' ')[0]) or os.path.basename(p['file'])


for k in KEYS:
    p = PARTS[k]
    f = os.path.basename(p['file'])
    p['job'], p['file'] = JOB, 'src/%s/%s' % (JOB, f)
    p['source'] = f
    finish(p)
    specs_inspect.apply(k, p)       # inspection dimensions and extra sheets (Dan 2026-12-17)
keys = sys.argv[1:] or (KEYS + ['fb117', 'asm:fb_cstrap', 'asm:fb_power', 'asm:fb_logic', 'asm:fb_br'])
os.makedirs('out/' + JOB, exist_ok=True)
for k in keys:
    if k.startswith('asm:'):
        import aspecs_1018
        import aspecs_1019
        import asm
        sp = (aspecs_1019.ASM if k[4:] in ('fb_power', 'fb_cstrap') else aspecs_1018.ASM)[k[4:]]()    # the live specs: aspecs.py + the 1018 / 1019 sheets
        finish(sp)
        r = asm.make_assembly(sp, 'out/%s/%s.pdf' % (JOB, sp['pn']), 'previews/%s' % sp['pn'])
        print('OK', k, sp['pn'], sp.get('rev'), 'checks ok' if r['ok'] else 'CHECKS FAIL', flush=True)
        continue
    if k == 'fb117':        # the C-strap part drawing (formed + flat blank), from the rev 8 strap: the one in the FB-119 assembly
        os.environ['FB117_STRAP_STEP'] = os.path.abspath('src/%s/Power_Strap_Out_CuC110_15x3_C.step' % JOB)
        import run_fb117
        mdl, _stg = run_fb117.model_steps()
        sp = run_fb117.spec(mdl)
        finish(sp)
        part.make_part(sp, 'out/%s/%s.pdf' % (JOB, sp['pn']), None, 'previews/%s' % sp['pn'])
        print('OK', k, sp['pn'], sp['rev'], 'checks ok' if sp['_checks']['ok'] else 'CHECKS FAIL', flush=True)
        continue
    sp = PARTS[k]
    pdf = 'out/%s/%s.pdf' % (JOB, sp['pn'])
    part_sheets.make_part_sheets(sp, pdf, 'previews/%s' % sp['pn'])
    print('OK', k, sp['pn'], sp['rev'], 'checks ok' if sp['_checks']['ok'] else 'CHECKS FAIL', flush=True)
