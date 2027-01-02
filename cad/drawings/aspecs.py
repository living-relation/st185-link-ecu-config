import numpy as np
from build123d import *
from asm import load_children
import hw
SRC='C:\\\\projects\\\\active\\\\st185-link-ecu-config\\\\cad'
import os
B_REV=os.environ.get('DWG_REV')=='B'
CAD=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))      # the repo cad/ folder (rev logs, R152)
REV7=os.path.join(CAD,'fusebox','rev7')
def vrc():
    ch=load_children('src/st185_vrc_1015/VRC_assembly.step')
    g=lambda k:[s for n,v in ch.items() if n.startswith(k) for s in v]
    lid=[hw.csk_screw(sx*42.5,sy*22.5,45,3,12,6.9) for sx in(-1,1) for sy in(-1,1)]
    tab=[hw.pan_screw(sx*28,sy*31.5,6,6,30,12,4.6) for sx in(-1,1) for sy in(-1,1)]
    hb=g('VRC_board_holder'); hz=Compound(hb).bounding_box().max.Z
    # holder v2 (R126 / R131): 2 x M6 x 14 into the floor bosses at (23.2, 9.5) / (-18.2, -9.5) - measured from VRC_part_VRC-Body.step (2026-10-18)
    hsc=[hw.csk_screw(x,y,hz,6,14,12) for x,y in ((20.7,9.5),(-20.7,-9.5))]
    items=[
     dict(item=1,qty=1,pn='ST185-VRC-101',desc='VRC ENCLOSURE BODY',mat='PA12, 3D PRINTED',shapes=g('VRC-Body')),
     dict(item=2,qty=1,pn='ST185-VRC-102',desc='VRC ENCLOSURE LID',mat='PA12, 3D PRINTED',shapes=g('VRC-Lid')),
     dict(item=3,qty=1,pn='ST185-VRC-103',desc='BOARD HOLDER',mat='PA12, 3D PRINTED (SLS/MJF)',shapes=hb),
     dict(item=4,qty=1,pn='OpenLogicEFI NCV1124 RevB3',desc='DUAL VR CONDITIONER MODULE',mat='PURCHASED',shapes=g('OpenLogicEFI')),
     dict(item=5,qty=2,pn='CNLINKO LP-16-C05SX-02-101',desc='LP-16 MALE PANEL SOCKET, REAR NUT (IN + OUT)',mat='PURCHASED',shapes=g('LP16-IN')+g('LP16-OUT')),
     dict(item=6,qty=1,pn='PARKER N0674-70 2-039',desc='O-RING AS568-039 (69.57 ID x 1.78), LID FACE SEAL',mat='NBR 70',shapes=g('ORING')),
     dict(item=7,qty=4,pn='ACCU SSK-M3-12-A2',desc='LID SCREW, ISO 10642 M3 x 12 CSK',mat='A2 STAINLESS',shapes=lid),
     dict(item=8,qty=2,pn='LEMU 2990806014',desc='HOLDER SCREW ISO 10642 M6 x 14, CSK TX30',mat='A2 STAINLESS',shapes=hsc),
     dict(item=10,qty=4,pn='SPIROL 150419',desc='M3 HEAT-SET INSERT, SERIES 19, IN THE CORNER BORES',mat='BRASS',shapes=g('SPIROL'),no_balloon=True),
    ]
    if not B_REV:
        items.append(dict(item=9,qty=4,pn='ESSENTRA 50M060100P030',desc='TAB SCREW M6 x 1.0 x 30 PAN HEAD (BOX MOUNTS ON NYLON)',mat='NYLON 6/6',shapes=tab))
    stages=[[
      dict(no=1,title='BOARD + HOLDER INTO BODY',base=[1],move=[(3,(0,0,30)),(4,(0,0,42)),(8,(0,0,58)),(10,(0,0,70))]),
      dict(no=2,title='LP-16 SOCKETS INTO END WALLS',base=[1,3,4],move=[(5,(0,0,0))],xmove=True),
      dict(no=3,title='O-RING, LID, LID SCREWS',base=[1,3,4,5],move=[(6,(0,0,18)),(2,(0,0,34)),(7,(0,0,52))]),
    ]]
    if not B_REV: stages[0].append(dict(no=4,title='MOUNT TO BRACKET (TAB SCREWS)',base=[1,2,3,4,5,6,7],move=[(9,(0,0,28))]))
    else: stages[0][2]['ctx']=True
    # stage 2: IN moves +X, OUT -X : split item 5 shapes by side
    s5=items[4]['shapes']
    stages[0][1]['move']=[]
    stages[0][1]['custom']=[(5,s,(40 if s.center().X>0 else -40,0,0)) for s in s5]
    return dict(context=tab if B_REV else [],open_hide=[2,6,7],title='VRC ENCLOSURE - ASSEMBLY',pn='ST185-VRC-100',items=items,stage_sheets=stages,
      source=SRC+'\\\\enclosures\\\\vrc\\\\VRC_assembly.step',revlog=os.path.join(CAD,'enclosures','vrc','ST185-VRC-100.REVLOG.md'),
      notes=['QTY 2 ASSEMBLIES PER CAR (FRONT + REAR).','LID CLOSES ON THE PRINTED RIM.','NO TORQUE, THREADLOCKER, OR SEALANT CALLOUT ON THIS DRAWING.'])
