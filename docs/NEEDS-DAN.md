# Open questions for Dan

## Needs Dan

Open questions for Dan, the ONLY place they live (DECISIONS R119); `docs/needs_dan.py` reads this table. Dispatch keeps it current on every check-in: add a row with the next ID (R115), restate it in full when repeated, delete the row once Dan answers (the answer goes into DECISIONS). Options: `a) label; b) label`, one lower-case letter each (Dan G4 a, 2026-11-25); Recommended: the letter, or several letters when the circumstances differ ("a if ..., else b"; Dan 2026-10-31). Header only = nothing waiting.

| ID | Topic | Question | Options | Recommended |
|---|---|---|---|---|
| O4 | FB-114 drawing | Approve ST185-FB-114 B.06? It is the drawing approved as B.05 (card O3), re-made with the newest drawing template; only the tolerance rows changed. Asked on a card in the thread "Fusebox rev 8 fastener rebuild" (2026-12-23). | a) approve FB-114 B.06; b) needs changes | a |
| O5 | FB-117 copper strap | The drawing template's sheet metal checks stop ST185-FB-117 on 5 points: top hole 1.5 mm from bend B1 (limit 6.0) and 2.8 mm from a slit corner (limit 3.2), stud hole 4.7 mm from bend B2 (limit 6.0), and the two 0.5 mm saw slits beside the centre tongue are too narrow to count as bend relief (limit 4.0 mm wide, running past the bend zone). A draft that marks them: project folder fusebox-review/ST185-FB-117_E_DRAFT-model-problems.pdf. Until one choice is carried out FB-117 stays a draft and rev E stays the issued drawing. Card follows O4. | a) keep the strap as modeled and accept the 5 by name, with a first-part bend check (like F8 a): no release drawing until the template can release with accepted problems (asked in the HB and WS Plugins project, not answered, not built); b) change the strap to clear the limits: slits 4 mm wide past the bend zone, both holes at least 6 mm from their bend zones, the 5.5 hole at least 3.17 mm from the slit corners (proposal first; the locked spec is lifted for it; the lips and box parts move) | a |

This file holds only that table (Dan A96 a, 2026-11-19): `docs/needs_dan.py` reads it for `.github/scripts/test_docs_gates.py` and the fuse box clearance waivers (`cad/fusebox/src/check_clearance.py`). Question IDs: `.claude/rules/questions.md`.
