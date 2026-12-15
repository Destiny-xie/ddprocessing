"""Drillhole tool implementation and its DeerFlow compatibility binding."""

__all__ = ["run_quality_repair"]


def __getattr__(name: str):
    if name != "run_quality_repair":
        raise AttributeError(name)
    from .binding import run_quality_repair

    return run_quality_repair
