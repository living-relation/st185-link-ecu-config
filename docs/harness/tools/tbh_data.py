#!/usr/bin/env python
"""The .tbh's OWN copies of the wiring data (Dan 2026-12-22, DECISIONS "Originals locked; the .tbh has its own copies").

The originals are locked (tools/check_locks.py). The Twisted Builds Harness file (.tbh) is built from its own unlocked
copies under docs/harness/tbh/data/, kept at the same path below that folder as the original has in the repo, and nothing
outside docs/harness/tbh/ ever reads them. A copy may differ from its original on purpose: that is a SOFT WARNING here,
never a failure, and every difference is one row of the single log docs/harness/tbh/TBH-DIFFERENCES.csv.

    python docs/harness/tools/tbh_data.py            compare copies with originals, warn, always exit 0 (tools/check_all.py)
    python docs/harness/tools/tbh_data.py --log      the same, and bring the log up to date (new rows, changed values, a
                                                     difference that is gone becomes `closed`; no row is ever dropped)
    python docs/harness/tools/tbh_data.py --build    after an edit to a copy: rebuild the .tbh's own wire lists, bundle map
                                                     and BOM from its copies, build the .tbh, then --log
    python docs/harness/tools/tbh_data.py --reason TBH-007 "why"     fill in the reason of one row
    python docs/harness/tools/tbh_data.py --self-test

The repo's own tools do the building: load() runs their code with its folder set to the copies, so there is no second
version of a tool to keep in step, and the originals are never written.
"""
import csv
import datetime
import difflib
import glob
import io
import json
import os
import subprocess
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
TBH = os.path.join(REPO, "docs", "harness", "tbh")
DATA = os.path.join(TBH, "data")
LOG = os.path.join(TBH, "TBH-DIFFERENCES.csv")
COLS = ["id", "status", "first_logged", "last_changed", "list", "made_by", "file", "item", "field", "original", "tbh",
        "reason"]
NO_REASON = "TBD - say why"

# (plain name, path or pattern from the repo root, key columns of a CSV, made_by): `hand` = edited in the copy, `built` =
# rebuilt from the hand copies by --build, so its differences follow from a hand one
LISTS = [
    ("Master wire list", "docs/harness/MASTER-wirelist.csv", ("harness", "wire_id", "from_id", "from_pin"), "hand"),
    ("ECU channel list", "sot/channels.csv", ("owner", "channel", "conn", "pin"), "hand"),
    ("Fuse and relay seats", "sot/fuse-relay-map.csv", ("bank", "position"), "hand"),
    ("Layout tree", "docs/harness/tools/ST185-harness.layout.json", None, "hand"),
    ("Placement map", "docs/harness/tools/placement_editor/seeds/*.json", None, "hand"),
    ("Wireway corridors", "docs/harness/tools/corridors.json", None, "hand"),
    ("Route drawing", "docs/harness/routes/*.html", None, "hand"),
    ("Circuit plan", "docs/harness/circuit-plan.md", None, "hand"),
    ("Harness parts list", "docs/sourcing/harness-parts.csv", ("part_number",), "hand"),
    ("Buy links and prices", "docs/sourcing/bom-links.csv", ("pn",), "hand"),
    ("Parts on hand", "docs/sourcing/te-on-hand-bom.csv", ("pn", "description"), "hand"),
    ("Machined parts list", "docs/sourcing/mech-extra.csv", ("assembly", "item"), "hand"),
    ("Factory reference parts", "docs/sourcing/reference-parts.csv", ("area", "item"), "hand"),
    ("Enclosure parts list", "docs/enclosures/*-bom.csv", ("item",), "hand"),
    ("Switch panel pin map", "docs/enclosures/csb3-hd34-pinmap.csv", ("cavity",), "hand"),
    ("Fuse box parts list", "cad/fusebox/rev8/fusebox-parts-*.csv", ("group", "item", "part_number"), "hand"),
    ("Wire list per harness", "docs/harness/wirelists/*.csv", ("Wire", "From", "From Pin"), "built"),
    ("BOM and shopping list", "docs/sourcing/PROJECT-BOM.csv", ("section", "assembly", "part_number"), "built"),
]
# views of the lists above (spreadsheet twins, the bundle map page): copied and rebuilt, not compared, their data is logged
# from the list it comes from
TWINS = ["docs/harness/BUNDLE-MAP.html", "docs/harness/wirelists/*.xlsx", "docs/sourcing/PROJECT-BOM.xlsx"]


