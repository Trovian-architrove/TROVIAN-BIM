# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os,io,json,traceback,tempfile
from collections import defaultdict, Counter
from pyrevit import revit,DB,forms,script
from Autodesk.Revit.Exceptions import OperationCanceledException
from trv_dims import axis,sides,along,require,family_ref
from trv_rules import checked_mm,unique,sequence,distinct,slots
from trovian import clean,cell,escape

B,C=DB.BuiltInParameter,DB.BuiltInCategory
Z=DB.XYZ.BasisZ
MM=304.8
electrical=[C.OST_ElectricalFixtures,C.OST_ElectricalEquipment,C.OST_LightingDevices,C.OST_LightingFixtures,C.OST_DataDevices,C.OST_CommunicationDevices]
prefs=os.path.join(os.environ['APPDATA'],'TROVIAN-settings.txt')

class Cancel(Exception):
    pass

def need(x):
    if not x:
        raise Cancel()
    return x

def ask(label,default):
    return need(forms.ask_for_string(prompt=label,default=default,title='TROVIAN'))

def choose(options,label,multi=False):
    return need(forms.SelectFromList.show(sorted(options),title=label,multiselect=multi))

def settings():
    if os.path.isfile(prefs):
        with io.open(prefs,encoding='utf8') as f:
            return checked_mm(f.read())
    return [900,500,1200]

def configure():
    raw=ask('Plan offset, extra overall offset, switchboard height above level (mm)',','.join(map(str,settings())))
    checked_mm(raw)
    with io.open(prefs,'w',encoding='utf8') as f:
        f.write(clean(raw))

def coll(cls=None,cat=None,local=False,types=False):
    c=DB.FilteredElementCollector(doc,view.Id) if local else DB.FilteredElementCollector(doc)
    if cls is not None: c=c.OfClass(cls)
    if cat is not None: c=c.OfCategory(cat)
    return list(c.WhereElementIsElementType() if types else c.WhereElementIsNotElementType())

def catin(e,cats):
    return e.Category is not None and e.Category.Id.Value in [int(c) for c in cats]

def eid(e):
    return str(e.Id.Value)

def param(e,k):
    p=e.get_Parameter(k)
    return clean(p.AsString() or p.AsValueString()) if p else ''

def typename(e):
    return e.FamilyName+' / '+param(e,B.SYMBOL_NAME_PARAM)

def plan():
    require(view.ViewType==DB.ViewType.FloorPlan,'Open a floor plan.')

def pick(msg):
    with forms.WarningBar(title=msg):
        return ui.Selection.PickPoint(msg)

def apply(label,rows,action,summary=''):
    require(len(rows)>0,'No eligible changes.')
    text='{} ({}). Proceed?\n{}'.format(label,len(rows),summary[:1100])
    need(forms.alert(text,yes=True,no=True,ok=False))
    t=DB.Transaction(doc,'TROVIAN - '+label)
    try:
        require(t.Start()==DB.TransactionStatus.Started,'Cannot open transaction.')
        with forms.ProgressBar(title=label+' {value}/{max_value}',cancellable=True) as bar:
            for i,row in enumerate(rows):
                bar.update_progress(i+1,len(rows))
                if bar.cancelled: raise Cancel()
                action(row)
        require(t.Commit()==DB.TransactionStatus.Committed,'Revit did not commit changes.')
    finally:
        if t.GetStatus()==DB.TransactionStatus.Started: t.RollBack()
        t.Dispose()

