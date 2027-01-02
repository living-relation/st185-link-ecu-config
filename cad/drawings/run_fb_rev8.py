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
sys.argv[0] = os.path.abspath(__file__)   # the template finds the repo's handbuilt-cad.toml from the script's folder, also after the chdir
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
          'ST185-FB-108': 'J', 'ST185-FB-109': 'M', 'ST185-FB-111': 'C', 'ST185-FB-112': 'C', 'ST185-FB-113': 'C', 'ST185-FB-114': 'B',
          'ST185-FB-115': 'E', 'ST185-FB-116': 'E', 'ST185-FB-117': 'D', 'ST185-FB-118': 'A',
          'ST185-FB-100P': 'AG', 'ST185-FB-100L': 'Z', 'ST185-FB-100B': 'S'}
# Every fuse box part drawing drawn from the rev 8 STEPs (Dan 2026-12-16: he reviews every drawing, the machined parts too).
KEYS = ['fb_power_base', 'fb_power_pan', 'fb_power_cover', 'fb_logic_base', 'fb_logic_pan', 'fb_logic_cover', 'fb_br_base', 'fb_br_cover',
        'fb_bar_br', 'fb_pad', 'fb_barneg', 'fb_barpos', 'fb_strip1', 'fb_strip2', 'fb_nut_holder']
sys.path.insert(0, os.path.dirname(HERE))
import check_drawings_current as CDC  # noqa: E402
# Company row (N4 a; handbuilt-cad 0113, DRAWING-RULES 43): the repo-root handbuilt-cad.toml marks this repo as Dan's personal project, so
# the template never prints a PC's company logo here; the name it prints for a personal project comes from the PC, so it is set here.
os.environ.setdefault('DRAWING_PERSONAL_COMPANY', 'DAN GRIPPIN')
REG = CDC.register()                   # the current rev of every drawing (cad/DRAWING-REVS.md): model letter or clerical X.0n


# Tolerance block (Dan 2026-12-22, card O2, replaces K9 a's printed ISO 2768 rows): every fuse box drawing prints the handbuilt-cad
# template's one simple block for its process (DRAWING-RULES 58: TOLERANCES, X.X / X.XX rows, ANGLES, the ASME line). No block is
# typed here: finish() drops any 'tol' a spec carries, so the engine fills it from the sheet's units and the part's process.
# Two exceptions, each a block Dan gave himself for that one drawing (DECISIONS): ST185-FB-117 (O9 a, 2026-12-28; put back below) and
# ST185-FB-118 (U1 a, 2026-12-28; specs_inspect._fb118 sets it after finish()).


def finish(p):
    """Rev from the register (a drawing-only change is a clerical X.0n, R147 - R152), metric sheet (the engine prints inches unless told,
    DRAWING-RULES 43), triangles for new letters only, and the title block SOURCE = the model file name only (Dan 2026-12-16)."""
    p['rev'] = REG.get(p['pn'], p.get('rev'))
    p.setdefault('rev_marks_exempt_through', EXEMPT.get(p['pn']))
    p['units'] = 'mm'
    p.pop('tol', None)                 # the template's block, by units and process (Dan 2026-12-22)
    p.setdefault('project', PARTS['fb_power_base']['project'])
    p.setdefault('company', PARTS['fb_power_base']['company'])
    p['source'] = os.path.basename(str(p.get('source', '')).replace('\\', '/').split(' ')[0]) or os.path.basename(p['file'])


def how_made(items):
    """An assembly's tolerance block is never tighter than a part in it (drawing template rule 58e): every row of a part made for this car
    says how it is made ('process'), and carries the part's own block ('tol') where Dan gave it one (ST185-FB-117 and -118). Nothing is
    typed here. Copper parts: the process their own set-up names. Printed parts: MJF, from the fuse box's part info (part_info.PRINTED_MAT,
    rule cad-part-info; Dan: "Enclosure is mjf nylon"); some set-ups still say only 'printed'. A made part nobody gave a process stays
    without one, and the template's check holds it open. Fasteners and bought parts get nothing. Call it after the assembly is built:
    run_fb117 puts the shared spec module on rev 8 when it loads.
    The C-strap assembly's row in the POWER box: the template has a sub-assembly's row name every process in it, which would count
    FB-117 and FB-118 by their process and not by Dan's own blocks. So that row also carries the block its own drawing ST185-FB-119
    prints (read from that drawing's check report), which is what the C-strap assembly has to hold."""
    import json
    import run_fb117
    sys.path.insert(0, os.path.join(CDC.CAD, 'fusebox', 'src'))
    import part_info
    made = {PARTS[k]['pn']: {f: PARTS[k].get(f) for f in ('process', 'tol')} for k in KEYS}
    made['ST185-FB-117'] = dict(process=run_fb117.PROCESS, tol=run_fb117.TOL)
    for name in part_info.FAB:
        i = part_info.info(name)
        if i['kind'] == 'printed':
            assert 'Multi Jet Fusion' in i['material'], i
            made[i['pn']]['process'] = 'mjf'
    if any(it['pn'] == 'ST185-FB-119' for it in items):
        with open(os.path.join(CDC.CAD, 'fusebox', 'rev7', 'drawings', 'ST185-FB-119.checks.json'), encoding='utf-8') as f:
            made['ST185-FB-119'] = dict(process=[made['ST185-FB-117']['process'], made['ST185-FB-118']['process']], tol=json.load(f)['tol_block'])
    for it in items:
        pns = it['pn'].split('/')           # 'ST185-FB-115/-116' is one row for both bus strips
        pns = [pns[0]] + [pns[0][:-len(x)] + x for x in pns[1:]]
        for p in (made[n] for n in pns if n in made):
            for f in ('process', 'tol'):
                if p.get(f):
                    assert it.get(f, p[f]) == p[f], '%s: its parts differ in %s' % (it['pn'], f)
                    it[f] = p[f]
        if it['pn'].startswith('ST185-'):
            print('how made: item %s %s: %s%s' % (it['item'], it['pn'], it.get('process'), ', own block' if it.get('tol') else ''))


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
        how_made(sp['items'])
        r = asm.make_assembly(sp, 'out/%s/%s.pdf' % (JOB, sp['pn']), 'previews/%s' % sp['pn'])
        print('OK', k, sp['pn'], sp.get('rev'), 'checks ok' if r['ok'] else 'CHECKS FAIL', flush=True)
        continue
    if k == 'fb117':        # the C-strap part drawing (formed + flat blank), from the rev 8 strap: the one in the FB-119 assembly
        os.environ['FB117_STRAP_STEP'] = os.path.abspath('src/%s/Power_Strap_Out_CuC110_15x2_C.step' % JOB)
        import run_fb117
        mdl, _stg = run_fb117.model_steps()
        sp = run_fb117.spec(mdl)
        tol = sp['tol']
        finish(sp)
        sp['tol'] = tol         # an exception to finish(): Dan's own block for this drawing (O9 a, 2026-12-28, DECISIONS)
        part.make_part(sp, 'out/%s/%s.pdf' % (JOB, sp['pn']), None, 'previews/%s' % sp['pn'])
        print('OK', k, sp['pn'], sp['rev'], 'checks ok' if sp['_checks']['ok'] else 'CHECKS FAIL', flush=True)
        continue
    sp = PARTS[k]
    pdf = 'out/%s/%s.pdf' % (JOB, sp['pn'])
    part_sheets.make_part_sheets(sp, pdf, 'previews/%s' % sp['pn'])
    print('OK', k, sp['pn'], sp['rev'], 'checks ok' if sp['_checks']['ok'] else 'CHECKS FAIL', flush=True)
