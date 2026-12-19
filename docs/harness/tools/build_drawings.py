#!/usr/bin/env python
"""The harness layout trees and per-harness wire lists, from the ONE master wire list (DECISIONS B5 / B6).

Harnesses are BUILT in harness.design (Dan 2026-11-01); this script makes no drawings. The layout and schematic PDFs it
used to write are retired (git history keeps them). What it still does, for the master and the other scripts:

  1. LAYOUT TREE  `tools/<set>.layout.json` (nodes, xy, segments, place / place_oem) plus `route_trees` built from the
                  approved route data (Routes 16 / 17; B8): every wire end is placed and every wire is routed. The tree
                  is the ONLY length source (Dan N69 a): for each harness in PLACED the master `est_length_mm` is the
                  tree length, written by --write-lengths, never by hand, and --check fails on any difference; a
                  harness not in PLACED keeps its estimate. An INTEGRAL row (`is_integral`: a bus bar's copper;
                  Dan N55 a) and a through-connector pair (`is_connector_pass`, the
                  RADLOK pairs) have both ends placed but no length. harness.design generators import `Harness` /
                  `route()` from here for the same tree.
  2. WIRE LISTS   the per-harness wire lists in docs/harness/wirelists/ (Option A, DECISIONS "Wire lists"): an .xlsx and
                  a .csv (the Wires sheet, master ids and names) per harness, removal rows skipped (`is_removal`); both
                  are read back by --check. The CSV is the only wiring CSV besides the master (check_wiring F1, Dan B2 a).
  3. DRB102 MAP   docs/harness/drawings/DRB102-bulkhead-map.png (insert face, from the master); build_pin_chart.py reads
                  DRB_COLS / DRB_SIZE.
  Also: `od()` / `dr25_for()` give the DR-25 size per segment for docs/sourcing/build_project_bom.py.

    python docs/harness/tools/build_drawings.py [set]          write the wire lists and the DRB102 map
    python docs/harness/tools/build_drawings.py --write-tree-mm  write the layout's cabin segment lengths from its one mm
    model (tree_mm: node car-mm spots + via points + extras; DECISIONS B8 "One mm model"); --check fails on a difference
python docs/harness/tools/build_drawings.py --check [set]  fail if a wire end is not on the tree, a PLACED harness's
                                                              master length differs from its tree length, or a wire
                                                              list / the DRB102 map is stale
    python docs/harness/tools/build_drawings.py --lengths [harness ...]        the before -> after list (default PLACED;
                                                              any harness, for its lengths step); writes nothing
    python docs/harness/tools/build_drawings.py --write-lengths [harness ...]  write it into the master (PLACED only, after
                                                              Dan OKs the list, L2 a), then rewrite the wire lists
    python docs/harness/tools/build_drawings.py --self-test    prove the length check fails on a broken copy (CI)
"""
import collections
import csv
import glob
import hashlib
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(HARNESS))
MASTER = os.path.join(HARNESS, "MASTER-wirelist.csv")
DRAWINGS = os.path.join(HARNESS, "drawings")

STYLE = "own-drawings v5 (one colour per wire, approved routes)"   # part of the DRB102 map digest: do not change
# M22759/16 nominal finished OD (mm) by AWG, for the bundle size (est); a cable core counts as its cable
OD = {24: 1.17, 22: 1.32, 20: 1.57, 18: 1.85, 16: 2.11, 14: 2.41, 12: 2.97, 10: 3.81, 8: 5.08}
CABLE_OD = 4.5
# SAE J1127 SGX battery cable (`BC-*`) nominal OD (mm) by gauge: Southwire SPEC 50050 "General Purpose Automotive Battery Cable (SGX)"
# Table 1 (4 AWG 0.374 in, 2 AWG 0.428 in, 1/0 0.523 in; cabletechsupport.southwire.com/tile/53/spec/50050, read 2026-12-08)
BC_OD = {"4": 9.50, "2": 10.87, "1/0": 13.28}
# DR-25 heat-shrink sizes in the part library: (part number, expanded ID, recovered ID) in mm
DR25 = [("DR-25-3/16-0", 4.8, 2.4), ("DR-25-1/4-0", 6.4, 3.2), ("DR-25-3/8-0", 9.53, 4.8), ("DR-25-1/2-0", 12.7, 6.4),
        ("DR-25-3/4-0", 19.0, 9.5), ("DR-25-1-0", 25.4, 12.8), ("DR-25-1-1/2-0", 38.1, 19.0), ("DR-25-2-0", 51.0, 25.4)]


# ------------------------------------------------------------------------------------------------ inputs
def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def is_removal(r):
    """A removal row: a factory wire taken OUT of the car, back to its last live point (B5 "no row, no cut"; README
    "What stays and what goes"). Marked by `oem_method` "remove ..." and `wire_pn` "none (removed)", no gauge or length.
    check_wiring.py audits it; no generator builds, routes, sizes or buys it."""
    return (r.get("oem_method") or "").strip().lower().startswith("remove") or \
        (r.get("wire_pn") or "").startswith("none (removed)")


def is_integral(r):
    """An INTEGRAL row (Dan N55 a, 2026-11-07): a link that is part of a bought part, not a wire to cut - a bus bar's copper
    between two stud splices (the alternator fuse is a real inline holder since Dan H3 a, 2026-11-27; a bussed plug has no bridge since
    Dan R6, 2026-11-08). `wire_pn` INTEGRAL: no length, no route, no BOM or cut-list line, no length check."""
    return (r.get("wire_pn") or "") == "INTEGRAL"


# a fuse-box end (Dan N64 a, 2026-11-07): one ring terminal per wire on a POWER / LOGIC box stud, named "<bar or fuse>, <stud> stud"
BOX_RING = re.compile(r"^T-(PWR|LOG)-")
# Dan K7 a (2026-12-15): the NEG bar GND stud takes ONE Klauke 2R8 lug crimped on both 10 AWG wires (w66, w_cabin_gnd): the one
# ring terminal that may carry two wires (N65 a "one ring per wire" holds everywhere else); id -> most wires. Bought once (BOM).
SHARED_LUG = {"T-PWR-NEG-GND-1": 2}
# a stud of a bought bar drawn as a splice (the engine-bay jump bar 2104 studs, Dan 2026-11-07; the MRBF fuse block's
# output stud went with Dan H3 a, 2026-11-27): each wire end on it is its own lug (its terminal_pn), and its neighbours join through INTEGRAL links
STUD_SPLICE = re.compile(r"^SP-JUMP-\d$")


def ring_signal(r, s):
    """The global signal of a fuse-box ring terminal: the part of its master name before ", " ("POWER box NEG bar", "POWER box
    + bar", "LOGIC box Bus 1", "POWER box AMI OUT-3 fuse"); every stud on one bar shares it, so harness.design reads them as one
    net (Dan N64 a). None for any other end."""
    if r[s + "_type"] != "terminal" or not BOX_RING.match(r[s + "_id"]):
        return None
    return r[s + "_name"].split(", ")[0]


# Which master ids belong to which fuse box (box ring terminals, the LOGIC fuse slots, the box relays). Since Dan R1 a
# (2026-11-09) the harness files draw no box groups (box_groups); relabel uses this only to name a relay's box.
# (old group id, name, old group part, member test)
BOX_GROUPS = (
    ("gFB100P", "POWER box (ST185-FB-100P)", "gp_fb_100p",
     lambda i: i.startswith("T-PWR-") or i in ("K-EFI", "K-FAN", "K-FAN2")),
    ("gFB100L", "LOGIC box (ST185-FB-100L)", "gp_fb_100l",
     lambda i: i == "LOGIC" or i.startswith("T-LOG-") or i in ("K-HL", "K-HR", "K-HORN", "K-ETB", "K-ACC", "K-EPS-EN", "K-ON", "K-DRL", "K-POD")),
)
# box_groups' old `outside` argument (Dan N80 a); no groups since R1 a, kept so the callers stay unchanged
BOX_GROUP_OUTSIDE = {"AB-cabin 2": ("K-ACC",)}


def _seat_map():
    """sot/fuse-relay-map.csv: box relay master id -> (box name, seat); the LOGIC fuse outputs by their slot."""
    rows = list(csv.DictReader(open(os.path.join(os.path.dirname(MASTER), "..", "..", "sot", "fuse-relay-map.csv"), encoding="utf-8")))
    box = {"B1": "POWER box", "B2": "LOGIC box", "B3": "Trunk relay block"}   # B3: Dan S1 a 2026-11-09
    return {r["master_id"]: (box[r["bank"]], r["position"]) for r in rows if r["bank"] in box and r["kind"] == "relay"}


def box_seat_ends(doc):
    """Fuse box guts are not drawn (Dan 2026-11-09, "you're not drawing the fuse box guts"; 2026-11-07 "draw each wire as a wire
    end coming to the box"; DECISIONS "Bus bars and fuse box ends"): a box relay (a relay seated in the POWER / LOGIC box) and the
    LOGIC fuse outputs are no connectors in a harness file. Each harness wire that lands on one ends on its own terminal,
    labelled box, seat and terminal ("LOGIC box seat M8, terminal 86 - DRL relay (K-DRL)"), drawn where that cavity was (its
    pin sits where the cavity pin sat, so every route stays); in the layout each seat end gets its own copy of the connector's
    stub (same node, same length; Dan A25 a, 2026-11-12: a 0 mm bundle counts as no set length and the formboard flags it), so
    no routed length changes. A relay outside the boxes (K-EPS, RLY-DRL) stays; the trunk relay block is a box too (K-FP, Dan S1 a 2026-11-09)."""
    seats = _seat_map()
    sid_ = lambda s: re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    pn_of = {(r["wire_id"], r[s + "_id"], r[s + "_pin"]): r[s + "_terminal_pn"] for r in master_rows() for s in ("from", "to")
             if r.get("wire_id") and r[s + "_terminal_pn"] and not r[s + "_terminal_pn"].upper().startswith(("TBD", "NONE"))}
    conds = doc.get("wires", []) + [q for c in doc.get("cables", []) for q in c["cores"] + ([c["shield"]] if "shield" in c else [])]
    keep = []
    for c in doc.get("connectors", []):
        mid = c["id"][2:].replace("_", "-") if c["id"].startswith("c_") else None
        if mid not in seats and mid != "LOGIC":
            keep.append(c)
            continue
        box, seat = seats.get(mid, ("LOGIC box", None))
        p, lp = c.get("schematicPosition"), c.get("layoutPosition")
        stubs = [b for b in doc.get("bundles", []) if c["id"] in (b.get("sourceId"), b.get("targetId"))]
        assert len(stubs) <= 1, "box seat %s is not on one stub" % c["id"]
        n_at = 0
        for i, cv in enumerate(c["cavities"]):
            ends = [e for w in conds for e in (w.get("source"), w.get("target")) if e and e["id"] == c["id"] and e["handle"] == cv["id"]]
            if not ends:
                continue
            d = cv.get("designation", "")
            tid = "t_%s__%s" % (c["id"][2:], sid_(d))
            lab = ("%s seat %s, terminal %s - %s" % (box, seat, d, c.get("label", mid)) if seat
                   else "%s fuse output %s" % (box, d))
            t = {"id": tid, "type": "Loose", "label": lab, "width": c.get("width", 240)}
            # Dan A35 (2026-11-13): the seat end carries its real crimp contact (the master's terminal PN; relabel() takes the
            # part from library 5LO8 and sets the terminal type; a PN not in the library stays a plain end)
            pns = {pn_of.get((w["id"][2:], mid, d)) for w in conds for e in (w.get("source"), w.get("target"))
                   if e and e["id"] == c["id"] and e["handle"] == cv["id"]} - {None}
            if len(pns) == 1:
                t["_pn"] = pns.pop()
                tp = lib_part(_LAYOUT_CACHE.get("lib"), "terminalParts", t["_pn"])
                if tp:      # relabel() already ran (its library is known): the part goes on now
                    del t["_pn"]
                    t["type"], t["partId"] = tp["type"], tp["id"]
                    if tp["id"] not in {p["id"] for p in doc.get("terminalParts", [])}:
                        doc.setdefault("terminalParts", []).append(tp)
                elif "lib" in _LAYOUT_CACHE:
                    del t["_pn"]
            if p is not None:
                t["schematicPosition"] = {"x": p["x"], "y": p["y"] + 30 * (i + 1)}
            if lp is not None:
                # each seat end on its own copy of the stub, side by side at the old connector spot: every routed length
                # stays the stub length (lengths = master); formboard.regular combs them out
                n_at += 1
                t["layoutPosition"] = {"x": lp["x"] + 30 * (n_at - 1), "y": lp["y"]}
                if stubs:
                    s = {k: v for k, v in stubs[0].items() if k != "layoutPoints"}
                    s["id"] = "b_seat_" + tid[2:]
                    s["sourceId" if s["sourceId"] == c["id"] else "targetId"] = tid
                    doc["bundles"].append(s)
            doc.setdefault("terminals", []).append(t)
            for e in ends:
                e["id"], e["handle"] = tid, "Terminal"
        if n_at and stubs:
            doc["bundles"].remove(stubs[0])
    doc["connectors"] = keep
    gone = {c["id"] for c in doc.get("connectors", [])}
    doc["mates"] = [m for m in doc.get("mates", []) if m["sourceId"] in gone and m["targetId"] in gone] if "mates" in doc else None
    if doc.get("mates") is None:
        doc.pop("mates", None)
    return doc


def prune_parts(doc):
    """Drop every document part nothing uses any more (a box relay, its socket contacts, a mount): a part stays only if some
    element (or a kept part's configuration accessory) refers to it, so the BOM shows no quantity-0 rows (Dan R1 a, 2026-11-09)."""
    def ids(x, out):
        if isinstance(x, dict):
            for k, v in x.items():
                if (k == "partId" or k.endswith("PartId")) and isinstance(v, str):
                    out.add(v)
                else:
                    ids(v, out)
        elif isinstance(x, list):
            for v in x:
                ids(v, out)
        return out
    # a document's copy of a part is the library part as is, configurations and their default contacts included, so every
    # part comes out InSync with library 5LO8 (Dan V2 a, 2026-11-11; part library sync 2026-11-12: the old drop of a default
    # contact no cavity uses made the document part OutOfSync)
    refs = ids({k: v for k, v in doc.items() if not k.endswith("Parts")}, set())
    parts = {p["id"]: p for k, v in doc.items() if k.endswith("Parts") for p in v}
    todo = list(refs & set(parts))
    while todo:             # a kept part keeps its configuration accessories (contacts, plugs, locks, mounts)
        p = parts[todo.pop()]
        for c in p.get("configurations", []):
            for a in c.get("accessories", []):
                if a.get("partId") in parts and a["partId"] not in refs:
                    refs.add(a["partId"])
                    todo.append(a["partId"])
    for k in [k for k in doc if k.endswith("Parts")]:
        doc[k] = [p for p in doc[k] if p["id"] in refs]
        if not doc[k]:
            del doc[k]
    return doc


def box_groups(doc, outside=()):
    """The fuse boxes in a generated harness file (Dan R1 a, 2026-11-09: box insides live only in the box CAD model; the harness
    stops at the box). No device groups any more: box_seat_ends turns each box relay / LOGIC fuse output end into a labelled
    terminal, the box stud rings stay plain terminals, and nothing box-related is excludeFromBom, so every harness wire counts in
    the app's lengths and BOM. prune_parts then drops the parts nothing uses. `outside` is kept for the callers (unused)."""
    box_seat_ends(doc)
    prune_parts(doc)
    return doc


def ungroup(doc):
    """genroute.py: lift every group member to the root under the id the rest of the document uses for it ("<group id>-<id>",
    cavities too), so the router sees every node; regroup() puts them back. Returns what regroup() needs."""
    saved = []
    for g in doc.get("groups", []):
        keep = {}
        for key, ns in g["document"].items():
            for n in ns:
                m = dict(n, id=g["id"] + "-" + n["id"])
                if "cavities" in n:
                    m["cavities"] = [dict(cv, id=g["id"] + "-" + cv["id"]) for cv in n["cavities"]]
                doc.setdefault(key, []).append(m)
            keep[key] = [g["id"] + "-" + n["id"] for n in ns]
        saved.append((g, keep))
    return saved


def regroup(doc, saved):
    """Undo ungroup(): each lifted member goes back into its group under its own id (positions as they are now)."""
    for g, keep in saved:
        pre = g["id"] + "-"
        for key, ids in keep.items():
            byid = {n["id"]: n for n in doc[key]}
            out = []
            for q in ids:
                n = byid[q]
                m = dict(n, id=q[len(pre):])
                if "cavities" in n:
                    m["cavities"] = [dict(cv, id=cv["id"][len(pre):]) for cv in n["cavities"]]
                out.append(m)
            g["document"][key] = out
            doc[key] = [n for n in doc[key] if n["id"] not in set(ids)]
            if not doc[key]:
                del doc[key]
    return doc


# ------------------------------------------------------------------------------------------------ plain labels (Dan 2026-11-08)
# DECISIONS "harness.design files (B6)" R1-R9: a connector / splice / terminal is named in plain words (the master's
# <end>_name, no internal code), a pin shows its basic signal (the master's <end>_desc, one name per net), a wire label says
# what that wire is for (the master's wire_label, never its id), notes never repeat a label, no empty connectors, a bussed plug
# is drawn mated to its bussed receptacle (no bridges), ring terminals carry their maker part. relabel() applies them to a
# generated document after placement, so positions stay as placed.
OEM_DEV = {'JB1': 'J/B No.1', 'IE1': 'Cowl plug IE1', 'IG2': 'Cowl plug IG2', 'II1': 'Cowl plug II1', 'RB4': 'R/B No.4',
           'I2': 'Cowl splice I2', 'C13': 'Cluster plug C13 (B)', 'C14': 'Cluster plug C14 (C)', 'C16': 'Combination switch plug C16 (B)',
           'C17': 'Cruise clutch switch C17', 'S9': 'Stop lamp switch S9', 'R10': 'Dimmer R10', 'A15': 'A/C amplifier A15',
           'A32': 'A/C amplifier A32', 'A1': 'Ambient temp sensor A1', 'A4': 'A/C compressor A4', 'A5': 'A/C pressure switch A5',
           'H1': 'LH headlamp H1', 'H2': 'RH headlamp H2', 'F5': 'LH side marker F5', 'F6': 'RH side marker F6',
           'F7': 'LH front turn lamp F7', 'F8': 'RH front turn lamp F8', 'F9': 'Wiper motor F9', 'R2': 'LH pop-up motor R2',
           'R3': 'RH pop-up motor R3', 'W1': 'Washer motor W1', 'R8': 'Pop-up relay R8'}
CABLE_NAMES = {'CAB-RSPUR': 'Rear wheel speed cable (cabin)', 'CAB-ETBS': 'Throttle sensor cable', 'CAB-CAN-CSB': 'Switch board CAN cable',
               'CAB-CAN-CLU': 'Cluster CAN cable', 'CAB-CAN-RD': 'RealDash Pi CAN cable', 'CAB-TURBO-C': 'Turbo speed cable (cabin)',
               'CAB-ETBS-C': 'Throttle sensor cable (cabin)', 'CAB-CAM-C': 'Cam sensor cable (cabin)', 'CAB-APS1': 'Pedal sensor 1 cable',
               'CAB-APS2': 'Pedal sensor 2 cable', 'CAB-FSPUR': 'Front wheel speed cable (cabin)', 'CAB-CAM': 'Cam sensor cable',
               'CAB-TURBO': 'Turbo speed cable', 'CAB-CRANK-C': 'Crank sensor cable (cabin)', 'CAB-KNOCK1-C': 'Knock sensor cable (cabin)',
               'CAB-ETBM-C': 'Throttle motor cable (cabin)', 'CAB-CANBH-BC': 'CAN-Lambda CAN cable (cabin)', 'CAB-CRANK': 'Crank sensor cable',
               'CAB-ETBM-AE': 'Throttle motor cable', 'CAB-KNOCK1': 'Knock sensor cable', 'CAB-LAMCAN-BE': 'CAN-Lambda CAN cable',
               'CAB-CAN-ECU': 'ECU CAN cable', 'CAB-CAN-T2': 'CAN trunk cable, switch board to cluster',
               'CAB-CAN-T3': 'CAN trunk cable, cluster to Pi', 'CAB-RL': 'RL wheel speed sensor cable', 'CAB-RR': 'RR wheel speed sensor cable',
               'CAB-FL': 'FL wheel speed sensor cable', 'CAB-FR': 'FR wheel speed sensor cable'}
# the mating bussed receptacle of each bussed DT plug (Dan R6; TE DEUTSCH, the master's housing_extra "(bussed receptacle)").
# Sources (A37, 2026-11-13): te.com product pages DT04-12PA-P021 "REC, 12P, GRY, BUSBAR 1X12, NICKEL, A" / DT04-08PA-P021
# "REC, 8P, GRY, BUSBAR 1X8, NICKEL, A" (one bus joining every pin, 13 A per pin, key A); TE customer drawing DT04-12PA-P021
# rev C1 (2025-06-25): mates with DT06-12SA, 12 pin busbar 78 A max, wedge lock included (green), no separate part number.
# The 8-way drawing was not reachable: its wedge lock and bus rating are as library 5LO8 says, unconfirmed. Library 5LO8 wins
# (relabel takes the part from it); this copy is only the fallback and says the same.
BUSSED_RCPT = {12: {"id": "cp_dt04_12pa_p021", "partNumber": "DT04-12PA-P021", "manufacturer": "TE DEUTSCH",
                    "description": "CONNECTOR, RECEPTACLE, DT, 12 POS, BUSSED 1 X 12, NICKEL PINS MOULDED IN, 13 A PER PIN, "
                                   "78 A BUS, WEDGELOCK INCLUDED, GRAY", "color": "Gray", "gender": "Male",
                    "hasShell": False, "numberOfCavities": 12,
                    "url": "https://www.digikey.com/en/products/detail/te-connectivity-deutsch-connectors/DT04-12PA-P021/9923072"},
               8: {"id": "cp_dt04_08pa_p021", "partNumber": "DT04-08PA-P021", "manufacturer": "TE DEUTSCH",
                   "description": "CONNECTOR, RECEPTACLE, DT, 8 POS, BUSSED 1 X 8, NICKEL PINS MOULDED IN, 13 A PER PIN, "
                                  "52 A BUS, WEDGELOCK INCLUDED, GRAY", "color": "Gray", "gender": "Male",
                   "hasShell": False, "numberOfCavities": 8}}