def files(pattern, *roots):
    """repo-relative paths matching the pattern in any of the roots (originals, copies)"""
    out = set()
    for root in roots or (REPO, DATA):
        out |= {os.path.relpath(f, root).replace(os.sep, "/") for f in glob.glob(os.path.join(root, *pattern.split("/")))}
    return sorted(out)


def path(rel):
    """the .tbh's own copy of a repo file"""
    return os.path.join(DATA, *rel.split("/"))


def load(rel, argv=(), **override):
    """run a repo tool's code as a module whose own folder is the .tbh's data folder: every file it finds from its own
    place is then the .tbh's copy. `override` sets names in it after it ran."""
    real = os.path.join(REPO, *rel.split("/"))
    name = os.path.splitext(os.path.basename(rel))[0]
    mod = types.ModuleType(name)
    mod.__file__ = path(rel)
    with open(real, encoding="utf-8") as f:
        code = compile(f.read(), real, "exec")
    old_argv, old_path = sys.argv, list(sys.path)
    sys.argv = [mod.__file__] + list(argv)
    sys.modules[name] = mod
    try:
        exec(code, mod.__dict__)
    finally:
        sys.argv, sys.path[:] = old_argv, old_path
    mod.__dict__.update(override)
    return mod


def build_drawings():
    """tools/build_drawings.py on the .tbh's copies"""
    rel = "docs/harness/tools/build_drawings.py"
    mod = load(rel)

    def digest(H, name):          # the original reads its own script beside its data; the script itself stays in tools/
        import hashlib
        hs = hashlib.sha256()
        for p in (mod.MASTER, os.path.join(REPO, *rel.split("/"))):
            with open(p, "rb") as fh:
                hs.update(fh.read().replace(b"\r\n", b"\n"))
        hs.update(name.encode())
        return hs.hexdigest()[:16]
    mod.wirelist_digest = digest
    return mod


def build():
    bd = build_drawings()
    for h in bd.own_harnesses():
        H = bd.Harness(h)
        for name in bd.wirelist_harnesses(H):
            bd.write_wirelist_csv(H, name)
            bd.write_wirelist(H, name)
    bm = load("docs/harness/tools/build_bundle_map.py", HERE=HERE)       # its page template stays in tools/
    with open(bm.OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(bm.build()[1])
    bom, sheet = path("docs/sourcing/PROJECT-BOM.csv"), path("docs/sourcing/PROJECT-BOM.xlsx")
    old = read(bom), open(sheet, "rb").read()
    load("docs/sourcing/build_project_bom.py")                           # writes its CSV and spreadsheet as it runs
    if read(bom) == old[0]:                                              # same BOM: keep the spreadsheet (its time stamp)
        with open(sheet, "wb") as f:
            f.write(old[1])
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen_tbh.py")])
    if r.returncode:
        sys.exit(r.returncode)


# ---- compare ----

def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return f.read().replace("\r\n", "\n")


def flat_csv(text, keys):
    """{(item, column): value}; two rows with the same key get #2, #3"""
    out, seen = {}, {}
    for r in csv.DictReader(io.StringIO(text)):
        item = " / ".join(r.get(k) or "-" for k in keys)
        seen[item] = seen.get(item, 0) + 1
        if seen[item] > 1:
            item += " #%d" % seen[item]
        out[(item, "(row)")] = "present"
        for k, v in r.items():
            out[(item, k or "(extra)")] = v if isinstance(v, str) else json.dumps(v)
    return out


def flat_json(v, at=()):
    """{(item, field): value}: item = the path down to the last name, a list of plain numbers or words is one value"""
    if isinstance(v, dict) and v:
        out = {}
        for k, x in v.items():
            out.update(flat_json(x, at + (str(k),)))
        return out
    if isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v):
        out, seen = {}, {}
        for n, x in enumerate(v):
            k = str(x["id"]) if isinstance(x, dict) and "id" in x else \
                "|".join(x[:2]) if isinstance(x, list) and len(x) > 2 and all(isinstance(q, str) for q in x[:2]) else str(n)
            seen[k] = seen.get(k, 0) + 1
            out.update(flat_json(x, at + (k if seen[k] == 1 else "%s #%d" % (k, seen[k]),)))
        return out
    return {(" / ".join(at[:-1]) or "(top)", at[-1] if at else "(all)"): v if isinstance(v, str) else json.dumps(v)}