def dimensions(jobs,summary=''):
    def signature(refs):
        return tuple(r.ConvertToStableRepresentation(doc) for r in refs)
    seen=set()
    for d in coll(DB.Dimension,local=True):
        if d.OwnerViewId==view.Id and d.References is not None:
            seen.add(signature(d.References))
    todo=[]
    for p,n,points in jobs:
        require(len(points)>=2,'Need two distinct references.')
        refs=[r for x,r in points]
        sig=signature(refs)
        if sig in seen or sig[::-1] in seen: continue
        seen.add(sig)
        todo.append((p,n,refs,points[-1][0]-points[0][0]))
    def draw(job):
        p,n,refs,span=job
        arr=DB.ReferenceArray()
        for r in refs: arr.Append(r)
        dim=doc.Create.NewDimension(view,DB.Line.CreateBound(p,p.Add(n)),arr)
        doc.Regenerate()
        require(dim is not None and dim.AreReferencesAvailable,'Invalid reference.')
        values=[s.Value for s in dim.Segments] if len(refs)>2 else [dim.Value]
        require(len(values)==len(refs)-1 and all(x is not None and abs(x)>0.1/MM for x in values)
                and abs(sum(abs(x) for x in values)-span)<0.1/MM,'Unexpected dimension span. Check references.')
    apply('Create dimensions',todo,draw,summary)

def autopl():
    plan()
    walls=sel or coll(DB.Wall,local=True)
    require(all(isinstance(w,DB.Wall) for w in walls),'Select only walls or clear selection for visible walls.')
    off,gap,h=settings()
    jobs=[]
    R,U=view.RightDirection,view.UpDirection
    origin=DB.XYZ(0,0,view.GenLevel.ProjectElevation)
    eligible=[]
    for w in walls:
        if w.WallType.Kind==DB.WallKind.Basic and isinstance(w.Location.Curve,DB.Line) and any(along(w.Location.Curve.Direction,v) for v in (R,U)):
            eligible.append(w)
    require(eligible,'No view-aligned straight basic walls.')
    for n,t in [(R,U),(U,R)]:
        pairs=[sorted(sides(w,n),key=lambda a:a[0]) for w in eligible if along(axis(w),t)]
        pts=slots(pairs)
        if len(pts)<3: continue
        coords=[w.Location.Curve.GetEndPoint(i).DotProduct(t) for w in eligible for i in (0,1)]
        coords.extend(x for w in eligible if along(axis(w),n) for x,r in sides(w,t))
        for edge,sign in [(min(coords),-1),(max(coords),1)]:
            p=origin.Add(t.Multiply(edge+sign*off/MM))
            # One full chain on the low side and overall span on the high side.
            if sign<0:
                jobs.append((p,n,pts))
            else:
                jobs.append((p.Add(t.Multiply(gap/MM)),n,[pts[0],pts[-1]]))
    dimensions(jobs,'{} eligible walls, {} skipped. Projected face chains at bottom/left and overall spans at top/right.'.format(len(eligible),len(walls)-len(eligible)))

def datum():
    plan()
    grids=[x for x in sel if isinstance(x,DB.Grid)]
    require(grids and isinstance(grids[0].Curve,DB.Line),'Select parallel straight grids and optionally columns.')
    n=Z.CrossProduct(grids[0].Curve.Direction).Normalize()
    pts=[]
    for x in sel:
        if isinstance(x,DB.Grid):
            require(isinstance(x.Curve,DB.Line) and along(x.Curve.Direction,grids[0].Curve.Direction),'Grids must be parallel.')
            pts.append((x.Curve.GetEndPoint(0).DotProduct(n),DB.Reference(x)))
        else:
            require(isinstance(x,DB.FamilyInstance) and catin(x,[C.OST_Columns,C.OST_StructuralColumns]) and isinstance(x.Location,DB.LocationPoint),'Select point columns and grids only.')
            T=DB.FamilyInstanceReferenceType
            if along(n,x.HandOrientation): kind=T.CenterLeftRight
            else:
                require(along(n,x.FacingOrientation),'Rotated column.')
                kind=T.CenterFrontBack
            pts.append((x.Location.Point.DotProduct(n),family_ref(x,kind)))
    dimensions([(pick('Click grid dimension position'),n,distinct(pts))])

def roomtags():
    plan()
    tagged=set(t.Room.Id.Value for t in coll(cat=C.OST_RoomTags,local=True) if not t.IsTaggingLink and t.Room)
    rooms=[r for r in coll(cat=C.OST_Rooms,local=True) if r.Area>0 and r.Location and r.Id.Value not in tagged]
    def tag(r):
        p=r.Location.Point
        need(doc.Create.NewRoomTag(DB.LinkElementId(r.Id),DB.UV(p.X,p.Y),view.Id))
    apply('Tag visible untagged rooms',rooms,tag)