def _sid(s):
    return re.sub(r'[^A-Za-z0-9]', '_', s)


def oem_short(i, p, cowl=False):
    """A factory lead's terminal label (R4 short, R1 plain): device words, its 1993 code, the pin - "Cluster plug C14 (C) pin 8"."""
    if i == 'JB1' and '-' in p:
        return 'J/B No.1 %s pin %s' % tuple(p.split('-', 1))
    if i == 'W1':
        return 'Washer motor W1 pin %s (%s)' % (p, 'cowl lead' if cowl else 'at the motor')
    if i in ('H1', 'H2') and p in ('DRL', 'TURN'):
        return '%s %s lead' % (OEM_DEV[i], 'DRL' if p == 'DRL' else 'turn')
    return '%s pin %s' % (OEM_DEV.get(i, i), p)


def short_oem_note(t):
    """R4: an OEM splice note stops at the factory wire and where it lands: "Splice to OEM wire Y - cluster plug C14 (C) pin 8"."""
    if not t.startswith('Splice to OEM wire '):
        return t
    head, _, rest = t.partition(' - ')
    return head + (' - ' + rest.split(', ')[0] if rest else '')


def lib_part(lib, kind, pn):
    """A copy of library 5LO8's part of this type and part number (`lib` = the generator's library dump parts), or None:
    a generated part that is in the library is the library's own, so the document is InSync (Dan V2 a)."""
    p = next((p for p in (lib or {}).get(kind, []) if p.get('partNumber') == pn), None)
    return json.loads(json.dumps(p)) if p else None


def relabel(doc, rows=None, lib=None):
    """Apply Dan's 2026-11-08 label rules (R1-R9, DECISIONS "harness.design files (B6)") to a generated document in place,
    after placement: plain names, wire labels, short notes, bussed receptacles mated to their plugs, no empty connectors,
    ring terminal parts. `lib`: the library dump's parts; a ring terminal or bussed receptacle part found there is used as is
    (V2 a). Returns doc."""
    rows = rows if rows is not None else master_rows()
    if lib is not None:
        _LAYOUT_CACHE["lib"] = lib      # box_seat_ends takes its seat contacts from the same library (Dan A35)
    names, oem, label_of, ring_pn = {}, {}, {}, collections.defaultdict(set)
    for r in rows:
        if r.get('wire_id') and r.get('wire_label'):
            label_of[r['wire_id']] = r['wire_label']
        for s in ('from', 'to'):
            i, t = r[s + '_id'], r[s + '_type']
            if not i:
                continue
            if t == 'OEM':
                oem[_sid('%s-%s' % (i, r[s + '_pin']))] = oem_short(i, r[s + '_pin'])
                oem[_sid('%s-%s cowl' % (i, r[s + '_pin']))] = oem_short(i, r[s + '_pin'], True)
            elif r[s + '_name']:
                names.setdefault(_sid(i), r[s + '_name'])
            if t == 'terminal' and r.get('wire_id') and not is_integral(r):
                ring_pn[_sid(i)].add(r[s + '_terminal_pn'])
    names[_sid('T-AT-DOOR')] = 'Door switch line, J/B No.1 1B pin 11'
    def boxed(mid):
        for gid, gname, gp, test in BOX_GROUPS:
            if test(mid):
                return gname.split(' (')[0]
    ids = {_sid(r[s + '_id']): r[s + '_id'] for r in rows for s in ('from', 'to') if r[s + '_id']}
    removed = set()
    # connectors: plain names; a box relay says which box it sits in; drop a connector with no wired cavity (R5)
    mated = {m[k] for m in doc.get('mates', []) for k in ('sourceId', 'targetId')}
    keep = []
    for c in doc.get('connectors', []):
        cid = c['id']
        if cid.endswith('_MATE'):
            base = names.get(cid[2:-5])     # Dan A37: a plug-in part is named by its own part number, never by its host's name
            mpn = next((p.get('partNumber') for p in doc.get('connectorParts', []) if p['id'] == c.get('partId')), None)
            c['label'] = ('Plug-in part %s (in %s)' % (mpn or 'TBD', base)) if base else c['label']
        elif cid.startswith('c_') and cid[2:] in names:
            nm, mid = names[cid[2:]], ids.get(cid[2:], '')
            box = boxed(mid) if mid.startswith('K-') else None
            code = mid if mid.startswith(RELAY_CODE) and mid not in nm else None      # Dan 2026-11-08: relays keep their code
            extra = ', '.join(x for x in (code, box) if x)
            c['label'] = '%s (%s)' % (nm, extra) if extra else nm
        if c.get('cavities') and all(cv.get('notConnected') for cv in c['cavities']) and cid not in mated:
            removed.add(cid)
            continue
        keep.append(c)
    doc['connectors'] = keep
    for key in ('splices', 'diodes', 'resistors'):
        for n in doc.get(key, []):
            nm = names.get(n['id'][2:])
            if not nm:
                continue
            away = re.findall(r'; to ([^,;]+),', n.get('label') or '')
            n['label'] = nm + (' (continues in %s)' % ' and '.join(dict.fromkeys(a.strip() for a in away)) if away else '')
    for cab in doc.get('cables', []):
        k = ids.get(cab['id'][4:], cab.get('label'))
        cab['label'] = CABLE_NAMES.get(k, cab.get('label'))
    tparts = {}
    for t in doc.get('terminals', []):
        tid = t['id'][2:]
        if tid in oem:
            t['label'] = oem[tid]
        else:
            base = next((b for b in sorted(names, key=len, reverse=True) if tid == b or tid.startswith(b + '_')), None)
            if base:
                rest = tid[len(base):].strip('_')
                t['label'] = names[base] + (' (%s)' % ('CAN H' if rest.startswith('CAN_H') else 'CAN L' if rest.startswith('CAN_L') else '')
                                            if rest.startswith(('CAN_H', 'CAN_L')) else '')
                pns = {p for p in ring_pn.get(base, ()) if p and not p.upper().startswith(('TBD', 'FLYING', 'INTEGRAL'))}
                if t.get('type') == 'Ring' and len(pns) == 1:      # R7: the ring terminal's maker part (one PN on that stud)
                    pn = pns.pop()
                    tparts.setdefault(pn, lib_part(lib, 'terminalParts', pn) or {
                        "id": "tp_" + _sid(pn).lower(), "partNumber": pn, "type": "Ring",
                        "description": "Ring terminal %s (master terminal_pn)" % pn})
                    t['partId'] = tparts[pn]['id']
        pn = t.pop('_pn', None)      # a box seat end's crimp contact (Dan A35, box_seat_ends): the library's terminal part
        tp = lib_part(lib, 'terminalParts', pn) if pn and lib else None
        if tp:
            tparts.setdefault(pn, tp)
            t['type'], t['partId'] = tp['type'], tp['id']
        if '; ' in (t.get('signal') or ''):      # R3: one signal type per stud, never a list of what lands on it
            t['signal'] = t['signal'].split('; ')[0]
    if tparts:
        have = {p['id'] for p in doc.get('terminalParts', [])}
        doc.setdefault('terminalParts', []).extend(p for p in tparts.values() if p['id'] not in have)
    for w in doc.get('wires', []):      # R2: a wire label says what that wire is for
        il = w.get('identLabel') or ''
        key = il if il in label_of else il.split(': ')[0]      # an INTEGRAL link reads "<id>: <text>" (gen_heavydc)
        if key in label_of:
            w['identLabel'] = label_of[key]
    # R6: a bussed plug, mated to its bussed receptacle; every pin one global signal (the bus), no bridges
    for c in list(doc.get('connectors', [])):
        mid = ids.get(c['id'][2:], '')
        if not mid.startswith('BUS-'):
            continue
        n = len(c['cavities'])
        part = BUSSED_RCPT.get(n)
        if not part:
            continue
        part = lib_part(lib, 'connectorParts', part['partNumber']) or part
        if not any(p['id'] == part['id'] for p in doc.get('connectorParts', [])):
            doc.setdefault('connectorParts', []).append(dict(part))
        for cv in c['cavities']:
            if cv.get('signal'):
                cv['global'] = True
        rid = c['id'] + '_RCPT'
        plug_pn = next((r[s + '_housing_pn'] for r in rows for s in ('from', 'to') if r[s + '_id'] == mid
                        and r[s + '_housing_pn']), None)      # the master's plug part (the document's part may come later)
        rc = {"id": rid, "label": bussed_rcpt_name(names.get(c['id'][2:], mid), plug_pn, part['partNumber']),
              "width": c.get('width', 240), "partId": part['id'],
              "cavities": [{"id": "%s_RCPT.%d" % (c['id'][2:], k), "designation": str(k)} for k in range(1, n + 1)]}
        if 'schematicPosition' in c:
            rc['schematicPosition'] = {"x": c['schematicPosition']['x'] + 330, "y": c['schematicPosition']['y']}
        if 'layoutPosition' in c:
            lp, other = c['layoutPosition'], None
            for b in doc.get('bundles', []):
                o = b['targetId'] if b['sourceId'] == c['id'] else b['sourceId'] if b['targetId'] == c['id'] else None
                if o:
                    other = next((x.get('layoutPosition') for k in ('branchPoints', 'connectors', 'terminals', 'splices')
                                  for x in doc.get(k, []) if x['id'] == o), None)
                    pts = b.get('layoutPoints') or []
                    if pts:     # a bent stub: face away from the bend next to the plug, not the far node (Dan 2026-11-09)
                        other = (pts[-1] if b['targetId'] == c['id'] else pts[0])['layoutPosition']
                    break
            dx, dy = (lp['x'] - other['x'], lp['y'] - other['y']) if other else (1, 0)
            ux, uy = (1 if dx > 0 else -1 if dx < 0 else 0), (1 if dy > 0 else -1 if dy < 0 else 0)
            if abs(dx) >= abs(dy): uy = 0
            else: ux = 0
            rc['layoutPosition'] = {"x": lp['x'] + 150 * (ux or 1 if not uy else 0), "y": lp['y'] + 150 * uy}
        doc['connectors'].append(rc)
        doc.setdefault('mates', []).append({"id": "m_" + c['id'][2:] + "_RCPT", "sourceId": c['id'], "targetId": rid})
    # notes: R4 short OEM splice notes; plain names for codes; nothing about a removed connector
    code_ids = sorted({i for i in ids.values() if '-' in i and _sid(i) in names}, key=len, reverse=True)
    gone = {ids.get(x[2:], x) for x in removed}
    for key in ('schematicNotes', 'layoutNotes'):
        for nt in doc.get(key, []):
            t = short_oem_note(nt.get('text') or '')
            tid = nt['id'][len('n_oem_t_'):] if nt['id'].startswith('n_oem_t_') else None
            if tid in oem and t.startswith('Splice to OEM wire '):      # "Splice to OEM wire Y - cluster plug C14 (C) pin 8"
                lab = oem[tid]
                lab = lab[0].lower() + lab[1:] if len(lab) > 1 and lab[1].islower() else lab
                t = '%s - %s' % (t.split(' - ')[0], lab)
            if gone:
                parts = re.split(r'(?<=[.]) (?=[A-Z0-9][A-Za-z0-9-]*: )', t)
                t = ' '.join(p for p in parts if not any(p.startswith(g + ':') for g in gone))
            if nt['id'] != 'n_title':      # the title note is the file's own story; every other note names parts in plain words
                for i in code_ids:
                    t = re.sub(r'(?<![A-Za-z0-9_-])%s(?![A-Za-z0-9_-])' % re.escape(i), names[_sid(i)], t)
                t = re.sub(r'(?<![A-Za-z0-9_])(?:w|wc|cab)_[a-z0-9_]+(?![A-Za-z0-9_])',
                           lambda m: '"%s"' % label_of[m.group(0)] if m.group(0) in label_of else m.group(0), t)
                t = re.sub(r'(?:^|(?<=\. ))(.+?): \1[,;] ', r'\1: ', t)      # R4: never the label twice
            nt['text'] = t
    if removed:      # a dropped connector takes its stub bundle with it (sweep 5, 2026-11-10: gen_cabin left bn_c_ECU_C)
        doc['bundles'] = [b for b in doc.get('bundles', []) if b['sourceId'] not in removed and b['targetId'] not in removed]
    relabel.removed = sorted(removed)      # the empty connectors dropped (R5), for the generator's report
    check_mate_names(doc)
    return doc


def bussed_rcpt_name(plug_name, plug_pn, rcpt_pn):
    """Dan A37 (2026-11-13): each half of a bussed pair is named by its own part number and only the bussed half is called
    bussed. The plug's master name is "<circuit> plug <its DT06 part> (<where>)" (check_wiring B3); its bussed receptacle is
    the same circuit and place with its own part: "<circuit> bussed receptacle <its DT04 ...-P021 part> (<where>)"."""
    key = 'plug %s' % plug_pn
    if not plug_pn or key not in plug_name or re.search(r'\bbus(sed)?\b', plug_name, re.I):
        raise ValueError("A37: bussed plug name %r must read '<circuit> plug %s (<where>)'" % (plug_name, plug_pn))
    return plug_name.replace(key, 'bussed receptacle %s' % rcpt_pn, 1)


def _raises(fn):
    try:
        fn()
        return False
    except ValueError:
        return True


def check_mate_names(doc):
    """Gate (Dan A37, 2026-11-13): the two halves of every mate are different parts, so they never share one name: neither
    label equals or starts with the other, and of a bussed pair only the receptacle (a ...-P021 part) says "bussed"."""
    cons = {c['id']: c for c in doc.get('connectors', [])}
    pn = {p['id']: p.get('partNumber') or '' for p in doc.get('connectorParts', [])}
    bad = []
    for m in doc.get('mates', []) or []:
        a, b = cons.get(m['sourceId']), cons.get(m['targetId'])
        if not a or not b:
            continue
        la, lb = (a.get('label') or '').strip(), (b.get('label') or '').strip()
        if not la or not lb or la == lb or la.startswith(lb) or lb.startswith(la):
            bad.append('%s / %s share the name %r / %r' % (a['id'], b['id'], la, lb))
        is_bus = {x['id']: pn.get(x.get('partId'), '').endswith('-P021') for x in (a, b)}
        if any(is_bus.values()):      # a bussed pair: the receptacle says "bussed", the plug never "bussed" or "bus plug"
            for x, lx in ((a, la), (b, lb)):
                says = re.search(r'\bbus(sed)?\b', lx, re.I)
                if bool(says) != is_bus[x['id']] or (is_bus[x['id']] and not re.search(r'\bbussed\b', lx, re.I)):
                    bad.append('%s %r: only the bussed half (a ...-P021 part) is called bussed' % (x['id'], lx))
    if bad:
        raise ValueError('A37 mate names: ' + '; '.join(bad))
    return True


# B9 6 in OEM pigtails: the new wire is spliced onto the factory lead at these front devices (lamps, pop-ups, ambient
# sensor, wiper; README "What stays and what goes"), even where an older oem_method says "terminated at the device's plug"
PIGTAIL_DEVICES = {'H1', 'H2', 'R2', 'R3', 'F5', 'F6', 'F7', 'F8', 'F9', 'A1'}


def oem_splices(r):
    """The OEM ends of a wire that is spliced onto a factory wire, with that wire's colour code from `oem_wire_colour`:
    [(side, colour)], colour '' when the master gives none (README "Pin text": the note `Splice to OEM wire X-X`, Dan
    2026-11-04 Y6). An end counts when its own method splices or solders onto a factory lead, or it is a B9 pigtail
    device. Two OEM ends: `oem_wire_colour` / `oem_method` are "from / to"; one value for two ends belongs to the end
    `oem_location` names. A device's own plug (A4, A5, the washer motor W1) is no splice."""
    if is_removal(r) or not r.get('wire_id'):
        return []
    sides = [s for s in ('from', 'to') if r[s + '_type'] == 'OEM']
    cols = [c.strip() for c in (r.get('oem_wire_colour') or '').split(' / ')]
    meths = [m.strip() for m in (r.get('oem_method') or '').split(' / ')]
    split = len(sides) == 2 and len(meths) == 2
    def spliced(k, s):
        # per end: its half of a "from / to" method, else (two OEM ends, one method) its own terminal text
        how = (meths[k] if split else (r[s + '_terminal_pn'] or '') + ('' if len(sides) == 2 else ' ' + meths[0])).lower()
        return r[s + '_id'] in PIGTAIL_DEVICES or 'splice' in how or 'solder onto' in how
    ends = [(k, s) for k, s in enumerate(sides) if spliced(k, s)]
    out = []
    for k, s in ends:
        if len(sides) == 2 and len(cols) == 2: col = cols[k]
        elif len(sides) == 2 and len(ends) == 2:      # one colour, two spliced ends: the end oem_location names
            col = cols[0] if ('%s pin %s' % (r[s + '_id'], r[s + '_pin'])) in (r.get('oem_location') or '') else ''
        else: col = cols[0]
        col = re.sub(r'\s*\(.*\)$', '', col).strip()
        out.append((s, col if re.match(r'^[A-Z]{1,2}(-[A-Z]{1,2})?$', col) else ''))
    return out


_PLACE = re.compile(r'kick|dash|cowl|glove|ECU|column|steering|pedal|fender|corner|firewall|panel|cluster|centre|center|'
                    r'under|behind|front|rear|trunk|console', re.I)


def oem_splice_note(r, s, col):
    """The full OEM splice note for end `s` of row `r` (README "Pin text", Dan 2026-11-05 N16 a): `Splice to OEM wire X-X`,
    then the OEM connector / housing code (1993), the OEM pin, what the factory wire is and where the splice sits, e.g.
    `Splice to OEM wire G-Y - cluster plug C13 (B) pin 11, turn RH indicator, behind the cluster`. Built from the end's own
    master fields (`<s>_id`, `<s>_pin`, `<s>_name`, `<s>_desc`) and its half of `oem_location`; a part the master does not
    give reads TBD."""
    oid, pin, name = r[s + '_id'], r[s + '_pin'], r[s + '_name']
    sides = [x for x in ('from', 'to') if r[x + '_type'] == 'OEM']
    segs = [g.strip() for g in (r.get('oem_location') or '').split(' / ')] if len(sides) == 2 else [r.get('oem_location') or '']
    seg = segs[0]
    if len(sides) == 2 and len(segs) == 2:
        mine = [g for g in segs if '%s pin %s' % (oid, pin) in g or ' %s ' % oid in ' %s ' % g]
        seg = mine[0] if len(mine) == 1 else segs[sides.index(s)]
    # code and pin: J/B and R/B cavities are "<plug>-<pin>" / "<fuse>-<pin>" in the master
    if oid == 'JB1' and '-' in pin:
        code, pin = 'J/B No.1 ' + pin.split('-')[0], pin.split('-', 1)[1]
    elif oid == 'RB4':
        m = re.search(r'pin (\d+)', name)
        code, pin = 'R/B No.4', (m.group(1) if m else pin)
    else:
        m = re.search(re.escape(oid) + r' (\([A-Z]\))', name)
        code = oid + (' ' + m.group(1) if m else '')
    # the device words before the code ("cluster plug", "LH headlamp"); none for the J/B / R/B cavities
    pre = (' ' + name + ' ').split(' ' + oid + ' ')[0] if (' ' + oid + ' ') in (' ' + name + ' ') else re.sub(r'\spin \d.*$', '', name)
    pre = re.sub(r'\([^)]*\)', '', re.sub(r'^OEM\b', '', pre.strip()))
    pre = re.sub(r'\s+', ' ', pre).strip(' ,')
    if oid in ('JB1', 'RB4'): pre = ''
    what_where = (pre + ' ' if pre else '') + code + ' pin ' + pin
    # what the factory wire is: oem_location after " - ", less its cite, colour and side remarks; else the end's own text
    circ = seg.split(' - ', 1)[1] if ' - ' in seg else ''
    circ = re.split(r'[;:]', circ)[0]
    circ = re.sub(r'\s*\([^)]*(EWD|p\.\d)[^)]*\)', '', circ)
    circ = re.sub(r'^[A-Z]{1,2}(-[A-Z]{1,2})?,\s*', '', circ).strip(' ,')
    loc = ''
    parts = [p.strip() for p in circ.split(',')]
    if len(parts) > 1 and _PLACE.search(parts[-1]):
        circ, loc = ', '.join(parts[:-1]), parts[-1]
    if not circ: circ = (r.get(s + '_desc') or '').strip() or 'TBD'
    # where: a place in the end's name, else in oem_location after the code, else a B9 pigtail, else TBD
    if not loc:
        for p in re.findall(r'\(([^)]*)\)', name):
            if _PLACE.search(p) and not re.fullmatch(r'[A-Z]', p): loc = p; break
    for txt in (seg, name):
        if loc: break
        m = re.search(r'(?:%s|pin \S+)(?: pin \S+)?(?: [A-Z]{2,3})?,\s*([^,;]+)' % re.escape(oid), txt)
        if m and _PLACE.search(m.group(1)): loc = m.group(1).split(' - ')[0].strip()
    if not loc and oid in ('C12', 'C13', 'C14'): loc = 'behind the cluster'
    if not loc and oid in PIGTAIL_DEVICES: loc = 'at the device, 6 in OEM pigtail'
    return 'Splice to OEM wire %s - %s, %s, %s' % (col, what_where, circ, loc or 'location TBD')


