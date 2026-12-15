# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-15 -- fuse box thread vu5lpi (step 4: part info, open_doc, SR bodies in the checks); harness thread 7i4ge8 (K7 a harness.design files)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box rebuild, TASK step 3 (G3 a linked parts): Nord-Lock pair, TE F7 relays, HCR150, AMI / ATM fuses, EFC limiters, Klauke lugs (1R6 / 2R5 / 3R5 / 6R8) and TE PIDG rings (LOGIC jumpers 53941-1 / 320554, POWER STR + EFI 36161) link on rev 8; micro relays (4 TE pns) link on rev 8 too; Klauke / TE / micro frames checked in Fusion 2026-12-15 (linked_parts.KLAUKE / TE_RING); K4 a lug sizes in spec.py. K7 a done (one Klauke 2R8 on the NEG bar GND stud for w66 + w_cabin_gnd, Klauke 2R8 STEP fetched; K-ON coil 85 ground is CabinPower w_k_on_85_cp to SP-CABIN-GND; harness.design files rebuilt 2026-12-15: AB-cabin 2 Rev J, CabinPower Rev H, Dash note; two-wire crimp fit: ask Klauke). Crimped TE terminals are coded as their own linked Parts designs per pn / gauge / wire OD (linked_parts.derived_file; first real run in the step 5 rebuild). Left in step 3: the M3 insert after Dan's McMaster download (INDEX "Dan to download" 9). Step 4 coded (part_info.py: part number, printed / machined description, real material attribute on every script-built part; open_doc by lineage id; the in-Fusion checks read the SR Fasteners parts by group). Then steps 5-7: the full rebuild (first real run of steps 3-4) (LID_TEXT E3 a; watch the clearance checks on the longer lugs, K4 a), parts lists from the model BOM (G8 a), STEP (+ .f3d) export, drawings. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc finds it by lineage id) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners lives in the sr-drawing-pack repo (SRFastener folder, K6; sr_hardware finds it on DANSPC and the work PC). Fusion runs on the work PC again (Dan 2026-12-15, "switch back to my work pc"; built-in MCP on 127.0.0.1:27182 via Desktop Commander). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork pilot (K1 a): Dan reviews ST185-whole-car.tbh from docs/harness/tools/gen_tbh.py (switch, adjust or drop; harness.design stays B6 until then).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: K7 a (one shared GND stud lug), K6 (SR Fasteners in sr-drawing-pack), K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K7
