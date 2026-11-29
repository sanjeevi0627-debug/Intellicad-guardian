"""Generates sample STEP files (clean + seeded defects) into ./samples"""
import os
import core  # noqa: F401  (enables OCC/OCP compatibility)
os.makedirs("samples", exist_ok=True)
from OCC.Core.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Copy
from OCC.Core.BRep import BRep_Builder
from OCC.Core.TopoDS import TopoDS_Shell
from OCC.Core.TopAbs import TopAbs_FACE
from OCC.Core.gp import gp_Ax2, gp_Pnt, gp_Dir
from core.loader import save_step
from core.occ_compat import unique_subshapes


def plate(extra_pocket=None):
    s = BRepPrimAPI_MakeBox(100, 60, 10).Shape()
    for x in (20, 80):
        cyl = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, 30, -1), gp_Dir(0, 0, 1)), 4, 12).Shape()
        s = BRepAlgoAPI_Cut(s, cyl).Shape()
    if extra_pocket:
        x, y = extra_pocket
        s = BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeBox(gp_Pnt(x, y, 8), 0.05, 0.05, 3).Shape()).Shape()
    return s


def shell_from(shape, copy=False, skip=None):
    b, sh = BRep_Builder(), TopoDS_Shell()
    b.MakeShell(sh)
    for i, f in enumerate(unique_subshapes(shape, TopAbs_FACE)):
        if i == skip:
            continue
        b.Add(sh, BRepBuilderAPI_Copy(f).Shape() if copy else f)
    return sh


base = plate()
save_step(base, "samples/clean_plate.step")
save_step(shell_from(base, copy=True), "samples/defect_unsewn_faces.step")      # fixable by sewing
save_step(shell_from(base, skip=0), "samples/defect_missing_face.step")         # NOT fixable (needs engineer)
save_step(plate(extra_pocket=(50, 10)), "samples/defect_tiny_pocket.step")      # small edges/faces, away from holes
save_step(plate(extra_pocket=(24.5, 30)), "samples/defect_tiny_pocket_near_hole.step")  # design-sensitive
print("Sample STEP files written to ./samples")