# Schematic text sizes in harness.design (measured in the app, Dan N99 a, 2026-11-08): a terminal's label tag sits 25 px
# above its 30-high box (a connector's label is inside its header row); a note's text (xs font, line height 14.4 px, 0.6 em
# padding top and bottom) is centred on its 30-high row, about 50 characters a line at the widest width, 360.
LABEL_H, LINE_H = 25, 14.4


def note_lines(text, width=360):
    """Estimated number of text lines of a schematic note (word-wrapped, about 50 characters a line at width 360)."""
    import textwrap
    return max(1, len(textwrap.wrap(text or '', max(10, width * 50 // 360))))


def note_h(text, width=360):
    """Estimated drawn height (px) of a schematic note, its text plus the 0.6 em padding above and below."""
    return LINE_H * (note_lines(text, width) + 1)


def end_span(node, notes=()):
    """An end's extent relative to its y, as ((top, bottom) of its box with a terminal's label tag above it, (top, bottom)
    of the text of the notes on its top row or None, (top, bottom) of a label tag wider than the box or None). The notes
    (an OEM splice note, a connector's N/C note) sit in their own column beside the end, their text centred on its top row;
    a terminal's label tag is centred over its box, about 30 + 5.3 px a character wide, so a long one reaches into the
    note column."""
    box = (0, 30 + 30 * len(node['cavities']) + (30 if node.get('shell') else 0)) if 'cavities' in node else (-LABEL_H, 30)
    txt = None
    for t in notes:
        half = LINE_H * note_lines(t) / 2
        txt = (min(15 - half, txt[0]), max(15 + half, txt[1])) if txt else (15 - half, 15 + half)
    wide = 'cavities' not in node and 30 + 5.3 * len(node.get('label') or '') > node.get('width', 150) + 20
    return box, txt, ((-LABEL_H, -4) if wide else None)


def text_step(prev_span, span, gap=5, note_gap=8, tag_gap=3):
    """The smallest grid step (a multiple of 30) from one stacked end's y to the next's that keeps their boxes and label
    tags `gap` apart, their notes' text `note_gap` apart and a wide label tag `tag_gap` clear of the note above it (Dan
    N99 a, 2026-11-08: spread out only where the text is)."""
    (b1, t1, _), (b2, t2, w2) = prev_span, span
    need = b1[1] - b2[0] + gap
    if t1 and t2: need = max(need, t1[1] - t2[0] + note_gap)
    if t1 and w2: need = max(need, t1[1] - w2[0] + tag_gap)
    return int(math.ceil(need / 30.0)) * 30


def span_rows(span):
    """(top, bottom) of everything an end draws (box, label tag, note text), for keeping other wires' rows out of it."""
    parts = [p for p in span if p]
    return min(p[0] for p in parts), max(p[1] for p in parts)


# A new fuse box's harness wire landings, in cavity order, for its harness.design part (library 5LO8): the box drawing's
# "harness wires at the fuses" sheet is the source. LOGIC (B2): ST185-FB-100L rev V.01 sheet 3 (models folder
# st185_fusebox_1101 revB = cad/fusebox rev 7): the two M5 bus feed lugs, the 21 mini fuse outputs, the two own fuse inputs.
BOX_CAVITIES = {'LOGIC': ['BUS1'] + ['BUS1-%d' % i for i in range(1, 11)] + ['BUS2'] + ['BUS2-%d' % i for i in range(1, 10)] +
                ['BUS2-12', 'BUS2-12 IN', 'BUS2-13', 'BUS2-13 IN'],
                # trunk relay block (B3, part ST185-FB-BATT rev 7, Dan V2 a / A11): drawing ST185-FB-100B; its one harness wire
                # landing is the battery feed in on the bar's M6 stud (cad/fusebox/rev8/wiring_plan.json fb_batt cav "in", BATT +);
                # the AMI 40 A fuse, its jumper to the relay and the relay K1 (K-FP, its own part) are not landings of the block
                'BATT-RELAY-BLOCK': ['BATT']}


def master_rows(removed=False):
    """The master as rows, with the field names the drawing code uses (from_conn = the end ID ...). Removal rows are
    left out (they are not wires to build) unless `removed` is set."""
    with open(MASTER, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if removed or not is_removal(r)]
    for r in rows:
        for s in ("from", "to"):
            r[s + "_conn"], r[s + "_conn_name"] = r[s + "_id"], r[s + "_name"]
        r["circuit_id"] = r["circuit"]
    return rows


def own_harnesses():
    """Every drawing set: one per tools/<set>.layout.json."""
    return sorted(os.path.basename(p)[:-len(".layout.json")] for p in
                  __import__("glob").glob(os.path.join(HERE, "*.layout.json")))


def pending_harnesses():
    drawn = set()
    for s in own_harnesses():
        drawn |= set(load(os.path.join(HERE, "%s.layout.json" % s)).get("harnesses", [s]))
    return sorted({r["harness"] for r in master_rows()} - drawn)


def set_harnesses(h):
    return load(os.path.join(HERE, "%s.layout.json" % h)).get("harnesses", [h])


def rows_for(h, rows=None):
    """Every wire row of the set (owned by one of its harnesses, or passing through one) plus its spare rows."""
    hs = set(set_harnesses(h))
    out = []
    for r in rows if rows is not None else master_rows():
        if r["wire_id"] and (r["harness"] in hs or hs & set(x.strip() for x in r["passes_through"].split("/"))):
            out.append(r)
        elif not r["wire_id"] and r["harness"] in hs:
            out.append(r)
    return out


def paths(h):
    return {"dir": DRAWINGS, "layout": os.path.join(HERE, "%s.layout.json" % h)}


# ------------------------------------------------------------------------------------------------ the model
class Harness:
    def __init__(self, h):
        self.h = h
        self.set = set(set_harnesses(h))
        self.p = paths(h)
        self.layout = load(self.p["layout"])
        add_route_trees(self.layout)
        add_node_drops(self.layout)
        allrows = master_rows()
        self.rows = rows_for(h, allrows)
        self.wires = [r for r in self.rows if r["wire_id"]]
        self.spares = [r for r in self.rows if not r["wire_id"]]
        # a node's home = the harness whose rows use it most (a node is drawn once, in its home)
        use = collections.defaultdict(collections.Counter)
        self.name, self.housing = {}, {}
        for r in allrows:
            for s in ("from", "to"):
                i = r[s + "_id"]
                if i:
                    use[i][r["harness"]] += 1
                    self.name.setdefault(i, r[s + "_name"])
                    if r[s + "_housing_pn"] and r[s + "_housing_pn"] != "TBD":
                        self.housing.setdefault(i, r[s + "_housing_pn"])
        self.home = {i: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for i, c in use.items()}
        self.problems = []
        self.tree()

    # --- what an end is ------------------------------------------------------------------------------
    def end_key(self, r, s):
        t, c = r[s + "_type"], r[s + "_conn"]
        if t == "cable screen":
            return ("screen", c)
        if t == "OEM":   # a factory tap is its locator AND its name: two taps on one locator (W1 motor / cowl lead) stay apart
            return ("oem", c + "|" + r[s + "_pin"] + "|" + r[s + "_name"])
        return (t, c)

    def local(self, r, s):
        """True when this end is drawn in this set (else it is the far end on another harness)."""
        t, c = r[s + "_type"], r[s + "_conn"]
        if t == "cable screen":
            return True
        if t == "OEM":
            return r["harness"] in self.set
        return self.home.get(c) in self.set

    def owner_of(self, r, s):
        return self.home.get(r[s + "_conn"], "")

    def kind(self, key):
        t, c = key
        if t == "connector":
            if c.startswith("BUS-"):
                return "bus"
            if c.startswith("ECU-"):
                return "ecu"
            return "conn"
        return {"splice": "splice", "resistor": "part", "diode": "part", "terminal": "term", "oem": "oem",
                "screen": "screen"}.get(t, "conn")

    def title(self, key, r=None, s=None):
        t, c = key
        if t == "oem":
            return (r[s + "_conn_name"] if r else c.split("|")[0])
        if t == "screen":
            return "%s cable screen (floats at the device end)" % c
        nm = (r[s + "_name"] if r is not None else self.name.get(c, "")) or ""
        return "%s - %s" % (c, nm) if nm and not nm.startswith(c) else (nm or c)

    def part_no(self, c):
        return self.housing.get(c, "")

    # --- the layout tree ---------------------------------------------------------------------------------
    def tree(self):
        L = self.layout
        self.adj = {n: [] for n in L["nodes"]}
        for a, b, mm in L["segments"]:
            if a not in self.adj or b not in self.adj:
                self.problems.append("layout segment %s-%s names an unknown node" % (a, b))
                continue
            self.adj[a].append((b, mm))
            self.adj[b].append((a, mm))

    def place(self, r, s):
        t, c = r[s + "_type"], r[s + "_conn"]
        if t == "OEM":
            name = (c + " " + r[s + "_conn_name"]).lower()      # plain names (Dan 2026-11-08) start with a capital
            for pat, node in self.layout.get("place_oem", []):
                if pat.lower() in name:
                    return node
            return None
        return self.layout["place"].get(c)

    def path(self, a, b):
        if a == b:
            return [a]
        prev, todo = {a: None}, [a]
        while todo:
            n = todo.pop(0)
            for m, _ in self.adj.get(n, []):
                if m not in prev:
                    prev[m] = n
                    todo.append(m)
        if b not in prev:
            return None
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1]

    def seg_len(self, a, b):
        return next(mm for m, mm in self.adj[a] if m == b)

    def route(self, r):
        a, b = self.place(r, "from"), self.place(r, "to")
        for s, n in (("from", a), ("to", b)):
            if n is None:
                self.problems.append("%s: %s end %s %s is not placed on the layout (add it to %s.layout.json place)" % (
                    r["wire_id"], s, r[s + "_type"], r[s + "_conn"], self.h))
        if is_integral(r):      # both ends must still be placed (a splice reached only by links too); no route, no length
            return [], None
        if a is None or b is None:
            return None, None
        p = self.path(a, b)
        if p is None:
            self.problems.append("%s: no layout path from %s to %s" % (r["wire_id"], a, b))
            return None, None
        end = self.layout.get("end_allowance_mm", 100)      # termination and service loop at a connector / terminal end
        spl = self.layout.get("splice_allowance_mm", end)    # strip and solder at a splice end (Dan T7 b, 2026-11-10: 25 mm)
        mm = sum(self.seg_len(x, y) for x, y in zip(p, p[1:])) + sum(spl if r[e + "_type"] == "splice" and not STUD_SPLICE.match(r[e + "_id"]) else end for e in ("from", "to"))
        return p, mm


def od(r):
    """nominal finished OD of one master row (mm), for the DR-25 size of a segment. 6 AWG TXL has no maker OD yet (TXL sheets
    stop at 8 AWG): it falls back to 1.6, TBD (BACKLOG)."""
    if r["cable"]:
        return CABLE_OD
    g = r["gauge_awg"]
    if is_battery_cable(r):
        return BC_OD[g]
    return OD.get(int(g), 1.6) if g.isdigit() else 1.6


def is_battery_cable(r):
    """a battery cable `BC-*` (SAE J1127 SGX). Dan H9 a (2026-12-08): a battery cable run on its own is not covered (its jacket is
    the cover); where it runs in a bundle with other wires, that bundle's DR-25 (or expandable sleeving) is sized with it."""
    return (r.get("wire_pn") or "").startswith("BC-")


def dr25_for(bundle_mm):
    for pn, exp, rec in DR25:
        if exp >= bundle_mm * 1.15 and rec <= bundle_mm:
            return pn
    return next((pn for pn, exp, rec in DR25 if exp >= bundle_mm * 1.15), DR25[-1][0])


# ------------------------------------------------------------------------------------------------ master lengths from the tree
# PLACED (Dan N69 a, 2026-11-07; DECISIONS "Placement and lengths (B8)"): the harnesses Dan has placed whose lengths step
# (OPEN-ITEMS row 183 phase 4, Dan L2 a) is done. Their master `est_length_mm` is the tree length, written only by
# --write-lengths, and --check fails on any difference. A harness joins here at its lengths step, once Dan OKs its
# before -> after list (--lengths <harness>); until then it keeps its estimate. AntiTheft joined 2026-11-07 (Dan N70 a).
# CabinPower joined 2026-11-08 (Dan approved the N120 seed layout as is; H1 a). RearFuel joined 2026-11-09 (Dan O1 a).
PLACED = ("AB-cabin", "AB-engine", "EngineRoom-C", "HeavyDC", "Dash", "AntiTheft", "CabinPower", "WheelSpeed-Front",
          "WheelSpeed-Rear", "RearFuel")
LENGTH_COL = "est_length_mm"


def is_connector_pass(r):
    """A row joining the two halves of one through-connector (the RADLOK cabin / engine plug pairs `w_rl_pos` / `w_rln`,
    Dan D2 2026-11-04): it is the connector itself, not a wire to cut, so it has no length (blank in the master)."""
    return (r["from_type"] == r["to_type"] == "connector" and r["from_id"] != r["to_id"]
            and r["from_housing_pn"] not in ("", "TBD") and r["from_housing_pn"] == r["to_housing_pn"])


def _mm_text(v):
    return "" if v in (None, "") else str(int(round(float(v))))


def tree_lengths(H, only=PLACED):
    """[(wire_id, harness, master, tree)] for every wire owned by a harness in `only`: the master `est_length_mm` and the
    tree length as the master writes it (route(): tree path + `end_allowance_mm` at each end); '' for an INTEGRAL row or
    a through-connector pair (no length); None when the wire does not route (H.problems says why)."""
    out = []
    for r in H.wires:
        if r["harness"] not in only:
            continue
        if is_integral(r) or is_connector_pass(r):
            tree = ""
        else:
            tree = H.route(r)[1]
            tree = None if tree is None else _mm_text(tree)
        out.append((r["wire_id"], r["harness"], r[LENGTH_COL].strip(), tree))
    return out


def length_changes(H, only=PLACED):
    """The rows of tree_lengths() whose master length is not the tree length (unrouted wires left to H.problems)."""
    return [x for x in tree_lengths(H, only) if x[3] is not None and _mm_text(x[2] or None) != x[3]]


def _field_spans(line):
    """(start, end) of each field of one CSV line, quotes kept, so one field is replaced without re-quoting the rest."""
    spans, i, n = [], 0, len(line)
    while True:
        j = i
        if j < n and line[j] == '"':
            j += 1
            while True:
                k = line.index('"', j)
                if k + 1 < n and line[k + 1] == '"':
                    j = k + 2
                    continue
                j = k + 1
                break
        while j < n and line[j] != ",":
            j += 1
        spans.append((i, j))
        if j >= n:
            return spans
        i = j + 1


def set_master_lengths(text, new):
    """The master text with `est_length_mm` set per {wire_id: mm text}; only that field of those lines changes (line
    endings and every other field's quoting kept). Fails if a wire id is not found or a line is not one whole record."""
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(eol)
    head = next(csv.reader([lines[0]]))
    wi, li = head.index("wire_id"), head.index(LENGTH_COL)
    left = dict(new)
    for k, line in enumerate(lines[1:], 1):
        if not line:
            continue
        rec = next(csv.reader([line]))
        if len(rec) != len(head):
            raise SystemExit("master line %d is not one whole record (%d fields): not written" % (k + 1, len(rec)))
        if rec[wi] in left:
            a, b = _field_spans(line)[li]
            lines[k] = line[:a] + left.pop(rec[wi]) + line[b:]
    if left:
        raise SystemExit("not written: wire id(s) not in the master: %s" % ", ".join(sorted(left)))
    return eol.join(lines)


def lengths_list(changes):
    for wid, hn, before, after in changes:
        print("   %-16s %-22s %6s -> %s" % (hn, wid, before or "(blank)", after or "(blank)"))


def lengths_run(argv):
    """--lengths [harness ...]: print the before -> after list (default PLACED; any harness for its lengths step, L2 a).
    --write-lengths [harness ...]: write it into the master (PLACED harnesses only), then rewrite the wire lists."""
    write = "--write-lengths" in argv
    hs = tuple(a for a in argv if not a.startswith("-")) or PLACED
    unknown = [h for h in hs if h not in {r["harness"] for r in master_rows()}]
    if unknown:
        raise SystemExit("no such harness in the master: %s" % ", ".join(unknown))
    if write and set(hs) - set(PLACED):
        raise SystemExit("not written: %s not in PLACED; add it there once Dan OKs its before -> after list (L2 a, N69 a)"
                         % ", ".join(sorted(set(hs) - set(PLACED))))
    changes, problems = [], []
    for s in own_harnesses():
        if not set(hs) & set(set_harnesses(s)):
            continue
        H = Harness(s)
        changes += length_changes(H, hs)
        problems += H.problems
    for p in problems:
        print("PROBLEM", p)
    print("master lengths from the tree (%s): %d change(s)" % (", ".join(hs), len(changes)))
    lengths_list(changes)
    if not write or not changes:
        return 1 if problems else 0
    if problems:
        raise SystemExit("not written: %d problem(s)" % len(problems))
    with open(MASTER, encoding="utf-8", newline="") as f:
        text = f.read()
    # Build the new text first, then swap it in: a failure leaves the master untouched (it used to be emptied).
    new_text = set_master_lengths(text, {wid: after for wid, hn, before, after in changes})
    if not new_text.strip():
        raise SystemExit("not written: the new master text is empty")
    tmp = MASTER + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(new_text)
    os.replace(tmp, MASTER)
    print("wrote", os.path.relpath(MASTER, REPO))
    for s in own_harnesses():
        build(s)
    return 0


# ------------------------------------------------------------------------------------------------ checks
def check(h):
    H = Harness(h)
    bad = list(H.problems) + tree_mm_problems(load(H.p["layout"]))
    for r in H.wires:
        H.route(r)
    bad += [x for x in H.problems if x not in bad]
    for wid, hn, before, after in length_changes(H):
        bad.append("%s (%s): master est_length_mm %s, tree length %s - lengths come from the tree only (N69 a): show Dan "
                   "the list (build_drawings.py --lengths), then --write-lengths" % (wid, hn, before or "blank", after or "blank"))
    for name in wirelist_harnesses(H):
        gen = wirelist_rows(H, name)[1]
        have, want_wl = xlsx_digest(wirelist_path(name)), wirelist_digest(H, name)
        if have != want_wl:
            bad.append("%s is stale (inputs %s, made from %s): run build_drawings.py %s"
                       % (os.path.basename(wirelist_path(name)), want_wl, have or "none", h))
        tag = os.path.basename(wirelist_csv_path(name))
        have_csv, _csv_rows = read_wirelist_csv(name)
        if have_csv != wirelist_csv_text(gen):
            bad.append("%s is %s: run build_drawings.py %s" % (tag, "stale" if have_csv else "missing", h))
        bad += wirelist_readback(name, gen, tag)
    for p in glob.glob(os.path.join(DRAWINGS, "%s-*.pdf" % h)):
        bad.append("%s: drawing PDFs are retired (Dan 2026-11-01; harnesses are built in harness.design): delete it"
                   % os.path.basename(p))
    return bad


def pin_sort(p):
    m = re.match(r"([A-Za-z +/-]*?)(\d+)(.*)", p or "")
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (p or "", 0, "")


# ------------------------------------------------------------------------------------------------ per-harness wire lists
# One From / To wire list per harness (Dan 2026-10-26), generated from the master like every other view. Column names
# follow the harness.design Excel-import example (Wire, From, From Pin, To, To Pin, Signal, Colour, Gauge (AWG), Length (mm);
# Connectors sheet Connector, Part Number: docs.harness.design/guides/excel-import), then the build detail.
WIRELISTS = os.path.join(HARNESS, "wirelists")
# Dan C1 b (2026-11-08, DECISIONS B22): nothing Dan reads carries a code. "Wire" is the wire label (what the wire is for),
# From / To / Splice are plain names; only relay codes stay, after the name (fuse box seats and pins are pins). The master
# ids ride along in "_"-prefixed keys that the CSV / xlsx never print, for the read-back.
WL_COLS = [("Wire", 30), ("From", 34), ("From Pin", 9), ("To", 34), ("To Pin", 9), ("Splice", 30), ("Branch", 11),
           ("Signal", 30), ("Colour", 9), ("Gauge (AWG)", 8), ("Length (mm)", 9), ("Wire Type", 17), ("Cable", 15),
           ("Cable Part Number", 20), ("From Contact PN", 17), ("To Contact PN", 17), ("Built With", 14),
           ("Continues", 50), ("Route Branch", 34), ("OEM Ref", 40), ("Notes", 60)]
RELAY_CODE = ("K-", "RLY-")


def plain_names(rows):
    """master id -> the name Dan reads: the master <end>_name, a relay's code after it (Dan 2026-11-08)."""
    out = {}
    for r in rows:
        for s in ("from", "to"):
            i, p = r[s + "_id"], r[s + "_pin"]
            if not i:
                continue
            n = r[s + "_name"] or i
            n = "%s (%s)" % (n, i) if i.startswith(RELAY_CODE) and i not in n else n
            out.setdefault(i, n)
            out.setdefault((i, p), n)      # a factory id whose ends sit in different spots (A5 pin 4, I2) is named per pin
    return out


def plain_text(t, names, labels):
    """Notes in plain words: master ids (other than relays) -> names, wire ids -> their labels in quotes."""
    if not t:
        return t
    for i in sorted((i for i in names if isinstance(i, str) and "-" in i and not i.startswith(RELAY_CODE)), key=len, reverse=True):
        if i in t:
            t = re.sub(r"(?<![A-Za-z0-9_-])%s(?![A-Za-z0-9_-])" % re.escape(i), names[i], t)
    return re.sub(r"(?<![A-Za-z0-9_])(?:w|wc|cab|br)_[a-z0-9_]+(?![A-Za-z0-9_])",
                  lambda m: '"%s"' % labels[m.group(0)] if m.group(0) in labels else m.group(0), t)


AWG_MM2 = {"1/0": 53.5, "2": 33.6, "4": 21.15, "6": 13.3, "8": 8.37, "10": 5.26, "12": 3.31, "14": 2.08, "16": 1.31, "18": 0.823, "20": 0.519,
           "22": 0.324, "24": 0.205}


def wirelist_harnesses(H):
    return [x for x in H.layout.get("wirelists", []) if x in H.set]


def wirelist_path(name):
    return os.path.join(WIRELISTS, "ST185-%s-wirelist.xlsx" % name)


def wirelist_csv_path(name):
    return os.path.join(WIRELISTS, "ST185-%s-wirelist.csv" % name)


def wirelist_csv_text(rows):
    """The Wires sheet as CSV: the same columns, master ids and names, LF line ends (F1 allows only this generated CSV
    besides the master; Dan B2 a). Removal rows never reach it (master_rows skips them)."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, [c for c, _w in WL_COLS], lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for d in rows:
        w.writerow({k: ("" if v is None else v) for k, v in d.items()})
    return buf.getvalue()


def read_wirelist_csv(name):
    """(text with LF line ends, rows) of the committed CSV, or (None, None)."""
    path = wirelist_csv_path(name)
    if not os.path.exists(path):
        return None, None
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read().replace("\r\n", "\n")
    return text, list(csv.DictReader(io.StringIO(text)))


def write_wirelist_csv(H, name):
    text = wirelist_csv_text(wirelist_rows(H, name)[1])
    if read_wirelist_csv(name)[0] == text:
        return None
    os.makedirs(WIRELISTS, exist_ok=True)
    with open(wirelist_csv_path(name), "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return wirelist_csv_path(name)


def wirelist_digest(H, name):
    """The whole master (trunks and Continues read other harnesses' rows too), this script and the harness name."""
    hs = hashlib.sha256()
    with open(MASTER, "rb") as fh:
        hs.update(fh.read().replace(b"\r\n", b"\n"))
    with open(os.path.abspath(__file__), "rb") as fh:
        hs.update(fh.read().replace(b"\r\n", b"\n"))
    hs.update(name.encode())
    return hs.hexdigest()[:16]


def xlsx_digest(path):
    if not os.path.exists(path):
        return ""
    from openpyxl import load_workbook
    m = re.match(r"inputs ([0-9a-f]{16})", load_workbook(path, read_only=True).properties.keywords or "")
    return m.group(1) if m else ""


BULKHEAD_MATE = {"DRB102-CABIN": "DRB102-ENGINE", "DRB102-ENGINE": "DRB102-CABIN"}
NC = ("NC, floats", "NC")
SOURCE = re.compile(r"^(LOGIC|POWER|JB\d|RB\d|BUS-|GND|ENG-GND)")   # fuse / relay boxes, J/B, buses, ground points

# The From / To rule (DECISIONS B8 "S8 a", Dan 2026-11-10; wire lists T8 b, Dan 2026-11-11): From = the end nearer the
# power or signal source, To = the device end. The one definition: check_wiring D1 holds the master to it, the wire
# lists are written by it (wirelist_rows) and read back against it (wirelist_readback).
S8_HUB = re.compile(r"^(ECU-|BATT-POS$|T-TRUNK-NEG$|LOGIC$|T-PWR-|K-|RLY-|BATT-RELAY-BLOCK$|KILL-SW$|JUMP-POST$|ALT-FUSE$|F-PI$|CB-FP$"
                    r"|JB\d|RB\d|GND-|IE$|T-AT-GND$|T-ENG-BLOCK|T-ALT-B$)")
S8_PASS = re.compile(r"^(DRB102-|RADLOK-|IE1$|IG2$|II1$|EA1$|I2$|I9$)")


def s8_rank(t, i):
    """Where an end (its master type and id) stands in the S8 a order; the lower rank is From. 0 hubs (ECU plugs, battery
    posts, POWER / LOGIC boxes and studs, relays, trunk relay block, kill switch, jump post, inline fuses (F-PI, ALT-FUSE) and the breaker CB-FP, factory J/B /
    R/B, ground points and studs, alternator B+), 1 firewall bulkhead, RADLOK plugs, factory cowl plugs / cowl splices,
    2 bus plugs and splices, 3 resistors and diodes, 4 devices (a floating cable screen is a device end)."""
    if t == "splice":
        return 2
    if S8_HUB.match(i):
        return 0
    if S8_PASS.match(i):
        return 1
    if i.startswith("BUS-"):
        return 2
    return 3 if t in ("resistor", "diode") else 4


def s8_types(rows):
    """End id -> master type, plus how a wire-list end reads ("legs of <splice>" is a splice, 'NC, floats' a screen)."""
    types = {r[s + "_id"]: r[s + "_type"] for r in rows for s in ("from", "to") if r[s + "_id"]}

    def rank(i):
        if i.startswith("legs of "):
            return 2
        return 4 if i == NC[0] else s8_rank(types.get(i, ""), i)
    return rank


def s8_master_first(m, fr, to):
    """True when the wire-list ends (fr, to) stand in their master row's own order: the tie-break of S8 a ("a wire whose
    two ends rank the same keeps its order"). A leg's far end stands on the splice side of its master row."""
    for s, mine, other in (("from", fr, to), ("to", to, fr)):
        if m[s + "_type"] == "splice":
            leg = ("legs of %s" % m[s + "_id"], "-")
            if leg in (mine, other) and mine != other:
                return mine == leg
        elif m[s + "_type"] != "cable screen" and _end(m, s) in (mine, other) and mine != other:
            return mine == _end(m, s)
    return True


def _end(r, s):
    """One wire end as (connector, pin): never a splice and never a blank pin (DECISIONS "Wire lists")."""
    t, i, pin = r[s + "_type"], r[s + "_id"], r[s + "_pin"]
    if t == "cable screen":
        return NC
    if not pin:
        pin = {"terminal": "Lug"}.get(t, "TBD")
    return i, pin


class SpliceNets:
    """Every splice of the master, the wires that land in it, and which one is its trunk (DECISIONS "Wire lists")."""

    def __init__(self, rows):
        self.at = collections.defaultdict(list)          # splice -> [(row, side at the splice)]
        for r in rows:
            for side in ("from", "to"):
                if r[side + "_type"] == "splice":
                    self.at[r[side + "_id"]].append((r, side))
        self._trunk = {}

    @staticmethod
    def other(side):
        return "to" if side == "from" else "from"

    def trunk(self, sp):
        """The heaviest wire if one is heavier than the rest, else the one ECU pin wire, else the one bulkhead wire,
        else the one link to another splice, else the one wire to a power or ground source, else the one wire to a relay
        (the relay's output feeding the splice, e.g. K-HR 87 into SP-HR-HI; sweep 9), else the one factory tap,
        else the longest, else the first by wire ID (DECISIONS "Wire lists" rule 4)."""
        if sp in self._trunk:
            return self._trunk[sp]
        ws = sorted(self.at[sp], key=lambda x: x[0]["wire_id"])

        def far(x):
            r, side = x
            o = self.other(side)
            return r[o + "_type"], r[o + "_id"]

        def one(cands):
            return cands[0] if len(cands) == 1 else None
        g = [(AWG_MM2.get(x[0]["gauge_awg"], 0.0), x) for x in ws]
        top = max(v for v, _x in g) if g else 0
        pick = one([x for v, x in g if v == top and top > 0]) if sum(1 for v, _x in g if v == top) == 1 else None
        pick = pick or one([x for x in ws if far(x)[1].startswith("ECU-")])
        pick = pick or one([x for x in ws if far(x)[1] in BULKHEAD_MATE])
        pick = pick or one([x for x in ws if far(x)[0] == "splice"])
        pick = pick or one([x for x in ws if SOURCE.match(far(x)[1])])
        pick = pick or one([x for x in ws if far(x)[1].startswith("K-")])
        pick = pick or one([x for x in ws if far(x)[0] == "OEM"])
        if not pick:
            lens = [(int(x[0]["est_length_mm"] or 0), x) for x in ws]
            best = max(v for v, _x in lens) if lens else 0
            pick = one([x for v, x in lens if v == best and best > 0])
        self._trunk[sp] = pick or ws[0]
        return self._trunk[sp]

    def far_end(self, sp, via, seen=()):
        """Where a leg into `sp` reaches through the trunk: (connector, pin) or "legs of SP-x", plus the splices passed."""
        r, side = self.trunk(sp)
        if r["wire_id"] == via["wire_id"]:
            return ("legs of %s" % sp, "-"), [sp]
        o = self.other(side)
        if r[o + "_type"] == "splice" and r[o + "_id"] not in seen:
            end, path = self.far_end(r[o + "_id"], r, seen + (sp,))
            return end, [sp] + path
        return _end(r, o), [sp]


def wirelist_rows(H, name, nets=None):
    """Every wire of one harness (its own rows plus the wires of other harnesses that pass through it), Option A:
    From / To are connectors or devices only; the Splice and Branch columns carry the splices."""
    allrows = [r for r in master_rows() if r["wire_id"]]
    nets = nets or SpliceNets(allrows)
    by_pin = collections.defaultdict(list)
    for r in allrows:
        for side in ("from", "to"):
            by_pin[(r[side + "_id"], r[side + "_pin"])].append((r, side))

    def owned(r):
        return r["harness"] == name or name in [x.strip() for x in r["passes_through"].split("/")]
    wires = [r for r in H.rows if r["wire_id"] and owned(r)]
    names = plain_names(allrows)
    labels = {r["wire_id"]: (r.get("wire_label") or r["from_desc"] or r["to_desc"] or r["wire_id"]) for r in allrows}

    def nm(i, pin=None):
        """An end as Dan reads it: plain name ("legs of <splice name>"; 'NC, floats' stays)."""
        if i.startswith("legs of "):
            return "legs of " + names.get(i[8:], i[8:])
        return names.get((i, pin), names.get(i, i))

    def continues(r, ends, splices):
        out = []
        for c, pin in ends:
            mate = BULKHEAD_MATE.get(c)
            for m, side in by_pin.get((mate, pin), []) if mate else []:
                o = SpliceNets.other(side)
                oc, op = _end(m, o) if m[o + "_type"] != "splice" else ("splice", m[o + "_id"])
                far = ("%s pin %s" % (nm(oc, op), op)) if oc != "splice" else names.get(op, op)
                out.append('ST185-%s "%s" at %s pin %s, to %s' % (m["harness"], labels[m["wire_id"]], nm(mate), pin, far))
        for sp in splices:
            other = sorted({x["harness"] for x, _s in nets.at[sp]} - {name})
            if other:
                out.append("%s also joins %s" % (names.get(sp, sp), ", ".join("ST185-" + h for h in other)))
        return "; ".join(out)
    first = {"AB-cabin": ["ECU-A", "ECU-B"], "AB-engine": ["DRB102-ENGINE"]}.get(name, [])
    rank = s8_types(allrows)
    out = []
    for r in wires:
        ft, tt = r["from_type"], r["to_type"]
        side_dev = None
        if ft == "splice" and tt == "splice":
            fr, to = ("legs of %s" % r["from_id"], "-"), ("legs of %s" % r["to_id"], "-")
            splices, branch, dev, oth = [r["from_id"], r["to_id"]], "link", None, None
            fc = tc = "INTEGRAL" if is_integral(r) else "solder splice"
            fd, td = r["from_name"], r["to_name"]
        elif "splice" in (ft, tt):
            sp_side = "from" if ft == "splice" else "to"
            dev = SpliceNets.other(sp_side)
            sp = r[sp_side + "_id"]
            t_row, _t_side = nets.trunk(sp)
            if t_row["wire_id"] == r["wire_id"]:
                fr, to, splices, branch = ("legs of %s" % sp, "-"), _end(r, dev), [sp], "trunk"
                fc, tc = "solder splice", r[dev + "_terminal_pn"]
                fd, td = r[sp_side + "_name"], r[dev + "_name"]
            else:
                to, splices = nets.far_end(sp, r)
                fr, branch = _end(r, dev), ("drain" if r[dev + "_type"] == "cable screen" else "leg")
                fc, tc = r[dev + "_terminal_pn"], "solder splice " + sp
                fd, td = r[dev + "_name"], "via %s" % " > ".join(splices)
        else:
            fr, to, splices = _end(r, "from"), _end(r, "to"), []
            branch = "drain" if "cable screen" in (ft, tt) else ("core" if r["cable"] else ("link" if is_integral(r) else "wire"))
            fc, tc, fd, td = r["from_terminal_pn"], r["to_terminal_pn"], r["from_name"], r["to_name"]
        # T8 b (Dan 2026-11-11): every row reads source end first, by the master's own rule (S8 a); a tie keeps the
        # master row's order
        if (rank(fr[0]), not s8_master_first(r, fr, to)) > (rank(to[0]), False):
            fr, to, fc, tc, fd, td = to, fr, tc, fc, td, fd
        if r["cable"] and branch in ("leg", "trunk"):
            branch += " core"
        sig = r["from_desc"] or r["to_desc"]
        notes = [x for x in (r["from_note"], r["to_note"], r["notes"]) if x]
        if branch.startswith("drain") and NC in (fr, to):
            notes.insert(0, "Screen floats at this end: cut back and seal under heat-shrink")
        oem = "; ".join(x for x in (r["oem_location"], r["oem_wire_colour"] and "OEM colour " + r["oem_wire_colour"],
                                    r["oem_ewd_page"] and "EWD " + r["oem_ewd_page"], r["oem_method"]) if x)
        fc, tc = plain_text(fc, names, labels), plain_text(tc, names, labels)
        out.append({"Wire": labels[r["wire_id"]], "From": nm(*fr), "From Pin": fr[1], "To": nm(*to), "To Pin": to[1],
                    "Splice": " > ".join(names.get(s, s) for s in splices), "Branch": branch, "Signal": sig,
                    "Colour": r["colour"], "Gauge (AWG)": r["gauge_awg"],
                    "Length (mm)": "none (INTEGRAL)" if is_integral(r) else (r["est_length_mm"] or "TBD"), "Wire Type": r["wire_pn"] or ("(cable core)" if r["cable"] else "TBD"),
                    "Cable": CABLE_NAMES.get(r["cable"], r["cable"] and "shielded cable"), "Cable Part Number": r["cable_pn"],
                    "From Contact PN": fc, "To Contact PN": tc, "Built With": "ST185-" + r["harness"],
                    "Continues": continues(r, [fr, to], splices),
                    "Route Branch": plain_text(r["route_branch"], names, labels), "OEM Ref": plain_text(oem, names, labels),
                    "Notes": plain_text(" | ".join(notes), names, labels),
                    "_wire": r["wire_id"], "_from": fr[0], "_from_pin": fr[1], "_to": to[0], "_to_pin": to[1],
                    "_splices": list(splices)})

    def key(d):
        f = d["_from"]
        return (first.index(f) if f in first else len(first) + (1 if f.startswith(("legs of", "NC")) else 0), d["From"],
                pin_sort(d["From Pin"]), d["Wire"], d["_wire"])
    out.sort(key=key)
    return wires, out


def wirelist_ends(H, name, wires):
    """Connectors sheet (every end the harness touches) and Splices sheet (wires joined, total copper)."""
    ends, splices = collections.OrderedDict(), collections.OrderedDict()
    for r in wires:
        for s in ("from", "to"):
            t, i = r[s + "_type"], r[s + "_id"]
            if not i:
                continue
            e = ends.setdefault(i, {"Connector": i, "Part Number": "", "Type": t, "Name": r[s + "_name"], "Extras": "",
                                    "Pin Numbering": "", "Contacts": set(), "Wires": 0})
            e["Wires"] += 1
            if r[s + "_housing_pn"] and not e["Part Number"]:
                e["Part Number"] = r[s + "_housing_pn"]
            if r[s + "_housing_extra"] and not e["Extras"]:
                e["Extras"] = r[s + "_housing_extra"]
            if r[s + "_pin_doc"] and not e["Pin Numbering"]:
                e["Pin Numbering"] = r[s + "_pin_doc"]
            if r[s + "_terminal_pn"]:
                e["Contacts"].add(r[s + "_terminal_pn"])
            if t == "splice":
                sp = splices.setdefault(i, {"Splice": i, "Location / job": r[s + "_name"], "Method": r[s + "_terminal_pn"],
                                            "Wires": [], "mm2": 0.0})
                sp["Wires"].append((r["wire_id"], r["gauge_awg"] or "screen"))
                sp["mm2"] += AWG_MM2.get(r["gauge_awg"], 0.0)
    allrows = [r for r in master_rows() if r["wire_id"]]
    names = plain_names(allrows + list(H.spares))      # Dan C1 b: plain names only (relay codes after the name)
    labels = {r["wire_id"]: (r.get("wire_label") or r["from_desc"] or r["to_desc"] or r["wire_id"]) for r in allrows}
    spare = collections.Counter(r["from_id"] for r in H.spares if r["harness"] == name)
    order = {"connector": 0, "OEM": 1, "terminal": 2, "splice": 3, "resistor": 4, "diode": 5, "cable screen": 6}
    conns = []
    for e in sorted(ends.values(), key=lambda e: (order.get(e["Type"], 9), names.get(e["Connector"], e["Connector"]))):
        e = dict(e)
        e["Contacts"] = ", ".join(sorted(e["Contacts"]))
        e["Spare Cavities"] = spare.get(e["Connector"], 0)
        e["Connector"] = names.get(e["Connector"], e["Connector"])
        conns.append(e)
    nets = SpliceNets(allrows)
    sps = [{"Splice": names.get(v["Splice"], v["Splice"]), "Trunk": labels[nets.trunk(v["Splice"])[0]["wire_id"]],
            "Method": v["Method"], "Wires Joined": len(v["Wires"]), "Total Copper (mm2)": round(v["mm2"], 2),
            "Wires": ", ".join('"%s" (%s AWG)' % (labels[w], g) for w, g in v["Wires"])} for v in splices.values()]
    spares = [{"Connector": names.get(r["from_id"], r["from_id"]), "Cavity": r["from_pin"], "Plug / Contact": r["from_terminal_pn"],
               "Note": r["from_desc"] or r["notes"]} for r in sorted(
                   (r for r in H.spares if r["harness"] == name), key=lambda r: (r["from_id"], pin_sort(r["from_pin"])))]
    return conns, sps, spares


def wirelist_readback(name, rows, tag=None):
    """Check a generated wire list against the master (Option A, DECISIONS "Wire lists"): every wire once, both
    device ends with their pins, gauge and colour; From / To never a splice and never blank; one trunk per splice;
    From is the source end (S8 a / T8 b).
    `rows` are wirelist_rows() rows: since Dan C1 b the printed columns are plain names, so the check reads the master
    ids the rows carry in their "_" keys; the committed CSV / xlsx are held equal to these rows by --check."""
    path = wirelist_path(name)
    rows = [dict(d, Wire=d["_wire"], From=d["_from"], To=d["_to"], Splice=" > ".join(d["_splices"]),
                 **{"From Pin": d["_from_pin"], "To Pin": d["_to_pin"]}) for d in rows]
    allrows = [r for r in master_rows() if r["wire_id"]]
    splices = {r[s + "_id"] for r in allrows for s in ("from", "to") if r[s + "_type"] == "splice"}
    want = {r["wire_id"]: r for r in allrows
            if r["harness"] == name or name in [x.strip() for x in r["passes_through"].split("/")]}
    bad, seen, trunks = [], collections.Counter(), collections.Counter()
    rank = s8_types(allrows)
    tag = tag or os.path.basename(path)
    for d in rows:
        w = d.get("Wire", "")
        seen[w] += 1
        m = want.get(w)
        if not m:
            bad.append("%s: %s is not a wire of %s in the master" % (tag, w, name))
            continue
        for e in ("From", "To"):
            if d[e] in splices or not d[e] or not d[e + " Pin"]:
                bad.append("%s: %s %s is a splice or blank (%r / %r)" % (tag, w, e, d[e], d[e + " Pin"]))
        fr, to = (d["From"], d["From Pin"]), (d["To"], d["To Pin"])
        if (rank(fr[0]), not s8_master_first(m, fr, to)) > (rank(to[0]), False):
            bad.append("%s: %s reads %s -> %s: From is the source end (S8 a / T8 b: hubs, then bulkhead and cowl plugs, "
                       "then bus plugs and splices, then resistors and diodes, then devices; a tie keeps the master's "
                       "order)" % (tag, w, fr[0], to[0]))
        ends = {fr, to}
        col = [x.strip() for x in d["Splice"].split(">") if x.strip()]
        for s in ("from", "to"):
            t = m[s + "_type"]
            if t == "splice" and m[s + "_id"] not in col:
                bad.append("%s: %s Splice column misses %s" % (tag, w, m[s + "_id"]))
            elif t == "cable screen" and NC not in ends:
                bad.append("%s: %s screen end is not 'NC, floats'" % (tag, w))
            elif t not in ("splice", "cable screen") and (m[s + "_id"], m[s + "_pin"] or "Lug") not in ends:
                bad.append("%s: %s lost its end %s %s" % (tag, w, m[s + "_id"], m[s + "_pin"]))
        for col_name, key in (("Gauge (AWG)", "gauge_awg"), ("Colour", "colour")):
            if d[col_name] != m[key]:
                bad.append("%s: %s %s %r, master %r" % (tag, w, col_name, d[col_name], m[key]))
        if d["Branch"].startswith("trunk"):
            trunks[d["Splice"]] += 1
    bad += ["%s: %s listed %d times" % (tag, w, n) for w, n in seen.items() if n > 1]
    bad += ["%s: %s missing" % (tag, w) for w in sorted(set(want) - set(seen))]
    bad += ["%s: %s has %d trunks" % (tag, sp, n) for sp, n in trunks.items() if n > 1]
    return bad


def write_wirelist(H, name):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    path = wirelist_path(name)
    dg = wirelist_digest(H, name)
    if xlsx_digest(path) == dg:
        return None
    wires, rows = wirelist_rows(H, name)
    conns, sps, spares = wirelist_ends(H, name, wires)
    wb = Workbook()
    head_font, head_fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="14213D")

    def sheet(ws, cols, data):
        ws.append([c for c, _w in cols])
        for c in ws[1]:
            c.font, c.fill = head_font, head_fill
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for d in data:
            ws.append([d.get(c, "") for c, _w in cols])
        for i, (_c, w) in enumerate(cols, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = w
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
    ws = wb.active
    ws.title = "Wires"
    sheet(ws, WL_COLS, rows)
    sheet(wb.create_sheet("Connectors"), [("Connector", 44), ("Part Number", 20), ("Type", 12), ("Extras", 30),
                                          ("Contacts", 30), ("Wires", 7), ("Spare Cavities", 9), ("Pin Numbering", 50)], conns)
    sheet(wb.create_sheet("Splices"), [("Splice", 40), ("Trunk", 30), ("Method", 16), ("Wires Joined", 9),
                                       ("Total Copper (mm2)", 11), ("Wires", 80)], sps)
    sheet(wb.create_sheet("Spare Cavities"), [("Connector", 40), ("Cavity", 9), ("Plug / Contact", 20), ("Note", 50)], spares)
    key = wb.create_sheet("Key")
    for line in ("ST185-%s wire list - generated from docs/harness/MASTER-wirelist.csv by build_drawings.py; edit the master, "
                 "never this file." % name,
                 "Wire = what the wire is for (its label). Names are plain words; only relays keep their code after the name "
                 "(Dan 2026-11-08). Fuse box seats, studs and pins keep their numbers.",
                 "One row per wire segment, From end to To end. From = the end nearer the power or signal source, To = the "
                 "device end (Dan 2026-11-11, the master's rule): fuse / relay boxes, ECU plugs, relays, battery and ground "
                 "points first, then the firewall bulkhead and factory cowl plugs, then bus plugs and splices, then "
                 "resistors and diodes, then devices.",
                 "Colour = insulation colour (harness.design colour names). No ident bands (Dan 2026-10-31).",
                 "Length (mm) = the master's estimate; TBD until the tape-measure pass (OPEN-ITEMS row 165).",
                 "Built With = the harness that owns the wire; a wire owned by another harness passes through this one.",
                 "Option A (DECISIONS 'Wire lists'): From / To are only connectors or devices with their pin, never a splice. "
                 "Splice = the splice(s) the wire lands in; Branch = wire, core, leg, trunk, link or drain.",
                 "A leg's splice end reads as where its trunk lands (through any link splices): its From when that is the source "
                 "end, else its To; a trunk or link end in a splice reads 'legs of <splice name>'.",
                 "'NC, floats' = a shield drain left unconnected at that end. Pin 'Lug' = a ring or spade lug on a stud.",
                 "Continues = where the wire carries on in another harness file (the mated bulkhead pin, or a shared splice).",
                 "Contact PN 'solder splice' / 'solder onto the factory lead' = no contact; TBD = not confirmed by a maker document.",
                 "Wires: %d   Connectors / ends: %d   Splices: %d   Spare cavities: %d" % (len(rows), len(conns), len(sps), len(spares))):
        key.append([line])
    key.column_dimensions["A"].width = 140
    wb.properties.title = "ST185-%s wire list" % name
    wb.properties.creator = "build_drawings.py"
    wb.properties.keywords = "inputs %s" % dg
    os.makedirs(WIRELISTS, exist_ok=True)
    tmp = io.BytesIO()
    wb.save(tmp)
    with open(path, "wb") as f:
        f.write(tmp.getvalue())
    return path


# ------------------------------------------------------------------------------------------------ layout trees from a route file
# DECISIONS B8 (Dan 2026-10-28): a route file's devices and runs are the one definition of where each device sits and
# which line it hangs on; lengths from a route map = map length x 5.3 mm per EWD point (the 96 mm cylinder spacing)
# + 300 mm drop for a low-mounted part (device "low": true; "drop_mm" when Dan set the drop in the AB-engine editor,
# 2026-11-12), an estimate until measured at the car.
MM_PER_PT = 5.3
DROP_MM = 300
MIN_BREAKOUT_MM = 152   # a connector part-way along a line sits at least 6 in off it; the last one on a line may end it
JOIN_PT = 15.0   # a line or branch end this close to another line joins it


def pt_to_car(p):
    """an engine-bay map point (1993 EWD p.36 points) in car mm (x fore-aft, front +; y side to side, driver -): the
    corridor conversion of corridors.json / check_corridors.to_car (car_x = 5.3 y - 1019.1, car_y = 1519.3 - 5.3 x)"""
    return (round(MM_PER_PT * p[1] - 1019.1, 1), round(1519.3 - MM_PER_PT * p[0], 1))


# tree junctions that are no seed device: the seed line end they sit on (HeavyDC: the alternator B+ cable joins the block
# ground leg at the end of its seed line ALT, A4 b)
SEED_JOINS = {"BLK_J": ("HeavyDC", "ALT", -1)}


def car_frame(L):
    """(spots, route) of the layout tree in car mm, the placement editors' top view (Dan 2026-11-15: the formboard mirrors
    the editor routes): spots {node: (x, y)} for every node whose spot the editors hold (a seed's `mm`, a route-file node's
    run-time `car`, a glove-box breakout on its rev 8 box-frame spot, a drop node on its device's spot); route(a, b) = the
    polyline a -> b along the layout tree (tree_mm via points, the route files' own line shapes), or None when a node on the
    way has no spot. A segment with no shape of its own is the straight line between its two nodes."""
    nodes, tm = L["nodes"], L.get("tree_mm") or {}
    via, shape = tm.get("via", {}), L.get("_route_car", {})
    spots = {}
    for n, v in nodes.items():
        if "mm" in v: spots[n] = tuple(v["mm"])
        elif "car" in v: spots[n] = tuple(v["car"])
    # a car-mm seed's own devices and lines (HeavyDC's engine-bay legs carry no mm in the tree: their spots are the seed's)
    lines = []
    for f in sorted(glob.glob(os.path.join(HERE, "placement_editor", "seeds", "*.json"))):
        sd = json.load(open(f, encoding="utf-8"))
        if sd.get("unitMm"): continue
        lines += [[tuple(p) for p in ln["pts"]] for ln in sd.get("lines", [])]
        for n, (h, lid, i) in SEED_JOINS.items():
            if sd.get("harness") == h and n in nodes and n not in spots:
                spots[n] = tuple(next(ln for ln in sd["lines"] if ln["id"] == lid)["pts"][i])
        for d in sd.get("devices", []):
            n = (L.get("place") or {}).get(d["id"])
            if n in nodes and n not in spots: spots[n] = (d["x"], d["y"])
    bo = L.get("box_breakouts") or {}
    # the glove-box breakouts (A35: "layout doesn't have to match exactly the routing to each fuse box terminal"; the
    # editors draw no box insides): on the glove box's own spot, free to point any way (formboard: straight at their set
    # length, wherever their fans have room)
    free = set()
    for n in (bo.get("nodes") or {}):
        if "GB" in spots:
            spots[n] = spots["GB"]; free.add(n)
    changed = True
    while changed:     # a drop node (`<node>_top`) and any node joined to a spotted one by a 0 mm segment share its spot
        changed = False
        for a, b, mm in L["segments"]:
            for x, y in ((a, b), (b, a)):
                if x in spots and y not in spots and (mm == 0 or y == x + "_top" or x == y + "_top"):
                    spots[y] = spots[x]; changed = True
    adj = collections.defaultdict(list)
    for a, b, mm in L["segments"]:
        adj[a].append((b, mm)); adj[b].append((a, mm))
    def seg(a, b):
        if (a, b) in shape: return [tuple(p) for p in shape[(a, b)]]
        if (b, a) in shape: return [tuple(p) for p in shape[(b, a)]][::-1]
        k, rk = a + "|" + b, b + "|" + a
        if k in via or rk in via:
            mid = [tuple(p) for p in via[k]] if k in via else [tuple(p) for p in via[rk]][::-1]
            return [spots[a]] + mid + [spots[b]]
        best = None
        for ln in lines:      # the shortest stretch of a seed line that joins the two spots (within 30 mm of it at both ends)
            if len(ln) < 2: continue
            ga, da = _along(ln, spots[a]); gb, db = _along(ln, spots[b])
            if ga > 30 or gb > 30 or abs(da - db) < 1: continue
            lo, hi = sorted((da, db))
            run, mid = 0.0, []
            for p, q in zip(ln, ln[1:]):
                run += math.hypot(q[0] - p[0], q[1] - p[1])
                if lo + 1 < run < hi - 1: mid.append(tuple(q))
            if da > db: mid = mid[::-1]
            if best is None or hi - lo < best[0]: best = (hi - lo, [spots[a]] + mid + [spots[b]])
        return best[1] if best else [spots[a], spots[b]]
    def route(a, b, want=None):
        """a -> b; with want (the bundle's set length, the sum of its segments) the path whose segments add up to it"""
        found = []
        def walk(n, chain, run):
            if found or len(chain) > 60 or (want is not None and run > want + 1): return
            if n == b:
                if want is None or abs(run - want) <= 1: found.append(list(chain))
                return
            for m, mm in adj[n]:
                if m not in chain: chain.append(m); walk(m, chain, run + mm); chain.pop()
        walk(a, [a], 0)
        if not found: return None
        chain = found[0]
        if any(n not in spots for n in chain): return None
        out = [spots[chain[0]]]
        for x, y in zip(chain, chain[1:]):
            for p in seg(x, y)[1:]:
                if p != out[-1]: out.append(p)
        out[0] = spots[a]; out[-1] = spots[b]
        return out
    route.free = free
    return spots, route


def _seg_proj(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0.0 if not ll else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    q = (a[0] + t * dx, a[1] + t * dy)
    return math.hypot(p[0] - q[0], p[1] - q[1]), q


def _along(pts, p):
    """(gap, distance along pts) of point p projected onto the polyline pts."""
    best, run = None, 0.0
    for a, b in zip(pts, pts[1:]):
        gap, q = _seg_proj(p, a, b)
        if best is None or gap < best[0] - 1e-9:
            best = (gap, run + math.hypot(q[0] - a[0], q[1] - a[1]))
        run += math.hypot(b[0] - a[0], b[1] - a[1])
    return best


def _pt_at(pts, dist):
    run = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if run + L >= dist - 1e-9:
            t = 0.0 if not L else (dist - run) / L
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        run += L
    return tuple(pts[-1])


def route_data(name):
    """The route data of a route file in docs/harness/routes/ (its `route-data` JSON)."""
    text = open(os.path.join(HARNESS, "routes", name), encoding="utf-8").read()
    return json.loads(re.search(r'<script type="application/json" id="route-data">(.*?)</script>', text, re.S).group(1))


def route_lines(data):
    """A route file's lines by id: Route 16 routes L1-L9, the low parts of route 9 (L9b starter, L9c alternator) and its
    runs; Route 17 runs by their first word (10-13, RH, F1-F21; the second run 11, the siren branch, is 11b)."""
    lines = {}
    for r in data.get("routes") or []:
        lines["L%s" % r["n"]] = [tuple(p) for p in r["path"]]
        for k, extra in enumerate(r.get("low_behind_engine") or []):
            lines["L%s%s" % (r["n"], "bcdefg"[k])] = [tuple(p) for p in extra]
    for name, pts in (data.get("runs") or {}).items():
        k = name.split()[0]
        while k in lines:
            k += "b"
        lines[k] = [tuple(p) for p in pts]
    return lines


def add_route_trees(L):
    """Add to the layout the tree of each route file named in its `route_trees` (one definition, DECISIONS B8).

    Each entry: {"route": file in docs/harness/routes/, "harness": the harness it carries}, and either
    - "root": the bulkhead node (Route 16): the root sits at the start of line L1; a device of the harness, or one whose
      node other harnesses' segments reach, joins the line it is on; a device's node is its layout `place` node; or
    - "roots": {line: cabin node} (Route 17: run 10 starts at the RH fender exit, run 11 at the driver kick), with
      "with": other route files whose lines this tree may also use (Route 16 line 6 for the A/C), "line_from": {line:
      line it hangs on} where the route data names none, "devices": {device n: node} for the route's own devices and
      {"<file>#<n>": {"node", "ids"}} for a device of a "with" file, and "prefix" so its junction nodes are its own.
    Every other line or branch joins the line its end lies closest to; a device joins the line it is on (a stub when it
    sits off it). Only the parts that lead to a device of the tree are kept.
    """
    for spec in L.get("route_trees", []):
        legacy = "roots" not in spec
        data = route_data(spec["route"])
        lines = route_lines(data)
        num = lambda f: "Route " + re.search(r"ROUTE-(\d+)", f).group(1)
        src = {k: num(spec["route"]) for k in lines}
        hint = dict(data.get("line_from") or {}, **(data.get("run_from") or {}))
        devs = []
        for d in data.get("devices") or []:
            if legacy:
                devs.append(dict(d, _route=num(spec["route"])))
            elif str(d.get("n")) in spec.get("devices", {}):
                devs.append(dict(d, _route=num(spec["route"]), _node=spec["devices"][str(d["n"])], _ids=[]))
        for f in spec.get("with", []):
            other = route_data(f)
            for k, pts in route_lines(other).items():
                if k in lines:
                    raise SystemExit("route_trees: line %s is in both %s and %s" % (k, spec["route"], f))
                lines[k], src[k] = pts, num(f)
            hint.update(other.get("line_from") or {}, **(other.get("run_from") or {}))
            for d in other.get("devices") or []:
                pick = spec.get("devices", {}).get("%s#%s" % (f, d.get("n")))
                if pick:
                    devs.append(dict(d, _route=num(f), _node=pick["node"], _ids=pick.get("ids", [])))
        hint.update(spec.get("line_from") or {})
        roots = {"L1": spec["root"]} if legacy else spec["roots"]
        pre = spec.get("prefix", "")
        root_pt = lines["L1"][0] if legacy else None
        # a main line that passes the root (route 9 by the bulkhead) is split there into two lines that start at it
        for k in [k for k in lines if legacy and k.startswith("L") and k != "L1"]:
            pts = lines[k]
            gap, d = _along(pts, root_pt)
            total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
            if gap <= JOIN_PT and 1.0 < d < total - 1.0:
                q, run, head, tail = _pt_at(pts, d), 0.0, [], []
                for a, b in zip(pts, pts[1:]):
                    (head if run + math.hypot(b[0] - a[0], b[1] - a[1]) <= d else tail).append(b)
                    run += math.hypot(b[0] - a[0], b[1] - a[1])
                lines[k] = [q] + tail
                lines[k + "-in"] = [q] + head[::-1] + [pts[0]]
                src[k + "-in"] = src[k]
        # join order: each line hangs on the line (or the root) its nearer end lies closest to
        parent = {k: (None, 0.0, 0.0, "start") for k in roots}
        todo = [k for k in lines if k not in roots]
        for k in todo[:] if legacy else []:
            if math.hypot(lines[k][0][0] - root_pt[0], lines[k][0][1] - root_pt[1]) <= JOIN_PT and "-in" not in k \
                    and any(x == k + "-in" for x in lines):
                parent[k] = (None, 0.0, math.hypot(lines[k][0][0] - root_pt[0], lines[k][0][1] - root_pt[1]), "start")
                parent[k + "-in"] = (None, 0.0, parent[k][2], "start")
                todo.remove(k)
                todo.remove(k + "-in")
        while todo:
            best = None
            for k in todo:
                for end in ("start", "end"):
                    p = lines[k][0] if end == "start" else lines[k][-1]
                    for j in parent:
                        want_j = hint.get(k.split("-")[0])
                        if want_j and j.split("-")[0] != want_j:   # the route data (or the layout) names the line it hangs on
                            continue
                        if k.startswith("L") and not j.startswith("L") and not want_j:   # a main line hangs on a main line
                            continue
                        gap, d = _along(lines[j], p)
                        if best is None or gap < best[0]:
                            best = (gap, k, j, d, end)
            if best is None:
                break
            gap, k, j, d, end = best
            if gap > JOIN_PT:
                break
            parent[k] = (j, d, gap, end)
            todo.remove(k)
        # events along each line: where children join and where devices sit (distance from the line's own root end)
        def from_root(k, d):
            j, _, _, end = parent[k]
            total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(lines[k], lines[k][1:]))
            return d if end == "start" else total - d
        ev = collections.defaultdict(list)
        for k, (j, d, gap, end) in parent.items():
            if j is not None:
                ev[j].append((from_root(j, d), "line", k, gap))
        place = L.setdefault("place", {})
        want, used = set(), set()
        linked = {n for seg in L["segments"] for n in seg[:2]}   # nodes other harnesses' segments already reach
        for dev in devs:
            if dev.get("moved_to"):   # moved to another harness's own map (Route 16 HeavyDC ends -> Route 1, Dan B6 b)
                continue
            if legacy:
                ids = [x.strip() for x in str(dev.get("id", dev["name"])).split("/")]
                node = place.get(ids[0]) or ids[0]
                if spec["harness"] not in dev.get("harness", "") and node not in linked:
                    continue
                if node in used:   # two devices placed on one old node (MR-S plugs B / C) get a node each
                    node = ids[0].replace("-", "_")
            else:
                ids, node = dev["_ids"], dev["_node"]
            used.add(node)
            on = dev["on"] if dev.get("on") in parent else min(parent, key=lambda k: _along(lines[k], dev["at"])[0])
            gap, d = _along(lines[on], dev["at"])
            ev[on].append((from_root(on, d), "dev", node, gap, dev))
            for i in ids:
                place[i] = node
            want.add(on)
        # keep only the lines that lead to a device
        keep = set()
        for k in want:
            while k is not None and k not in keep:
                keep.add(k)
                k = parent[k][0]
        nodes, segs = L["nodes"], L["segments"]
        first_seg = len(segs)
        fx = lambda p: [round(90 + (p[1] - 160) * 0.35, 1), round((p[0] - 170) * 100.0 / 220.0, 1)]
        # where each node and segment lies in the car (car mm, the corridor conversion; Dan 2026-11-15 formboards follow the
        # editor routes): run-time keys only ("car" on a node, "_route_car" per segment), never written to the layout file
        shape = L.setdefault("_route_car", {})
        def put(n, p):
            nodes[n]["car"] = list(pt_to_car(p))
        def oriented(k):
            return lines[k] if parent[k][3] == "start" else lines[k][::-1]
        def piece(k, d0, d1):
            """the line k between distances d0 and d1 from its root end (EWD points)"""
            pts, out, run = oriented(k), [], 0.0
            out.append(_pt_at(pts, d0))
            for a, b in zip(pts, pts[1:]):
                run += math.hypot(b[0] - a[0], b[1] - a[1])
                if d0 < run < d1:
                    out.append(tuple(b))
            out.append(_pt_at(pts, d1))
            return [pt_to_car(p) for p in out]
        if legacy:
            nodes[spec["root"]]["xy"] = fx(root_pt)
            put(spec["root"], root_pt)
        elif spec.get("roots"):
            for k0, n0 in spec["roots"].items():
                if "car" not in nodes.get(n0, {}) and "mm" not in nodes.get(n0, {}):
                    put(n0, oriented(k0)[0])
        def build(k, start_node):
            here, at = start_node, 0.0
            if "car" not in nodes[here] and "mm" not in nodes[here]:
                put(here, oriented(k)[0])
            items = sorted((e for e in ev[k] if e[1] == "dev" or e[2] in keep), key=lambda e: (e[0], e[1]))
            n_j = 0
            for i_e, e in enumerate(items):
                step = max(0.0, e[0] - at) * MM_PER_PT
                if e[1] == "line":
                    n_j += 1
                    jn = "%sJ_%s_%d" % (pre, k, n_j)
                    nodes[jn] = {"xy": fx(_pt_at(lines[k] if parent[k][3] == "start" else lines[k][::-1], e[0])),
                                 "label": "%s %s: %s joins" % (src[k], k, e[2]), "short": "%s / %s" % (k, e[2])}
                    put(jn, _pt_at(oriented(k), e[0]))
                    segs.append([here, jn, int(round(step))])
                    shape[(here, jn)] = piece(k, at, e[0])
                    here, at = jn, e[0]
                    if e[3] * MM_PER_PT < 1:
                        build(e[2], jn)
                    else:
                        build_stub(e[2], jn, e[3])
                else:
                    node, gap, dev = e[2], e[3], e[4]
                    drop = int(dev.get("drop_mm", DROP_MM)) if dev.get("low") else 0   # Dan's editor drop wins (2026-11-12)
                    old = nodes.get(node, {})
                    nodes[node] = {"xy": fx(dev["at"]), "end": True, "short": old.get("short", dev["name"]),
                                   "label": "%s (%s device %s on %s%s)" % (
                                       dev["name"], dev["_route"], dev["n"], k, ", low: +%d mm drop" % drop if drop else "")}
                    stub = gap * MM_PER_PT + drop
                    # the line goes on past it: a breakout of at least 6 in (Dan 2026-10-29); a device at the end of the
                    # Route 16 trunk itself gets it too, as no sensor is wired 0 mm from the trunk (Dan W4 c, 2026-11-10)
                    if i_e < len(items) - 1 or (legacy and k in roots):
                        stub = max(stub, MIN_BREAKOUT_MM)
                    put(node, dev["at"])
                    if stub >= 1:
                        tap = "%sT_%s_%s" % (pre, k, node)
                        nodes[tap] = {"xy": fx(_pt_at(lines[k] if parent[k][3] == "start" else lines[k][::-1], e[0])),
                                      "label": "%s %s: %s stub" % (src[k], k, node), "short": ""}
                        put(tap, _pt_at(oriented(k), e[0]))
                        segs.append([here, tap, int(round(step))])
                        shape[(here, tap)] = piece(k, at, e[0])
                        segs.append([tap, node, int(round(stub))])
                        here, at = tap, e[0]
                    else:
                        segs.append([here, node, int(round(step))])
                        shape[(here, node)] = piece(k, at, e[0])
                        here, at = node, e[0]
        def build_stub(k, jn, gap):
            sub = "%sS_%s" % (pre, k)
            nodes[sub] = {"xy": nodes[jn]["xy"], "label": "%s %s joins (%.0f mm gap)" % (src[k], k, gap * MM_PER_PT),
                          "short": ""}
            put(sub, oriented(k)[0])
            segs.append([jn, sub, int(round(gap * MM_PER_PT))])
            build(k, sub)
        start = spec.get("root")
        if spec.get("root_drop_mm"):   # the bulkhead sits this far above where the trunk meets the firewall (Dan 2026-10-29)
            start = "J_%s_drop" % spec["root"]
            nodes[start] = {"xy": nodes[spec["root"]]["xy"], "label": "Route 16: trunk meets the firewall below the bulkhead",
                            "short": ""}
            nodes[start]["car"] = list(nodes[spec["root"]]["car"])
            segs.append([spec["root"], start, int(spec["root_drop_mm"])])
        for k in [k for k, v in parent.items() if v[0] is None]:
            if k in keep:
                if k in roots:
                    build(k, start if legacy else roots[k])
                else:
                    build_stub(k, start, parent[k][2])
        # splices, resistors and cable screens whose old node is gone sit where their wires part: the deepest node
        # common to the paths from the root to every other end of their wires (the root itself is the trunk end; a
        # "roots" tree looks only at its own segments, so its cabin ends count as the root end)
        top = [spec["root"]] if legacy else list(roots.values())
        up, todo = {n: None for n in top}, list(top)
        adj = collections.defaultdict(list)
        for a, b, _ in (segs if legacy else segs[first_seg:]):
            adj[a].append(b)
            adj[b].append(a)
        while todo:
            n = todo.pop(0)
            for m in adj[n]:
                if m not in up:
                    up[m] = n
                    todo.append(m)
        def chain(n):
            out = []
            while n is not None:
                out.append(n)
                n = up.get(n)
            return out[::-1]
        rows = [r for r in master_rows() if r["wire_id"] and (spec["harness"] == r["harness"] or spec["harness"] in [x.strip() for x in r["passes_through"].split("/")])]
        def at(r, s):   # a "roots" tree also places factory ends (by `place_oem`, as Harness.place does)
            if legacy or r[s + "_type"] != "OEM":
                return place.get(r[s + "_id"])
            return next((n for pat, n in L.get("place_oem", []) if pat in r[s + "_id"] + " " + r[s + "_name"]), None)
        for _ in range(4):
            # only joins move (splices, resistors, diodes, cable screens): a device end of another harness's wire that
            # passes through this tree (T5 a) keeps its own place
            for c in sorted({r[s + "_id"] for r in rows for s in ("from", "to") if (legacy or r[s + "_type"] != "OEM")
                             and (r["harness"] == spec["harness"] or r[s + "_type"] in ("splice", "resistor", "diode", "cable screen"))}
                            | {r["cable"] for r in rows if r["cable"]}):
                if not c or place.get(c) in nodes:
                    continue
                ends = set()
                for r in rows:
                    for s, o in (("from", "to"), ("to", "from")):
                        if r[s + "_id"] == c or r["cable"] == c:
                            n = at(r, o)
                            if n in up and n not in top:
                                ends.add(n)
                if not ends:   # a cable screen whose only other end is the bulkhead sits with its cable
                    cab = {place.get(r["cable"]) for r in rows if c in (r["from_id"], r["to_id"]) and r["cable"]}
                    ends = {n for n in cab if n in up and n not in top}
                if not ends:
                    continue
                chains = [chain(n) for n in ends]
                common = [x for x in zip(*chains) if len(set(x)) == 1]
                place[c] = common[-1][0] if common else top[0]



def tree_mm_lengths(L):
    """{segment index: mm} for every layout segment whose two nodes carry "mm" (car mm, the placement-editor seeds' frame):
    the polyline node -> tree_mm via points -> node, plus tree_mm extra (a drop or breakout the top view does not draw),
    rounded to the mm. The one mm model of the cabin (DECISIONS B8 "One mm model", 2026-11-12): the stored segment length
    is written from it by --write-tree-mm and --check fails on a difference, so a seed change cannot drift."""
    tm = L.get("tree_mm") or {}
    via, extra, nodes, out = tm.get("via", {}), tm.get("extra", {}), L["nodes"], {}
    for i, s in enumerate(L["segments"]):
        a, b = s[0], s[1]
        if "mm" not in nodes.get(a, {}) or "mm" not in nodes.get(b, {}):
            continue
        k, rk = a + "|" + b, b + "|" + a
        pts = [nodes[a]["mm"]] + (via[k] if k in via else via[rk][::-1] if rk in via else []) + [nodes[b]["mm"]]
        mm = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])) + extra.get(k, extra.get(rk, 0))
        out[i] = int(round(mm))
    out.update(box_breakout_lengths(L))
    return out


def area_node(n, L=None):
    """the layout node a box breakout node belongs to (GB_LOGIC -> GB), so a schematic sorted by area of the car keeps the box
    seats with the glove box (Dan A35); any other node is its own area"""
    L = L or _LAYOUT_CACHE.setdefault("L", load_layout())
    nodes = (L.get("box_breakouts") or {}).get("nodes") or {}
    while n in nodes:
        n = nodes[n]["parent"]
    return n


_LAYOUT_CACHE = {}


def load_layout():
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ST185-harness.layout.json"), encoding="utf-8"))


def box_breakout_lengths(L):
    """{segment index: mm} for the fuse box breakouts (Dan A35, 2026-11-13: a harness wire into a box must be long enough to
    reach its seat or stud): each breakout node sits at its box's harness entry in the rev 8 glove-box frame (box_breakouts
    "frame"); its segment from the parent = the right-angle distance parent -> node + whatever its farthest seat needs beyond
    the end allowance (seat reach = right-angle distance node -> the box exit + the in-box path, or node -> the stud), rounded
    UP to 10 mm. Longer is fine; the seats are the box CAD's (box_breakouts "source")."""
    bo = L.get("box_breakouts") or {}
    end = L.get("end_allowance_mm", 100)
    idx = {(s[0], s[1]): i for i, s in enumerate(L["segments"])}
    man = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])
    out = {}
    for n, v in (bo.get("nodes") or {}).items():
        par = v["parent"]
        pat = bo["nodes"][par]["at"] if par in bo["nodes"] else bo["at"][par]
        far = max([x[3] for x in v["seats"]] + [0])
        mm = max(10, int(math.ceil((man(pat, v["at"]) + max(0, far - end)) / 10.0 - 1e-9) * 10))     # never a 0 mm segment
        i = idx.get((par, n), idx.get((n, par)))
        if i is not None:
            out[i] = mm
    return out


