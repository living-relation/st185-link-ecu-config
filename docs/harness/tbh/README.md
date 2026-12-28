# The Twisted Builds Harness (.tbh) side design

A separate design beside the locked originals (Dan 2026-12-22). Nothing here drives the original wire lists, BOM, layout or
harness.design files.

| What | Where |
|---|---|
| The whole-car harness file, opened in the Harness Designer app | `ST185-harness-set.tbh` |
| Its own copies of the wire lists, BOM, buy lists and layout maps, free to edit | `data/`, each at the same path as its original in the repo |
| The one log of every difference from the originals | `TBH-DIFFERENCES.csv` |
| The factory wires at the splice points (.tbh only, no original): one row per wire, with its colour, page and whether the 1993 manual confirms it | `data/factory-wires.csv` |
| The factory parts those wires run to, and where each is drawn | `data/factory-parts.csv` |
| Car outline under the layout | `car-outline.png` |

In `data/`, the wire list per harness, the BOM and the bundle map are rebuilt from the other copies, so edit the master wire
list, the parts lists or the layout, not those. Then run `python docs/harness/tools/tbh_data.py --build`.

Factory wires (Dan 2026-12-28): every new wire that joins a factory lead ends at a splice point, and the factory wire runs
from there, dashed, in its own colours. Stubs are 6 in. Lengths and places of the factory wires that stay in the car are
approximate, and no wire size is known: the 1993 factory wiring manual prints neither. Factory wires are never in the cut
list. The splices themselves are counted in this file's BOM; the project BOM does not count them. To change one, edit
`data/factory-wires.csv` and build; the build stops when a new wire's factory end is missing from it or its colour differs
from the master's. In the app, View > Show Factory Harness hides them on the layout.

A file saved in the Harness Designer app comes in with `python docs/harness/tools/tbh_data.py --save <file>`. While
`python docs/harness/tools/tbh_data.py --watch <file>` runs, the log beside that file is updated after every save.

The log: `original` is the locked value and `tbh` is the value here; `hand` rows were changed on purpose and `built` rows
follow from them; `app` rows were saved in the app and are compared with what `data/` gives; `closed` means the two agree again. The first row, `CHECKED`, says which version of the files the log was checked against. Rules: `.claude/rules/locked-originals.md`.
