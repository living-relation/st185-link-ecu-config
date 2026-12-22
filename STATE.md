# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: claude/integration
Last_Verified_SHA: c6132191
Updated: 2026-12-22 -- Claude, thread "Lock original harness files"

## Current Goal
- Objective: G1 wiring sorted to build. Harness files are complete (Dan 2026-11-21); the live work is the fuse box closeout in Dan's order (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box drawings, one approval card each: FB-101 to FB-113 are approved (N9, O1); FB-114 B.04 is drawn (2 sheets) and goes to Dan on card O2; then FB-115 to FB-119, 100P, 100L, 100B (.claude/rules/cad-part-drawings.md).
- [NEXT] Side work, .tbh only: the originals are locked (.claude/rules/locked-originals.md) and the .tbh builds from its own copies (docs/harness/tbh/README.md); merge Harness Designer PR 2, then the new installer and a dated .tbh copy to DansPC.

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; questions docs/NEEDS-DAN.md; approvals: project folder fusebox-review/APPROVALS.md; fuse box model: SparkleBots hub, ST185_fusebox_rev7
- Latest_ADR: Originals locked 2026-12-22; Integration mode 2026-12-22; H2 (2026-12-22)
- Last_Cleanup: 2026-12-22 @ ed9a1116
- Kept_Branches: claude/integration (never deleted)
- Question_Counter: O2