def tree_mm_problems(L):
    """Stored segment lengths that differ from the one mm model (tree_mm_lengths); [] when all agree."""
    want = tree_mm_lengths(L)
    return ["layout segment %s - %s: stored %s mm, mm model %d mm: run build_drawings.py --write-tree-mm"
            % (L["segments"][i][0], L["segments"][i][1], L["segments"][i][2], mm)
            for i, mm in sorted(want.items()) if L["segments"][i][2] != mm]


def write_tree_mm(path):
    """--write-tree-mm: write the one mm model's segment lengths into the layout file; print before -> after."""
    raw = open(path, encoding="utf-8").read()
    L = json.loads(raw)
    want = tree_mm_lengths(L)
    n = 0
    for i, mm in sorted(want.items()):
        s = L["segments"][i]
        if s[2] != mm:
            print("   %-10s %-10s %6s -> %d" % (s[0], s[1], s[2], mm))
            s[2] = mm
            n += 1
    if n:
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(L, indent=1) + "\n")
    print("tree mm model: %d segment(s) written, %d from the model" % (n, len(want)))
    return 0


def add_node_drops(L):
    """A hand-drawn tree end node with "drop_mm" (a low-mounted part on a top-view map: HeavyDC's alternator and starter B+
    studs, Dan A9 a 2026-11-12) gets that drop as a segment of its own: its one segment ends at "<node>_top" (same spot)
    and a drop segment runs on to the node, so the master, the drawings and harness.design all count it once. The same
    rule as a Route 16 device's drop_mm (add_route_trees), for the trees drawn by hand in the layout file."""
    nodes, segs = L["nodes"], L["segments"]
    for n in [k for k, v in nodes.items() if v.get("drop_mm")]:
        mine = [s for s in segs if n in s[:2]]
        if len(mine) != 1:
            raise SystemExit("layout: node %s has drop_mm but %d segments (a drop needs a tree end)" % (n, len(mine)))
        top = n + "_top"
        nodes[top] = {"xy": nodes[n]["xy"], "label": "%s: top of its %d mm drop" % (nodes[n].get("short") or n,
                      int(nodes[n]["drop_mm"])), "short": ""}
        s = mine[0]
        s[s.index(n)] = top
        segs.append([top, n, int(nodes[n]["drop_mm"])])


