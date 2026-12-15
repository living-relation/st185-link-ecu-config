# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-15 -- fuse box thread vu5lpi (Klauke lugs linked on rev 8; K4 / K5 asked)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box rebuild, TASK step 3 (G3 a linked parts): Nord-Lock pair, TE F7 relays, HCR150, AMI / ATM fuses, EFC limiters and now the Klauke lugs (1R6 / 2R5 / 3R5 / 6R8, build_fusion.klauke() + lug_mat(), frames in linked_parts.KLAUKE) link on rev 8. The Klauke upload / placement test in Fusion is pending: work PC Fusion is waiting on Dan's Autodesk sign-in (2026-12-15). K4 (spec lug lengths vs Klauke's data sheet) and K5 (3R5 vs 3R5MS) wait on Dan. Next: TE PIDG rings (frames to read in Fusion: 36161 / 320572 hole at z 0, 53941-1 / 320554 at z -ring/2), crimped terminals, the M3 insert after Dan's McMaster download (INDEX "Dan to download" 9). Then steps 4-7: part numbers / materials and open_doc (ST185 Fuse Box folder), the full rebuild (LID_TEXT E3 a), parts lists from the model BOM (G8 a), STEP (+ .f3d) export, drawings. Step list: TASK.md in the DANSPC checkout.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc still looks in Default Project: fix in the rewrite) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners clone C:\projects\active\sr-fastener (DANSPC), C:\Users\Administrator\Projects\active\sr-fastener (work PC; sr_hardware finds either). Work PC Fusion (work account) is driven through Fusion's built-in MCP server on 127.0.0.1:27182/mcp (fusion_mcp_execute script). C-strap 7.1 edge accepted (F8 a).
- [OPEN] Fork pilot (K1 a): Dan reviews ST185-whole-car.tbh from docs/harness/tools/gen_tbh.py (switch, adjust or drop; harness.design stays B6 until then).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: K1 a / K2 a / K3 a (fork pilot), J6 a, J7 a, Template refresh 2026-12-14, J5 a, J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: K5
