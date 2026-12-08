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
- [NEXT] Fuse box rebuild, TASK step 2: Nord-Lock NL5ss-254 pair under each AMI ear screw as its own linked part (H6; maker STEP fetched 2026-12-08 per J4 a, T 2.2 confirmed, cad/vendor/INDEX.md), ear screw M5 x 12 seated on the pair (J3 a). Then the full rebuild in desktop Fusion on the work account (F1 a met 2026-12-01): LID_TEXT (E3 a), SR Fasteners for every fastener (step 1 code is in; every queued seat checked against the work-hub v1 model on the work PC 2026-12-08, the 14 R122 cover screws added; heat-set inserts are not in SR Fasteners: report["inserts_pending"] for the linked part, step 3), bought parts as linked files (G3 a), parts lists from the model BOM (G8 a); export STEP (+ .f3d) to OneDrive, regenerate drawings. Step list: TASK.md in the DANSPC cad/f9-fusebox-sr worktree.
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
