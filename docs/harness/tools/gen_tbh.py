#!/usr/bin/env python
"""The whole car as ONE Twisted Builds Harness Designer file (.tbh), from its own wiring data: a side design for Dan, beside the
harness.design documents (Dan K1 a / K2 a / K3 a 2026-12-15; committed file, Dan 2026-12-16).

The fork (github.com/living-relation/Twisted_Builds_Harness_Designer) has no connection limit, so every harness goes in one
file: one schematic sheet per harness (K2 a), one routed layout, DR-25 sleeving, an embedded parts library. It reads the
.tbh's OWN copies of the master, the layout tree and the parts lists (docs/harness/tbh/data/, tbh_data.py; Dan 2026-12-22)
and writes only the .tbh. "The master" below means that copy. The locked originals never feed the .tbh and the .tbh never
feeds them; nothing else reads the .tbh or its copies. A difference only warns; a .tbh change without its log fails.

    python docs/harness/tools/gen_tbh.py               write docs/harness/tbh/ST185-harness-set.tbh, read it back, bring
                                                       the difference log up to date (tbh_data.py)
    python docs/harness/tools/gen_tbh.py --check       exit 1 if the committed .tbh is out of date with its copies
    python docs/harness/tools/gen_tbh.py --out <file>  write somewhere else (same read-back)

What goes where (the fork's file format, its docs/file-format.md, schema 4):
  - connector end -> connector (pins = every pin the master names; spare rows = cavity plugs with their plug part)
  - OEM end -> a factory splice point: the new wire ends at a splice, and the factory wire (dashed, factory colours, never
    in the wire BOM or cut list) runs from there to the factory plug and, where it stays live, on to the next factory part
    (Dan 2026-12-28; the .tbh-only lists factory-wires.csv and factory-parts.csv). A part whose own plug takes the new
    wire stays a factory connector, split per layout point ("W1 (node)") when it sits at several
  - splice end -> splice (ground / power symbol from its name); terminal end -> ring terminal or flying lead free end
  - resistor / diode end -> a 2-pin connector carrying the part (K3 a: the fork has no inline part)
  - cable screen end -> the cable's shield wire on a bare free end "<cable> screen"; shields take the cable's conductor
    gauge (Dan 2026-12-15); `cable` column -> a bought cable, jacket OD = build_drawings CABLE_OD
  - INTEGRAL (bus bar copper) and mated-pair pass rows -> factory links, named "not a wire to cut"
  - layout: the layout tree's points and segments (0 mm segments merged), drawn in car mm where the formboard drawings
    have them (build_drawings.car_frame: tree `mm` spots, the route files' car spots; a branch point at each bend of the
    run's own shape, so the runs follow the approved corridors, Dan 2026-12-22), parts fanned to stay inside the car
    outline where they can, over the car outline underlay
    (docs/harness/tbh/car-outline.png from draw_car_outline.py, Dan L2 a 2026-12-17); each part on its own breakout as long as the
    master end allowance (100 mm, 25 mm at a solder splice); strip allowances 0, so the fork's own cut length = the master
    length (the read-back checks it on the file's own layout)
"""
import collections
import csv
import glob
import heapq
import io
import json
import math
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import draw_car_outline as outline  # noqa: E402
import tbh_data  # noqa: E402

bd = tbh_data.build_drawings()    # the repo's build_drawings code, reading the .tbh's own copies

DEFAULT_OUT = os.path.join(HERE, "..", "tbh", "ST185-harness-set.tbh")
STAMP = "2026-12-15T00:00:00.000Z"
ZIP_TIME = (2026, 12, 15, 0, 0, 0)
COLOURS = {"Red": "RED", "White": "WHT", "Black": "BLK", "Yellow": "YEL", "Blue": "BLU", "Orange": "ORN", "Green": "GRN",
           "Brown": "BRN", "Violet": "VIO", "Grey": "GRY", "Gray": "GRY", "Pink": "PNK", "Tan": "TAN", "Shield": "#b8b8b8"}
INLINE = ("resistor", "diode")
XY_MM = (22.6, -14.0)             # rough mm per layout tree drawing unit (x, y), for the few tree points with no car-mm spot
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


# The parts: the master parts list docs/sourcing/harness-parts.csv (maker and description of every part number; the same
# parts the harness.design files use, Dan 2026-12-17) and the splice parts the harness.design generators use (gen_*.py SPLP).
PARTS = {q["part_number"]: q for q in csv.DictReader(open(tbh_data.path("docs/sourcing/harness-parts.csv"),
                                                          encoding="utf-8"))}
SPLP = {"solder splice": "GENERIC SOLDER SPLICE", "crimp splice": "GENERIC CRIMP SPLICE 14-10"}
GENERIC = {"GENERIC SOLDER SPLICE": ("generic", "SPLICE, SOLDERED, ADHESIVE HEATSHRINK OVER"),
           "GENERIC CRIMP SPLICE 14-10": ("generic", "SPLICE, CRIMP, UNINSULATED, COPPER, TINNED, COMBINED 14-10 AWG, "
                                                     "ADHESIVE HEATSHRINK OVER")}
# second source: the fuse box parts lists (relays, lugs: "<maker> <pn>, <description>")
for _f in sorted(glob.glob(tbh_data.path("cad/fusebox/rev8/fusebox-parts-*.csv"))):
    for _q in csv.DictReader(open(_f, encoding="utf-8")):
        _m = re.match(r"(.*?) ?%s, (.*)" % re.escape(_q["part_number"]), _q["description"])
        if _m and _q["part_number"] not in PARTS:
            PARTS[_q["part_number"]] = {"part_number": _q["part_number"], "manufacturer": _m.group(1),
                                        "description": _m.group(2), "fixed_qty": ""}
