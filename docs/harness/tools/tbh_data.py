#!/usr/bin/env python
"""The .tbh's OWN copies of the wiring data (Dan 2026-12-22, DECISIONS "Originals locked; the .tbh has its own copies").

The originals are locked (tools/check_locks.py). The Twisted Builds Harness file (.tbh) is built from its own unlocked
copies under docs/harness/tbh/data/, kept at the same path below that folder as the original has in the repo, and nothing
outside docs/harness/tbh/ ever reads them. A copy may differ from its original on purpose: that is a SOFT WARNING here,
never a failure, and every difference is one row of the single log docs/harness/tbh/TBH-DIFFERENCES.csv.

    python docs/harness/tools/tbh_data.py            compare copies with originals and warn, always exit 0
    python docs/harness/tools/tbh_data.py --gate     the same, and FAIL when a .tbh file changed and the log was not brought
                                                     up to date with it (tools/check_all.py, so every pull request)
    python docs/harness/tools/tbh_data.py --log      bring the log up to date (new rows, changed values, a difference that is
                                                     gone becomes `closed`; no row is ever dropped) and stamp it with the
                                                     fingerprint of the .tbh files it was checked against
    python docs/harness/tools/tbh_data.py --build    after an edit to a copy: rebuild the .tbh's own wire lists, bundle map
                                                     and BOM from its copies, build the .tbh (gen_tbh.py), and log
    python docs/harness/tools/tbh_data.py --save F   take in a .tbh saved in the Harness Designer app (file F), and log
    python docs/harness/tools/tbh_data.py --watch F  keep running: after every save of F in the app, write its log beside it
                                                     (<F's folder>/TBH-DIFFERENCES.csv), or the repo's log for the repo's file
    python docs/harness/tools/tbh_data.py --reason TBH-007 "why"     fill in the reason of one row
    python docs/harness/tools/tbh_data.py --self-test

A save in the app changes the .tbh itself, not the copies: each such edit is a row `made_by` app, its `original` column the
value the copies give. gen_tbh.py will not write over those edits until they are in the copies (or --overwrite-app-edits).

The repo's own tools do the building: load() runs their code with its folder set to the copies, so there is no second
version of a tool to keep in step, and the originals are never written.
"""
import csv
import datetime
import difflib
import glob
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import types
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
TBH = os.path.join(REPO, "docs", "harness", "tbh")
DATA = os.path.join(TBH, "data")
LOG = os.path.join(TBH, "TBH-DIFFERENCES.csv")
TBH_FILE = os.path.join(TBH, "ST185-harness-set.tbh")
TBH_REL = "docs/harness/tbh/ST185-harness-set.tbh"
STAMP = "CHECKED"            # the id of the log's first row: what the log was last checked against
COLS = ["id", "status", "first_logged", "last_changed", "list", "made_by", "file", "item", "field", "original", "tbh",
        "reason"]
NO_REASON = "TBD - say why"
OVERWRITE = "--overwrite-app-edits"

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
    # .tbh only, no original (Dan 2026-12-28): each is one "(whole file)" row of the log
    ("Factory wires at the splice points", "factory-wires.csv", ("id",), "hand"),
    ("Factory parts those wires reach", "factory-parts.csv", ("id",), "hand"),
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
        hs = hashlib.sha256()
        for p in (mod.MASTER, os.path.join(REPO, *rel.split("/"))):
            with open(p, "rb") as fh:
                hs.update(fh.read().replace(b"\r\n", b"\n"))
        hs.update(name.encode())
        return hs.hexdigest()[:16]
    mod.wirelist_digest = digest
    return mod


def build(argv=()):
    if stop_overwrite(argv):
        sys.exit(1)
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
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen_tbh.py")] + [a for a in argv if a == OVERWRITE])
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


# ---- a .tbh saved in the app ----

def sha(p):
    """fingerprint of a file; text with LF line ends, so a Windows checkout gives the same one"""
    with open(p, "rb") as f:
        data = f.read()
    if b"\0" not in data[:8192]:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def fingerprint(paths):
    hs = hashlib.sha256()
    for name, p in sorted(paths):
        hs.update(("%s %s\n" % (name, sha(p) if os.path.exists(p) else "missing")).encode())
    return hs.hexdigest()[:16]


def tbh_print(tbh=TBH_FILE):
    """the fingerprint of every .tbh file: the .tbh itself (or the working copy `tbh`), its copies, the car outline"""
    out = []
    for d, _, names in os.walk(TBH):
        for n in names:
            p = os.path.join(d, n)
            if p not in (LOG, TBH_FILE) and not n.startswith(("~$", ".")) and n != "README.md":
                out.append((os.path.relpath(p, TBH).replace(os.sep, "/"), p))
    return fingerprint(out + [("ST185-harness-set.tbh", tbh)])


def originals_print():
    return fingerprint([(rel, os.path.join(REPO, *rel.split("/"))) for _, pat, _, _ in LISTS for rel in files(pat)])