# ------------------------------------------------------------------------------------------------ ghost wires (Dan T4 a)
# Every harness.design file shows the other harnesses' wires that pass through its bundles (Dan T4 a, 2026-11-10): each as a
# ghost wire in its real colour between two Loose terminals left out of the BOM, one where it joins this file's bundles and one
# where it leaves, each on a short stub whose end carries a coloured tag naming the file the wire belongs to. With strands=True
# (AB-engine, near the 100-connection limit) one ghost strand per other harness and path instead, named "<file> x<n>".
GHOST_COLOUR = {"AB-cabin": "Blue", "AB-engine": "Violet", "EngineRoom-C": "Orange", "CabinPower": "Red", "Dash": "Green",
                "AntiTheft": "Pink", "HeavyDC": "Black", "RearFuel": "Tan", "WheelSpeed-Front": "Gray", "WheelSpeed-Rear": "Gray"}   # app colour names (labels take no hex)
GHOST_DX = 150        # a ghost terminal sits this far right of its branch point, one row (30) per ghost below it
GHOST_SNAP = 10.0     # layout-node units (about 120-150 mm on the car)
_PART_COLOURS = {"Black", "Brown", "Red", "Orange", "Yellow", "Green", "Blue", "Violet", "Gray", "White", "Pink", "Tan", "Maroon"}
ABCABIN_SEEDS = ('BUS-5V', 'BUS-5V-2', 'BUS-GNDOUT-A', 'BUS-GNDOUT-B', 'SP-8V', 'BUS-SHIELD-A', 'SP-SHIELD-B')
ABCABIN_SHARED = ('ECU-A', 'ECU-B', 'ECU-C', 'DRB102-CABIN')


