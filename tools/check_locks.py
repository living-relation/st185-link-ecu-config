"""The locked originals (Dan 2026-12-22, DECISIONS "Originals locked; the .tbh has its own copies").

Every existing harness.design file, wire list, spec, BOM, buy list, layout map and other source of truth is LOCKED: its
fingerprint is in VERIFIED.lock at the repo root, and any change fails here, in the git pre-commit hook and on the pull
request until Dan lifts the lock in his own words. Rule and steps: .claude/rules/locked-originals.md.

    python tools/check_locks.py                      the check (tools/check_all.py and the pull request checks run it)
    python tools/check_locks.py --list               what is locked, in plain groups
    python tools/check_locks.py --paths              every file the groups cover, one per line (to lock new ones)
    python tools/check_locks.py --harness-design F   F = the saved answer of the harness.design tools list_harnesses and
                                                     list_part_libraries (one JSON file each): compare with the record
    python tools/check_locks.py --self-test

What fails:
  L1  a locked file changed, moved or is gone
  L2  a file of a locked group is not in VERIFIED.lock: lifted and never locked again, or new and not locked yet
  L3  a lock differs from the one on main and VERIFIED.lock holds no new unlock entry with Dan's words for that file
  L4  .claude/settings.json no longer makes Claude Code ask before a harness.design edit tool runs (Dan P2 a)
VERIFIED.lock is written only by the workstation-core tool deliverable_lock.py (lock / unlock --owner-phrase), never by hand.
"""
import csv
import glob
import hashlib
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = "VERIFIED.lock"
HD_RECORD = "docs/harness/harness-design-files.csv"
GROUPS = [
    ("harness.design files: the record of every online file and the scripts that build them", [
        HD_RECORD, "docs/harness/tools/gen_*.py"]),
    ("Wire lists: the master, the list per harness, circuit plan and trace, pin chart, bulkhead map, splice map", [
        "docs/harness/MASTER-wirelist.csv", "docs/harness/wirelists/*", "docs/harness/circuit-plan.md",
        "docs/harness/CIRCUIT-TRACE.html", "docs/harness/tools/trace_rules.json", "docs/harness/tools/pin_chart/*.json",
        "docs/harness/drawings/*", "docs/harness/splice-map/*.*", "docs/harness/splice-map/img/*"]),
    ("Layout maps: the layout tree, placement maps, wireway corridors, route drawings, bundle map", [
        "docs/harness/tools/ST185-harness.layout.json", "docs/harness/tools/placement_editor/seeds/*.json",
        "docs/harness/tools/corridors.json", "docs/harness/routes/*", "docs/harness/BUNDLE-MAP.html"]),
    ("BOM and buy lists: the project BOM, harness parts, links and prices, parts on hand, enclosure and fuse box parts", [
        "docs/sourcing/*.csv", "docs/sourcing/*.xlsx", "docs/enclosures/*.csv", "cad/fusebox/rev8/fusebox-parts-*.csv"]),
    ("ECU pins and fuse boxes: channel list, I/O table, fuse and relay seats, the fuse box spec", [
        "sot/*.csv", "XTREMEX-IO-TABLE.html", "cad/fusebox/src/spec.py"]),
    ("CAN bus: Link, switch panel and RealDash setup, the frame list, ID table and design pages", [
        "link_g4x_can_setup.json", "link_g4x_can_setup.lcs", "switchboard_frames.json", "link_g4x_realdash.xml",
        "bench/frames.py", "CAN-BUS-ID-ALLOCATION-TABLE.md", "CAN-BUS-MASTER-DESIGN.md", "ECUMASTER_SWITCHBOARD_SETUP.md"]),
    ("Tune: base map tables, limits, engine numbers and tune guides", [
        "tune/*.yaml", "tune/tables/*", "tune/docs/*"]),
    ("Specs: done criteria, sensor and actuator reference, wheel speed box, fuel system", [
        "docs/harness/redesign/SPEC.md", "docs/devices/*.md", "FUEL-SYSTEM.md"]),
]
# Dan P2 a (2026-12-22): Claude Code asks before any of these runs. Two server names: the connector as a cloud session
# names it, and as Claude Code names a claude.ai connector it fetches itself (code.claude.com/docs/en/permissions, MCP)
HD_EDIT_TOOLS = ["mcp__%s__%s" % (s, t) for s in ("harness_design", "claude_ai_harness_design")
                 for t in ("edit_document", "set_document_json", "edit_part_library", "set_part_library", "restore_revision")]