ASM={'vrc':vrc}

def csb3():
    ch=load_children('src/st185_csb3_1015/CSB3_assembly.step')
    g=lambda k:[s for n,v in ch.items() if n.startswith(k) for s in v]
    lid=[hw.csk_screw(sx*32.5,sy*32.5,56,3,12,6.9) for sx in(-1,1) for sy in(-1,1)]
    # the 4 nylon M6 tab screws are not part of the assembly (Dan, markup 2026-10-18: he may not use them; R197)
    items=[
     dict(item=1,qty=1,pn='ST185-CSB3-101',desc='CSB3 ENCLOSURE BODY',mat='PA12, 3D PRINTED',shapes=g('CSB3-Body')),
     dict(item=2,qty=1,pn='ST185-CSB3-102',desc='CSB3 ENCLOSURE LID',mat='PA12, 3D PRINTED',shapes=g('CSB3-Lid')),
     dict(item=3,qty=1,pn='ECUMASTER CSB3',desc='CAN SWITCH BOARD (CUSTOMER SUPPLIED)',mat='PURCHASED',shapes=g('ECUMaster')),
     dict(item=4,qty=1,pn='TE HD34-24-33PE',desc='HD30 FLANGE RECEPTACLE 33P',mat='PURCHASED',shapes=g('HD34')),
     dict(item=5,qty=1,pn='TE 112263-90',desc='PANEL NUT SIZE 24 (FOR ITEM 4)',mat='PURCHASED'),
     dict(item=6,qty=1,pn='TE 112264-ZZ',desc='LOCKWASHER SIZE 24 (FOR ITEM 4)',mat='PURCHASED'),
     dict(item=7,qty=26,pn='TE 0460-202-2031',desc='SIZE 20 SOLID PIN (IN ITEM 4)',mat='PURCHASED'),
     dict(item=8,qty=2,pn='CAT. 8847 L=10',desc='PCB SUPPORT, NYLON LOCK-IN, L 10 (R133)',mat='NYLON',shapes=g('Lock-in')),
     dict(item=9,qty=2,pn='ACCU SSF-M8-6-A2',desc='FLOOR SET SCREW, ISO 4026 M8 x 6 FLAT POINT',mat='A2 STAINLESS',shapes=g('Set_screws')),
     dict(item=10,qty=1,pn='PARKER N0674-70 2-039',desc='O-RING AS568-039, LID FACE SEAL',mat='NBR 70',shapes=g('ORING')),
     dict(item=11,qty=4,pn='ACCU SSK-M3-12-A2',desc='LID SCREW, ISO 10642 M3 x 12 CSK',mat='A2 STAINLESS',shapes=lid),
     dict(item=15,qty=4,pn='SPIROL 150419',desc='M3 HEAT-SET INSERT, SERIES 19, IN THE CORNER BORES',mat='BRASS',shapes=g('SPIROL'),no_balloon=True),
     dict(item=12,qty=1,pn='TE HD36-24-33SE',desc='HD30 PLUG 33S (HARNESS SIDE)',mat='PURCHASED'),
     dict(item=13,qty=26,pn='TE 0462-201-2031',desc='SIZE 20 SOLID SOCKET (IN ITEM 12)',mat='PURCHASED'),
     dict(item=14,qty=7,pn='TE 0413-204-2005',desc='SIZE 20 SEALING PLUG, UNUSED CAVITIES',mat='PURCHASED'),
    ]
    stages=[[
      dict(no=1,title='SET SCREWS FROM BELOW, LOCK-IN SUPPORTS, CSB3 BOARD',base=[1],move=[(9,(0,0,-22)),(8,(0,0,22)),(3,(0,0,40)),(15,(0,0,70))]),
      dict(no=2,title='HD34 RECEPTACLE INTO LID',base=[2],move=[(4,(0,0,55))],note='SECURE WITH PANEL NUT (5) + LOCKWASHER (6) FROM UNDERSIDE (NOT SHOWN)'),
      dict(no=3,title='O-RING, LID, LID SCREWS',base=[1,3,8,9],move=[(10,(0,0,22)),(2,(0,0,45)),(4,(0,0,45)),(11,(0,0,75))]),
    ]]
    return dict(open_hide=[2,4,10,11],title='CSB3 ENCLOSURE - ASSEMBLY',pn='ST185-CSB3-100',items=items,stage_sheets=stages,
      source=SRC+'\\\\enclosures\\\\csb3\\\\CSB3_assembly.step',revlog=os.path.join(CAD,'enclosures','csb3','ST185-CSB3-100.REVLOG.md'),
      notes=['ITEMS MARKED (NOT SHOWN) ARE NOT IN THE 3D MODEL.','LID CLOSES ON THE PRINTED RIM. THE M8 SET SCREWS ARE NOT A WATER SEAL.','NO TORQUE, THREADLOCKER, OR SEALANT CALLOUT ON THIS DRAWING.','26 PINS IN THE HD34 ON THE BOX. SOCKETS ON THE HARNESS. SEALING PLUGS IN CAVITIES 27-33.'])

