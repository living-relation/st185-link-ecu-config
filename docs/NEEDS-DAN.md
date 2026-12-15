# Open questions for Dan

## Needs Dan

Open questions for Dan, the ONLY place they live (DECISIONS R119); `docs/needs_dan.py` reads this table. Dispatch keeps it current on every check-in: add a row with the next ID (R115), restate it in full when repeated, delete the row once Dan answers (the answer goes into DECISIONS). Options: `a) label; b) label`, one lower-case letter each (Dan G4 a, 2026-11-25); Recommended: the letter, or several letters when the circumstances differ ("a if ..., else b"; Dan 2026-10-31). Header only = nothing waiting.

| ID | Topic | Question | Options | Recommended |
|---|---|---|---|---|
| K8 | NEG bar M8 nuts | The SR Fasteners M8 serrated flange nut (NSF-M8, 17.9 mm flange) on the POWER NEG bar leaves 1.3 mm between the GND stud nut and its neighbour (practical minimum neg_lug_gap 1.5 mm, N3) and touches the printed barrier (old modelled nut: 2.99 mm and 0.99 mm). Picture: /mnt/project-files/fusebox/step5-neg-bar-m8-flange-nuts.png | a) SR plain hex nut + split lock washer (NHX-M8 + WSL-M8, about 14.8 mm across) on the NEG bar studs: about 3 mm nut to nut, about 1.5 mm to the barrier; b) the same, on the GND stud only; c) keep the flange nuts and accept 1.3 mm and the barrier touch | a |
| H2 | Splice-end parts in the wire lists | build_drawings.py writes "solder splice" in a wire list's contact column on every splice end, even where the master names the real part there: the jump-bar lugs 6R10 / 5R10 on SP-JUMP-1 .. -4 and the solder sleeves D-436-37 (SP-GNDOUT-ENG) / D-436-38 (SP-HORN). The master is right; the generated wire lists (and the harness.design files built the same way) drop those parts. | a) fix build_drawings.py to print the master's splice-end part (wire lists regenerate, the harness.design files are rebuilt after); b) leave it | a |

This file holds only that table (Dan A96 a, 2026-11-19): `docs/needs_dan.py` reads it for `.github/scripts/test_docs_gates.py` and the fuse box clearance waivers (`cad/fusebox/src/check_clearance.py`). Question IDs: `.claude/rules/questions.md`.