def solid(v):
    """a .tbh value without its empty parts: the app writes every field, the generator only the filled ones"""
    if isinstance(v, dict):
        v = {k: solid(x) for k, x in v.items()}
        return {k: x for k, x in v.items() if x not in ("", None, [], {}) and x is not False and not (x == 0 and x is not True)}
    if isinstance(v, list):
        return [solid(x) for x in v]
    return round(v, 3) + 0.0 if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def entries_of(p):
    with zipfile.ZipFile(p) as z:
        return {n: json.loads(z.read(n)) if n.endswith(".json") else hashlib.sha256(z.read(n)).hexdigest()[:16]
                for n in z.namelist()}


def app_diffs(want, have):
    """the edits in a .tbh saved in the app: `have` = its entries, `want` = the entries the .tbh's copies give"""
    out = []
    for n in sorted(set(want) | set(have)):
        if n == "manifest.json":          # the app's version and save time
            continue
        a, b = (flat_json(solid(x.get(n, {})), (n.replace(".json", ""),)) for x in (want, have))
        for k in list(a) + [k for k in b if k not in a]:
            if a.get(k) != b.get(k):
                out.append(("TBH drawing (saved in the app)", "app", TBH_REL, k[0], k[1], a.get(k, "(none)"), b.get(k, "(none)")))
    return out


def saved_in_app(rows, tbh=TBH_FILE):
    """the .tbh is not the file gen_tbh.py last wrote"""
    st = stamp(rows)
    return bool(st) and st["reason"].split(" ")[-1] != sha(tbh)[:16]


def app_edits(rows, tbh=TBH_FILE):
    if not saved_in_app(rows, tbh):
        return []
    sys.path.insert(0, HERE)
    import gen_tbh
    want = {n: json.loads(json.dumps(v)) if n.endswith(".json") else hashlib.sha256(v).hexdigest()[:16]
            for n, v in gen_tbh.expected().items()}
    return app_diffs(want, entries_of(tbh))


def stop_overwrite(argv):
    """True (with the reason printed) when building would wipe edits saved in the app"""
    left = [] if OVERWRITE in argv else app_edits(read_log())
    if left:
        print("STOP: the .tbh holds %d edit(s) saved in the app that its copies do not have yet, first: %s %s %s -> %s. "
              "Put them in the copies first, or add %s to drop them." % ((len(left),) + left[0][3:] + (OVERWRITE,)))
    return bool(left)


# ---- the log ----

def stamp(rows):
    return next((r for r in rows if r["id"] == STAMP), None)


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
    rows, changed = [dict(r) for r in rows if r["id"] != STAMP], 0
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
                                        NO_REASON if made != "built" else "follows from a hand-made difference"])))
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


def today():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def update_log(tbh=TBH_FILE, log=LOG, built=False):
    """bring the log up to date with the .tbh and its copies as they are now, and stamp it. built = gen_tbh.py just wrote
    the .tbh. Returns (all differences, rows added or changed)."""
    old = read_log(log) or read_log()
    st = stamp(old)
    made = sha(tbh)[:16] if built or not st else st["reason"].split(" ")[-1]
    diffs = differences() + ([] if built else app_edits(old, tbh))
    rows, n = merge_log(old, diffs, today())
    new = dict(zip(COLS, [STAMP, "checked", today(), today(), "What this log was checked against", "", "docs/harness/tbh/",
                          "%d open difference(s)" % len(diffs), "fingerprint", originals_print(), tbh_print(tbh),
                          "the .tbh as gen_tbh.py last built it: " + made]))
    if st:
        new["first_logged"] = st["first_logged"]
        if all(new[c] == st[c] for c in ("item", "original", "tbh", "reason")):
            new["last_changed"] = st["last_changed"]
    write_log([new] + rows, log)
    return diffs, n


def gate(log, diffs, prints, base_ids=()):
    """what blocks a pull request: (failures, warnings). prints = (originals, .tbh files) fingerprints as they are now"""
    st = stamp(log)
    stale = merge_log(log, diffs, "")[1]
    lost = sorted(set(base_ids) - {r["id"] for r in log})
    bad, soft = [], []
    if lost:
        bad.append("rows are gone from the log: %s. A row is closed, never deleted" % ", ".join(lost[:8]))
    if not st or st["tbh"] != prints[1]:
        bad.append("a .tbh file changed and docs/harness/tbh/TBH-DIFFERENCES.csv was not updated with it: run "
                   "python docs/harness/tools/tbh_data.py --log and commit the log")
    elif stale and st["original"] == prints[0]:
        bad.append("%d difference(s) are missing from the log or were edited in it by hand: run tbh_data.py --log" % stale)
    elif stale:
        soft.append("an original changed since the last .tbh save: %d row(s) of the log are behind. The next .tbh save (or "
                    "tbh_data.py --log) brings them in" % stale)
    return bad, soft


def base_ids():
    """the row ids of the log on main (none when main or its log can't be read here)"""
    r = subprocess.run(["git", "-C", REPO, "show", "origin/main:docs/harness/tbh/TBH-DIFFERENCES.csv"], capture_output=True,
                       text=True, encoding="utf-8")
    return [x["id"] for x in csv.DictReader(io.StringIO(r.stdout))] if r.returncode == 0 else []