def busbar():
    ch=load_children('src/st185_busbar_1015/B_rev3_ASSEMBLY.step')
    g=lambda k:[s for n,v in ch.items() if n.startswith(k) for s in v]
    items=[
     dict(item=1,qty=1,pn='ST185-BUS-105',desc='BUSBAR BODY',mat='ASA, 3D PRINTED',shapes=g('Body_printed')),
     dict(item=2,qty=1,pn='ST185-BUS-106',desc='BUSBAR COVER',mat='ASA, 3D PRINTED',shapes=g('Cover_printed')),
     dict(item=3,qty=1,pn='ST185-BUS-101',desc='POSITIVE BAR',mat='6061-T6 AL, MACHINED',shapes=g('Bar_POS')),
     dict(item=4,qty=1,pn='ST185-BUS-102',desc='NEGATIVE BAR',mat='6061-T6 AL, MACHINED',shapes=g('Bar_NEG')),
     dict(item=5,qty=1,pn='ST185-BUS-103',desc='UNIVERSAL BAR',mat='6061-T6 AL, MACHINED',shapes=g('Bar_UNI')),
     dict(item=6,qty=1,pn='ST185-BUS-104',desc='LINK STRAP 6 x 20, 50 PITCH',mat='6061-T6 AL, MACHINED',shapes=g('LinkStrap')),
     dict(item=7,qty=1,pn='ST185-BUS-107',desc='NOTCH PLUG, POS',mat='ASA, 3D PRINTED',shapes=g('NotchPlug_P')),
     dict(item=8,qty=1,pn='ST185-BUS-108',desc='NOTCH PLUG, NEG',mat='ASA, 3D PRINTED',shapes=g('NotchPlug_N')),
     dict(item=9,qty=10,pn='ISO 4017 M8 x 25',desc='HEX BOLT (LUG STUD)',mat='A2-70 STAINLESS',shapes=g('Bolt_ISO4017_M8x25')),
     dict(item=10,qty=3,pn='ISO 4017 M8 x 30',desc='HEX BOLT (LINK / UNI STUD)',mat='A2-70 STAINLESS',shapes=g('Bolt_ISO4017_M8x30')),
     dict(item=11,qty=16,pn='ISO 4029 M8 x 12',desc='SET SCREW, CUP POINT (CABLE CLAMP)',mat='A2 STAINLESS',shapes=g('SetScrew')),
     dict(item=12,qty=10,pn='ISO 7380 M4 x 10',desc='BUTTON HEAD SCREW (BAR HOLD-DOWN)',mat='A2 STAINLESS',shapes=g('BarScrew')),
     dict(item=13,qty=10,pn='M4 x 8.1 HEAT-SET',desc='HEAT-SET INSERT M4, 8.1 LONG',mat='BRASS',shapes=g('HeatSetInsert')),
     dict(item=14,qty=4,pn='ISO 7380 M6 x 16',desc='MOUNT SCREW (REFERENCE, TO VEHICLE)',mat='A2 STAINLESS',shapes=g('REF_MountScrew')),
    ]
    stages=[[
      dict(no=1,title='HEAT-SET INSERTS INTO BODY',base=[1],move=[(13,(0,0,25))]),
      dict(no=2,title='STUD BOLTS, BARS, LINK STRAP, HOLD-DOWN SCREWS',base=[1,13],move=[(9,(0,0,40)),(10,(0,0,40)),(3,(0,0,40)),(4,(0,0,40)),(5,(0,0,40)),(6,(0,0,58)),(12,(0,0,80))]),
      dict(no=3,title='CABLE SET SCREWS + NOTCH PLUGS',base=[1,3,4,5,6,9,10,12,13],move=[(11,(0,0,30)),(7,(0,0,40)),(8,(0,0,40))]),
      dict(no=4,title='COVER + MOUNTING',base=[1,3,4,5,6,7,8,9,10,11,12,13],move=[(2,(0,0,50)),(14,(0,0,-30))]),
    ]]
    return dict(open_hide=[2],open_label='TRIMETRIC - COVER REMOVED',title='BUSBAR B REV3 - ASSEMBLY',pn='ST185-BUS-100',items=items,stage_sheets=stages,
      source=SRC+'\\\\busbar\\\\design-B-rev3\\\\B_rev3_ASSEMBLY.step',
      notes=['LUG STUDS: M8 LUGS (KLAUKE 4R8 / 2R8) PER B_rev3_report.json, NOT IN THIS BOM.','MOUNT SCREWS (14) SHOWN FOR REFERENCE; LENGTH TO SUIT VEHICLE.'])

