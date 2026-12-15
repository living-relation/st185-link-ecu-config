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
_created = set()     # derived designs saved by this build: Fusion refuses to insert them until the script ends (2026-12-15 run)


def reset():
    _cache.clear()
    _created.clear()


def created(name):
    """True if derived_file() saved the design `name` during this build."""
    return name in _created


def file_name(maker, pn):
    return '%s %s' % (maker, pn)


# Klauke R-series tubular ring lugs: the maker STEP frame (revA/Parts/klauke/klauke_<pn>.stp, read 2026-12-15). Barrel axis = x,
# mouth at x 0, palm toward -x, hole centre at x -l (axis y, z 0), flat palm face at y -yb, palm thickness t (to y -yb + t).
# l and c1 (hole centre to palm end) equal Klauke's data sheet "Tubular cable lugs, Cu, standard type": 1R6 l 21 / c1 6.5,
# 2R5 22 / 6.5, 3R5 26 / 5.5, 6R8 37 / 10 (the STEP lengths 27.5 / 28.5 / 31.5 / 47 = l + c1). Units mm.
KLAUKE = {'1R6': dict(l=21.0, c1=6.5, yb=4.25, t=1.8, d4=6.5),
          '2R5': dict(l=22.0, c1=6.5, yb=4.5, t=1.8, d4=7.0),
          '3R5': dict(l=26.0, c1=5.5, yb=5.25, t=2.8, d4=8.5),
          '2R8': dict(l=25.0, c1=10.0, yb=4.5, t=1.3, d4=7.0),     # K7 a (NEG bar GND stud); read in Fusion on the work PC 2026-12-15
          '6R8': dict(l=37.0, c1=10.0, yb=8.0, t=3.8, d4=14.0)}

# TE PIDG ring tongues: TE's STEP frame (measured in Fusion 2026-12-15, models folder te/<pn>/). Flat tongue face on y 0, tongue to y +t,
# hole on axis y at (0, 0, zh), wire barrel toward -z, its axis at y ax (on the tongue's +y side). Units mm.
TE_RING = {'53941-1': dict(zh=-3.96, t=0.77, ax=2.03, ring=7.92, hole=4.34, L=20.65),   # 16-14 AWG, #8 / M4; 2 bodies (tongue + sleeve)
           '320554': dict(zh=-3.57, t=0.77, ax=1.73, ring=7.14, hole=4.34, L=20.24),    # 22-16 AWG, #8 / M4
           '320572': dict(zh=0.0, t=0.77, ax=1.73, ring=11.91, hole=8.33, L=27.39),     # 22-16 AWG, 5/16 / M8
           '36161': dict(zh=0.0, t=0.98, ax=2.71, ring=9.53, hole=5.0, L=27.51)}        # 12-10 AWG, #10 / 5 mm stud


def find_step(dirs, maker, pn):
    """The maker STEP of pn: <dir>/<maker>/<pn>/*.stp|*.step in the first dir that has one (not a *_fusion.step re-export).
    Files filed before the per-pn layout (the Klauke lugs) sit at <dir>/revA/Parts/<maker>/<maker>_<pn>.stp: found there too."""
    for d in dirs:
        p = os.path.join(d, maker, pn)
        if os.path.isdir(p):
            st = sorted(f for f in os.listdir(p) if f.lower().endswith(('.stp', '.step')) and not f.lower().endswith('_fusion.step'))
            if st:
                return os.path.join(p, st[0])
        for ext in ('.stp', '.step'):
            f = os.path.join(d, 'revA', 'Parts', maker, '%s_%s%s' % (maker, pn, ext))
            if os.path.isfile(f):
                return f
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


def derived_file(app, folder, name, bodies, material=None, appearance=None, note='', pn='', description='', timeout=300.0):
    """The Parts design called name, made the first time from bodies (temporary BReps, cm) that the build derived from a maker
    STEP (e.g. a TE terminal as crimped on one gauge, B4 a): a new direct design with the bodies, material and appearance (library
    objects), saved into folder and closed; the active document is restored. None if it could not be saved. pn / description go
    on the design's root component (rule 27: the parts list reads them)."""
    if name in _cache:
        return _cache[name]
    for i in range(folder.dataFiles.count):
        f = folder.dataFiles.item(i)
        if f.name == name:
            _cache[name] = f
            return f
    prev = app.activeDocument
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
        des.designType = adsk.fusion.DesignTypes.DirectDesignType
        root = des.rootComponent
        for b in bodies:
            nb = root.bRepBodies.add(b)
            nb.name = name
            if appearance is not None:
                nb.appearance = appearance
        if material is not None:
            root.material = material
        if pn:
            root.partNumber = pn
        if description:
            root.description = description
        if not doc.saveAs(name, folder, note, ''):
            return None
        t0 = time.time()
        while doc.dataFile is None and time.time() - t0 < timeout:
            adsk.doEvents()
            time.sleep(0.5)
        _cache[name] = doc.dataFile
        _created.add(name)
        return doc.dataFile
    finally:
        doc.close(False)
        if prev is not None:
            prev.activate()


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
