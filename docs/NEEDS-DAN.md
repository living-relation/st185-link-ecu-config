# Open questions for Dan

## Needs Dan

Open questions for Dan, the ONLY place they live (DECISIONS R119); `docs/needs_dan.py` reads this table. Dispatch keeps it current on every check-in: add a row with the next ID (R115), restate it in full when repeated, delete the row once Dan answers (the answer goes into DECISIONS). Options: `a) label; b) label`, one lower-case letter each (Dan G4 a, 2026-11-25); Recommended: the letter, or several letters when the circumstances differ ("a if ..., else b"; Dan 2026-10-31). Header only = nothing waiting.

| ID | Topic | Question | Options | Recommended |
|---|---|---|---|---|
| H2 | Splice-end parts in the wire lists | build_drawings.py writes "solder splice" in a wire list's contact column on every splice end, even where the master names the real part there: the jump-bar lugs 6R10 / 5R10 on SP-JUMP-1 .. -4 and the solder sleeves D-436-37 (SP-GNDOUT-ENG) / D-436-38 (SP-HORN). The master is right; the generated wire lists (and the harness.design files built the same way) drop those parts. | a) fix build_drawings.py to print the master's splice-end part (wire lists regenerate, the harness.design files are rebuilt after); b) leave it | a |
| L2 | Car outline under the .tbh layout | Dan asked for a top-view car body outline (engine bay, driver seat, dash, trunk) from the repair manual under the fork .tbh layout, with the layout tree aligned to it. Where should the outline come from? | a) trace a top view from the repair manual (read the manual repo read-only); b) Dan points to the page or uploads a picture; c) a simple outline drawn to the ST185 body dimensions | a |

This file holds only that table (Dan A96 a, 2026-11-19): `docs/needs_dan.py` reads it for `.github/scripts/test_docs_gates.py` and the fuse box clearance waivers (`cad/fusebox/src/check_clearance.py`). Question IDs: `.claude/rules/questions.md`.
