# Part number, description and material in the fuse box build (handbuilt-cad rule 27; TASK step 4, 2026-12-15)

- Every component `build_fusion.comp()` makes gets its part info from `cad/fusebox/src/part_info.py`: `Component.partNumber`, `Component.description` (says "3D printed PA12, HP Multi Jet Fusion" or "machined from tinned C110 copper flat bar") and the real material as a component attribute (group `st185`, names `material` and `kind`). The Fusion material stays the nearest library one for the look (Nylon 6/6 for PA12, Copper for C110).
- Part numbers come from `cad/DRAWING-REVS.md`. A new printed or copper part gets its row there and its line in `part_info.FAB` in the same PR.
- Wires drawn in the box are `kind` reference (the wire list buys them). Any other script-built body is a stand-in envelope for a bought part; on rev 8 each one is listed in `report['part_info_envelopes']`, which must be empty in a finished rebuild (bought parts link per `cad-linked-parts.md`).
- Derived Parts designs (`linked_parts.derived_file`) carry the maker part number and a description on their root component.
- Enforcer: `python cad/fusebox/src/part_info.py` (in `tools/check_all.py`): every printed and copper part in `cad/fusebox/rev8/fusebox_report.json` has a part number that matches its DRAWING-REVS row; the build report for the rest.
