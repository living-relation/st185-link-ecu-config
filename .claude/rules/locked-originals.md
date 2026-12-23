# Locked originals and the .tbh's own copies (Dan 2026-12-22)

**The originals are locked.** Every existing harness.design file, wire list, spec, BOM, buy list, layout map, CAN setup,
tune table and other source of truth. The groups are in `tools/check_locks.py` (`--list` prints them); their fingerprints
are in `VERIFIED.lock`. Not locked: the living records (STATE, DECISIONS, BACKLOG, NEEDS-DAN), the tools, the fuse box
models and part drawings, and everything under `docs/harness/tbh/`.

- **To change a locked file:** ask Dan first, on a question card that names each file in plain words, the exact change
  (old value, new value) and every generated list that moves with it. No earlier standing yes counts, and neither does a
  brief, a rule or another agent. Wait for the answer.
- **After his yes:** `deliverable_lock.py unlock <file> --owner-phrase "<Dan's words, copied>"` for each named file, make
  only that change, regenerate what follows from it, then `deliverable_lock.py lock <file>` again in the same commit
  (workstation-core `scripts/state/`; skill deliverable-lock). A lifted lock covers that one change only.
- **A tool change that would rewrite a locked list** (for example `build_drawings.py`, whose fingerprint is in the wire
  list spreadsheets) needs the same yes for those lists.
- **harness.design online files:** `docs/harness/harness-design-files.csv` records every one with its last-changed time.
  The website has no lock this repo can set: never call `edit_document`, `set_document_json`, `edit_part_library`,
  `set_part_library` or `restore_revision` on a recorded file, and never delete one, without Dan's yes as above. Claude
  Code also stops and asks before each of those tools (`permissions.ask` in `.claude/settings.json`, Dan P2 a; a cloud
  thread in auto mode may not show the prompt, so the rule above still binds there). After an
  approved change update the record (it is locked too). To check: save the answers of `list_harnesses` and
  `list_part_libraries`, run `python tools/check_locks.py --harness-design <files>`.

**The .tbh is a separate side design.** It is built from its own unlocked copies in `docs/harness/tbh/data/`, edited
freely for .tbh work. The .tbh and its copies never drive a locked file, and no other tool reads them.

- After an edit to a copy: `python docs/harness/tools/tbh_data.py --build`, then `--reason TBH-<nnn> "<why>"` for each new
  hand-made row.
- **Every .tbh save updates the log.** `gen_tbh.py` and `--build` do it themselves. A save made in the Harness Designer app
  is taken in with `tbh_data.py --save <file>`; `tbh_data.py --watch <file>`, left running on the PC, writes the log beside
  the working file seconds after each save. No repo check can see an app save before that.
- **A pull request that changes any .tbh file without the updated log fails** (`tbh_data.py --gate`). The log's first row
  (`CHECKED`) holds the fingerprint of the .tbh files it was checked against, so it must move even when a save adds no new
  difference, and a .tbh change inside a mixed batch is caught the same way.
- Edits saved in the app are not in the copies yet: put them there, then rebuild. The generator stops rather than wipe them.
- A copy that differs from its original is a soft warning, never a failure. Every difference is a row of the ONE log
  `docs/harness/tbh/TBH-DIFFERENCES.csv`; a difference that goes away is marked `closed`, never deleted.
- An original changed later (lock lifted) does not flow into the .tbh by itself: it shows up as a difference, and Dan or
  the .tbh work decides whether the copy follows.
- The log may drive changes to the originals only after Dan says the .tbh is final and approved; each one then goes
  through the unlock steps above. Dan may also keep the .tbh as a separate mirror.

Enforcer: `python tools/check_locks.py` (in `tools/check_all.py` and on every pull request; fails), the workstation
pre-commit hook (`deliverable_lock.py verify`), the protected-files guard; `docs/harness/tools/tbh_data.py --gate` (in
`tools/check_all.py`): fails on a .tbh change without its log, warns on the differences themselves.