def abcabin_doc_of(rows):
    """AB-cabin's split into two harness.design files (Dan 2026-11-04, V1 a): union every wire's devices (a shared plug is no
    link), splices and shielded cable; document 1 = the group(s) holding the sensor rails and screens, document 2 = the rest.
    Returns {wire_id: 1 or 2} for the AB-cabin wires in rows."""
    W = [r for r in rows if r["harness"] == "AB-cabin" and r["wire_id"]]
    def unit(r, s):
        i, t = r[s + "_id"], r[s + "_type"]
        if not i or i in ABCABIN_SHARED:
            return None
        return ("cable", i) if t == "cable screen" else (t == "OEM", i)
    def units(r):
        return [u for u in (unit(r, "from"), unit(r, "to"), ("cable", r["cable"]) if r["cable"] else None) if u]
    par = {}
    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for r in W:
        us = units(r)
        for u in us:
            find(u)
        for u in us[1:]:
            par[find(u)] = find(us[0])
    one = {find((False, s)) for s in ABCABIN_SEEDS if (False, s) in par}
    return {r["wire_id"]: 1 if any(find(u) in one for u in units(r)) else 2 for r in W}


def ghost_file(r, doc_of=None):
    """the harness.design file a master wire is drawn in (name without its rev letter, R10)"""
    if r["harness"] == "AB-cabin":
        if doc_of is None:      # one split per run (the master does not change while a generator runs)
            doc_of = _DOC_OF or _DOC_OF.update(abcabin_doc_of(master_rows())) or _DOC_OF
        d = doc_of.get(r["wire_id"], 2)
        return "ST185-AB-cabin %d" % d
    return "ST185-" + r["harness"]


_DOC_OF = {}


def file_short(r, doc_of=None):
    """the file a master wire is drawn in, as the notes name it: "AB-cabin 1" / "AB-cabin 2" for the two AB-cabin files, else the
    harness name (DECISIONS B6 "AB-cabin file names"; the ghost tags, labels and notes all use this one form)"""
    return ghost_file(r, doc_of)[len("ST185-"):]


# R10 (DECISIONS B6, Dan 2026-11-09): where each shared splice sits in the car, from its layout node's label in
# ST185-harness.layout.json (and the book the spot is looked up in, where that label cites one). A new shared splice on a node not
# listed here stops r10_note: add the node from its label, never a guess.
R10_PLACE = {
    "SP": ("centre dash, right at the ECU plugs (the ECU splice point)", ""),
    "GB": ("glove box, beside the POWER and LOGIC boxes", ""),
    "ACAMP": ("behind the glove box, at the A/C amplifier A15 on the bottom of the evaporator case",
              "1993 Mitchell component locator, 1993 EWD p.32"),
    "ACAMP32": ("behind the centre of the dash, at the auto A/C amplifier A32 (bottom left of the heater unit)",
                "1993 Mitchell component locator, 1993 EWD p.32"),
    "TAP_CSB": ("centre console, on the CAN trunk 80 mm from the switch board (ECUMaster CSB3, under the centre cluster)", ""),
    "TAP_RD": ("centre dash, on the CAN trunk 80 mm from the RealDash Pi", ""),
}
_R10_LAYOUT = {}


def _ewd_page(txt):
    m = re.search(r"1993\D{0,12}p\.\s*(\d+(?:\s*-\s*\d+)?)", txt or "")
    return m.group(1).replace(" ", "") if m else ""


def r10_note(sp, host, rows=None):
    """The R10 note at splice `sp` in file `host` (e.g. "ST185-Dash", "ST185-AB-cabin 2"): for each other file with legs on the
    splice, "to <file>; <where in the car>; <1993 EWD pages>; <splice>, joined to "<wire>" to <far end> pin <n>, ...; spliced
    onto <colour>", every part only where it applies (DECISIONS B6 R10). Empty when no other file has a leg there."""
    rows = rows if rows is not None else master_rows()
    doc_of = abcabin_doc_of(rows)
    by = collections.OrderedDict()
    for r in rows:
        if not r["wire_id"] or is_removal(r) or is_integral(r):
            continue
        for s in ("from", "to"):
            if r[s + "_type"] == "splice" and r[s + "_id"] == sp and ghost_file(r, doc_of) != host:
                by.setdefault(file_short(r, doc_of), []).append((r, s))
    if not by:
        return ""
    if not _R10_LAYOUT:
        _R10_LAYOUT.update(load(os.path.join(HERE, "ST185-harness.layout.json")))
    node = _R10_LAYOUT["place"].get(sp)
    assert node in R10_PLACE, "R10: no location text for layout node %s (splice %s): add it to R10_PLACE from its label" % (node, sp)
    where, spot_cite = R10_PLACE[node]
    out = []
    for f, legs in sorted(by.items()):
        name = legs[0][0][legs[0][1] + "_name"] or sp
        pages = sorted({_ewd_page(r["oem_ewd_page"]) for r, _s in legs} - {""})
        books = (["1993 EWD p.%s (circuit)" % ", p.".join(pages)] if pages else []) + (["%s (spot)" % spot_cite] if spot_cite else [])
        def far(r, s):
            o = "to" if s == "from" else "from"
            return (r[o + "_name"] or r[o + "_id"]) + ((" pin " + r[o + "_pin"]) if r[o + "_pin"] and r[o + "_type"] != "splice" else "")
        joins = ", ".join('"%s" to %s' % (r.get("wire_label") or r[s + "_desc"] or r["wire_id"], far(r, s)) for r, s in legs)
        cols = " / ".join(dict.fromkeys("the shield drain" if r["colour"] == "Shield" else r["colour"] for r, _s in legs))
        out.append("; ".join(["to ST185-" + f, where] + (["; ".join(books)] if books else []) +
                             ["%s, joined to %s" % (name, joins), "spliced onto " + cols]))
    # each later block starts a sentence: "... spliced onto Red. To ST185-EngineRoom-C; ..." (the first keeps R10's "to")
    return ". ".join(out[:1] + [o[0].upper() + o[1:] for o in out[1:]]) + "."


LOOSE_SENTENCE = (" A shared splice with only one leg in this file is drawn as a loose end (no one-wire splice, DECISIONS T3) "
                  "on its 25 mm splice stub (T7 b), carrying the same R10 note.")


def one_leg_splices(wires, host, rows=None):
    """The splices that have only one conductor end among `wires` (the master rows drawn in file `host`): their other legs are in
    other files, so the file draws that end as a Loose end with its R10 note, never as a one-wire splice (DECISIONS T3: the
    harness.design editing guide's "a splice joins at least 2 wires"; R10; the end keeps the 25 mm splice allowance, T7 b).
    Returns {splice id: its R10 note}; stops on a one-leg splice with no leg in any other file (a dead end: fix the master)."""
    n = collections.Counter(r[s + "_id"] for r in wires if r["wire_id"] for s in ("from", "to") if r[s + "_type"] == "splice")
    out = collections.OrderedDict()
    for sp in sorted(k for k, v in n.items() if v == 1):
        out[sp] = r10_note(sp, host, rows)
        assert out[sp], "%s: splice %s has one leg here and none in another file (a dead end in the master)" % (host, sp)
    return out


GHOST_REPORT = {}       # host -> the pass-through rows add_ghosts drew / left out (its last call), for the title note
GHOST_MARK = "{{ghost wires}}"


def ghost_sentence(host, label=lambda r: r["wire_id"]):
    """The title-note sentence on other harnesses' wires in this file, as add_ghosts drew them (Dan T4 a): which are drawn as
    ghost wires, which touch only one branch point here and are not drawn. Empty when the file has none."""
    rep = GHOST_REPORT.get(host) or {"drawn": [], "skipped": [], "strands": False}
    def by_owner(rs):
        by = collections.defaultdict(list)
        doc_of = abcabin_doc_of(master_rows()) if rs else {}
        for r in rs:
            by[file_short(r, doc_of)].append(label(r))     # the file, as the ghost tags name it ("AB-cabin 2")
        return "; ".join("%s see %s" % (", ".join(v), k) for k, v in sorted(by.items()))
    out = []
    if rep["drawn"]:
        out.append("Wires of other harnesses in these bundles are drawn as %s between tags naming their file (not built here, "
                   "not in the BOM; Dan T4 a): %s." % ("one ghost strand per harness" if rep["strands"] else "ghost wires",
                                                       by_owner(rep["drawn"])))
    if rep["skipped"]:
        out.append("Wires of other harnesses that touch only one branch point here are not drawn: %s." % by_owner(rep["skipped"]))
    return " ".join(out) + (" " if out else "")


def fill_ghost_note(doc, host, label=lambda r: r["wire_id"]):
    """Put ghost_sentence into the title note in place of GHOST_MARK (call after add_ghosts); returns the title note."""
    t = next(n for n in doc.get("schematicNotes", []) if n["id"] == "n_title")
    assert t["text"].count(GHOST_MARK) == 1, "the title note has no ghost-wire mark"
    t["text"] = t["text"].replace(GHOST_MARK, ghost_sentence(host, label))
    return t


