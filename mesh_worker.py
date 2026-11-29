"""Runs in a separate process so a meshing crash can never take down the app."""
import sys
from core.loader import load_step
from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
from OCC.Core.StlAPI import StlAPI_Writer

shape = load_step(sys.argv[1])
BRepMesh_IncrementalMesh(shape, 0.3, False, 0.4, False)
w = StlAPI_Writer()
try:
    w.SetASCIIMode(True)
except Exception:
    pass
w.Write(shape, sys.argv[2])
