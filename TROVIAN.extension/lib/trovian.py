# -*- coding: utf-8 -*-
"""Read-only reporting shared by IronPython 2.7 and Python 3."""
from __future__ import unicode_literals
import os, io, re
from datetime import datetime
from collections import Counter
from tempfile import mkdtemp

try:
    string = unicode
except NameError:
    string = str

def clean(value):
    return '' if value is None else string(value).strip()

def escape(value):
    return clean(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

def cell(value):
    value = clean(value)
    if value.startswith(('=', '+', '-', '@')):
        value = "'" + value
    return '"' + value.replace('"','""') + '"'

def key(row):
    return [int(s) if s.isdigit() else s for s in re.split(r'([0-9]+)',clean(row['number']).lower())]

def review(items, kind):
    counts = Counter(clean(x['number']).lower() for x in items)
    for x in sorted(items, key=key):
        errors, notes = [], []
        num = clean(x['number'])
        if not num:
            errors.append('Missing number')
        elif counts[num.lower()] > 1:
            errors.append('Repeated number')
        if not clean(x['name']):
            errors.append('Missing name')
        if kind == 'Sheets':
            if x['blocks'] == 0:
                errors.append('Missing title block')
            elif x['blocks'] > 1:
                notes.append('Multiple title blocks')
            if not x['views'] and not x['schedules']:
                notes.append('No viewport or schedule')
            for field, label in [('date','issue date'),('author','drawn by'),('checker','checked by')]:
                if not clean(x[field]):
                    notes.append('Missing ' + label)
        else:
            if not x['placed']:
                errors.append('Unplaced room')
            elif x['area'] <= 0:
                errors.append('Zero area - inspect enclosure or overlaps')
        status = 'Fix' if errors else 'Review' if notes else 'Clear'
        yield dict(x,status=status,findings=' / '.join(errors + notes))

FIELDS = {
    'Sheets': 'number name status findings date revision rev_date author checker blocks views schedules id'.split(),
    'Rooms': 'number name status findings level phase area id'.split()
}
LABEL = dict(date='Sheet issue date', revision='Current rev.',rev_date='Rev. date',author='Drawn by',
             checker='Checked by',blocks='Title blocks',views='Viewports',area='Area (m²)',id='Element ID')

def table(kind, rows, directory):
    fields = FIELDS[kind]
    headings = [LABEL.get(k,k.title()) for k in fields]
    lines = [','.join(map(cell,headings))]
    html = ['<section><h2>%s <small>%d</small></h2><div><table><thead><tr>' % (kind,len(rows))]
    html.extend('<th>'+escape(h)+'</th>' for h in headings)
    html.append('</tr></thead><tbody>')
    for row in rows:
        vals = ['%.2f' % row[k] if k=='area' else clean(row[k]) for k in fields]
        lines.append(','.join(map(cell,vals)))
        html.append('<tr class="%s">' % row['status'])
        html.extend('<td>'+escape(v)+'</td>' for v in vals)
        html.append('</tr>')
    with io.open(os.path.join(directory,kind+'.csv'),'w',encoding='utf-8-sig',newline='') as f:
        f.write('\r\n'.join(lines)+'\r\n')
    return ''.join(html)+'</tbody></table></div></section>'

def export(parent, project, sheets, rooms):
    now = datetime.now()
    directory = mkdtemp(prefix=now.strftime('TROVIAN_%Y%m%d_%H%M%S_'),dir=parent)
    counts = Counter()
    body = []
    for kind, source in [('Sheets',sheets),('Rooms',rooms)]:
        rows = list(review(source,kind))
        counts.update(r['status'] for r in rows)
        body.append(table(kind,rows,directory))
    with io.open(os.path.join(os.path.dirname(__file__),'report.html'),encoding='utf8') as f:
        template = f.read()
    page = template.format(project=escape(project),stamp=now.strftime('%d %b %Y  /  %H:%M'),
                           fix=counts['Fix'],check=counts['Review'],ok=counts['Clear'],body=''.join(body))
    path = os.path.join(directory,'Review.html')
    with io.open(path,'w',encoding='utf8') as f:
        f.write(page)
    return path
