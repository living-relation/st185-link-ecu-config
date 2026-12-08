"""G3 a (Dan 2026-11-25): every bought part is its own Fusion design in the assembly's Parts folder (work hub SparkleBots >
Dan > Personal > ST185 Fuse Box > Parts), inserted as a linked (external) component, so a part change flows to every
assembly. The design is made once from the maker's STEP in the models folder (cad/vendor/INDEX.md) and found by name after
that. SR Fasteners parts are the one exception: the add-in places them itself.

Names: the Parts file of maker / pn is "<maker> <pn>" (e.g. "nord-lock NL5ss-254", "te 1-1414147-0").
Placement: the inserted component keeps the STEP's own frame, so the same matrix that placed copied STEP bodies places it.
"""
import os
import shutil
import tempfile
import time

import adsk.core
import adsk.fusion

FUSEBOX_LINEAGE = 'urn:adsk.wipprod:dm.lineage:eduK3w5PQvmtjVVucnHprQ'   # ST185_fusebox_rev7 in the work hub (STATE)
PARTS = 'Parts'
_cache = {}


def reset():
    _cache.clear()


def file_name(maker, pn):
    return '%s %s' % (maker, pn)


def find_step(dirs, maker, pn):
    """The maker STEP of pn: <dir>/<maker>/<pn>/*.stp|*.step in the first dir that has one (not a *_fusion.step re-export)."""
    for d in dirs:
        p = os.path.join(d, maker, pn)
        if os.path.isdir(p):
            st = sorted(f for f in os.listdir(p) if f.lower().endswith(('.stp', '.step')) and not f.lower().endswith('_fusion.step'))
            if st:
                return os.path.join(p, st[0])
    return None


def parts_folder(app, doc=None):
    """The Parts folder beside the assembly: the saved active document's folder, else the fuse box's (by lineage id)."""
    if 'folder' in _cache:
        return _cache['folder']
    df = None
    try:
        df = doc.dataFile if (doc is not None and doc.isSaved) else None
    except Exception:
        df = None
    if df is None:
        df = app.data.findFileById(FUSEBOX_LINEAGE)
    top = df.parentFolder
    f = top.dataFolders.itemByName(PARTS) or top.dataFolders.add(PARTS)
    _cache['folder'] = f
    return f


def part_file(folder, name, step, timeout=600.0):
    """The Parts design called name; uploaded from step (the maker's STEP) the first time. None if neither exists."""
    if name in _cache:
        return _cache[name]
    for i in range(folder.dataFiles.count):
        f = folder.dataFiles.item(i)
        if f.name == name:
            _cache[name] = f
            return f
    if not step:
        return None
    tmp = os.path.join(tempfile.mkdtemp(prefix='linked_'), name + os.path.splitext(step)[1])
    shutil.copyfile(step, tmp)
    fut = folder.uploadFile(tmp)
    t0 = time.time()
    while fut.uploadState == adsk.core.UploadStates.UploadProcessing and time.time() - t0 < timeout:
        adsk.doEvents()
        time.sleep(0.5)
    if fut.uploadState != adsk.core.UploadStates.UploadFinished:
        raise RuntimeError('upload of %s did not finish (state %s)' % (name, fut.uploadState))
    _cache[name] = fut.dataFile
    return fut.dataFile


def insert(parent_comp, data_file, mats, timeout=300.0):
    """One linked occurrence of data_file per matrix, under parent_comp. A design that was just uploaded can still be
    translating: retry until it inserts or the timeout runs out."""
    out, t0 = [], time.time()
    for m in mats:
        while True:
            try:
                out.append(parent_comp.occurrences.addByInsert(data_file, m, True))
                break
            except RuntimeError:
                if time.time() - t0 > timeout:
                    raise
                adsk.doEvents()
                time.sleep(2.0)
    return out
