---
description: How bought parts go into the fuse box Fusion model (linked part files, G3 a)
paths:
  - cad/fusebox/src/**
  - cad/vendor/INDEX.md
---

# Linked bought parts in the fuse box build (DECISIONS G3 a, 2026-12-08)

- Every bought part except SR Fasteners parts goes into the model through `build_fusion.linked()` and `cad/fusebox/src/linked_parts.py`. Never copy a maker STEP's bodies into the assembly.
- The part's Fusion design lives in the work hub folder **ST185 Fuse Box > Parts**, named `<maker> <pn>`, using the folder names in the models folder (e.g. `nord-lock NL5ss-254`, `te 1-1414147-0`, `eaton AMI`). The first build that needs it uploads the maker STEP. After that the build finds it by name. To replace one, version that design; don't add a second name.
- Klauke tubular ring lugs go through `build_fusion.klauke()` with `lug_mat()`: the flat palm face on the contact face, the hole on the bolt, the barrel the way the wire leaves. Their STEP frames are in `linked_parts.KLAUKE`; the STEPs sit in the models folder at `revA/Parts/klauke/klauke_<pn>.stp`, which `find_step` also searches.
- TE PIDG ring tongues go in with `ring_mat()` the same way (flat tongue face on the contact face, wire direction); frames in `linked_parts.TE_RING`. The envelope sizes in `spec.py` (LUG_*, RING_36161) match the linked parts (K4 a), so the wires start at the real barrel ends.
- A TE PIDG ring keeps the maker's shape even where its insulation sleeve passes the flat ring face (36161: 1.0 mm; the small rings about 0.5): bolted down, the sleeve rests on the part the ring is bolted to, so that overlap in the model is accepted and is never a reason to reshape the ring, move it off its contact face or change the lug (Dan U2 and V5 a, 2027-01-01). Any other overlap of a lug is a finding as before.
- A part the build derives from a maker STEP (a TE terminal as crimped on one gauge and wire OD, B4 a) is its own Parts design too, `te <pn> crimped <awg> AWG OD <od>`, made once by `linked_parts.derived_file()` (bodies + material + appearance, saved into Parts) and inserted per cavity as `<Box>_Terminal_TE_<pn>_<awg>AWG`. If it cannot be saved, the bodies go in as before and the name lands in `report['linked_missing']`.
- Micro relays (rev 8) link per part number as `Logic_Relay_TE_Micro_<pn>`. All four TE STEPs share one frame (blades +z, 87 at the origin, long axis x), turned blades-down on the deck top (`build_fusion.py`, micro relay block).
- The STEP comes from `<VENDOR_DIRS>/<maker>/<pn>/`: the checkout's `cad/vendor`, then `spec.VENDOR_DIR_MAIN`, then the work PC's `OneDrive\Desktop\models\st185_vendor-parts_1101`. The first `*.stp` / `*.step` found is used (not a `*_fusion.step` re-export). Every file is indexed in `cad/vendor/INDEX.md`.
- Placement uses the STEP's own frame. Each use gets a matrix: one linked occurrence per instance, under one component named like the old part, e.g. `Power_Relay_TE_F7_<pn>`. Write the STEP frame in a comment where the matrix is built.
- An envelope built in the script is only the fallback when there is neither a design nor a STEP. It shows up in `report['linked_missing']`, and upload errors in `report['linked_errors']`. Both must be empty in a finished rebuild.
- A derived design saved during the build cannot be inserted until the script ends (Fusion: "InternalValidationError : group"); the build uses its bodies that time and links it on the next build, so a finished rebuild is the second run after a new derived design (2026-12-15).
- SR Fasteners misplaces parts in a direct-mode design: the build turns the design parametric just before `SRH.place_all` (2026-12-15). SR parts sit at the root under their SR part number; checks find them by their `sr()` group (`bodies()`), never by name prefix.
- Code that reads part bodies uses `sr_hardware.occ_bodies()` (child occurrences included), never `occ.bRepBodies` alone.
- Enforcer: the build report (`linked_missing`, `linked_errors`); no gate.
