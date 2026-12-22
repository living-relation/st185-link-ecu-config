# The Twisted Builds Harness (.tbh) side design

A separate design beside the locked originals (Dan 2026-12-22). Nothing here drives the original wire lists, BOM, layout or
harness.design files.

| What | Where |
|---|---|
| The whole-car harness file, opened in the Harness Designer app | `ST185-harness-set.tbh` |
| Its own copies of the wire lists, BOM, buy lists and layout maps, free to edit | `data/`, each at the same path as its original in the repo |
| The one log of every difference from the originals | `TBH-DIFFERENCES.csv` |
| Car outline under the layout | `car-outline.png` |

In `data/`, the wire list per harness, the BOM and the bundle map are rebuilt from the other copies, so edit the master wire
list, the parts lists or the layout, not those. Then run `python docs/harness/tools/tbh_data.py --build`.

A file saved in the Harness Designer app comes in with `python docs/harness/tools/tbh_data.py --save <file>`. While
`python docs/harness/tools/tbh_data.py --watch <file>` runs, the log beside that file is updated after every save.

The log: `original` is the locked value and `tbh` is the value here; `hand` rows were changed on purpose and `built` rows
follow from them; `app` rows were saved in the app and are compared with what `data/` gives; `closed` means the two agree again. The first row, `CHECKED`, says which version of the files the log was checked against. Rules: `.claude/rules/locked-originals.md`.
