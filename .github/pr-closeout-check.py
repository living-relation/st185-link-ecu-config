#!/usr/bin/env python3
"""PR close-out check: did the agent close out this pull request? (D-2026-12-22-closeout-check)

Template: skills/git-checker/hooks/pr-closeout-check.py; state-init copies it to .github/pr-closeout-check.py and
the pr-closeout.yml workflow runs it on every PR into the trunk. Coordinators and agents run the plugin copy on any
PR, open or merged:

    python pr-closeout-check.py --event "$GITHUB_EVENT_PATH"   # CI: the PR in the event, files from local git
    python pr-closeout-check.py --repo OWNER/REPO --pr N       # any PR, read from GitHub with `gh api`
    python pr-closeout-check.py --rules origin/main            # only the three rule marks, on this branch, before a push

Marks (pr-closeout steps 3 and 6, and step 7 after the merge):
- state-line: the PR body has a `State:` line.
- trunk-state: a PR that changes code rewrites the trunk STATE.md (the same code rule as the state-fresh gate:
  everything but *.md, docs/, archives/, .state-check-mode, .cursor/rules/ and VERIFIED.lock; env
  WORKSTATION_STATE_CODE or a .state-check-paths file overrides it).
- trunk-state-format: when the PR changes the trunk STATE.md, the new file passes the state format (the same rules
  as scripts/state/state_lint.py without --strict: 30 lines at most, the title, header and sections, only [NEXT]
  tags). The commit hook checks only the branch's own state file, so this is the trunk file's gate.
- branch-state-archived: the PR archives its own branch state file (adds archives/STATE-<branch slug>-<date>.md)
  and leaves no STATE-*.md at the top of the state folder. The batch PR of an integration-mode repo (its head is the
  repo profile's integration_branch, D-2026-12-23-closeout-batch-pr) also passes with the state files archived by
  the branches merged into the integration branch: each of those archives its own, none is named after the batch.
- branch-deleted (merged PRs, --repo mode only): the head branch is gone from GitHub, or it got new commits after
  the merge (reused), or it is kept (main, master, dev, develop, development, trunk, staging, production, release/*,
  hotfix/*, the repo profile's integration branch or a keep_branches name or glob). A fork is told by repo id, not
  by name, so a renamed repo's own branches still count as its own.
Rule marks (D-2026-12-26-new-rules-name-their-test; from local git, so in CI and with --rules, not with --repo). They
look only at what the PR adds, so nothing a repo already holds can fail:
- decision-test: each new entry in a DECISIONS*.md file has a `- **Tests:**` line that names a file or check of this
  repo, or a `- **No test:** <why no test can hold it>` line. New = its ID (D-YYYY-MM-DD-slug or ADR-n) is in no
  decisions file on the base, nor in the commit before this check arrived in the repo.
- rule-once: a rule the PR adds to AGENTS.md or .claude/rules/ is not there a second time, word for word. One that is
  only close to another gets a NOTE.
- rule-length: AGENTS.md and each .claude/rules/ file stay within RULE_LINES lines and RULE_CHARS characters. A file
  that was already longer fails only when the PR makes it longer by more than RULE_SLACK characters.
The shipped 00-state-protocol.md is never held against the repo. No label waives these.
The no-state-change label waives one mark, branch-state-archived, and only on a PR that really changed no state:
it is ignored (a NOTE line says why) when the PR changes code, changes any state file (the trunk STATE.md, a
STATE-<slug>.md or an archived one), or when the label was put on after the merge. When it counts, the last line
says so: `close-out: complete (waived: no state change)`. The State line is always needed ("State: no change").
PRs opened by a bot are skipped.

Prints one line per mark, then `close-out: complete` or `close-out: missing <marks>`.
Exit 0 = complete, 1 = a mark is missing, 2 = could not check (bad arguments, GitHub unreachable).
Read-only: never pushes, comments or edits. State folder for a shared repo: --state-dir DIR or env
WORKSTATION_STATE_DIR. Test seam: WORKSTATION_CLOSEOUT_GH (a gh command; a path ending in .py runs with Python).
"""
from __future__ import annotations

import argparse
import base64
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