def stringset(p,value):
    require(p and not p.IsReadOnly and p.StorageType==DB.StorageType.String and p.Set(value),'Cannot write text parameter.')

def marks():
    require(sel and all(catin(e,[C.OST_Doors,C.OST_Windows]) and e.Category.Id==sel[0].Category.Id for e in sel),'Select doors or windows of one category.')
    ordered=sorted(sel,key=lambda e:(-round(e.Location.Point.DotProduct(view.UpDirection),5),e.Location.Point.DotProduct(view.RightDirection)))
    nums=sequence(ask('Prefix, first number. Top to bottom then left to right.','D-,001'),len(sel))
    used=set(e.Id.Value for e in sel)
    unique(nums,[param(x,B.ALL_MODEL_MARK) for x in coll(DB.FamilyInstance) if x.Category and x.Category.Id==sel[0].Category.Id and x.Id.Value not in used])
    rows=list(zip(ordered,nums))
    apply('Overwrite selected marks',rows,lambda z:stringset(z[0].get_Parameter(B.ALL_MODEL_MARK),z[1]),'\n'.join(eid(x)+'  '+param(x,B.ALL_MODEL_MARK)+' -> '+v for x,v in rows))

def sheets(edit):
    allsh=coll(DB.ViewSheet)
    if edit:
        labels={s.SheetNumber+' | '+s.Name:s for s in allsh if not s.IsPlaceholder}
        selected=[labels[k] for k in choose(labels,'Choose sheets in alphabetical order',True)]
        selected.sort(key=lambda s:s.SheetNumber)
        prefix=ask('Title prefix. Use - to retain titles.','-')
        names=[('' if prefix=='-' else prefix)+s.Name for s in selected]
    else:
        labels={typename(x):x for x in coll(cat=C.OST_TitleBlocks,types=True)}
        symbol=labels[choose(labels,'Select title block')]
        names=[v.strip() for v in ask('Separate sheet titles with |','Ground floor plan | First floor plan | Sections').split('|')]
        require(all(names),'Blank sheet title.')
        selected=[None]*len(names)
    nums=sequence(ask('Sheet prefix, first number','A,101'),len(names))
    unique(nums,[s.SheetNumber for s in allsh])
    rows=list(zip(selected,nums,names))
    def change(z):
        s,num,name=z
        if s is None: s=DB.ViewSheet.Create(doc,symbol.Id)
        s.SheetNumber=num
        s.Name=name
    apply('Update sheets' if edit else 'Create sheets',rows,change,'\n'.join((s.SheetNumber+' -> ' if s else '')+num+' '+name for s,num,name in rows))

def placeviews():
    empty={s.SheetNumber+' '+s.Name:s for s in coll(DB.ViewSheet) if not s.IsPlaceholder and not s.GetAllViewports().Count and not s.GetAllPlacedViews().Count}
    sheets=[empty[k] for k in sorted(choose(empty,'Select sheets with no viewports',True))]
    options={v.Name+' #'+eid(v):v for v in coll(DB.View) if not v.IsTemplate and DB.Viewport.CanAddViewToSheet(doc,sheets[0].Id,v.Id)}
    views=[options[k] for k in sorted(choose(options,'Select one view per sheet, sorted by name',True))]
    require(len(sheets)==len(views),'Selection counts must match.')
    def place(z):
        s,v=z
        a,b=s.Outline.Min,s.Outline.Max
        vp=DB.Viewport.Create(doc,s.Id,v.Id,DB.XYZ((a.U+b.U)/2,(a.V+b.V)/2,0))
        doc.Regenerate()
        box=vp.GetBoxOutline()
        require(box.MinimumPoint.X>=a.U and box.MinimumPoint.Y>=a.V and box.MaximumPoint.X<=b.U and box.MaximumPoint.Y<=b.V,'View exceeds sheet bounds.')
    rows=list(zip(sheets,views))
    apply('Centre views on sheets',rows,place,'\n'.join(s.SheetNumber+' <- '+v.Name for s,v in rows))

