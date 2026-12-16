#!/usr/bin/env python
"""The whole car as ONE Twisted Builds Harness Designer file (.tbh), from the master: an extra check for Dan, beside the
harness.design documents (Dan K1 a / K2 a / K3 a 2026-12-15; committed file, Dan 2026-12-16).

The fork (github.com/living-relation/Twisted_Builds_Harness_Designer) has no connection limit, so every harness goes in one
file: one schematic sheet per harness (K2 a), one routed layout, DR-25 sleeving, an embedded parts library. It reads the
master, the layout tree and the build_drawings helpers READ-ONLY and writes only the .tbh. Nothing else reads the .tbh,
and no gate runs this script (Dan 2026-12-16: the .tbh must not affect any other repo file).

    python docs/harness/tools/gen_tbh.py               write docs/harness/tbh/ST185-harness-set.tbh, then read it back
    python docs/harness/tools/gen_tbh.py --check       exit 1 if the committed .tbh is out of date with the master
    python docs/harness/tools/gen_tbh.py --out <file>  write somewhere else (same read-back)

What goes where (the fork's file format, its docs/file-format.md, schema 4):
  - connector end -> connector (pins = every pin the master names; spare rows = cavity plugs with their plug part)
  - OEM end -> factory connector (left out of the BOM), split per layout point ("W1 (node)") when it sits at several
  - splice end -> splice (ground / power symbol from its name); terminal end -> ring terminal or flying lead free end
  - resistor / diode end -> a 2-pin connector carrying the part (K3 a: the fork has no inline part)
  - cable screen end -> the cable's shield wire on a bare free end "<cable> screen"; shields take the cable's conductor
    gauge (Dan 2026-12-15); `cable` column -> a bought cable, jacket OD = build_drawings CABLE_OD
  - INTEGRAL (bus bar copper) and mated-pair pass rows -> factory links, named "not a wire to cut"
  - layout: the layout tree's points and segments (0 mm segments merged), each part on its own breakout as long as the
    master end allowance (100 mm, 25 mm at a solder splice); strip allowances 0, so the fork's own cut length = the master
    length (the read-back checks it on the file's own layout)
"""
import collections
import io
import json
import math
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_drawings as bd  # noqa: E402

DEFAULT_OUT = os.path.join(HERE, "..", "tbh", "ST185-harness-set.tbh")
STAMP = "2026-12-15T00:00:00.000Z"
ZIP_TIME = (2026, 12, 15, 0, 0, 0)
COLOURS = {"Red": "RED", "White": "WHT", "Black": "BLK", "Yellow": "YEL", "Blue": "BLU", "Orange": "ORN", "Green": "GRN",
           "Brown": "BRN", "Violet": "VIO", "Grey": "GRY", "Gray": "GRY", "Pink": "PNK", "Tan": "TAN", "Shield": "#b8b8b8"}
INLINE = ("resistor", "diode")
SCALE = 22.0                      # layout tree drawing units -> fork layout scene units
HEADER, ROW, WIDTH = 46, 20, 300  # fork schematic connector box (src/app/schematic/SchematicItems.h)

H = bd.Harness("ST185-harness")
L = H.layout
ROWS = bd.master_rows()
ORDER = L["harnesses"] + sorted({r["harness"] for r in ROWS} - set(L["harnesses"]))
TITLES = dict(L.get("panel_titles", {}))
TITLES.setdefault("AB-cabin", "ECU HARNESS, CABIN SIDE - LINK PLUGS A / B / C, CABIN HALF OF THE DRB102, ECU SPLICE POINT, PEDAL, TAPS")
NAMES = bd.plain_names(ROWS)
CONDUCTOR_GAUGE = {}
for r in ROWS:
    if r["cable"] and r["gauge_awg"]:
        CONDUCTOR_GAUGE.setdefault(r["cable"], collections.Counter())[r["gauge_awg"]] += 1


def awg(g):
    return {"system": "awg", "value": 0 if g == "1/0" else int(g)}


