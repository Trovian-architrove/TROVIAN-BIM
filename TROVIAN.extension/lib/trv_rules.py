from __future__ import unicode_literals
import math

def checked_mm(raw):
    values=[float(x) for x in raw.split(',')]
    if len(values)!=3 or not all(0<x<=50000 for x in values):
        raise ValueError('Enter three positive mm values up to 50000.')
    return values

def unique(values,taken):
    seen=set(x.strip().lower() for x in taken)
    for val in values:
        key=val.strip().lower()
        if not key or key in seen:
            raise ValueError('Blank or existing number: '+val)
        seen.add(key)

def sequence(pattern,count):
    prefix,first=pattern.rsplit(',',1)
    first=first.strip()
    if not first.isdigit():
        raise ValueError('Use a prefix and first number, e.g. A,001')
    return [prefix.strip()+str(int(first)+i).zfill(len(first)) for i in range(count)]

def distinct(points,tolerance=0.1/304.8):
    out=[]
    for p in sorted(points,key=lambda v:v[0]):
        if not out or p[0]-out[-1][0]>tolerance:
            out.append(p)
    return out

def slots(pairs,eps=0.1/304.8):
    # Reject partial overlaps instead of inventing a wall thickness.
    result=[]
    for a,b in sorted(pairs,key=lambda p:p[0][0]):
        if result and abs(a[0]-result[-1][0][0])<=eps and abs(b[0]-result[-1][1][0])<=eps:
            continue
        if result and a[0]<result[-1][1][0]-eps:
            raise ValueError('Overlapping wall bands. Select a simpler row or use Wall Chain.')
        result.append((a,b))
    return distinct([p for pair in result for p in pair])
