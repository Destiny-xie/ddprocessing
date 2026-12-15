"""Drillhole business tools and lazy compatibility exports for DeerFlow."""

from importlib import import_module
from sys import modules
from types import ModuleType

_BINDINGS = {
    "run_borehole_column": ".run_borehole_column",
    "run_data_ingestion": ".run_data_ingestion",
    "run_feature_scoring": ".run_feature_scoring",
    "run_lexicon_management": ".run_lexicon_management",
    "run_quality_check": ".run_quality_check",
    "run_quality_repair": ".run_quality_repair",
    "run_single_quality_check": ".run_single_quality_check",
    "run_terminology_normalization": ".terminology_normalization",
}

__all__ = list(_BINDINGS)


class _ToolPackage(ModuleType):
    def __getattribute__(self, name: str):
        if name not in _BINDINGS:
            return super().__getattribute__(name)
        value = vars(self).get(name)
        # Importing a same-named compatibility submodule can replace its package export.
        if value is None or isinstance(value, ModuleType):
            value = getattr(import_module(_BINDINGS[name], __name__), name)
            setattr(self, name, value)
        return value


modules[__name__].__class__ = _ToolPackage
