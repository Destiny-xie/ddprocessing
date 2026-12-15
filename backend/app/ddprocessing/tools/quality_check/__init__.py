"""Drillhole tool implementation and its DeerFlow compatibility binding."""

__all__ = ["run_quality_check"]


def __getattr__(name: str):
    if name != "run_quality_check":
        raise AttributeError(name)
    from .binding import run_quality_check

    return run_quality_check