def drb():
    ch=load_children('src/st185_drb102_1015/DRB102-firewall-plate-assembly.step')
    g=lambda k:[s for n,v in ch.items() if n.startswith(k) for s in v]
    items=[
     dict(item=1,qty=1,pn='ST185-DRB-101',desc='DRB102 FIREWALL PLATE',mat='6061-T6 AL, MACHINED',shapes=g('plate_6061')),
     dict(item=2,qty=1,pn='TE DRB12-102PAE-L018',desc='DEUTSCH DRB RECEPTACLE, 102 WAY, CABIN SIDE',mat='PURCHASED',shapes=g('TE_DRB12')),
     dict(item=3,qty=1,pn='TE DRBF-1A',desc='DRB INTERFACE FLANGE',mat='PURCHASED',shapes=g('TE_DRBF')),
     dict(item=4,qty=1,pn='TE DRB16-102SAE-L018',desc='DEUTSCH DRB PLUG, 102 WAY, ENGINE HARNESS',mat='PURCHASED',shapes=g('TE_DRB16')),
     dict(item=5,qty=4,pn='#10-14 PLASTITE 48',desc='FLANGE SCREW, PAN HEAD, THREAD-FORMING (HEADS SHOWN)',mat='PURCHASED',shapes=g('te_screw_heads')),
     dict(item=6,qty=1,pn='AS568-261',desc='O-RING, FIREWALL FACE SEAL (0.139 CORD)',mat='NBR 70',shapes=g('oring')),
    ]
    stages=[[
      dict(no=1,title='O-RING INTO FIREWALL-FACE GROOVE',base=[1],move=[(6,(0,0,-30))]),
      dict(no=2,title='RECEPTACLE + FLANGE FROM FIREWALL SIDE, SCREWS FROM ENGINE SIDE',base=[1,6],move=[(3,(0,0,-60)),(2,(0,0,-60)),(5,(0,0,40))]),
      dict(no=3,title='PLUG FROM ENGINE SIDE',base=[1,2,3,5,6],move=[(4,(0,0,60))]),
    ]]
    return dict(title='DRB102 FIREWALL PLATE - ASSEMBLY',pn='ST185-DRB-100',items=items,stage_sheets=stages,
      source=SRC+'\\\\drb102-plate\\\\DRB102-firewall-plate-assembly.step',iso='iso2',revlog=os.path.join(CAD,'drb102-plate','ST185-DRB-100.REVLOG.md'),
      notes=['PLATE FASTENS TO THE FIREWALL WITH 10X M5 SCREWS INTO THE TAPPED HOLES (SCREWS NOT IN SOURCE BOM).','FIREWALL (1 mm REFERENCE) AND SOCKET KEEP-OUT NOT SHOWN.','CONNECTOR BODIES ARE ENVELOPE MODELS.'])
ASM.update(csb3=csb3,busbar=busbar,drb=drb)

import csv, json, re
def _short(t,n=46):
    t=re.sub(r'\s+',' ',t).strip()
    if len(t)<=n: return t.upper()
    i=max((m.start() for m in re.finditer(r' \(|, | - |: ',t) if 18<=m.start()<=n),default=-1)   # the longest whole part that fits
    if i>0: return t[:i].upper()
    return (t[:n-1]+'…').upper()
def _sr_desc(d):
    """An SR Fasteners part's drawing text from its catalog description: the type and the size ('Hex Head Bolt, Fully Threaded, M5 x 0.8,
    18-8 Stainless Steel' -> 'HEX HEAD BOLT M5 X 0.8'); its length is in the part number."""
    ps=[p.strip() for p in d.split(',')]
    return (ps[0]+' '+next((p for p in ps[1:] if re.match(r'M\d',p)),'')).strip().upper()
def _mat(r):
    g=r['group']; pn=r['part_number']; d=(r['item']+' '+r['description']).lower(); m=(r.get('material') or '').lower()
    w=lambda *ks: any(re.search(r'\b%s\b'%re.escape(k),d) for k in ks)      # whole words: "plug" is not a "lug", "130 A, 2" is not "A2"
    if g=='Assemblies': return 'ASSEMBLY'
    if g=='Printed': return 'PA12, 3D PRINTED'
    if g=='Copper': return 'C110 Cu, TINNED'
    if pn.startswith('FHS-'): return '400-SERIES STAINLESS'     # PEM FHS flush-head stud (pemnet.com FHS-M5-10, Bulletin FH)
    if '18-8' in d: return '18-8 STAINLESS'
    if '254 smo' in d: return '254 SMO STAINLESS'
    if 'zinc' in m or w('zinc-plated'): return 'STEEL, ZINC'
    if 'brass' in m or w('brass') and g=='Fasteners': return 'BRASS'
    if g in ('Fuses','Relays','Terminals','Box wiring'): return 'PURCHASED'
    if w('lug'): return 'Cu, TINNED'
    return 'PURCHASED'
_FB=None
def fb_children():
    global _FB
    if _FB is None: _FB=load_children('src/st185_fusebox_rev8/ST185_fusebox_rev8_assembly.step')   # rev 8 (Dan A15 b)
    return _FB
