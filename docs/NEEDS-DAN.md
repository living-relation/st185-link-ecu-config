# Open questions for Dan

## Needs Dan

Open questions for Dan, the ONLY place they live (DECISIONS R119); `docs/needs_dan.py` reads this table. Dispatch keeps it current on every check-in: add a row with the next ID (R115), restate it in full when repeated, delete the row once Dan answers (the answer goes into DECISIONS). Options: `a) label; b) label`, one lower-case letter each (Dan G4 a, 2026-11-25); Recommended: the letter, or several letters when the circumstances differ ("a if ..., else b"; Dan 2026-10-31). Header only = nothing waiting.

| ID | Topic | Question | Options | Recommended |
|---|---|---|---|---|
| O9 | FB-117 rev F: tolerances for the sizes that decide the fit | FB-117 is redrawn as rev F from the 2 mm model (3 sheets; drawing checks and the flat pattern check pass with nothing waived; PDF: project folder fusebox-review/ST185-FB-117_F.pdf). The template's general block for bent parts allows X.X +-1.5 and X.XX +-0.76, which is looser than the 0.3 clearance the strap has in its well, and drawing rule 58 lets only Dan give a tolerance beside a size (the template marks the drawing not ready until he accepts it with his initials). Proposed from the model's clearances: formed sizes web 15.75, web 19.4 and height 40.5: +-0.25; flat pattern slot, neck and hole positions: +-0.15; flat pattern 19.07 and blank length 69.29: +-0.25; hole 5.5: +-0.1 (hole 5.0 keeps +0.08 / 0). The template can print them beside the formed sizes and the holes now; it cannot print one beside a flat pattern position yet (asked of the drawing template's project), so those follow when it can. After the answer the drawing is finished and comes on its own approval card. Sent to the main chat's queue 2026-12-27. | a) give these tolerances (DG): formed sizes and holes now, flat pattern positions when the template can print them; b) no added tolerances: the template's general block only; c) other | a |

This file holds only that table (Dan A96 a, 2026-11-19): `docs/needs_dan.py` reads it for `.github/scripts/test_docs_gates.py` and the fuse box clearance waivers (`cad/fusebox/src/check_clearance.py`). Question IDs: `.claude/rules/questions.md`.
