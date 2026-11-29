import math
from OCC.Core.TopAbs import TopAbs_FACE
from OCC.Core.GProp import GProp_GProps
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepAdaptor import BRepAdaptor_Surface
from OCC.Core.GeomAbs import GeomAbs_Cylinder
from .occ_compat import surface_props, volume_props, bbox_add, unique_subshapes, to_face


def _canon(p, d):
    """Canonical point on an axis line (closest to origin) + sign-fixed direction."""
    for i in range(3):
        if abs(d[i]) > 1e-9:
            if d[i] < 0:
                d = tuple(-x for x in d)
            break
    t = -(p[0] * d[0] + p[1] * d[1] + p[2] * d[2])
    return tuple(p[i] + t * d[i] for i in range(3)), d


def extract_fingerprint(shape, volume_reliable=True):
    area_p = GProp_GProps()
    surface_props(shape, area_p)

    volume = None
    if volume_reliable:
        vp = GProp_GProps()
        volume_props(shape, vp)
        volume = vp.Mass()

    box = Bnd_Box()
    bbox_add(shape, box)
    lo, hi = box.CornerMin(), box.CornerMax()
    x0, y0, z0, x1, y1, z1 = lo.X(), lo.Y(), lo.Z(), hi.X(), hi.Y(), hi.Z()

    feats, seen = [], set()
    for f in unique_subshapes(shape, TopAbs_FACE):
        s = BRepAdaptor_Surface(to_face(f), True)
        if s.GetType() != GeomAbs_Cylinder:
            continue
        cyl = s.Cylinder()
        ax = cyl.Axis()
        loc, d = ax.Location(), ax.Direction()
        c, d = _canon((loc.X(), loc.Y(), loc.Z()), (d.X(), d.Y(), d.Z()))
        dia = 2 * cyl.Radius()
        key = tuple(round(v, 3) for v in (*c, *d, dia))
        if key in seen:
            continue
        seen.add(key)
        feats.append({"center": [round(v, 4) for v in c], "dir": [round(v, 4) for v in d],
                      "diameter": round(dia, 4)})

    dists = []
    for i in range(len(feats)):
        for j in range(i + 1, len(feats)):
            a, b = feats[i], feats[j]
            if abs(sum(x * y for x, y in zip(a["dir"], b["dir"]))) > 0.9999:
                dists.append(round(math.dist(a["center"], b["center"]), 4))

    return {"volume": volume, "area": area_p.Mass(),
            "bbox_min": [x0, y0, z0], "bbox_size": [x1 - x0, y1 - y0, z1 - z0],
            "holes": feats, "hole_distances": sorted(dists)}