def text_diffs(a, b):
    """changed stretches of a text file, as (item, field, original, tbh)"""
    a, b = a.split("\n"), b.split("\n")
    for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            yield "line %d" % (i + 1), "text", "\n".join(a[i:j])[:500], "\n".join(b[k:m])[:500]


def compare(rel, keys, orig=None, copy=None):
    """every difference between the original and the .tbh's copy, as (item, field, original, tbh)"""
    a, b = orig or os.path.join(REPO, *rel.split("/")), copy or path(rel)
    if not os.path.exists(a) or not os.path.exists(b):
        gone = "(file is missing)"
        return [("(whole file)", "", "present" if os.path.exists(a) else gone, "present" if os.path.exists(b) else gone)]
    a, b = read(a), read(b)
    if a == b:
        return []
    if not rel.endswith((".csv", ".json")):
        return list(text_diffs(a, b))
    if rel.endswith(".csv"):
        a, b = flat_csv(a, keys), flat_csv(b, keys)
    else:
        a, b = flat_json(json.loads(a)), flat_json(json.loads(b))
    out = []
    for k in list(a) + [k for k in b if k not in a]:
        x, y = a.get(k), b.get(k)
        if x == y:
            continue
        if rel.endswith(".csv") and k[1] != "(row)" and ((k[0], "(row)") in a) != ((k[0], "(row)") in b):
            if not (x or y):
                continue         # a whole row added or gone: its filled cells are logged, its blank ones are not
        out.append((k[0], k[1], "(none)" if x is None else x, "(none)" if y is None else y))
    return out or [("(whole file)", "", "same data", "row order or layout differs")]


def differences():
    out = []
    for name, pattern, keys, made in LISTS:
        for rel in files(pattern):
            out += [(name, made, rel) + d for d in compare(rel, keys)]
    return out


# ---- the log ----

def read_log(p=LOG):
    if not os.path.exists(p):
        return []
    return list(csv.DictReader(io.StringIO(read(p))))


def write_log(rows, p=LOG):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def merge_log(rows, diffs, today):
    """the log brought up to date with the differences of today; returns (rows, number of rows added or changed)"""
    rows, changed = [dict(r) for r in rows], 0
    open_rows = {(r["file"], r["item"], r["field"]): r for r in rows if r["status"] == "open"}
    top = max([int(r["id"].split("-")[1]) for r in rows] or [0])
    now = set()
    for name, made, rel, item, field, x, y in diffs:
        now.add((rel, item, field))
        r = open_rows.get((rel, item, field))
        if r is None:
            top += 1
            changed += 1
            rows.append(dict(zip(COLS, ["TBH-%03d" % top, "open", today, today, name, made, rel, item, field, x, y,
                                        NO_REASON if made == "hand" else "follows from a hand-made difference"])))
        elif (r["original"], r["tbh"]) != (x, y):
            r["original"], r["tbh"], r["last_changed"] = x, y, today
            changed += 1
    for k, r in open_rows.items():
        if k not in now:
            r["status"], r["last_changed"] = "closed", today
            changed += 1
    return rows, changed


def warn(msg):
    if os.environ.get("GITHUB_ACTIONS"):
        print("::warning title=TBH copies::" + msg)
    print("WARN (soft, never fails): " + msg)


def report(diffs, log):
    hand = [d for d in diffs if d[1] == "hand"]
    count = {}
    for d in diffs:
        count[d[0]] = count.get(d[0], 0) + 1
    if not diffs:
        print("tbh_data: every .tbh copy matches its original")
    else:
        warn("the .tbh's own copies differ from the originals in %d place(s), %d of them edited by hand (%s). All listed in "
             "docs/harness/tbh/TBH-DIFFERENCES.csv; the originals are not changed." % (
                 len(diffs), len(hand), ", ".join("%s %d" % kv for kv in count.items())))
    stale = merge_log(log, diffs, "")[1]
    if stale:
        warn("%d difference(s) not in the log yet, or logged with an old value: run tbh_data.py --log" % stale)
    blank = [r["id"] for r in log if r["status"] == "open" and r["reason"] == NO_REASON]
    if blank:
        warn("no reason written for %s%s" % (", ".join(blank[:8]), " ..." if len(blank) > 8 else ""))
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen_tbh.py"), "--check"], capture_output=True, text=True)
    if r.returncode:
        warn("the .tbh is behind its own copies: run tbh_data.py --build")