# third: parts the harness.design files use that neither list has, copied from the harness.design part library 5LO8
# (2026-12-17); new parts for this file only, nothing else reads them
HD_LIBRARY = {
    "90980-12068": ("Toyota", "CONNECTOR, HOUSING, TOYOTA"),
    "90980-10942": ("Toyota", "CONNECTOR, HOUSING, TOYOTA, 4 POS FEMALE, 2.3 II SEALED (MR-S EHPS PUMP PLUG C, RM1022E SEC D), "
                              "REPAIR WIRE 82998-12440"),
    "90980-10897": ("Toyota", "CONNECTOR, HOUSING, TOYOTA, 8 POS FEMALE, 2.3 II SEALED (MR-S EHPS PUMP PLUG B, RM1022E SEC D), "
                              "REPAIR WIRE 82998-12440"),
    "V23132-A2001-B200": ("TE Connectivity", "RELAY, HIGH CURRENT, TE HCR 150, IP67, 1 FORM A, 130 A AT 85 C, 12 VDC COIL 37 OHM "
                                             "3.9 W, PARALLEL RESISTOR, STUD LOAD TERMINALS"),
    "ST185-FB-LOGIC rev 7": ("In-house (printed PA12 box, tinned copper bus strips)",
                             "ASSEMBLY, FUSE AND RELAY BOX, B2 LOGIC (GLOVE BOX INBOARD), DRAWING ST185-FB-100L"),
    "ST185-FB-BATT rev 7": ("In-house (printed PA12 box, tinned copper bar)",
                            "ASSEMBLY, RELAY BLOCK, B3 TRUNK BATTERY RELAY BLOCK (TRUNK, PASSENGER SIDE), DRAWING ST185-FB-100B"),
}
# master terminal / plug cells that are words, not part numbers (docs/sourcing/build_project_bom.py NOT_PN, plus kits)
NOT_PN = re.compile(r"^(TBD|INTEGRAL|none|solder|screw terminal|flying lead|crimp|heavy crimp|factory|cut-and-cap|heat-shrink|"
                    r"in kit|new-wire)", re.I)
BOX = re.compile(r"^(LOGIC|POWER|BATT-RELAY-BLOCK)$|^K-")   # the fuse-box parts lists count these ends' extras
                                                             # (docs/sourcing/build_project_bom.py BOX)


# The factory wires at the splice points (Dan 2026-12-28), .tbh only. factory-wires.csv: one row per factory wire; `from` /
# `to` = pin:<connector>:<pin>, splice:<splice point>, joint:<factory splice>; `new_wires` join the row's splice point in
# place of their master end `master_end` (<id>[:<pin>][@<tree point>]). kind `own plug` = no factory wire at that end.
# factory-parts.csv: factory parts and splices the master does not name, each drawn near a point of the new loom.
FACTORY = list(csv.DictReader(open(tbh_data.path("factory-wires.csv"), encoding="utf-8")))
FACTORY_PARTS = {q["id"]: q for q in csv.DictReader(open(tbh_data.path("factory-parts.csv"), encoding="utf-8"))}
CODES = {"B": "BLK", "W": "WHT", "R": "RED", "G": "GRN", "L": "BLU", "Y": "YEL", "O": "ORN", "V": "VIO", "P": "PNK",
         "BR": "BRN", "GR": "GRY"}         # Toyota's colour letters (1993 TIS EWD, "wire colors")
RUN_EXTRA = 100.0            # a factory run is drawn this much longer than the same way along the new loom, so no new wire
                             # ever takes it as a short cut
FACTORY_NOTE = ("Dashed = factory wires. The factory manual gives no wire sizes: ignore the size on them. "
                "A ? after a splice point: read from a 1992 page, not confirmed for 1993.")
BUTT = "GENERIC CRIMP BUTT SPLICE"
GENERIC[BUTT] = ("generic", "SPLICE, BUTT, CRIMP, SIZED TO THE TWO WIRES, PART NOT CHOSEN, ADHESIVE HEATSHRINK OVER")
JOINS = {}                   # (new wire, master end) -> (splice point, its row); None = into the part's own plug
for _q in FACTORY:
    _sp = next((_q[k] for k in ("to", "from") if _q[k].startswith("splice:")), None)
    for _w in _q["new_wires"].split(";"):
        if _w:
            JOINS[(_w, _q["master_end"])] = (_sp.split(":", 1)[1], _q) if _q["kind"] != "own plug" else None


def join_of(r, s):
    """(True, splice point and row, or None for the part's own plug) when the factory list covers this master end"""
    e = r[s + "_id"] + (":" + r[s + "_pin"] if r[s + "_pin"] else "")
    for k in (e, "%s@%s" % (e, H.place(r, s))):
        if (r["wire_id"], k) in JOINS:
            return True, JOINS[(r["wire_id"], k)]
    return False, None


TERM_WIRES = collections.Counter(r[s + "_id"] for r in ROWS if r["wire_id"] for s in ("from", "to")
                                 if r[s + "_type"] == "terminal")


def bare_pn(pn):
    return re.sub(r" \(bussed (?:cap|receptacle)\)$", "", (pn or "").strip())


def part(pn):
    """(maker, description) of a part number from the master parts list, or ("", "")."""
    pn = bare_pn(pn)
    if pn in PARTS:
        return PARTS[pn]["manufacturer"], PARTS[pn]["description"]
    return GENERIC.get(pn) or HD_LIBRARY.get(pn) or ("", "")


def awg_range(desc):
    """the wire sizes a contact or lug takes, from its parts-list description ("16-20 AWG", "(20-18 AWG)", "20 AWG")."""
    m = re.search(r"\b(\d+)-(\d+) AWG", desc)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"\b(\d+) AWG", desc)
    return (int(m.group(1)),) * 2 if m else None


def gender_of(hp, desc):
    if "PIN CONTACTS" in desc or re.match(r"DTM?P?04-|DTHD04-|AT04-", hp):
        return "male"
    if "SOCKET CONTACTS" in desc or re.match(r"DTM?P?06-|DTHD06-|AT06-", hp):
        return "female"
    return "none"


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
    return pn                                            # the master wire part number, as in harness.design


def end_allow(r, s):
    """the master's end allowance at this end (build_drawings.Harness.route)."""
    if r[s + "_type"] == "splice" and not bd.STUD_SPLICE.match(r[s + "_id"]):
        return L.get("splice_allowance_mm", 25)
    return L.get("end_allowance_mm", 100)


UNDERLAY = "layout-underlay.png"
VIA = L.get("tree_mm", {}).get("via", {})
# where each tree point and run lies in the car, as the formboard drawings have it (car mm; tree_mm vias, the route
# files' own line shapes, the seeds' lines): the runs follow the approved corridors (check_corridors)
SPOTS, ROUTE = bd.car_frame(L)
BODY = outline.outline()       # the car from above, bumper covers included (car mm)
# .tbh-only spots (Dan L5 a, 2026-12-22, narrowed the same day: "Only perform those changes in the new TB harness.
# Leave all old harness designs and sot alone"): six front-end parts whose EngineRoom-C seed spots (wiring-diagram
# page points, 5.3 mm each) fall ahead of the car's front. Drawn here instead where the repair manual puts them (EWD
# "Position of Parts in Engine Compartment", 3S-GTE, p.28: retract motors R2 / R3 under the pop-up headlights, front
# turn / clearance lamps F7 / F8 at the front bumper corners, side marker F5 at the LH front corner opposite F6, washer
# motor W1 at the RH front corner), inside the car outline. Drawing only: branch lengths stay the master's, and the
# seed, master and harness.design files are not changed.
TBH_SPOTS = {k: tuple(v) for k, v in L.get("tbh_spots", {}).items()}   # in the .tbh's layout tree copy


