# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-21 -- fuse box thread vu5lpi (FB-101 AB.03, FB-102 M.03, FB-103 K.01 approved by Dan; FB-105 W.02 on 5 sheets, auto-approved on delivery; FB-106 M on 4 sheets (model rev: two wire exit notches moved 1.0 in the 2026-12-15 rebuild, found by the B-rep check against models revE), on Dan's card; the handbuilt-cad engine now draws multi-sheet part drawings itself); project thread kqa41q (fork .tbh); project thread 6g157r (fork .tbh parts); project thread 5nxh1o (whole-car harness validation answers M1-M8 and their 7 harness.design revisions, 2026-12-19; M9 a 2026-12-21)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box: inspection-style drawings per Dan's 2026-12-17 reviews (sheet 1 = display sheet: standard views + trimetric at 1:2, overall sizes; detailed views on later sheets; ordinates from each view's bottom-left with named lines, hole tables for patterns, dims on the nearest side, a view repeats only for a section / detail or for room; redline copy + updated PDF per drawing). Approved: FB-101 AB.03, FB-102 M.03, FB-103 K.01 (2026-12-18), FB-105 W.02 (auto-approved on delivery, Dan 2026-12-18). FB-106 M sent on a card. Next: FB-107 to 118, 119, then 100P / 100L / 100B the same way via cad/drawings/specs_inspect.py (the engine draws the extra sheets; part_sheets.py defers to it), one card each, in order (log: project folder fusebox-review/APPROVALS.md). After all approvals, file rev 8 as models folder st185_fusebox_1101\revF (needs his yes; latest + 2 would retire revC). Left: the M3 insert STEP (McMaster 94459A140, Dan downloads it on the work PC), envelope BattRelay coil plug 282080-1. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc finds it by lineage id) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners lives in the sr-drawing-pack repo (SRFastener folder, K6; sr_hardware finds it on DANSPC and the work PC). Fusion runs on the work PC again (Dan 2026-12-15, "switch back to my work pc"; built-in MCP on 127.0.0.1:27182 via Desktop Commander). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork .tbh (K1 a; committed, Dan 2026-12-16): docs/harness/tbh/ST185-harness-set.tbh is an extra check only; after a master / layout tree / build_drawings change, rebuild it with docs/harness/tools/gen_tbh.py in its own PR (no gate runs it; daily watch in project thread kqa41q). harness.design stays B6. Sheets landscape (2026-12-17); shared-part stubs need fork PR 1 (Dan merges); car outline under the layout drawn in car mm (L2 a, draw_car_outline.py; shows once fork PR 1 is merged).
- [OPEN] Validation answers M1-M8 (DECISIONS 2026-12-19) are in the master, 7 new harness.design revisions (README "Current harness.design files") and the fork .tbh; M9 a (2026-12-21) keeps the VSS ground on ECU sensor ground; the old revisions wait for Dan's yes to delete (BACKLOG 2026-12-19, project thread 5nxh1o).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: M9 a (VSS ground on ECU sensor ground, 2026-12-21), Whole-car harness validation answers (Dan M1-M8, 2026-12-19), Fork .tbh car outline under the layout (L2 a, 2026-12-17), Drawing rules 2026-12-17 (inspection dims, triangles beside changes, redline copy), Fork .tbh drawings: landscape sheets, every wire on a shared part (2026-12-17), Fork .tbh uses the harness.design parts (2026-12-17), K9 a (ISO 2768 tolerance block on metric sheets), C-strap subassembly FB-119, Fork .tbh committed (2026-12-16), K8 a (NEG bar M8 hex nut + split washer), K7 a (one shared GND stud lug), K6 (SR Fasteners in sr-drawing-pack), K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K9
