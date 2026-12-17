# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-17 -- project thread kqa41q (fork .tbh: landscape sheets; shared-part stubs in fork PR 1; car outline under the layout, L2 a); fuse box thread vu5lpi (FB-103 rev K inspection drawing; Dan's 2026-12-17 drawing rules: redline copy, triangles beside changed features, inspection dims on part drawings; FB-101 AB.02 pilot on 2 sheets; FB-101/102 approvals withdrawn); project thread 6g157r (fork .tbh: harness.design parts; CAN flying leads one per wire, Dan 2026-12-17)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box: inspection-style drawings (Dan approved the FB-101 AB.02 style 2026-12-17: 2 sheets, inspection dims + location table, triangles beside the changed callouts, redline by cad/drawings/redline.py). FB-102 M.02 and FB-103 K wait for Dan's cards (FB-103 K: the rear GND cable notch change of K7 a had no letter; found by a B-rep diff with models revC, since the volume check missed it); then 105-118, 119 and 100P/100L/100B get the same treatment via cad/drawings/specs_inspect.py, one card each, in order (log: project folder fusebox-review/APPROVALS.md). After all approvals, file rev 8 as models folder st185_fusebox_1101\revF (needs his yes; latest + 2 would retire revC). Left: the M3 insert STEP (McMaster 94459A140, Dan downloads it on the work PC), envelope BattRelay coil plug 282080-1. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc finds it by lineage id) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners lives in the sr-drawing-pack repo (SRFastener folder, K6; sr_hardware finds it on DANSPC and the work PC). Fusion runs on the work PC again (Dan 2026-12-15, "switch back to my work pc"; built-in MCP on 127.0.0.1:27182 via Desktop Commander). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork .tbh (K1 a; committed, Dan 2026-12-16): docs/harness/tbh/ST185-harness-set.tbh is an extra check only; after a master / layout tree / build_drawings change, rebuild it with docs/harness/tools/gen_tbh.py in its own PR (no gate runs it; daily watch in project thread kqa41q). harness.design stays B6. Sheets landscape (2026-12-17); shared-part stubs need fork PR 1 (Dan merges); car outline under the layout drawn in car mm (L2 a, draw_car_outline.py; shows once fork PR 1 is merged).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: Fork .tbh car outline under the layout (L2 a, 2026-12-17), Drawing rules 2026-12-17 (inspection dims, triangles beside changes, redline copy), Fork .tbh drawings: landscape sheets, every wire on a shared part (2026-12-17), Fork .tbh uses the harness.design parts (2026-12-17), K9 a (ISO 2768 tolerance block on metric sheets), C-strap subassembly FB-119, Fork .tbh committed (2026-12-16), K8 a (NEG bar M8 hex nut + split washer), K7 a (one shared GND stud lug), K6 (SR Fasteners in sr-drawing-pack), K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K9