def add_ghosts(doc, H, host, strands=False, rows=None):
    """Add the ghost wires of `host` to a finished document (after placement, routing, relabel); returns how many conductors
    were added. Ghost ids start w_gh_ / t_gh_ / bn_gh_, so a length check against the master skips them."""
    rows = rows if rows is not None else master_rows()
    doc_of = abcabin_doc_of(rows)
    bps = {b["id"]: b for b in doc.get("branchPoints", [])}
    # another harness's tree may run along the same line with its own nodes (EngineRoom-C on Route 16 line 6): a path node
    # with no branch point of its own here takes the nearest branch point drawn here (layout node xy, within GHOST_SNAP)
    nodes = H.layout["nodes"]
    by_sid = {_sid(n): n for n in nodes}
    bp_xy = [(b, nodes[by_sid[b[3:]]]["xy"]) for b in bps if b[3:] in by_sid and nodes[by_sid[b[3:]]].get("xy")]
    def host_bp(n):
        if "bp_" + _sid(n) in bps:
            return "bp_" + _sid(n)
        xy = nodes.get(n, {}).get("xy")
        if not xy or not bp_xy:
            return None
        b, q = min(bp_xy, key=lambda t: (t[1][0] - xy[0]) ** 2 + (t[1][1] - xy[1]) ** 2)
        return b if (q[0] - xy[0]) ** 2 + (q[1] - xy[1]) ** 2 <= GHOST_SNAP ** 2 else None
    found = []
    GHOST_REPORT[host] = rep = {"drawn": [], "skipped": [], "strands": strands}
    for r in rows:
        if not r["wire_id"] or r["harness"] == host or host not in [x.strip() for x in r["passes_through"].split("/")]:
            continue
        p, _ = H.route(r)
        on = [b for b in (host_bp(n) for n in (p or [])) if b]
        if len(on) < 2 or on[0] == on[-1]:
            print("ghost: %s has no run through %s's bundles, not drawn" % (r["wire_id"], host))
            rep["skipped"].append(r)
            continue
        found.append((r, on[0], on[-1]))
        rep["drawn"].append(r)
    if not found:
        return 0
    groups = collections.OrderedDict()
    for r, a, b in found:
        key = (r["harness"], a, b) if strands else (r["wire_id"],)
        groups.setdefault(key, []).append((r, a, b))
    xs = [n["schematicPosition"]["x"] for k in ("connectors", "terminals", "splices", "cables", "resistors", "diodes")
          for n in doc.get(k, []) if n.get("schematicPosition")]
    ys = [n["schematicPosition"]["y"] + 30 + 30 * len(n.get("cavities", n.get("cores", []))) for k in
          ("connectors", "terminals", "splices", "cables", "resistors", "diodes") for n in doc.get(k, []) if n.get("schematicPosition")]
    x0, y = (min(xs) // 30) * 30, ((max(ys) + 150) // 30) * 30
    doc.setdefault("schematicNotes", []).append({
        "id": "n_ghosts", "width": 360, "schematicPosition": {"x": x0, "y": y - 60},
        "text": "Ghost wires: other harnesses' wires in these bundles (not built with this harness)."})
    # one ghost terminal per branch point and owner file, every ghost wire of that file lands on it (a tidy tag, no row per wire)
    terms, sch_rows = collections.OrderedDict(), collections.Counter()
    taken = [(n["layoutPosition"]["x"], n["layoutPosition"]["y"]) for k_ in ("connectors", "terminals", "splices", "resistors", "diodes")
             for n in doc.get(k_, []) if n.get("layoutPosition")]
    def term(bp, owner, fname, side):
        key = (bp, fname)
        if key not in terms:
            k = sum(1 for (b, _f) in terms if b == bp)
            q = bps[bp]["layoutPosition"]
            ty = q["y"] + 30 * (k + 1)      # one row per tag; a row another tag (or part) already uses nearby moves down
            while any(abs(ox - (q["x"] + GHOST_DX)) < 420 and oy == ty for ox, oy in taken):
                ty += 30
            taken.append((q["x"] + GHOST_DX, ty))
            tid = "t_gh_%s_%s" % (_sid(bp[3:]), _sid(fname.replace("ST185-", "")))
            x = x0 if side == "a" else x0 + 660
            terms[key] = {"id": tid, "type": "Loose", "label": fname.replace("ST185-", ""), "signal": "", "width": 240,
                          "excludeFromBom": True, "_n": 0, "_owner": owner,
                          "schematicPosition": {"x": x, "y": y + 30 * sch_rows[x]},
                          "layoutPosition": {"x": q["x"] + GHOST_DX, "y": ty}}
            sch_rows[x] += 1
            # a square stub: out along the comb line beside the branch point, then across to the terminal
            doc.setdefault("bundles", []).append({
                "id": "bn_" + tid[2:], "sourceId": bp, "targetId": tid, "length": {"value": 100, "unit": "mm"},
                "layoutPoints": [{"id": "bn_%s_p0" % tid[2:], "layoutPosition": {"x": q["x"] + 30, "y": q["y"]}},
                                 {"id": "bn_%s_p1" % tid[2:], "layoutPosition": {"x": q["x"] + 30, "y": ty}}],
                "separateLabels": True, "label": "", "endLabel": fname.replace("ST185-", ""),
                "endLabelColor": GHOST_COLOUR.get(owner, "Gray")})
        terms[key]["_n"] += 1
        return terms[key]["id"]
    n_added = 0
    for key, items in groups.items():
        r, a, b = items[0]
        owner, fname = r["harness"], ghost_file(r, doc_of)
        gid = _sid("%s_%s_%s" % (owner, a, b)) if strands else _sid(r["wire_id"])
        label = ("%s x%d" % (fname.replace("ST185-", ""), len(items))) if strands else (r.get("wire_label") or r["wire_id"])
        colour = GHOST_COLOUR.get(owner, "Gray") if strands else (r["colour"] if r["colour"] in _PART_COLOURS else "Gray")
        ta, tb = term(a, owner, fname, "a"), term(b, owner, fname, "b")
        doc.setdefault("wires", []).append({"id": "w_gh_%s" % gid, "source": {"id": ta, "handle": "Terminal"},
                                            "target": {"id": tb, "handle": "Terminal"}, "color": colour, "identLabel": label})
        n_added += 1
    for t in terms.values():
        nw = t.pop("_n"); t["signal"] = "%d %s wire%s (not built here)" % (nw, t["label"], "" if nw == 1 else "s")
        t.pop("_owner")
        doc.setdefault("terminals", []).append(t)
    return n_added

# ------------------------------------------------------------------------------------------------ build
def build(h):
    """Route every wire on the layout tree (lengths, problems), then write the per-harness wire lists."""
    H = Harness(h)
    for r in H.wires:
        H.route(r)
    if H.problems:
        for p in H.problems:
            print("PROBLEM", p)
        raise SystemExit("not written: %d problem(s)" % len(H.problems))
    for name in wirelist_harnesses(H):
        for wl in (write_wirelist(H, name), write_wirelist_csv(H, name)):
            if wl:
                print("wrote", os.path.relpath(wl, REPO))


# ------------------------------------------------------------------------------------------------ DRB102 insert-face map
DRB_PNG = os.path.join(DRAWINGS, "DRB102-bulkhead-map.png")
DRB_COLS = [list(range(102, 94, -1)), list(range(94, 82, -1)), list(range(82, 70, -1)), [70, 69, 68, 67, None, 66, 65, 64, 63],
            [62, 61, 60, 59, 58], [57, 56, 55, 54, 53, 52], [51, 50, 49, 48, 47, 46], [45, 44, 43, 42, 41],
            [40, 39, 38, 37, None, 36, 35, 34, 33], list(range(32, 20, -1)), list(range(20, 8, -1)), list(range(8, 0, -1))]
DRB_SIZE = {**{i: 12 for i in list(range(1, 9)) + list(range(95, 103))}, 48: 8, 49: 8, 54: 8, 55: 8, 43: 4, 60: 4}
DRB_FILL = {"spare": "FFFFFF", "can": "2E7D32", "shield": "9E9E9E", "power": "C62828", "signal": "7CB342", "output": "00838F",
            "ground": "424242", "supply": "EF6C00", "coil": "6A1B9A", "injector": "1565C0"}
DRB_LEGEND = [("spare", "Spare"), ("can", "CAN"), ("shield", "Shield drain"), ("power", "+12 V power"), ("signal", "Sensor signal"),
              ("output", "Output / actuator"), ("ground", "Ground / sensor return"), ("supply", "Sensor supply +5/+8 V"),
              ("coil", "Coil trigger"), ("injector", "Injector drive")]
DRB_RADIUS = {16: 22, 12: 27, 8: 34, 4: 40}


def drb_kind(desc, circuit):
    d = desc.lower()
    if "shield" in d or "screen" in d:
        return "shield"
    if re.search(r"\bgnd\b|ground", d):
        return "ground"
    if circuit == "CAN":
        return "can"
    if re.match(r"coil \d", d):
        return "coil"
    if re.match(r"injector \d", d):
        return "injector"
    if re.match(r"\+\s?[58] ?v", d):
        return "supply"
    if re.search(r"\+\s?12 ?v|12v|fuse|relay k_|battery \+", d):
        return "power"
    if re.search(r"etb motor [+-]|boost|pump speed|relay coil", d):
        return "output"
    return "signal"


def drb_cavities(rows):
    """cavity -> (short text, kind, size) from the master's DRB102 ends (both halves share the number)."""
    out = {}
    for r in rows:
        if not r["wire_id"]:
            continue
        for s in ("from", "to"):
            if r[s + "_id"] in ("DRB102-CABIN", "DRB102-ENGINE") and r[s + "_pin"].isdigit():
                d = r[s + "_desc"]
                out.setdefault(int(r[s + "_pin"]), (d.split("-> ")[-1], drb_kind(d, r["circuit"])))
    return out


def drb_digest(rows):
    return hashlib.sha256((STYLE + json.dumps(sorted(drb_cavities(rows).items()))).encode("utf-8")).hexdigest()[:16]


def drb_png_digest(path):
    """The digest stored in the png's Description text chunk, or ''."""
    import struct
    import zlib
    try:
        data = open(path, "rb").read()
    except OSError:
        return ""
    pos = 8
    while pos + 8 <= len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"tEXt" and body.startswith(b"Description\0"):
            return body.split(b"\0", 1)[1].decode("latin-1")
        if typ == b"zTXt" and body.startswith(b"Description\0"):
            return zlib.decompress(body.split(b"\0", 1)[1][1:]).decode("latin-1")
        pos += 12 + n
    return ""


def drb_render(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle
    cav = drb_cavities(rows)
    W, H = 1720, 1380
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.text(W / 2, 40, "DRB102 firewall bulkhead - insert face (TE drawing view) - from docs/harness/MASTER-wirelist.csv",
            ha="center", va="center", fontsize=15, fontweight="bold")
    ax.text(436, 107, "Left wedgelock half (52-102)", ha="center", fontsize=13)
    ax.text(1278, 107, "Right wedgelock half (1-51)", ha="center", fontsize=13)
    ax.plot([857, 857], [135, 1175], color="black", linestyle="--", linewidth=1.2)
    xs = [85 + i * 140 for i in range(12)]
    step, mid = 85, 647
    for ci, col in enumerate(DRB_COLS):
        top = mid - (len(col) - 1) * step / 2
        for k, n in enumerate(col):
            if n is None:
                continue
            short, kd = cav.get(n, ("spare", "spare"))
            y = top + k * step
            ax.add_patch(Circle((xs[ci], y), DRB_RADIUS[DRB_SIZE.get(n, 16)], facecolor="#" + DRB_FILL[kd], edgecolor="black",
                                linewidth=1.5, zorder=2))
            ax.text(xs[ci], y, str(n), ha="center", va="center", fontsize=11, fontweight="bold",
                    color="black" if kd in ("spare", "signal") else "white", zorder=3)
            if kd != "spare":
                ax.text(xs[ci], y + 31, short[:26], ha="center", va="center", fontsize=7, zorder=3)
    for i, (k, label) in enumerate(DRB_LEGEND):
        x, y = 85 + (i % 5) * 318, 1232 + (i // 5) * 59
        ax.add_patch(Circle((x, y), 18, facecolor="#" + DRB_FILL[k], edgecolor="black", linewidth=1.5))
        ax.text(x + 30, y, label, va="center", fontsize=12)
    ax.text(W - 40, 1330, "Circle size = contact size\n(size 4 > 8 > 12 > 16)", ha="right", va="center", fontsize=11)
    fig.savefig(path, dpi=100, metadata={"Description": drb_digest(rows)})
    plt.close(fig)


def self_test():
    """Prove the N69 a length check fails on a broken copy (in memory; nothing is written). CI runs it."""
    cases = []
    H = Harness(own_harnesses()[0])
    base = length_changes(H)
    cases.append(("the committed master matches the tree for every placed harness", base == []))
    def flagged(mutate, only=PLACED):
        rows = {r["wire_id"]: r for r in H.wires}
        saved = {k: dict(v) for k, v in rows.items()}
        mutate(rows)
        got = {x[0] for x in length_changes(H, only)} - {x[0] for x in base}
        for k, v in saved.items():
            rows[k].update(v)
        return got
    plain = lambda h: next(r for r in H.wires if r["harness"] == h and not is_integral(r) and not is_connector_pass(r))
    w = plain(PLACED[0])
    cases.append(("a placed wire 1 mm off its tree length",
                  flagged(lambda rs: rs[w["wire_id"]].update(est_length_mm=str(int(float(w["est_length_mm"])) + 1))) == {w["wire_id"]}))
    cases.append(("a placed wire with a blank length", flagged(lambda rs: rs[w["wire_id"]].update(est_length_mm="")) == {w["wire_id"]}))
    lay = load(H.p["layout"])
    cases.append(("the committed layout matches its one mm model", tree_mm_problems(lay) == []))
    i_mm = min(tree_mm_lengths(lay))
    lay["segments"][i_mm][2] += 1
    cases.append(("a cabin segment 1 mm off its mm model is caught", len(tree_mm_problems(lay)) == 1))
    link = next(r for r in H.wires if r["harness"] in PLACED and is_integral(r))
    cases.append(("an INTEGRAL link given a length",
                  flagged(lambda rs: rs[link["wire_id"]].update(est_length_mm="200")) == {link["wire_id"]}))
    pt = [r for r in H.wires if r["harness"] in PLACED and is_connector_pass(r)]
    cases.append(("the RADLOK pass-through pair stays blank", len(pt) == 2 and not {r["wire_id"] for r in pt} & {x[0] for x in base}))
    other = next((r for r in H.wires if r["harness"] not in PLACED and not is_integral(r) and r["est_length_mm"]), None)
    cases.append(("a harness not placed yet keeps its estimate", other is None or not flagged(
        lambda rs: rs[other["wire_id"]].update(est_length_mm=str(int(float(other["est_length_mm"])) + 7)))))
    with open(MASTER, encoding="utf-8", newline="") as f:
        text = f.read()
    rows = list(csv.reader(io.StringIO(text, newline="")))
    head = rows[0]
    wi, li = head.index("wire_id"), head.index(LENGTH_COL)
    q = next(r for r in rows[1:] if r[wi] and r[li] and '"' in text.split("\n")[rows.index(r)])
    same = set_master_lengths(text, {q[wi]: q[li]})
    new = set_master_lengths(text, {q[wi]: "12345"})
    got = list(csv.reader(io.StringIO(new, newline="")))
    want = [list(r) for r in rows]
    want[rows.index(q)][li] = "12345"
    diff_lines = [k for k, (a, b) in enumerate(zip(text.split("\n"), new.split("\n"))) if a != b]
    cases.append(("--write-lengths changes only that one field (quoting and line endings kept)",
                  same == text and got == want and diff_lines == [rows.index(q)] and new.count("\r\n") == text.count("\r\n")))
    # box guts are not drawn (Dan 2026-11-09, R1 a): the LOGIC fuse outputs and box relays become box seat ends (terminals)
    doc = {"connectors": [{"id": "c_LOGIC", "layoutPosition": {"x": 0, "y": 0}, "schematicPosition": {"x": 0, "y": 0},
                           "cavities": [{"id": "LOGIC.BUS2_3", "designation": "BUS2-3"}]},
                          {"id": "c_K_ACC", "label": "A/C clutch relay (K-ACC)", "cavities": [{"id": "K_ACC.87", "designation": "87"}]},
                          {"id": "c_K_EPS", "cavities": [{"id": "K_EPS.87"}]}, {"id": "c_ECU_A", "cavities": [{"id": "ECU_A.1"}]}],
           "terminals": [{"id": "t_T_PWR_NEG_GND_1"}],
           "wires": [{"id": "w1", "source": {"id": "c_LOGIC", "handle": "LOGIC.BUS2_3"}, "target": {"id": "c_ECU_A", "handle": "ECU_A.1"}},
                     {"id": "w2", "source": {"id": "t_T_PWR_NEG_GND_1", "handle": "Terminal"}, "target": {"id": "c_K_ACC", "handle": "K_ACC.87"}}],
           "bundles": [{"id": "b1", "sourceId": "bp1", "targetId": "c_LOGIC"}]}
    doc["connectors"][1]["partId"] = "cp_rly"
    doc["connectors"][3]["partId"] = "cp_ecu"
    doc["connectorParts"] = [{"id": "cp_rly", "configurations": [{"accessories": [{"type": "ContactPart", "partId": "ct_rly"}]}]},
                             {"id": "cp_ecu", "configurations": [{"accessories": [{"type": "ContactPart", "partId": "ct_ecu"}]}]}]
    doc["contactParts"] = [{"id": "ct_rly"}, {"id": "ct_ecu"}]
    g = box_groups(json.loads(json.dumps(doc)), outside=("K-ACC",))
    seat = {t["id"]: t.get("label") for t in g["terminals"]}
    cases.append(("box_groups (R1 a): no groups, nothing excludeFromBom, K-EPS a drawn relay, no box connector left",
                  "groups" not in g and "groupParts" not in g and sorted(c["id"] for c in g["connectors"]) == ["c_ECU_A", "c_K_EPS"]
                  and not any(n.get("excludeFromBom") for k in ("connectors", "terminals") for n in g.get(k, []))
                  and seat.get("t_K_ACC__87") == "LOGIC box seat M5, terminal 87 - A/C clutch relay (K-ACC)"))
    cases.append(("box_groups: seat ends take the wire on 'Terminal'; box ring terminal stays a plain terminal",
                  g["wires"][0]["source"] == {"id": "t_LOGIC__BUS2_3", "handle": "Terminal"}
                  and g["wires"][1]["source"]["id"] == "t_T_PWR_NEG_GND_1"
                  and g["wires"][1]["target"] == {"id": "t_K_ACC__87", "handle": "Terminal"}
                  and [(b["id"], b["sourceId"], b["targetId"]) for b in g["bundles"]] == [("b_seat_LOGIC__BUS2_3", "bp1", "t_LOGIC__BUS2_3")]))
    cases.append(("prune_parts: the removed relay's part and its contact go; a used part keeps its accessory",
                  [p["id"] for p in g["connectorParts"]] == ["cp_ecu"] and [p["id"] for p in g["contactParts"]] == ["ct_ecu"]))
    doc["connectors"][3]["cavities"][0]["contactPartId"] = "ct_own"     # every used cavity names its own contact
    doc["contactParts"].append({"id": "ct_own"})
    g = box_groups(json.loads(json.dumps(doc)))
    cases.append(("prune_parts: a used part keeps its library configuration and default contact (InSync, V2 a)",
                  sorted(p["id"] for p in g["contactParts"]) == ["ct_ecu", "ct_own"]
                  and "configurations" in next(p for p in g["connectorParts"] if p["id"] == "cp_ecu")))
    # the 1:1 formboard (Dan A25 a, 2026-11-12): every bundle drawn at its set length within 1 mm, none crossing or overlapping
    import formboard as FB
    bps = [{"id": n, "layoutPosition": {"x": x, "y": 0}} for n, x in (("bp_r", 0), ("bp_a", 300), ("bp_b", 600))]
    terms = [{"id": "t%d" % i, "type": "Loose", "layoutPosition": {"x": 300 + 30 * (i % 6), "y": 120 + 30 * (i // 6)}} for i in range(12)]
    bun = [{"id": "b_ra", "sourceId": "bp_r", "targetId": "bp_a", "length": {"value": 2400, "unit": "mm"}},
           {"id": "b_ab", "sourceId": "bp_a", "targetId": "bp_b", "length": {"value": 350, "unit": "mm"}}]
    bun += [{"id": "s%d" % i, "sourceId": ("bp_a", "bp_b", "bp_r")[i % 3], "targetId": "t%d" % i,
             "length": {"value": 25 if i % 4 == 0 else 100, "unit": "mm"}} for i in range(12)]
    fdoc = {"version": 1.3, "branchPoints": bps, "terminals": terms, "bundles": bun}
    raw0 = json.loads(json.dumps(fdoc))      # as a generator places it, before any layout pass
    FB.to_scale(fdoc)
    fbad = FB.check(fdoc)
    snake = len(next(b for b in fdoc["bundles"] if b["id"] == "b_ra").get("layoutPoints", [])) > 2
    cases.append(("formboard: every bundle at its set length, none crossing, the 2.4 m trunk folded (A25 a)",
                  fbad == [] and snake and fdoc["formboard"]["panelSize"] == "A3" and FB.board(fdoc)[2] >= 1))
    worse = json.loads(json.dumps(fdoc))
    next(b for b in worse["bundles"] if b["id"] == "s1")["length"]["value"] = 102
    worse["terminals"][2]["layoutPosition"] = dict(worse["terminals"][1]["layoutPosition"])
    wbad = FB.check(worse)
    cases.append(("formboard: a bundle 2 mm off its set length and two parts on one spot are caught",
                  any(x.startswith("s1:") for x in wbad) and any("clash" in x for x in wbad)))
    zero = json.loads(json.dumps(fdoc)); zero["bundles"][3]["length"]["value"] = 0
    cases.append(("formboard: a 0 mm bundle is caught (the app draws it as no set length)", any("no set length" in x for x in FB.check(zero))))
    # every label readable (Dan 2026-11-13): a hub of 16 long-labelled ends is laid out with no text overlapping; two ends
    # stacked so their labels collide, and a label run off the panels, are caught
    lab = json.loads(json.dumps(fdoc))
    for i, t in enumerate(lab["terminals"]):
        t["label"] = "LOGIC box seat M%d, terminal 30 - Some relay (K-X%d, LOGIC box)" % (i, i); t["signal"] = "Switched +12 V feed %d" % i
    lab["terminals"] += [{"id": "u%d" % i, "type": "Loose", "label": "Seat end %d with a long label" % i, "signal": "Signal %d" % i,
                          "layoutPosition": {"x": 600, "y": 300 + 30 * i}} for i in range(4)]
    lab["bundles"] += [{"id": "su%d" % i, "sourceId": "bp_b", "targetId": "u%d" % i, "length": {"value": 100, "unit": "mm"}} for i in range(4)]
    FB.to_scale(lab)
    cases.append(("formboard labels: 20 long-labelled ends laid out with no label, length label or note overlapping (label gate)",
                  FB.check(lab) == [] and len(FB.text_boxes(lab)) >= 30))
    hit = json.loads(json.dumps(lab))
    u0, u1 = (next(t for t in hit["terminals"] if t["id"] == k) for k in ("u0", "u1"))
    u1["layoutLabelPosition"] = u0["layoutLabelPosition"] = "Right"
    u1["layoutPosition"] = {"x": u0["layoutPosition"]["x"], "y": u0["layoutPosition"]["y"] + 3}
    cases.append(("formboard labels: two end labels on top of each other are caught", any(x.startswith("labels overlap") for x in FB.check(hit))))
    off = json.loads(json.dumps(lab)); off["formboard"]["columns"] = off["formboard"]["rows"] = 1
    off["formboard"]["panelWidth"] = off["formboard"]["panelHeight"] = {"value": 50, "unit": "mm"}
    cases.append(("formboard labels: a label off the panels is caught", any("label" in x and "off the panel grid" in x for x in FB.check(off))))
    # the text model is pinned to the app's own Formboard Panels PDF (CabinPower Rev G, 2026-11-13, annotation 0.5): label box
    # 142.52 x 7.50 mm, "Pop-up UP (to ground)" 57.10 mm, "210 mm" tag 20.85 x 6.00 mm, details 26.25 mm beside a terminal ...
    tbad = FB.selftest_text_sizes()
    cases.append(("formboard text sizes = the app's PDF (label box, signal, length tag, pill, offsets; within 3 %%)%s"
                  % ("" if not tbad else ": " + "; ".join(tbad)), tbad == []))
    two = FB.end_text_size({"id": "t", "type": "Ring", "label": "POWER box + bar, BAT+ IN stud", "partId": "p"},
                           {"terminalParts": [{"id": "p", "partNumber": "6R8"}]}, 0.5, "POWER box + bar")
    one = FB.end_text_size({"id": "t", "type": "Loose", "label": "POWER box + bar, BAT+ IN stud"}, {}, 0.5, "POWER box + bar")
    cases.append(("formboard labels: an end with a part bar is two rows high (25 units at 0.5), one without it one row (13)",
                  abs(two[1] - 25.0) < 1e-6 and abs(one[1] - 13.0) < 1e-6))
    net = {"terminals": [{"id": "t1", "type": "Loose", "label": "Relay coil"}], "connectors": [
        {"id": "c1", "cavities": [{"id": "c1.1", "designation": "1", "signal": "Switched +12 V", "global": True},
                                  {"id": "c1.2", "designation": "2", "signal": "Switched +12 V", "global": True}]},
        {"id": "c2", "cavities": [{"id": "c2.86", "designation": "86", "signal": "Coil +"}]}],
        "wires": [{"id": "w1", "source": {"id": "t1", "handle": "Terminal"}, "target": {"id": "c1", "handle": "c1.1"}},
                  {"id": "w2", "source": {"id": "c2", "handle": "c2.86"}, "target": {"id": "c1", "handle": "c1.2"}}]}
    cases.append(("formboard labels: a bare end shows every signal on its net, as the app does ('Switched +12 V/Coil +')",
                  FB.display_signals(net)["t1"] == "Switched +12 V/Coil +"))
    crowd = json.loads(json.dumps(fdoc))
    crowd["terminals"] = [{"id": "k%d" % i, "type": "Loose", "label": "LOGIC box seat M%d, terminal 30 - Some relay (K-X%d, LOGIC box)" % (i, i),
                           "signal": "Switched +12 V feed %d" % i, "partId": "pq", "layoutPosition": {"x": 0, "y": 30 * i}} for i in range(30)]
    crowd["terminalParts"] = [{"id": "pq", "partNumber": "42281-1"}]
    crowd["bundles"] = [b for b in crowd["bundles"] if b["id"] in ("b_ra", "b_ab")] + [
        {"id": "k%d_s" % i, "sourceId": "bp_b", "targetId": "k%d" % i, "length": {"value": 100, "unit": "mm"}} for i in range(30)]
    FB.to_scale(crowd)
    let_through, rest = FB.cannot_fit(crowd), [x for x in FB.check(crowd) if x.startswith("labels overlap")]
    cases.append(("formboard labels: 30 two-row ends on one 100 mm hub are over capacity; only their own overlaps are let through",
                  "bp_b" in FB.over_capacity(crowd) and let_through and not rest and "bp_b" not in FB.over_capacity(lab)))
    # the regular layout view (Dan 2026-11-15, replaces A25 a as what the generators draw): formboard mode off, straight
    # square runs on the grid, not to scale, every text clear at full size; the 1:1 tests above still test to_scale / check,
    # which stay in formboard.py but are no longer called by a generator
    rg = json.loads(json.dumps(raw0))
    for i, t in enumerate(rg["terminals"]):
        t["label"] = "LOGIC box seat M%d, terminal 30 - Some relay (K-X%d, LOGIC box)" % (i, i); t["signal"] = "Switched +12 V feed %d" % i
    FB.regular(rg)
    rat = {e["id"]: FB._centre(e) for k in FB.NODE_KINDS for e in rg.get(k, [])}
    square = all(p[0] == q[0] or p[1] == q[1] for b in rg["bundles"] for p, q in zip(FB.bundle_path(rg, b, rat), FB.bundle_path(rg, b, rat)[1:]))
    grid = all(e["layoutPosition"]["x"] % 30 == 0 and e["layoutPosition"]["y"] % 30 == 0 for k in FB.NODE_KINDS for e in rg.get(k, []))
    cases.append(("regular layout: formboard mode off, every run square on the 30 grid, 12 long-labelled ends with no text overlapping, set lengths kept",
                  FB.check_regular(rg) == [] and "formboard" not in rg and square and grid
                  and {b["id"]: b["length"]["value"] for b in rg["bundles"]} == {b["id"]: b["length"]["value"] for b in raw0["bundles"]}
                  and len(next(b for b in rg["bundles"] if b["id"] == "b_ra").get("layoutPoints", [])) == 0))
    back = FB.regular(json.loads(json.dumps(lab)))      # a file that was a 1:1 formboard goes back the same way
    cases.append(("regular layout: a 1:1 formboard document is redrawn with formboard mode off and passes the regular gate",
                  "formboard" not in back and FB.check_regular(back) == [] and FB.check(back) == ["formboard mode is off"]))
    cases.append(("regular layout: a document still in formboard mode is caught", "formboard mode is on" in FB.check_regular(lab)))
    rbad = json.loads(json.dumps(rg))
    r0, r1 = (next(t for t in rbad["terminals"] if t["id"] == k) for k in ("t0", "t3"))     # two ends of bp_r, one above the other
    r1["layoutPosition"] = {"x": r0["layoutPosition"]["x"], "y": r0["layoutPosition"]["y"] + 6}
    next(b for b in rbad["bundles"] if b["id"] == "b_ab").update(layoutPoints=[{"id": "x0", "layoutPosition": {"x": 450, "y": 600}}])
    rb = FB.check_regular(rbad)
    cases.append(("regular layout: two end labels on top of each other, two parts on one spot and a slanted run are caught",
                  any(x.startswith("labels overlap") for x in rb) and any(x.startswith("two parts on one spot") for x in rb)
                  and any("slanted" in x for x in rb)))
    cross = json.loads(json.dumps(rg))
    ca, cb_ = rat["bp_a"], rat["bp_b"]
    cross["branchPoints"] += [{"id": "bp_x%d" % i, "layoutPosition": {"x": (ca[0] + cb_[0]) / 2 - 15, "y": ca[1] - 15 + dy}} for i, dy in ((0, -3000), (1, 3000))]
    cross["bundles"].append({"id": "b_x", "sourceId": "bp_x0", "targetId": "bp_x1", "length": {"value": 10, "unit": "mm"}})
    cases.append(("regular layout: a bundle drawn across another is caught", any(x.startswith("bundles cross or overlap: b_ab / b_x") for x in FB.check_regular(cross))))
    gb = {"version": 1.3, "branchPoints": [{"id": n, "layoutPosition": {"x": x, "y": y}} for n, x, y in
                                           (("bp_GB", 0, 0), ("bp_GB_LOGIC", 150, -150), ("bp_GB_POWER", 150, 150))],
          "terminals": [{"id": "g%s%d" % (s, i), "type": "Loose", "label": "%s box seat %d" % (s, i), "layoutPosition": {"x": 300 + 30 * i, "y": y}}
                        for s, y in (("L", -150), ("P", 150)) for i in range(3)],
          "bundles": [{"id": "b_L", "sourceId": "bp_GB", "targetId": "bp_GB_LOGIC", "length": {"value": 240, "unit": "mm"}},
                      {"id": "b_P", "sourceId": "bp_GB", "targetId": "bp_GB_POWER", "length": {"value": 210, "unit": "mm"}}]
                     + [{"id": "b_g%s%d" % (s, i), "sourceId": "bp_GB_" + n, "targetId": "g%s%d" % (s, i), "length": {"value": 100, "unit": "mm"}}
                        for s, n in (("L", "LOGIC"), ("P", "POWER")) for i in range(3)]}
    FB.regular(gb)
    gx = {e["id"]: e["layoutPosition"]["x"] for k in FB.NODE_KINDS for e in gb.get(k, [])}
    cases.append(("regular layout: LOGIC box ends left of their breakout, POWER box ends right of theirs (A35, formboard.PREFER)",
                  FB.check_regular(gb) == [] and all(gx["gL%d" % i] < gx["bp_GB_LOGIC"] < gx["bp_GB"] < gx["bp_GB_POWER"] < gx["gP%d" % i] for i in range(3))))
    # the compact tree ordered like the layout-editor maps (Dan 2026-11-16 second, A74 a; what every generator draws): each
    # branch leaves its node in the free axis nearest its map direction, siblings in the map's order, the trunk keeping the
    # map's main direction (bigger branches weigh more); a branch on its node's own map spot falls back to the generator's heading
    DVt = {"R": (1, 0), "L": (-1, 0), "U": (0, -1), "D": (0, 1)}
    cases.append(("map order: three branches up-left, right and down of their node leave U, R and D",
                  FB.map_dirs(["R", "U", "D"], {"a": (-50, -400), "b": (500, 20), "c": (30, 600)}, DVt) == {"a": "U", "b": "R", "c": "D"}))
    cases.append(("map order: the trunk keeps the map's main direction (up) and the small side branch takes the next side",
                  FB.map_dirs(["R", "U", "L"], {"trunk": (142, -337), "side": (-108, -432)}, DVt, size={"trunk": 40, "side": 3}) == {"trunk": "U", "side": "L"}))
    FB.MAP_OFF.clear()
    FB.map_dirs(["R", "U", "L"], {"a": (100, -10), "b": (90, 20), "c": (95, -30)}, DVt, n="hub")
    cases.append(("map order: three branches all to the right of their node: one is drawn more than 60 degrees off and listed",
                  any(x[0] == "hub" and x[3] > 60 for x in FB.MAP_OFF)))
    FB.MAP_OFF.clear()
    msp = {"n": (0.0, 0.0), "c": (5.0, 0.0), "g1": (300.0, 40.0), "g2": (300.0, -40.0), "box": (0.0, 0.0)}
    cases.append(("map order: a branch 5 mm off its node heads for its whole part; one on its node's own spot falls back",
                  FB.map_vector(msp, "n", ["c", "g1", "g2"]) == (605.0 / 3, 0.0) and FB.map_vector(msp, "n", ["box"], fallback=(-1, 0)) == (-1, 0)))
    # the car view (kept in formboard.py with these tests; no generator calls it since Dan 2026-11-16 second, A74 a: "regular
    # layout view with straight runs ... the layout views should largely match the
    # routes we made using the layout editors"): engine-bay map points turn into car mm the corridor way; every branch point
    # on its editor spot at one scale, front RIGHT, driver side UP, straight (slanted) runs, ends combed, every text clear
    import check_corridors as CC
    sp_, rt_ = car_frame(Harness("ST185-harness").layout)
    cases.append(("car frame: map points -> car mm = check_corridors.to_car; the editor spots of the layout tree",
                  pt_to_car((252, 236)) == tuple(round(v, 1) for v in CC.to_car((252, 236))) and "ACAMP" in sp_ and "GB" in sp_))
    cv = json.loads(json.dumps(raw0))
    for i, t in enumerate(cv["terminals"]):
        t["label"] = "LOGIC box seat M%d, terminal 30 - Some relay (K-X%d, LOGIC box)" % (i, i); t["signal"] = "Switched +12 V feed %d" % i
    toy_sp = {"r": (0.0, 0.0), "a": (1800.0, -600.0), "b": (2600.0, 300.0)}
    def toy_route(a, b, want=None): return [toy_sp[a], toy_sp[b]]
    toy_route.free = set()
    FB.regular(cv, (toy_sp, toy_route), list(toy_sp))
    kk, cat = FB.CAR_STATS["k"], {e["id"]: e["layoutPosition"] for e in cv["branchPoints"]}
    on = all(abs(cat["bp_" + n]["x"] - round(p[0] * kk / 30) * 30) < 1 and abs(cat["bp_" + n]["y"] - round(p[1] * kk / 30) * 30) < 1 for n, p in toy_sp.items())
    cases.append(("car view: formboard mode off, every branch point on its editor spot at one scale (driver side up), slanted runs, "
                  "12 long-labelled ends combed with no text overlapping, set lengths kept",
                  FB.check_regular(cv, square=False) == [] and "formboard" not in cv and on and cat["bp_a"]["y"] < cat["bp_r"]["y"]
                  and cat["bp_a"]["x"] > cat["bp_r"]["x"] and FB.check_regular(cv) != []
                  and {b["id"]: b["length"]["value"] for b in cv["bundles"]} == {b["id"]: b["length"]["value"] for b in raw0["bundles"]}))
    cvb = json.loads(json.dumps(cv))
    la, lr = cat["bp_a"], cat["bp_r"]      # b_ab first runs back along b_ra, half way to bp_r
    next(b for b in cvb["bundles"] if b["id"] == "b_ab").update(layoutPoints=[{"id": "x1", "layoutPosition": {"x": (la["x"] + lr["x"]) / 2, "y": (la["y"] + lr["y"]) / 2}}])
    cases.append(("car view: a run drawn back over another run is caught", any(x.startswith("bundles cross or overlap") for x in FB.check_regular(cvb, square=False))))
    # box breakouts (Dan A35): a segment = right-angle distance + farthest seat beyond the end allowance, rounded up to 10 mm
    bl = {"end_allowance_mm": 100, "segments": [["GB", "GB_X", 0]], "box_breakouts": {"at": {"GB": [0, 0]},
          "nodes": {"GB_X": {"parent": "GB", "at": [30, 40], "seats": [["K-X", "30", "w", 151.0], ["K-X", "85", "w2", 90.0]]}}}}
    cases.append(("box breakout: 70 mm away + a seat 51 mm past the end allowance -> 130 mm segment (A35)", box_breakout_lengths(bl) == {0: 130}))
    cases.append(("box breakout: the committed layout's breakout segments match their model", not [x for x in tree_mm_problems(lay) if "GB_" in x]))
    # the From / To rule on the wire lists (S8 a / T8 b): the generated rows pass, a row turned round fails
    s8 = lambda found: [x for x in found if "From is the source end" in x]
    for hn in own_harnesses():
        Hn = Harness(hn)
        for name in wirelist_harnesses(Hn):
            gen = wirelist_rows(Hn, name)[1]
            leg = next((d for d in gen if d["Branch"].startswith("leg") and d["_to"] not in (d["_from"], NC[0])), None)
            if not leg:
                continue

            def turned(d):
                return dict(d, _from=d["_to"], _from_pin=d["_to_pin"], _to=d["_from"], _to_pin=d["_from_pin"])
            cases.append(("wire list %s: every row reads source end first (S8 a / T8 b)" % name,
                          not s8(wirelist_readback(name, gen, name))))
            cases.append(("wire list %s: a leg row turned round (device first) is caught" % name,
                          len(s8(wirelist_readback(name, [turned(d) if d is leg else d for d in gen], name))) == 1))
    cases.append(("wire list From / To cases ran", any(n.startswith("wire list ") for n, _ok in cases)))
    # rule 4 (sweep 9): equal gauges, no box / J/B / bus / ground wire: the one relay output wire is the trunk, not the longest
    def _w(i, ft, fi, tt, ti, mm):
        return {"wire_id": i, "from_type": ft, "from_id": fi, "to_type": tt, "to_id": ti, "gauge_awg": "14",
                "est_length_mm": str(mm)}
    nets_t = SpliceNets([_w("w_k", "connector", "K-X", "splice", "SP-X", 125), _w("w_l", "splice", "SP-X", "OEM", "H1", 3053),
                         _w("w_r", "splice", "SP-X", "OEM", "H2", 1982), _w("w_d", "splice", "SP-X", "diode", "D-X", 1227)])
    cases.append(("splice trunk: the one relay output wire beats the longest (rule 4)",
                  nets_t.trunk("SP-X")[0]["wire_id"] == "w_k"))
    # T3 / R10: a shared splice with one leg in a file is that file's Loose end with the R10 note (no one-wire splice); a later
    # R10 block starts a sentence ("To ST185-..."); the high-beam output splice has legs in CabinPower, Dash and EngineRoom-C
    rows_ = master_rows()
    dash_w = [r for r in rows_ if r["harness"] == "Dash" and r["wire_id"]]
    one = one_leg_splices(dash_w, "ST185-Dash", rows_)
    cases.append(("one-leg splices: Dash's are the reverse and high-beam output splices", sorted(one) == ["SP-HR-HI", "SP-REV"]))
    cases.append(("R10 note: a later block starts with a capital (To ST185-...)",
                  ". To ST185-" in one.get("SP-HR-HI", "") and ". to ST185-" not in one.get("SP-HR-HI", "")))
    # A37 (Dan 2026-11-13): mated halves never share one name; only the bussed half (the ...-P021 receptacle) is called bussed
    def _pair(la, lb, pa="DT06-12SA", pb="DT04-12PA-P021"):
        return {"connectorParts": [{"id": "pa", "partNumber": pa}, {"id": "pb", "partNumber": pb}],
                "connectors": [{"id": "c_a", "label": la, "partId": "pa"}, {"id": "c_b", "label": lb, "partId": "pb"}],
                "mates": [{"id": "m", "sourceId": "c_a", "targetId": "c_b"}]}
    def _caught(d):
        try:
            check_mate_names(d)
            return False
        except ValueError:
            return True
    plug = "Switched +12 V plug DT06-12SA (glove box)"
    rcpt = bussed_rcpt_name(plug, "DT06-12SA", "DT04-12PA-P021")
    cases.append(("mate names: the bussed receptacle is named by its own part number (A37)",
                  rcpt == "Switched +12 V bussed receptacle DT04-12PA-P021 (glove box)" and not _caught(_pair(plug, rcpt))))
    cases.append(("mate names: both halves with one name are caught (A37)", _caught(_pair(plug, plug))))
    cases.append(("mate names: a half named after its mate ('<plug name>, bussed receptacle') is caught (A37)",
                  _caught(_pair("Switched +12 V bus plug (glove box)", "Switched +12 V bus plug (glove box), bussed receptacle"))))
    cases.append(("mate names: a plug half called bussed is caught (A37)",
                  _caught(_pair("Switched +12 V bussed plug DT06-12SA (glove box)", rcpt))))
    cases.append(("mate names: a plain pair (RADLOK, cabin / engine side) passes (A37)",
                  not _caught(_pair("Firewall battery + connector (cabin side)", "Firewall battery + connector (engine side)",
                                    "RL00801-50RE", "RL00801-50RE"))))
    cases.append(("mate names: a bus plug name without its part number is refused (A37)",
                  _caught({"connectors": []}) is False and _raises(lambda: bussed_rcpt_name("+5 V sensor supply bus plug 1", "DT06-12SA",
                                                                                            "DT04-12PA-P021"))))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("%-5s %s" % ("ok" if ok else "FAIL", n))
    print("%d self-test failure(s)." % len(bad))
    return 1 if bad else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--lengths" in argv or "--write-lengths" in argv:
        return lengths_run(argv)
    if "--write-tree-mm" in argv:
        return write_tree_mm(Harness(own_harnesses()[0]).p["layout"])
    check_mode = "--check" in argv
    want = [a for a in argv if not a.startswith("-")]
    hs = want or own_harnesses()
    rows = master_rows()
    if check_mode:
        bad = []
        for h in hs:
            b = check(h)
            print("%s: %s" % (h, "drawing set current, every wire end on the layout" if not b else "%d finding(s)" % len(b)))
            for x in b:
                print("   FAIL", x)
            bad += b
        if drb_png_digest(DRB_PNG) != drb_digest(rows):
            bad.append("DRB102-bulkhead-map.png is stale against the master")
            print("   FAIL DRB102-bulkhead-map.png is stale against the master: run build_drawings.py")
        if not want and pending_harnesses():
            print("pending (not in a drawing set yet): %s" % ", ".join(pending_harnesses()))
        print("build_drawings --check: %s" % ("FAIL" if bad else "OK"))
        return 1 if bad else 0
    for h in hs:
        build(h)
    if drb_png_digest(DRB_PNG) != drb_digest(rows):
        drb_render(rows, DRB_PNG)
        print("wrote", os.path.relpath(DRB_PNG, REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
