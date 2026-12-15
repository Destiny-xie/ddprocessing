"""Framework-independent borehole column tool and optional DeerFlow binding."""

__all__ = ["run_borehole_column"]


def __getattr__(name: str):
    if name == "run_borehole_column":
        from .binding import run_borehole_column

        return run_borehole_column
    raise AttributeError(name)