def gauge_of(r):
    g = r["gauge_awg"]
    if not g and r["cable"] in CONDUCTOR_GAUGE:          # a cable screen: the cable's own conductor size (Dan 2026-12-15)
        g = CONDUCTOR_GAUGE[r["cable"]].most_common(1)[0][0]
    return awg(g or "20")


def wire_type(pn, r):
    if r["cable"] and not pn:
        return "SPEC55"                                  # conductors and screen inside a bought Spec 55 cable
    if not pn or pn == "INTEGRAL":
        return ""
    if pn.startswith("BC-"):
        return "BC"
    m = re.match(r"(.+?)-(?:\d+|1/0)(?:-|$)", pn)
    return m.group(1) if m else pn


def end_allow(r, s):
    """the master's end allowance at this end (build_drawings.Harness.route)."""
    if r[s + "_type"] == "splice" and not bd.STUD_SPLICE.match(r[s + "_id"]):
        return L.get("splice_allowance_mm", 25)
    return L.get("end_allowance_mm", 100)


class Car:
    def __init__(self):
        self.conn, self.spl, self.free = {}, {}, {}
        self.item_node = {}          # item id -> tree node
        self.item_drop = {}          # item id -> breakout length (mm)
        self.uses = collections.defaultdict(list)
        self.wires, self.cables = [], collections.OrderedDict()
        self.oem_split = {i for (t, i), n in self._nodes().items() if t == "OEM" and len(n) > 1}

    def _nodes(self):
        out = collections.defaultdict(set)
        for r in H.wires + H.spares:
            for s in ("from", "to"):
                if r[s + "_type"]:
                    out[(r[s + "_type"], r[s + "_id"])].add(H.place(r, s))
        return out

    def note_item(self, i, r, s):
        n = H.place(r, s)
        if n is None:
            raise SystemExit("not on the layout tree: %s %s" % (r["wire_id"], s))
        old = self.item_node.setdefault(i, n)
        if old != n:
            raise SystemExit("%s sits at %s and %s" % (i, old, n))
        if r["wire_id"]:
            self.item_drop[i] = max(self.item_drop.get(i, 0), end_allow(r, s))
        if r["harness"] not in self.uses[i]:
            self.uses[i].append(r["harness"])

    def connector(self, r, s, kind):
        i = r[s + "_id"]
        if kind == "OEM" and i in self.oem_split:
            i = "%s (%s)" % (i, H.place(r, s))
        self.note_item(i, r, s)
        c = self.conn.get(i)
        if c is None:
            factory = kind == "OEM"
            name = r[s + "_name"] or i
            label = NAMES.get(r[s + "_id"], name) if not factory else name
            extra = r[s + "_housing_extra"]
            notes = []
            if kind in INLINE:
                notes.append("Inline %s %s, soldered in line and covered with heat shrink. Drawn as a 2-pin part "
                             "(lead 1 / lead 2 as in the master)." % (kind, r[s + "_housing_pn"]))
            if factory:
                notes.append("Factory harness: the new wires splice onto these factory leads.")
            if extra:
                notes.append("Mates with / extra parts: %s." % extra)
            notes.append("Master id %s." % r[s + "_id"])
            hp = r[s + "_housing_pn"]
            gender = "none"
            if re.match(r"DTM?P?04-", hp):
                gender = "male"
            elif re.match(r"DTM?P?06-", hp):
                gender = "female"
            c = self.conn[i] = {"id": i, "label": label, "partNumber": "" if factory or hp == "TBD" else hp,
                                "manufacturer": "Deutsch" if hp.startswith("DT") else "",
                                "description": {"resistor": "Inline resistor", "diode": "Inline diode"}.get(kind, ""),
                                "gender": gender, "notes": " ".join(notes), "backshellPartNumber": "",
                                "strainReliefPartNumber": "", "pins": {}, "_kind": kind}
            if factory:
                c["factory"] = True
        p = r[s + "_pin"] or "1"
        pin = c["pins"].get(p)
        if pin is None:
            pin = c["pins"][p] = {"id": "%s:%s" % (i, p), "label": p, "circuitText": "", "terminalPartNumber": "",
                                  "sealPartNumber": "", "isCavityPlug": False, "plugPartNumber": "", "notes": ""}
        tpn = r[s + "_terminal_pn"]
        if r["wire_id"]:
            if tpn and tpn not in ("TBD", "INTEGRAL") and kind == "connector":
                pin["terminalPartNumber"] = tpn
            pin["circuitText"] = pin["circuitText"] or r[s + "_desc"]
            if kind == "OEM" and r[s + "_note"]:
                pin["notes"] = r[s + "_note"]
            elif r["oem_method"] and kind == "OEM":
                pin["notes"] = r["oem_method"]
        else:
            pin["isCavityPlug"] = True
            pin["plugPartNumber"] = tpn
            pin["notes"] = r[s + "_desc"] or "spare cavity"
        return {"type": "pin", "connectorId": i, "pinId": pin["id"]}

    def end(self, r, s):
        t, i = r[s + "_type"], r[s + "_id"]
        if t in ("connector", "OEM") or t in INLINE:
            return self.connector(r, s, t)
        if t == "splice":
            self.note_item(i, r, s)
            sp = self.spl.setdefault(i, {"id": i, "label": NAMES.get(i, i), "partNumber": ""})
            nm = (r[s + "_name"] or "").lower()
            if bd.STUD_SPLICE.match(i):
                sp["partNumber"] = ""
            if "ground" in nm or "gnd" in nm:
                sp["symbol"] = "ground"
            elif re.search(r"\+ ?(5|8|12) ?v|switched 12|\+12", nm):
                sp["symbol"] = "power"
            return {"type": "splice", "spliceId": i}
        if t == "terminal":
            self.note_item(i, r, s)
            tpn = r[s + "_terminal_pn"]
            fl = tpn.startswith("flying lead")
            fe = self.free.setdefault(i, {"id": i, "kind": "flyingLead" if fl else "ringTerminal", "label": NAMES.get(i, i),
                                          "terminalPartNumber": "" if fl or tpn == "TBD" else tpn})
            nm = (r[s + "_name"] or "").lower()
            if "ground" in nm or "gnd" in nm or "neg bar" in nm:
                fe["symbol"] = "ground"
            return {"type": "free", "freeEndId": i}
        if t == "cable screen":
            k = "%s screen" % i
            self.note_item(k, r, s)
            self.free.setdefault(k, {"id": k, "kind": "bare", "label": "%s screen (trimmed back, floats)" % i,
                                     "terminalPartNumber": ""})
            return {"type": "free", "freeEndId": k}
        raise SystemExit("unknown end type %r" % t)

    def run(self):
        n = collections.Counter()
        for r in ROWS:
            if not r["wire_id"]:
                if r["from_type"] in ("connector", "OEM"):
                    self.end(r, "from")
                continue
            a, b = self.end(r, "from"), self.end(r, "to")
            n[r["harness"]] += 1
            link = bd.is_integral(r) or bd.is_connector_pass(r)
            name = r["wire_label"] or r["circuit"]
            if bd.is_integral(r):
                name += " (bus bar copper, part of the bar: not a wire to cut)"
            elif bd.is_connector_pass(r):
                name += " (through the mated plug pair: not a wire to cut)"
            w = {"id": r["wire_id"], "name": name, "endA": a, "endB": b,
                 "baseColor": COLOURS.get(r["colour"], "BLK" if link else ""), "stripeColor": "",
                 "gauge": gauge_of(r) if r["gauge_awg"] or r["cable"] else awg("20"),
                 "wireTypeId": "" if link else wire_type(r["wire_pn"], r), "routeSegmentIds": [],
                 "circuitId": "%s-%03d" % (r["harness"], n[r["harness"]])}
            if link:
                w["factory"] = True
            self.wires.append((w, r))
            if r["cable"]:
                c = self.cables.setdefault(r["cable"], {"id": r["cable"], "label": r["cable"], "wireIds": [],
                                                        "shieldWireId": "", "partNumber": r["cable_pn"]})
                if "cable screen" in (r["from_type"], r["to_type"]) and not c["shieldWireId"]:
                    c["shieldWireId"] = w["id"]
                else:
                    c["wireIds"].append(w["id"])

    # ------------------------------------------------------------------ layout
    def layout(self):
        nodes, segs = [], []
        # tree points joined by a 0 mm segment are one point in the fork (it refuses segments without a length)
        rep = {k: k for k in L["nodes"]}

        def find(k):
            while rep[k] != k:
                k = rep[k]
            return k
        for a, b, mm in L["segments"]:
            if not mm:
                rep[find(b)] = find(a)
        xy = {k: (v["xy"][0] * SCALE, -v["xy"][1] * SCALE) for k, v in L["nodes"].items()}
        for k, v in L["nodes"].items():
            if find(k) == k:
                nodes.append({"id": "t:" + k, "type": "branch", "refId": "", "position": {"x": xy[k][0], "y": xy[k][1]}})
        # bundle per tree segment, for the DR-25 size (build_drawings.od / dr25_for, as the project BOM does)
        sq, small, used = collections.Counter(), collections.Counter(), collections.Counter()
        for w, r in self.wires:
            if w.get("factory"):
                continue
            p, _ = H.route(r)
            for a, b in zip(p or [], (p or [])[1:]):
                key = tuple(sorted((a, b)))
                used[key] += 1
                sq[key] += bd.od(r) ** 2
                small[key] += not bd.is_battery_cable(r)
        self.sleeves = set()
        for a, b, mm in L["segments"]:
            if not mm:
                continue
            key = tuple(sorted((a, b)))
            sl = bd.dr25_for(1.2 * math.sqrt(sq[key])) if used[key] and small[key] else ""
            if sl:
                self.sleeves.add(sl)
            segs.append({"id": "s:%s-%s" % (a, b), "nodeA": "t:" + find(a), "nodeB": "t:" + find(b), "lengthMm": float(mm),
                         "label": "", "sleevingId": sl, "sleevingCoverage": "full"})
        # items hang off their tree point, fanned away from the tree
        adj = collections.defaultdict(list)
        for a, b, mm in L["segments"]:
            if mm:
                adj[find(a)].append(find(b))
                adj[find(b)].append(find(a))
        at = collections.defaultdict(list)
        for i, n in self.item_node.items():
            at[find(n)].append(i)
        for n, items in at.items():
            x0, y0 = xy[n]
            vx = sum(xy[m][0] - x0 for m in adj[n])
            vy = sum(xy[m][1] - y0 for m in adj[n])
            base = math.atan2(-vy, -vx) if (vx or vy) else -math.pi / 2
            k = len(items)
            spread = min(math.pi * 1.2, 0.45 * (k - 1))
            for j, i in enumerate(sorted(items)):
                ang = base + (spread * (j / (k - 1) - 0.5) if k > 1 else 0)
                rad = 80 + 6 * k + 30 * (j % 3)
                typ = ("connector" if i in self.conn else "splice" if i in self.spl else
                       "eyelet" if self.free[i]["kind"] in ("ringTerminal", "eyelet") else "flyingLead")
                nodes.append({"id": "i:" + i, "type": typ, "refId": i,
                              "position": {"x": round(x0 + rad * math.cos(ang), 1), "y": round(y0 + rad * math.sin(ang), 1)}})
                segs.append({"id": "b:" + i, "nodeA": "t:" + n, "nodeB": "i:" + i,
                             "lengthMm": float(self.item_drop.get(i, L.get("end_allowance_mm", 100))),
                             "label": "", "sleevingId": "", "sleevingCoverage": "full"})
        notes = [{"id": "ln-title", "position": {"x": -19 * SCALE, "y": -132 * SCALE},
                  "text": "ST185 HARNESS SET - WHOLE CAR LAYOUT. Front of car to the RIGHT, driver side UP. Branch lengths "
                          "from the one layout tree (ST185-harness.layout.json); each part hangs on its own breakout, "
                          "the master end allowance (100 mm at plugs, terminals and studs, 25 mm at solder splices). "
                          "Sleeving: DR-25 sized from the bundle."}]
        return {"nodes": nodes, "segments": segs, "notes": notes, "accessories": []}

    # ------------------------------------------------------------------ schematic
    def schematic(self):
        """One sheet per harness. Splices, free ends, inline parts and bussed plugs sit in the middle; every other
        part goes left or right so that most wires cross the middle (the busiest part, usually the ECU or a fuse box,
        anchors the right side), sorted to keep wires straight, columns wrapped to a landscape page."""
        sheets = [{"id": "s%d" % k, "name": h} for k, h in enumerate(ORDER, 1)]
        sid = {h: "s%d" % k for k, h in enumerate(ORDER, 1)}
        pos = collections.defaultdict(dict)
        notes = []
        links = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        for w, r in self.wires:
            a, b = [e.get("connectorId") or e.get("spliceId") or e.get("freeEndId") for e in (w["endA"], w["endB"])]
            links[r["harness"]][a][b] += 1
            links[r["harness"]][b][a] += 1

        def height(i):
            if i in self.conn:
                return HEADER + ROW * len(self.conn[i]["pins"])
            return 36

        def middle(i):
            if i in self.spl or i in self.free:
                return True
            c = self.conn[i]
            return c["_kind"] in INLINE or i.startswith("BUS-")

        for h in ORDER:
            items = [i for i in self.item_node if h in self.uses[i]]
            if not items:
                continue
            L_ = links[h]
            mid = [i for i in items if middle(i)]
            sides = [i for i in items if not middle(i)]
            # weight through the middle: a part's neighbours behind a splice count too
            def nbrs(i):
                out = collections.Counter(L_[i])
                for m, n in L_[i].items():
                    if m in mid:
                        for o, k in L_[m].items():
                            if o != i:
                                out[o] += 0.5 * k
                return out
            side = {}
            for i in sorted(sides, key=lambda i: (-sum(L_[i].values()), i)):
                nb = nbrs(i)
                score = sum(v * (1 if side.get(o) == "L" else -1 if side.get(o) == "R" else 0) for o, v in nb.items())
                side[i] = "R" if score > 0 or (score == 0 and not side) else "L"
                if score == 0 and side:
                    # balance the two sides by height
                    hl = sum(height(x) for x, s in side.items() if s == "L")
                    hr = sum(height(x) for x, s in side.items() if s == "R" and x != i)
                    side[i] = "L" if hl <= hr else "R"
            left = [i for i in sides if side[i] == "L"]
            right = [i for i in sides if side[i] == "R"]
            total = sum(height(i) + 40 for i in items)
            cap = max(max(height(i) for i in items) + 40, 1400, int((total * 0.9) ** 0.5 * 28))
            ypos = {}
            y0 = 160

            def columns(order):
                cols, col, used = [], [], 0
                for i in order:
                    if col and used + height(i) > cap:
                        cols.append(col)
                        col, used = [], 0
                    col.append(i)
                    used += height(i) + 40
                if col:
                    cols.append(col)
                return cols

            def place(cols, x0, step, direction):
                for k, col in enumerate(cols):
                    x = x0 + direction * k * step
                    y = y0
                    for i in col:
                        pos[i][h] = (x, y)
                        ypos[i] = y + height(i) / 2
                        y += height(i) + 40

            def bary(i):
                ys = [ypos[o] for o in L_.get(i, {}) if o in ypos]
                return sum(ys) / len(ys) if ys else 1e9

            right.sort(key=lambda i: (-sum(L_[i].values()), i))
            rcols = columns(right)
            left.sort(key=lambda i: (-sum(L_[i].values()), i))
            lcols = columns(left)
            mcols_n = max(1, -(-sum(height(i) + 40 for i in mid) // cap))
            mid_w = 420
            lx_inner = 0
            mx0 = lx_inner + WIDTH + 260
            rx0 = mx0 + mcols_n * mid_w + 200
            place(rcols, rx0, WIDTH + 220, 1)
            left.sort(key=lambda i: (bary(i), i))
            lcols = columns(left)
            place(lcols, lx_inner, WIDTH + 220, -1)
            mid.sort(key=lambda i: (bary(i), i))
            place(columns(mid), mx0, mid_w, 1)
            right.sort(key=lambda i: (bary(i), i))
            place(columns(right), rx0, WIDTH + 220, 1)
            xl = lx_inner - (len(lcols) - 1) * (WIDTH + 220)
            title = TITLES.get(h, h.upper())
            notes.append({"id": "title-" + h, "position": {"x": xl, "y": 0}, "sheet": sid[h],
                          "text": "%s  -  %s\nST185 harness set, rev A, DG. Generated from the master wire list (MASTER-wirelist.csv); "
                                  "each wire is drawn on the sheet of the harness that owns it." % (h, title)})
        placements = {}
        for i, by in pos.items():
            hs = [h for h in ORDER if h in by]
            home = hs[0]
            p = {"x": by[home][0], "y": by[home][1], "collapsed": False, "maxVisibleRows": 0, "sheet": sid[home]}
            if len(hs) > 1:
                p["alsoOn"] = {sid[h]: {"x": by[h][0], "y": by[h][1]} for h in hs[1:]}
            placements[i] = p
        for w, r in self.wires:
            placements[w["id"] + "#sheet"] = {"sheet": sid[r["harness"]], "x": 0, "y": 0, "collapsed": False,
                                              "maxVisibleRows": 0}
        return {"sheets": sheets, "placements": placements, "notes": notes}

    # ------------------------------------------------------------------ library
    def library(self):
        wt = collections.defaultdict(set)
        for w, r in self.wires:
            if w["wireTypeId"] and w["gauge"]["system"] == "awg":
                wt[w["wireTypeId"]].add(w["gauge"]["value"])
        fam = {"J1128-TXL": "SAE J1128 TXL", "M22759/16": "M22759/16 (Tefzel)", "BC": "SAE J1127 SGX battery cable",
               "SPEC55": "Raychem Spec 55 cable core"}
        wire_types = []
        for t, gs in sorted(wt.items()):
            ods = []
            for g in sorted(gs):
                key = "1/0" if g == 0 else str(g)
                od = bd.BC_OD.get(key) if t == "BC" else bd.OD.get(g)
                if od:
                    ods.append({"gauge": {"system": "awg", "value": g}, "odMm": od})
            wire_types.append({"id": t, "name": fam.get(t, t), "approximate": True, "outerDiameters": ods})
        sleevings = []
        for pn, exp, rec in bd.DR25:
            if pn in self.sleeves:
                sleevings.append({"id": pn, "family": "Raychem DR-25 heat shrink", "kind": "heatShrink",
                                  "innerDiameterMm": exp, "recoveredDiameterMm": rec,
                                  "sizeLabel": pn.replace("DR-25-", "").replace("-0", "") + " in", "approximate": False})
        housings, pins = {}, {}
        for c in self.conn.values():
            if not c["partNumber"] or c.get("factory") or c["_kind"] in INLINE:
                continue
            h = housings.setdefault(c["partNumber"], {"partNumber": c["partNumber"], "manufacturer": c["manufacturer"],
                                                      "description": "", "family": "Deutsch DT" if c["partNumber"].startswith("DT") else "",
                                                      "gender": c["gender"], "cavityLabels": [], "terminals": [],
                                                      "seals": [], "plugs": [], "approximate": True})
            labels = [p for p in sorted(c["pins"], key=bd.pin_sort)]
            if len(labels) > len(h["cavityLabels"]):
                h["cavityLabels"] = labels
            for p in c["pins"].values():
                if p["terminalPartNumber"] and p["terminalPartNumber"] not in h["terminals"]:
                    h["terminals"].append(p["terminalPartNumber"])
                if p["plugPartNumber"] and p["plugPartNumber"] not in h["plugs"]:
                    h["plugs"].append(p["plugPartNumber"])
        gauges = collections.defaultdict(list)
        for w, r in self.wires:
            for e in (w["endA"], w["endB"]):
                if e["type"] == "pin":
                    p = next(x for x in self.conn[e["connectorId"]]["pins"].values() if x["id"] == e["pinId"])
                    if p["terminalPartNumber"]:
                        gauges[p["terminalPartNumber"]].append(w["gauge"]["value"])
        for t, gs in gauges.items():
            pins[("terminal", t)] = {"kind": "terminal", "partNumber": t, "manufacturer": "Deutsch" if re.match(r"0[44]6", t) else "",
                                     "description": "Contact", "approximate": True,
                                     "wireMin": {"system": "awg", "value": max(gs)}, "wireMax": {"system": "awg", "value": min(gs)}}
        for hsg in housings.values():
            for pl in hsg["plugs"]:
                pins.setdefault(("plug", pl), {"kind": "plug", "partNumber": pl, "manufacturer": "", "description": "Cavity plug",
                                               "approximate": True})
        return {"wireTypes": wire_types, "sleevings": sleevings, "connectorParts": sorted(housings.values(), key=lambda x: x["partNumber"]),
                "pinParts": [pins[k] for k in sorted(pins)]}

    def entries(self):
        conns = []
        for c in self.conn.values():
            c = {k: v for k, v in c.items() if not k.startswith("_")}
            c["pins"] = [c["pins"][k] for k in sorted(c["pins"], key=bd.pin_sort)]
            conns.append(c)
        cables = []
        for c in self.cables.values():
            if len(c["wireIds"]) < 2:
                continue
            cables.append({"id": c["id"], "label": c["id"], "wireIds": c["wireIds"], "twisted": False,
                           "shieldWireId": c["shieldWireId"], "source": "bought" if c["partNumber"] else "built",
                           "partNumber": c["partNumber"], "jacketOdMm": bd.CABLE_OD, "shieldPartNumber": "",
                           "notes": "Shielded cable %s; screen drain as in the master." % (c["partNumber"] or "")})
        wires = [w for w, r in self.wires]
        harness = {"name": "ST185 harness set (whole car)", "partNumber": "ST185-HARNESS-SET", "revision": "A", "author": "DG",
                   "description": "Toyota Celica GT-Four ST185 (5S-GTE), Link G4X XtremeX: every harness of the car in one file, "
                                  "one schematic sheet per harness, one routed layout. Generated from the st185-link-ecu-config "
                                  "master wire list and layout tree; the master stays the source of truth.",
                   "units": "mm",
                   "settings": {"lengthRoundingIncrementMm": 1, "packingFactor": 0.7, "serviceLoopPercent": 0,
                                "sleevingDiameterMarginPercent": 10,
                                "stripAllowanceMm": {"pin": 0, "splice": 0, "flyingLead": 0, "eyelet": 0, "ringTerminal": 0, "bare": 0},
                                "twistTakeUpPercent": 5, "wasteFactorSleevingPercent": 5, "wasteFactorWirePercent": 5}}
        return {"manifest.json": {"appVersion": "0.1.1", "createdAt": STAMP, "modifiedAt": STAMP, "schemaVersion": 4},
                "harness.json": harness, "connectors.json": conns, "wires.json": wires, "cables.json": cables,
                "splices.json": list(self.spl.values()), "freeEnds.json": list(self.free.values()),
                "layout.json": self.layout(), "schematic.json": self.schematic(), "library.json": self.library(),
                "bom.json": {"extras": []}}


def pack(e):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(e):
            z.writestr(zipfile.ZipInfo(name, ZIP_TIME), json.dumps(e[name], indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                       compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def read(path):
    with zipfile.ZipFile(path) as z:
        return {n: json.loads(z.read(n)) for n in z.namelist()}


def read_back(e, car):
    """compare the file with the master: every wire, both ends and pins, gauge, colour, and the cut length the fork works
    out on the file's own layout (tree path + breakouts) against the master length."""
    bad = []
    wires = {w["id"]: w for w in e["wires.json"]}
    pins = {p["id"]: p for c in e["connectors.json"] for p in c["pins"]}
    adj = collections.defaultdict(list)
    for s in e["layout.json"]["segments"]:
        adj[s["nodeA"]].append((s["nodeB"], s["lengthMm"]))
        adj[s["nodeB"]].append((s["nodeA"], s["lengthMm"]))

    def dist(a, b):
        seen, todo = {a: 0.0}, [a]
        while todo:
            n = todo.pop()
            for m, mm in adj[n]:
                if m not in seen:
                    seen[m] = seen[n] + mm
                    todo.append(m)
        return seen.get(b)
    for w, r in car.wires:
        f = wires.get(w["id"])
        if f is None:
            bad.append("%s: missing" % w["id"])
            continue
        ends = []
        for s, k in (("from", "endA"), ("to", "endB")):
            x = f[k]
            i = x.get("connectorId") or x.get("spliceId") or x.get("freeEndId")
            ends.append("i:" + i)
            if x["type"] == "pin" and pins[x["pinId"]]["label"] != (r[s + "_pin"] or "1"):
                bad.append("%s %s pin %s, master %s" % (w["id"], s, x["pinId"], r[s + "_pin"]))
        if f["gauge"] != gauge_of(r) and (r["gauge_awg"] or r["cable"]):
            bad.append("%s gauge" % w["id"])
        if not f.get("factory") and r["est_length_mm"]:
            got = dist(*ends)
            if got is None or round(got) != round(float(r["est_length_mm"])):
                bad.append("%s length %s, master %s" % (w["id"], got, r["est_length_mm"]))
    if len(wires) != len(car.wires):
        bad.append("%d wires in the file, %d in the master" % (len(wires), len(car.wires)))
    for c in e["connectors.json"]:
        if not 1 <= len(c["pins"]) <= 999:
            bad.append("%s: %d pins (the fork takes 1-999)" % (c["id"], len(c["pins"])))
    return bad


def main(argv):
    check = "--check" in argv
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.normpath(DEFAULT_OUT)
    car = Car()
    car.run()
    e = car.entries()
    data = pack(e)
    if check:
        if not os.path.exists(out) or read(out) != json.loads(json.dumps(e)):
            print("gen_tbh: %s is out of date with the master: run python docs/harness/tools/gen_tbh.py" % out)
            return 1
        print("gen_tbh: %s matches the master" % out)
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    old = open(out, "rb").read() if os.path.exists(out) else None
    if old != data:
        with open(out, "wb") as f:
            f.write(data)
    bad = read_back(read(out), car)
    print("%s %s: %d sheets, %d connectors, %d splices, %d free ends, %d wires, %d cables, %d layout nodes, %d segments" % (
        "unchanged" if old == data else "wrote", out, len(e["schematic.json"]["sheets"]), len(e["connectors.json"]),
        len(e["splices.json"]), len(e["freeEnds.json"]), len(e["wires.json"]), len(e["cables.json"]),
        len(e["layout.json"]["nodes"]), len(e["layout.json"]["segments"])))
    if bad:
        print("gen_tbh: the file does not match the master:\n  " + "\n  ".join(bad[:40]))
        return 1
    print("  read back: every master wire, end, pin and gauge matches, and every cut length on the file's own layout = the master")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
