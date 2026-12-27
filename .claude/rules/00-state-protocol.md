---
description: State protocol - the seven tags and when to run state-closeout (always on)
---
# State protocol (always on; workstation-core template, Dan A92 a; repo deltas per DECISIONS "State protocol rule refresh (2026-12-14)")

Live state lives in this repo (workstation decision D-2026-11-22): `STATE.md` (trunk, the coordinator's), `STATE-<slug>.md`
(one per branch, committed on that branch), `BACKLOG.md` and `archives/` at the repo root. The memory store
keeps notes only (preferences, machine facts, gotchas), never status. Run **state-closeout** at 80% context,
on a pivot, a blocker, a milestone and a PR. A handoff is `state-closeout handoff` (a paste block) plus the STATE file.

## The seven tags

Tag every live note with one of the seven tags, then move it to its home:

| Tag | Means | Goes to |
|---|---|---|
| `[DONE]` | finished and committed | dropped; git history is the record |
| `[NEXT]` | the one next action | stays in STATE under Next Single Step (1, at most 2) |
| `[TASK]` | later work on this branch | `TASK.md` at the worktree root (git-ignored) |
| `[ADR]` | why a choice was made | appended to `docs/harness/redesign/DECISIONS.md` (ID, Status, Context, Decision, Tests: <file or check> or No test: <why none can hold it>, Rejected, Supersedes, Reopen if) |
| `[RULE]` | how files must be made, named, ordered or checked | `.claude/rules/<domain>.md`, naming its enforcer; then `rules_sync.py` |
| `[SOT]` | raw values: numbers, pins, IDs, sizes, tolerances | the data file or SPEC, only after Dan's yes; until then a BACKLOG line marked `needs owner yes` |
| `[BKLG]` | out of scope now | appended to `BACKLOG.md` at the repo root with the date and where it came from |

Only `[NEXT]` may stay in a STATE file. STATE is 30 lines at most and is overwritten, never appended. Each line stays under 300 characters, Next Single Step holds at most 2 entries, and Latest_ADR at most 3 ids. Open or waiting items go to BACKLOG.md or the owner's question list, never under Next Single Step (workstation D-2026-12-22-state-lint-short; `state_lint.py` warns, `--strict` fails).
Integration mode here (Dan 2026-12-22; batch state file since 2026-12-23, DECISIONS "Template refresh 2026-12-23"): on `claude/integration` the batch's live notes are in `STATE-claude-integration.md`, each session writing only its own `[NEXT]` line; the batch's last commit before the merge archives it and updates `STATE.md` (below), and the next batch starts a new one.
A PR's last commit archives its state file (`state_manager.py archive-branch`:
`git mv STATE-<slug>.md archives/STATE-<slug>-<YYYYMMDD>.md`) and rewrites the trunk `STATE.md` from it,
so the trunk's state moves with every merge. No `HANDOFF` or `handoffs/` files; never a handoff file in the repo.

Enforcer: `state_lint.py` (STATE schema v1) in the git pre-commit hook pack from the workstation git hook pack (`hooks/git/`;
COMMENT mode here: it warns, A96 a) and `sot_guard.py check` (SoT checks, blocks) in the same hook;
the `state-files-gate` CI check (fails a PR that leaves a top-level `STATE-*.md`) and the `state-fresh` CI check
(fails a code PR into the trunk that leaves `STATE.md` unchanged).
The `pr-closeout` CI check (`pr-closeout-check.py`) fails a PR with no `State:` line, without its own archived branch state file, or with a trunk `STATE.md` that breaks these format rules; after a merge the agent deletes the branch (never `claude/integration`) and quotes the check's `close-out:` line in its report (workstation D-2026-12-22-closeout-check). The same check fails a PR that adds a decision with neither a Tests line nor a No test reason (it sees headings with a `D-` or `ADR-` ID only, so the bullet entries used here are held by review), adds a rule that `AGENTS.md` or `.claude/rules/` already holds word for word, or makes one of those files longer than 200 lines or 16,000 characters; what the repo already held is left alone (workstation D-2026-12-26-new-rules-name-their-test). The `no-state-change` label waives only the archived branch state file, only on a PR that changes no code and no state file, and never when it was put on after the merge; never add it to turn a check green (workstation D-2026-12-22-closeout-label-limits).
