# -*- coding: utf-8 -*-
"""Export a drawing register, room audit and searchable local report."""
from __future__ import unicode_literals
import os
from collections import Counter
from pyrevit import DB, revit, forms, script
from trovian import export

doc = revit.doc
B = DB.BuiltInParameter

def param(element, code):
    p = element.get_Parameter(code)
    return (p.AsString() or p.AsValueString() or '') if p else ''

def instances(category):
    return DB.FilteredElementCollector(doc).OfCategory(category).WhereElementIsNotElementType()

def sheets():
    blocks = Counter(x.OwnerViewId.Value for x in instances(DB.BuiltInCategory.OST_TitleBlocks))
    schedules = Counter(x.OwnerViewId.Value for x in DB.FilteredElementCollector(doc)
                        .OfClass(DB.ScheduleSheetInstance) if not x.IsTitleblockRevisionSchedule)
    for s in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet):
        if s.IsPlaceholder:
            continue
        rid = s.GetCurrentRevision()
        rev = doc.GetElement(rid) if rid != DB.ElementId.InvalidElementId else None
        yield dict(id=s.Id.Value, number=s.SheetNumber, name=s.Name,
                   date=param(s,B.SHEET_ISSUE_DATE),author=param(s,B.SHEET_DRAWN_BY),
                   checker=param(s,B.SHEET_CHECKED_BY),blocks=blocks[s.Id.Value],
                   views=s.GetAllViewports().Count,schedules=schedules[s.Id.Value],
                   revision=s.GetRevisionNumberOnSheet(rid) if rev else '',
                   rev_date=rev.RevisionDate if rev else '')

def rooms():
    for r in instances(DB.BuiltInCategory.OST_Rooms):
        level = doc.GetElement(r.LevelId)
        yield dict(id=r.Id.Value,number=r.Number,name=param(r,B.ROOM_NAME),
                   level=level.Name if level else '',phase=param(r,B.ROOM_PHASE),
                   placed=r.Location is not None,
                   area=DB.UnitUtils.ConvertFromInternalUnits(r.Area,DB.UnitTypeId.SquareMeters))

if doc is None or doc.IsFamilyDocument:
    forms.alert('Open a Revit project first.')
    script.exit()
parent = forms.pick_folder()
if parent:
    path = export(parent,doc.Title,list(sheets()),list(rooms()))
    forms.alert('Created Review.html, Sheets.csv and Rooms.csv in\n' + os.path.dirname(path))
    os.startfile(path)
