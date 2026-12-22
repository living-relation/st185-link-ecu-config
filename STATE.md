# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: main
Last_Verified_SHA: d5a5db84
Updated: 2026-12-22 -- Claude, fuse box drawings thread

## Current Goal
- Objective: G1 wiring sorted to build. The harness files are complete (Dan 2026-11-21); the live work is the fuse box closeout, in Dan's order: cross-check, finalize models, drawings and build material (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box drawings (.claude/rules/cad-part-drawings.md, cad/drawings/specs_inspect.py), one approval card each: FB-112 C.04 is on card N8. The renamed set (features named by the part's own shape, Dan 2026-12-22: FB-101 AB.05, 102 M.05, 103 K.03, 105 W.04, 106 M.02, 107 N.01, 108 J.05, 109 M.01, 111 C.05, 112 C.05) is merged and goes to Dan on one card after N8; then FB-113 to FB-119, 100P, 100L, 100B. FB-101 to FB-111 are approved (N2, N3, N5 to N7; there is no FB-104 or FB-110).
- [NEXT] Fork .tbh (thread "Improve .tbh harness drawings"): Dan's three fixes of 2026-12-22 done in the repo; waiting on Dan: fork PR 2 merge (shields with their cable), then a new installer; L5 card (six front-end parts past the car front).

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md (2026-12-22 lines: models folder revF, M3 insert STEP); open question H2 in docs/NEEDS-DAN.md; approval log: project folder fusebox-review/APPROVALS.md; fuse box model: work hub SparkleBots > Dan > Personal > ST185 Fuse Box, ST185_fusebox_rev7 (build_fusion.open_doc finds it), Fusion on the work PC; rebuild a CAD model only by its original method (cad/README.md "Where created")
- Latest_ADR: Template refresh 2026-12-22; M9 a (2026-12-21); hole tables carry a SIZE column (2026-12-19)
- Last_Cleanup: 2026-12-22 @ ed9a1116
- Kept_Branches: none
- Question_Counter: N8
