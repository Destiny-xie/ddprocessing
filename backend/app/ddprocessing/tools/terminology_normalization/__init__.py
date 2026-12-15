"""Drillhole tool implementation and its DeerFlow compatibility binding."""

__all__ = ["run_terminology_normalization"]


def __getattr__(name: str):
    if name != "run_terminology_normalization":
        raise AttributeError(name)
    from .binding import run_terminology_normalization

    return run_terminology_normalization