OPEN = {"docs/harness/tools/gen_tbh.py"}          # the .tbh's own builder: side work, never locked


def covered(root):
    out = {}
    for name, pats in GROUPS:
        for p in pats:
            for f in glob.glob(os.path.join(root, *p.split("/"))):
                rel = os.path.relpath(f, root).replace(os.sep, "/")
                if os.path.isfile(f) and rel not in OPEN and not os.path.basename(f).startswith("~$"):
                    out.setdefault(rel, name)
    return out


def digest(path):
    """the same fingerprint deliverable_lock.py records: text with LF line ends, a binary file as it is"""
    with open(path, "rb") as f:
        data = f.read()
    if b"\0" not in data[:8192]:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def split(text):
    d = json.loads(text)
    return {k: v for k, v in d.items() if k != "_history"}, d.get("_history", [])


def base_lock(root):
    """VERIFIED.lock where this branch left main, or None (no main here, or main has no lock yet)"""
    def git(*a):
        r = subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, encoding="utf-8")
        return r.stdout if r.returncode == 0 else None
    ref = (git("merge-base", "HEAD", "origin/main") or "").strip()
    return ref and git("show", "%s:%s" % (ref, LOCK)) or None


def check(root, base=None):
    path = os.path.join(root, LOCK)
    if not os.path.exists(path):
        return ["L1 %s is missing: the originals have no lock" % LOCK]
    with open(path, encoding="utf-8-sig") as f:
        locks, history = split(f.read())
    bad = []
    for rel, want in sorted(locks.items()):
        p = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(p):
            bad.append("L1 %s: locked, and it is gone" % rel)
        elif digest(p) != want:
            bad.append("L1 %s: locked, and it was changed" % rel)
    for rel, name in sorted(covered(root).items()):
        if rel not in locks:
            bad.append("L2 %s: not locked (%s). Lock it: deliverable_lock.py lock %s" % (rel, name.split(":")[0], rel))
    if base:
        old, old_history = split(base)
        new = [e for e in history if e not in old_history]
        for rel, was in sorted(old.items()):
            said = [e for e in new if e.get("action") == "unlock" and e.get("path") == rel and
                    str(e.get("owner_phrase", "")).strip()]
            if locks.get(rel) != was and not said:
                bad.append("L3 %s: its lock changed with no unlock entry in Dan's words" % rel)
    return bad


def ask_first(root):
    """L4: the ask-first rules for the harness.design edit tools are in the repo's Claude settings"""
    try:
        with open(os.path.join(root, ".claude", "settings.json"), encoding="utf-8") as f:
            ask = json.load(f).get("permissions", {}).get("ask", [])
    except (OSError, ValueError):
        ask = []
    return ["L4 .claude/settings.json: no ask-first rule for %s" % t for t in HD_EDIT_TOOLS if t not in ask]


def harness_design(names):
    """the online files against the record: a changed time stamp, a missing file (new ones are only named)"""
    with open(os.path.join(REPO, *HD_RECORD.split("/")), encoding="utf-8", newline="") as f:
        rec = {r["document_id"]: r for r in csv.DictReader(f)}
    now = {}
    for n in names:
        with open(n, encoding="utf-8") as f:
            d = json.load(f)
        for x in d.get("harnesses", []) + d.get("libraries", []):
            now[x.get("documentId") or x["libraryId"]] = x
    bad = 0
    for i, r in rec.items():
        x = now.get(i)
        if x is None:
            bad += 1
            print("GONE     %s (%s)" % (r["title"], i))
        elif x["updatedAt"] != r["last_changed"] or (x["title"] or "(untitled)") != r["title"]:
            bad += 1
            print("CHANGED  %s (%s): recorded %s, now %s" % (r["title"], i, r["last_changed"], x["updatedAt"]))
    for i in sorted(set(now) - set(rec)):
        print("new      %s (%s): not in the record yet" % (now[i]["title"], i))
    print("harness.design: %d of %d locked online file(s) changed or gone" % (bad, len(rec)))
    return 1 if bad else 0


