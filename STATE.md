# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: a0490839
Updated: 2026-12-07 -- thread session_014aA8s2 (cad/f9-fusebox-sr copied onto main per G6 a; H1-H3 clash re-IDed H5-H7)

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the fuse box closeout is the live work, in Dan's order: cross-check -> finalize models -> drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box rebuild, TASK step 2 on a fresh branch from main: Nord-Lock NL5ss-254 pair under each AMI ear screw (H6; own linked part, check M5 x 10 engagement). Then the full rebuild in desktop Fusion on the work account (F1 a met 2026-12-01): LID_TEXT (E3 a), SR Fasteners for every fastener (step 1 code is in, untested until the rebuild: report["sr"]), bought parts as linked files (G3 a), parts lists from the model BOM (G8 a); export STEP (+ .f3d) to OneDrive, regenerate drawings. Step list: TASK.md in the DANSPC cad/f9-fusebox-sr worktree.
- [OPEN] Fuse box working model = work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 v1 (bought-part files in its Parts folder; build_fusion.open_doc still looks in Default Project: fix in the rewrite) (lineage urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ). SR Fasteners clone C:\projects\active\sr-fastener. C-strap 7.1 edge accepted (F8 a).
- [OPEN] H2 (NEEDS-DAN): splice-end parts in the generated wire lists.
- [WAIT] Sanitation sweep 14 only after the other chat is up to speed (Dan B9, 2026-11-20).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; every CAD model: rebuild only with its original method, see repo cad/README.md "Where created" (handbuilt-cad rule 28)
- Latest_ADR: G8 a, H6, H7 b, H3 a, H1 a; F1 a met (2026-12-01)
- Last_Cleanup: 2026-12-08 @ 9df79fa (docs cleanup pass, Dan B4 a)
- Kept_Branches: none
- Question_Counter: H9
