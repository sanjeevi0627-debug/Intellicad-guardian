import re
from OCC.Core.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCC.Core.IFSelect import IFSelect_RetDone

_PRODUCT = re.compile(r"PRODUCT\s*\(\s*'([^']*)'\s*,\s*'([^']*)'")


def load_step(path):
    reader = STEPControl_Reader()
    if reader.ReadFile(path) != IFSelect_RetDone:
        raise ValueError(f"Cannot read STEP file: {path}")
    reader.TransferRoots()
    return reader.OneShape()


def save_step(shape, path):
    writer = STEPControl_Writer()
    writer.Transfer(shape, STEPControl_AsIs)
    if writer.Write(path) != IFSelect_RetDone:
        raise IOError(f"Cannot write STEP file: {path}")


def _text(path):
    with open(path, "r", errors="ignore") as f:
        return f.read()


def read_product_name(path):
    m = _PRODUCT.search(_text(path))
    return m.group(1).strip() if m else ""


def has_material(path):
    return bool(re.search(r"MATERIAL|DENSITY", _text(path), re.I))


def set_product_name(path, name):
    text = _text(path)
    text = _PRODUCT.sub(f"PRODUCT('{name}','{name}'", text, count=1)
    with open(path, "w") as f:
        f.write(text)
