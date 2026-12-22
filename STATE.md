# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-22 -- fuse box thread vu5lpi (FB-111 C.04 on card N7; FB-109 M approved (N6): model rev found by the B-rep check vs revE (K-FP lid label, wire notches 0.75 deeper for the Klauke 1R6 lug), 6 sheets; FB-108 J.04 approved (N5), N4 a company row; FB-106 M approved 2026-12-19; FB-107 N on 5 sheets (model rev: engraved SPARE label, found by the B-rep check against models revE); hole tables carry a SIZE column (Dan 2026-12-19), put back into FB-101 AB.04 / 102 M.04 / 103 K.02 / 105 W.03 / 106 M.01 (Dan "fix all six", 2026-12-21); redline only for proposals, Dan gets the new PDF only); project thread kqa41q (fork .tbh); project thread 6g157r (fork .tbh parts); project thread 5nxh1o (whole-car harness validation answers M1-M8 and their 7 harness.design revisions, 2026-12-19; M9 a 2026-12-21)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none (the work PC GitHub sign-in was restored by Dan 2026-12-21, N1)

## Next Single Step
- [NEXT] Fuse box: inspection-style drawings per Dan's 2026-12-17 reviews (sheet 1 = display sheet: standard views + trimetric at 1:2, overall sizes; detailed views on later sheets; ordinates from each view's bottom-left with named lines, hole tables for patterns, dims on the nearest side, a view repeats only for a section / detail or for room; hole tables with a SIZE column; only the new PDF per drawing, no redline (Dan 2026-12-19)). Approved: FB-101 AB.03, FB-102 M.03, FB-103 K.01, FB-105 W.02, FB-106 M; FB-107 N and the hole-table clerical revs FB-101 AB.04 / 102 M.04 / 103 K.02 / 105 W.03 / 106 M.01 go to Dan on cards (FB-107 alone, the five together). FB-107 N and the five hole-table revs approved 2026-12-21 (N2, N3). FB-108 J.04 approved 2026-12-22 (N5); title block company row DAN GRIPPIN (N4 a). FB-109 M (model rev: lid label K-FP, E3 a; wire notches 0.75 deeper, K4 a; 6 sheets) approved 2026-12-22 (N6). FB-111 C.04 (clerical, 2 sheets; B-rep unchanged vs revE; there is no FB-110) goes to Dan on card N7. Next: FB-112 to 118, 119, then 100P / 100L / 100B the same way via cad/drawings/specs_inspect.py (the engine draws the extra sheets; part_sheets.py defers to it), one card each, in order (log: project folder fusebox-review/APPROVALS.md). After all approvals, file rev 8 as models folder st185_fusebox_1101\revF (needs his yes; latest + 2 would retire revC). Left: the M3 insert STEP (McMaster 94459A140, Dan downloads it on the work PC), envelope BattRelay coil plug 282080-1. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc finds it by lineage id) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners lives in the sr-drawing-pack repo (SRFastener folder, K6; sr_hardware finds it on DANSPC and the work PC). Fusion runs on the work PC again (Dan 2026-12-15, "switch back to my work pc"; built-in MCP on 127.0.0.1:27182 via Desktop Commander). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork .tbh (K1 a; committed, Dan 2026-12-16): docs/harness/tbh/ST185-harness-set.tbh is an extra check only; after a master / layout tree / build_drawings change, rebuild it with docs/harness/tools/gen_tbh.py in its own PR (no gate runs it; daily watch in project thread kqa41q). harness.design stays B6. Sheets landscape (2026-12-17); shared-part stubs need fork PR 1 (Dan merges); car outline under the layout drawn in car mm (L2 a, draw_car_outline.py; shows once fork PR 1 is merged).
- [OPEN] Validation answers M1-M8 (DECISIONS 2026-12-19) are in the master, 7 new harness.design revisions (README "Current harness.design files") and the fork .tbh; M9 a (2026-12-21) keeps the VSS ground on ECU sensor ground; the old revisions wait for Dan's yes to delete (BACKLOG 2026-12-19, project thread 5nxh1o).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: Hole tables carry a SIZE column; redline only for proposals (Dan 2026-12-19), M9 a (VSS ground on ECU sensor ground, 2026-12-21), Whole-car harness validation answers (Dan M1-M8, 2026-12-19), Fork .tbh car outline under the layout (L2 a, 2026-12-17), Drawing rules 2026-12-17 (inspection dims, triangles beside changes, redline copy), Fork .tbh drawings: landscape sheets, every wire on a shared part (2026-12-17), Fork .tbh uses the harness.design parts (2026-12-17), K9 a (ISO 2768 tolerance block on metric sheets), C-strap subassembly FB-119, Fork .tbh committed (2026-12-16), K8 a (NEG bar M8 hex nut + split washer), K7 a (one shared GND stud lug), K6 (SR Fasteners in sr-drawing-pack), K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: N7