def self_test():
    import tempfile
    bad = []

    def ok(what, cond):
        print(("ok   " if cond else "FAIL ") + what)
        if not cond:
            bad.append(what)
    with tempfile.TemporaryDirectory() as t:
        def put(n, s):
            p = os.path.join(t, n)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(s)
            return p
        a = put("a.csv", "id,gauge,note\nw1,20,\nw2,18,x\n")
        k = ("id",)
        ok("same file: no difference", compare("m.csv", k, a, a) == [])
        ok("CRLF copy is the same file", compare("m.csv", k, a, put("b.csv", read(a).replace("\n", "\r\n"))) == [])
        ok("one changed cell is one difference", compare("m.csv", k, a, put("c.csv", "id,gauge,note\nw1,22,\nw2,18,x\n"))
           == [("w1", "gauge", "20", "22")])
        ok("an added row is listed", ("w3", "(row)", "(none)", "present") in
           compare("m.csv", k, a, put("d.csv", "id,gauge,note\nw1,20,\nw2,18,x\nw3,20,\n")))
        ok("a missing row is listed", ("w2", "(row)", "present", "(none)") in
           compare("m.csv", k, a, put("e.csv", "id,gauge,note\nw1,20,\n")))
        ok("rows in another order are flagged", len(compare("m.csv", k, a, put("f.csv", "id,gauge,note\nw2,18,x\nw1,20,\n"))) == 1)
        ok("a missing copy is flagged", len(compare("m.csv", k, a, os.path.join(t, "none.csv"))) == 1)
        j = put("a.json", '{"nodes": {"N1": {"mm": [1, 2]}}, "segments": [["N1", "N2", 100]]}')
        ok("a moved point is one difference", compare("m.json", None, j, put(
            "b.json", '{"nodes": {"N1": {"mm": [1, 5]}}, "segments": [["N1", "N2", 100]]}')) ==
           [("nodes / N1", "mm", "[1, 2]", "[1, 5]")])
        ok("a changed line of text is one difference", len(compare("m.md", None, put("a.md", "x\ny\nz"), put("b.md", "x\nq\nz"))) == 1)
    d = [("Master wire list", "hand", "m.csv", "w1", "gauge", "20", "22")]
    log, n = merge_log([], d, "2026-01-01")
    ok("a new difference is logged with an id", n == 1 and log[0]["id"] == "TBH-001" and log[0]["status"] == "open")
    log[0]["reason"] = "kept"
    ok("an unchanged difference changes nothing", merge_log(log, d, "2026-01-02")[1] == 0)
    log, n = merge_log(log, [d[0][:6] + ("24",)], "2026-01-02")
    ok("a new value keeps the reason and first date", log[0]["tbh"] == "24" and log[0]["reason"] == "kept"
       and log[0]["first_logged"] == "2026-01-01" and len(log) == 1)
    log, n = merge_log(log, [], "2026-01-03")
    ok("a difference that is gone is closed, not dropped", len(log) == 1 and log[0]["status"] == "closed")
    log, n = merge_log(log, d, "2026-01-04")
    ok("the same difference again gets a new row", [r["id"] for r in log] == ["TBH-001", "TBH-002"])
    outside = [p for p in files("docs/harness/**/*.py", REPO) if "tbh" not in p] + ["docs/sourcing/build_project_bom.py"]
    ok("no other tool reads the .tbh's copies", not [p for p in outside if "tbh/data" in read(os.path.join(REPO, p))])
    print("tbh_data --self-test: %s" % ("FAIL" if bad else "OK"))
    return 1 if bad else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--reason" in argv:
        i, why = argv[argv.index("--reason") + 1:][:2]
        log = read_log()
        hit = [r for r in log if r["id"] == i]
        if not hit:
            print("no row %s in the log" % i)
            return 1
        hit[0]["reason"] = why
        write_log(log)
        return 0
    if "--build" in argv:
        build()
    diffs = differences()
    if "--build" in argv or "--log" in argv:
        log, n = merge_log(read_log(), diffs, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"))
        write_log(log)
        print("tbh_data: log up to date, %d row(s) added or changed" % n)
    report(diffs, read_log())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
