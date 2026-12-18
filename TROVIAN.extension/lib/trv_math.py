"""Plan geometry in Revit internal units. No Autodesk dependencies."""
EPS = 0.1 / 304.8

def face_chain(pairs, overall=False):
    if len(pairs) < 2:
        raise ValueError('Select at least two parallel walls.')
    ordered = sorted((sorted(p, key=lambda x:x[0]) for p in pairs), key=lambda p:p[0][0])
    result = []
    for pair in ordered:
        if len(pair) != 2 or pair[1][0]-pair[0][0] <= EPS:
            raise ValueError('A wall needs two distinct side faces.')
        if result and pair[0][0] < result[-1][0]-EPS:
            raise ValueError('Wall projections overlap. Select one row of walls.')
        for pt in pair:
            if not result or pt[0]-result[-1][0] > EPS:
                result.append(pt)
    return [result[0],result[-1]] if overall else result

def nearest(planes):
    # Each item contains signed offset from device origin and face reference.
    if not planes:
        raise ValueError('No eligible perpendicular wall. Select a nearby return wall.')
    options = sorted(planes, key=lambda item:abs(item[0]))
    if abs(options[0][0]) <= EPS:
        raise ValueError('Device coincides with a wall face.')
    if len(options)>1 and abs(options[0][0]+options[1][0]) <= EPS:
        raise ValueError('Equal distances on both sides. Select only one return wall.')
    return options[0]

def duplicate(existing, proposed):
    chain = tuple(proposed)
    return chain in existing or chain[::-1] in existing