PREFIX={'POWER':'Power_','LOGIC':'Logic_','BATTRELAY':'BattRelay_'}
_BOM=None
def model_bom():
    """The model BOM of the build report (G8 a): which root components of the model hold each (box, part number).
    The parts lists are written from the same rows (cad/fusebox/src/parts_lists.py), so every list line finds its model bodies here."""
    global _BOM
    if _BOM is None:
        _BOM={}
        for r in bom_rows():
            if r['kind']!='sr' and not r.get('parent'): _BOM.setdefault((r['box'],r['part_number']),[]).append(r['component'])
    return _BOM
def bom_rows():
    return json.load(open(os.path.join(CAD,'fusebox','rev8','fusebox_report.json'),encoding='utf-8'))['bom']
def in_subassy():
    """(box, part number) -> qty of it that sits inside a subassembly (the C-strap FB-119, Dan 2026-12-16): the box drawing shows
    the subassembly as one item, so these parts list lines are its parts, not items of the box."""
    out={}
    for r in bom_rows():
        if r.get('parent'): out[(r['box'],r['part_number'])]=out.get((r['box'],r['part_number']),0)+r['qty']
    return out
def _label(ch,name):
    """Solids of a component in the assembly STEP: its label, or its instances' labels (a subassembly placed 14 times)."""
    return [s for n,v in ch.items() if n==name or (n.startswith(name) and n[len(name):][:1] in (':',' ','(')) for s in v]
def _box_of(box,shapes):
    """SR Fasteners parts are root occurrences named after their part number in every box: keep the ones over this box's base."""
    ch=fb_children(); bb=Compound(ch[PREFIX[box]+'Base_PA12_printed']).bounding_box(); m=15.0
    def inside(s):
        c=s.center(); return bb.min.X-m<=c.X<=bb.max.X+m and bb.min.Y-m<=c.Y<=bb.max.Y+m
    return [s for s in shapes if inside(s)]
def fusebox(box):
    ch=fb_children()
    g=lambda *ks:[s for n,v in ch.items() if any(n.startswith(k) for k in ks) for s in v]
    rows=list(csv.DictReader(open(f'src/csv/fusebox-parts-{box.lower()}.csv',encoding='utf-8-sig')))
    M=MAP[box]; B=model_bom(); SUB=in_subassy()
    items=[];n=0
    for r in rows:
        pn=r['part_number']; q=int(float(r.get('qty') or r.get('qty_need') or 0))   # G8 a lists: qty (older lists: qty_need)
        q-=SUB.get((box,pn),0)            # its parts inside a subassembly are drawn on the subassembly's drawing
        if q<=0: continue
        if pn=='ST185-FB-116':           # one model body holds both strips (FB-115 BUS1 + FB-116 BUS2): one item
            continue
        n+=1
        unit=(r.get('unit') or 'ea').lower()
        it=dict(item=n,qty=q,pn=pn[:30],desc=_short(r['item'])+'' if unit=='ea' else _short(r['item'],34)+' (%d %s)'%(q,unit.upper()),mat=_mat(r))
        if unit!='ea': it['qty']=1
        labels,pn_,desc_=M.get(pn,(None,None,None))
        if labels is None and r['group']=='Fasteners' and (box,pn) not in B:
            labels=[re.sub(r'[ .]','_',pn)]           # an SR part: the STEP names it by its part number (. and space -> _)
            sh=_box_of(box,g(*labels))
            if sh: it['desc']=_sr_desc(r['description'])
        elif labels is None:             # the model BOM's components, by exact name (a '<name>_spare' fit-check body is not the part)
            sh=[s for c in B.get((box,pn),[]) for s in _label(ch,c)]
        else:
            sh=g(*labels)
        if sh: it['shapes']=sh
        if pn=='ST185-FB-115': it['qty']=2
        if pn_: it['pn']=pn_
        if desc_: it['desc']=desc_
        # handbuilt-cad DRAWING-RULES 104: only the Fasteners rows are fasteners (a fuse's 'bolt-down' and a lug's 'stud' size are
        # words, not hardware); the bought ones SR Fasteners does not offer are maker parts, with the maker's number in MFR P/N
        it['fastener']=r['group']=='Fasteners'
        if pn in MAKER_FASTENERS: it.update(fastener_source='maker',mfr=pn)
        # the ring lugs (Klauke) and compression limiters (EFC) are bought by the maker's number; their material words do not say so, and the
        # template counts a row that is neither bought nor given a process as a part made here (DRAWING-RULES 58e, 102)
        if r['group'] in BOUGHT_GROUPS and it['mat']!='PURCHASED': it['mfr']=pn
        items.append(it)
    return items