STATE_LINE = re.compile(r"^[ \t>*_`#~-]*State[*_`]*[ \t]*:", re.MULTILINE)
DOC_PATHS = re.compile(r"(\.md$|^docs/|(^|/)archives/|^\.state-check-mode$|^\.cursor/rules/|(^|/)VERIFIED\.lock$)")
KEPT = re.compile(r"^(main|master|dev|develop|development|trunk|staging|production)$|^(release|hotfix)/")
SKIP_LABEL = "no-state-change"
# The state format, kept word for word with scripts/state/state_lint.py lint_text (scripts/test_pr_closeout_check.py
# compares the two on the same samples, so a rule changed in one place and not the other fails the tests).
MAX_LINES = 30
TITLE = "# STATE (max 30 lines, overwrite only)"
HEADER_KEYS = ("Repo:", "Branch:", "Last_Verified_SHA:", "Updated:")
SECTIONS = ("## Current Goal", "## Active Blocker", "## Next Single Step", "## Pointers")
SECTION_KEYS = {
    "## Current Goal": ("- Objective:", "- Spec_Ref:"),
    "## Active Blocker": ("- Status:", "- Detail:"),
    "## Pointers": ("- Branch_States:", "- Backlog:", "- Latest_ADR:"),
}
OPTIONAL_POINTER_KEYS = ("- Last_Cleanup:", "- Kept_Branches:", "- Question_Counter:")
POINTER_LINE = re.compile(r"^- [A-Za-z][A-Za-z0-9_]*:")
ALLOWED_TAG = "[NEXT]"
TAGS = ("[DONE]", "[NEXT]", "[TASK]", "[ADR]", "[RULE]", "[SOT]", "[BKLG]")
CARRIED = re.compile(r"\(carried\s+(\d+)\)", re.I)
STATUS = re.compile(r"^- Status:\s*(NONE|BLOCKED)\s*$")
UPDATED = re.compile(r"^Updated:\s*\d{4}-\d{2}-\d{2}\s+--\s+\S")
QUESTION_COUNTER = re.compile(r"^- Question_Counter:\s*[A-Z][1-9][0-9]?\s*$")
DECISION_FILE = re.compile(r"(^|/)DECISIONS[^/]*\.md$", re.I)
DECISION_HEAD = re.compile(r"^(#{2,4})[ \t]+\W*(D-\d{4}-\d{2}-\d{2}-[\w-]*\w|ADR-?\d+)\b", re.I)
TEST_FIELD = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?[*_]*(no[ \t]+)?tests?[*_]*[ \t]*:[*_]*[ \t]*(.*)$", re.I)
RULE_FILE = re.compile(r"(^|/)(AGENTS\.md|\.claude/rules/.+\.md)$")
SHIPPED_RULE_FILE = "00-state-protocol.md"
RULE_LINES, RULE_CHARS, RULE_SLACK = 200, 16000, 400  # 200 lines: code.claude.com, "How Claude remembers your project"
SAME_MIN_WORDS, CLOSE_MIN_WORDS, CLOSE = 8, 12, 0.8
WHY_MIN_WORDS = 4
GATE_NAME = "decision-test"  # the commit that brought this word into the repo's copy is where the gate starts
FIX = {
    "state-line": "add a line that starts with `State:` to the PR body (what moved where, or `State: no change`).",
    "trunk-state": "in the PR's last commit rewrite the trunk STATE.md from the branch state file (pr-closeout step 6).",
    "trunk-state-format": "rewrite STATE.md to the state format (state-closeout): 30 lines at most, the standard title, "
                          "header and sections, and only [NEXT] tags; finished items leave the file. "
                          "python <workstation-core>/scripts/state/state_lint.py STATE.md lists every problem.",
    "branch-state-archived": "archive the branch state file as the PR's last commit: python <workstation-core>/scripts/"
                             "state/state_manager.py archive-branch (pr-closeout step 6). No branch state file yet? "
                             "Write one (state-closeout) and archive it. The no-state-change label is no way round "
                             "this: it counts only on a PR that changes no code and no state file, put on before the "
                             "merge, and the result line then says it was waived.",
    "branch-deleted": "delete the merged branch on GitHub and in every clone (pr-closeout step 7). A cloud session "
                      "gets 403 from GitHub: delete it on the owner's PC through Remote Desktop Commander "
                      "(git -C <PC clone> push origin --delete <branch>).",
    "decision-test": "add `- **Tests:** <the test file or check that fails when this is broken>` to the entry, or "
                     "`- **No test:** <why no test or hook can hold it>`.",
    "rule-once": "keep the rule in one place and point to it from the other.",
    "rule-length": "drop what is said twice, move lookup detail to a file that is read only when needed, or put the new "
                   "rule in its own .claude/rules/ file.",
}


class CheckError(Exception):
    pass


def _gh_cmd() -> list[str]:
    seam = os.environ.get("WORKSTATION_CLOSEOUT_GH", "").strip()
    if seam:
        return [sys.executable, seam] if seam.lower().endswith(".py") else [seam]
    found = shutil.which("gh")
    if not found:
        raise CheckError("gh is not installed or not on PATH")
    return [found]


