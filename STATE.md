# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-15 -- fuse box thread vu5lpi (K4 a / K5 a: lug sizes from the data sheet, Klauke + TE rings linked; Fusion now on Dan's home PC)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box rebuild, TASK step 3 (G3 a linked parts): Nord-Lock pair, TE F7 relays, HCR150, AMI / ATM fuses, EFC limiters, Klauke lugs (1R6 / 2R5 / 3R5 / 6R8) and TE PIDG rings (LOGIC jumpers 53941-1 / 320554, POWER STR + EFI 36161) link on rev 8; Klauke / TE frames checked in Fusion 2026-12-15 (linked_parts.KLAUKE / TE_RING); K4 a lug sizes in spec.py. Left in step 3: the NEG-bar GND stud ring stack (2 x Panduit PV10-56R, no STEP yet, + TE 320572), crimped terminals, the M3 insert after Dan's McMaster download (INDEX "Dan to download" 9). Then steps 4-7: part numbers / materials and open_doc (ST185 Fuse Box folder), the full rebuild (LID_TEXT E3 a; watch the clearance checks on the longer lugs, K4 a), parts lists from the model BOM (G8 a), STEP (+ .f3d) export, drawings. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc still looks in Default Project: fix in the rewrite) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners clone C:\projects\active\sr-fastener (DANSPC), C:\Users\Administrator\Projects\active\sr-fastener (work PC; sr_hardware finds either). Fusion runs on Dan's home PC (DansPC, Dan 2026-12-15: "switch to my home pc"; signed in to the SparkleBots hub), driven through its Autodesk Fusion MCP (fusion_mcp_execute script); the fusion-desktop lock there via handbuilt-cad app-lock.ps1 from Fusion's Python. DansPC has no sr-fastener clone yet (needed for the rebuild). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork pilot (K1 a): Dan reviews ST185-whole-car.tbh from docs/harness/tools/gen_tbh.py (switch, adjust or drop; harness.design stays B6 until then).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: K4 a / K5 a (lug sizes, plain 3R5), K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K5
