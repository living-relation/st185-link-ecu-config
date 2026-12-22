"""Run every repo gate in one go.  Non-zero exit if anything is wrong.

    python tools/check_all.py

Every gate runs read-only (--check mode): it rebuilds in memory and fails if a committed file is stale, but never
writes, so the tree is untouched and CI can trust it.

  tools/check_locks.py                     the originals are locked (Dan 2026-12-22): a change needs his words in VERIFIED.lock
  docs/harness/tools/check_wiring.py       the ONE wiring check (DECISIONS R221): the master wire list, sot/channels.csv
                                           (ECU settings), the IO table, the route drawings
  docs/harness/tools/build_drawings.py     layout tree, lengths, wire lists and the DRB102 map are current against the master
  docs/harness/tools/build_bundle_map.py   the whole-car bundle map page (docs/harness/BUNDLE-MAP.html) is current
  docs/harness/tools/check_corridors.py    B8 wireway corridors: every placement-editor main trunk stays inside them
  docs/sourcing/build_project_bom.py       the ONE project BOM / shopping list is current
  cad/fusebox/src/parts_lists.py           R82: every fuse box part is real and buyable
  cad/fusebox/src/check_clearance.py       Dan's 3 mm rule: no two live fuse box parts closer than 3 mm
  cad/fusebox/src/check_terminal_holes.py  Dan's J2 = B (R94): crimp-sized terminal holes, walls >= 2 mm
  cad/fusebox/src/check_printed_solid.py   R101: every printed part one solid
  cad/fusebox/src/part_info.py             rule 27: every printed / copper part has its part number, description and material
  cad/check_drawings_current.py            R183: every drawing matches its model
  cad/check_drawing_rules.py               R184-R196: balloons, tangent edges, banned notes
  tools/check_doc_claims.py                R211: no stale documents
  docs/harness/tools/trace_circuits.py     the circuit tracer (row 117): the page docs/harness/CIRCUIT-TRACE.html is current and
                                           no finding is open. HARD: it blocks merges (Dan A75 a). An override is one
                                           trace_rules.json "exceptions" entry per violation, its src naming Dan's question ID
                                           and date; the tracer fails a stale one or one covering more than one finding (EX)

Soft (warns, never fails):
  docs/harness/tools/tbh_data.py           the .tbh's own copies against the originals, and its one difference log

After a wiring change (each file below is locked: .claude/rules/locked-originals.md first): edit docs/harness/MASTER-wirelist.csv, then
    python docs/harness/tools/check_wiring.py
    python docs/harness/tools/build_drawings.py <set>
    python docs/harness/tools/build_bundle_map.py
    python docs/sourcing/build_project_bom.py
and commit the results with the list.
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARD = [["tools/check_locks.py"],
        ["docs/harness/tools/check_wiring.py"],
        ["docs/harness/tools/build_drawings.py", "--check"],
        ["docs/harness/tools/build_bundle_map.py", "--check"],
        ["docs/harness/tools/check_corridors.py"],
        ["docs/sourcing/build_project_bom.py", "--check"],
        ["cad/fusebox/src/parts_lists.py", "--check"],
        ["cad/fusebox/src/check_clearance.py"],
        ["cad/fusebox/src/check_terminal_holes.py"],
        ["cad/fusebox/src/check_printed_solid.py"],
        ["cad/fusebox/src/part_info.py"],
        ["cad/check_drawings_current.py"],
        ["cad/check_drawing_rules.py"],
        ["tools/check_doc_claims.py"],
        ["docs/harness/tools/trace_circuits.py", "--check"]]
SOFT = [["docs/harness/tools/tbh_data.py"]]      # Dan 2026-12-22: a .tbh difference is a warning, never a failure


def run(cmd):
    print("=" * 70)
    print(" ".join(cmd))
    print("=" * 70)
    sys.stdout.flush()
    r = subprocess.run([sys.executable, os.path.join(REPO, cmd[0])] + cmd[1:], cwd=REPO)
    print()
    return r.returncode


fails = [c[0] for c in HARD if run(c)]
for c in SOFT:
    if run(c):
        print("WARN (soft, never fails): %s did not finish" % c[0])
if fails:
    print("FAILED: " + ", ".join(fails))
    sys.exit(1)
print("all checks passed")
