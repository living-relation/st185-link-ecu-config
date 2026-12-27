# AGENTS.md

## Read first, before starting work or asking
Read in order: (1) this file; (2) `docs/harness/redesign/DECISIONS.md` — B1–B30 and Rules 1–3; use the retire map only to look up an old R-number; (3) `STATE.md` at the repo root (a new chat starts there), this branch's `STATE-<slug>.md` (repo root), then `docs/NEEDS-DAN.md`; (4) the store `INDEX.md` (preference and fact notes only). If a rule or note already answers a question, act on it — never ask Dan something the rules already answer.

Store unreachable (PC offline, cloud session): live state is still in the repo; only the notes are missing. No HANDOFF or handoffs/ files; STATE-<slug>.md is the handoff.

Project memory: <Projects>\_claude\Claude Projects\Working Memory\memory\st185-link-ecu-config\INDEX.md

## Where things live (workstation-core template, profile Full; Dan A92 a / A93 a, 2026-11-19; Read when column per workstation D-2026-11-23-read-when-code-index)
| Role | Location | Read when |
|---|---|---|
| Router | `AGENTS.md` | every session, first |
| Decisions (why) | `docs/harness/redesign/DECISIONS.md` (append only) | every session (session-start), and before changing behavior |
| Goal and finish list | `GOAL.md` (repo root; only Dan changes the goal) | every session, and before starting or handing out new work |
| Rules (how) | `.claude/rules/` (Cursor copies generated) | before any edit or commit |
| SPEC (done criteria) | `docs/harness/redesign/SPEC.md` | before calling a feature done |
| Data (values) | `docs/harness/MASTER-wirelist.csv`, `sot/channels.csv`, `sot/fuse-relay-map.csv`, `docs/harness/tools/ST185-harness.layout.json` + `placement_editor/seeds/`, `docs/harness/tools/corridors.json`, `cad/fusebox/src/spec.py`; registry `.claude/sot.json` | before using or changing a value |
| Open questions for Dan | `docs/NEEDS-DAN.md` (CI reads it; A96 a) | every session, before asking Dan anything |
| Live state | `STATE.md`, `STATE-<slug>.md` (repo root; a branch's file is archived by the PR's last commit) | every session; `archives/` only for history |
| Backlog | `BACKLOG.md` (repo root; open rows keep their old tracker IDs); history in `archives/` | picking the next task, or recording an after-merge step |
| Notes | store `st185-link-ecu-config/INDEX.md` (preferences, machine facts, gotchas; no status) | before asking Dan anything |
| Branch checklist | `TASK.md` at the worktree root, git-ignored | while working the branch |
| Repo profile | `repo-profile.json` (code / CAD / docs / harness, the branch mode, the `autopilot` block, and `template_id`; committed; a rerun uses it) | when rerunning state-init |