BOUGHT_GROUPS=('Lugs','Mounting')
MAKER_FASTENERS=('94459A140','NL5ss-254')      # McMaster M3 heat-set insert, Nord-Lock M5 washer pair
# Rev 8 parts lists from the model BOM (G8 a, Dan 2026-12-15; cad/fusebox/rev8/fusebox-parts-*.csv). Each list line finds its model bodies
# by part number: printed, copper and bought parts through the build report's model BOM (component names), SR Fasteners parts by their
# part number (one root occurrence each, kept to the box they sit in). MAP holds only the exceptions: (labels, drawing pn, drawing desc).
# Parts-list rows with no model body (box wires, sleeves, the McMaster insert until its STEP is in, coil plug contacts) are not shown.
INSERT='M3 HEAT-SET INSERT, COVER BOSS'     # McMaster 94459A140: no model body until its STEP is in (TASK step 3)
MAP={
 'POWER':{'94459A140':(None,None,INSERT)},
 'LOGIC':{'94459A140':(None,None,INSERT),'ST185-FB-115':(None,'ST185-FB-115/-116','LOGIC BUS STRIPS BUS1 + BUS2'),'M22759/16-14-2':(['Logic_Wire_jumper'],None,None)},
 'BATTRELAY':{'94459A140':(None,None,INSERT)},
}
def _stages(items,plan):
    num=lambda key:[it['item'] for it in items if key.lower() in (it['desc']+'|'+it['pn']).lower() and it.get('shapes')]
    out=[];placed=[]
    for no,(title,moves) in enumerate(plan,1):
        mv=[]
        for key,vec in moves:
            for i in num(key):
                if i not in [m for m,_ in mv]: mv.append((i,vec))
        out.append(dict(no=no,title=title,base=list(placed),move=mv))
        placed+= [i for i,_ in mv]
    return out
TERM_NOTES=['TERMINALS GO UP FROM UNDER THE DECK, CONTACT BOX FIRST, UNTIL THE LANCE CLICKS; PULL THE WIRE BACK LIGHTLY TO CHECK (TE 114-2025 3.6, 114-20021 3.7).',
            'DO NOT TIE THE HARNESS CLOSER THAN 38 mm TO THE DECK UNDERSIDE, AND DO NOT DRESS WIRES SHARPLY TO ONE SIDE (TE 114-20021 3.7 C).']
def fb_power():
    items=fusebox('POWER')
    ch=fb_children(); n=max(i['item'] for i in items)
    # N37 (2026-10-19): the M5 x 10 row of the parts list is the ear bolt now (the lug end is an FHS stud with a Keps nut)
    plan=[('LIMITERS; BAR STUDS UP FROM BELOW',[('10S00056',(0,0,-25)),('HHB-M5-0.8 x 16',(0,0,-30)),('HHB-M8-1.25 x 25',(0,0,-30))]),
          ('BARS; C-STRAP ASSEMBLIES STRAIGHT DOWN (NOTE 4)',[('ST185-FB-113',(0,0,40)),('ST185-FB-114',(0,0,40)),('ST185-FB-119',(0,0,45))]),
          ('TERMINALS, LUGS UNDER THE STRAPS',[('280756',(0,0,-30)),('42281',(0,0,-30)),('2R5',(0,0,-40)),('3R5',(0,0,-40)),('36161',(0,0,-40))]),
          ('FUSES, EAR SCREWS ON NORD-LOCK PAIRS, NUTS, LUGS, RELAYS',[('AMI-',(0,0,40)),('NL5ss',(0,0,50)),('HHB-M5-0.8 x 12',(0,0,60)),('NSF-M5',(0,0,60)),
            ('6R8',(0,0,45)),('2R8',(0,0,45)),('NSF-M8',(0,0,60)),('WSL-M8',(0,0,55)),('NHX-M8',(0,0,65)),('RELAY',(0,0,50))]),
          ('BELLY PAN + COVER',[('ST185-FB-102',(0,0,-50)),('ST185-FB-103',(0,0,70)),('SSH-M3',(0,0,125))])]
    st=_stages(items,plan)
    base=[it['item'] for it in items if it['pn']=='ST185-FB-101']
    for s in st: s['base']=base+s['base']
    return dict(title='POWER FUSE BOX - ASSEMBLY',pn='ST185-FB-100P',items=items,stage_sheets=[st],bom_h=1.6,bom_cols=(8,8,40,70,20,30),     # item, qty, part number, description, MFR P/N, material
      source=SRC+FB+'ST185_fusebox_rev8_assembly.step',open_hide=[i['item'] for i in items if i['pn'] in ('ST185-FB-103',)],open_label='TRIMETRIC - COVER REMOVED',
      revlog=os.path.join(REV7,'ST185-FB-100P.REVLOG.md'),
      notes=['OVERALL DIMENSIONS ONLY (REFERENCE). ITEMS MARKED (NOT SHOWN) ARE NOT MODELED; WIRES/HARNESS OMITTED FOR CLARITY.',
             'NEG BAR STUDS: HEX NUT ON A SPLIT LOCK WASHER (K8 A).',
             'M5 BOLTS AND NUTS 4 N·m MAX (AMI SHEET). C-STRAP: BUILT BEFORE INSTALL AS ST185-FB-119.',
             'C-STRAPS GO STRAIGHT DOWN INTO THEIR WELLS: THE LIPS PUSH THE SNAP HOOKS OUT (40 DEG LEAD-IN) AND THE HOOKS SNAP BACK OVER THE LIP ENDS (R181).']+TERM_NOTES)
