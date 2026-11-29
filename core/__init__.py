"""Use pythonocc (OCC) when available; otherwise transparently map OCC.Core.* to the pip-installable OCP package."""
import sys, importlib, importlib.abc, importlib.util, types

try:
    import OCC.Core.gp  # noqa: F401
except ImportError:
    import OCP  # noqa: F401

    class _OCPAlias(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def find_spec(self, name, path, target=None):
            if name in ("OCC", "OCC.Core") or name.startswith("OCC.Core."):
                return importlib.util.spec_from_loader(name, self, is_package=name in ("OCC", "OCC.Core"))

        def create_module(self, spec):
            if spec.name in ("OCC", "OCC.Core"):
                m = types.ModuleType(spec.name)
                m.__path__ = []
                return m
            return importlib.import_module("OCP." + spec.name.split(".")[-1])

        def exec_module(self, module):
            pass

    sys.meta_path.insert(0, _OCPAlias())
