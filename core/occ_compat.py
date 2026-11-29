"""Small compatibility layer: pythonocc (conda) and OCP (pip) expose static methods and collections differently."""
from OCC.Core import BRepGProp, BRepBndLib, TopoDS
from OCC.Core.TopExp import TopExp_Explorer


def _pick(mod, classes, name):
    for cls in classes:
        obj = getattr(mod, cls, None)
        if obj is not None:
            for n in (name, name + "_s"):
                if hasattr(obj, n):
                    return getattr(obj, n)
    for cls in classes:
        f = getattr(mod, f"{cls}_{name}", None)
        if f is not None:
            return f
    raise ImportError(f"{name} not found in {mod}")


linear_props = _pick(BRepGProp, ("brepgprop", "BRepGProp"), "LinearProperties")
surface_props = _pick(BRepGProp, ("brepgprop", "BRepGProp"), "SurfaceProperties")
volume_props = _pick(BRepGProp, ("brepgprop", "BRepGProp"), "VolumeProperties")
bbox_add = _pick(BRepBndLib, ("brepbndlib", "BRepBndLib"), "Add")
to_shell = _pick(TopoDS, ("topods", "TopoDS"), "Shell")
to_face = _pick(TopoDS, ("topods", "TopoDS"), "Face")

try:  # pythonocc
    from OCC.Core.TopTools import TopTools_IndexedMapOfShape

    def unique_subshapes(shape, kind):
        """Each edge/face once (TopExp_Explorer returns shared edges several times)."""
        seen, out = TopTools_IndexedMapOfShape(), []
        exp = TopExp_Explorer(shape, kind)
        while exp.More():
            s = exp.Current()
            if not seen.Contains(s):
                seen.Add(s)
                out.append(s)
            exp.Next()
        return out

except ImportError:  # OCP
    from OCC.Core.TopTools import TopTools_ShapeMapHasher
    _hasher = TopTools_ShapeMapHasher()

    def unique_subshapes(shape, kind):
        buckets, out = {}, []
        exp = TopExp_Explorer(shape, kind)
        while exp.More():
            s = exp.Current()
            lst = buckets.setdefault(_hasher(s), [])
            if not any(s.IsSame(o) for o in lst):
                lst.append(s)
                out.append(s)
            exp.Next()
        return out
