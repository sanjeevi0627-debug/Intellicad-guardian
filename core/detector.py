import os
from OCC.Core.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCC.Core.GProp import GProp_GProps
from OCC.Core.BRepCheck import BRepCheck_Analyzer
from OCC.Core.ShapeAnalysis import ShapeAnalysis_FreeBounds
from .occ_compat import linear_props, surface_props, unique_subshapes
from .loader import read_product_name, has_material


def _centre(props):
    p = props.CentreOfMass()
    return (round(p.X(), 4), round(p.Y(), 4), round(p.Z(), 4))


def free_edge_info(shape):
    """Returns (count, centre) of free (unconnected) edges, ignoring seam edges."""
    fb = ShapeAnalysis_FreeBounds(shape)
    n, pts = 0, []
    for comp in (fb.GetClosedWires(), fb.GetOpenWires()):
        edges = unique_subshapes(comp, TopAbs_EDGE)
        n += len(edges)
        for e in edges:
            p = GProp_GProps()
            linear_props(e, p)
            pts.append(_centre(p))
    centre = tuple(sum(c[i] for c in pts) / len(pts) for i in range(3)) if pts else None
    return n, centre


def detect(shape, step_path, rules):
    th, md = rules["thresholds"], rules["metadata"]
    defects = []

    def add(dtype, loc, size, detail):
        defects.append({"id": f"D{len(defects)+1:03d}", "type": dtype,
                        "location": loc, "size": size, "detail": detail})

    whole = GProp_GProps()
    surface_props(shape, whole)
    whole_c = _centre(whole)

    if not BRepCheck_Analyzer(shape).IsValid():
        add("invalid_solid", whole_c, None, "BRepCheck_Analyzer reports invalid topology/geometry")

    n_free, free_c = free_edge_info(shape)
    if n_free:
        add("open_shell", free_c, n_free, f"{n_free} free edge(s): gaps / missing or unsewn faces")

    for e in unique_subshapes(shape, TopAbs_EDGE):
        p = GProp_GProps()
        linear_props(e, p)
        length = p.Mass()
        if 1e-9 < length < th["small_edge"]:
            add("small_edge", _centre(p), round(length, 5), f"edge length {length:.5f} mm")

    for f in unique_subshapes(shape, TopAbs_FACE):
        p = GProp_GProps()
        surface_props(f, p)
        area = p.Mass()
        if area < th["small_face_area"]:
            add("small_face", _centre(p), round(area, 6), f"face area {area:.6f} mm^2")

    if step_path and os.path.exists(step_path):
        name = read_product_name(step_path)
        generic = any(g.lower() in name.lower() for g in md["generic_name_patterns"])
        if md["require_product_name"] and (not name or generic):
            add("missing_product_name", None, None, f"product name is '{name or 'empty'}'")
        if md["require_material"] and not has_material(step_path):
            add("missing_material", None, None, "no material information in STEP file")
    return defects
