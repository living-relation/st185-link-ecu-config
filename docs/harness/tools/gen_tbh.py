#!/usr/bin/env python
"""The whole car as ONE Twisted Builds Harness Designer file (.tbh), from the master (pilot; Dan K1 a, K2 a, K3 a, 2026-12-15).

The fork (github.com/living-relation/Twisted_Builds_Harness_Designer) has no connection limit, so every harness of the master
goes in one file, one schematic sheet per harness (K2 a). The harness.design documents are not read or changed: this is a
pilot beside them (K1 a). Like every wiring surface it is generated from the master and never hand-edited.

    python docs/harness/tools/gen_tbh.py <out dir>        write <out dir>/ST185-whole-car.tbh, then read it back and check it

What goes where (the fork's own file format: its docs/file-format.md, schema 4):
  - master connector end      -> connector; pins = every pin the master names for it (spare rows = cavity plugs)
  - OEM end                   -> factory connector (drawn dashed, left out of the BOM); the new wire into it is built
  - splice end                -> splice
  - terminal end              -> free end: flying lead (terminal_pn "flying lead ...") or ring terminal (every other lug)
  - resistor / diode end      -> a 2-pin connector carrying the part (K3 a workaround: the fork has no inline part type)
  - cable screen end          -> the cable's shield wire, ending on a bare free end "<cable> screen"
  - `cable` column            -> a cable (conductors + shield); bought when it has a cable_pn
  - wire length               -> lengthOverrideMm = the master est_length_mm (the layout tree is the length source, B8);
                                 the fork's layout view is not built in the pilot
  - INTEGRAL rows (bus bar copper, Dan N55 a) and removal rows are left out, as in every generator
  - mated pairs (DRB102 halves, RADLOK, terminator plugs) stay two connectors with no link (K3 a: the fork has no mate)
Each item sits on the sheet of the first harness (layout tree order) that uses it and is shown on every other sheet that
uses it (`alsoOn`), so a wire is drawn whole on its own harness's sheet.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_drawings as bd  # noqa: E402

OUT_NAME = "ST185-whole-car.tbh"
SCHEMA = 4
STAMP = "2026-12-15T00:00:00.000Z"          # fixed, so the same master gives the same file
ZIP_TIME = (2026, 12, 15, 0, 0, 0)
# master colour -> the fork's standard colour codes (src/app/ui/WireColors.cpp); a shield is drawn silver
COLOURS = {"Red": "RED", "White": "WHT", "Black": "BLK", "Yellow": "YEL", "Blue": "BLU", "Orange": "ORN", "Green": "GRN",
           "Brown": "BRN", "Violet": "VIO", "Grey": "GRY", "Gray": "GRY", "Pink": "PNK", "Tan": "TAN", "Shield": "#b8b8b8"}
INLINE = ("resistor", "diode")
PIN_ROW = 20          # schematic grid: a connector row
GAP = 60


def awg(g):
    """master gauge text -> the fork's gauge: "1/0" is AWG 0; no gauge (cable screens) -> mm2 0, which the fork's
    Problems panel lists as missing instead of showing a wrong size."""
    if not g:
        return {"system": "mm2", "value": 0}
    return {"system": "awg", "value": 0 if g == "1/0" else int(g)}


def wire_type(pn):
    """J1128-TXL-20-WHITE -> J1128-TXL, M22759/16-18-9 -> M22759/16, BC-1/0-RED -> BC; '' -> ''."""
    if not pn or pn == "INTEGRAL":
        return ""
    if pn.startswith("BC-"):
        return "BC"
    m = re.match(r"(.+?)-(?:\d+|1/0)(?:-|$)", pn)
    return m.group(1) if m else pn


def end_key(r, s):
    return r[s + "_type"], r[s + "_id"]


class Build:
    def __init__(self, rows, order):
        self.rows = rows
        self.order = order
        self.names = bd.plain_names(rows)
        self.connectors = {}      # id -> connector dict (pins in a dict until the end)
        self.splices = {}
        self.free = {}
        self.wires = []
        self.cables = collections.OrderedDict()
        self.uses = collections.defaultdict(list)     # item id -> harnesses that use it, in first-use order
        self.skipped = collections.Counter()

    # ------------------------------------------------------------------ ends
    def connector(self, r, s, factory=False, inline=None):
        i = r[s + "_id"]
        c = self.connectors.get(i)
        if c is None:
            notes = [x for x in (r[s + "_housing_extra"], "master id " + i) if x]
            if inline:
                notes.append("Inline %s drawn as a 2-pin connector (K3 a: the fork has no inline part type)." % inline)
            c = {"id": i, "label": self.names.get(i, i), "partNumber": "" if factory else r[s + "_housing_pn"],
                 "manufacturer": "", "description": r[s + "_name"] if r[s + "_name"] != self.names.get(i, i) else "",
                 "gender": "none", "notes": " ".join(notes), "backshellPartNumber": "", "strainReliefPartNumber": "",
                 "pins": {}}
            if factory:
                c["factory"] = True
            self.connectors[i] = c
        p = r[s + "_pin"] or "1"
        pin = c["pins"].get(p)
        if pin is None:
            pin = c["pins"][p] = {"id": "%s:%s" % (i, p), "label": p, "circuitText": "", "terminalPartNumber": "",
                                  "sealPartNumber": "", "isCavityPlug": False, "plugPartNumber": "", "notes": ""}
        tpn = r[s + "_terminal_pn"]
        if r["wire_id"]:
            if tpn and not factory and not inline:
                pin["terminalPartNumber"] = tpn
            pin["circuitText"] = pin["circuitText"] or r[s + "_desc"]
        else:                                   # a spare cavity row: sealing plug, no wire
            pin["isCavityPlug"] = True
            pin["plugPartNumber"] = tpn
            pin["notes"] = r[s + "_desc"]
        if factory and r[s + "_note"]:
            pin["notes"] = r[s + "_note"]
        return {"type": "pin", "connectorId": i, "pinId": pin["id"]}

    def splice(self, r, s):
        i = r[s + "_id"]
        self.splices.setdefault(i, {"id": i, "label": self.names.get(i, i), "partNumber": ""})
        return {"type": "splice", "spliceId": i}

    def free_end(self, i, kind, label, tpn=""):
        self.free.setdefault(i, {"id": i, "kind": kind, "label": label, "terminalPartNumber": tpn})
        return {"type": "free", "freeEndId": i}

    def end(self, r, s):
        t, i = end_key(r, s)
        h = r["harness"]
        if i and h not in self.uses[i]:
            self.uses[i].append(h)
        if t == "connector":
            return self.connector(r, s)
        if t == "OEM":
            return self.connector(r, s, factory=True)
        if t in INLINE:
            return self.connector(r, s, inline=t)
        if t == "splice":
            return self.splice(r, s)
        if t == "terminal":
            tpn = r[s + "_terminal_pn"]
            if tpn.startswith("flying lead"):
                return self.free_end(i, "flyingLead", self.names.get(i, i))
            return self.free_end(i, "ringTerminal", self.names.get(i, i), "" if tpn == "TBD" else tpn)
        if t == "cable screen":
            return self.free_end("%s-screen" % i, "bare", "%s screen" % self.names.get(i, i))
        raise SystemExit("gen_tbh: unknown end type %r (%s %s)" % (t, r["wire_id"], s))

    # ------------------------------------------------------------------ rows
    def run(self):
        n = collections.Counter()
        for r in self.rows:
            if not r["wire_id"]:                       # spare cavity on a connector
                if r["from_type"] in ("connector", "OEM"):
                    self.end(r, "from")
                continue
            if bd.is_integral(r):
                self.skipped["INTEGRAL (bus bar copper, no wire to cut)"] += 1
                continue
            a, b = self.end(r, "from"), self.end(r, "to")
            n[r["harness"]] += 1
            w = {"id": r["wire_id"], "name": r["wire_label"] or r["circuit"], "endA": a, "endB": b,
                 "baseColor": COLOURS.get(r["colour"], ""), "stripeColor": "", "gauge": awg(r["gauge_awg"]),
                 "wireTypeId": wire_type(r["wire_pn"]), "routeSegmentIds": [],
                 "circuitId": "%s-%03d" % (r["harness"], n[r["harness"]])}
            if r["est_length_mm"]:
                w["lengthOverrideMm"] = float(r["est_length_mm"])
            self.wires.append(w)
            if r["cable"]:
                c = self.cables.setdefault(r["cable"], {"id": r["cable"], "label": r["cable"], "wireIds": [],
                                                        "shieldWireId": "", "partNumber": r["cable_pn"], "notes": ""})
                if "cable screen" in (r["from_type"], r["to_type"]) and not c["shieldWireId"]:
                    c["shieldWireId"] = w["id"]
                else:
                    c["wireIds"].append(w["id"])
        cables = []
        for c in self.cables.values():
            if len(c["wireIds"]) < 2:                 # the fork needs two conductors or more
                self.skipped["cable with one conductor, wires kept loose: " + c["id"]] += 1
                continue
            bought = bool(c["partNumber"])
            cables.append({"id": c["id"], "label": c["label"], "wireIds": c["wireIds"], "twisted": False,
                           "shieldWireId": c["shieldWireId"], "source": "bought" if bought else "built",
                           "partNumber": c["partNumber"], "shieldPartNumber": "", "notes": c["notes"]})
        self.cable_list = cables

    # ------------------------------------------------------------------ schematic
    def schematic(self):
        sheets = [{"id": "s%d" % k, "name": h} for k, h in enumerate(self.order, 1)]
        sid = {h: "s%d" % k for k, h in enumerate(self.order, 1)}
        cursor = collections.defaultdict(lambda: [0.0, 0.0, 0.0])   # sheet -> next y in each column
        placements = {}

        def spot(i, h, height, col):
            y = cursor[h][col]
            cursor[h][col] += height + GAP
            return {"x": (0, 900, 1800)[col], "y": y}

        def items():
            big = sorted(self.connectors.values(), key=lambda c: -len(c["pins"]))
            for c in big:
                inline = "Inline " in c["notes"]
                yield c["id"], 40 + PIN_ROW * len(c["pins"]), 1 if inline else None
            for i in self.splices:
                yield i, 30, 1
            for i in self.free:
                yield i, 30, 1

        # connectors alternate left / right per sheet, biggest first; splices, free ends and inline parts in the middle
        side = collections.Counter()
        for i, height, col in items():
            hs = [h for h in self.order if h in self.uses.get(i, ())] or self.order[:1]
            if i.endswith("-screen"):
                hs = [h for h in self.order if h in self.uses.get(i[:-len("-screen")], ())] or self.order[:1]
            pos = {}
            for h in hs:
                c = col
                if c is None:
                    c = 0 if side[h] % 2 == 0 else 2
                    side[h] += 1
                pos[h] = spot(i, h, height, c)
            home = hs[0]
            p = {"x": pos[home]["x"], "y": pos[home]["y"], "collapsed": False, "maxVisibleRows": 0, "sheet": sid[home]}
            if len(hs) > 1:
                p["alsoOn"] = {sid[h]: pos[h] for h in hs[1:]}
            placements[i] = p
        return {"sheets": sheets, "placements": placements, "notes": []}

    # ------------------------------------------------------------------ library (approximate wire ODs)
    def library(self):
        types = sorted({w["wireTypeId"] for w in self.wires if w["wireTypeId"]})
        out = []
        for t in types:
            gauges = sorted({w["gauge"]["value"] for w in self.wires if w["wireTypeId"] == t and w["gauge"]["system"] == "awg"})
            ods = []
            for g in gauges:
                key = "1/0" if g == 0 else str(g)
                od = bd.BC_OD.get(key) if t == "BC" else bd.OD.get(g)
                if od:
                    ods.append({"gauge": {"system": "awg", "value": g}, "odMm": od})
            out.append({"id": t, "name": t, "approximate": True, "outerDiameters": ods})
        return {"wireTypes": out, "sleevings": [], "connectorParts": [], "pinParts": []}

    # ------------------------------------------------------------------ file
    def entries(self):
        conns = []
        for c in self.connectors.values():
            c = dict(c)
            c["pins"] = [c["pins"][k] for k in sorted(c["pins"], key=bd.pin_sort)]
            conns.append(c)
        harness = {"name": "ST185 whole car (pilot)", "description": "Every harness of the ST185 master in one file, one "
                   "schematic sheet per harness. Generated by docs/harness/tools/gen_tbh.py from MASTER-wirelist.csv; "
                   "do not edit by hand.", "partNumber": "", "revision": "", "author": "DG", "units": "mm",
                   "settings": {"lengthRoundingIncrementMm": 1, "packingFactor": 0.7, "serviceLoopPercent": 0,
                                "sleevingDiameterMarginPercent": 10, "stripAllowanceMm": {}, "twistTakeUpPercent": 5,
                                "wasteFactorSleevingPercent": 5, "wasteFactorWirePercent": 5}}
        return {
            "manifest.json": {"appVersion": "gen_tbh", "createdAt": STAMP, "modifiedAt": STAMP, "schemaVersion": SCHEMA},
            "harness.json": harness,
            "connectors.json": conns,
            "wires.json": self.wires,
            "cables.json": self.cable_list,
            "splices.json": list(self.splices.values()),
            "freeEnds.json": list(self.free.values()),
            "layout.json": {"nodes": [], "segments": [], "notes": [], "accessories": []},
            "schematic.json": self.schematic(),
            "library.json": self.library(),
            "bom.json": {"extras": []},
        }


def write(entries, path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, json.dumps(entries[name], indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    data = buf.getvalue()
    if os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    with open(path, "wb") as f:
        f.write(data)
    return True


def check(path, rows):
    """Read the file back and compare it with the master: every wire, its two ends, gauge, colour and length."""
    with zipfile.ZipFile(path) as z:
        e = {n: json.loads(z.read(n)) for n in z.namelist()}
    wires = {w["id"]: w for w in e["wires.json"]}
    pins = {(c["id"], p["id"]): p for c in e["connectors.json"] for p in c["pins"]}
    bad = []
    built = [r for r in rows if r["wire_id"] and not bd.is_integral(r)]
    for r in built:
        w = wires.get(r["wire_id"])
        if w is None:
            bad.append("%s: missing" % r["wire_id"])
            continue
        for s, k in (("from", "endA"), ("to", "endB")):
            t, i = end_key(r, s)
            x = w[k]
            got = x.get("connectorId") or x.get("spliceId") or x.get("freeEndId")
            want = "%s-screen" % i if t == "cable screen" else i
            if got != want:
                bad.append("%s %s: %s, master %s" % (r["wire_id"], s, got, want))
            if x["type"] == "pin" and pins[(got, x["pinId"])]["label"] != (r[s + "_pin"] or "1"):
                bad.append("%s %s pin: %s, master %s" % (r["wire_id"], s, x["pinId"], r[s + "_pin"]))
        if r["est_length_mm"] and w.get("lengthOverrideMm") != float(r["est_length_mm"]):
            bad.append("%s length" % r["wire_id"])
        if w["gauge"] != awg(r["gauge_awg"]) or w["baseColor"] != COLOURS.get(r["colour"], ""):
            bad.append("%s gauge / colour" % r["wire_id"])
    if len(wires) != len(built):
        bad.append("%d wires in the file, %d in the master" % (len(wires), len(built)))
    for c in e["connectors.json"]:
        if not 1 <= len(c["pins"]) <= 999:
            bad.append("%s: %d pins (the fork takes 1-999)" % (c["id"], len(c["pins"])))
    return e, bad


def main(argv):
    if len(argv) != 1:
        raise SystemExit(__doc__)
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    rows = bd.master_rows()
    order = bd.load(os.path.join(HERE, "ST185-harness.layout.json"))["harnesses"]
    missing = sorted({r["harness"] for r in rows} - set(order))
    order = order + missing
    b = Build(rows, order)
    b.run()
    path = os.path.join(out, OUT_NAME)
    changed = write(b.entries(), path)
    e, bad = check(path, rows)
    per = collections.Counter(r["harness"] for r in rows if r["wire_id"] and not bd.is_integral(r))
    print("%s %s: %d sheets, %d connectors (%d factory, %d inline parts), %d splices, %d free ends, %d wires, %d cables" % (
        "wrote" if changed else "unchanged", path, len(order), len(e["connectors.json"]),
        sum(1 for c in e["connectors.json"] if c.get("factory")),
        sum(1 for c in e["connectors.json"] if "Inline " in c["notes"]), len(e["splices.json"]), len(e["freeEnds.json"]),
        len(e["wires.json"]), len(e["cables.json"])))
    print("  wires per sheet: " + ", ".join("%s %d" % (h, per[h]) for h in order))
    for k, v in sorted(b.skipped.items()):
        print("  left out: %s (%d)" % (k, v))
    if bad:
        print("gen_tbh: the file does not match the master:\n  " + "\n  ".join(bad[:40]))
        return 1
    print("  read back: every master wire, end, pin, gauge, colour and length matches")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