def report(hard):
    log = read_log()
    diffs = differences() + app_edits(log)
    count = {}
    for d in diffs:
        count[d[0]] = count.get(d[0], 0) + 1
    if not diffs:
        print("tbh_data: every .tbh copy matches its original")
    else:
        warn("the .tbh differs from the originals in %d place(s) (%s). All listed in docs/harness/tbh/TBH-DIFFERENCES.csv; "
             "the originals are not changed." % (len(diffs), ", ".join("%s %d" % kv for kv in count.items())))
    bad, soft = gate(log, diffs, (originals_print(), tbh_print()), base_ids())
    for x in soft:
        warn(x)
    blank = [r["id"] for r in log if r["status"] == "open" and r["reason"] == NO_REASON]
    if blank:
        warn("no reason written for %s%s" % (", ".join(blank[:8]), " ..." if len(blank) > 8 else ""))
    if not saved_in_app(log):
        r = subprocess.run([sys.executable, os.path.join(HERE, "gen_tbh.py"), "--check"], capture_output=True, text=True)
        if r.returncode:
            warn("the .tbh is behind its own copies: run tbh_data.py --build")
    for x in bad:
        print(("FAIL " if hard else "WARN ") + x)
    if not bad:
        print("tbh_data: the difference log is up to date with the .tbh files")
    return 1 if hard and bad else 0


def watch(f, once=False):
    """after every save of f, bring its log up to date: the log beside it, or the repo's log for the repo's own .tbh"""
    f = os.path.abspath(f)
    log = LOG if os.path.normcase(f) == os.path.normcase(TBH_FILE) else os.path.join(os.path.dirname(f), os.path.basename(LOG))
    print("watching %s\nlog: %s" % (f, log), flush=True)
    seen = None
    while True:
        try:
            st = os.stat(f)
            now = (st.st_mtime_ns, st.st_size)
            if now != seen and (once or time.time() - st.st_mtime > 1):      # one second old: the app is done writing
                diffs, n = update_log(f, log)
                seen = now
                print("%s  saved: %d open difference(s), %d new or changed in the log" % (
                    time.strftime("%Y-%m-%d %H:%M:%S"), len(diffs), n), flush=True)
        except (OSError, zipfile.BadZipFile, ValueError) as e:       # half written, or the log is open in Excel: next round
            print("%s  not yet: %s" % (time.strftime("%H:%M:%S"), e), flush=True)
        if once:
            return 0
        time.sleep(2)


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
    stm = {**dict.fromkeys(COLS, ""), "id": STAMP, "original": "o1", "tbh": "t1"}
    one = [stm] + merge_log([], d, "2026-01-01")[0]
    ok("gate: a log up to date passes", gate(one, d, ("o1", "t1")) == ([], []))
    ok("gate: a .tbh file changed without the log fails", len(gate(one, d, ("o1", "t2"))[0]) == 1)
    ok("gate: a .tbh change with no new difference still needs the stamp", len(gate([stm], [], ("o1", "t2"))[0]) == 1)
    ok("gate: a log with no stamp fails", len(gate(one[1:], d, ("o1", "t1"))[0]) == 1)
    ok("gate: a row edited by hand fails", len(gate([stm, {**one[1], "tbh": "99"}], d, ("o1", "t1"))[0]) == 1)
    ok("gate: a deleted row fails", len(gate(one, d, ("o1", "t1"), ["TBH-001", "TBH-000"])[0]) == 1)
    ok("gate: only an original changed is a warning", [len(x) for x in gate([stm], d, ("o2", "t1"))] == [0, 1])
    w = {"wires.json": [{"id": "w1", "gauge": 20, "note": ""}, {"id": "w2", "gauge": 18}], "manifest.json": {"at": 1}}
    ok("app save with no edit: no difference, whatever its order, empty fields and save time", app_diffs(w, {
        "wires.json": [{"id": "w2", "gauge": 18.0, "leadA": "", "twist": 0}, {"id": "w1", "gauge": 20}],
        "manifest.json": {"at": 2}}) == [])
    ok("app save with one edit: one difference", [x[3:] for x in app_diffs(w, {
        "wires.json": [{"id": "w1", "gauge": 22}, {"id": "w2", "gauge": 18}]})] == [("wires / w1", "gauge", "20.0", "22.0")])
    # (check_wiring.py names the folder only to leave it out of its one-master rule)
    outside = [p for p in files("docs/harness/**/*.py", REPO) if "tbh" not in p
               and not p.endswith("check_wiring.py")] + ["docs/sourcing/build_project_bom.py"]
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
    if "--watch" in argv:
        return watch(argv[argv.index("--watch") + 1])
    if "--save" in argv:
        f = argv[argv.index("--save") + 1]
        entries_of(f)                        # a file that is no .tbh stops here
        shutil.copyfile(f, TBH_FILE)
    if "--build" in argv:
        build(argv)                          # gen_tbh.py logs its own save
    elif "--save" in argv or "--log" in argv:
        print("tbh_data: log up to date, %d row(s) added or changed" % update_log()[1])
    return report("--gate" in argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