def fb_logic():
    items=fusebox('LOGIC')
    plan=[('LIMITERS; STRIPS SLID IN FROM THE REAR',[('10S00056',(0,0,-25)),('ST185-FB-115',(0,60,0)),('S-M4-2ZI',(0,60,0)),('SS-M5-2ZI',(0,60,0))]),
          ('TERMINALS UP INTO THE CAVITIES',[('280919',(0,0,-30)),('42281',(0,0,-30)),('968849',(0,0,-30)),('968851',(0,0,-30))]),
          ('FEED LUGS (NOTE 3) + JUMPERS',[('2R5',(0,0,-35)),('HHB-M5-0.8 x 10',(0,0,-45)),('320554',(0,0,-30)),('53941',(0,0,-30)),('M22759',(0,0,-30)),
            ('WSL-M4',(0,0,-40)),('HHB-M4',(0,0,-50))]),
          ('FUSES + RELAYS',[('ATM',(0,0,45)),('RELAY',(0,0,55))]),
          ('BELLY PAN + COVER',[('ST185-FB-106',(0,0,-50)),('ST185-FB-107',(0,0,70)),('SSH-M3',(0,0,125))])]
    st=_stages(items,plan); base=[it['item'] for it in items if it['pn']=='ST185-FB-105']
    for s in st: s['base']=base+s['base']
    return dict(title='LOGIC FUSE BOX - ASSEMBLY',pn='ST185-FB-100L',items=items,stage_sheets=[st],bom_h=1.4,bom_cols=(8,8,36,74,18,28),   # 46 rows: 1.6 ran into the title block at row 42
      source=SRC+FB+'ST185_fusebox_rev8_assembly.step',open_hide=[i['item'] for i in items if i['pn'] in ('ST185-FB-107',)],open_label='TRIMETRIC - COVER REMOVED',
      revlog=os.path.join(REV7,'ST185-FB-100L.REVLOG.md'),
      notes=['OVERALL DIMENSIONS ONLY (REFERENCE). ITEMS MARKED (NOT SHOWN) ARE NOT MODELED; WIRES/HARNESS OMITTED FOR CLARITY.',
             'THE JUMPER WIRE BODIES ARE BALLOONED ON THE 14 AWG ITEM (ONE MODEL BODY FOR ALL JUMPERS).',
             'THE M5 x 10 FEED BOLT TIP RUNS 1.7 INTO THE SPINE: IT IS THE LENGTHWISE LOCK OF EACH STRIP - USE x 10, NOT SHORTER.']+TERM_NOTES)
def fb_br():
    items=fusebox('BATTRELAY')
    plan=[('LIMITERS, FLANGE BOLTS, HCR150 RELAY',[('10S0005',(0,0,-25)),('HHB-M6',(0,0,-30)),('1416010',(0,0,50))]),
          ('BAR, PAD, FUSE, STUDS, NUTS, LUGS',[('ST185-FB-111',(0,0,40)),('ST185-FB-112',(0,0,40)),('HHB-M5',(0,0,-25)),('AMI-40',(0,0,55)),('NHX-',(0,0,70)),
            ('1R6',(0,0,85)),('2R5',(0,0,85)),('282080',(0,-30,0))]),
          ('COVER',[('ST185-FB-109',(0,0,70)),('SSH-M3',(0,0,125))])]
    st=_stages(items,plan); base=[it['item'] for it in items if it['pn']=='ST185-FB-108']
    for s in st: s['base']=base+s['base']
    return dict(title='BATT RELAY BOX - ASSEMBLY',pn='ST185-FB-100B',items=items,stage_sheets=[st],bom_h=1.9,bom_cols=(8,8,44,70,18,30),     # 44: the longest SR part number on one line
      revlog=os.path.join(REV7,'ST185-FB-100B.REVLOG.md'),
      source=SRC+FB+'ST185_fusebox_rev8_assembly.step',open_hide=[i['item'] for i in items if i['pn'] in ('ST185-FB-109',)],open_label='TRIMETRIC - COVER REMOVED',
      notes=['OVERALL DIMENSIONS ONLY (REFERENCE). ITEMS MARKED (NOT SHOWN) ARE NOT MODELED; WIRES OMITTED FOR CLARITY.',
             'THE COIL PLUG IS A STAND-IN BODY; ITS CONTACTS AND SEALS ARE NOT SHOWN.',
             'BAR AND PAD: PUSH DOWN PAST THE STANDING SNAP HOOKS (R157); BOTH ARE THEN BOLTED.'])
FB='\\\\fusebox\\\\rev8\\\\'
ASM.update(fb_power=fb_power,fb_logic=fb_logic,fb_br=fb_br)