def bulk():
    require(sel,'Select instances first.')
    opts={p.Definition.Name:p.Id for p in sel[0].Parameters if p.StorageType==DB.StorageType.String and not p.IsReadOnly}
    name=choose(opts,'Choose writable instance text field')
    rows=[]
    for e in sel:
        ps=[p for p in e.Parameters if p.Id==opts[name] and not p.IsReadOnly]
        require(len(ps)==1,'Parameter missing on '+eid(e))
        rows.append(ps[0])
    value=ask('New text for '+name,'')
    apply('Overwrite '+name,rows,lambda p:stringset(p,value),value+'\nIDs '+', '.join(map(eid,sel)))

def opening():
    plan()
    ends=[w for w in sel if isinstance(w,DB.Wall)]
    doors=[x for x in sel if catin(x,[C.OST_Doors,C.OST_Windows])]
    require(len(ends)==1 and doors and len(sel)==len(doors)+1,'Select openings on one wall and ONE perpendicular return wall.')
    n=axis(doors[0].Host)
    pts=[]
    for x in doors:
        require(x.Host and x.Host.Id==doors[0].Host.Id and along(x.HandOrientation,n),'Only openings on the same wall.')
        pts.append((x.Location.Point.DotProduct(n),family_ref(x,DB.FamilyInstanceReferenceType.CenterLeftRight)))
    r=min(sides(ends[0],n),key=lambda a:min(abs(a[0]-v) for v,_ in pts))
    pts=distinct(pts+[r])
    require(len(pts)==len(doors)+1,'Coincident references.')
    dimensions([(pick('Pick opening centre chain location'),n,pts)])

def board():
    plan()
    require(len(sel)==1,'Select one straight host wall.')
    wall=sel[0]
    axis(wall)
    opts={typename(x):x for x in coll(DB.FamilySymbol,types=True) if catin(x,electrical) and x.Family.FamilyPlacementType==DB.FamilyPlacementType.OneLevelBasedHosted}
    require(opts,'Load a wall-hosted electrical family.')
    sym=opts[choose(opts,'Choose a wall-hosted device')]
    result=wall.Location.Curve.Project(pick('Click along the selected wall'))
    require(result and wall.Location.Curve.IsInside(result.Parameter),'Click within wall length.')
    p=result.XYZPoint
    level=view.GenLevel
    z=level.ProjectElevation+settings()[2]/MM
    point=DB.XYZ(p.X,p.Y,z)
    def create(x):
        if not sym.IsActive:
            sym.Activate()
            doc.Regenerate()
        inst=doc.Create.NewFamilyInstance(x,sym,wall,level,DB.Structure.StructuralType.NonStructural)
        doc.Regenerate()
        require(inst and inst.Host and inst.Host.Id==wall.Id and inst.Location.Point.DistanceTo(point)<wall.Width+0.1/MM and abs(inst.Location.Point.Z-z)<0.1/MM,'Unexpected host or placement.')
    apply('Place device',[point],create,typename(sym)+' at '+str(settings()[2])+' mm above level. Verify facing direction.')

def circuits():
    plan()
    require(sel and all(catin(x,electrical) for x in sel),'Select electrical devices.')
    kind=doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)
    rows=[]
    for x in sel:
        label=param(x,B.RBS_ELEC_CIRCUIT_NUMBER)
        if label:
            p=x.Location.Point
            pos=DB.XYZ(p.X,p.Y,view.GenLevel.ProjectElevation).Add(view.UpDirection.Multiply(5*view.Scale/MM))
            rows.append((pos,label))
    apply('Write static circuit text',rows,lambda row:DB.TextNote.Create(doc,view.Id,row[0],row[1],kind),'Uncircuited devices skipped. Text must be refreshed manually. Repeated runs can duplicate notes.')

