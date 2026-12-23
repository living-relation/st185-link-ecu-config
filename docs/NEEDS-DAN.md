# Open questions for Dan

## Needs Dan

Open questions for Dan, the ONLY place they live (DECISIONS R119); `docs/needs_dan.py` reads this table. Dispatch keeps it current on every check-in: add a row with the next ID (R115), restate it in full when repeated, delete the row once Dan answers (the answer goes into DECISIONS). Options: `a) label; b) label`, one lower-case letter each (Dan G4 a, 2026-11-25); Recommended: the letter, or several letters when the circumstances differ ("a if ..., else b"; Dan 2026-10-31). Header only = nothing waiting.

| ID | Topic | Question | Options | Recommended |
|---|---|---|---|---|
| O6 | FB-117 strap: how to meet the bend limits | Dan chose to change the strap (O5 b, 2026-12-23). The bend limits fix where the top bend can sit: the hole edge must be 2 x the bar thickness from the bend. Three ways, each checked with the drawing template's own flat pattern check (all pass); picture: project folder fusebox-review/ST185-FB-117_change-options.pdf. In all three the two lips go, so the strap gets a new way to be held in the box, worked out in the model after the pick; the base, the nut holder FB-118 and the strap drawings change, and the locked fuse box spec is lifted for the exact numbers on its own card. On a card since 2026-12-23 14:00 ET. | a) 2 mm bar (2 x 15 tinned, new buy): bend 1.0 mm farther out, inside radius 0.5, box outline unchanged, copper 28 mm2 (the biggest wire is 13 mm2), the 60 A position runs about 15 C over the box air (9 C today); b) keep the 3 mm bar: bend 4.5 mm farther out, which is where the belly pan wall is on the outer row, so the POWER box gets about 3.3 mm wider on that side (base, cover and pan change); copper and heat as today; c) 1.5 mm bar (new buy): bend stays where it is, box outline unchanged, copper 21 mm2, the 60 A position runs about 20 C over the box air; d) other, for example go back to accepting the strap as built | a |

This file holds only that table (Dan A96 a, 2026-11-19): `docs/needs_dan.py` reads it for `.github/scripts/test_docs_gates.py` and the fuse box clearance waivers (`cad/fusebox/src/check_clearance.py`). Question IDs: `.claude/rules/questions.md`.