def gh_api(path: str, missing_ok: bool = False):
    """JSON from `gh api <path>`; None for a 404 when missing_ok."""
    try:
        proc = subprocess.run(_gh_cmd() + ["api", "-H", "Accept: application/vnd.github+json", path],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
                              stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CheckError(f"gh api {path}: {exc}") from exc
    if proc.returncode != 0:
        if missing_ok and re.search(r"HTTP 404|Not Found", (proc.stderr or "") + (proc.stdout or "")):
            return None
        raise CheckError(f"gh api {path}: {(proc.stderr or proc.stdout).strip()[:200]}")
    if not (proc.stdout or "").strip():  # lost or empty output is "could not read", never "nothing there"
        raise CheckError(f"gh api {path}: no output, could not read it")
    try:
        return json.loads(proc.stdout)
    except ValueError as exc:
        raise CheckError(f"gh api {path}: not JSON") from exc


def slugify(text: str) -> str:
    """The branch name as state files spell it (scripts/state/state_paths.py slugify)."""
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def state_dir(arg: str | None) -> str:
    raw = (arg if arg is not None else os.environ.get("WORKSTATION_STATE_DIR", "")) or ""
    raw = raw.replace("\\", "/").strip()
    raw = re.sub(r"^\./", "", raw).rstrip("/")
    if raw.startswith("/") or ".." in raw.split("/") or re.match(r"^[A-Za-z]:", raw):
        raise CheckError(f"state folder must be a relative path inside the repo: {raw}")
    return raw


def code_files(paths: list[str], top: Path | None) -> list[str]:
    custom = os.environ.get("WORKSTATION_STATE_CODE", "")
    if custom:
        rule = re.compile(custom)
        return [p for p in paths if rule.search(p)]
    if top is not None and (top / ".state-check-paths").is_file():
        rules = [re.compile(line.strip()) for line in (top / ".state-check-paths").read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
        return [p for p in paths if any(r.search(p) for r in rules)]
    return [p for p in paths if p and not DOC_PATHS.search(p)]


def _sections(lines: list[str]) -> dict:
    found, current = {}, None
    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            current = line.strip()
            found.setdefault(current, [])
        elif current is not None:
            found[current].append((number, line))
    return found


def state_problems(text: str) -> list[str]:
    """What breaks the state format in a STATE.md (state_lint.py lint_text, word for word)."""
    problems = []
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        problems.append("has %d lines; the maximum is %d" % (len(lines), MAX_LINES))
    if not lines or lines[0].strip() != TITLE:
        problems.append("line 1 must be the title '%s'" % TITLE)
    head = [line.strip() for line in lines[1:]]
    for key in HEADER_KEYS:
        if not any(line.startswith(key) for line in head):
            problems.append("missing header '%s'" % key)
    if any(line.startswith("Updated:") for line in head) and not any(UPDATED.match(line) for line in head):
        problems.append("'Updated:' must read '<YYYY-MM-DD> -- <agent>'")
    sections = _sections(lines)
    for section in SECTIONS:
        if section not in sections:
            problems.append("missing section '%s'" % section)
    for section, keys in SECTION_KEYS.items():
        body = [line.strip() for _, line in sections.get(section, [])]
        for key in keys:
            if section in sections and not any(line.startswith(key) for line in body):
                problems.append("section '%s' is missing '%s'" % (section, key))
    allowed_pointers = SECTION_KEYS["## Pointers"] + OPTIONAL_POINTER_KEYS
    for number, line in sections.get("## Pointers", []):
        stripped = line.strip()
        if POINTER_LINE.match(stripped) and not stripped.startswith(allowed_pointers):
            problems.append("line %d: unknown Pointers line '%s' (allowed: %s)"
                            % (number, stripped.split(":")[0] + ":", ", ".join(k[2:] for k in allowed_pointers)))
        if stripped.startswith("- Question_Counter:") and not QUESTION_COUNTER.match(stripped):
            problems.append("line %d: '- Question_Counter:' must be one capital letter and one or two digits "
                            "(A1 ... A9, U16), no leading zero" % number)
    blocker = [line.strip() for _, line in sections.get("## Active Blocker", [])]
    status_lines = [line for line in blocker if line.startswith("- Status:")]
    if status_lines and not STATUS.match(status_lines[0]):
        problems.append("'- Status:' must be NONE or BLOCKED")
    if "## Next Single Step" in sections:
        steps = [line.strip() for _, line in sections["## Next Single Step"] if line.strip()]
        if not any(line.startswith("- " + ALLOWED_TAG) for line in steps):
            problems.append("'## Next Single Step' needs one '- [NEXT] ...' line")
    for number, line in enumerate(lines, 1):
        for tag in TAGS:
            if tag != ALLOWED_TAG and tag in line:
                problems.append("line %d: leftover tag %s (only %s is allowed in STATE)" % (number, tag, ALLOWED_TAG))
        for match in CARRIED.finditer(line):
            if int(match.group(1)) >= 2:
                problems.append("line %d: '(carried %s)': kept 2 runs, it must graduate or go to BACKLOG"
                                % (number, match.group(1)))
    return problems


def format_mark(files: list[tuple[str, str]], prefix: str, read_state) -> tuple[str, bool, str]:
    """read_state() returns the text of the trunk STATE.md as this PR leaves it."""
    if not any(s != "D" and p == f"{prefix}STATE.md" for s, p in files):
        return ("trunk-state-format", True, f"trunk {prefix}STATE.md format: not changed by this PR")
    problems = state_problems(read_state())
    if not problems:
        return ("trunk-state-format", True, f"trunk {prefix}STATE.md passes the state format")
    more = f" (+{len(problems) - 3} more)" if len(problems) > 3 else ""
    return ("trunk-state-format", False, f"trunk {prefix}STATE.md breaks the state format: {'; '.join(problems[:3])}{more}")


def label_counts(pr: dict, files: list[tuple[str, str]], prefix: str, code: list[str], label_time) -> tuple[bool, str]:
    """Does the no-state-change label count on this PR? Returns (it counts, why it does not).

    It counts only when the PR really changed no state: no code, no state file, and the label was on before the
    merge. label_time() gives the time the label was last put on ("" when that cannot be told)."""
    state_file = re.compile("^" + re.escape(prefix) + r"(STATE\.md|STATE-[^/]+\.md|archives/STATE-[^/]+\.md)$")
    touched = [p for _, p in files if state_file.match(p)]
    if touched:
        return False, f"the PR changes a state file ({touched[0]})"
    if code:
        return False, f"the PR changes code ({', '.join(code[:3])})"
    merged_at = pr.get("merged_at") or ""
    if merged_at:
        added = label_time()
        if not added:
            return False, "cannot tell when it was put on"
        if added > merged_at:
            return False, f"it was put on after the merge ({added}, merged {merged_at})"
    return True, ""


def same_repo(pr: dict, slug: str = "") -> bool:
    """The PR's head branch lives in the base repo, not in a fork. Told by repo id, so a repo that was renamed (GitHub
    answers under the new name whatever name was asked) still counts as itself; by name only when no id is given."""
    head = (pr.get("head") or {}).get("repo") or {}
    base = (pr.get("base") or {}).get("repo") or {}
    if not head:
        return False  # the fork is gone, or the payload names no head repo
    if head.get("id") is not None and base.get("id") is not None:
        return head["id"] == base["id"]
    name = str(base.get("full_name") or slug or "").lower()
    return bool(name) and str(head.get("full_name") or "").lower() == name


def batch_branch(pr: dict, profile: dict | None, slug: str = "") -> str:
    """The integration branch's name when this PR is the batch PR from it (integration mode,
    D-2026-12-08-branch-modes), else ""."""
    ref = (pr.get("head") or {}).get("ref") or ""
    profile = profile or {}
    if ref and profile.get("branch_mode") == "integration" and profile.get("integration_branch") == ref \
            and same_repo(pr, slug):
        return ref
    return ""


def profile_from_git(base: str, top: Path, folder: str) -> dict:
    """repo-profile.json as the base branch has it (the trunk's saved mode wins, D-2026-12-22-live-branch-mode); the
    checkout's own copy when the base has no mode yet (the first batch PR of a repo that just chose one)."""
    rel = f"{folder}/repo-profile.json" if folder else "repo-profile.json"
    texts = []
    proc = subprocess.run(["git", "-C", str(top), "show", f"{base}:{rel}"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if proc.returncode == 0:
        texts.append(proc.stdout)
    try:
        texts.append((top / rel).read_text(encoding="utf-8-sig", errors="replace"))
    except OSError:
        pass
    for text in texts:
        try:
            data = json.loads(text.lstrip("\ufeff"))
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("branch_mode"):
            return data
    return {}


def evaluate(pr: dict, files: list[tuple[str, str]], folder: str, top: Path | None, read_state,
             label_time=lambda: "", batch: str = "") -> tuple[list[tuple[str, bool, str]], bool, list[str]]:
    """Returns (marks, waived, notes). files: (status, path) with status A (added), M, D (removed) or R (renamed:
    path is the new name). waived: the no-state-change label counted on this PR. batch: the integration branch's
    name when this is the batch PR from it (batch_branch), else ""."""
    marks, notes = [], []
    body = pr.get("body") or ""
    found = STATE_LINE.search(body)
    if found:
        line = body[found.start():].splitlines()[0].strip()
        marks.append(("state-line", True, f"State line in the PR body: {line[:100]}"))
    else:
        marks.append(("state-line", False, "no State line in the PR body"))
    labels = {str((lab or {}).get("name") or "") for lab in pr.get("labels") or []}
    prefix = f"{folder}/" if folder else ""
    paths = [p for _, p in files]
    code = code_files(paths, top)
    waived = False
    if SKIP_LABEL in labels:
        waived, why = label_counts(pr, files, prefix, code, label_time)
        if not waived:
            notes.append(f"label {SKIP_LABEL} ignored: {why}")
    if not code:
        marks.append(("trunk-state", True, "trunk STATE.md: no code changed"))
    elif f"{prefix}STATE.md" in paths:
        marks.append(("trunk-state", True, f"trunk {prefix}STATE.md rewritten"))
    else:
        marks.append(("trunk-state", False, f"code changed ({', '.join(code[:3])}) but {prefix}STATE.md was not rewritten"))
    marks.append(format_mark(files, prefix, read_state))
    slug = slugify((pr.get("head") or {}).get("ref") or "")
    archive = re.compile("^" + re.escape(prefix) + r"archives/STATE-[^/]+\.md$")
    mine = re.compile("^" + re.escape(prefix) + "archives/STATE-" + re.escape(slug) + r"(-[^/]*)?\.md$")
    archived = [p for s, p in files if s in ("A", "R") and archive.match(p)]
    top_state = re.compile("^" + re.escape(prefix) + r"STATE-[^/]+\.md$")
    left = [p for s, p in files if s in ("A", "M") and top_state.match(p)]
    if waived:
        marks.append(("branch-state-archived", True, f"branch state file: waived (label {SKIP_LABEL}: the PR changes "
                                                      "no code and no state file)"))
    elif left:
        marks.append(("branch-state-archived", False, f"branch state file still at the top, not archived: {left[0]}"))
    elif any(mine.match(p) for p in archived):
        marks.append(("branch-state-archived", True,
                      f"branch state file archived: {next(p for p in archived if mine.match(p))}"))
    elif archived and batch:
        marks.append(("branch-state-archived", True,
                      f"batch from the integration branch {batch}: {len(archived)} branch state file(s) archived by "
                      f"the branches merged into it (first: {archived[0]})"))
    elif archived:
        marks.append(("branch-state-archived", False, f"a state file was archived ({archived[0]}), but not this "
                                                      f"branch's (STATE-{slug}.md)"))
    elif batch:
        marks.append(("branch-state-archived", False,
                      f"no branch state file archived in this batch from the integration branch {batch} (no "
                      f"{prefix}archives/STATE-<branch>-<date>.md added, neither its own nor one from a branch "
                      "merged into it)"))
    else:
        marks.append(("branch-state-archived", False, f"no branch state file archived (no {prefix}archives/"
                                                      f"STATE-{slug}-<date>.md added)"))
    return marks, waived, notes


def files_from_git(base: str, head: str, top: Path) -> list[tuple[str, str]]:
    proc = subprocess.run(["git", "-C", str(top), "diff", "--name-status", "-M", f"{base}...{head}"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise CheckError(f"cannot diff {base}...{head} (fetch the base with fetch-depth: 0): {proc.stderr.strip()[:200]}")
    if proc.stdout is None:  # the reader died: "could not read", never "no files changed"
        raise CheckError(f"cannot read the diff {base}...{head}")
    out = []
    for line in proc.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0]:
            out.append((parts[0][0], parts[-1]))
    return out


def files_from_api(slug: str, number: int) -> list[tuple[str, str]]:
    status = {"added": "A", "removed": "D", "renamed": "R", "copied": "A"}
    out, page = [], 1
    while True:
        batch = gh_api(f"repos/{slug}/pulls/{number}/files?per_page=100&page={page}") or []
        out += [(status.get(f.get("status"), "M"), f.get("filename") or "") for f in batch]
        if len(batch) < 100 or page >= 30:
            return out
        page += 1


def state_from_tree(top: Path, folder: str) -> str:
    path = top / folder / "STATE.md" if folder else top / "STATE.md"
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise CheckError(f"cannot read {path}: {exc}") from exc


def state_from_api(slug: str, ref: str, folder: str) -> str:
    path = f"{folder}/STATE.md" if folder else "STATE.md"
    data = gh_api(f"repos/{slug}/contents/{quote(path)}?ref={quote(ref, safe='')}", missing_ok=True)
    if not data or not data.get("content"):
        raise CheckError(f"cannot read {path} at {ref[:12]} on GitHub")
    try:
        return base64.b64decode(data["content"]).decode("utf-8-sig", errors="replace")
    except ValueError as exc:
        raise CheckError(f"cannot read {path} at {ref[:12]} on GitHub: {exc}") from exc


def label_added_at(slug: str, number: int) -> str:
    """When the no-state-change label was last put on this PR (GitHub's event log); "" when no such event is found."""
    latest, page = "", 1
    while page <= 10:
        batch = gh_api(f"repos/{slug}/issues/{number}/events?per_page=100&page={page}") or []
        for event in batch:
            if event.get("event") == "labeled" and (event.get("label") or {}).get("name") == SKIP_LABEL:
                latest = max(latest, str(event.get("created_at") or ""))
        if len(batch) < 100:
            break
        page += 1
    return latest


def repo_profile(slug: str, ref: str, folder: str) -> dict:
    path = f"{folder}/repo-profile.json" if folder else "repo-profile.json"
    try:
        data = gh_api(f"repos/{slug}/contents/{quote(path)}?ref={quote(ref, safe='')}", missing_ok=True)
        found = json.loads(base64.b64decode((data or {}).get("content") or "") or b"{}") if data else {}
        return found if isinstance(found, dict) else {}
    except (CheckError, ValueError):
        return {}


def live_profile(slug: str, pr: dict, at: str, folder: str) -> dict:
    """The repo profile as the PR's base branch has it; the PR's own copy (at its merge commit or head) when the
    base has no mode yet."""
    profile = repo_profile(slug, (pr.get("base") or {}).get("ref") or "main", folder)
    if not profile.get("branch_mode") and at:
        own = repo_profile(slug, at, folder)
        if own.get("branch_mode"):
            return own
    return profile


def branch_mark(slug: str, pr: dict, profile: dict) -> tuple[str, bool, str]:
    head = pr.get("head") or {}
    ref, sha = head.get("ref") or "", head.get("sha") or ""
    if not same_repo(pr, slug):
        return ("branch-deleted", True, "branch: from a fork, not this repo's to delete")
    kept = set(profile.get("keep_branches") or [])
    if profile.get("branch_mode") == "integration" and profile.get("integration_branch"):
        kept.add(profile["integration_branch"])
    if KEPT.search(ref) or any(k and fnmatch.fnmatchcase(ref, str(k)) for k in kept):
        return ("branch-deleted", True, f"branch {ref}: kept (long-lived)")
    live = gh_api(f"repos/{slug}/git/ref/heads/{quote(ref, safe='/')}", missing_ok=True)
    if live is None:
        return ("branch-deleted", True, f"branch {ref}: deleted")
    now = ((live or {}).get("object") or {}).get("sha") or ""
    if now and now != sha:
        return ("branch-deleted", True, f"branch {ref}: reused (new commits after the merge)")
    return ("branch-deleted", False, f"branch {ref} is still on GitHub with nothing new since the merge")


def git_out(top: Path, *args: str) -> str | None:
    """git's output, or None when git says no (a path that is not in that commit, for example)."""
    proc = subprocess.run(["git", "-C", str(top), "-c", "core.quotePath=false", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc.stdout if proc.returncode == 0 else None


def tree_files(top: Path, ref: str) -> list[str]:
    out = git_out(top, "ls-tree", "-r", "--name-only", ref)
    if out is None:
        raise CheckError(f"cannot list the files at {ref}")
    return out.splitlines()


def decisions(text: str) -> list[tuple[str, str]]:
    """[(ID, body)] of a decisions file. A body ends at the next heading of the same or a higher level."""
    out, ident, level, body, fenced = [], "", 0, [], False
    for line in text.splitlines() + ["# end"]:
        if line.lstrip().startswith("```"):
            fenced = not fenced and line != "# end"
        mark = re.match(r"^(#{1,6})[ \t]", line) if not fenced or line == "# end" else None
        if mark and ident and len(mark.group(1)) <= level:
            out.append((ident, "\n".join(body)))
            ident = ""
        head = DECISION_HEAD.match(line) if mark and not ident else None
        if head:
            ident, level, body = head.group(2), len(head.group(1)), []
        elif ident:
            body.append(line)
    return out


def test_problem(body: str, tracked: set[str]) -> str:
    """Why this entry names no test ("" when it does, or says why none can hold it)."""
    fields, lines = [], body.splitlines()
    for i, line in enumerate(lines):
        found = TEST_FIELD.match(line)
        if not found:
            continue
        text = [found.group(2)]
        for more in lines[i + 1:]:  # wrapped lines and sub-bullets belong to the field
            if not more.strip() or not more[0].isspace():
                break
            text.append(more.strip())
        fields.append((bool(found.group(1)), " ".join(text).strip()))
    if not fields:
        return "names no test and gives no reason"
    for none_can, text in fields:
        if none_can and len(re.findall(r"\w+", text)) >= WHY_MIN_WORDS:
            return ""
        if not none_can:
            for word in re.findall(r"[\w./\\-]*\w", text):
                word = word.replace("\\", "/").removeprefix("./")
                if word in tracked and ("." in word or "/" in word or f"`{word}`" in text):
                    return ""
    if any(none_can for none_can, _ in fields):
        return f"says no test but not why (at least {WHY_MIN_WORDS} words)"
    return "has a Tests line that names no file or check of this repo"


def rule_units(text: str) -> list[tuple[int, str, list[str]]]:
    """[(line number, text, words)]: each bullet or paragraph of a rule file, wrapped lines joined. Headings, tables,
    code blocks, comments and frontmatter are not rules."""
    out, start, cur, fenced = [], 0, [], False
    lines = text.splitlines()
    first = 0
    if lines and lines[0].strip() == "---":
        first = next((i + 1 for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 0)

    def close():
        if cur:
            joined = " ".join(cur)
            plain = re.sub(r"\bD-\d{4}-\d{2}-\d{2}-[\w-]+|\bADR-?\d+", " ", joined)
            out.append((start, joined, re.findall(r"\w+", plain.lower())))
        cur.clear()

    for number, line in enumerate(lines[first:], first + 1):
        bare = line.strip()
        if bare.startswith("```"):
            fenced = not fenced
            close()
        elif fenced or not bare or bare.startswith(("#", "|", "<!--")):
            close()
        else:
            if re.match(r"([-*+]|\d+[.)])\s", bare):
                close()
            if not cur:
                start = number
            cur.append(bare)
    close()
    return out


def rule_marks(base: str, top: Path, folder: str) -> tuple[list[tuple[str, bool, str]], list[str]]:
    """The three rule marks for what HEAD adds to base, and notes on rules that are close to another."""
    fork = (git_out(top, "merge-base", base, "HEAD") or "").strip()
    if not fork:
        raise CheckError(f"cannot find where this branch left {base} (fetch the base with fetch-depth: 0)")
    prefix = f"{folder}/" if folder else ""
    changed = {p for s, p in files_from_git(base, "HEAD", top) if s != "D" and p.startswith(prefix)}
    head_files = tree_files(top, "HEAD")
    marks, notes = [], []

    logs = sorted(p for p in changed if DECISION_FILE.search(p))
    new, bad = [], []
    if logs:
        known = [fork]
        try:
            own = Path(__file__).resolve().relative_to(top.resolve()).as_posix()
        except ValueError:
            own = ".github/pr-closeout-check.py"
        arrived = (git_out(top, "log", "--reverse", "--format=%H", f"-S{GATE_NAME}", "HEAD", "--", own) or "").split()
        if arrived and git_out(top, "rev-parse", "--verify", "-q", f"{arrived[0]}^"):
            known.append(f"{arrived[0]}^")  # entries written before the gate came are left alone
        old = {ident.lower() for ref in known for p in tree_files(top, ref) if DECISION_FILE.search(p)
               for ident, _ in decisions(git_out(top, "show", f"{ref}:{p}") or "")}
        tracked = set(head_files) | {Path(p).name for p in head_files} | {Path(p).stem for p in head_files}
        for p in logs:
            for ident, body in decisions(git_out(top, "show", f"HEAD:{p}") or ""):
                if ident.lower() not in old:
                    new.append(ident)
                    why = test_problem(body, tracked)
                    if why:
                        bad.append(f"{ident} {why}")
    marks.append(("decision-test", not bad, "; ".join(bad) if bad else
                  f"new decisions name their test or say why none can hold them: {len(new)}" if new else
                  "new decisions: none"))

    rules = [p for p in head_files if p.startswith(prefix) and RULE_FILE.search(p)
             and not (folder == "" and "/" in p and not p.startswith(".claude/rules/"))]
    texts = {p: git_out(top, "show", f"HEAD:{p}") or "" for p in rules}
    before = {p: git_out(top, "show", f"{fork}:{p}") or "" for p in rules}
    old_units = {tuple(w) for text in before.values() for _, _, w in rule_units(text)}
    units = [(p, n, text, w) for p in rules for n, text, w in rule_units(texts[p])]
    twice, seen = [], set()
    for i, (p, n, text, w) in enumerate(units):
        if p not in changed or Path(p).name == SHIPPED_RULE_FILE or len(w) < SAME_MIN_WORDS:
            continue
        copies = [u for j, u in enumerate(units) if j != i and u[3] == w]
        grew = len(copies) + 1 > sum(1 for q in before for _, _, o in rule_units(before[q]) if o == w)
        if copies and grew:
            if tuple(w) not in seen:
                seen.add(tuple(w))
                twice.append(f'"{text[:70]}" is in {p}:{n} and {copies[0][0]}:{copies[0][1]}')
        elif not copies and tuple(w) not in old_units and len(w) >= CLOSE_MIN_WORDS:
            mine = set(w)
            for q, m, _, o in units:
                if (q, m) != (p, n) and len(mine & set(o)) >= CLOSE * len(mine | set(o)):
                    notes.append(f"{p}:{n} says almost the same as {q}:{m}; keep one if it is the same rule")
                    break
    marks.append(("rule-once", not twice, "; ".join(twice[:3]) if twice else "no rule added a second time"))

    long = []
    for p in rules:
        now, was = texts[p], before[p]
        size, lines = len(now), len(now.splitlines())
        over = size > RULE_CHARS or lines > RULE_LINES
        was_over = len(was) > RULE_CHARS or len(was.splitlines()) > RULE_LINES
        if p in changed and over and Path(p).name != SHIPPED_RULE_FILE and not (
                was_over and size <= len(was) + RULE_SLACK):
            long.append(f"{p} has {lines} lines and {size} characters (at most {RULE_LINES} and {RULE_CHARS})")
    marks.append(("rule-length", not long, "; ".join(long) if long else "rule files changed here are within the size limit"))
    return marks, notes


def report(title: str, marks: list[tuple[str, bool, str]], ci: bool, waived: bool = False, notes: tuple = ()) -> int:
    print(title)
    for note in notes:
        print(f"  NOTE    {note}")
        if ci:
            print(f"::notice title=PR close-out::{note}")
    missing = []
    for name, ok, text in marks:
        print(f"  {'OK     ' if ok else 'MISSING'} {text}")
        if not ok:
            missing.append(name)
            print(f"          fix: {FIX[name]}")
            if ci:
                print(f"::error title=PR close-out: {name}::{text}. Fix: {FIX[name]}")
    if missing:
        print(f"close-out: missing {', '.join(missing)}")
    else:
        print("close-out: complete (waived: no state change)" if waived else "close-out: complete")
    return 1 if missing else 0


def run(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Check a pull request for its close-out marks.")
    ap.add_argument("--event", help="GitHub Actions event file (GITHUB_EVENT_PATH)")
    ap.add_argument("--repo", help="OWNER/REPO, with --pr")
    ap.add_argument("--pr", type=int, help="pull request number, with --repo")
    ap.add_argument("--base", help="CI only: base ref to diff from (default origin/<the PR's base branch>)")
    ap.add_argument("--rules", metavar="BASE", help="only the rule marks, for what HEAD adds to BASE (origin/main)")
    ap.add_argument("--state-dir", help="state folder in a shared repo (default env WORKSTATION_STATE_DIR or the root)")
    args = ap.parse_args(argv)
    folder = state_dir(args.state_dir)
    if args.rules:
        top = Path((git_out(Path("."), "rev-parse", "--show-toplevel") or ".").strip())
        marks, notes = rule_marks(args.rules, top, folder)
        return report(f"pr-closeout-check: rule marks, HEAD against {args.rules}", marks, ci=False, notes=notes)
    if args.event:
        try:
            event = json.loads(Path(args.event).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CheckError(f"cannot read the event file: {exc}") from exc
        pr = event.get("pull_request") or {}
        if not pr:
            raise CheckError("the event has no pull_request")
        if (pr.get("user") or {}).get("type") == "Bot":
            print("pr-closeout-check: PR opened by a bot, skipped\nclose-out: complete")
            return 0
        top = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace").stdout.strip() or ".")
        base = args.base or f"origin/{(pr.get('base') or {}).get('ref') or 'main'}"
        marks, waived, notes = evaluate(pr, files_from_git(base, "HEAD", top), folder, top,
                                        lambda: state_from_tree(top, folder),
                                        batch=batch_branch(pr, profile_from_git(base, top, folder)))
        more, close = rule_marks(base, top, folder)
        marks, notes = marks + more, notes + close
        return report(f"pr-closeout-check: PR #{pr.get('number')} ({(pr.get('head') or {}).get('ref')})", marks,
                      ci=True, waived=waived, notes=notes)
    if not (args.repo and args.pr) or not re.match(r"^[\w.-]+/[\w.-]+$", args.repo):
        ap.error("give --event FILE, or --repo OWNER/REPO and --pr N")
    pr = gh_api(f"repos/{args.repo}/pulls/{args.pr}")
    if (pr.get("user") or {}).get("type") == "Bot":
        print(f"pr-closeout-check: {args.repo} PR #{args.pr} was opened by a bot, skipped\nclose-out: complete")
        return 0
    merged = bool(pr.get("merged_at"))
    at = (pr.get("merge_commit_sha") if merged else "") or (pr.get("head") or {}).get("sha") or ""
    profile = live_profile(args.repo, pr, at, folder)
    marks, waived, notes = evaluate(pr, files_from_api(args.repo, args.pr), folder, None,
                                    lambda: state_from_api(args.repo, at, folder),
                                    lambda: label_added_at(args.repo, args.pr),
                                    batch=batch_branch(pr, profile, args.repo))
    now_named = str(((pr.get("base") or {}).get("repo") or {}).get("full_name") or "")
    if now_named and now_named.lower() != args.repo.lower():
        notes.append(f"GitHub now calls this repo {now_named} (asked as {args.repo}); its own branches still count "
                     "as its own")
    if merged:
        marks.append(branch_mark(args.repo, pr, profile))
    state = "merged" if merged else pr.get("state") or "open"
    return report(f"pr-closeout-check: {args.repo} PR #{args.pr} ({state}) {pr.get('html_url') or ''}".rstrip(), marks,
                  ci=False, waived=waived, notes=notes)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # a State line can hold a letter Windows' cp1252 can't print
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        return run(sys.argv[1:] if argv is None else argv)
    except CheckError as exc:
        print(f"pr-closeout-check: could not check: {exc}")
        print("close-out: not checked")
        return 2


if __name__ == "__main__":
    sys.exit(main())