def report(tables,title):
    folder=tempfile.mkdtemp(prefix='TROVIAN_',dir=need(forms.pick_folder()))
    page=['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TROVIAN</title><style>body{margin:4%;font:15px Arial;color:#143639;background:#f3f6f4}table{border-collapse:collapse;width:100%;background:white}td,th{padding:10px;text-align:left;border-bottom:1px solid #d7e4de}th{background:#154041;color:white}summary{cursor:pointer;font:bold 18px Arial;padding:16px 0}div{overflow:auto;max-height:65vh}input{padding:12px;width:70%}</style><b>T R O V I A N &nbsp; / &nbsp; 1.0 RC1</b><h1>'+escape(title)+' &middot; '+escape(doc.Title)+'</h1><input placeholder="Search all records" oninput="document.querySelectorAll(\'tbody tr\').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase()))">']
    for name,header,rows in tables:
        page.append('<details open><summary>'+escape(name)+' &middot; '+str(len(rows))+'</summary><div><table><thead><tr>'+''.join('<th>'+escape(h)+'</th>' for h in header)+'</tr></thead><tbody>')
        with io.open(os.path.join(folder,name+'.csv'),'w',encoding='utf-8-sig',newline='') as f:
            for row in [header]+rows:
                f.write(','.join(cell(v) for v in row)+'\r\n')
                if row is not header:
                    page.append('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in row)+'</tr>')
        page.append('</tbody></table></div></details>')
    path=os.path.join(folder,'Index.html')
    with io.open(path,'w',encoding='utf8') as f: f.write(''.join(page))
    os.startfile(path)

def electric():
    count=Counter()
    rows=[]
    for e in coll(DB.FamilyInstance):
        if not catin(e,electrical): continue
        typ=typename(e.Symbol)
        count[(e.Category.Name,typ)]+=1
        level=doc.GetElement(e.LevelId)
        ht=''
        if level and isinstance(e.Location,DB.LocationPoint):
            ht=round((e.Location.Point.Z-level.ProjectElevation)*MM,1)
        rows.append([eid(e),typ,level.Name if level else '',ht,param(e,B.RBS_ELEC_CIRCUIT_NUMBER)])
    report([('Fixture key',['Key','Category','Family and type','Quantity'],[['E%03d'%i,k[0],k[1],count[k]] for i,k in enumerate(sorted(count),1)]),
            ('Devices',['ID','Family and type','Level','Height mm','Circuit'],rows)],'Electrical register')

def health():
    instances=coll(DB.FamilyInstance)
    used=Counter()
    loc=defaultdict(list)
    for x in instances:
        used[x.Symbol.Id.Value]+=1
        if isinstance(x.Location,DB.LocationPoint):
            p=x.Location.Point
            loc[(typename(x.Symbol),x.Symbol.Id.Value,round(p.X*MM),round(p.Y*MM),round(p.Z*MM))].append(eid(x))
    symbols=coll(DB.FamilySymbol,types=True)
    fam=Counter()
    for s in symbols: fam[s.Family.Id.Value]+=used[s.Id.Value]
    types=[[typename(s),used[s.Id.Value],fam[s.Family.Id.Value]] for s in symbols]
    placed=set(v.ViewId.Value for v in coll(DB.Viewport))
    unplaced=[[eid(v),v.Name,clean(v.ViewType)] for v in coll(DB.View) if not v.IsTemplate and v.CanBePrinted and not isinstance(v,(DB.ViewSheet,DB.ViewSchedule)) and v.Id.Value not in placed]
    duplicates=[[k[0],', '.join(ids)] for k,ids in loc.items() if len(ids)>1]
    warnings=[[w.GetDescriptionText(),', '.join(str(i.Value) for i in w.GetFailingElements())] for w in doc.GetWarnings()]
    totals=defaultdict(lambda:[0,0])
    skipped=[]
    elems=[e for e in coll() if e.Category and e.Category.HasMaterialQuantities]
    with forms.ProgressBar(title='Material quantities {value}/{max_value}',cancellable=True,step=25) as bar:
        for i,e in enumerate(elems):
            bar.update_progress(i+1,len(elems))
            if bar.cancelled: raise Cancel()
            try:
                for mid in e.GetMaterialIds(False):
                    a,v=e.GetMaterialArea(mid,False),e.GetMaterialVolume(mid)
                    totals[mid.Value][0]+=a*0.09290304
                    totals[mid.Value][1]+=v*0.028316846592
            except Exception as ex:
                skipped.append([eid(e),clean(ex)])
    materials=[[m.Name,round(totals[m.Id.Value][0],3),round(totals[m.Id.Value][1],3)] for m in coll(DB.Material)]
    report([('Revit warnings',['Message','IDs'],warnings),('Possible duplicates',['Same type and rounded position','IDs'],duplicates),
            ('Unplaced views',['ID','View','Type'],unplaced),('Family usage',['Type','Type instances','Family instances'],types),
            ('Material estimates',['Name','Area m2','Volume m3'],materials),('Quantity exceptions',['ID','Reason'],skipped)],'Model health')

def main(key):
    global ui,doc,view,sel
    try:
        if key=='configure': return configure()
        ui=revit.uidoc
        doc=revit.doc
        require(doc and not doc.IsFamilyDocument,'Open a project.')
        view=doc.ActiveView
        sel=[doc.GetElement(i) for i in ui.Selection.GetElementIds()]
        commands=dict(schedule=schedule,keyview=keyview,autopl=autopl,datum=datum,opening=opening,roomtags=roomtags,marks=marks,
                      sheets=lambda:sheets(False),edit=lambda:sheets(True),placeviews=placeviews,
                      board=board,circuits=circuits,electric=electric,health=health,bulk=bulk)
        commands[key]()
    except (Cancel,OperationCanceledException):
        return
    except Exception as exc:
        forms.alert(clean(exc) or 'Command stopped',title='TROVIAN / '+key,expanded=traceback.format_exc())

def schedule():
    options={DB.Category.GetCategory(doc,c).Name:c for c in electrical if DB.Category.GetCategory(doc,c)}
    category=options[choose(options,'Choose electrical schedule category')]
    name=ask('New schedule name','TRV - '+DB.Category.GetCategory(doc,category).Name)
    def build(c):
        schedule=DB.ViewSchedule.CreateSchedule(doc,DB.Category.GetCategory(doc,c).Id)
        schedule.Name=name
        d=schedule.Definition
        fields=[f for f in d.GetSchedulableFields() if f.ParameterId.Value==int(B.ELEM_FAMILY_AND_TYPE_PARAM)]
        if not fields:
            fields=[f for f in d.GetSchedulableFields() if f.ParameterId.Value==int(B.ELEM_TYPE_PARAM)]
        require(fields,'No type field available for this category.')
        field=d.AddField(fields[0])
        d.AddField(DB.ScheduleFieldType.Count)
        d.AddSortGroupField(DB.ScheduleSortGroupField(field.FieldId))
        d.IsItemized=False
    apply('Create live schedule',[category],build,name)

def keyview():
    data=sorted(set((e.Category.Name,typename(e.Symbol)) for e in coll(DB.FamilyInstance) if catin(e,electrical)))
    require(data,'No supported devices found.')
    vtype=next(t for t in coll(DB.ViewFamilyType,types=True) if t.ViewFamily==DB.ViewFamily.Drafting)
    typ=doc.GetDefaultElementTypeId(DB.ElementTypeGroup.TextNoteType)
    name=ask('New drafting view name','TRV - Electrical fixture key')
    def build(rows):
        v=DB.ViewDrafting.Create(doc,vtype.Id)
        v.Name=name
        v.Scale=1
        for i,(cat,sym) in enumerate(rows,1):
            DB.TextNote.Create(doc,v.Id,DB.XYZ(0,-10*i/MM,0),'E%03d    '%i+cat+'    '+sym,typ)
    apply('Create static fixture key',[data],build,name+' / '+str(len(data))+' types')
