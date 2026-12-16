# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-16 -- fuse box thread vu5lpi (rev 8 saved with K8 a; step 6 parts lists from the model BOM); harness thread 7i4ge8 (K7 a harness.design files)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box step 7: the rev 8 model is saved (work hub ST185_fusebox_rev7, 2026-12-16: K8 a NEG hex nuts + split washers, every check passed, bought parts carry part numbers, spare-seat terminals are fit checks only) and step 6 is in (G8 a: the three parts lists and PROJECT-BOM come from the model BOM, report['bom']). Left: the wall check for the changed POWER base / pan, then the drawings (FB-101 / -102 / -100P model letters; every assembly parts list from the model BOM, aspecs MAP re-keyed), AP242 STEP + .f3d to the models folder. Envelope left: BattRelay coil plug 282080-1. Step 3 left: the M3 insert (Dan's McMaster download). Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc finds it by lineage id) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners lives in the sr-drawing-pack repo (SRFastener folder, K6; sr_hardware finds it on DANSPC and the work PC). Fusion runs on the work PC again (Dan 2026-12-15, "switch back to my work pc"; built-in MCP on 127.0.0.1:27182 via Desktop Commander). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork pilot (K1 a): Dan reviews ST185-whole-car.tbh from docs/harness/tools/gen_tbh.py (switch, adjust or drop; harness.design stays B6 until then).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: K8 a (NEG bar M8 hex nut + split washer), K7 a (one shared GND stud lug), K6 (SR Fasteners in sr-drawing-pack), K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K8
