# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: claude/integration
Last_Verified_SHA: c6132191
Updated: 2026-12-23 -- Claude, thread "Lock original harness files"

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the live work is the fuse box closeout in Dan's order (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box drawings, one approval card each: FB-101 to FB-113 are approved (N9, O1); FB-114 B.05 (the template's simple tolerance block, Dan O2) goes to Dan on card O3; then FB-115 to FB-119, 100P, 100L, 100B (.claude/rules/cad-part-drawings.md).
- [NEXT] Side work, .tbh only: originals locked (.claude/rules/locked-originals.md); .tbh builds from its own copies. Shield fix merged in Harness Designer, 2026-12-22 installer and dated .tbh on DansPC; waits on Dan's review; daily watch reports new differences only.

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; questions docs/NEEDS-DAN.md; approvals: project folder fusebox-review/APPROVALS.md; fuse box model: SparkleBots hub, ST185_fusebox_rev7
- Latest_ADR: Originals locked 2026-12-22; Integration mode 2026-12-22; H2 (2026-12-22)
- Last_Cleanup: 2026-12-22 @ ed9a1116
- Kept_Branches: claude/integration (never deleted)
- Question_Counter: P2
