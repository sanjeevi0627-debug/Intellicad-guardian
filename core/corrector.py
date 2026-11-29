from OCC.Core.TopAbs import TopAbs_SOLID, TopAbs_SHELL
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Sewing
from OCC.Core.ShapeFix import ShapeFix_Shape, ShapeFix_Solid
from OCC.Core.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from .occ_compat import to_shell
from .detector import free_edge_info


def _has(shape, kind):
    return TopExp_Explorer(shape, kind).More()


def _make_solid_if_closed(shape):
    if _has(shape, TopAbs_SOLID) or free_edge_info(shape)[0] != 0:
        return shape
    exp = TopExp_Explorer(shape, TopAbs_SHELL)
    if not exp.More():
        return shape
    try:
        return ShapeFix_Solid().SolidFromShell(to_shell(exp.Current()))
    except Exception:
        return shape


def correct(shape, types, rules):
    """Apply geometric fixes for the approved defect types. Returns (new_shape, operations_log)."""
    th, s, ops = rules["thresholds"], shape, []
    if "open_shell" in types:
        sew = BRepBuilderAPI_Sewing(th["sewing_tolerance"])
        sew.Add(s)
        sew.Perform()
        s = _make_solid_if_closed(sew.SewedShape())
        ops.append("Sewing (+ solid creation if closed)")
    if types & {"invalid_solid", "small_edge", "small_face", "open_shell"}:
        fx = ShapeFix_Shape(s)
        fx.SetPrecision(th["fix_precision"])
        fx.Perform()
        s = fx.Shape()
        ops.append("ShapeFix_Shape")
    if types & {"small_edge", "small_face"}:
        u = ShapeUpgrade_UnifySameDomain(s, True, True, True)
        u.Build()
        s = u.Shape()
        ops.append("UnifySameDomain")
    return s, ops
