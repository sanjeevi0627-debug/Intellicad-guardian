"""Small compatibility layer: pythonocc exposes static methods differently across versions."""
from OCC.Core import BRepGProp, BRepBndLib, TopoDS
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.TopTools import TopTools_IndexedMapOfShape


def _pick(mod, cls, name):
    obj = getattr(mod, cls, None)
    if obj is not None and hasattr(obj, name):
        return getattr(obj, name)
    return getattr(mod, f"{cls}_{name}")


linear_props = _pick(BRepGProp, "brepgprop", "LinearProperties")
surface_props = _pick(BRepGProp, "brepgprop", "SurfaceProperties")
volume_props = _pick(BRepGProp, "brepgprop", "VolumeProperties")
bbox_add = _pick(BRepBndLib, "brepbndlib", "Add")
to_shell = _pick(TopoDS, "topods", "Shell")


def unique_subshapes(shape, kind):
    """Each edge/face once (TopExp_Explorer returns shared edges several times)."""
    seen = TopTools_IndexedMapOfShape()
    out = []
    exp = TopExp_Explorer(shape, kind)
    while exp.More():
        s = exp.Current()
        if not seen.Contains(s):
            seen.Add(s)
            out.append(s)
        exp.Next()
    return out