The store is `<Projects>\_claude\Claude Projects\Working Memory\memory\st185-link-ecu-config\` (`python <workstation>/scripts/state/state_paths.py` prints it); it holds notes only. Live progress lives in the repo root STATE / BACKLOG / archives (workstation decision D-2026-11-22, DECISIONS "Live state in the repo"; was the store, A92 a); personal preferences stay in the store notes listed in its `INDEX.md`; Cursor edits Claude's notes directly; there is no sync step. Handoffs: the `state-closeout` skill (handoff mode) and the branch's STATE-<slug>; never a handoff file in the repo or `.claude/handoff/`. Run state-closeout at 80% context, on a pivot, a blocker, a milestone and a PR (`.claude/rules/00-state-protocol.md`). Scratch folders hold disposable work only (in the repo: `_scratch/`, gitignored, nothing vital ever there): anything vital goes to its home by type, tools and scripts into the repo; clean scratch only by deleting your own files by name (DECISIONS "Where data lives (B3)", Dan 2026-11-03).

> **Project focus (R102, Dan 2026-10-15) - the ONLY scope, in order:** (1) wiring sorted so Dan can build the harnesses; (2) ECU base maps; (3) ECU CAN config written and checked; (4) CSB3 config finished. Open a BACKLOG row only for a blocker of one of them. The whole project goal and these four as finish lines F1 to F4: `GOAL.md`.

> **Current work:** `STATE.md` (Current Goal and Next Single Step).


## Before any wiring or CAN change
0. **The originals are LOCKED (Dan 2026-12-22):** every harness.design file, wire list, spec, BOM, buy list, layout map, CAN setup, tune table and other source of truth. Ask Dan to lift the lock for each change, then lock again: `.claude/rules/locked-originals.md`. The .tbh works only from its own copies in `docs/harness/tbh/data/`, and every .tbh change carries its updated difference log (a pull request without it fails).
1. **Wiring:** ONE source of truth, `docs/harness/MASTER-wirelist.csv`. `sot/channels.csv` is ECU settings only; `XTREMEX-IO-TABLE.html` is its visual face. The wire lists, pin chart, DRB102 map and BOM are generated from the master; no script writes the master, except `build_drawings.py --write-lengths` for the lengths of placed harnesses (DECISIONS "Placement and lengths (B8)"). A change is done only when every wiring surface agrees (DECISIONS Rule 1).
2. **CAN:** reconcile across Link ECU, center cluster, RealDash, ECUMaster CSB3 (DECISIONS Rule 2). Frozen cluster wins. Write the repo CAN files now; `bench/check_parity.py` green.
3. **ECU harness:** loom A and B are ONE harness, `AB` (`AB-cabin`, `AB-engine`); ECU pins move only per DECISIONS B19. One layout tree, `ST185-harness.layout.json`; one harness.design file per harness (B6).
4. **ECU pins:** before any edit, check every ECU-pin circuit against the Link G4X Quick Start Guide and plug-in guides (G4X only; DECISIONS B19). A mismatch is a stop: ask Dan. G4 / G4+ sources are never used, not even as "closest available"; with no G4X source the answer is "TBD (no G4X source)" (repeated violation logged 2026-11-16, Dan).
5. **Grounds and relays:** DECISIONS B10 (grounds) and B15 (relays).

CAN bus: one bus, CAN 1 (DECISIONS B17).

## Project map
- **Rules / decisions:** `docs/harness/redesign/DECISIONS.md` (the one file); done criteria `docs/harness/redesign/SPEC.md`. Open work: `BACKLOG.md`; questions for Dan: `docs/NEEDS-DAN.md`.
- **Wiring:** `docs/harness/MASTER-wirelist.csv`, folder map `docs/harness/README.md` (with the current harness.design files and links), circuit plan `docs/harness/circuit-plan.md`, routes `docs/harness/routes/` (change only per DECISIONS B8), generated pin chart and DRB102 map `docs/harness/drawings/`, seats `sot/fuse-relay-map.csv`, parts `docs/sourcing/harness-parts.csv`.
- **CAN:** `link_g4x_can_setup.json` / `.lcs`, `switchboard_frames.json`, `CAN-BUS-ID-ALLOCATION-TABLE.md` (wire format), `CAN-BUS-MASTER-DESIGN.md` (architecture and PCLink apply), `ECUMASTER_SWITCHBOARD_SETUP.md`. Parity: `bench/check_parity.py`. Cluster decode: `center-cluster-esp32-p4` `main/canbus.c` (frozen).
- **RealDash / bench:** `link_g4x_realdash.xml`, `REALDASH-LAYOUT.md`, `BENCH-TEST.md`, `bench/`, `apps/trackcluster-can-sender/`.
- **Tune / fuel:** `tune/` (PCLink seeds; `tune/scripts/validate_tune.py`); `FUEL-SYSTEM.md`.
- **CAD / BOM:** model first, then drawing: never a drawing or parts-list change ahead of the Fusion model (DECISIONS "Drawing rules", Dan 2026-11-15). `cad/README.md` (the one model list); `docs/sourcing/PROJECT-BOM.xlsx` / `.csv` generated by `docs/sourcing/build_project_bom.py`.
- **Agent files:** `AGENTS.md` (this router; `CLAUDE.md` and `CLAUDE.local.md` were folded in here 2026-11-19), `CLAUDE.md` (one line, `@AGENTS.md`, so Claude Code loads this router; kept on purpose, Dan B2 a 2026-11-20: session-start, state-init and repo-cleanup leave it and never fold or delete it), `.claude/skills/` (pointers), `.claude/rules/` (the rules; `.cursor/rules/` is generated from them by `python <workstation>/scripts/state/rules_sync.py`, never hand-edited), `.claude/sot.json` (source-of-truth registry).

## Commands
Python 3.14. The gates, run before every commit:
```bash
python tools/check_all.py
python tools/check_locks.py --self-test
python docs/harness/tools/tbh_data.py --self-test
python docs/harness/tools/check_wiring.py
python docs/harness/tools/build_drawings.py --check
python docs/harness/tools/check_corridors.py
python docs/harness/tools/trace_circuits.py --check
python bench/check_parity.py
python .github/scripts/test_docs_gates.py
python tune/scripts/validate_tune.py
python cad/check_drawings_current.py
python bench/can_bench.py --interface virtual --channel bench --bitrate 1000000 -v simulate-ecu --duration 1.5
```
Pin chart: `uv run --no-project --python 3.14 --with playwright --with openpyxl python docs/harness/tools/build_pin_chart.py`. State and registry: `python <workstation>/scripts/state/state_lint.py --repo .`, `sot_guard.py lint-registry`, `rules_sync.py --check` (same folder).

## Working rules
- CAN changes stay in sync across `bench/frames.py`, the JSON, `.lcs`, `switchboard_frames.json`, the RealDash XML, the sender UI and `CAN-BUS-ID-ALLOCATION-TABLE.md`. Multibyte fields BigEndian. RealDash reads 0x3EF-0x3F1 plus the 0x3EB gear byte only.
- No stale documents (R211): a new doc replaces older ones in the same PR; git history is the archive. Gate: `tools/check_doc_claims.py`. The master is the only hand-edited wiring CSV; the per-harness lists in `docs/harness/wirelists/` are generated by `build_drawings.py` and read back by its `--check` (F1, Dan B2 a).
- **Integration mode (Dan 2026-12-22; DECISIONS "Integration mode"):** every session commits to the one long-lived branch `claude/integration`, in its own worktree or clone; no side branches, no second PR. `git pull --ff-only` before starting; a rejected push is fetched and merged, never forced. Push only finished work that passes the gates. One batched PR into `main` stays open while there is unmerged work (open it if none is).
- **Merging: never ask Dan to merge (Dan 2026-12-22).** The session that pushed last watches the batched PR and merges it itself, with a merge commit (never squash or rebase), once every check on the current head has passed on the current `main`. Then it refreshes the branch (`git fetch origin main && git merge origin/main`, push). The branch is never deleted.
- **Batch state file (workstation D-2026-12-22-closeout-check; DECISIONS "Template refresh 2026-12-23"):** on `claude/integration` the batch's live notes are in `STATE-claude-integration.md` at the repo root (the checkout hook makes the stub; `state_manager.py new-branch` does too). Each session writes only its own `[NEXT]` line there. The batch's last commit before the merge runs `python <workstation>/scripts/state/state_manager.py archive-branch` and, in the same commit, updates `STATE.md` (its own `[NEXT]` line, `Updated`, `Last_Verified_SHA`, the counter; other sessions' lines stay). More work after that: `git mv` the file back, update it, archive again. A one-commit batch writes and archives it in that commit.
- **Close-out is checked (same decision):** the `closeout` check fails a batch PR with no `State:` line, no archived batch state file, or a `STATE.md` that breaks the format. After the merge run `python <workstation>/skills/git-checker/hooks/pr-closeout-check.py --repo living-relation/st185-link-ecu-config --pr <n>` and quote its last line in the report. Never add the `no-state-change` label to turn a check green.
- Keep local `main` in sync with `origin/main` (`git pull --ff-only` at session start and after every merge; DECISIONS B28, Dan 2026-10-31).
- `main` is protected: PRs only, every check green. Every PR body has a `Rows: <n>, <n>` line (BACKLOG row IDs, kept from the old tracker) or `Rows: none` (A96 a), and a `State:` line (pr-closeout). Run the pr-closeout skill right after a PR opens (A96 a; B28). Never force-push.
- Always clean up after yourself: your own worktrees, branches and scratch files, deleted by name (Dan 2026-11-03; DECISIONS "Where data lives (B3)"); the worktree your session is running in stays for `tools/hygiene.ps1` (B28 "Never remove your own worktree").
- Standing yes (Dan Y2 a, Y3 a, 2026-11-09): delete leftovers Dan has already approved without asking again; never for a locked original. The old standing yes to rebuild or change harness.design files without asking ended 2026-12-22 (Dan: every change to a locked file asks for the lock to be lifted). Every report still gives each changed or new harness.design file's https://app.harness.design/<documentId> link and lists every master / SOT cell changed (Dan A48 a).
- Worktrees live inside the project folder at `.claude/worktrees/<name>` (git-excluded), never as sibling folders (Dan 2026-11-08).
- Bad data, stale files or drift found: fix it with the cleanup / consolidation / drift tools and skills (repo-cleanup, git-checker, session-sweep, the drift checks in `tools/check_all.py`) (Dan 2026-11-03).
- Sanitation sweep (Dan W1 2026-11-09): after every 3 merged PRs, the main session starts a read-only subagent that lists stale files, conflicts, broken pointers and STATE / BACKLOG drift against `origin/main` and reports to the main session; the main session fixes the findings in a normal PR (deletions still need Dan's yes).
- Generated: `PROJECT-BOM.*`, `docs/harness/drawings/*` and `docs/harness/wirelists/ST185-*-wirelist.*` come from their generators.
- harness.design conventions come from its own docs, not from memory (Dan 2026-11-09): before changing how a file is built or drawn (a generator, a new kind of end, splice, note, group or part), read the matching topic of the harness.design MCP editing guide (`read_editing_guide`: start at `editing-basics`, then `devices`, `splices`, `terminals`, `notes` ...) and search the user docs (`search_docs` / `read_doc`); re-read them every session that touches a file. What the docs say, and where this repo goes beyond them: `docs/harness/README.md` "harness.design".
- Drawing initials always `DG` (repo-root `.drawing-initials`, Dan X2 a). Layout: front RIGHT, driver side up. Dispatch: relay only. Ask Dan decisions with the question tool; a decision that depends on an image is asked in chat text (Dan 2026-11-01). Question IDs and where questions live: `.claude/rules/questions.md`.
- Agents never order parts: what Dan buys goes on the BACKLOG (Dan; handoffs 2026-11-17).
- Do not edit `.claude/settings*.json` or `mcpServers` in normal work.

## Cloud agents
Cursor Cloud uses `.cursor/environment.json` + `.cursor/install.sh`. No USB-CAN / SocketCAN: test with `python-can` `virtual`; `-v` before the subcommand.