def self_test():
    import tempfile
    bad = []

    def ok(what, cond):
        print(("ok   " if cond else "FAIL ") + what)
        if not cond:
            bad.append(what)
    with tempfile.TemporaryDirectory() as t:
        m = os.path.join(t, "docs", "harness", "MASTER-wirelist.csv")
        os.makedirs(os.path.dirname(m))

        def put(p, s):
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(s)
        rel = "docs/harness/MASTER-wirelist.csv"

        def lock(h, history=()):
            put(os.path.join(t, LOCK), json.dumps({rel: h, "_history": list(history)} if h else {"_history": list(history)}))
        put(m, "a,b\n1,2\n")
        ok("no lock file fails", check(t))
        one = digest(m)
        lock(one)
        base = json.dumps({rel: one, "_history": []})
        ok("locked and unchanged passes", check(t, base) == [])
        put(m, "a,b\r\n1,2\r\n")
        ok("Windows line ends pass", check(t, base) == [])
        put(m, "a,b\n1,3\n")
        ok("a changed locked file fails (L1)", [b[:2] for b in check(t, base)] == ["L1"])
        lock(digest(m))
        ok("a new lock with no words from Dan fails (L3)", [b[:2] for b in check(t, base)] == ["L3"])
        lock(digest(m), [{"action": "unlock", "path": rel, "owner_phrase": " "}])
        ok("an unlock entry with no words fails (L3)", [b[:2] for b in check(t, base)] == ["L3"])
        said = {"action": "unlock", "path": rel, "owner_phrase": "unlock the master for w1"}
        lock(None, [said])
        ok("lifted and not locked again fails (L2)", [b[:2] for b in check(t, base)] == ["L2"])
        lock(digest(m), [said])
        ok("lifted in Dan's words and locked again passes", check(t, base) == [])
        ok("an old unlock does not cover a new change (L3)",
           [b[:2] for b in check(t, json.dumps({rel: one, "_history": [said]}))] == ["L3"])
        os.remove(m)
        ok("a deleted locked file fails", "L1" in [b[:2] for b in check(t, base)])
        ok("no ask-first rules in the Claude settings fails (L4)", len(ask_first(t)) == len(HD_EDIT_TOOLS))
    ok("the repo's Claude settings ask before every harness.design edit tool", ask_first(REPO) == [])
    ok("the .tbh and its copies are in no locked group", not [p for p in covered(REPO) if "tbh" in p])
    ok("every pattern finds a file", not [p for _, ps in GROUPS for p in ps if not glob.glob(os.path.join(REPO, *p.split("/")))])
    print("check_locks --self-test: %s" % ("FAIL" if bad else "OK"))
    return 1 if bad else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--harness-design" in argv:
        return harness_design(argv[argv.index("--harness-design") + 1:])
    files = covered(REPO)
    if "--paths" in argv:
        print("\n".join(sorted(files)))
        return 0
    if "--list" in argv:
        for name, _ in GROUPS:
            mine = sorted(p for p, n in files.items() if n == name)
            print("%s (%d files)\n  %s" % (name, len(mine), "\n  ".join(mine)))
        return 0
    bad = check(REPO, base_lock(REPO)) + ask_first(REPO)
    for b in bad:
        print("FAIL " + b)
    if bad:
        print("check_locks: these are locked originals. Put the file back, or ask Dan to lift its lock for the one change "
              "(.claude/rules/locked-originals.md). Never edit VERIFIED.lock by hand.")
        return 1
    print("check_locks: OK, %d originals locked and unchanged" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