def fuel_hanger():
    """ST185-FH-100 fuel hanger assembly (option B holder, approved B9, Dan 2026-10-17). Parts from cad/fuel-hanger
    (fuel_hanger.py + build_holder.py), copied into src/st185_fuelhanger_1017 by run_1017.sh. Rev log: ST185-FH-100.REVLOG.md."""
    J='src/st185_fuelhanger_1017/'
    one=lambda f:list(import_step(J+f).solids())
    sc=one('ref_screws_M4.step'); zc=sorted(s.center().Z for s in sc); zmid=(zc[0]+zc[-1])/2
    sad_sc=[s for s in sc if s.center().Z<zmid]; foot_sc=[s for s in sc if s.center().Z>=zmid]
    FHD=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fuel-hanger')
    items=[
     dict(item=1,qty=1,pn='ST185-FH-101',desc='FUEL HANGER - FLANGE (INTEGRAL LUG)',mat='6061-T6 AL, MACHINED',shapes=one('fuel-hanger-flange.step')),
     dict(item=2,qty=1,pn='ST185-FH-103',desc='FUEL HANGER - STRUT',mat='6061-T6 AL, MACHINED',shapes=one('fuel-hanger-strut.step')),
     dict(item=3,qty=1,pn='ST185-FH-104',desc='FUEL HANGER - FOOT',mat='6061-T6 AL, MACHINED',shapes=one('fuel-hanger-foot.step')),
     dict(item=4,qty=1,pn='ST185-FH-105',desc='FUEL HANGER - PUMP SADDLE',mat='6061-T6 AL, MACHINED',shapes=one('fuel-hanger-saddle.step')),
     dict(item=5,qty=2,pn='ISO 10642 M4 x 12',desc='SADDLE SCREW, CSK SOCKET HEAD',mat='A2 STAINLESS',shapes=sad_sc),
     dict(item=6,qty=2,pn='ISO 4762 M4 x 14',desc='FOOT SCREW, SOCKET HEAD CAP',mat='A2 STAINLESS',shapes=foot_sc),
     dict(item=7,qty=1,pn='SAE #24 WORM-DRIVE',desc='BAND CLAMP, 12.7 (1/2 IN) BAND',mat='STAINLESS, PURCHASED',shapes=one('ref_band_clamp_worm_drive.step')),
     dict(item=8,qty=1,pn='WALBRO F90000295',desc='FUEL PUMP (CUSTOMER SUPPLIED)',mat='PURCHASED',shapes=one('fuel-hanger-pump_f90000295.step')),
     dict(item=9,qty=2,pn='M6 BOLT + NYLOC NUT',desc='STRUT TO LUG, LENGTH TO SUIT',mat='A2 STAINLESS'),
    ]
    for it in items: it['shapes']=[s.rotate(Axis.X,180) for s in it.get('shapes',[])] or None   # installed: flange on top
    for it in items:
        if it['shapes'] is None: it.pop('shapes')
    return dict(title='FUEL HANGER - ASSEMBLY',pn='ST185-FH-100',items=items,revlog=os.path.join(FHD,'ST185-FH-100.REVLOG.md'),
      file=J+'fuel-hanger-assembly.step',source='st185-link-ecu-config\\cad\\fuel-hanger\\fuel-hanger-assembly.step',
      project='ST185 CELICA GT-FOUR  -  LINK ECU CONVERSION',
      notes=['MADE-WITH: build123d (cad/fuel-hanger). SHOWN AS INSTALLED. OVERALL DIMS ONLY (REF). FITTINGS PER FH-101, NOT SHOWN.',
             'ORDER: BULKHEAD NUTS, THEN STRUT TO FLANGE LUG (ITEM 9); FOOT (ITEM 3) WITH 2X ITEM 6 + MEDIUM THREADLOCKER; PUMP INTO THE FOOT.',
             'SADDLE (ITEM 4): PUSH TOWARD THE STRUT SO THE TAB BEARS ON THE STRUT SIDE FACE, THEN 2X ITEM 5 AT 2 N·m + LOCTITE 243. BAND CLAMP (ITEM 7) IN THE SADDLE CHANNEL.',
             '2 G HAND CHECK, PUMP MASS 0.6 kg ASSUMED: SADDLE HELD BY M4 PRELOAD FRICTION, SF 38 ALONG THE STRUT (NO KEY).'])
ASM.update(fuel_hanger=fuel_hanger)

# Title block (the handbuilt-cad engine defaults to a neutral "PROJECT" / "-"; st185 sets its own)
PROJECT_NAME='ST185 CELICA GT-FOUR  -  LINK ECU CONVERSION'
for _v in list(globals().values()):
    if isinstance(_v,dict) and _v and all(isinstance(x,dict) and 'pn' in x for x in _v.values()):
        for _p in _v.values(): _p.setdefault('project',PROJECT_NAME)
def _titled(f):          # ASM holds functions: put the st185 title block on what they return
    def g():
        d=f(); d.setdefault('project',PROJECT_NAME); return d
    return g
ASM={k:_titled(f) for k,f in ASM.items()}