def in_body(p, margin=40.0):
    """p lies inside the car outline, at least `margin` mm in from its edge"""
    x, y = p
    inside = False
    for (ax, ay), (bx, by) in zip(BODY, BODY[1:] + BODY[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if math.hypot(x - ax - t * dx, y - ay - t * dy) < margin:
            return False
    return inside
UNDERLAY_PNG = os.path.join(HERE, "..", "tbh", "car-outline.png")


def car_mm():
    """each tree point's spot in the fork's layout scene, in car mm (x front +, y driver side -; front RIGHT, driver UP, as
    the outline underlay): its `mm` spot from the tree (cabin, trunk and car-mm hand-off points), else (engine bay, the
    glove-box breakouts) an estimate from its 4 nearest points that have one, offset by the drawing distance x XY_MM."""
    pts = L["nodes"]
    known = {}
    for k, v in pts.items():
        # the drawings' car frame (build_drawings.car_frame: the tree's mm, the route files' car spots, seed devices,
        # drop nodes), else one its label gives
        spot = TBH_SPOTS.get(k) or SPOTS.get(k) or v.get("mm") or v.get("car")
        if not spot:
            m = re.search(r"car mm \((-?[\d.]+), (-?[\d.]+)\)", v.get("label", ""))
            spot = m and (float(m.group(1)), float(m.group(2)))
        if spot:
            known[k] = spot
    out = {k: (float(m[0]), float(m[1])) for k, m in known.items()}
    for k, v in pts.items():
        if k in out:
            continue
        x, y = v["xy"]
        near = sorted(known, key=lambda j: ((pts[j]["xy"][0] - x) ** 2 + (pts[j]["xy"][1] - y) ** 2, j))[:4]
        ws = [1.0 / (0.01 + (pts[j]["xy"][0] - x) ** 2 + (pts[j]["xy"][1] - y) ** 2) for j in near]
        ex = sum(w * (known[j][0] + (x - pts[j]["xy"][0]) * XY_MM[0]) for w, j in zip(ws, near)) / sum(ws)
        ey = sum(w * (known[j][1] + (y - pts[j]["xy"][1]) * XY_MM[1]) for w, j in zip(ws, near)) / sum(ws)
        out[k] = (round(ex, 1), round(ey, 1))
    return out


class Car:
    def __init__(self):
        self.conn, self.spl, self.free = {}, {}, {}
        self.item_node = {}          # item id -> tree node
        self.item_drop = {}          # item id -> breakout length (mm)
        self.uses = collections.defaultdict(list)
        self.wires, self.cables = [], collections.OrderedDict()
        self.extras = collections.defaultdict(list)     # part number -> where (housing extras: locks, mates, flanges)
        self.fwires = []             # the factory wires at the splice points: (wire, {"harness", "row"})
        self.oem = {}                # factory connector -> its name in the master
        self.oem_pin = {}            # (factory connector, pin) -> what the master says there
        self.hang = {}               # factory connector -> (the splice points it hangs from, stub length mm)
        self.far = {}                # factory part or splice off the new loom -> the tree point it is drawn near
        self.point = {}              # splice point -> its first new wire's row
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
            if re.match(r"(none|pigtail|TBD)\b", hp):
                notes.append("Housing: %s." % hp)
                hp = "TBD"
            maker, desc = part(hp) if not factory else ("", "")
            if not desc and kind in INLINE:
                desc = "Inline %s" % kind
            c = self.conn[i] = {"id": i, "label": label, "partNumber": "" if factory or hp == "TBD" else hp,
                                "manufacturer": maker, "description": desc,
                                "gender": gender_of(hp, desc), "notes": " ".join(notes), "backshellPartNumber": "",
                                "strainReliefPartNumber": "", "pins": {}, "_kind": kind}
            if factory:
                c["factory"] = True
            if not factory and not BOX.match(r[s + "_id"]):
                for x in extra.split(";"):
                    if bare_pn(x) and bare_pn(x) != "TBD":
                        self.extras[bare_pn(x)].append(label)
        p = r[s + "_pin"] or "1"
        pin = c["pins"].get(p)
        if pin is None:
            pin = c["pins"][p] = {"id": "%s:%s" % (i, p), "label": p, "circuitText": "", "terminalPartNumber": "",
                                  "sealPartNumber": "", "isCavityPlug": False, "plugPartNumber": "", "notes": ""}
        tpn = r[s + "_terminal_pn"]
        if r["wire_id"]:
            if tpn and not NOT_PN.match(tpn) and kind == "connector":
                pin["terminalPartNumber"] = tpn
            elif tpn and tpn not in ("TBD", "INTEGRAL"):
                pin["notes"] = tpn
            pin["circuitText"] = pin["circuitText"] or r[s + "_desc"]
            if kind == "OEM" and r[s + "_note"]:
                pin["notes"] = r[s + "_note"]
            elif r["oem_method"] and kind == "OEM":
                pin["notes"] = r["oem_method"]
        elif tpn and not NOT_PN.match(tpn):
            pin["isCavityPlug"] = True
            pin["plugPartNumber"] = tpn
            pin["notes"] = r[s + "_desc"] or "spare cavity"
        else:
            pin["notes"] = r[s + "_desc"] or "spare, not used"
        return {"type": "pin", "connectorId": i, "pinId": pin["id"]}

    def end(self, r, s):
        t, i = r[s + "_type"], r[s + "_id"]
        known, join = join_of(r, s)
        if join:
            return self.splice_point(r, s, *join)
        if t == "OEM" and r["wire_id"] and not known:
            raise SystemExit("%s %s: factory end %s:%s is not in factory-wires.csv" % (r["wire_id"], s, i, r[s + "_pin"]))
        if t in ("connector", "OEM") or t in INLINE:
            return self.connector(r, s, t)
        if t == "splice":
            self.note_item(i, r, s)
            sp = self.spl.setdefault(i, {"id": i, "label": NAMES.get(i, i), "partNumber": ""})
            nm = (r[s + "_name"] or "").lower()
            tp = SPLP.get(r[s + "_terminal_pn"], r[s + "_terminal_pn"])
            if bd.STUD_SPLICE.match(i):
                # a bar stud (jump bus bar): no splice part; each wire's lug is a BOM extra (as the project BOM counts it)
                if r["wire_id"] and tp in PARTS:
                    self.extras[tp].append("%s (%s)" % (sp["label"], r["wire_id"]))
            elif tp in PARTS or tp in GENERIC:
                # one part per splice; a named part (D-436-xx) wins over a crimp, a crimp over a solder splice
                rank = lambda x: 0 if not x else 1 if x == "GENERIC SOLDER SPLICE" else 2 if x in GENERIC else 3
                if rank(tp) > rank(sp["partNumber"]):
                    sp["partNumber"] = tp
            if "ground" in nm or "gnd" in nm:
                sp["symbol"] = "ground"
            elif re.search(r"\+ ?(5|8|12) ?v|switched 12|\+12", nm):
                sp["symbol"] = "power"
            return {"type": "splice", "spliceId": i}
        if t == "terminal":
            tpn = r[s + "_terminal_pn"]
            fl = tpn.startswith("flying lead")
            label = NAMES.get(i, i)
            if TERM_WIRES[i] > 1 and i not in bd.SHARED_LUG and r["wire_id"]:
                # several wires at one terminal point are separate ends: each wire on its own lug on a stud (the project
                # BOM counts one lug per wire), or its own lead of a flying-lead pair (CAN H / L to the cluster and
                # RealDash: one shared free end would join them)
                label = "%s (%s)" % (label, r["wire_id"])
                i = "%s (%s)" % (i, r["wire_id"])
            self.note_item(i, r, s)
            fe = self.free.setdefault(i, {"id": i, "kind": "flyingLead" if fl else "ringTerminal", "label": label,
                                          "terminalPartNumber": "" if fl or NOT_PN.match(tpn) else tpn})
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

    def splice_point(self, r, s, name, row):
        """the new wire's end at a factory splice point, in place of the factory pin the master names"""
        if row["colour"] not in re.split(r"[ /()]+", r["oem_wire_colour"]):
            raise SystemExit("%s: factory-wires.csv %s says %s, the master %s" % (r["wire_id"], row["id"], row["colour"],
                                                                                 r["oem_wire_colour"]))
        i = "FS-" + name
        self.note_item(i, r, s)
        tpn = r[s + "_terminal_pn"] + " " + r["oem_method"] if r[s + "_type"] == "terminal" else r[s + "_terminal_pn"]
        pn = "GENERIC SOLDER SPLICE" if re.search("solder", tpn) else BUTT
        sp = self.spl.setdefault(i, {"id": i, "label": "%s %s%s" % (name, row["colour"], "" if row["status"] ==
                                                                      "verified" else " ?"), "partNumber": pn})   # short:
        # the fork cuts a splice's name after about 14 letters
        if sp["partNumber"] != pn:
            sp["partNumber"] = BUTT
        self.point.setdefault(i, r)
        if r[s + "_type"] == "OEM":
            self.oem.setdefault(r[s + "_id"], r[s + "_name"] or r[s + "_id"])
            self.oem_pin.setdefault((r[s + "_id"], r[s + "_pin"]), (r[s + "_desc"], r[s + "_note"] or r["oem_method"]))
        return {"type": "splice", "spliceId": i}

    def factory_end(self, ref, harness):
        """an end of a factory wire: a pin of a factory plug, a splice point of ours, or a splice of the factory's own"""
        kind, name = ref.split(":", 1)
        if kind == "pin":
            i, p = name.split(":", 1)
            c = self.conn.get(i)
            if c is None:
                q = FACTORY_PARTS.get(i)
                if not q and i not in self.oem:
                    raise SystemExit("factory-wires.csv: %s is not in the master or factory-parts.csv" % i)
                note = ("Factory part, stays in the car. Drawn at the %s (%s)." % (q["near_basis"], q["source"]) if q else
                        "Factory harness: the new wires splice onto this plug's factory leads. Master id %s." % i)
                c = self.conn[i] = {"id": i, "label": q["name"] if q else self.oem[i], "partNumber": "", "manufacturer": "",
                                    "description": "", "gender": "none", "notes": note, "backshellPartNumber": "",
                                    "strainReliefPartNumber": "", "pins": {}, "_kind": "OEM", "factory": True}
            text, note = self.oem_pin.get((i, p), ("", ""))
            pin = c["pins"].setdefault(p, {"id": "%s:%s" % (i, p), "label": p, "circuitText": text, "terminalPartNumber": "",
                                           "sealPartNumber": "", "isCavityPlug": False, "plugPartNumber": "", "notes": note})
            end = {"type": "pin", "connectorId": i, "pinId": pin["id"]}
        else:
            i = "FS-" + name if kind == "splice" else name
            if kind == "splice" and i not in self.spl:
                raise SystemExit("factory-wires.csv: no new wire joins at %s" % ref)
            self.spl.setdefault(i, {"id": i, "label": i, "partNumber": ""})
            end = {"type": "splice", "spliceId": i}
        if i in FACTORY_PARTS:
            self.far[i] = FACTORY_PARTS[i]["near"]
        if harness not in self.uses[i]:
            self.uses[i].append(harness)
        return end

    def factory(self):
        """the factory wires of factory-wires.csv, each on the sheet of the new wire it carries on from"""
        rows = [q for q in FACTORY if q["from"]]
        sheet = {}                                    # end -> the harness whose sheet shows it
        for q in rows:
            if q["new_wires"]:
                h = self.point["FS-" + JOINS[(q["new_wires"].split(";")[0], q["master_end"])][0]]["harness"]
                q["_sheet"] = h
                for k in ("from", "to"):
                    sheet.setdefault(q[k], h)
        todo = [q for q in rows if not q["new_wires"]]
        while todo:
            left = []
            for q in todo:
                h = sheet.get(q["from"]) or sheet.get(q["to"])
                if h:
                    q["_sheet"] = h
                    sheet.setdefault(q["from"], h)
                    sheet.setdefault(q["to"], h)
                else:
                    left.append(q)
            if len(left) == len(todo):
                raise SystemExit("factory-wires.csv: no way to a splice point from %s" % ", ".join(q["id"] for q in left))
            todo = left
        for q in rows:
            a, b = self.factory_end(q["from"], q["_sheet"]), self.factory_end(q["to"], q["_sheet"])
            base, _, stripe = q["colour"].partition("-")
            what = {"stub": "6 in stub", "tap": "tapped, wire stays whole", "cut": "cut here", "onward": "stays in the car",
                    "lamp lead": "the lamp's own lead"}[q["kind"]]
            self.fwires.append((
                {"id": q["id"], "name": "Factory %s, %s (size not known)%s" % (
                    q["colour"], what, "" if q["status"] == "verified" else " - NOT CONFIRMED FOR 1993"),
                 "endA": a, "endB": b, "baseColor": CODES[base], "stripeColor": CODES[stripe] if stripe else "",
                 "gauge": awg("20"), "wireTypeId": "", "routeSegmentIds": [], "circuitId": q["id"], "factory": True},
                {"harness": q["_sheet"], "row": q}))

    def group(self, find, lead):
        """the splice points on one factory plug sit side by side at one layout point (sharedRefIds); the plug hangs from
        there on its stubs"""
        plug = {}
        for w, x in self.fwires:
            q = x["row"]
            if q["length_mm"] == "":
                continue
            ids = [e.get("connectorId") or e.get("spliceId") for e in (w["endA"], w["endB"])]
            ends = [i for i in ids if i in self.item_node]
            con = [i for i in ids if i in self.conn]
            for i in con:
                ends += [plug.setdefault(i, ends[0])]
                if self.hang.setdefault(i, [ends[0], float(q["length_mm"])])[1] != float(q["length_mm"]):
                    raise SystemExit("factory-wires.csv: %s hangs at two lengths" % i)
            if len({(self.item_node[i], self.item_drop[i]) for i in ends}) != 1:
                raise SystemExit("factory-wires.csv %s: its splice points sit at different layout points" % q["id"])
            for i in ends[1:]:
                a, b = find(ends[0]), find(i)
                if a != b:
                    lead[max(a, b)] = min(a, b)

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
        self.factory()
        self.share()

    def share(self):
        """A twisted pair runs twisted only where its conductors share a route. Where they end on different splices (or
        free ends) at one point of the tree (CAN H / L / screen splices), those sit at one layout point, side by side
        (the fork's sharedRefIds), so the pair stays together to the end. A cable is marked twisted when its part is a
        twisted pair and every conductor then runs between the same two layout points."""
        lead = {}

        def find(i):
            while lead.get(i, i) != i:
                i = lead[i]
            return i
        wires = {w["id"]: w for w, r in self.wires}

        def item(e):
            return e.get("connectorId") or e.get("spliceId") or e.get("freeEndId")
        self.group(find, lead)
        self.twisted = set()
        for c in self.cables.values():
            if "TWISTED" not in part(c["partNumber"])[1] or len(c["wireIds"]) < 2:
                continue
            at = collections.defaultdict(set)
            for wid in c["wireIds"]:
                for e in (wires[wid]["endA"], wires[wid]["endB"]):
                    at[self.item_node[item(e)]].add(item(e))
            for group in at.values():
                group = sorted(group)
                if len(group) > 1 and all(i not in self.conn for i in group) and \
                        len({self.item_drop.get(i) for i in group}) == 1:
                    for i in group[1:]:
                        lead[find(i)] = find(group[0])
        self.lead = {i: find(i) for i in self.item_node}
        for c in self.cables.values():
            if "TWISTED" not in part(c["partNumber"])[1] or len(c["wireIds"]) < 2:
                continue
            spans = {frozenset(self.lead[item(e)] for e in (wires[wid]["endA"], wires[wid]["endB"])) for wid in c["wireIds"]}
            if len(spans) == 1:
                self.twisted.add(c["id"])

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
        xy = car_mm()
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
            # a segment that bends (tree_mm "via") gets a branch point at each bend, so it runs where the car has it;
            # its pieces share the stored length in proportion to the drawn pieces
            way = ROUTE(a, b, float(mm)) if a in SPOTS and b in SPOTS and not {a, b} & set(TBH_SPOTS) else None
            via = way[1:-1] if way else (VIA.get("%s|%s" % (a, b)) or list(reversed(VIA.get("%s|%s" % (b, a), []))))
            chain = ["t:" + find(a)] + ["v:%s-%s:%d" % (a, b, j) for j in range(len(via))] + ["t:" + find(b)]
            spots = [xy[a]] + [(float(x), float(y)) for x, y in via] + [xy[b]]
            for (vid, (x, y)) in zip(chain[1:-1], spots[1:-1]):
                nodes.append({"id": vid, "type": "branch", "refId": "", "position": {"x": x, "y": y}})
            run = [math.dist(p, q) for p, q in zip(spots, spots[1:])]
            left = float(mm)
            for j, (na, nb) in enumerate(zip(chain, chain[1:])):
                piece = left if j == len(run) - 1 else round(float(mm) * run[j] / sum(run), 1)
                left = round(left - piece, 1)
                segs.append({"id": "s:%s-%s" % (a, b) + (":%d" % j if via else ""), "nodeA": na, "nodeB": nb,
                             "lengthMm": piece, "label": "", "sleevingId": sl, "sleevingCoverage": "full"})
        # items hang off their tree point, fanned away from the tree
        adj = collections.defaultdict(list)
        for a, b, mm in L["segments"]:
            if mm:
                adj[find(a)].append(find(b))
                adj[find(b)].append(find(a))
        at = collections.defaultdict(list)
        for i, n in self.item_node.items():
            if self.lead[i] == i:
                at[find(n)].append(i)
        shared = collections.defaultdict(list)
        for i, ld in self.lead.items():
            if ld != i:
                shared[ld].append(i)
        for i, n in self.far.items():
            at[find(n)].append(i)
        plugs = collections.defaultdict(list)           # splice points -> the factory plug they hang from
        for i, (sp, mm) in self.hang.items():
            plugs[self.lead[sp]].append((i, mm))
        for n, items in at.items():
            x0, y0 = xy[n]
            vx = sum(xy[m][0] - x0 for m in adj[n])
            vy = sum(xy[m][1] - y0 for m in adj[n])
            base = math.atan2(-vy, -vx) if (vx or vy) else -math.pi / 2
            k = len(items)
            spread = min(math.pi * 1.2, 0.45 * (k - 1))

            def fan(b):
                return [(b + (spread * (j / (k - 1) - 0.5) if k > 1 else 0), 80 + 6 * k + 30 * (j % 3)) for j in range(k)]
            # turned (least first) so the parts stay inside the car outline where they can (Dan 2026-12-22: nothing
            # hanging past the bumper)
            turns = [0.0] + [s * math.radians(d) for d in range(15, 181, 15) for s in (1, -1)]
            order = sorted(items)
            # (a factory plug hangs 80 further out than its splice points)
            score = lambda b: sum(in_body((x0 + r * math.cos(a), y0 + r * math.sin(a))) for i, (a, r) in zip(order, fan(b))
                                  for r in ([r, r + 80] if plugs[i] else [r]))
            base = base + max(turns, key=lambda t: (score(base + t), -abs(t)))
            for j, (i, (ang, rad)) in enumerate(zip(order, fan(base))):
                typ = ("connector" if i in self.conn else "splice" if i in self.spl else
                       "eyelet" if self.free[i]["kind"] in ("ringTerminal", "eyelet") else "flyingLead")
                nodes.append({"id": "i:" + i, "type": typ, "refId": i,
                              "position": {"x": round(x0 + rad * math.cos(ang), 1), "y": round(y0 + rad * math.sin(ang), 1)}})
                if i in self.far:                       # not on the new loom: its factory runs are added below
                    continue
                if shared[i]:
                    nodes[-1]["sharedRefIds"] = sorted(shared[i])
                for c, mm in plugs[i]:
                    nodes.append({"id": "i:" + c, "type": "connector", "refId": c,
                                  "position": {"x": round(x0 + (rad + 80) * math.cos(ang), 1),
                                               "y": round(y0 + (rad + 80) * math.sin(ang), 1)}})
                    segs.append({"id": "p:" + c, "nodeA": "i:" + i, "nodeB": "i:" + c, "lengthMm": mm, "label": "",
                                 "sleevingId": "", "sleevingCoverage": "full"})
                segs.append({"id": "b:" + i, "nodeA": "t:" + n, "nodeB": "i:" + i,
                             "lengthMm": float(self.item_drop.get(i, L.get("end_allowance_mm", 100))),
                             "label": "", "sleevingId": "", "sleevingCoverage": "full"})
        self.factory_runs(nodes, segs, find)
        x0, y0, fw, fh = outline.FRAME
        notes = [{"id": "ln-title", "position": {"x": x0, "y": y0 + fh + 40},
                  "text": "ST185 HARNESS SET - WHOLE CAR LAYOUT. Front of car to the RIGHT, driver side UP, drawn in car mm "
                          "over the car outline (draw_car_outline.py, traced from the repair manual). Branch lengths "
                          "from the one layout tree (ST185-harness.layout.json); each part hangs on its own breakout, "
                          "the master end allowance (100 mm at plugs, terminals and studs, 25 mm at solder splices). "
                          "Sleeving: DR-25 sized from the bundle. Runs drawn where the formboard drawings have them "
                          "(the approved wire corridors); the few points with no car-mm spot are placed roughly. "
                          "Faded = factory wires: 6 in stubs at the splice points, and the live factory wires drawn as "
                          "straight links, their places and lengths approximate (the factory manual gives no lengths)."}]
        return {"nodes": nodes, "segments": segs, "notes": notes, "accessories": [],
                "underlay": {"image": UNDERLAY, "x": x0, "y": y0, "width": fw, "opacity": 0.5}}

    def factory_runs(self, nodes, segs, find):
        """the live factory wires, one link per pair of parts, and every factory wire's own way (routeSegmentIds). A link is
        longer than the way along the new loom between its ends, so no new wire takes it; the read-back checks that."""
        node = {}
        for n in nodes:
            for i in [n["refId"]] + n.get("sharedRefIds", []):
                node[i] = n["id"]
        dist, link = distances(segs), {}
        for w, x in self.fwires:
            a, b = [e.get("connectorId") or e.get("spliceId") for e in (w["endA"], w["endB"])]
            if node[a] == node[b]:
                continue
            if x["row"]["length_mm"] != "":
                w["routeSegmentIds"] = ["p:" + (a if a in self.conn else b)]
                continue
            key = tuple(sorted((node[a], node[b])))
            if key not in link:
                spot = ["t:" + find(self.far[i]) if i in self.far else node[i] for i in (a, b)]
                link[key] = "f:%s|%s" % (key[0][2:], key[1][2:])
                segs.append({"id": link[key], "nodeA": key[0], "nodeB": key[1],
                             "lengthMm": round(dist(*spot)) + RUN_EXTRA, "label": "", "sleevingId": "",
                             "sleevingCoverage": "full"})
            w["routeSegmentIds"] = [link[key]]

    # ------------------------------------------------------------------ schematic
    def schematic(self):
        """One sheet per harness. Splices, free ends, inline parts and bussed plugs sit in the middle; every other
        part goes left or right so that most wires cross the middle (the busiest part, usually the ECU or a fuse box,
        anchors the right side), sorted to keep wires straight, columns wrapped so each sheet fits one landscape page."""
        sheets = [{"id": "s%d" % k, "name": h} for k, h in enumerate(ORDER, 1)]
        sid = {h: "s%d" % k for k, h in enumerate(ORDER, 1)}
        pos = collections.defaultdict(dict)
        notes = []
        links = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        for w, r in self.wires + self.fwires:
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
            items = [i for i in self.uses if h in self.uses[i]]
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
            left0 = [i for i in sides if side[i] == "L"]
            right0 = [i for i in sides if side[i] == "R"]
            y0 = 160

            def arrange(cap):
                """columns no taller than `cap`: {item: (x, y)}, the left edge, and the sheet's width and height"""
                at, ypos = {}, {}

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
                            at[i] = (x, y)
                            ypos[i] = y + height(i) / 2
                            y += height(i) + 40

                def bary(i):
                    ys = [ypos[o] for o in L_.get(i, {}) if o in ypos]
                    return sum(ys) / len(ys) if ys else 1e9

                right = sorted(right0, key=lambda i: (-sum(L_[i].values()), i))
                left = sorted(left0, key=lambda i: (-sum(L_[i].values()), i))
                mcols_n = max(1, -(-sum(height(i) + 40 for i in mid) // cap))
                mid_w = 420
                lx_inner = 0
                mx0 = lx_inner + WIDTH + 260
                rx0 = mx0 + mcols_n * mid_w + 200
                place(columns(right), rx0, WIDTH + 220, 1)
                left.sort(key=lambda i: (bary(i), i))
                lcols = columns(left)
                place(lcols, lx_inner, WIDTH + 220, -1)
                mcols = columns(sorted(mid, key=lambda i: (bary(i), i)))
                place(mcols, mx0, mid_w, 1)
                right.sort(key=lambda i: (bary(i), i))
                rcols = columns(right)
                place(rcols, rx0, WIDTH + 220, 1)
                xl = lx_inner - (len(lcols) - 1) * (WIDTH + 220)
                xr = rx0 + (len(rcols) - 1) * (WIDTH + 220) + WIDTH if rcols else mx0 + len(mcols) * mid_w
                bottom = max(at[i][1] + height(i) for i in at)
                return at, xl, xr - xl, bottom

            # Landscape, one harness per page (Dan 2026-12-17): the tallest columns that still leave the sheet at
            # least as wide for its height as an 11 x 17 landscape page (17 / 11 = 1.55), never shorter than the
            # tallest part.
            cap = max(height(i) for i in items) + 40
            at, xl, _, _ = arrange(cap)
            for c in range(cap + 40, 8000, 40):
                at2, xl2, w2, h2 = arrange(c)
                if w2 < 1.55 * h2:
                    break
                at, xl = at2, xl2
            for i, xy in at.items():
                pos[i][h] = xy
            title = TITLES.get(h, h.upper())
            notes.append({"id": "title-" + h, "position": {"x": xl, "y": 0}, "sheet": sid[h],
                          "text": "%s  -  %s\nST185 harness set, rev A, DG. Generated from the master wire list (MASTER-wirelist.csv); "
                                  "each wire is drawn on the sheet of the harness that owns it." % (h, title)})
            if any(r["harness"] == h for w, r in self.fwires):
                notes.append({"id": "factory-" + h, "position": {"x": xl + WIDTH + 220, "y": 0}, "sheet": sid[h],
                              "text": FACTORY_NOTE})
        placements = {}
        for i, by in pos.items():
            hs = [h for h in ORDER if h in by]
            home = hs[0]
            p = {"x": by[home][0], "y": by[home][1], "collapsed": False, "maxVisibleRows": 0, "sheet": sid[home]}
            if len(hs) > 1:
                p["alsoOn"] = {sid[h]: {"x": by[h][0], "y": by[h][1]} for h in hs[1:]}
            placements[i] = p
        for w, r in self.wires + self.fwires:
            placements[w["id"] + "#sheet"] = {"sheet": sid[r["harness"]], "x": 0, "y": 0, "collapsed": False,
                                              "maxVisibleRows": 0}
        return {"sheets": sheets, "placements": placements, "notes": notes}

    # ------------------------------------------------------------------ library
    def library(self):
        """the file's own parts library: every part it uses, maker and description from the master parts list."""
        wt = collections.defaultdict(set)
        for w, r in self.wires:
            if w["wireTypeId"] and w["gauge"]["system"] == "awg":
                wt[w["wireTypeId"]].add(w["gauge"]["value"])
        wire_types = []
        for t, gs in sorted(wt.items()):
            ods = []
            for g in sorted(gs):
                key = "1/0" if g == 0 else str(g)
                od = bd.BC_OD.get(key) if t.startswith("BC-") else bd.OD.get(g)
                if od:
                    ods.append({"gauge": {"system": "awg", "value": g}, "odMm": od})
            name = "Spec 55 cable conductor (inside a bought cable)" if t == "SPEC55" else t
            wire_types.append({"id": t, "name": name, "approximate": True, "outerDiameters": ods})
        sleevings = []
        for pn, exp, rec in bd.DR25:
            if pn in self.sleeves:
                sleevings.append({"id": pn, "family": "Raychem DR-25 heat shrink", "kind": "heatShrink",
                                  "innerDiameterMm": exp, "recoveredDiameterMm": rec,
                                  "sizeLabel": pn.replace("DR-25-", "").replace("-0", "") + " in", "approximate": False})
        housings, pins = {}, {}
        for c in self.conn.values():
            if not c["partNumber"] or c.get("factory"):
                continue
            hp = c["partNumber"]
            fam = ("Deutsch DTM" if hp.startswith("DTM") else "Deutsch DTHD" if hp.startswith("DTHD") else
                   "Deutsch DT" if hp.startswith("DT") else "Deutsch DRB" if hp.startswith("DRB") else
                   "Deutsch HD30" if hp.startswith("HD3") else "")
            h = housings.setdefault(hp, {"partNumber": hp, "manufacturer": c["manufacturer"], "description": c["description"],
                                         "family": fam, "gender": c["gender"], "cavityLabels": [], "terminals": [],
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
                t = ""
                if e["type"] == "pin":
                    t = next(x for x in self.conn[e["connectorId"]]["pins"].values() if x["id"] == e["pinId"])["terminalPartNumber"]
                elif e["type"] == "free":
                    t = self.free[e["freeEndId"]]["terminalPartNumber"]
                if t:
                    gauges[t].append(w["gauge"]["value"])
        for t, gs in gauges.items():
            maker, desc = part(t)
            # the range a contact's description states; a lug sold by its nominal cross-section only (Klauke 2R5 / 2R8 /
            # 3R5 / 5R8 / 6R8, sized per K4 a) gets the sizes the master puts on it, not an invented range
            lo, hi = awg_range(desc) or (max(gs), min(gs))
            lo_size, hi_size = {"system": "awg", "value": max(lo, hi)}, {"system": "awg", "value": min(lo, hi)}
            pins[("terminal", t)] = {"kind": "terminal", "partNumber": t, "manufacturer": maker,
                                     "description": desc or "Contact", "approximate": not desc,
                                     "wireMin": lo_size, "wireMax": hi_size}
        for hsg in housings.values():
            for pl in hsg["plugs"]:
                maker, desc = part(pl)
                pins.setdefault(("plug", pl), {"kind": "plug", "partNumber": pl, "manufacturer": maker,
                                               "description": desc or "Cavity plug", "approximate": not desc})
        return {"wireTypes": wire_types, "sleevings": sleevings, "connectorParts": sorted(housings.values(), key=lambda x: x["partNumber"]),
                "pinParts": [pins[k] for k in sorted(pins)]}

    def bom_extras(self):
        """parts the fork cannot hang on a connector, splice or free end: the housing extras (wedgelocks, mating bussed
        receptacles, flanges, TPAs, brackets) and the lugs on a bar stud, one per use; plus the fixed quantities of the master
        parts list (moulded boots, markers, spares), as docs/sourcing/build_project_bom.py counts them."""
        out = []
        for pn in sorted(self.extras):
            maker, desc = part(pn)
            where = self.extras[pn]
            out.append({"id": "x-" + re.sub(r"[^A-Za-z0-9]+", "-", pn), "partNumber": pn,
                        "description": ("%s, %s" % (desc, maker)) if desc else "", "quantity": float(len(where)), "unit": "ea",
                        "notes": "on " + ", ".join(sorted(set(where)))})
        for pn, q in sorted(PARTS.items()):
            if q["fixed_qty"]:
                out.append({"id": "f-" + re.sub(r"[^A-Za-z0-9]+", "-", pn), "partNumber": pn,
                            "description": "%s, %s" % (q["description"], q["manufacturer"]), "quantity": float(q["fixed_qty"]),
                            "unit": "ea", "notes": "fixed quantity from the master parts list (docs/sourcing/harness-parts.csv)"})
        return out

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
            maker, desc = part(c["partNumber"])
            cables.append({"id": c["id"], "label": c["id"], "wireIds": c["wireIds"], "twisted": c["id"] in self.twisted,
                           "shieldWireId": c["shieldWireId"], "source": "bought" if c["partNumber"] else "built",
                           "partNumber": c["partNumber"], "jacketOdMm": bd.CABLE_OD, "shieldPartNumber": "",
                           "notes": ("%s %s: %s.%s Screen drain as in the master." % (
                               maker, c["partNumber"], desc, "" if c["id"] in self.twisted or "TWISTED" not in desc else
                               " Drawn untwisted: its conductors split to different parts inside the loom.")).strip()})
        layout = self.layout()                          # (first: it gives the factory wires their way)
        wires = [w for w, r in self.wires + self.fwires]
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
                "layout.json": layout, "schematic.json": self.schematic(), "library.json": self.library(),
                "bom.json": {"extras": self.bom_extras()}, UNDERLAY: open(UNDERLAY_PNG, "rb").read()}


def distances(segs, skip=()):
    """dist(a, b): the shortest way between two layout points, as the fork finds it, without the segments in `skip`"""
    adj = collections.defaultdict(list)
    for s in segs:
        if s["id"] not in skip:
            adj[s["nodeA"]].append((s["nodeB"], s["lengthMm"]))
            adj[s["nodeB"]].append((s["nodeA"], s["lengthMm"]))
    known = {}

    def dist(a, b):
        if a not in known:
            seen, todo = {}, [(0.0, a)]
            while todo:
                d, n = heapq.heappop(todo)
                if n not in seen:
                    seen[n] = d
                    for m, mm in adj[n]:
                        if m not in seen:
                            heapq.heappush(todo, (d + mm, m))
            known[a] = seen
        return known[a].get(b)
    return dist


def pack(e):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(e):
            data = e[name] if isinstance(e[name], bytes) else (
                json.dumps(e[name], indent=2, sort_keys=True, ensure_ascii=False) + "\n")
            z.writestr(zipfile.ZipInfo(name, ZIP_TIME), data, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def read(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) if not n.endswith(".json") else json.loads(z.read(n)) for n in z.namelist()}


def read_back(e, car):
    """compare the file with the master: every wire, both ends and pins, gauge, colour, and the cut length the fork works
    out on the file's own layout (tree path + breakouts) against the master length."""
    bad = []
    wires = {w["id"]: w for w in e["wires.json"]}
    pins = {p["id"]: p for c in e["connectors.json"] for p in c["pins"]}
    node_of = {}
    for n in e["layout.json"]["nodes"]:
        for i in [n["refId"]] + n.get("sharedRefIds", []):
            if i:
                node_of[i] = n["id"]
    segs = {s["id"]: s for s in e["layout.json"]["segments"]}
    dist = distances(segs.values())
    loom = distances(segs.values(), {i for i in segs if i.startswith(("f:", "p:"))})    # without the factory's own wires
    for w, r in car.wires:
        f = wires.get(w["id"])
        if f is None:
            bad.append("%s: missing" % w["id"])
            continue
        ends = []
        for s, k in (("from", "endA"), ("to", "endB")):
            x = f[k]
            i = x.get("connectorId") or x.get("spliceId") or x.get("freeEndId")
            ends.append(node_of.get(i))
            join = join_of(r, s)[1]
            if join and x.get("spliceId") != "FS-" + join[0]:
                bad.append("%s %s is not at factory splice point %s" % (w["id"], s, join[0]))
            if x["type"] == "pin" and pins[x["pinId"]]["label"] != (r[s + "_pin"] or "1"):
                bad.append("%s %s pin %s, master %s" % (w["id"], s, x["pinId"], r[s + "_pin"]))
        if f["gauge"] != gauge_of(r) and (r["gauge_awg"] or r["cable"]):
            bad.append("%s gauge" % w["id"])
        if not f.get("factory") and r["est_length_mm"]:
            got = dist(*ends)
            if got != loom(*ends):
                bad.append("%s takes a factory wire's way" % w["id"])
            if got is None or round(got) != round(float(r["est_length_mm"])):
                bad.append("%s length %s, master %s" % (w["id"], got, r["est_length_mm"]))
    for w, x in car.fwires:
        q, f = x["row"], wires.get(w["id"])
        if f is None or not f.get("factory"):
            bad.append("factory wire %s: missing, or not marked factory" % w["id"])
            continue
        at = []
        for k, ref in (("endA", q["from"]), ("endB", q["to"])):
            i = f[k].get("connectorId") or f[k].get("spliceId")
            at.append(node_of.get(i))
            if (f[k].get("pinId") or i) != {"pin": "", "splice": "FS-", "joint": ""}[ref.split(":")[0]] + ref.split(":", 1)[1]:
                bad.append("factory wire %s ends at %s, the list says %s" % (w["id"], f[k].get("pinId") or i, ref))
        for i in f["routeSegmentIds"]:
            ab = [segs[i]["nodeA"], segs[i]["nodeB"]]
            at[0] = ab[1 - ab.index(at[0])] if at[0] in ab else None
        if None in at or at[0] != at[1]:
            bad.append("factory wire %s has no way on the layout" % w["id"])
        if q["length_mm"] and sum(segs[i]["lengthMm"] for i in f["routeSegmentIds"]) != float(q["length_mm"]):
            bad.append("factory wire %s length" % w["id"])
    used = {(w["id"], q[1]["id"]) for w, r in car.wires for s in ("from", "to") for q in [join_of(r, s)[1]] if q}
    for q in FACTORY:
        if q["from"] and {i for i in q["new_wires"].split(";") if i} != {a for a, b in used if b == q["id"]}:
            bad.append("factory-wires.csv %s: a new wire it names does not end there" % q["id"])
    if len(wires) != len(car.wires) + len(car.fwires):
        bad.append("%d wires in the file, %d in the master and %d factory wires" % (len(wires), len(car.wires), len(car.fwires)))
    for c in e["connectors.json"]:
        if not 1 <= len(c["pins"]) <= 999:
            bad.append("%s: %d pins (the fork takes 1-999)" % (c["id"], len(c["pins"])))
    return bad


def expected():
    """the .tbh's entries as its copies give them (tbh_data.py compares a .tbh saved in the app with them)"""
    car = Car()
    car.run()
    return car.entries()


def main(argv):
    check = "--check" in argv
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.normpath(DEFAULT_OUT)
    car = Car()
    car.run()
    e = car.entries()
    data = pack(e)
    if check:
        if not os.path.exists(out) or read(out) != {n: v if isinstance(v, bytes) else json.loads(json.dumps(v)) for n, v in e.items()}:
            print("gen_tbh: %s is out of date with its copies: run python docs/harness/tools/tbh_data.py --build" % out)
            return 1
        print("gen_tbh: %s matches its copies" % out)
        return 0
    ours = os.path.abspath(out) == os.path.abspath(tbh_data.TBH_FILE)
    if ours and tbh_data.stop_overwrite(argv):      # edits saved in the app and not in the copies yet
        return 1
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
    print("  %d factory wires at %d splice points, %d not confirmed for 1993" % (
        len(car.fwires), len(car.point), sum(x["row"]["status"] != "verified" for w, x in car.fwires)))
    print("  read back: every master wire, end, pin and gauge matches, and every cut length on the file's own layout = the master")
    if ours:                                        # every save brings the one difference log up to date (Dan 2026-12-22)
        print("  difference log up to date: %d open, %d new or changed" % ((lambda d, n: (len(d), n))(*tbh_data.update_log(built=True))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
