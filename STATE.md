# STATE (max 30 lines, overwrite only)
Repo: st185-link-ecu-config
Branch: claude/integration
Last_Verified_SHA: 420317e2
Updated: 2027-01-02 -- Claude, fuse box drawings thread

## Current Goal
- Objective: F1 in GOAL.md (backlog G1), wiring sorted to build. Harness files are complete (Dan 2026-11-21); the live work is the fuse box closeout in Dan's order (DECISIONS "Fuse box closeout order").
- Spec_Ref: docs/harness/redesign/SPEC.md#milestones-and-done-criteria

## Active Blocker
- Status: NONE
- Detail: none

## Next Single Step
- [NEXT] Fuse box: FB-119 D, FB-100B V, FB-100L AC drawn and ready: approvals U4, U8, U9 asked. FB-100P AM waits for a template fix (rev triangle), then U5. FB-101 AE waits for V6. Then models revF after all approvals plus Dan's yes.
- [NEXT] Side work, .tbh only: factory wires added at every factory splice point (148 wires, 2026-12-28); waits on Dan's look at it and on the shield review. Difference log: 54 open (2 new: the factory lists). Copy for DansPC not sent yet (PC calls few). Daily watch reports new differences only.

## Pointers
- Branch_States: generated
- Backlog: BACKLOG.md; questions docs/NEEDS-DAN.md; approvals: project folder fusebox-review/APPROVALS.md; fuse box model: SparkleBots hub, ST185_fusebox_rev7
- Latest_ADR: factory wires in the .tbh (2026-12-28); V7 a (2027-01-02); assembly hold lifted (2027-01-02)
- Last_Cleanup: 2026-12-27 @ c3f583a
- Kept_Branches: claude/integration (never deleted)
- Question_Counter: T2
