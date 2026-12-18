# -*- coding: utf-8 -*-
"""Revit 2025 plan dimensions. Only one new annotation per invocation."""
from pyrevit import DB, revit, forms
from Autodesk.Revit.Exceptions import OperationCanceledException
from trv_math import face_chain, nearest, duplicate, EPS

def require(ok, message):
    if not ok:
        raise ValueError(message)

def along(a,b):
    return a.CrossProduct(b).GetLength() < 1e-8

def axis(wall):
    require(isinstance(wall,DB.Wall) and wall.WallType.Kind == DB.WallKind.Basic,
            'Only basic walls in this project are supported.')
    curve = wall.Location.Curve
    require(isinstance(curve,DB.Line) and abs(curve.Direction.Z)<1e-8,
            'Use straight horizontal wall paths.')
    return curve.Direction

def sides(wall, normal):
    result = []
    for side in [DB.ShellLayerType.Interior, DB.ShellLayerType.Exterior]:
        refs = list(DB.HostObjectUtils.GetSideFaces(wall,side))
        require(len(refs)==1,'Split or missing side face on wall ' + str(wall.Id.Value))
        face = wall.GetGeometryObjectFromReference(refs[0])
        require(isinstance(face,DB.PlanarFace) and along(normal,face.FaceNormal),
                'Select parallel vertical walls with planar side faces.')
        result.append((face.Origin.DotProduct(normal),refs[0]))
    return result

def family_ref(inst,kind):
    refs = inst.GetReferences(kind)
    require(refs is not None and refs.Count==1,
            'Family needs exactly one dimensionable ' + str(kind) + ' reference plane.')
    return refs[0]

def prepare(items,mode):
    walls = [e for e in items if isinstance(e,DB.Wall)]
    if mode in ('chain','overall'):
        require(len(walls)==len(items) and len(walls)>=2,'Preselect two or more parallel walls.')
        n = DB.XYZ.BasisZ.CrossProduct(axis(walls[0])).Normalize()
        require(all(along(axis(w),axis(walls[0])) for w in walls),'Select only parallel walls.')
        chain = face_chain([sides(w,n) for w in walls],mode=='overall')
        return n,[r for x,r in chain],chain[-1][0]-chain[0][0]
    devices = [e for e in items if isinstance(e,DB.FamilyInstance)]
    require(len(devices)==1 and len(items)==1+len(walls),'Preselect one family instance and only the requested walls.')
    inst = devices[0]
    n = axis(inst.Host)
    require(along(n,inst.HandOrientation),'Family left/right direction must follow the host wall.')
    types = DB.FamilyInstanceReferenceType
    if mode=='width':
        require(not walls and inst.Category.Id.Value in (int(DB.BuiltInCategory.OST_Doors),int(DB.BuiltInCategory.OST_Windows)),
                'Select one wall-hosted door or window only.')
        return n,[family_ref(inst,types.Left),family_ref(inst,types.Right)],None
    require(walls and isinstance(inst.Location,DB.LocationPoint),'Select one wall-hosted device and one or more return walls.')
    origin = inst.Location.Point
    candidates = []
    for w in walls:
        require(abs(axis(w).DotProduct(n)) < 1e-8,'Select perpendicular return walls only. Exclude the host wall.')
        curve = w.Location.Curve
        t = origin.Subtract(curve.GetEndPoint(0)).DotProduct(curve.Direction)
        margin = inst.Host.Width + w.Width + EPS
        require(-margin <= t <= curve.Length+margin,'A return wall does not reach the device row.')
        box = w.get_BoundingBox(None)
        require(box and box.Min.Z-EPS <= origin.Z <= box.Max.Z+EPS,'Return wall is outside the device height.')
        candidates.extend((x-origin.DotProduct(n),r) for x,r in sides(w,n))
    offset,ref = nearest(candidates)
    return n,[ref,family_ref(inst,types.CenterLeftRight)],abs(offset)

def run(mode):
    doc = revit.doc
    try:
        require(doc and not doc.IsFamilyDocument and doc.ActiveView.ViewType==DB.ViewType.FloorPlan,
                'Open a project floor plan.')
        view = doc.ActiveView
        ui = revit.uidoc
        items = [doc.GetElement(i) for i in ui.Selection.GetElementIds()]
        direction,refs,expected = prepare(items,mode)
        def signature(rs):
            return tuple(r.ConvertToStableRepresentation(doc) for r in rs)
        proposed = signature(refs)
        for d in DB.FilteredElementCollector(doc,view.Id).OfClass(DB.Dimension):
            if d.OwnerViewId == view.Id and d.References is not None and d.References.Size==len(refs):
                if duplicate([signature(d.References)],proposed):
                    raise ValueError('This reference chain already exists in this view.')
        msg = 'Click the dimension line position. Esc cancels.'
        with forms.WarningBar(title=msg):
            p = ui.Selection.PickPoint(msg)
        line = DB.Line.CreateBound(p,p.Add(direction))
        arr = DB.ReferenceArray()
        for r in refs:
            arr.Append(r)
        tx = DB.Transaction(doc,'TROVIAN - ' + mode)
        try:
            require(tx.Start()==DB.TransactionStatus.Started,'Could not start transaction.')
            dim = doc.Create.NewDimension(view,line,arr)
            doc.Regenerate()
            require(dim is not None and dim.AreReferencesAvailable,'Revit rejected these references.')
            lengths = [seg.Value for seg in dim.Segments] if len(refs)>2 else [dim.Value]
            require(len(lengths)==len(refs)-1 and all(v is not None and abs(v)>EPS for v in lengths),
                    'Invalid dimension segments.')
            total = sum(abs(v) for v in lengths)
            require(expected is None or abs(total-expected)<EPS,
                    'Measured span differs from expected. Check family origin and reference planes.')
            require(tx.Commit()==DB.TransactionStatus.Committed,'Revit did not commit this dimension.')
        finally:
            if tx.GetStatus()==DB.TransactionStatus.Started:
                tx.RollBack()
            tx.Dispose()
    except OperationCanceledException:
        return
    except Exception as exc:
        forms.alert('Dimension command stopped.\n\n' + str(exc),title='TROVIAN')
