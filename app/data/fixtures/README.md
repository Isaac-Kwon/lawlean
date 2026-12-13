# Fixtures of @lawlean/data

`export/analyses/` is the analyses part of an export tree (law map, PA tables, reader files). It is generated, never edited by hand:

    PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 py app/data/scripts/make-analyses-fixtures.py --src <lawlean checkout with the exporter>

Regeneration needs lane D's exporter (`lawlean/export/analyses.py` and the `lawlean/lawmap` stage). Until lane D is merged
into main, pass `--src` a lane D checkout; from any other checkout the script stops with a message and changes nothing.
The input is a tiny set of invented laws ("시험 법령") plus the two laws L011357 and L011468 of the main fixtures.

`runs/lawmap-a/` and `runs/lawmap-b/` are two stage outputs (`lawmap.json`) of the lawmap stage, built by the same stage code on two slightly different inputs; the mock daemon serves them as runs (`startMock({lawmapRuns:true})`) and the map diff tests read them. Regenerate with:

    PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 py app/data/scripts/make-run-fixtures.py --src <lawlean checkout with the lawmap stage>

It stops with a message when the stage is missing.
