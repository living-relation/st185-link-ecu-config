# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-08 -- thread session_014aA8s4 (fuse box SR map checked on the work-hub model; PR 728 merged per H5 a)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box rebuild, TASK step 3: bought parts as linked files (G3 a; the Nord-Lock pair is now placed from Nord-Lock's STEP and the M5 x 12 ear screw seats on it: step 2 code in, fit checked on the work-hub model 2026-12-08, bore edge z 57.48, 0.78 to the strap, 13.0 to the cover). Then the full rebuild in desktop Fusion on the work account (F1 a met 2026-12-01): LID_TEXT (E3 a), SR Fasteners for every fastener (heat-set inserts are not in SR Fasteners: report["inserts_pending"] for the linked part), parts lists from the model BOM (G8 a); export STEP (+ .f3d) to OneDrive, regenerate drawings. Step list: TASK.md in the DANSPC cad/f9-fusebox-sr worktree.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc still looks in Default Project: fix in the rewrite) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners clone C:\projects\active\sr-fastener (DANSPC), C:\Users\Administrator\Projects\active\sr-fastener (work PC; sr_hardware finds either). Work PC Fusion (work account) is driven through Fusion's built-in MCP server on 127.0.0.1:27182/mcp (fusion_mcp_execute script). C-strap 7.1 edge accepted (F8 a).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: J4 a, J3 a, H9 a, G8 a, H6, H7 b; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: J4
